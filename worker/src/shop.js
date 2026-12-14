/**
 * Direct sales: Stripe Checkout (Managed Payments, Stripe is merchant of record) + webhook fulfilment.
 *
 *   POST /api/checkout            {slug, source} JSON -> {url}; HTML form POST -> 303 to Checkout.
 *   POST /api/stripe/webhook      Stripe events (signature-verified). Fulfils, fails, expires, refunds.
 *   GET  /api/order/:id?session_id=cs_...   Order status + download links for the thanks page.
 *   GET  /api/dl/:order/:token    Signed, 30-day, 10-download file link (HEAD allowed, not counted).
 *
 * KV (binding ORDERS):
 *   order:<id>        order record (JSON)
 *   pi:<payment_intent> -> order id   (refund lookups)
 *   evt:<event id>    processed Stripe events (30 days)
 *   dlc:<id>:<i>      download count for file i
 *   rl:checkout:<ip>:<hour>  rate limit
 * KV (binding FILES): file bytes, key = file name in products.js (see scripts/upload_files.sh).
 *
 * KV is eventually consistent and has no compare-and-set, so status changes are read-check-write
 * with a one-way status order (never downgrade). Duplicate emails from two concurrent deliveries are
 * also blocked by a Resend Idempotency-Key per order.
 */
import { productFor } from "./products.js";
import { reviewLink, FREE_COPY_LABEL } from "./reviews.js";

export const STRIPE_VERSION = "2026-11-18.endive";
// Tags these sessions in the Dashboard (Checkout > integration identifier).
const INTEGRATION_ID = "oakandscroll-direct-qhvmtzkd";
const ORDER_RE = /^[A-Za-z0-9_-]{32}$/;
const SESSION_RE = /^cs_(test|live)_[A-Za-z0-9]{10,200}$/;
const LINK_DAYS = 30;
const MAX_DOWNLOADS = 10;
const CHECKOUT_PER_HOUR = 20;
const UNPAID_TTL = 60 * 60 * 24 * 30; // pending/failed/expired orders drop out of KV after 30 days
const EVENT_TTL = 60 * 60 * 24 * 30;
const FOOTER = "Oak & Scroll, 815 Safari Rd., Millgrove, Ontario L8B 1A4, Canada · hello@oakandscroll.com";
const RECEIPT_LINE = "Your receipt comes separately from Stripe/Link, the seller of record for this purchase.";

// Status order: a status only ever moves to a higher rank (refunded only from paid).
const RANK = { pending: 0, processing: 1, review: 1, failed: 2, expired: 2, paid: 3, refunded: 4 };
function canMove(from, to) {
  if (to === "refunded") return from === "paid";
  return (RANK[to] ?? -1) > (RANK[from] ?? -1);
}

/* ------------------------------------------------------------------ */
/* Checkout                                                            */
/* ------------------------------------------------------------------ */

