# Oak & Scroll API Worker

Cloudflare Worker at `https://api.oakandscroll.com`: newsletter double opt-in, signed downloads, and
direct sales through Stripe Checkout with Managed Payments (Stripe/Link is the seller of record).

## Direct sales flow

1. The product page's buy button (`site/assets/js/checkout.js`) POSTs `{slug, source}` to
   `/api/checkout`. The Worker writes an order (`ORDERS` KV, random 32-char id), then creates a
   Checkout Session (`mode=payment`, `managed_payments[enabled]=true`, `Idempotency-Key: checkout:<order>`)
   and returns `{url}`. A plain HTML form POST gets a 303 instead. 20 attempts per IP per hour.
2. Stripe sends events to `/api/stripe/webhook` (signature checked, 300 s tolerance). The Worker
   retrieves the session fresh, matches it to the order (session id, price, `amount_subtotal`) and
   fulfils only when `payment_status` is `paid`: it stores 30-day download links and emails them
   from `orders@oakandscroll.com` once.
3. The buyer lands on `/thanks/?o=<order>&session_id=<cs_…>`, which polls `/api/order/<order>` and
   shows the download buttons when the order is paid.
4. Each file link `/api/dl/<order>/<token>` is HMAC-signed, valid 30 days, 10 downloads per file.
   A full refund (`charge.refunded`) revokes it; a partial refund only records the amount.

Products, prices and file names live in `src/products.js` (Stripe IDs from `stripe_products.json`).
Stripe API version is pinned in `src/shop.js` (`STRIPE_VERSION`).

## Setup

```sh
cd worker
npx wrangler kv namespace create ORDERS   # paste id into wrangler.toml (binding ORDERS)
npx wrangler kv namespace create FILES    # paste id into wrangler.toml (binding FILES)
bash scripts/upload_files.sh              # puts the 4 paid files into FILES

npx wrangler secret put STRIPE_SECRET_KEY      # see "Stripe key" below
npx wrangler secret put STRIPE_WEBHOOK_SECRET  # signing secret of webhook endpoint we_1Ul8YfPbqEaBV1PIotha6v0T
npm test
```

### Secrets

| Secret | Used for |
| --- | --- |
| `STRIPE_SECRET_KEY` | Creating and reading Checkout Sessions and Charges. Must match `STRIPE_MODE` (`rk_test_`/`sk_test_` for `"test"`), or checkout returns 503. |
| `STRIPE_WEBHOOK_SECRET` | Verifying `Stripe-Signature` on `/api/stripe/webhook` (`whsec_…`). |
| `DOWNLOAD_SIGNING_KEY` | Signing download links (existing). |
| `RESEND_API_KEY` | Order emails (existing; `orders@oakandscroll.com` is on the verified domain). |
| `KNOWDRIVE_TOKEN` | Optional. When set, files are fetched from KnowDrive first and fall back to KV. |

Stripe key: use a restricted key with only **Checkout Sessions: write** and **Charges: read**
(write includes read of sessions). The webhook endpoint already listens for
`checkout.session.completed`, `checkout.session.async_payment_succeeded`,
`checkout.session.async_payment_failed`, `checkout.session.expired` and `charge.refunded`.

### Going live

1. Activate Managed Payments in live mode; create the 4 live products with tax code `txcd_10503000`.
2. Put the live price IDs in `src/products.js` (`price.live`).
3. Create the live webhook endpoint (same URL and events); set `STRIPE_WEBHOOK_SECRET` and a live
   restricted `STRIPE_SECRET_KEY`; set `STRIPE_MODE = "live"` in `wrangler.toml`.
4. Deploy, buy one product with a real card, refund it, confirm the link stops working.

## Tests

`npm test` runs `test/checkout.test.mjs` (Node 20+, no dependencies; Stripe, Resend and KV are mocked).
