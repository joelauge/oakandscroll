/**
 * Oak & Scroll API Worker (Cloudflare Workers, module syntax).
 *
 *   GET  /api/download/:slug?e=<expiry>&t=<token>
 *                              Stream oakandscroll/templates/<slug>.xlsx from KnowDrive. Paid templates
 *                              need a signed, expiring link: t = base64url(HMAC-SHA256(DOWNLOAD_SIGNING_KEY,
 *                              "<slug>.<e>")), e = expiry in Unix seconds. Slugs listed in FREE_SLUGS stay open.
 *   POST /api/admin/sign       Mint download links (Authorization: Bearer ADMIN_TOKEN).
 *                              Body {"slugs": ["…"], "hours": 72} -> {links:[…]}
 *                              Sales run on Etsy for now, so the site never shows these links; the
 *                              endpoint is kept for direct sales or customer-service re-sends later.
 *   POST /api/subscribe        Store a newsletter / notify-me email in KV (binding SUBSCRIBERS).
 *   GET  /api/health           Liveness check.
 *
 * Bindings (wrangler.toml / secrets):
 *   KNOWDRIVE_BASE    var     e.g. https://api.knowdrive.ai   (no trailing slash)
 *   KNOWDRIVE_PREFIX  var     default "oakandscroll/templates"
 *   KNOWDRIVE_TOKEN   secret  bearer token for KnowDrive
 *   SITE_ORIGIN       var     https://oakandscroll.com
 *   SUBSCRIBERS       KV namespace
 *   DOWNLOAD_SIGNING_KEY secret  HMAC key for download links (32+ random bytes)
 *   ADMIN_TOKEN       secret  bearer token for /api/admin/sign
 *   FREE_SLUGS        var     optional comma-separated slugs that download without a token (price 0)
 */

const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,24}$/;
const MAX_LINK_HOURS = 24 * 30;
const DEFAULT_LINK_HOURS = 72;
const XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "");

    try {
      if (path === "/api/health") return json({ ok: true });

      const dl = path.match(/^\/api\/download\/([^/]+)$/);
      if (dl) {
        if (request.method !== "GET" && request.method !== "HEAD") return methodNotAllowed("GET, HEAD");
        return await download(decodeURIComponent(dl[1]), url, request, env, ctx);
      }

      if (path === "/api/admin/sign") {
        if (request.method !== "POST") return methodNotAllowed("POST");
        return await adminSign(request, env);
      }

      if (path === "/api/subscribe") {
        if (request.method === "OPTIONS") return preflight(request, env);
        if (request.method !== "POST") return methodNotAllowed("POST, OPTIONS");
        return await subscribe(request, env);
      }

      return json({ error: "not_found" }, 404);
    } catch (err) {
      console.error("unhandled", err && err.stack ? err.stack : err);
      return json({ error: "server_error" }, 500);
    }
  },
};

/* ------------------------------------------------------------------ */
/* Downloads                                                           */
/* ------------------------------------------------------------------ */

/**
 * Build the KnowDrive request for a file path.
 *
 * TODO(knowdrive): confirm the exact REST endpoint. This assumes a
 * "read file content by path" route that returns the raw bytes, e.g.
 *   GET {KNOWDRIVE_BASE}/v1/files/content?path=<url-encoded path>
 * Only this function should need to change.
 */
