"""Analyse pricing/sample.csv and the shop table; write charts + analysis_results.txt."""
import pathlib, json
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).parent
d = pd.read_csv(HERE / "sample.csv")
out = []
P = lambda *a: out.append(" ".join(str(x) for x in a))

# palette (validated default instance from the dataviz skill)
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.6, "axes.axisbelow": True, "figure.dpi": 150})

bands = [0, 3, 6, 10, 15, 25, 1000]
labels = ["<$3", "$3-6", "$6-10", "$10-15", "$15-25", "$25+"]
d["band"] = pd.cut(d.price_usd, bands, labels=labels, right=False)
d["shop_tier"] = pd.cut(d.shop_sales.fillna(-1), [-2, 0, 1000, 10000, 1e9],
                        labels=["unknown", "new (<1k sales)", "mid (1k-10k)", "large (10k+)"])
d["rev_proxy"] = d.item_reviews * d.price_usd
d["age_rank"] = d.listing_id.rank(pct=True)  # listing IDs are issued in time order

P("N listings:", len(d), "| with item review count:", d.item_reviews.notna().sum(),
  "| shops:", d.shop.nunique())
P("Listing type counts:", d.listing_type.value_counts().to_dict())
P("Category counts:", d.category.value_counts().to_dict())
P("Shop tier counts:", d.shop_tier.value_counts().to_dict())

P("\n== Price distribution (all, USD) ==")
P(d.price_usd.describe().round(2).to_dict())
P("by band:", d.band.value_counts().sort_index().to_dict())
s = d[d.listing_type == "single"]
P("singles median price:", s.price_usd.median(), "| singles original (pre-discount) median:",
  s.original_price_usd.replace("", np.nan).astype(float).median())

P("\n== Discounting ==")
P("share discounted (all):", round(d.discounted.mean(), 3))
P("share discounted by shop tier:", d.groupby("shop_tier", observed=True).discounted.mean().round(2).to_dict())
P("pct_off among discounted:", d[d.discounted == 1].pct_off.describe().round(1).to_dict())
P("pct_off mode values:", d[d.discounted == 1].pct_off.value_counts().head(6).to_dict())

r = d[d.item_reviews.notna()].copy()
P("\n== Reviews by price band (listings with review count) ==")
g = r.groupby("band", observed=True).agg(n=("item_reviews", "size"), median_reviews=("item_reviews", "median"),
                                         mean_reviews=("item_reviews", "mean"),
                                         share_50plus=("item_reviews", lambda x: (x >= 50).mean()),
                                         median_rev_proxy=("rev_proxy", "median"))
P(g.round(2).to_string())
est = r[r.shop_sales >= 10000]
P("\n-- established shops only (shop sales >= 10k) --")
g2 = est.groupby("band", observed=True).agg(n=("item_reviews", "size"), median_reviews=("item_reviews", "median"),
                                            share_50plus=("item_reviews", lambda x: (x >= 50).mean()),
                                            median_rev_proxy=("rev_proxy", "median"),
                                            mean_rev_proxy=("rev_proxy", "mean"))
P(g2.round(1).to_string())

P("\n== Within-shop comparisons (same shop = same traffic/age) ==")
within = {}
for shop, gg in r.groupby("shop"):
    if len(gg) >= 3 and gg.item_reviews.max() > 0:
        rho = gg[["price_usd", "item_reviews"]].corr(method="spearman").iloc[0, 1]
        rho2 = gg[["price_usd", "rev_proxy"]].corr(method="spearman").iloc[0, 1]
        within[shop] = gg.sort_values("price_usd")[["price_usd", "item_reviews", "rev_proxy", "listing_type"]]
        P(f"{shop}: n={len(gg)} spearman(price,reviews)={rho:.2f} spearman(price,reviews*price)={rho2:.2f}")
        P(within[shop].to_string(index=False))

P("\n== Log-linear model: log(1+reviews) ~ log(price) + log(1+shop_sales) + listing age + bundle + discounted ==")
m = r.dropna(subset=["shop_sales"]).copy()
m = m[m.price_usd < 100]
X = np.column_stack([np.ones(len(m)), np.log(m.price_usd), np.log1p(m.shop_sales), 1 - m.age_rank,
                     (m.listing_type == "bundle").astype(float), m.discounted.astype(float)])
y = np.log1p(m.item_reviews)
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
resid = y - X @ beta
n, k = X.shape
sigma2 = resid @ resid / (n - k)
se = np.sqrt(np.diag(sigma2 * np.linalg.inv(X.T @ X)))
r2 = 1 - resid @ resid / ((y - y.mean()) @ (y - y.mean()))
for name, b, e in zip(["const", "log_price", "log_shop_sales", "listing_age", "bundle", "discounted"], beta, se):
    P(f"  {name:15s} {b:+.3f} (se {e:.3f}, t {b/e:+.2f})")
P(f"  n={n}, R2={r2:.2f}")