export async function checkout(request, env) {
  const origin = request.headers.get("Origin");
  const site = siteOrigin(env);
  if (origin && !originAllowed(env, origin)) return json({ error: "forbidden_origin" }, 403);
  const h = cors(env, origin, "POST, OPTIONS");

  const type = request.headers.get("Content-Type") || "";
  const isJson = type.includes("application/json");
  let slug = "", source = "", ad = null, code = "";
  if (isJson) {
    const body = await request.json().catch(() => ({}));
    slug = body && body.slug; source = body && body.source;
    code = body && typeof body.code === "string" ? body.code : "";
    ad = adContext(body, request);
  } else {
    const form = await request.formData().catch(() => null);
    if (form) { slug = form.get("slug"); source = form.get("source"); }
  }
  slug = String(slug || "");
  source = String(source || "").slice(0, 200);
  const product = productFor(slug);

  const fail = (code, status) => {
    if (isJson) return json({ error: code }, status, h);
    const back = new URL(product ? product.page : "/templates.html", site);
    back.searchParams.set("checkout", code === "rate_limited" ? "busy" : "error");
    return redirect(back.toString(), 303);
  };

  if (!env.ORDERS || !stripeConfigured(env)) {
    console.error("checkout not configured: ORDERS binding or STRIPE_SECRET_KEY/STRIPE_MODE");
    return fail("not_configured", 503);
  }

  // 20 checkout attempts per IP per hour.
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const rlKey = `rl:checkout:${ip}:${Math.floor(Date.now() / 3600000)}`;
  const hits = parseInt((await env.ORDERS.get(rlKey)) || "0", 10);
  if (hits >= CHECKOUT_PER_HOUR) return fail("rate_limited", 429);
  await env.ORDERS.put(rlKey, String(hits + 1), { expirationTtl: 3700 });

  if (!product) return fail("unknown_product", 400);
  const mode = stripeMode(env);
  const priceId = product.price[mode];
  if (!priceId) {
    console.error("no price for", slug, "in mode", mode);
    return fail("not_configured", 503);
  }

  // New-store review offer: a 100%-off Stripe promotion code, applied in Checkout so the order runs the full funnel.
  let promo = null;
  if (code) {
    promo = reviewPromo(env, slug, code, mode);
    if (!promo) return fail("invalid_code", 400);
  }

  // 1) Order record first, so the webhook always has something to match.
  const orderId = randomId();
  const order = {
    id: orderId, slug, status: "pending", mode, price: priceId, amount: product.amount, currency: product.currency,
    source, created_at: new Date().toISOString(), session_id: null,
    country: request.cf && request.cf.country ? request.cf.country : null,
  };
  if (ad) order.ad = ad;
  if (promo) { order.kind = "review_copy"; order.promo_code = promo.code; }
  await putOrder(env, order);

  // 2) Checkout Session. Same Idempotency-Key on every retry for this order.
  const params = [
    ["mode", "payment"],
    ["managed_payments[enabled]", "true"],
    ["line_items[0][price]", priceId],
    ["line_items[0][quantity]", "1"],
    ["client_reference_id", orderId],
    ["metadata[slug]", slug],
    ["metadata[order_id]", orderId],
    ["payment_intent_data[metadata][slug]", slug],
    ["payment_intent_data[metadata][order_id]", orderId],
    ["success_url", `${site}/thanks/?o=${orderId}&session_id={CHECKOUT_SESSION_ID}`],
    ["cancel_url", new URL(product.page, site).toString()],
    ["integration_identifier", INTEGRATION_ID],
  ];
  if (promo) params.push(["discounts[0][promotion_code]", promo.id], ["metadata[kind]", "review_copy"]);
  const r = await stripeRequest(env, "POST", "/checkout/sessions", params, `checkout:${orderId}`);
  if (!r.ok || !r.data || !r.data.url || !r.data.id) {
    console.error("stripe session create failed", r.status, r.data && r.data.error ? JSON.stringify(r.data.error) : "");
    // A used-up or switched-off promotion code is refused by Stripe; say so plainly on the page.
    if (promo && r.status === 400) return fail("offer_ended", 410);
    return fail("checkout_unavailable", 502);
  }

  order.session_id = r.data.id;
  order.session_created_at = new Date().toISOString();
  await putOrder(env, order);

  if (isJson) return json({ url: r.data.url }, 200, h);
  return redirect(r.data.url, 303);
}

/* ------------------------------------------------------------------ */
/* Webhook                                                             */
/* ------------------------------------------------------------------ */

export async function stripeWebhook(request, env) {
  if (!env.STRIPE_WEBHOOK_SECRET || !env.ORDERS || !stripeConfigured(env)) {
    console.error("webhook not configured");
    return json({ error: "not_configured" }, 503);
  }
  const raw = await request.text();
  const verdict = await verifyStripeSignature(raw, request.headers.get("Stripe-Signature"), env.STRIPE_WEBHOOK_SECRET);
  if (verdict !== "ok") return json({ error: "invalid_signature", reason: verdict }, 400);

  let event;
  try { event = JSON.parse(raw); } catch { return json({ error: "invalid_json" }, 400); }
  if (!event || typeof event.id !== "string" || typeof event.type !== "string") return json({ error: "invalid_event" }, 400);

  if (Boolean(event.livemode) !== (stripeMode(env) === "live")) {
    return json({ received: true, ignored: "mode_mismatch" });
  }
  const evtKey = `evt:${event.id}`;
  if (await env.ORDERS.get(evtKey)) return json({ received: true, duplicate: true });

  let result;
  switch (event.type) {
    case "checkout.session.completed":
    case "checkout.session.async_payment_succeeded":
    case "checkout.session.async_payment_failed":
    case "checkout.session.expired":
      result = await onSessionEvent(env, event);
      break;
    case "charge.refunded":
      result = await onChargeRefunded(env, event);
      break;
    default:
      result = { ignored: "unhandled_type" };
  }

  if (result.retry) {
    // Not recorded as processed: Stripe retries with backoff for up to 3 days.
    console.error("webhook retry", event.type, event.id, result.reason);
    return json({ error: result.reason }, 500);
  }
  await env.ORDERS.put(evtKey, JSON.stringify({ type: event.type, at: new Date().toISOString() }), { expirationTtl: EVENT_TTL });
  return json({ received: true, ...result });
}

