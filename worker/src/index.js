/**
 * Oak & Scroll API Worker (Cloudflare Workers, module syntax).
 *
 *   GET  /api/download/:slug   Stream oakandscroll/templates/<slug>.xlsx from KnowDrive.
 *   POST /api/subscribe        Store a newsletter email in KV (binding SUBSCRIBERS).
 *   GET  /api/health           Liveness check.
 *
 * Bindings (wrangler.toml / secrets):
 *   KNOWDRIVE_BASE    var     e.g. https://api.knowdrive.ai   (no trailing slash)
 *   KNOWDRIVE_PREFIX  var     default "oakandscroll/templates"
 *   KNOWDRIVE_TOKEN   secret  bearer token for KnowDrive
 *   SITE_ORIGIN       var     https://oakandscroll.com
 *   SUBSCRIBERS       KV namespace
 */

const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,24}$/;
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
        return await download(decodeURIComponent(dl[1]), request, env, ctx);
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

async function download(slug, request, env, ctx) {
  if (!SLUG_RE.test(slug) || slug.length > 120) return json({ error: "invalid_slug" }, 400);
  if (!env.KNOWDRIVE_BASE || !env.KNOWDRIVE_TOKEN) {
    console.error("KNOWDRIVE_BASE or KNOWDRIVE_TOKEN missing");
    return json({ error: "not_configured" }, 503);
  }

  // TODO(checkout): paid templates must be gated. Verify a signed purchase token
  // (e.g. ?t=<HMAC(slug|expiry)> issued after checkout) before streaming the file.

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
/* Newsletter                                                          */
/* ------------------------------------------------------------------ */

async function subscribe(request, env) {
  const origin = request.headers.get("Origin");
  const allowed = env.SITE_ORIGIN || "https://oakandscroll.com";
  if (origin && origin !== allowed && origin !== allowed.replace("://", "://www.")) {
    return json({ error: "forbidden_origin" }, 403);
  }
  if (!env.SUBSCRIBERS) return json({ error: "not_configured" }, 503, cors(env));

  let email = "", source = "";
  const type = request.headers.get("Content-Type") || "";
  if (type.includes("application/json")) {
    const body = await request.json().catch(() => ({}));
    email = body.email; source = body.source;
  } else {
    const form = await request.formData().catch(() => null);
    if (form) { email = form.get("email"); source = form.get("source"); }
  }
  email = String(email || "").trim().toLowerCase();
  if (!EMAIL_RE.test(email)) return json({ error: "invalid_email" }, 400, cors(env));

  // TODO(newsletter): add rate limiting (e.g. Cloudflare Rate Limiting rule on /api/subscribe),
  // double opt-in, and a sync job to the chosen email provider.
  const key = `email:${email}`;
  const existing = await env.SUBSCRIBERS.get(key);
  if (!existing) {
    await env.SUBSCRIBERS.put(key, JSON.stringify({
      email,
      source: String(source || "").slice(0, 200),
      subscribed_at: new Date().toISOString(),
      country: request.cf && request.cf.country ? request.cf.country : null,
    }));
  }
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
