// Run: node --test test/   (from worker/). No dependencies: fetch, KV and Resend are mocked.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import worker from "../src/index.js";
import { signFileToken, STRIPE_VERSION } from "../src/shop.js";

const API = "https://api.oakandscroll.com";
const SITE = "https://oakandscroll.com";
const WHSEC = "whsec_test_secret_123";

/* ---------------- mocks ---------------- */

class MockKV {
  constructor(log, name) { this.map = new Map(); this.log = log; this.name = name; }
  async get(key, opt) {
    const type = typeof opt === "string" ? opt : opt && opt.type;
    if (!this.map.has(key)) return null;
    const v = this.map.get(key);
    if (type === "json") return JSON.parse(v);
    if (type === "stream") return new Blob([v]).stream();
    return v;
  }
  async put(key, value) { this.log.push(`kv.put ${this.name} ${key}`); this.map.set(key, value); }
  async delete(key) { this.map.delete(key); }
  async list({ prefix = "" } = {}) { return { keys: [...this.map.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })), list_complete: true }; }
}

let env, log, stripe, emails, failNextStripe;

function setup() {
  log = [];
  emails = [];
  failNextStripe = 0;
  stripe = { sessions: new Map(), charges: new Map(), calls: [], counter: 0 };
  env = {
    SITE_ORIGIN: SITE, API_ORIGIN: API, STRIPE_MODE: "test",
    STRIPE_SECRET_KEY: "sk_test_abc", STRIPE_WEBHOOK_SECRET: WHSEC,
    DOWNLOAD_SIGNING_KEY: "dl-signing-key-0123456789abcdef0123456789", RESEND_API_KEY: "re_test",
    ORDERS: new MockKV(log, "ORDERS"), FILES: new MockKV(log, "FILES"), __RETRY_DELAY_MS: 0,
  };
  env.FILES.map.set("debt-payoff-tracker.xlsx", "XLSX-BYTES");
  env.FILES.map.set("debt-free-kit.zip", "ZIP-BYTES");

  globalThis.fetch = async (input, init = {}) => {
    const url = new URL(typeof input === "string" ? input : input.url);
    const headers = new Headers(init.headers || {});
    if (url.host === "api.stripe.com") {
      const call = { method: init.method || "GET", path: url.pathname, query: url.searchParams, body: new URLSearchParams(init.body || ""), headers };
      stripe.calls.push(call);
      log.push(`stripe ${call.method} ${call.path}`);
      if (failNextStripe > 0) { failNextStripe--; return Response.json({ error: { type: "api_error" } }, { status: 500 }); }
      if (call.method === "POST" && url.pathname === "/v1/checkout/sessions") {
        const key = headers.get("Idempotency-Key");
        const existing = [...stripe.sessions.values()].find((s) => s._idem === key);
        if (existing) return Response.json(existing);
        const id = `cs_test_a1${String(++stripe.counter).padStart(10, "0")}`;
        const s = {
          id, object: "checkout.session", url: `https://checkout.stripe.com/c/pay/${id}`, _idem: key,
          client_reference_id: call.body.get("client_reference_id"),
          metadata: { slug: call.body.get("metadata[slug]"), order_id: call.body.get("metadata[order_id]") },
          _promo: call.body.get("discounts[0][promotion_code]"),
          payment_status: "unpaid", status: "open", amount_subtotal: null, currency: "usd", payment_intent: null,
          customer_details: null, line_items: { data: [{ price: { id: call.body.get("line_items[0][price]") }, quantity: 1 }] },
        };
        stripe.sessions.set(id, s);
        return Response.json(s);
      }
      let m = url.pathname.match(/^\/v1\/checkout\/sessions\/(.+)$/);
      if (m) return stripe.sessions.has(m[1]) ? Response.json(stripe.sessions.get(m[1])) : Response.json({ error: {} }, { status: 404 });
      if (url.pathname === "/v1/checkout/sessions") {
        const pi = url.searchParams.get("payment_intent");
        return Response.json({ data: [...stripe.sessions.values()].filter((s) => s.payment_intent === pi) });
      }
      m = url.pathname.match(/^\/v1\/charges\/(.+)$/);
      if (m) return Response.json(stripe.charges.get(m[1]));
      return Response.json({ error: {} }, { status: 404 });
    }
    if (url.host === "api.resend.com") {
      emails.push({ body: JSON.parse(init.body), idem: headers.get("Idempotency-Key") });
      return Response.json({ id: "email_1" });
    }
    throw new Error(`unexpected fetch ${url}`);
  };
}
beforeEach(setup);