async function onSessionEvent(env, event) {
  const sessionId = event.data && event.data.object && event.data.object.id;
  if (typeof sessionId !== "string" || !SESSION_RE.test(sessionId)) return { ignored: "no_session" };

  // Always act on the session as Stripe has it now, not on the event payload.
  const r = await stripeRequest(env, "GET", `/checkout/sessions/${encodeURIComponent(sessionId)}`, [["expand[]", "line_items"]]);
  if (!r.ok || !r.data) return { retry: true, reason: `session_retrieve_${r.status}` };
  const s = r.data;

  const ref = s.client_reference_id || null;
  const metaId = s.metadata && s.metadata.order_id ? s.metadata.order_id : null;
  const orderId = ref || metaId;
  if (!orderId || !ORDER_RE.test(orderId)) return { ignored: "not_ours" };
  if (ref && metaId && ref !== metaId) {
    console.error("order reference mismatch", s.id, ref, metaId);
    return { ignored: "reference_mismatch" };
  }

  const order = await getOrder(env, orderId);
  if (!order) return { retry: true, reason: "order_not_found" };
  if (!order.session_id) return { retry: true, reason: "order_session_not_saved" };
  if (!timingSafeEqual(order.session_id, s.id)) {
    console.error("session mismatch for order", orderId, s.id);
    return { ignored: "session_mismatch" };
  }

  if (event.type === "checkout.session.async_payment_failed") return await move(env, order, "failed");
  if (event.type === "checkout.session.expired") return await move(env, order, "expired");

  // completed / async_payment_succeeded
  if (s.payment_status !== "paid" && s.payment_status !== "no_payment_required") {
    // Delayed payment method: completed arrives unpaid; async_payment_succeeded follows.
    return await move(env, order, "processing");
  }

  const items = (s.line_items && s.line_items.data) || [];
  const priceOk = items.length === 1 && items[0].price && items[0].price.id === order.price && items[0].quantity === 1;
  const amountOk = paidAmountOk(s, order);
  const subtotal = s.amount_subtotal;
  if (!amountOk || !priceOk) {
    console.error("amount/price mismatch", orderId, { subtotal, expected: order.amount, price: items[0] && items[0].price && items[0].price.id });
    if (order.status !== "paid" && order.status !== "refunded") await move(env, order, "review");
    return { ignored: "amount_mismatch" };
  }

  return await fulfil(env, order, s);
}

/* The subtotal must match the product: in USD (or USD before Stripe's automatic conversion), or in a fixed
   local price set on the product (amounts.cad), which Stripe charges instead of converting. */
export function paidAmountOk(s, order) {
  if (s.currency_conversion && Number.isInteger(s.currency_conversion.amount_subtotal)) {
    return s.currency_conversion.amount_subtotal === order.amount;
  }
  const cur = String(s.currency || "").toLowerCase();
  if (cur === String(order.currency || "usd").toLowerCase()) return s.amount_subtotal === order.amount;
  const product = productFor(order.slug);
  const local = product && product.amounts && product.amounts[cur];
  return Number.isInteger(local) && s.amount_subtotal === local;
}

/* What the order was worth to us in USD: 0 for a 100%-off review copy, else the list price. */
export function orderValue(order) { return order.kind === "review_copy" ? 0 : order.amount / 100; }

/* The review offer: one public code (REVIEW_CODE) for the hero products only, while REVIEW_OFFER_ON is "true".
   Stripe enforces the cap (max_redemptions on the promotion code). Returns {id, code} or null. */
export function reviewPromo(env, slug, code, mode) {
  if (env.REVIEW_OFFER_ON !== "true" || !env.REVIEW_CODE) return null;
  if (String(code).trim().toUpperCase() !== String(env.REVIEW_CODE).toUpperCase()) return null;
  if (!/^(debt-payoff-tracker|debt-free-kit)(-canada)?$/.test(slug)) return null;
  const id = mode === "live" ? env.REVIEW_PROMO_LIVE : env.REVIEW_PROMO_TEST;
  return id ? { id, code: String(env.REVIEW_CODE).toUpperCase() } : null;
}

