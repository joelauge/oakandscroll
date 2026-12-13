import test from "node:test";
import assert from "node:assert/strict";
import { paidAmountOk } from "../src/shop.js";

const order = { slug: "debt-payoff-tracker", amount: 1900, currency: "usd" };
test("USD subtotal matches", () => assert.equal(paidAmountOk({ currency: "usd", amount_subtotal: 1900 }, order), true));
test("USD subtotal wrong", () => assert.equal(paidAmountOk({ currency: "usd", amount_subtotal: 1500 }, order), false));
test("fixed CAD price accepted", () => assert.equal(paidAmountOk({ currency: "cad", amount_subtotal: 2600 }, order), true));
test("other CAD amount refused", () => assert.equal(paidAmountOk({ currency: "cad", amount_subtotal: 1900 }, order), false));
test("adaptive pricing uses the USD source amount", () =>
  assert.equal(paidAmountOk({ currency: "eur", amount_subtotal: 1750, currency_conversion: { amount_subtotal: 1900 } }, order), true));
test("currency without a fixed price refused", () => assert.equal(paidAmountOk({ currency: "gbp", amount_subtotal: 1500 }, order), false));
test("catalog template has no CAD price", () =>
  assert.equal(paidAmountOk({ currency: "cad", amount_subtotal: 699 }, { slug: "expense-tracker", amount: 499, currency: "usd" }), false));