function knowDriveRequest(env, filePath) {
  const base = String(env.KNOWDRIVE_BASE || "").replace(/\/+$/, "");
  const endpoint = `${base}/v1/files/content?path=${encodeURIComponent(filePath)}`;
  return new Request(endpoint, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${env.KNOWDRIVE_TOKEN}`,
      Accept: `${XLSX_TYPE}, application/octet-stream`,
    },
  });
}

async function download(slug, url, request, env, ctx) {
  if (!SLUG_RE.test(slug) || slug.length > 120) return json({ error: "invalid_slug" }, 400);

  // Paid templates need a valid, unexpired signed link. Checked before any upstream work.
  if (!isFree(slug, env)) {
    if (!env.DOWNLOAD_SIGNING_KEY) {
      console.error("DOWNLOAD_SIGNING_KEY missing");
      return json({ error: "not_configured" }, 503);
    }
    const verdict = await verifyLink(slug, url.searchParams.get("e"), url.searchParams.get("t"), env.DOWNLOAD_SIGNING_KEY);
    if (verdict === "expired") return json({ error: "link_expired", help: "Write to hello@oakandscroll.com for a fresh link." }, 410);
    if (verdict !== "ok") return json({ error: "purchase_required", buy: `/templates/${slug}/` }, 403);
  }
  if (!env.KNOWDRIVE_BASE || !env.KNOWDRIVE_TOKEN) {
    console.error("KNOWDRIVE_BASE or KNOWDRIVE_TOKEN missing");
    return json({ error: "not_configured" }, 503);
  }

  const prefix = (env.KNOWDRIVE_PREFIX || "oakandscroll/templates").replace(/^\/+|\/+$/g, "");
  const filePath = `${prefix}/${slug}.xlsx`;

  // Edge cache keyed on the public URL (without query/auth), so KnowDrive is hit once per PoP per hour.
  const cache = caches.default;
  const cacheKey = new Request(new URL(`/api/download/${slug}`, request.url).toString(), { method: "GET" });
  let upstream = await cache.match(cacheKey);

  if (!upstream) {
    const res = await fetch(knowDriveRequest(env, filePath));
    if (res.status === 404) return json({ error: "not_found", slug }, 404);
    if (!res.ok || !res.body) {
      console.error("knowdrive_error", res.status, filePath);
      return json({ error: "upstream_error" }, 502);
    }
    upstream = new Response(res.body, {
      status: 200,
      headers: {
        "Content-Type": XLSX_TYPE,
        "Cache-Control": "public, max-age=3600",
        ...(res.headers.get("Content-Length") ? { "Content-Length": res.headers.get("Content-Length") } : {}),
        ...(res.headers.get("ETag") ? { ETag: res.headers.get("ETag") } : {}),
      },
    });
    ctx.waitUntil(cache.put(cacheKey, upstream.clone()));
  }

  const headers = new Headers(upstream.headers);
  headers.set("Content-Type", XLSX_TYPE);
  headers.set("Content-Disposition", `attachment; filename="${slug}.xlsx"; filename*=UTF-8''${encodeURIComponent(slug)}.xlsx`);
  headers.set("Cache-Control", "private, max-age=0, no-store"); // browsers: always ask the Worker
  headers.set("X-Content-Type-Options", "nosniff");
  return new Response(request.method === "HEAD" ? null : upstream.body, { status: 200, headers });
}

/* ------------------------------------------------------------------ */
/* Signed download links                                               */
/* ------------------------------------------------------------------ */

function isFree(slug, env) {
  return String(env.FREE_SLUGS || "").split(",").map((x) => x.trim()).filter(Boolean).includes(slug);
}

const enc = new TextEncoder();
const keyCache = new Map();
async function hmacKey(secret) {
  if (!keyCache.has(secret)) {
    keyCache.set(secret, crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]));
  }
  return keyCache.get(secret);
}
function b64url(buf) {
  let bin = "";
  for (const b of new Uint8Array(buf)) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
/** token = base64url(HMAC-SHA256(secret, `${slug}.${expiry}`)) */
export async function signLink(slug, expiry, secret) {
  const sig = await crypto.subtle.sign("HMAC", await hmacKey(secret), enc.encode(`${slug}.${expiry}`));
  return b64url(sig);
}
function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}
/** Returns "ok", "expired" or "invalid". The signature is checked before expiry so a forged
 *  link never learns whether its expiry would have been accepted. */
export async function verifyLink(slug, e, t, secret, now = Math.floor(Date.now() / 1000)) {
  if (!e || !t || !/^\d{9,11}$/.test(e) || !/^[A-Za-z0-9_-]{20,128}$/.test(t)) return "invalid";
  const expected = await signLink(slug, e, secret);
  if (!timingSafeEqual(expected, t)) return "invalid";
  return Number(e) > now ? "ok" : "expired";
}

async function adminSign(request, env) {
  if (!env.ADMIN_TOKEN || !env.DOWNLOAD_SIGNING_KEY) return json({ error: "not_configured" }, 503);
  const auth = request.headers.get("Authorization") || "";
  const given = auth.startsWith("Bearer ") ? auth.slice(7) : "";
  if (!timingSafeEqual(given, env.ADMIN_TOKEN)) return json({ error: "unauthorized" }, 401);

  const body = await request.json().catch(() => null);
  const slugs = body && Array.isArray(body.slugs) ? body.slugs.map(String) : [];
  if (!slugs.length || slugs.length > 50 || !slugs.every((s) => SLUG_RE.test(s) && s.length <= 120)) {
    return json({ error: "invalid_slugs" }, 400);
  }
  const hours = Math.min(MAX_LINK_HOURS, Math.max(1, Math.round(Number(body.hours) || DEFAULT_LINK_HOURS)));
  const expiry = Math.floor(Date.now() / 1000) + hours * 3600;
  const origin = env.SITE_ORIGIN || "https://oakandscroll.com";
  const links = [];
  for (const slug of slugs) {
    const t = await signLink(slug, String(expiry), env.DOWNLOAD_SIGNING_KEY);
    links.push({ slug, expires: new Date(expiry * 1000).toISOString(), url: `${origin}/api/download/${slug}?e=${expiry}&t=${t}` });
  }
  return json({ links, expires: new Date(expiry * 1000).toISOString() });
}

/* ------------------------------------------------------------------ */
/* Newsletter                                                          */
/* ------------------------------------------------------------------ */

async function subscribe(request, env) {
  const origin = request.headers.get("Origin");
  const allowed = env.SITE_ORIGIN || "https://oakandscroll.com";
  if (origin && origin !== allowed && origin !== allowed.replace("://", "://www.")) {
    return json({ error: "forbidden_origin" }, 403);
  }
  if (!env.SUBSCRIBERS) return json({ error: "not_configured" }, 503, cors(env));

  let email = "", source = "", consent = "", slug = "";
  const type = request.headers.get("Content-Type") || "";
  if (type.includes("application/json")) {
    const body = await request.json().catch(() => ({}));
    email = body.email; source = body.source; consent = body.consent; slug = body.slug;
  } else {
    const form = await request.formData().catch(() => null);
    if (form) { email = form.get("email"); source = form.get("source"); consent = form.get("consent"); slug = form.get("slug"); }
  }
  email = String(email || "").trim().toLowerCase();
  if (!EMAIL_RE.test(email)) return json({ error: "invalid_email" }, 400, cors(env));
  // CASL: keep a record of what the person agreed to (the consent wording version shown next to the form).
  consent = String(consent || "").slice(0, 60);
  if (!/^[a-z0-9-]{3,60}$/.test(consent)) return json({ error: "consent_required" }, 400, cors(env));
  slug = SLUG_RE.test(String(slug || "")) && String(slug).length <= 120 ? String(slug) : "";

  // TODO(newsletter): add rate limiting (e.g. Cloudflare Rate Limiting rule on /api/subscribe),
  // double opt-in, and a sync job to the chosen email provider.
  const key = `email:${email}`;
  const now = new Date().toISOString();
  const existing = await env.SUBSCRIBERS.get(key, "json").catch(() => null);
  const rec = existing || { email, source: String(source || "").slice(0, 200), subscribed_at: now,
    country: request.cf && request.cf.country ? request.cf.country : null, consents: {}, notify: [] };
  rec.consents = rec.consents || {};
  if (!rec.consents[consent]) rec.consents[consent] = now;            // first time this wording was agreed
  rec.notify = Array.isArray(rec.notify) ? rec.notify : [];
  if (slug && !rec.notify.includes(slug) && rec.notify.length < 50) rec.notify.push(slug); // checkout-opens notices
  await env.SUBSCRIBERS.put(key, JSON.stringify(rec));
  // Same response whether new or existing, so the endpoint does not reveal who is subscribed.
  return json({ ok: true }, 200, cors(env));
}

/* ------------------------------------------------------------------ */
/* Helpers                                                             */
/* ------------------------------------------------------------------ */

function cors(env) {
  return {
    "Access-Control-Allow-Origin": env.SITE_ORIGIN || "https://oakandscroll.com",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    Vary: "Origin",
  };
}
function preflight(request, env) {
  return new Response(null, { status: 204, headers: { ...cors(env), "Access-Control-Max-Age": "86400" } });
}
function methodNotAllowed(allow) {
  return json({ error: "method_not_allowed" }, 405, { Allow: allow });
}
function json(data, status = 200, extra = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...extra },
  });
}