async function move(env, order, to, extra = {}) {
  if (!canMove(order.status, to)) return { status: order.status, unchanged: true };
  order.status = to;
  order[`${to}_at`] = new Date().toISOString();
  Object.assign(order, extra);
  await putOrder(env, order);
  return { status: to };
}

async function fulfil(env, order, s) {
  if (order.status === "refunded") return { status: "refunded", unchanged: true };
  const product = productFor(order.slug);
  if (!product) {
    console.error("order for unknown product", order.id, order.slug);
    return { ignored: "unknown_product" };
  }

  if (order.status !== "paid") {
    const pi = typeof s.payment_intent === "string" ? s.payment_intent : s.payment_intent && s.payment_intent.id;
    const details = s.customer_details || {};
    order.status = "paid";
    order.paid_at = new Date().toISOString();
    order.email = details.email || s.customer_email || null;
    order.name = details.name || null;
    order.payment_intent = pi || null;
    order.amount_total = s.amount_total;
    order.session_currency = s.currency;
    order.links_expire = Math.floor(Date.now() / 1000) + LINK_DAYS * 86400;
    order.files = product.files.map((f, i) => ({ i, key: f.key }));
    await putOrder(env, order);
    if (order.payment_intent) await env.ORDERS.put(`pi:${order.payment_intent}`, order.id);
    if (order.kind === "review_copy") await env.ORDERS.put(`rvcopy:${order.id}`, order.paid_at);
  }

  if (order.ad && !order.capi_sent_at) {
    const ok = await sendMetaPurchase(env, order);
    if (ok) { order.capi_sent_at = new Date().toISOString(); await putOrder(env, order); }
  }

  if (!order.email_sent_at) {
    if (!order.email) {
      console.error("paid order without email", order.id);
      return { status: "paid", email: "missing" };
    }
    const sent = await sendOrderEmail(env, order, product);
    if (!sent) return { retry: true, reason: "email_failed" };
    order.email_sent_at = new Date().toISOString();
    await putOrder(env, order);
    return { status: "paid", email: "sent" };
  }
  return { status: "paid", email: "already_sent" };
}

async function onChargeRefunded(env, event) {
  const chargeId = event.data && event.data.object && event.data.object.id;
  if (typeof chargeId !== "string" || !/^ch_[A-Za-z0-9]+$/.test(chargeId)) return { ignored: "no_charge" };
  const r = await stripeRequest(env, "GET", `/charges/${encodeURIComponent(chargeId)}`);
  if (!r.ok || !r.data) return { retry: true, reason: `charge_retrieve_${r.status}` };
  const ch = r.data;
  const pi = typeof ch.payment_intent === "string" ? ch.payment_intent : ch.payment_intent && ch.payment_intent.id;
  if (!pi) return { ignored: "no_payment_intent" };

  let orderId = await env.ORDERS.get(`pi:${pi}`);
  if (!orderId) {
    const l = await stripeRequest(env, "GET", "/checkout/sessions", [["payment_intent", pi], ["limit", "1"]]);
    if (!l.ok || !l.data) return { retry: true, reason: `session_list_${l.status}` };
    const s = (l.data.data || [])[0];
    orderId = s && (s.client_reference_id || (s.metadata && s.metadata.order_id));
    if (!orderId || !ORDER_RE.test(orderId)) return { ignored: "not_ours" };
  }
  const order = await getOrder(env, orderId);
  if (!order) return { retry: true, reason: "order_not_found" };

  order.amount_refunded = ch.amount_refunded;
  if (!ch.refunded) {
    // Partial refund (goodwill): the buyer keeps the file. Recorded only.
    await putOrder(env, order);
    return { status: order.status, partial_refund: ch.amount_refunded };
  }
  if (order.status === "paid") return await move(env, order, "refunded");
  await putOrder(env, order);
  return { status: order.status, unchanged: true };
}

/* ------------------------------------------------------------------ */
/* Order status (thanks page)                                          */
/* ------------------------------------------------------------------ */