/* ---------------- helpers ---------------- */

const call = (path, init) => worker.fetch(new Request(`${API}${path}`, init), env, { waitUntil() {} });

async function startCheckout(slug = "debt-payoff-tracker", headers = {}) {
  const res = await call("/api/checkout", {
    method: "POST",
    headers: { "Content-Type": "application/json", Origin: SITE, "CF-Connecting-IP": "1.2.3.4", ...headers },
    body: JSON.stringify({ slug, source: "/debt-payoff-tracker/" }),
  });
  const body = await res.json();
  const create = stripe.calls.filter((c) => c.method === "POST").at(-1);
  const orderId = create && create.body.get("client_reference_id");
  return { res, body, orderId, sessionId: orderId && JSON.parse(env.ORDERS.map.get(`order:${orderId}`)).session_id };
}

function sign(payload, t = Math.floor(Date.now() / 1000), secret = WHSEC) {
  const sig = createHmac("sha256", secret).update(`${t}.${payload}`).digest("hex");
  return `t=${t},v1=${sig}`;
}
let evtN = 0;
async function webhook(type, objectId, { id = `evt_${++evtN}`, header, livemode = false } = {}) {
  const payload = JSON.stringify({ id, type, livemode, data: { object: { id: objectId } } });
  return call("/api/stripe/webhook", { method: "POST", headers: { "Stripe-Signature": header || sign(payload) }, body: payload });
}
function markPaid(sessionId, extra = {}) {
  Object.assign(stripe.sessions.get(sessionId), {
    payment_status: "paid", status: "complete", amount_subtotal: 1900, amount_total: 2147,
    payment_intent: "pi_123", customer_details: { email: "buyer@example.com", name: "Pat Buyer" }, ...extra,
  });
}
const order = (id) => JSON.parse(env.ORDERS.map.get(`order:${id}`));

async function paidOrder() {
  const c = await startCheckout();
  markPaid(c.sessionId);
  const r = await webhook("checkout.session.completed", c.sessionId);
  assert.equal(r.status, 200);
  const o = await (await call(`/api/order/${c.orderId}?session_id=${c.sessionId}`)).json();
  return { ...c, links: o.links };
}

/* ---------------- checkout ---------------- */

