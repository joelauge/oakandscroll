"""Shared heuristics and sample-data pools for archetype builders (all names fictional)."""
import datetime as dt
import re

MERCHANTS = {
    "rent": ["Maple Court Properties", "Rent transfer"],
    "mortgage": ["Mortgage payment"],
    "housing": ["Rent transfer"],
    "util": ["City Hydro & Water", "Northside Gas Co.", "Hydro bill"],
    "hydro": ["City Hydro & Water"],
    "electric": ["City Electric"],
    "grocer": ["Fresh Market", "Harvest Grocers", "Corner Produce", "Bulk Barn & Co.", "Green Basket"],
    "food": ["Fresh Market", "Harvest Grocers"],
    "dining": ["Little Fern Café", "Noodle House", "Pizza Night", "Brunch Club", "Taco Stand"],
    "restaurant": ["Little Fern Café", "Noodle House"],
    "coffee": ["Oak Street Coffee", "Bean & Leaf"],
    "transport": ["Transit pass", "Fuel Stop", "Parking", "Rideshare"],
    "gas": ["Fuel Stop", "Highway Fuel"],
    "fuel": ["Fuel Stop", "Highway Fuel"],
    "car": ["Fuel Stop", "Auto Care Garage"],
    "insur": ["Evergreen Insurance"],
    "phone": ["Mobile plan"],
    "internet": ["Home internet"],
    "subscri": ["StreamBox", "TuneWave Music", "CloudSafe Storage", "Daily News Digital"],
    "stream": ["StreamBox", "Cinemax+ (fictional)"],
    "entertain": ["Cinema 8", "StreamBox", "Bowling Lanes", "Concert tickets"],
    "fun": ["Bookshop", "Cinema 8", "Mini golf"],
    "personal": ["Barber & Co.", "Pharmacy", "Salon"],
    "cloth": ["Thread & Needle", "Outlet Mall", "Shoe Depot"],
    "health": ["Pharmacy", "Dental Clinic", "Physio Studio"],
    "medical": ["Pharmacy", "Clinic co-pay"],
    "gift": ["Gift shop", "Birthday gift", "Charity donation"],
    "giving": ["Church giving", "Charity donation"],
    "charit": ["Charity donation"],
    "saving": ["Transfer to savings"],
    "emergency": ["Transfer to emergency fund"],
    "invest": ["Monthly investment transfer"],
    "debt": ["Card payment", "Loan payment"],
    "loan": ["Loan payment"],
    "child": ["Daycare", "School supplies", "Kids' activities"],
    "kid": ["Kids' activities", "School supplies"],
    "pet": ["Pet Pantry", "Vet clinic"],
    "household": ["Home Hardware Store", "Cleaning supplies"],
    "home": ["Home Hardware Store", "Home goods"],
    "travel": ["Airline", "Hotel", "Train tickets"],
    "educat": ["Course fee", "Books"],
    "fitness": ["Fit Club membership", "Yoga Studio"],
    "gym": ["Fit Club membership"],
    "misc": ["Misc purchase", "Hardware store", "Post office"],
}

AMOUNTS = {  # typical monthly amounts by keyword
    "rent": 1650, "mortgage": 1850, "housing": 1650, "util": 210, "hydro": 120, "electric": 120,
    "grocer": 680, "food": 650, "dining": 220, "restaurant": 200, "coffee": 60, "transport": 260,
    "gas": 180, "fuel": 180, "car": 420, "insur": 190, "phone": 75, "internet": 70, "subscri": 55,
    "stream": 30, "entertain": 120, "fun": 100, "personal": 80, "cloth": 110, "health": 90,
    "medical": 80, "gift": 70, "giving": 150, "charit": 80, "saving": 500, "emergency": 250,
    "invest": 400, "retire": 400, "debt": 350, "loan": 300, "child": 450, "kid": 200, "pet": 110,
    "household": 90, "home": 100, "travel": 200, "educat": 120, "fitness": 60, "gym": 50,
    "misc": 80, "sinking": 150, "shopping": 150, "tfsa": 300, "rrsp": 300, "401": 400, "ira": 300,
}

ONE_SHOT = ("rent", "mortgage", "housing", "insur", "phone", "internet", "saving", "emergency",
            "invest", "retire", "debt", "loan", "tfsa", "rrsp", "401", "ira", "gym", "fitness",
            "util", "hydro", "electric", "subscri", "stream", "child")

NEEDS = ("rent", "mortgage", "housing", "util", "hydro", "electric", "grocer", "food", "transport",
         "gas", "fuel", "car", "insur", "phone", "internet", "health", "medical", "child",
         "minimum", "pet", "household")
SAVES = ("saving", "emergency", "invest", "retire", "debt", "loan", "tfsa", "rrsp", "fhsa", "401",
         "ira", "sinking", "goal", "extra payment")


def kw_lookup(name, table, default):
    """Longest keyword that starts a word in `name` wins (so 'personal care' != 'car')."""
    n = name.lower()
    best = None
    for k in table:
        if re.search(r"(^|[^a-z])" + re.escape(k), n) and (best is None or len(k) > len(best)):
            best = k
    return table[best] if best else default


def merchants_for(name):
    return kw_lookup(name, MERCHANTS, [name, name + " purchase"])


def typical_amount(name, default=120):
    return kw_lookup(name, AMOUNTS, default)


def is_one_shot(name):
    n = name.lower()
    return any(k in n for k in ONE_SHOT)


def group_503020(name):
    n = name.lower()
    if any(k in n for k in SAVES):
        return "Savings & Debt"
    if any(k in n for k in NEEDS):
        return "Needs"
    return "Wants"


def group_standard(name):
    n = name.lower()
    if any(k in n for k in SAVES):
        return "Savings"
    if any(k in n for k in ("rent", "mortgage", "housing", "insur", "phone", "internet", "util",
                            "hydro", "electric", "subscri", "stream", "child", "gym")):
        return "Fixed"
    return "Variable"


def days_in(start, period):
    if period == "weekly":
        return 7
    if period == "biweekly":
        return 14
    if period == "annual":
        return 365
    if period == "semester":
        return 120
    if period == "semi_monthly":
        return 15
    nxt = dt.date(start.year + (start.month // 12), start.month % 12 + 1, 1)
    return (nxt - start).days


def round_money(x, step=1):
    return round(round(x / step) * step, 2)