export async function orderStatus(orderId, url, request, env) {
  const h = cors(env, request.headers.get("Origin"), "GET, OPTIONS");
  const sessionId = url.searchParams.get("session_id") || "";
  const notFound = () => json({ error: "not_found" }, 404, h);
  if (!env.ORDERS || !ORDER_RE.test(orderId) || !SESSION_RE.test(sessionId)) return notFound();
  const order = await getOrder(env, orderId);
  if (!order || !order.session_id || !timingSafeEqual(order.session_id, sessionId)) return notFound();

  const product = productFor(order.slug);
  const out = {
    status: order.status,
    product: { slug: order.slug, name: product ? product.name : order.slug },
    email_sent: Boolean(order.email_sent_at),
    links: [],
  };
  if (order.status === "paid") { out.value = orderValue(order); out.currency = String(order.currency || "usd").toUpperCase(); }
  if (order.status === "paid" && env.DOWNLOAD_SIGNING_KEY) {
    out.links = await orderLinks(env, order);
    out.expires_at = new Date(order.links_expire * 1000).toISOString();
    out.max_downloads = MAX_DOWNLOADS;
    if (product) out.start_here = product.startHere;
  }
  return json(out, 200, h);
}

/* ------------------------------------------------------------------ */
/* Download links                                                      */
/* ------------------------------------------------------------------ */

/** token = "<file index>.<expiry>.<base64url HMAC-SHA256(DOWNLOAD_SIGNING_KEY, "dl|<order>|<i>|<expiry>")>" */
export async function signFileToken(orderId, i, exp, secret) {
  const sig = await hmac(secret, `dl|${orderId}|${i}|${exp}`);
  return `${i}.${exp}.${b64url(sig)}`;
}

async function orderLinks(env, order) {
  const api = (env.API_ORIGIN || "https://api.oakandscroll.com").replace(/\/+$/, "");
  const links = [];
  for (const f of order.files || []) {
    const token = await signFileToken(order.id, f.i, order.links_expire, env.DOWNLOAD_SIGNING_KEY);
    links.push({ name: f.key, url: `${api}/api/dl/${order.id}/${token}` });
  }
  return links;
}

export async function fileDownload(orderId, token, request, env) {
  if (!env.ORDERS || !env.DOWNLOAD_SIGNING_KEY) return json({ error: "not_configured" }, 503);
  const m = /^(\d{1,2})\.(\d{9,11})\.([A-Za-z0-9_-]{43})$/.exec(token);
  if (!ORDER_RE.test(orderId) || !m) return json({ error: "invalid_link" }, 403);
  const [, i, exp] = m;
  // Signature before anything else, so a forged link learns nothing about orders or expiry.
  const expected = await signFileToken(orderId, Number(i), Number(exp), env.DOWNLOAD_SIGNING_KEY);
  if (!timingSafeEqual(expected, token)) return json({ error: "invalid_link" }, 403);
  const help = "Write to hello@oakandscroll.com and we will send a fresh link.";
  if (Number(exp) <= Math.floor(Date.now() / 1000)) return json({ error: "link_expired", help }, 410);

  const order = await getOrder(env, orderId);
  if (!order) return json({ error: "not_found" }, 404);
  if (order.status === "refunded") return json({ error: "order_refunded" }, 410);
  if (order.status !== "paid") return json({ error: "not_paid" }, 403);
  const file = (order.files || []).find((f) => f.i === Number(i));
  if (!file || Number(exp) !== order.links_expire) return json({ error: "invalid_link" }, 403);

  const countKey = `dlc:${orderId}:${file.i}`;
  const used = parseInt((await env.ORDERS.get(countKey)) || "0", 10);
  if (used >= MAX_DOWNLOADS) return json({ error: "download_limit", help }, 429);

  const product = productFor(order.slug);
  const meta = product && product.files.find((f) => f.key === file.key);
  const body = await getFileBody(env, file.key, meta);
  if (!body) {
    console.error("file missing", file.key);
    return json({ error: "file_unavailable", help }, 503);
  }
  const isHead = request.method === "HEAD";
  if (!isHead) await env.ORDERS.put(countKey, String(used + 1));

  const headers = new Headers({
    "Content-Type": (meta && meta.type) || "application/octet-stream",
    "Content-Disposition": `attachment; filename="${file.key}"; filename*=UTF-8''${encodeURIComponent(file.key)}`,
    "Cache-Control": "private, no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Robots-Tag": "noindex",
    "X-Downloads-Remaining": String(MAX_DOWNLOADS - used - (isHead ? 0 : 1)),
  });
  if (isHead) { if (body.cancel) body.cancel(); return new Response(null, { status: 200, headers }); }
  return new Response(body, { status: 200, headers });
}

