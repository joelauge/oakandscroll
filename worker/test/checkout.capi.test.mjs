import test from "node:test";
import assert from "node:assert/strict";
import { adContext, sendMetaPurchase } from "../src/shop.js";

const req = (h) => ({ headers: new Map(Object.entries(h)) });

test("adContext: nothing without consent", () => {
  assert.equal(adContext({ fbp: "fb.1.1700000000000.123" }, req({})), null);
});

test("adContext: keeps valid Meta ids, drops junk, strips query from URL", () => {
  const a = adContext({ ad_consent: "yes", fbp: "fb.1.1700000000000.123456", fbc: "<script>" },
    req({ "User-Agent": "UA", "CF-Connecting-IP": "1.2.3.4", Referer: "https://oakandscroll.com/templates/debt-payoff-tracker/?utm_source=meta" }));
  assert.equal(a.fbp, "fb.1.1700000000000.123456");
  assert.equal(a.fbc, null);
  assert.equal(a.url, "https://oakandscroll.com/templates/debt-payoff-tracker/");
});

test("sendMetaPurchase: event id matches the browser, no name/email", async () => {
  let sent;
  globalThis.fetch = async (url, init) => { sent = { url, body: JSON.parse(init.body) }; return { ok: true, text: async () => "" }; };
  const ok = await sendMetaPurchase({ META_CAPI_TOKEN: "t", META_PIXEL_ID: "1519750626714659" },
    { id: "abc", slug: "debt-payoff-tracker", amount: 1900, currency: "usd", email: "x@y.z", name: "N", ad: { fbp: "fb.1.1.1", ua: "UA", ip: "1.2.3.4" } });
  assert.ok(ok);
  const e = sent.body.data[0];
  assert.equal(e.event_id, "purchase-abc");
  assert.equal(e.custom_data.value, 19);
  assert.equal(e.custom_data.currency, "USD");
  assert.ok(!JSON.stringify(e).includes("x@y.z"));
  assert.ok(sent.url.includes("/v26.0/1519750626714659/events"));
});

test("sendMetaPurchase: skips without token", async () => {
  assert.equal(await sendMetaPurchase({}, { id: "a", amount: 1900, ad: {} }), false);
});
