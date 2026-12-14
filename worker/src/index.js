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
 *   POST /api/checkout, POST /api/stripe/webhook, GET /api/order/:id, GET /api/dl/:order/:token
 *                              Direct sales through Stripe Checkout (Managed Payments). See src/shop.js.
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

import { reviewContext, submitReview, listReviews, adminList, adminAction, adminPage, sendReviewReminders } from "./reviews.js";
import { checkout, stripeWebhook, orderStatus, fileDownload, cors as shopCors } from "./shop.js";

const SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const EMAIL_RE = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,24}$/;
const MAX_LINK_HOURS = 24 * 30;
const DEFAULT_LINK_HOURS = 72;
const XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(sendReviewReminders(env).then((r) => console.log("review reminders", JSON.stringify(r))));
  },

  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "");

    try {
      if (path === "/api/health") return json({ ok: true });

      // Reviews (see reviews.js)
      if (path.startsWith("/api/review") && request.method === "OPTIONS") {
        const o = request.headers.get("Origin") || "";
        return new Response(null, { status: 204, headers: { "Access-Control-Allow-Origin": o, "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400", Vary: "Origin" } });
      }
      if (path === "/api/review/context" && request.method === "GET") return await reviewContext(request, env, url);
      if (path === "/api/review" && request.method === "POST") return await submitReview(request, env);
      if (path === "/api/reviews" && request.method === "GET") return await listReviews(request, env, url);
      if (path === "/api/admin/reviews" && request.method === "GET") return await adminList(request, env);
      if (path.startsWith("/api/admin/reviews/") && request.method === "POST") return await adminAction(request, env, path.split("/").pop());
      if (path === "/admin/reviews" && request.method === "GET") return adminPage();

      // Visitor country (Cloudflare edge), so product pages can show a local price. No cookies, nothing stored.
      if (path === "/api/locale") {
        if (request.method === "OPTIONS") {
          return new Response(null, { status: 204, headers: { ...shopCors(env, request.headers.get("Origin"), "GET, OPTIONS"), "Access-Control-Max-Age": "86400" } });
        }
        const country = (request.cf && request.cf.country) || "";
        return new Response(JSON.stringify({ country }), { headers: { "content-type": "application/json", "cache-control": "private, max-age=3600", ...shopCors(env, request.headers.get("Origin"), "GET, OPTIONS") } });
      }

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

      // Direct sales (src/shop.js)
      if (path === "/api/checkout") {
        if (request.method === "OPTIONS") return preflight(request, env);
        if (request.method !== "POST") return methodNotAllowed("POST, OPTIONS");
        return await checkout(request, env);
      }
      if (path === "/api/stripe/webhook") {
        if (request.method !== "POST") return methodNotAllowed("POST");
        return await stripeWebhook(request, env);
      }
      const ord = path.match(/^\/api\/order\/([^/]+)$/);
      if (ord) {
        if (request.method === "OPTIONS") {
          return new Response(null, { status: 204, headers: { ...shopCors(env, request.headers.get("Origin"), "GET, OPTIONS"), "Access-Control-Max-Age": "86400" } });
        }
        if (request.method !== "GET") return methodNotAllowed("GET, OPTIONS");
        return await orderStatus(ord[1], url, request, env);
      }
      const fdl = path.match(/^\/api\/dl\/([^/]+)\/([^/]+)$/);
      if (fdl) {
        if (request.method !== "GET" && request.method !== "HEAD") return methodNotAllowed("GET, HEAD");
        return await fileDownload(fdl[1], fdl[2], request, env);
      }

      if (path === "/api/confirm") {
        if (request.method !== "GET") return methodNotAllowed("GET");
        return await confirm(url, env);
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

/*
 * Double opt-in with Resend (CASL):
 *   1. POST /api/subscribe stores a pending record in KV and emails a signed confirmation link.
 *   2. GET  /api/confirm verifies the link, saves the confirmed record (with consent wording and
 *      timestamps) and adds the contact to Resend (segment RESEND_SEGMENT_ID), then redirects
 *      to SITE_ORIGIN/subscribed.html. Unsubscribes are handled by Resend's broadcast links.
 * Secrets: RESEND_API_KEY, CONFIRM_SIGNING_KEY. Vars: RESEND_FROM, RESEND_SEGMENT_ID, API_ORIGIN.
 */
const CONFIRM_HOURS = 72;

async function subscribe(request, env) {
  const origin = request.headers.get("Origin");
  const allowed = env.SITE_ORIGIN || "https://oakandscroll.com";
  if (origin && origin !== allowed && origin !== allowed.replace("://", "://www.")) {
    return json({ error: "forbidden_origin" }, 403);
  }
  if (!env.SUBSCRIBERS || !env.RESEND_API_KEY || !env.CONFIRM_SIGNING_KEY) {
    return json({ error: "not_configured" }, 503, cors(env, origin));
  }
  // Basic abuse limit: 10 sign-up requests per IP per hour.
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const rlKey = `rl:${ip}:${Math.floor(Date.now() / 3600000)}`;
  const hits = parseInt((await env.SUBSCRIBERS.get(rlKey)) || "0", 10);
  if (hits >= 10) return json({ error: "rate_limited" }, 429, cors(env, origin));
  await env.SUBSCRIBERS.put(rlKey, String(hits + 1), { expirationTtl: 3700 });
  return await subscribeInner(request, env, origin);
}

async function subscribeInner(request, env, origin) {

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
  if (!EMAIL_RE.test(email)) return json({ error: "invalid_email" }, 400, cors(env, origin));
  // CASL: keep a record of what the person agreed to (the consent wording version shown next to the form).
  consent = String(consent || "").slice(0, 60);
  if (!/^[a-z0-9-]{3,60}$/.test(consent)) return json({ error: "consent_required" }, 400, cors(env, origin));
  slug = SLUG_RE.test(String(slug || "")) && String(slug).length <= 120 ? String(slug) : "";

  const now = new Date().toISOString();
  const confirmed = await env.SUBSCRIBERS.get(`email:${email}`, "json").catch(() => null);
  if (confirmed && confirmed.confirmed_at) {
    // Already confirmed: just record the extra consent wording / notify-me slug, send nothing.
    confirmed.consents = confirmed.consents || {};
    if (!confirmed.consents[consent]) confirmed.consents[consent] = now;
    confirmed.notify = Array.isArray(confirmed.notify) ? confirmed.notify : [];
    if (slug && !confirmed.notify.includes(slug) && confirmed.notify.length < 50) confirmed.notify.push(slug);
    await env.SUBSCRIBERS.put(`email:${email}`, JSON.stringify(confirmed));
    return json({ ok: true }, 200, cors(env, origin));
  }

  const pendKey = `pending:${email}`;
  const pending = (await env.SUBSCRIBERS.get(pendKey, "json").catch(() => null)) || {
    email, source: String(source || "").slice(0, 200), requested_at: now,
    country: request.cf && request.cf.country ? request.cf.country : null, consents: {}, notify: [], last_sent: null,
  };
  if (!pending.consents[consent]) pending.consents[consent] = now;
  if (slug && !pending.notify.includes(slug) && pending.notify.length < 50) pending.notify.push(slug);

  // Send at most one confirmation email per address every 10 minutes.
  const canSend = !pending.last_sent || Date.now() - Date.parse(pending.last_sent) > 10 * 60 * 1000;
  if (canSend) {
    const expiry = Math.floor(Date.now() / 1000) + CONFIRM_HOURS * 3600;
    const token = b64url(await crypto.subtle.sign("HMAC", await hmacKey(env.CONFIRM_SIGNING_KEY),
      new TextEncoder().encode(`confirm.${email}.${expiry}`)));
    const api = env.API_ORIGIN || "https://api.oakandscroll.com";
    const link = `${api}/api/confirm?m=${encodeURIComponent(email)}&e=${expiry}&t=${token}`;
    const sent = await sendConfirmEmail(env, email, link);
    if (!sent) return json({ error: "send_failed" }, 502, cors(env, origin));
    pending.last_sent = now;
  }
  await env.SUBSCRIBERS.put(pendKey, JSON.stringify(pending), { expirationTtl: CONFIRM_HOURS * 3600 + 600 });
  // Same response whether new or existing, so the endpoint does not reveal who is subscribed.
  return json({ ok: true, confirm: "sent" }, 200, cors(env, origin));
}

async function sendConfirmEmail(env, email, link) {
  const from = env.RESEND_FROM || "Oak & Scroll <ledger@oakandscroll.com>";
  const text = [
    "Please confirm your subscription to The Ledger, the monthly email from Oak & Scroll.",
    "", `Confirm: ${link}`, "",
    "If you didn't ask for this, ignore this email and you won't hear from us.",
    "", "Oak & Scroll, 815 Safari Rd., Millgrove, Ontario L8B 1A4, Canada · hello@oakandscroll.com",
  ].join("\n");
  const html = `<div style="font-family:Georgia,serif;color:#14130F;max-width:520px">
<p style="font-size:18px">Please confirm your subscription to <em>The Ledger</em>, the monthly email from Oak &amp; Scroll.</p>
<p><a href="${link}" style="display:inline-block;background:#14130F;color:#F6F2EA;padding:12px 20px;border-radius:999px;text-decoration:none;font-family:Arial,sans-serif">Confirm my subscription</a></p>
<p style="font-family:Arial,sans-serif;font-size:13px;color:#5d574c">If you didn't ask for this, ignore this email and you won't hear from us.</p>
<p style="font-family:Arial,sans-serif;font-size:12px;color:#8a8273">Oak &amp; Scroll · 815 Safari Rd., Millgrove, Ontario L8B 1A4, Canada · hello@oakandscroll.com</p></div>`;
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from, to: [email], subject: "Confirm your Oak & Scroll subscription", html, text }),
  });
  if (!res.ok) console.error("resend send failed", res.status, await res.text());
  return res.ok;
}

