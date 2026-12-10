"""Parse raw WebFetch extractions into pricing/sample.csv.

Raw lines live in pricing/raw/listings_raw.txt as  id|category|key=value; key=value ...
Each value is what WebFetch's page summariser reported from a stored copy of the
Etsy listing page (Sept-Dec 2026). Nothing here is invented: missing values stay blank.
"""
import csv, re, pathlib

HERE = pathlib.Path(__file__).parent
RAW = HERE / "raw" / "listings_raw.txt"
OUT = HERE / "sample.csv"

FX_TO_USD = {"USD": 1.0, "CAD": 0.72, "GBP": 1.27, "EUR": 1.08}

# Shop-level facts from shop pages (raw/shops_raw.md) or listing pages.
SHOP = {
    "TheWeeklyCrew": dict(shop_sales=159038, shop_since=2022, shop_country="US", shop_promo="buy 2+ save 40% (code) + all listings 30% off"),
    "HayeCreativesCo": dict(shop_sales=96400, shop_since=2022, shop_country="EU", shop_promo="all listings 40% off"),
    "JrenDigital": dict(shop_sales=83749, shop_since=2023, shop_country="AU", shop_promo="all listings 40% off"),
    "ExclusiveDesignLab": dict(shop_sales=214979, shop_since=2023, shop_country="US", shop_promo="sitewide 50% off"),
    "PLANcontent": dict(shop_sales=85048, shop_since=2021, shop_country="LV", shop_promo="all listings 70% off"),
    "SerenatasJourney": dict(shop_sales=38758, shop_since=2023, shop_country="GR", shop_promo="50% off + buy 2 get 60% off"),
    "LowStressLife": dict(shop_sales=17939, shop_since=2020, shop_country="UK", shop_promo="all listings 40% off"),
    "DesignStudioTeti": dict(shop_sales=84685, shop_since=2013, shop_country="NL", shop_promo="none visible"),
    "PlanDigitalCrew": dict(shop_sales=14632, shop_since=2023, shop_country="UK", shop_promo="all listings 60% off"),
    "paperandspark": dict(shop_sales=3570, shop_since=2014, shop_country="US", shop_promo="none"),
    "MaplePlan": dict(shop_sales=24575, shop_since=2021, shop_country="CA", shop_promo="25% off"),
    "TallyGrid": dict(shop_sales=81, shop_since=2026, shop_country="US", shop_promo="all listings 60% off"),
    "PrioriDigitalStudio": dict(shop_sales=180900, shop_country=""),
}
ALIASES = {"Haye Creatives": "HayeCreativesCo", "Sheet Lab": "SheetLab"}

ALL_IN_ONE_SINGLE = {"4316143583", "4467931511", "4410232968"}  # one file positioned as all-in-one


def num(s):
    if s is None:
        return None
    s = s.strip()
    m = re.match(r"^([\d.,]+)\s*(k)?", s, re.I)
    if not m:
        return None
    v = float(m.group(1).replace(",", ""))
    if m.group(2):
        v *= 1000
    return v


def parse(line):
    lid, cat, rest = line.rstrip("\n").split("|", 2)
    kv = {}
    for part in rest.split("; "):
        if "=" in part:
            k, v = part.split("=", 1)
            kv[k.strip()] = v.strip()
    return lid, cat, kv


rows = []
for line in RAW.read_text().splitlines():
    if not line.strip():
        continue
    lid, cat, kv = parse(line)
    price_txt = kv.get("price", "")
    m = re.match(r"([\d.]+)\s*([A-Z]{3})?", price_txt)
    if not m:
        continue
    price = float(m.group(1))
    cur = (m.group(2) or "USD")
    orig = num(kv.get("original", "NA")) if kv.get("original", "NA") not in ("NA", "") else None
    fx = FX_TO_USD.get(cur, 1.0)
    pct = kv.get("pct_off", "NA")
    pct_off = float(pct.rstrip("%")) if pct not in ("NA", "") else (round(100 * (1 - price / orig)) if orig else 0.0)
    shop = ALIASES.get(kv.get("shop", ""), kv.get("shop", ""))
    if shop in ("NA",):
        shop = ""
    title = kv.get("title", "")
    tl = title.lower()
    n_raw = kv.get("n", kv.get("n_templates_in_listing", "NA"))
    n_t = num(n_raw.split("(")[0]) if n_raw not in ("NA", "") else None
    is_bundle = ("bundle" in tl) or (n_t is not None and n_t >= 3 and cat == "bundle")
    listing_type = "bundle" if is_bundle else ("all_in_one_single" if lid in ALL_IN_ONE_SINGLE else "single")
    ir = kv.get("item_reviews", "NA")
    item_reviews = None
    if ir not in ("NA", "") and re.match(r"^\d", ir):
        item_reviews = num(ir)
    badges = kv.get("badges", "none")
    sales_txt = kv.get("shop_sales", "NA")
    shop_sales = num(sales_txt) if sales_txt not in ("NA", "") else None
    meta = SHOP.get(shop, {})
    if shop_sales is None:
        shop_sales = meta.get("shop_sales")
    shop_rev = kv.get("shop_reviews", "NA")
    platform = kv.get("platform", "NA")
    promo = kv.get("promo", "none")
    shop_promo = meta.get("shop_promo", "")
    buyx = bool(re.search(r"buy \d\+? ?(items )?(save|get)|buy \d", (promo + " " + shop_promo).lower()))
    note = ""
    if "catalog/research.md" in line:
        note = "item_reviews from earlier fetch logged in catalog/research.md"
    rows.append(dict(
        listing_id=lid,
        url=f"https://www.etsy.com/listing/{lid}",
        category=cat,
        title=title,
        shop=shop,
        currency_shown=cur,
        price=price,
        price_usd=round(price * fx, 2),
        original_price_usd=round(orig * fx, 2) if orig else "",
        pct_off=pct_off,
        discounted=int(pct_off > 0),
        listing_type=listing_type,
        template_count=int(n_t) if n_t else "",
        platform=platform,
        item_reviews=int(item_reviews) if item_reviews is not None else "",
        rating=kv.get("rating", "").split(" ")[0] if kv.get("rating", "NA") != "NA" else "",
        bestseller=int("bestseller" in badges.lower()),
        popular_now=int("popular" in badges.lower()),
        etsys_pick=int("pick" in badges.lower()),
        star_seller=int("star seller" in badges.lower()),
        bought_24h=kv.get("bought24h", "") if kv.get("bought24h", "NA") != "NA" else "",
        views_24h=kv.get("views24h", "") if kv.get("views24h", "NA") != "NA" else "",
        in_carts=kv.get("in_carts", "") if kv.get("in_carts", "NA") != "NA" else "",
        shop_sales=int(shop_sales) if shop_sales else "",
        shop_reviews=int(num(shop_rev)) if shop_rev not in ("NA", "") and num(shop_rev) else "",
        shop_since=meta.get("shop_since", ""),
        listing_promo=promo,
        shop_promo=shop_promo,
        buy_x_promo=int(buyx),
        source="WebFetch of Etsy listing page (stored copy, Sep-Dec 2026)",
        data_status="observed" + ("; " + note if note else "") + ("; converted to USD at assumed FX" if cur != "USD" else ""),
    ))

with OUT.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows ->", OUT)