/**
 * File bytes. Default: KV namespace FILES. If KNOWDRIVE_TOKEN is set, KnowDrive is tried first
 * (falls back to KV if it fails, since the tokens we can mint today last 2 minutes).
 */
async function getFileBody(env, key, meta) {
  if (env.KNOWDRIVE_TOKEN && env.KNOWDRIVE_BASE) {
    try {
      const base = String(env.KNOWDRIVE_BASE).replace(/\/+$/, "");
      const prefix = (env.KNOWDRIVE_PREFIX || "oakandscroll/templates").replace(/^\/+|\/+$/g, "");
      const res = await fetch(`${base}/v1/files/content?path=${encodeURIComponent(`${prefix}/${key}`)}`, {
        headers: { Authorization: `Bearer ${env.KNOWDRIVE_TOKEN}`, Accept: `${(meta && meta.type) || "*/*"}, application/octet-stream` },
      });
      if (res.ok && res.body) return res.body;
      console.error("knowdrive download failed, using KV", res.status, key);
    } catch (err) {
      console.error("knowdrive download error, using KV", String(err));
    }
  }
  if (!env.FILES) return null;
  return await env.FILES.get(key, { type: "stream" });
}

/* ------------------------------------------------------------------ */
/* Email                                                               */
/* ------------------------------------------------------------------ */

async function sendOrderEmail(env, order, product) {
  if (!env.RESEND_API_KEY) { console.error("RESEND_API_KEY missing"); return false; }
  const links = await orderLinks(env, order);
  const expires = new Date(order.links_expire * 1000).toISOString().slice(0, 10);
  const from = env.ORDERS_FROM || "Oak & Scroll <orders@oakandscroll.com>";
  const name = product.name;

  const rv = env.REVIEWS_ON === "true" && env.DOWNLOAD_SIGNING_KEY ? await reviewLink(env, order) : null;
  const free = order.kind === "review_copy";
  const rvText = !rv ? [] : free ? [
    "Your review", "Thank you for taking our new-store offer. Once you've tried the file, please leave your honest review, good or bad:", rv,
    `It will be shown with the note "${FREE_COPY_LABEL}".`, ""] : [
    "Your review", "Once you've used it for a while, tell other people what you think:", rv, ""];
  const rvHtml = !rv ? "" : `<h2 style="font-size:16px;margin:24px 0 6px">Your review</h2>
<p style="font-family:Arial,sans-serif;font-size:14px;line-height:1.55">${free ? "Thank you for taking our new-store offer. Once you've tried the file, please leave your honest review, good or bad." : "Once you've used it for a while, tell other people what you think."} <a href="${esc(rv)}">Write a review</a>.</p>
${free ? `<p style="font-family:Arial,sans-serif;font-size:13px;color:#5d574c">It will be shown with the note "${esc(FREE_COPY_LABEL)}".</p>` : ""}`;
  const text = [
    free ? `Here is your ${name}, from our new-store review offer.` : `Thank you for buying the ${name}.`, "",
    links.length > 1 ? "Your downloads:" : "Your download:",
    ...links.map((l) => `${l.name}: ${l.url}`), "",
    `Each link works for ${LINK_DAYS} days (until ${expires}) and up to ${MAX_DOWNLOADS} downloads. If you need a fresh link, reply to this email.`, "",
    "Start here", product.startHere, "",
    ...rvText,
    RECEIPT_LINE, "",
    "Questions or a formula that looks wrong? Reply to this email or write to hello@oakandscroll.com.", "",
    FOOTER,
  ].join("\n");

  const btn = (l) => `<p style="margin:0 0 10px"><a href="${esc(l.url)}" style="display:inline-block;background:#14130F;color:#F6F2EA;padding:12px 20px;border-radius:999px;text-decoration:none;font-family:Arial,sans-serif">Download ${esc(l.name)}</a></p>`;
  const html = `<div style="font-family:Georgia,serif;color:#14130F;max-width:560px">
<p style="font-size:18px">${free ? "Here is your" : "Thank you for buying the"} <strong>${esc(name)}</strong>${free ? ", from our new-store review offer" : ""}.</p>
${links.map(btn).join("\n")}
<p style="font-family:Arial,sans-serif;font-size:13px;color:#5d574c">Each link works for ${LINK_DAYS} days (until ${expires}) and up to ${MAX_DOWNLOADS} downloads. If you need a fresh link, reply to this email.</p>
<h2 style="font-size:16px;margin:24px 0 6px">Start here</h2>
<p style="font-family:Arial,sans-serif;font-size:14px;line-height:1.55">${esc(product.startHere)}</p>
${rvHtml}
<p style="font-family:Arial,sans-serif;font-size:13px;color:#5d574c">${esc(RECEIPT_LINE)}</p>
<p style="font-family:Arial,sans-serif;font-size:13px;color:#5d574c">Questions or a formula that looks wrong? Reply to this email or write to hello@oakandscroll.com.</p>
<p style="font-family:Arial,sans-serif;font-size:12px;color:#8a8273">${esc(FOOTER)}</p></div>`;

  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.RESEND_API_KEY}`,
      "Content-Type": "application/json",
      // Resend drops a second send with the same key (24h), covering concurrent webhook deliveries.
      "Idempotency-Key": `order-email/${order.id}`,
    },
    body: JSON.stringify({
      from, to: [order.email], reply_to: "hello@oakandscroll.com",
      subject: `Your download: ${name}`, html, text,
      tags: [{ name: "type", value: "order" }],
    }),
  });
  if (!res.ok) console.error("resend order email failed", res.status, await res.text().catch(() => ""));
  return res.ok;
}

/* ------------------------------------------------------------------ */
/* Stripe API + signatures                                             */
/* ------------------------------------------------------------------ */

function stripeMode(env) { return env.STRIPE_MODE === "live" ? "live" : "test"; }
function stripeConfigured(env) {
  const key = String(env.STRIPE_SECRET_KEY || "");
  // The key must match STRIPE_MODE, so a test deploy can never charge real cards and vice versa.
  return new RegExp(`^(sk|rk)_${stripeMode(env)}_`).test(key);
}

/** fetch against the Stripe REST API with form encoding; retries network errors, 429 and 5xx. */
export async function stripeRequest(env, method, path, params = [], idempotencyKey = null) {
  const qs = new URLSearchParams(params).toString();
  const headers = { Authorization: `Bearer ${env.STRIPE_SECRET_KEY}`, "Stripe-Version": STRIPE_VERSION };
  let url = `https://api.stripe.com/v1${path}`;
  let body;
  if (method === "GET") { if (qs) url += `?${qs}`; } else {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    body = qs;
    if (idempotencyKey) headers["Idempotency-Key"] = idempotencyKey;
  }
  const delay = env.__RETRY_DELAY_MS ?? 300;
  let last = { ok: false, status: 0, data: null };
  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt) await new Promise((r) => setTimeout(r, delay * attempt));
    try {
      const res = await fetch(url, { method, headers, body });
      const data = await res.json().catch(() => null);
      last = { ok: res.ok, status: res.status, data };
      if (res.ok || (res.status < 500 && res.status !== 429)) return last;
    } catch (err) {
      last = { ok: false, status: 0, data: null, error: String(err) };
    }
  }
  return last;
}

