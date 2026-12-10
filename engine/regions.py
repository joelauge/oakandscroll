"""Region profiles: currency, account vocabulary, and tax-agency labels.

Figures that change yearly (contribution limits, mileage rates, payroll caps)
are always written into INPUT cells with a "verify" note, never hard-coded
into formulas, so buyers can update them without touching logic.
"""

REGIONS = {
    "CA": {
        "code": "CAD", "symbol": "$", "country": "Canada", "spelling": "ca",
        "chequing": "Chequing", "agency": "CRA", "sales_tax": "GST/HST",
        "biz_form": "T2125", "gov_benefit": "CPP / OAS", "distance": "km",
        "mileage_rate": 0.72,
        "accounts": ["TFSA", "RRSP", "FHSA", "RESP", "Non-registered", "Chequing", "Savings"],
        "retirement_accounts": ["RRSP", "TFSA", "Workplace pension (DC)", "LIRA"],
        "asset_classes": ["Cash", "TFSA", "RRSP", "FHSA", "RESP", "Non-registered investments",
                          "Home", "Vehicle", "Other assets"],
        "liability_classes": ["Mortgage", "HELOC / Line of credit", "Credit cards", "Car loan",
                              "Student loan", "Other debt"],
        "invest_accounts": ["TFSA", "RRSP", "FHSA", "RESP", "Non-registered"],
    },
    "US": {
        "code": "USD", "symbol": "$", "country": "United States", "spelling": "us",
        "chequing": "Checking", "agency": "IRS", "sales_tax": "Sales tax",
        "biz_form": "Schedule C", "gov_benefit": "Social Security", "distance": "mi",
        "mileage_rate": 0.70,
        "accounts": ["401(k)", "Roth IRA", "Traditional IRA", "HSA", "529 Plan", "Brokerage",
                     "Checking", "Savings"],
        "retirement_accounts": ["401(k)", "Roth IRA", "Traditional IRA", "HSA"],
        "asset_classes": ["Cash", "401(k) / 403(b)", "IRA / Roth IRA", "HSA", "529 Plan",
                          "Brokerage", "Home", "Vehicle", "Other assets"],
        "liability_classes": ["Mortgage", "HELOC", "Credit cards", "Auto loan", "Student loans",
                              "Other debt"],
        "invest_accounts": ["401(k)", "Roth IRA", "Traditional IRA", "HSA", "Brokerage"],
    },
    "UK": {
        "code": "GBP", "symbol": "£", "country": "United Kingdom", "spelling": "uk",
        "chequing": "Current account", "agency": "HMRC", "sales_tax": "VAT",
        "biz_form": "Self Assessment", "gov_benefit": "State Pension", "distance": "mi",
        "mileage_rate": 0.45,
        "accounts": ["Stocks & Shares ISA", "Cash ISA", "Lifetime ISA", "SIPP", "Workplace pension",
                     "Current account", "Savings"],
        "retirement_accounts": ["SIPP", "Workplace pension", "Lifetime ISA"],
        "asset_classes": ["Cash", "ISA", "Pension", "General investment", "Home", "Vehicle",
                          "Other assets"],
        "liability_classes": ["Mortgage", "Credit cards", "Car finance", "Student loan", "Other debt"],
        "invest_accounts": ["Stocks & Shares ISA", "Lifetime ISA", "SIPP", "GIA"],
    },
    "AU": {
        "code": "AUD", "symbol": "$", "country": "Australia", "spelling": "uk",
        "chequing": "Everyday account", "agency": "ATO", "sales_tax": "GST",
        "biz_form": "Business schedule", "gov_benefit": "Age Pension", "distance": "km",
        "mileage_rate": 0.88,
        "accounts": ["Super", "Offset account", "Brokerage", "Everyday account", "Savings"],
        "retirement_accounts": ["Super"],
        "asset_classes": ["Cash", "Super", "Shares / ETFs", "Home", "Vehicle", "Other assets"],
        "liability_classes": ["Mortgage", "Credit cards", "Car loan", "HECS-HELP", "Other debt"],
        "invest_accounts": ["Super", "Brokerage"],
    },
}

REGIONS["ALL"] = {
    "code": "your currency", "symbol": "$", "country": "any country", "spelling": "us",
    "chequing": "Checking", "agency": "tax authority", "sales_tax": "Sales tax / VAT",
    "biz_form": "tax-form", "gov_benefit": "Government pension", "distance": "mi/km",
    "mileage_rate": 0.60,
    "accounts": ["Retirement account", "Tax-free savings", "Brokerage", "Education savings",
                 "Checking", "Savings"],
    "retirement_accounts": ["Workplace retirement plan", "Personal retirement account"],
    "asset_classes": ["Cash", "Retirement accounts", "Tax-free savings", "Brokerage", "Home",
                      "Vehicle", "Other assets"],
    "liability_classes": ["Mortgage", "Credit cards", "Car loan", "Student loans", "Other debt"],
    "invest_accounts": ["Retirement account", "Tax-free account", "Brokerage"],
}

ALIASES = {
    "ALL": "ALL", "GLOBAL": "ALL", "INTL": "ALL", "WORLD": "ALL", "ANY": "ALL",
    "CA": "CA", "CAN": "CA", "CANADA": "CA", "CAD": "CA",
    "US": "US", "USA": "US", "UNITED STATES": "US", "USD": "US",
    "UK": "UK", "GB": "UK", "GBR": "UK", "UNITED KINGDOM": "UK", "GBP": "UK",
    "AU": "AU", "AUS": "AU", "AUSTRALIA": "AU", "AUD": "AU",
}


def region_info(value):
    """Return profile. Unknown / global / missing -> ALL (neutral $, generic account names)."""
    key = ALIASES.get(str(value or "").strip().upper(), "ALL")
    prof = dict(REGIONS[key])
    prof["key"] = key
    return prof