async function confirm(url, env) {
  const site = env.SITE_ORIGIN || "https://oakandscroll.com";
  const email = String(url.searchParams.get("m") || "").toLowerCase();
  const e = parseInt(url.searchParams.get("e") || "0", 10);
  const t = String(url.searchParams.get("t") || "");
  const fail = Response.redirect(`${site}/subscribed.html?status=expired`, 302);
  if (!EMAIL_RE.test(email) || !e || !t || e < Math.floor(Date.now() / 1000)) return fail;
  const expect = b64url(await crypto.subtle.sign("HMAC", await hmacKey(env.CONFIRM_SIGNING_KEY),
    new TextEncoder().encode(`confirm.${email}.${e}`)));
  if (!timingSafeEqual(expect, t)) return fail;

  const now = new Date().toISOString();
  const pending = await env.SUBSCRIBERS.get(`pending:${email}`, "json").catch(() => null);
  const existing = await env.SUBSCRIBERS.get(`email:${email}`, "json").catch(() => null);
  const rec = existing || { email, consents: {}, notify: [] };
  if (pending) {
    rec.source = rec.source || pending.source; rec.country = rec.country || pending.country;
    rec.requested_at = rec.requested_at || pending.requested_at;
    for (const [k, v] of Object.entries(pending.consents || {})) if (!rec.consents[k]) rec.consents[k] = v;
    for (const s of pending.notify || []) if (!rec.notify.includes(s)) rec.notify.push(s);
  }
  if (!rec.confirmed_at) {
    const body = { email, unsubscribed: false };
    if (env.RESEND_SEGMENT_ID) body.segments = [{ id: env.RESEND_SEGMENT_ID }];
    const res = await fetch("https://api.resend.com/contacts", {
      method: "POST",
      headers: { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok && res.status !== 409) {
      console.error("resend contact failed", res.status, await res.text());
      return Response.redirect(`${site}/subscribed.html?status=error`, 302);
    }
    rec.confirmed_at = now;
  }
  await env.SUBSCRIBERS.put(`email:${email}`, JSON.stringify(rec));
  await env.SUBSCRIBERS.delete(`pending:${email}`);
  return Response.redirect(`${site}/subscribed.html?status=ok`, 302);
}

/* ------------------------------------------------------------------ */
/* Helpers                                                             */
/* ------------------------------------------------------------------ */

function cors(env, origin) {
  const site = env.SITE_ORIGIN || "https://oakandscroll.com";
  const www = site.replace("://", "://www.");
  return {
    "Access-Control-Allow-Origin": origin === www ? www : site,
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    Vary: "Origin",
  };
}
function preflight(request, env) {
  return new Response(null, { status: 204, headers: { ...cors(env, request.headers.get("Origin")), "Access-Control-Max-Age": "86400" } });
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