/** Returns "ok", "missing", "expired" or "invalid". */
export async function verifyStripeSignature(payload, header, secret, tolerance = 300, now = Math.floor(Date.now() / 1000)) {
  if (!header || !secret) return "missing";
  let t = null; const v1 = [];
  for (const part of String(header).split(",")) {
    const idx = part.indexOf("=");
    if (idx < 1) continue;
    const k = part.slice(0, idx).trim(), v = part.slice(idx + 1).trim();
    if (k === "t" && /^\d{1,12}$/.test(v)) t = v;
    else if (k === "v1" && /^[0-9a-f]{64}$/.test(v)) v1.push(v);
  }
  if (!t || !v1.length) return "invalid";
  const expected = hex(await hmac(secret, `${t}.${payload}`));
  let match = false;
  for (const sig of v1) if (timingSafeEqual(expected, sig)) match = true; // no early exit
  if (!match) return "invalid";
  if (Math.abs(now - Number(t)) > tolerance) return "expired";
  return "ok";
}

/* ------------------------------------------------------------------ */
/* Helpers                                                             */
/* ------------------------------------------------------------------ */

async function getOrder(env, id) { return await env.ORDERS.get(`order:${id}`, "json").catch(() => null); }
async function putOrder(env, order) {
  const opts = order.status === "paid" || order.status === "refunded" || order.status === "review" ? {} : { expirationTtl: UNPAID_TTL };
  await env.ORDERS.put(`order:${order.id}`, JSON.stringify(order), opts);
}