test("checkout creates the order before the session, with idempotency key and managed payments", async () => {
  const { res, body, orderId, sessionId } = await startCheckout();
  assert.equal(res.status, 200);
  assert.match(body.url, /^https:\/\/checkout\.stripe\.com\//);
  assert.match(orderId, /^[A-Za-z0-9_-]{32}$/);

  const orderPut = log.indexOf(`kv.put ORDERS order:${orderId}`);
  const stripePost = log.indexOf("stripe POST /v1/checkout/sessions");
  assert.ok(orderPut >= 0 && orderPut < stripePost, "order written before Stripe call");

  const c = stripe.calls[0];
  assert.equal(c.headers.get("Idempotency-Key"), `checkout:${orderId}`);
  assert.equal(c.headers.get("Stripe-Version"), STRIPE_VERSION);
  assert.equal(c.body.get("mode"), "payment");
  assert.equal(c.body.get("managed_payments[enabled]"), "true");
  assert.equal(c.body.get("line_items[0][price]"), "price_1Ul8YVPbqEaBV1PIwzU3G2am");
  assert.equal(c.body.get("line_items[0][quantity]"), "1");
  assert.equal(c.body.get("metadata[order_id]"), orderId);
  assert.equal(c.body.get("metadata[slug]"), "debt-payoff-tracker");
  assert.equal(c.body.get("success_url"), `${SITE}/thanks/?o=${orderId}&session_id={CHECKOUT_SESSION_ID}`);
  assert.equal(c.body.get("cancel_url"), `${SITE}/debt-payoff-tracker/`);
  assert.equal(c.body.get("payment_method_types[0]"), null);
  assert.equal(c.body.get("automatic_tax[enabled]"), null);

  const o = order(orderId);
  assert.equal(o.status, "pending");
  assert.equal(o.session_id, sessionId);
  assert.equal(o.amount, 1900);
});

test("a retried session create for the same order reuses the idempotency key", async () => {
  failNextStripe = 1;
  const { res, orderId } = await startCheckout();
  assert.equal(res.status, 200);
  const posts = stripe.calls.filter((c) => c.method === "POST");
  assert.equal(posts.length, 2);
  assert.equal(posts[0].headers.get("Idempotency-Key"), `checkout:${orderId}`);
  assert.equal(posts[1].headers.get("Idempotency-Key"), `checkout:${orderId}`);
  assert.equal([...env.ORDERS.map.keys()].filter((k) => k.startsWith("order:")).length, 1);
  assert.equal(stripe.sessions.size, 1);
});

test("plain HTML form POST gets a 303 to Checkout", async () => {
  const res = await call("/api/checkout", {
    method: "POST", headers: { Origin: SITE, "Content-Type": "application/x-www-form-urlencoded" },
    body: "slug=debt-free-kit&source=%2Ftemplates%2Fdebt-free-kit%2F",
  });
  assert.equal(res.status, 303);
  assert.match(res.headers.get("Location"), /^https:\/\/checkout\.stripe\.com\//);
});

test("checkout rejects unknown slugs, foreign origins, mismatched keys and rate-limits per IP", async () => {
  assert.equal((await startCheckout("not-a-product")).res.status, 400);
  assert.equal((await startCheckout("debt-payoff-tracker", { Origin: "https://evil.example" })).res.status, 403);
  env.STRIPE_SECRET_KEY = "sk_live_xyz";
  assert.equal((await startCheckout("debt-payoff-tracker", { "CF-Connecting-IP": "9.9.9.9" })).res.status, 503);
  env.STRIPE_SECRET_KEY = "sk_test_abc";
  for (let i = 0; i < 19; i++) assert.equal((await startCheckout("debt-payoff-tracker", { "CF-Connecting-IP": "5.5.5.5" })).res.status, 200);
  assert.equal((await startCheckout("debt-payoff-tracker", { "CF-Connecting-IP": "5.5.5.5" })).res.status, 200);
  assert.equal((await startCheckout("debt-payoff-tracker", { "CF-Connecting-IP": "5.5.5.5" })).res.status, 429);
});

/* ---------------- webhook ---------------- */

test("webhook signature: valid accepted, invalid and expired rejected, multiple v1 supported", async () => {
  const payload = JSON.stringify({ id: "evt_sig", type: "ping", livemode: false, data: { object: {} } });
  const post = (h) => call("/api/stripe/webhook", { method: "POST", headers: h ? { "Stripe-Signature": h } : {}, body: payload });
  assert.equal((await post(sign(payload))).status, 200);
  assert.equal((await post(sign(payload, undefined, "whsec_wrong"))).status, 400);
  assert.equal((await post(null)).status, 400);
  const old = Math.floor(Date.now() / 1000) - 301;
  const expired = await post(sign(payload, old));
  assert.equal(expired.status, 400);
  assert.equal((await expired.json()).reason, "expired");
  // Rolled secret: one stale v1 plus the right one.
  const good = sign(payload);
  const t = good.split(",")[0];
  assert.equal((await post(`${t},v1=${"0".repeat(64)},${good.split(",")[1]}`)).status, 200);
  // Tampered body
  const res = await call("/api/stripe/webhook", { method: "POST", headers: { "Stripe-Signature": sign(payload) }, body: payload.replace("ping", "pong") });
  assert.equal(res.status, 400);
});

test("paid session fulfils once: duplicate and follow-up events do not double-email", async () => {
  const c = await startCheckout();
  markPaid(c.sessionId);
  const first = await webhook("checkout.session.completed", c.sessionId, { id: "evt_dup" });
  assert.equal(first.status, 200);
  assert.equal(order(c.orderId).status, "paid");
  assert.equal(emails.length, 1);
  const mail = emails[0];
  assert.equal(mail.body.from, "Oak & Scroll <orders@oakandscroll.com>");
  assert.deepEqual(mail.body.to, ["buyer@example.com"]);
  assert.equal(mail.idem, `order-email/${c.orderId}`);
  assert.match(mail.body.text, /Debt Payoff Tracker/);
  assert.match(mail.body.text, new RegExp(`${API}/api/dl/${c.orderId}/0\\.`));
  assert.match(mail.body.text, /Start here/);
  assert.match(mail.body.text, /815 Safari Rd\., Millgrove, Ontario L8B 1A4, Canada · hello@oakandscroll\.com/);
  assert.match(mail.body.text, /receipt comes separately from Stripe\/Link, the seller of record/);

  const again = await webhook("checkout.session.completed", c.sessionId, { id: "evt_dup" });
  assert.equal((await again.json()).duplicate, true);
  await webhook("checkout.session.async_payment_succeeded", c.sessionId);
  assert.equal(emails.length, 1);
  // Session retrieved fresh, with line items.
  const get = stripe.calls.find((x) => x.method === "GET" && x.path === `/v1/checkout/sessions/${c.sessionId}`);
  assert.equal(get.query.get("expand[]"), "line_items");
});

test("an older non-final event after paid does not downgrade the order", async () => {
  const c = await paidOrder();
  await webhook("checkout.session.async_payment_failed", c.sessionId);
  await webhook("checkout.session.expired", c.sessionId);
  stripe.sessions.get(c.sessionId).payment_status = "unpaid";
  await webhook("checkout.session.completed", c.sessionId);
  assert.equal(order(c.orderId).status, "paid");
  assert.equal(emails.length, 1);
});

test("webhook before the order exists returns 500 so Stripe retries, then succeeds", async () => {
  const c = await startCheckout();
  markPaid(c.sessionId);
  const saved = env.ORDERS.map.get(`order:${c.orderId}`);
  env.ORDERS.map.delete(`order:${c.orderId}`);
  const r1 = await webhook("checkout.session.completed", c.sessionId, { id: "evt_early" });
  assert.equal(r1.status, 500);
  assert.equal(env.ORDERS.map.has("evt:evt_early"), false);
  env.ORDERS.map.set(`order:${c.orderId}`, saved);
  const r2 = await webhook("checkout.session.completed", c.sessionId, { id: "evt_early" });
  assert.equal(r2.status, 200);
  assert.equal(order(c.orderId).status, "paid");
});

test("async payment: completed unpaid -> processing, async_payment_succeeded -> paid", async () => {
  const c = await startCheckout();
  Object.assign(stripe.sessions.get(c.sessionId), { status: "complete", payment_status: "unpaid", amount_subtotal: 1900, customer_details: { email: "a@example.com" } });
  await webhook("checkout.session.completed", c.sessionId);
  assert.equal(order(c.orderId).status, "processing");
  assert.equal(emails.length, 0);
  const st = await (await call(`/api/order/${c.orderId}?session_id=${c.sessionId}`)).json();
  assert.equal(st.status, "processing");
  assert.deepEqual(st.links, []);
  markPaid(c.sessionId);
  await webhook("checkout.session.async_payment_succeeded", c.sessionId);
  assert.equal(order(c.orderId).status, "paid");
  assert.equal(emails.length, 1);
});

test("async payment failure and expiry mark the order", async () => {
  const a = await startCheckout();
  await webhook("checkout.session.async_payment_failed", a.sessionId);
  assert.equal(order(a.orderId).status, "failed");
  const b = await startCheckout();
  await webhook("checkout.session.expired", b.sessionId);
  assert.equal(order(b.orderId).status, "expired");
});

test("amount mismatch is not fulfilled", async () => {
  const c = await startCheckout();
  markPaid(c.sessionId, { amount_subtotal: 100 });
  await webhook("checkout.session.completed", c.sessionId);
  assert.equal(order(c.orderId).status, "review");
  assert.equal(emails.length, 0);
});

test("full refund revokes downloads; partial refund keeps them", async () => {
  const c = await paidOrder();
  assert.equal((await call(new URL(c.links[0].url).pathname)).status, 200);

  stripe.charges.set("ch_1", { id: "ch_1", payment_intent: "pi_123", refunded: false, amount_refunded: 500 });
  await webhook("charge.refunded", "ch_1");
  assert.equal(order(c.orderId).status, "paid");

  stripe.charges.set("ch_1", { id: "ch_1", payment_intent: "pi_123", refunded: true, amount_refunded: 1900 });
  const r = await webhook("charge.refunded", "ch_1");
  assert.equal(r.status, 200);
  assert.equal(order(c.orderId).status, "refunded");
  const dl = await call(new URL(c.links[0].url).pathname);
  assert.equal(dl.status, 410);
  const st = await (await call(`/api/order/${c.orderId}?session_id=${c.sessionId}`)).json();
  assert.equal(st.status, "refunded");
  assert.deepEqual(st.links, []);
  // A late completed event must not resurrect it.
  await webhook("checkout.session.completed", c.sessionId);
  assert.equal(order(c.orderId).status, "refunded");
});

test("refund lookup falls back to listing sessions by payment_intent", async () => {
  const c = await paidOrder();
  env.ORDERS.map.delete("pi:pi_123");
  stripe.charges.set("ch_2", { id: "ch_2", payment_intent: "pi_123", refunded: true, amount_refunded: 1900 });
  await webhook("charge.refunded", "ch_2");
  assert.equal(order(c.orderId).status, "refunded");
});

/* ---------------- downloads ---------------- */

test("download link streams the file, counts to 10, rejects tampering and expiry", async () => {
  const c = await paidOrder();
  const path = new URL(c.links[0].url).pathname;
  const res = await call(path);
  assert.equal(res.status, 200);
  assert.equal(await res.text(), "XLSX-BYTES");
  assert.match(res.headers.get("Content-Disposition"), /^attachment; filename="debt-payoff-tracker\.xlsx"/);
  assert.equal((await call(path, { method: "HEAD" })).status, 200); // HEAD not counted
  for (let i = 0; i < 9; i++) assert.equal((await call(path)).status, 200);
  assert.equal((await call(path)).status, 429);

  // Tampered: different signature char, different file index, different order id.
  const last = path.at(-1) === "A" ? "B" : "A";
  assert.equal((await call(path.slice(0, -1) + last)).status, 403);
  assert.equal((await call(path.replace("/0.", "/1."))).status, 403);
  const otherOrder = "x".repeat(32);
  assert.equal((await call(path.replace(c.orderId, otherOrder))).status, 403);

  // Expired: a correctly signed link whose expiry has passed.
  const past = Math.floor(Date.now() / 1000) - 10;
  const o = order(c.orderId); o.links_expire = past; env.ORDERS.map.set(`order:${c.orderId}`, JSON.stringify(o));
  const tok = await signFileToken(c.orderId, 0, past, env.DOWNLOAD_SIGNING_KEY);
  assert.equal((await call(`/api/dl/${c.orderId}/${tok}`)).status, 410);
});

test("links are valid for 30 days", async () => {
  const c = await paidOrder();
  const exp = order(c.orderId).links_expire;
  const days = (exp - Date.now() / 1000) / 86400;
  assert.ok(days > 29.9 && days <= 30.01, `expiry ${days} days`);
});

/* ---------------- order endpoint ---------------- */

test("order endpoint requires the matching session_id", async () => {
  const c = await paidOrder();
  assert.equal((await call(`/api/order/${c.orderId}`)).status, 404);
  assert.equal((await call(`/api/order/${c.orderId}?session_id=cs_test_a1zzzzzzzzzz`)).status, 404);
  const other = await startCheckout();
  assert.equal((await call(`/api/order/${c.orderId}?session_id=${other.sessionId}`)).status, 404);
  const ok = await call(`/api/order/${c.orderId}?session_id=${c.sessionId}`, { headers: { Origin: SITE } });
  assert.equal(ok.status, 200);
  assert.equal(ok.headers.get("Access-Control-Allow-Origin"), SITE);
  const body = await ok.json();
  assert.equal(body.status, "paid");
  assert.equal(body.product.slug, "debt-payoff-tracker");
  assert.equal(body.links.length, 1);
  assert.equal(body.email_sent, true);
  assert.equal(JSON.stringify(body).includes("buyer@example.com"), false);
});


/* ---------------- review offer + reviews ---------------- */

function offerOn() { Object.assign(env, { REVIEWS_ON: "true", REVIEW_OFFER_ON: "true", REVIEW_CODE: "FIRST50", REVIEW_PROMO_TEST: "promo_test_1", ADMIN_TOKEN: "admin-secret-token" }); }
async function codeCheckout(code, slug = "debt-payoff-tracker") {
  const res = await call("/api/checkout", { method: "POST", headers: { "Content-Type": "application/json", Origin: SITE, "CF-Connecting-IP": "5.6.7.8" },
    body: JSON.stringify({ slug, source: "/debt-payoff-tracker/", code }) });
  const create = stripe.calls.filter((c) => c.method === "POST").at(-1);
  const orderId = create && create.body.get("client_reference_id");
  return { res, body: await res.json(), orderId, create };
}
async function freeCopy() {
  offerOn();
  const c = await codeCheckout("first50");
  const sid = order(c.orderId).session_id;
  Object.assign(stripe.sessions.get(sid), { payment_status: "no_payment_required", status: "complete", amount_subtotal: 1900, amount_total: 0,
    payment_intent: null, customer_details: { email: "reviewer@example.com", name: "Dana Rivers" } });
  assert.equal((await webhook("checkout.session.completed", sid)).status, 200);
  return { ...c, sid };
}
const reviewUrl = () => { const m = /https:\/\/oakandscroll\.com\/review\/\?o=([A-Za-z0-9_-]{32})&t=([A-Za-z0-9_-]{43})/.exec(emails.at(-1).body.text); return m && { o: m[1], t: m[2] }; };
const admin = (path, init = {}) => call(path, { ...init, headers: { Authorization: "Bearer admin-secret-token", "Content-Type": "application/json", ...(init.headers || {}) } });

test("review code applies the Stripe promotion code and marks the order", async () => {
  offerOn();
  const c = await codeCheckout("FIRST50");
  assert.equal(c.res.status, 200);
  assert.equal(c.create.body.get("discounts[0][promotion_code]"), "promo_test_1");
  assert.equal(order(c.orderId).kind, "review_copy");
});

test("wrong code, offer off, or a non-offer product is refused before Stripe", async () => {
  offerOn();
  assert.equal((await codeCheckout("NOPE")).res.status, 400);
  assert.equal((await codeCheckout("FIRST50", "expense-tracker")).body.error, "invalid_code");
  env.REVIEW_OFFER_ON = "false";
  assert.equal((await codeCheckout("FIRST50")).body.error, "invalid_code");
  assert.equal(stripe.calls.filter((c) => c.method === "POST").length, 0);
});

test("a 100%-off session fulfils like a sale: email with download, review link and free-copy note; value 0", async () => {
  const c = await freeCopy();
  const o = order(c.orderId);
  assert.equal(o.status, "paid");
  assert.ok(env.ORDERS.map.has(`rvcopy:${c.orderId}`));
  const mail = emails.at(-1).body;
  assert.match(mail.text, /new-store review offer/);
  assert.match(mail.text, /Received a free copy in exchange for an honest review/);
  assert.ok(reviewUrl());
  const st = await (await call(`/api/order/${c.orderId}?session_id=${c.sid}`)).json();
  assert.equal(st.value, 0);
  assert.equal(st.links.length, 1);
});

test("paid buyers get a review link without the free-copy note", async () => {
  env.REVIEWS_ON = "true";
  await paidOrder();
  const t = emails.at(-1).body.text;
  assert.ok(reviewUrl());
  assert.doesNotMatch(t, /free copy/);
});

test("review: submit -> pending (hidden) -> approve -> public with disclosure; one per order; admin needs token", async () => {
  await freeCopy();
  const { o, t } = reviewUrl();
  const ctx = await (await call(`/api/review/context?o=${o}&t=${t}`)).json();
  assert.equal(ctx.free_copy, true);
  const bad = await call("/api/review", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ o, t: "x".repeat(43), rating: 5, body: "x".repeat(30), name: "A" }) });
  assert.equal(bad.status, 404);
  const ok = await call("/api/review", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ o, t, rating: 4, title: "Clear", body: "Logged three payments and the date moved as expected.", name: "dana rivers", location: "Ontario" }) });
  assert.equal(ok.status, 200);
  const again = await call("/api/review", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ o, t, rating: 1, body: "y".repeat(30), name: "D" }) });
  assert.equal(again.status, 409);
  let pub = await (await call("/api/reviews?product=debt-payoff-tracker-canada")).json();
  assert.equal(pub.count, 0);
  assert.equal((await call("/api/admin/reviews")).status, 401);
  const list = await (await admin("/api/admin/reviews")).json();
  assert.equal(list.reviews[0].order_email, "reviewer@example.com");
  assert.equal(list.reviews[0].name, "Dana R.");
  assert.equal((await admin(`/api/admin/reviews/${list.reviews[0].id}`, { method: "POST", body: JSON.stringify({ action: "approve" }) })).status, 200);
  pub = await (await call("/api/reviews?product=debt-payoff-tracker")).json();
  assert.equal(pub.count, 1);
  assert.equal(pub.average, 4);
  assert.equal(pub.reviews[0].label, "Received a free copy in exchange for an honest review");
  assert.equal(pub.reviews[0].verified, true);
  assert.equal(pub.reviews[0].email, undefined);
});

test("reminder goes once, 5 days after a review copy, and not after a review", async () => {
  const c = await freeCopy();
  const o = order(c.orderId);
  o.paid_at = new Date(Date.now() - 6 * 86400000).toISOString();
  env.ORDERS.map.set(`order:${c.orderId}`, JSON.stringify(o));
  const before = emails.length;
  const ctx = { waitUntil(p) { this.p = p; } };
  await worker.scheduled({}, env, ctx); await ctx.p;
  assert.equal(emails.length, before + 1);
  assert.match(emails.at(-1).body.subject, /review/);
  await worker.scheduled({}, env, ctx); await ctx.p;
  assert.equal(emails.length, before + 1);
});
