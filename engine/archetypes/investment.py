"""investment archetype: holdings, allocation vs target, rebalancing, optional dividend log."""
import datetime as dt

from openpyxl.chart import Reference

from kit import CL, CLAY, MOSS, OAK, Book, R, RNG, pick

ROWS = 40

# fictional tickers (sample data only; not recommendations)
SAMPLES = {
    "etf": [("OAKW", "Global Equity Index ETF", "Global equity", 210, 31.40, 36.85, 0.0, 0.35),
            ("OAKD", "Domestic Equity Index ETF", "Domestic equity", 300, 24.10, 27.30, 0.0, 0.25),
            ("OAKE", "Emerging Markets ETF", "Emerging markets", 120, 21.80, 23.15, 0.0, 0.10),
            ("OAKB", "Aggregate Bond ETF", "Bonds", 260, 25.60, 24.95, 0.0, 0.25),
            ("OAKC", "Cash Savings ETF", "Cash", 50, 50.00, 50.05, 0.0, 0.05)],
    "dividend": [("MPLU", "Maple Utilities Co.", "Utilities", 140, 41.20, 46.10, 1.88, 0.15),
                 ("NRBK", "Northern Bank Group", "Financials", 90, 68.40, 79.25, 3.84, 0.20),
                 ("PIPE", "Pipeline Partners", "Energy", 110, 47.90, 51.30, 3.66, 0.15),
                 ("TELC", "Telecom Holdings", "Telecom", 160, 29.10, 27.60, 1.68, 0.10),
                 ("REIT", "Residential REIT Units", "Real estate", 200, 15.80, 16.45, 0.96, 0.10),
                 ("CONS", "Consumer Staples Inc.", "Consumer staples", 45, 92.00, 104.30, 2.70, 0.15),
                 ("DIVX", "Dividend Growth ETF", "Diversified ETF", 220, 33.50, 36.20, 1.12, 0.15)],
    "stocks": [("ACME", "Acme Robotics", "Technology", 25, 142.0, 188.4, 0.0, 0.20),
               ("BRKL", "Brookline Health", "Healthcare", 40, 88.5, 81.2, 1.10, 0.15),
               ("CLRW", "Clearwater Energy", "Energy", 60, 44.1, 49.9, 1.60, 0.10),
               ("DLTA", "Delta Logistics", "Industrials", 35, 71.0, 77.6, 0.80, 0.15),
               ("EVGN", "Evergreen Foods", "Consumer staples", 50, 52.3, 55.0, 1.40, 0.15),
               ("FNDR", "Founders Bank", "Financials", 45, 63.7, 70.1, 2.10, 0.15),
               ("GLDN", "Golden Software", "Technology", 15, 210.0, 236.5, 0.0, 0.10)],
    "crypto": [("BTC", "Bitcoin", "Bitcoin", 0.12, 58000, 96500, 0, 0.55),
               ("ETH", "Ether", "Ether", 1.8, 2600, 3450, 0, 0.25),
               ("SOL", "Solana", "Altcoins", 14, 120, 185, 0, 0.10),
               ("USDC", "USD Coin", "Stablecoins", 900, 1, 1, 0, 0.10)],
}