P("\n== Bundles vs singles ==")
P(d.groupby("listing_type").price_usd.describe().round(2).to_string())
P(r.groupby("listing_type").item_reviews.describe().round(1).to_string())
bb = d[d.listing_type == "bundle"]
bb2=bb.assign(ppt=bb.price_usd/pd.to_numeric(bb.template_count,errors="coerce")).dropna(subset=["ppt"])
P("bundle price per template:", bb2[["shop","price_usd","template_count","ppt"]].round(2).to_string(index=False))

P("\n== Discounted vs not (reviews) ==")
P(r.groupby("discounted").item_reviews.describe().round(1).to_string())
P("established shops:", est.groupby("discounted").item_reviews.describe().round(1).to_string())

P("\n== Badges by price band ==")
bdg = d.groupby("band", observed=True).agg(n=("bestseller", "size"), bestseller=("bestseller", "sum"),
                                           popular_now=("popular_now", "sum"), etsys_pick=("etsys_pick", "sum"))
P(bdg.to_string())
P("bestseller listings:", d[d.bestseller == 1][["shop", "price_usd", "item_reviews", "pct_off"]].to_string(index=False))
P("buy-X promos seen:", d[d.buy_x_promo == 1][["shop", "listing_promo", "shop_promo"]].drop_duplicates("shop").to_string(index=False))

# ---------------- shop-level table (from shop pages + listing pages) ----------------
shops = pd.DataFrame([
    ("ExclusiveDesignLab", 214979, 2023, 3.99, 50, "sitewide % off"),
    ("PrioriDigitalStudio", 180900, None, 9.51, 50, "sitewide % off"),
    ("TheWeeklyCrew", 159038, 2022, 5.95, 30, "% off + buy 2+ save 40%"),
    ("HayeCreativesCo", 96400, 2022, 3.16, 40, "sitewide % off"),
    ("PLANcontent", 85048, 2021, 3.59, 70, "sitewide % off"),
    ("DesignStudioTeti", 84685, 2013, 5.80, 0, "none"),
    ("JrenDigital", 83749, 2023, 10.14, 40, "sitewide % off"),
    ("HerStoryDigital", 40500, None, 5.53, 30, "% off (listing)"),
    ("SerenatasJourney", 38758, 2023, 13.83, 50, "% off + buy 2 save 60%"),
    ("TheSheetCode", 29200, None, 8.85, 60, "% off (listing)"),
    ("MaplePlan", 24575, 2021, 0.68, 25, "sitewide % off"),
    ("Crafted2Plan", 23300, None, 3.89, 0, "none"),
    ("MomMoneyMap", 19000, None, 14.99, 0, "buy 3 save 25%"),
    ("LowStressLife", 17939, 2020, 13.09, 40, "sitewide % off"),
    ("PlanDigitalCrew", 14632, 2023, 2.50, 60, "sitewide % off"),
    ("paperandspark", 3570, 2014, 29.00, 0, "none"),
    ("SimplyOnBudget", 263, 2023, 5.11, 0, "none"),
    ("EasyDocsDigital", 146, 2025, 3.89, 0, "none"),
    ("TallyGrid", 81, 2026, 3.71, 60, "sitewide % off"),
], columns=["shop", "shop_sales", "since", "median_price_usd", "typical_pct_off", "promo"])
shops.to_csv(HERE / "shops.csv", index=False)
P("\n== Shop level ==")
P(shops.to_string(index=False))
big = shops[shops.shop_sales >= 10000]
P("large shops (10k+ sales): n=", len(big), "share running % off:", round((big.typical_pct_off > 0).mean(), 2),
  "median of median prices:", big.median_price_usd.median())
P("spearman(shop_sales, median_price) large shops:",
  round(big[["shop_sales", "median_price_usd"]].corr(method="spearman").iloc[0, 1], 2))
P("spearman(shop_sales, pct_off) large shops:",
  round(big[["shop_sales", "typical_pct_off"]].corr(method="spearman").iloc[0, 1], 2))

(HERE / "analysis_results.txt").write_text("\n".join(out))
print("\n".join(out))

# ---------------- charts ----------------
TIERCOL = {"large (10k+)": BLUE, "mid (1k-10k)": AQUA, "new (<1k sales)": ORANGE, "unknown": "#b3b3b3"}

# 1. price vs reviews scatter
fig, ax = plt.subplots(figsize=(7, 4.4))
for tier, c in TIERCOL.items():
    t = r[(r.shop_tier == tier) & (r.price_usd < 100)]
    if len(t):
        mk = np.where(t.listing_type == "bundle", "s", "o")
        for shape in ("o", "s"):
            tt = t[mk == shape]
            ax.scatter(tt.price_usd, tt.item_reviews + 1, s=34, c=c, marker=shape, edgecolors="white", linewidths=1,
                       label=f"{tier}{' (bundle)' if shape=='s' else ''}" if len(tt) else None)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks([1, 2, 5, 10, 20, 50]); ax.set_xticklabels(["$1", "$2", "$5", "$10", "$20", "$50"])