const enc = new TextEncoder();
const keyCache = new Map();
async function hmac(secret, msg) {
  if (!keyCache.has(secret)) {
    keyCache.set(secret, crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]));
  }
  return crypto.subtle.sign("HMAC", await keyCache.get(secret), enc.encode(msg));
}
function hex(buf) { return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join(""); }
function b64url(buf) {
  let bin = "";
  for (const b of new Uint8Array(buf)) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function randomId() { return b64url(crypto.getRandomValues(new Uint8Array(24))); } // 192 bits, 32 chars
export function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}
function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function siteOrigin(env) { return (env.SITE_ORIGIN || "https://oakandscroll.com").replace(/\/+$/, ""); }
function originAllowed(env, origin) {
  const site = siteOrigin(env);
  return origin === site || origin === site.replace("://", "://www.");
}
export function cors(env, origin, methods = "POST, OPTIONS") {
  const site = siteOrigin(env);
  const www = site.replace("://", "://www.");
  return {
    "Access-Control-Allow-Origin": origin === www ? www : site,
    "Access-Control-Allow-Methods": methods,
    "Access-Control-Allow-Headers": "Content-Type",
    Vary: "Origin",
  };
}
function json(data, status = 200, extra = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...extra },
  });
}
function redirect(location, status) {
  return new Response(null, { status, headers: { Location: location, "Cache-Control": "no-store" } });
}


/* ------------------------------------------------------------------ */
/* Meta Conversions API (Purchase), only for buyers who accepted ads    */
/* cookies. Sends the same data the Pixel would: product, amount,       */
/* currency, Meta's browser ids, browser and IP. Never name or email.   */
/* ------------------------------------------------------------------ */

const FBP_RE = /^fb\.\d\.\d{10,16}\.\d{1,24}$/;
const FBC_RE = /^fb\.\d\.\d{10,16}\.[A-Za-z0-9_-]{1,400}$/;

export function adContext(body, request) {
  if (!body || body.ad_consent !== "yes") return null;
  const fbp = typeof body.fbp === "string" && FBP_RE.test(body.fbp) ? body.fbp : null;
  const fbc = typeof body.fbc === "string" && FBC_RE.test(body.fbc) ? body.fbc : null;
  const ua = (request.headers.get("User-Agent") || "").slice(0, 400);
  const ip = request.headers.get("CF-Connecting-IP") || null;
  const ref = request.headers.get("Referer") || "";
  let url = null;
  try { const u = new URL(ref); if (u.hostname.endsWith("oakandscroll.com")) url = u.origin + u.pathname; } catch (e) { url = null; }
  return { consent: "yes", fbp, fbc, ua, ip, url, at: Math.floor(Date.now() / 1000) };
}

export async function sendMetaPurchase(env, order) {
  if (!env.META_CAPI_TOKEN || !env.META_PIXEL_ID) return false;
  const ad = order.ad || {};
  const user = {};
  if (ad.fbp) user.fbp = ad.fbp;
  if (ad.fbc) user.fbc = ad.fbc;
  if (ad.ua) user.client_user_agent = ad.ua;
  if (ad.ip) user.client_ip_address = ad.ip;
  const event = {
    event_name: "Purchase",
    event_time: Math.floor(Date.now() / 1000),
    event_id: `purchase-${order.id}`,
    action_source: "website",
    event_source_url: ad.url || `${siteOrigin(env)}/thanks/`,
    user_data: user,
    custom_data: { currency: String(order.currency || "usd").toUpperCase(), value: orderValue(order), content_ids: [order.slug], content_type: "product", order_id: order.id },
  };
  const body = { data: [event] };
  if (env.META_TEST_EVENT_CODE) body.test_event_code = env.META_TEST_EVENT_CODE;
  try {
    const r = await fetch(`https://graph.facebook.com/${env.META_GRAPH_VERSION || "v26.0"}/${env.META_PIXEL_ID}/events?access_token=${encodeURIComponent(env.META_CAPI_TOKEN)}`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!r.ok) { console.error("meta capi failed", r.status, (await r.text()).slice(0, 300)); return false; }
    return true;
  } catch (e) {
    console.error("meta capi error", String(e));
    return false;
  }
}

// Shared with reviews.js (free review copies use the same orders, links and email sender).
export { getOrder, putOrder, orderLinks, hmac, b64url, randomId, esc, json as shopJson, siteOrigin, FOOTER, LINK_DAYS, MAX_DOWNLOADS };