def build(book: Book):
    ht = str(book.params.get("holdings_type") or "").lower()
    text = ht + " " + (book.name + " " + book.slug).lower()
    if "crypto" in text or "coin" in text:
        kind = "crypto"
    elif "dividend" in text or "income" in text:
        kind = "dividend"
    elif "stock" in text and "etf" not in text:
        kind = "stocks"
    else:
        kind = "etf"
    reg = book.region
    crypto = kind == "crypto"
    show_div = kind in ("dividend", "stocks")
    rows = SAMPLES[kind]
    classes = []
    for r_ in rows:
        if r_[2] not in classes:
            classes.append(r_[2])
    accounts = (["Exchange A", "Exchange B", "Hardware wallet"] if crypto else reg["invest_accounts"])
    H, D = "Holdings", "Dashboard"
    cls_rng = book.add_list("Asset classes" if not show_div else "Sectors", classes + ["Other"])
    acc_rng = book.add_list("Accounts" if not crypto else "Wallets / exchanges", accounts)

    unit = "Units" if crypto else "Shares"
    cols = ["Ticker", "Name", "Account" if not crypto else "Where held", "Sector" if show_div else
            "Class", unit, "Avg cost", "Price", "Cost basis", "Market value", "Gain", "Gain %",
            "Weight", "Target", "Drift", "Buy / (sell)"]
    if show_div:
        cols += ["Div / share (yr)", "Annual income", "Yield", "Yield on cost"]
    widths = [9, 26, 16, 18, 10, 11, 11, 13, 13, 12, 9, 9, 9, 9, 13] + ([12, 13, 9, 10] if show_div else [])
    ws = book.sheet(H, "Holdings", "Prices are typed in; update them whenever you check in",
                    desc="Each holding: cost, value, gain, weight vs target and how much to buy or "
                         "sell to rebalance.", widths=widths, ncols=len(cols) + 1)
    book.label(ws, 6, 2, "Prices as of", size=9, color=OAK)
    book.inp(ws, 6, 3, book.anchor, book.date)
    book.note(ws, 6, 4, "Sample holdings are fictional. In Google Sheets you can replace Price with "
                        "=GOOGLEFINANCE(ticker) (Sheets only).")
    hr = 8
    book.header(ws, hr, 2, cols)
    r0, rN = hr + 1, hr + ROWS
    T = rN + 1
    ufmt = "#,##0.0000" if crypto else book.num
    pfmt = book.cur
    rng = book.rng
    for i in range(ROWS):
        r = r0 + i
        s = rows[i] if i < len(rows) else None
        acct = None
        if s:
            acct = accounts[i % len(accounts)] if not crypto else accounts[i % 2]
        book.inp(ws, r, 2, s[0] if s else None, bold=True)
        book.inp(ws, r, 3, s[1] if s else None)
        book.inp(ws, r, 4, acct)
        book.inp(ws, r, 5, s[2] if s else None)
        book.inp(ws, r, 6, s[3] if s else None, ufmt)
        book.inp(ws, r, 7, s[4] if s else None, pfmt)
        book.inp(ws, r, 8, s[5] if s else None, pfmt)
        book.calc(ws, r, 9, f'=IF(B{r}="","",F{r}*G{r})', book.cur0)
        book.calc(ws, r, 10, f'=IF(B{r}="","",F{r}*H{r})', book.cur0, bold=True)
        book.calc(ws, r, 11, f'=IF(B{r}="","",J{r}-I{r})', book.cur0)
        book.calc(ws, r, 12, f'=IF(OR(B{r}="",I{r}=0),"",K{r}/I{r})', book.pct)
        book.calc(ws, r, 13, f'=IF(OR(B{r}="",$J${T}=0),"",J{r}/$J${T})', book.pct)
        book.inp(ws, r, 14, s[7] if s else None, book.pct0)
        book.calc(ws, r, 15, f'=IF(OR(B{r}="",N{r}=""),"",M{r}-N{r})', book.pct)
        book.calc(ws, r, 16, f'=IF(OR(B{r}="",N{r}=""),"",N{r}*$J${T}-J{r})', book.cur0)
        if show_div:
            book.inp(ws, r, 17, s[6] if s else None, book.cur)
            book.calc(ws, r, 18, f'=IF(B{r}="","",F{r}*Q{r})', book.cur0)
            book.calc(ws, r, 19, f'=IF(OR(B{r}="",H{r}=0),"",Q{r}/H{r})', book.pct)
            book.calc(ws, r, 20, f'=IF(OR(B{r}="",G{r}=0),"",Q{r}/G{r})', book.pct)
    book.dv_list(ws, f"D{r0}:D{rN}", acc_rng)
    book.dv_list(ws, f"E{r0}:E{rN}", cls_rng)
    book.dv_number(ws, f"F{r0}:H{rN}")
    book.cf_signed(ws, f"K{r0}:L{rN}")
    book.cf_cell(ws, f"O{r0}:O{rN}", "greaterThan", [0.05], CLAY, None, True)
    book.cf_cell(ws, f"O{r0}:O{rN}", "lessThan", [-0.05], CLAY, None, True)
    book.cf_signed(ws, f"P{r0}:P{rN}")
    book.label(ws, T, 2, "Total", bold=True)
    for c, fmt in ((9, book.cur0), (10, book.cur0), (11, book.cur0), (13, book.pct0), (14, book.pct0)):
        book.total(ws, T, c, f"=SUM({CL(c)}{r0}:{CL(c)}{rN})", fmt)
    book.total(ws, T, 12, f"=IF(I{T}=0,0,K{T}/I{T})", book.pct)
    book.cf_expr(ws, f"N{T}", f"ROUND(N{T},4)<>1", CLAY, "F4E2DA", True)
    if show_div:
        book.total(ws, T, 18, f"=SUM(R{r0}:R{rN})", book.cur0)
        book.total(ws, T, 19, f"=IF(J{T}=0,0,R{T}/J{T})", book.pct)
    book.note(ws, T + 1, 2, "Targets should add to 100%. Drift beyond ±5 points turns Clay; "
                            "'Buy / (sell)' is the trade that brings each holding back to target.")
    ws.freeze_panes = f"D{r0}"

    # ------------------------------------------------------------- Dashboard
    wd = book.sheet(D, "Portfolio Dashboard", "Allocation, performance and income at a glance",
                    desc="Totals, allocation by class and account vs target, with charts.",
                    widths=[24, 14, 11, 11, 11, 3, 22, 14, 11], ncols=10)
    book.kpi(wd, 6, 2, "Portfolio value", f"={R(H, 10, T)}", book.cur0)
    book.kpi(wd, 6, 4, "Invested (cost)", f"={R(H, 9, T)}", book.cur0)
    book.kpi(wd, 6, 7, "Gain / loss", f"={R(H, 11, T)}", book.cur0)
    book.kpi(wd, 6, 9, "Return", f"={R(H, 12, T)}", book.pct, span=1)
    book.cf_cell(wd, "G7", "lessThan", [0], CLAY)
    book.cf_cell(wd, "G7", "greaterThan", [0], MOSS)
    if show_div:
        book.kpi(wd, 9, 2, "Annual dividend income", f"={R(H, 18, T)}", book.cur0)
        book.kpi(wd, 9, 4, "Monthly average", f"=B10/12", book.cur0)
        book.kpi(wd, 9, 7, "Portfolio yield", f"={R(H, 19, T)}", book.pct)
    k0 = 32
    hdr = "Sector" if show_div else "Asset class"
    book.header(wd, k0, 2, [hdr, "Value", "Actual", "Target", "Drift"])
    clsH, valH, tgtH = RNG(H, 5, r0, 5, rN), RNG(H, 10, r0, 10, rN), RNG(H, 14, r0, 14, rN)
    n = len(classes)
    for i in range(max(n, 8)):
        r = k0 + 1 + i
        book.calc(wd, r, 2, f'=IF({R("Lists", 2, 9 + i)}="","",{R("Lists", 2, 9 + i)})')
        book.calc(wd, r, 3, f'=IF(B{r}="","",SUMIFS({valH},{clsH},B{r}))', book.cur0)
        book.calc(wd, r, 4, f'=IF(OR(B{r}="",$B$7=0),"",C{r}/$B$7)', book.pct0)
        book.calc(wd, r, 5, f'=IF(B{r}="","",SUMIFS({tgtH},{clsH},B{r}))', book.pct0)
        book.calc(wd, r, 6, f'=IF(B{r}="","",D{r}-E{r})', book.pct)
    book.cf_cell(wd, f"F{k0 + 1}:F{k0 + max(n, 8)}", "greaterThan", [0.05], CLAY)
    book.cf_cell(wd, f"F{k0 + 1}:F{k0 + max(n, 8)}", "lessThan", [-0.05], CLAY)
    book.header(wd, k0, 8, ["Account" if not crypto else "Where held", "Value", "Share"])
    accH = RNG(H, 4, r0, 4, rN)
    for i in range(len(accounts)):
        r = k0 + 1 + i
        book.calc(wd, r, 8, f'={R("Lists", 4, 9 + i)}')
        book.calc(wd, r, 9, f"=SUMIFS({valH},{accH},H{r})", book.cur0)
        book.calc(wd, r, 10, f"=IF($B$7=0,0,I{r}/$B$7)", book.pct0)
    wd.column_dimensions["J"].width = 10
    top = "B13" if show_div else "B10"
    book.pie_chart(wd, top, Reference(wd, min_col=2, min_row=k0 + 1, max_row=k0 + n),
                   Reference(wd, min_col=3, min_row=k0, max_row=k0 + n), f"Allocation by {hdr.lower()}",
                   w=11.5, h=8.5, n=n)
    book.bar_chart(wd, top.replace("B", "G"), Reference(wd, min_col=2, min_row=k0 + 1, max_row=k0 + n),
                   [(wd, 4, k0, k0 + n), (wd, 5, k0, k0 + n)], "Actual vs target", w=12, h=8.5,
                   colors=[OAK, "C9BBA0"], numfmt="0%")
    wd.freeze_panes = "A6"

    if show_div:
        _dividend_log(book, rows, accounts, H, r0, rN)
    steps = [
        ("Add your holdings", "On Holdings, enter each position: ticker, " + unit.lower() +
         ", average cost and account."),
        ("Update prices", "Type current prices whenever you check in (monthly is plenty)."),
        ("Set targets", "Give each holding a target weight that adds up to 100%."),
        ("Rebalance", "'Buy / (sell)' shows the trade that brings each holding back to target."),
    ]
    if show_div:
        steps[3] = ("Log dividends", "Record each payout on Dividends to see income by month.")
    book.build_start(steps, tips=[("Not advice", "Sample tickers are fictional placeholders. This "
                                                 "template tracks; it doesn't recommend.")])
    return book