ax.set_xlabel("Price buyers see (USD, after any sale)"); ax.set_ylabel("Item reviews + 1 (log)")
ax.set_title(f"Item reviews vs price, {int((r.price_usd<100).sum())} competing finance-spreadsheet listings, by shop size", color=INK, loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=7.5, loc="upper right")
fig.text(0.01, 0.01, "Reviews accumulate with listing age and shop traffic; one point per listing. Source: Etsy listing pages via WebFetch, Sep-Dec 2026. Excludes $149 outlier.",
         fontsize=6.5, color=INK2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(HERE / "chart1_price_vs_reviews.png"); plt.close(fig)

# 2. established shops: median reviews and revenue proxy by band (two panels, one axis each)
fig, axs = plt.subplots(1, 2, figsize=(7.5, 3.6))
gg = g2.reset_index()
axs[0].bar(gg.band.astype(str), gg.median_reviews, color=BLUE, width=0.6)
axs[0].set_title("Median item reviews", loc="left", fontsize=9, color=INK)
axs[1].bar(gg.band.astype(str), gg.median_rev_proxy, color=AQUA, width=0.6)
axs[1].set_title("Median reviews x price (revenue proxy, $)", loc="left", fontsize=9, color=INK)
for ax, col in zip(axs, ["median_reviews", "median_rev_proxy"]):
    for i, (v, nn) in enumerate(zip(gg[col], gg.n)):
        ax.text(i, v, f"{v:,.0f}\nn={nn}", ha="center", va="bottom", fontsize=7, color=INK2)
    ax.set_ylim(0, gg[col].max() * 1.3); ax.grid(axis="x", visible=False)
fig.suptitle("Shops with 10k+ sales: listing performance by price band", x=0.01, ha="left", fontsize=10, color=INK)
fig.text(0.01, 0.01, "Small n per band; medians. Revenue proxy = item reviews x current price.", fontsize=6.5, color=INK2)
fig.tight_layout(rect=(0, 0.04, 1, 0.94)); fig.savefig(HERE / "chart2_band_performance_established.png"); plt.close(fig)

# 3. within-shop
fig, ax = plt.subplots(figsize=(7, 4.2))
cols = [BLUE, ORANGE, AQUA, YELLOW]
keep = [s for s in ["TheWeeklyCrew", "JrenDigital", "HayeCreativesCo", "PlanDigitalCrew"] if s in within]
for s_, c in zip(keep, cols):
    w = within[s_]
    ax.plot(w.price_usd, w.item_reviews + 1, "-o", color=c, lw=2, ms=6, mec="white", mew=1.5, label=s_)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks([1, 2, 5, 10, 20]); ax.set_xticklabels(["$1", "$2", "$5", "$10", "$20"])
ax.set_xlabel("Listing price (USD, after shop sale)"); ax.set_ylabel("Item reviews + 1 (log)")
ax.set_title("Within the same shop: price vs item reviews, four large finance-template shops", loc="left", fontsize=10, color=INK)
ax.legend(frameon=False, fontsize=8)
fig.text(0.01, 0.01, "Same shop holds traffic, brand and ratings roughly constant; listing age still varies.", fontsize=6.5, color=INK2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(HERE / "chart3_within_shop.png"); plt.close(fig)

# 4. shop sales vs median price, colour by promo type
fig, ax = plt.subplots(figsize=(7, 4.2))
def ptype(p):
    if "buy" in p: return "% off and/or buy-X"
    if "%" in p: return "always-on % off"
    return "no visible discount"
PC = {"always-on % off": BLUE, "% off and/or buy-X": ORANGE, "no visible discount": AQUA}
shops["ptype"] = shops.promo.map(ptype)
for k_, c in PC.items():
    t = shops[shops.ptype == k_]
    ax.scatter(t.median_price_usd, t.shop_sales, s=50, c=c, edgecolors="white", linewidths=1.5, label=k_)
for _, row in shops.iterrows():
    ax.annotate(row.shop, (row.median_price_usd, row.shop_sales), fontsize=6.5, color=INK2,
                xytext=(4, 2), textcoords="offset points")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks([1, 3, 10, 30]); ax.set_xticklabels(["$1", "$3", "$10", "$30"])
ax.set_xlabel("Median visible listing price (USD)"); ax.set_ylabel("Shop lifetime sales (log)")
ax.set_title("Shop lifetime sales vs median price, 19 finance-template shops", loc="left", fontsize=10, color=INK)
ax.legend(frameon=False, fontsize=8, loc="lower right")
fig.text(0.01, 0.01, "Survivorship: only shops that surfaced in search; lifetime sales mix all product types and years.", fontsize=6.5, color=INK2)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(HERE / "chart4_shop_sales_vs_price.png"); plt.close(fig)
print("charts written")
