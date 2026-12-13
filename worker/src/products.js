/**
 * Products sold directly through Stripe Checkout (Managed Payments).
 *
 * To add a product: create it in Stripe with an eligible tax code (txcd_10503000 for these),
 * add an entry here with its price id per mode, upload its file(s) with scripts/upload_files.sh,
 * and give its page a [data-checkout-buy data-slug="…"] button.
 *
 * `amount` is the pre-tax unit amount in cents. The webhook checks it against the Checkout
 * Session's amount_subtotal before fulfilling, so keep it in step with the Stripe price.
 * `price.live` stays null until live-mode prices exist; checkout refuses a slug whose price for
 * the current STRIPE_MODE is missing.
 */
import { CATALOG_PRODUCTS } from "./catalog_products.js";

const XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
const ZIP = "application/zip";

const TRACKER_START = "Open the file in Excel 2016 or later, or in Google Sheets (File, then Import, then Upload; the first import takes about a minute). Start on the Start Here sheet, then list each debt on Debts with its balance, rate and minimum payment. Pick Snowball, Avalanche or your own order on Payoff Plan, and from then on record each payment on Payment Log; the Dashboard shows your debt-free date from what you actually paid.";
const KIT_START = "Unzip the download first. Open 00, the contents workbook, to see what each file does, then start with 01, the Debt Payoff Tracker: go to its Start Here sheet and list each debt on Debts. Use 02 to see what a single credit card costs you at different payments, 03 to set aside money for irregular bills, and 04 to plan each paycheck so the extra payment in the tracker is money you actually have. Every file opens in Excel 2016 or later and in Google Sheets.";

export const PRODUCTS = {
  "debt-payoff-tracker": {
    name: "Debt Payoff Tracker (General edition, US)",
    page: "/debt-payoff-tracker/",
    amount: 1900,
    amounts: { cad: 2600 }, // fixed CAD price (Stripe currency_options); Canadian buyers are charged this
    currency: "usd",
    price: { test: "price_1Ul8YVPbqEaBV1PIwzU3G2am", live: "price_1Ul9FePhCfAzY5stDGCLlVIz" },
    files: [{ key: "debt-payoff-tracker.xlsx", type: XLSX }],
    startHere: TRACKER_START,
  },
  "debt-payoff-tracker-canada": {
    name: "Debt Payoff Tracker (Canada edition)",
    page: "/debt-payoff-tracker/?edition=canada",
    amount: 1900,
    amounts: { cad: 2600 }, // fixed CAD price (Stripe currency_options); Canadian buyers are charged this
    currency: "usd",
    price: { test: "price_1Ul8YWPbqEaBV1PID7JfWmID", live: "price_1Ul9FePhCfAzY5stzyt23JbL" },
    files: [{ key: "debt-payoff-tracker-canada.xlsx", type: XLSX }],
    startHere: TRACKER_START,
  },
  "debt-free-kit": {
    name: "Debt-Free Kit (General edition, US)",
    page: "/templates/debt-free-kit/",
    amount: 3400,
    amounts: { cad: 4600 },
    currency: "usd",
    price: { test: "price_1Ul8YWPbqEaBV1PIDzOpsx9u", live: "price_1Ul9FePhCfAzY5steCPzaOzq" },
    files: [{ key: "debt-free-kit.zip", type: ZIP }],
    startHere: KIT_START,
  },
  "debt-free-kit-canada": {
    name: "Debt-Free Kit (Canada edition)",
    page: "/templates/debt-free-kit-canada/",
    amount: 3400,
    amounts: { cad: 4600 },
    currency: "usd",
    price: { test: "price_1Ul8YXPbqEaBV1PIgnmvlxUw", live: "price_1Ul9FePhCfAzY5styD1jhpE5" },
    files: [{ key: "debt-free-kit-canada.zip", type: ZIP }],
    startHere: KIT_START.replace("plan each paycheck", "plan each paycheque"),
  },
};

export function productFor(slug) {
  // Hand-built hero products first; then catalog templates released by scripts/release_catalog.py.
  if (Object.prototype.hasOwnProperty.call(PRODUCTS, slug)) return PRODUCTS[slug];
  return Object.prototype.hasOwnProperty.call(CATALOG_PRODUCTS, slug) ? CATALOG_PRODUCTS[slug] : null;
}