def _dividend_log(book, rows, accounts, H, r0, rN):
    L = "Dividends"
    ws = book.sheet(L, "Dividend Log", "Every payout, and income by month",
                    desc="Log each dividend received; see income by month.",
                    widths=[14, 10, 18, 13, 3, 10, 14], ncols=9)
    book.header(ws, 6, 2, ["Date", "Ticker", "Account", "Amount"])
    log = []
    rng = book.rng
    for m in range(12):
        for s in rows:
            if s[6] and (m % 3 == (sum(map(ord, s[0])) % 3) or s[2] in ("Real estate",)):
                per = s[6] * s[3] / (12 if s[2] == "Real estate" else 4)
                log.append((dt.date(book.anchor.year, m + 1, rng.randint(10, 28)), s[0],
                            accounts[rows.index(s) % len(accounts)], round(per, 2)))
    log.sort()
    for i in range(400):
        r = 7 + i
        row = log[i] if i < len(log) else (None,) * 4
        book.inp(ws, r, 2, row[0], book.date)
        book.inp(ws, r, 3, row[1], align="center")
        book.inp(ws, r, 4, row[2])
        book.inp(ws, r, 5, row[3], book.cur)
    book.dv_list(ws, "C7:C406", RNG(H, 2, r0, 2, rN))
    book.dv_list(ws, "D7:D406", RNG("Lists", 4, 9, 4, 48))
    ws.freeze_panes = "A7"
    book.header(ws, 6, 7, ["Month", "Income"])
    for m in range(12):
        r = 7 + m
        book.calc(ws, r, 7, f"=DATE({book.anchor.year},{m + 1},1)", book.mon, align="center")
        book.calc(ws, r, 8, f'=SUMIFS($E$7:$E$406,$B$7:$B$406,">="&G{r},$B$7:$B$406,"<="&EOMONTH(G{r},0))',
                  book.cur0)
    book.total(ws, 19, 7, "Year")
    book.total(ws, 19, 8, "=SUM(H7:H18)", book.cur0)
    book.bar_chart(ws, "J6", Reference(ws, min_col=7, min_row=7, max_row=18), [(ws, 8, 6, 18)],
                   "Dividend income by month", w=15, h=8, colors=[MOSS], numfmt=book.cur0)
