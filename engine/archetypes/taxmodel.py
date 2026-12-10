"""Editable tax tables shared by every paycheck / tax calculator.

All rates and thresholds are written into input cells on a "Tax Tables" sheet and labelled as
example values; formulas only ever reference those cells.  Province / state brackets sit in a
matrix (one column per jurisdiction) and are picked with INDEX(matrix,0,MATCH(selected,header,0)),
which works in Excel, Google Sheets and LibreOffice.
"""
from kit import CL, CLAY, R, RNG

NB = 8  # bracket rows per table

CA_FED = [(0, 0.14), (58523, 0.205), (117045, 0.26), (181440, 0.29), (258482, 0.33)]
CA_BPA = 16452

# province: (thresholds, rates %, basic personal amount, federal abatement)
PROV = {
    "Ontario": ([0, 52886, 105775, 150000, 220000], [5.05, 9.15, 11.16, 12.16, 13.16], 12747, 0),
    "Quebec": ([0, 53255, 106495, 129590], [14, 19, 24, 25.75], 18571, 0.165),
    "British Columbia": ([0, 49279, 98560, 113158, 137407, 186306, 259829],
                         [5.06, 7.7, 10.5, 12.29, 14.7, 16.8, 20.5], 12932, 0),
    "Alberta": ([0, 60000, 151234, 181481, 241974, 362961], [8, 10, 12, 13, 14, 15], 22323, 0),
    "Manitoba": ([0, 47000, 100000], [10.8, 12.75, 17.4], 15780, 0),
    "Saskatchewan": ([0, 53463, 152750], [10.5, 12.5, 14.5], 19491, 0),
    "Nova Scotia": ([0, 30507, 61015, 95883, 154650], [8.79, 14.95, 16.67, 17.5, 21], 11744, 0),
    "New Brunswick": ([0, 51306, 102614, 190060], [9.4, 14, 16, 19.5], 13396, 0),
    "Newfoundland and Labrador": ([0, 44192, 88382, 157792, 220910, 282214, 564429, 1128858],
                                  [8.7, 14.5, 15.8, 17.8, 19.8, 20.8, 21.3, 21.8], 10882, 0),
    "Prince Edward Island": ([0, 33328, 64656, 105000, 140000], [9.5, 13.47, 16.6, 17.62, 19], 14250, 0),
    "Yukon": ([0, 57375, 114750, 177882, 500000], [6.4, 9, 10.9, 12.8, 15], 16129, 0),
    "Northwest Territories": ([0, 51964, 103930, 168967], [5.9, 8.6, 12.2, 14.05], 17842, 0),
    "Nunavut": ([0, 54707, 109413, 177881], [4, 7, 9, 11.5], 19274, 0),
}

US_FED = [(0, 0.10), (12400, 0.12), (50400, 0.22), (105700, 0.24), (201775, 0.32), (256225, 0.35),
          (640600, 0.37)]
US_STD = 16100

# state: (thresholds, rates %, deduction from income, payroll levy %)
STATE = {
    "No state income tax": ([0], [0], 0, 0),
    "Alabama": ([0, 500, 3000], [2, 4, 5], 4500, 0),
    "Arizona": ([0], [2.5], 15750, 0),
    "California": ([0, 10756, 25499, 40245, 55866, 70606, 360659, 432787],
                   [1, 2, 4, 6, 8, 9.3, 10.3, 11.3], 5540, 1.2),
    "Colorado": ([0], [4.4], 15750, 0),
    "Connecticut": ([0, 10000, 50000, 100000, 200000, 250000, 500000], [2, 4.5, 5.5, 6, 6.5, 6.9, 6.99], 15000, 0),
    "Florida": ([0], [0], 0, 0),
    "Georgia": ([0], [5.19], 12000, 0),
    "Illinois": ([0], [4.95], 2850, 0),
    "Indiana": ([0], [3.0], 1000, 0),
    "Kentucky": ([0], [4.0], 3270, 0),
    "Louisiana": ([0], [3.0], 12500, 0),
    "Maryland": ([0, 1000, 2000, 3000, 100000, 125000, 150000, 250000], [2, 3, 4, 4.75, 5, 5.25, 5.5, 5.75], 5900, 0),
    "Massachusetts": ([0, 1083150], [5, 9], 4400, 0),
    "Michigan": ([0], [4.25], 5800, 0),
    "Minnesota": ([0, 32570, 106990, 198630], [5.35, 6.8, 7.85, 9.85], 14950, 0),
    "Missouri": ([0, 1313, 2626, 3939, 5252, 6565, 7878, 9191], [0, 2, 2.5, 3, 3.5, 4, 4.5, 4.7], 15750, 0),
    "New Jersey": ([0, 20000, 35000, 40000, 75000, 500000, 1000000], [1.4, 1.75, 3.5, 5.525, 6.37, 8.97, 10.75], 1000, 0),
    "New York": ([0, 8500, 11700, 13900, 80650, 215400, 1077550, 5000000], [4, 4.5, 5.25, 5.5, 6, 6.85, 9.65, 10.3], 8000, 0),
    "North Carolina": ([0], [4.25], 12750, 0),
    "Ohio": ([0, 26050, 100000], [0, 2.75, 3.125], 0, 0),
    "Oklahoma": ([0, 1000, 2500, 3750, 4900, 7200], [0.25, 0.75, 1.75, 2.75, 3.75, 4.75], 7350, 0),
    "Oregon": ([0, 4400, 11050, 125000], [4.75, 6.75, 8.75, 9.9], 2835, 0),
    "Pennsylvania": ([0], [3.07], 0, 0),
    "South Carolina": ([0, 3560, 17830], [0, 3, 6.0], 15750, 0),
    "Tennessee": ([0], [0], 0, 0),
    "Texas": ([0], [0], 0, 0),
    "Utah": ([0], [4.5], 0, 0),
    "Virginia": ([0, 3000, 5000, 17000], [2, 3, 5, 5.75], 9430, 0),
    "Washington": ([0], [0], 0, 0),
    "Wisconsin": ([0, 14680, 29370, 323290], [3.5, 4.4, 5.3, 7.65], 13560, 0),
}

GEN_FED = [(0, 0.10), (15000, 0.20), (50000, 0.30), (120000, 0.40)]


class TaxModel:
    """Writes the Tax Tables sheet and returns formula fragments for tax on an income cell."""

    def __init__(self, book, jurisdiction=None, sheet="Tax Tables"):
        self.book = book
        self.key = book.region["key"]
        self.ca = self.key == "CA"
        self.us = self.key == "US"
        self.S = sheet
        j = str(jurisdiction or "")
        sub = j.split("-", 1)[1] if "-" in j else ""
        if self.ca:
            self.names = list(PROV)
            self.default = sub if sub in PROV else "Ontario"
            self.sub_word = "Province / territory"
        elif self.us:
            self.names = list(STATE)
            self.default = sub if sub in STATE else "California"
            self.sub_word = "State"
        else:
            self.names = ["Your region"]
            self.default = "Your region"
            self.sub_word = "Region"
        self._write()

    # ------------------------------------------------------------ sheet
    def _write(self):
        b = self.book
        S = self.S
        ws = b.sheet(S, "Tax Tables", "Edit these when rates change",
                     desc="Federal brackets, payroll rates and " + self.sub_word.lower() +
                          " brackets used by every calculation. Example values; editable.",
                     widths=[30, 14, 12, 12, 3, 36, 14, 14] + [13] * 40, ncols=10)
        self.ws = ws
        b.label(ws, 4, 7, "EXAMPLE VALUES: update for the current year. Not official figures.",
                size=9, bold=True, color=CLAY)
        # federal brackets
        fed = CA_FED if self.ca else US_FED if self.us else GEN_FED
        b.section(ws, 5, 2, "Federal brackets", 3)
        b.header(ws, 6, 2, ["Taxable income over", "Rate", "Rate step"])
        for i in range(NB):
            r = 7 + i
            lo, rt = fed[i] if i < len(fed) else (None, None)
            b.inp(ws, r, 2, lo, b.cur0)
            b.inp(ws, r, 3, rt, "0.00%")
            b.calc(ws, r, 4, f'=IF(B{r}="",0,C{r})' if i == 0 else f'=IF(B{r}="",0,C{r}-C{r - 1})', "0.00%")
        self.FL, self.FR, self.FS = (RNG(S, 2, 7, 2, 6 + NB), RNG(S, 3, 7, 3, 6 + NB), RNG(S, 4, 7, 4, 6 + NB))
        self.FR1 = R(S, 3, 7)
        # federal settings + payroll
        b.section(ws, 5, 7, "Federal amounts & payroll", 3)
        if self.ca:
            b.header(ws, 6, 7, ["Item", "Rest of Canada", "Quebec"])
            rows = [("Basic personal amount (federal)", CA_BPA, CA_BPA, b.cur0),
                    ("Pension plan rate (CPP / QPP), employee", 0.0595, 0.064, "0.00%"),
                    ("Pension basic exemption", 3500, 3500, b.cur0),
                    ("Max pensionable earnings (YMPE)", 74600, 74600, b.cur0),
                    ("Second pension rate (CPP2 / QPP2)", 0.04, 0.04, "0.00%"),
                    ("Second earnings ceiling (YAMPE)", 85000, 85000, b.cur0),
                    ("EI rate, employee", 0.0163, 0.0131, "0.00%"),
                    ("EI max insurable earnings", 68900, 68900, b.cur0),
                    ("QPIP rate, employee", 0, 0.00494, "0.000%"),
                    ("QPIP rate, self-employed", 0, 0.00878, "0.000%"),
                    ("QPIP max insurable earnings", 0, 103000, b.cur0)]
            ws.column_dimensions["I"].width = 14
        elif self.us:
            b.header(ws, 6, 7, ["Item", "Value"])
            rows = [("Standard deduction (single)", US_STD, None, b.cur0),
                    ("Social Security rate, employee", 0.062, None, "0.00%"),
                    ("Social Security wage base", 184500, None, b.cur0),
                    ("Medicare rate, employee", 0.0145, None, "0.00%"),
                    ("Additional Medicare rate", 0.009, None, "0.00%"),
                    ("Additional Medicare threshold", 200000, None, b.cur0),
                    ("Self-employment earnings factor", 0.9235, None, "0.00%"),
                    ("Supplemental (bonus) flat withholding", 0.22, None, "0.00%")]
        else:
            b.header(ws, 6, 7, ["Item", "Value"])
            rows = [("Personal allowance (tax-free amount)", 12000, None, b.cur0),
                    ("Social insurance rate, employee", 0.06, None, "0.00%"),
                    ("Social insurance earnings cap", 150000, None, b.cur0),
                    ("Health levy rate", 0.015, None, "0.00%"),
                    ("Extra levy rate", 0.0, None, "0.00%"),
                    ("Extra levy threshold", 1000000, None, b.cur0),
                    ("Self-employment earnings factor", 1.0, None, "0.00%"),
                    ("Bonus flat withholding", 0.20, None, "0.00%")]
        self.P = {}
        for i, (lab, v1, v2, fmt) in enumerate(rows):
            r = 7 + i
            b.label(ws, r, 7, lab)
            b.inp(ws, r, 8, v1, fmt)
            if self.ca:
                b.inp(ws, r, 9, v2, fmt)
            self.P[lab] = r
        # sub-jurisdiction matrix
        r0 = 22
        self.r0 = r0
        b.section(ws, r0 - 1, 2, f"{self.sub_word} brackets (one column each)", 6)
        n = len(self.names)
        c0 = 3
        self.c0, self.cN = c0, c0 + n - 1
        labels = (["Deduction from income", "Personal amount (credit at lowest rate)", "Federal tax abatement",
                   "Payroll levy (SDI / PFL), employee"] +
                  [f"Bracket {i + 1}: income over" for i in range(NB)] +
                  [f"Bracket {i + 1}: rate" for i in range(NB)] +
                  [f"Bracket {i + 1}: rate step" for i in range(NB)])
        b.label(ws, r0, 2, self.sub_word, bold=True)
        for i, lab in enumerate(labels):
            b.label(ws, r0 + 1 + i, 2, lab, size=9)
        for j, nm in enumerate(self.names):
            c = c0 + j
            ws.column_dimensions[CL(c)].width = max(13, min(22, len(nm) * 0.95))
            hc = b.calc(ws, r0, c, nm, bold=True, align="center")
            hc.alignment = hc.alignment.copy(wrap_text=True)
            if self.ca:
                th, rt, pa, ab = PROV[nm]
                ded, lev = 0, 0
            elif self.us:
                th, rt, ded, lev = STATE[nm]
                pa, ab = 0, 0
            else:
                th, rt, ded, pa, ab, lev = [0], [5.0], 0, 0, 0, 0
            b.inp(ws, r0 + 1, c, ded, b.cur0)
            b.inp(ws, r0 + 2, c, pa, b.cur0)
            b.inp(ws, r0 + 3, c, ab, "0.0%")
            b.inp(ws, r0 + 4, c, lev / 100.0, "0.00%")
            for i in range(NB):
                b.inp(ws, r0 + 5 + i, c, th[i] if i < len(th) else None, b.cur0)
                b.inp(ws, r0 + 5 + NB + i, c, rt[i] / 100.0 if i < len(rt) else None, "0.00%")
                rr, rp = r0 + 5 + NB + i, r0 + 5 + i
                L = CL(c)
                prev = "0" if i == 0 else f"{L}{rr - 1}"
                b.calc(ws, r0 + 5 + 2 * NB + i, c, f'=IF({L}{rp}="",0,{L}{rr}-{prev})', "0.00%")
        ws.row_dimensions[r0].height = 30
        last = r0 + 4 + 3 * NB
        b.note(ws, last + 2, 2, "Brackets are example single-filer / individual figures. Each bracket's rate applies "
                                "to income above its threshold. Edit any shaded figure, or type a new "
                                f"{self.sub_word.lower()} into an empty column.")
        if self.us:
            b.note(ws, last + 3, 2, "Not modelled: local / city / county income taxes, credits and itemized "
                                    "deductions. Add a local rate on the calculator if you pay one.")
        elif self.ca:
            b.note(ws, last + 3, 2, "Not modelled: Ontario surtax and health premium, credits other than the basic "
                                    "personal amount, and the CPP enhanced-contribution deduction.")
        self.hdr = RNG(S, c0, r0, self.cN, r0)
        self.last_row = last
        ws.freeze_panes = "C6"

    # ------------------------------------------------------------ fragments
    def bind(self, sel_ref):
        """sel_ref: absolute reference to the cell holding the chosen province / state."""
        self.sel = sel_ref
        self.k = f"MATCH({sel_ref},{self.hdr},0)"

    def _row(self, off):
        return RNG(self.S, self.c0, self.r0 + off, self.cN, self.r0 + off)

    def _one(self, off):
        return f"INDEX({self._row(off)},1,{self.k})"

    def _col(self, first_off):
        rng = RNG(self.S, self.c0, self.r0 + first_off, self.cN, self.r0 + first_off + NB - 1)
        return f"INDEX({rng},0,{self.k})"

    def pv(self, label):
        """Payroll value (Quebec column picked automatically in Canada)."""
        r = self.P[label]
        if self.ca:
            return f'IF({self.sel}="Quebec",{R(self.S, 9, r)},{R(self.S, 8, r)})'
        return R(self.S, 8, r)

    def fed(self, x):
        """Federal income tax on taxable income x (x = income after RRSP / 401(k) / pre-tax items)."""
        if self.ca:
            g = f"SUMPRODUCT(({x}>{self.FL})*({x}-{self.FL})*{self.FS})"
            return (f"MAX(0,{g}-{self.pv('Basic personal amount (federal)')}*{self.FR1})"
                    f"*(1-{self._one(3)})")
        std = R(self.S, 8, self.P["Standard deduction (single)" if self.us else "Personal allowance (tax-free amount)"])
        t = f"MAX(0,{x}-{std})"
        return f"SUMPRODUCT(({t}>{self.FL})*({t}-{self.FL})*{self.FS})"

    def sub(self, x):
        lo, st = self._col(5), self._col(5 + 2 * NB)
        r1 = f"INDEX({self._col(5 + NB)},1)"
        s = f"MAX(0,{x}-{self._one(1)})"
        g = f"SUMPRODUCT(({s}>{lo})*({s}-{lo})*{st})"
        return f"MAX(0,{g}-{self._one(2)}*{r1})"

    def income_tax(self, x):
        return f"({self.fed(x)})+({self.sub(x)})"

    def payroll(self, gross):
        """Employee payroll contributions on employment income `gross`."""
        if self.ca:
            pv = self.pv
            cpp = (f"MAX(0,MIN({gross},{pv('Max pensionable earnings (YMPE)')})-{pv('Pension basic exemption')})"
                   f"*{pv('Pension plan rate (CPP / QPP), employee')}")
            cpp2 = (f"MAX(0,MIN({gross},{pv('Second earnings ceiling (YAMPE)')})-"
                    f"{pv('Max pensionable earnings (YMPE)')})*{pv('Second pension rate (CPP2 / QPP2)')}")
            ei = f"MIN({gross},{pv('EI max insurable earnings')})*{pv('EI rate, employee')}"
            qpip = f"MIN({gross},{pv('QPIP max insurable earnings')})*{pv('QPIP rate, employee')}"
            return f"({cpp})+({cpp2})+({ei})+({qpip})"
        pv = lambda k: R(self.S, 8, self.P[k])
        if self.us:
            ss = f"MIN({gross},{pv('Social Security wage base')})*{pv('Social Security rate, employee')}"
            med = f"{gross}*{pv('Medicare rate, employee')}"
            add = f"MAX(0,{gross}-{pv('Additional Medicare threshold')})*{pv('Additional Medicare rate')}"
            lev = f"{gross}*{self._one(4)}"
            return f"({ss})+({med})+({add})+({lev})"
        ss = f"MIN({gross},{pv('Social insurance earnings cap')})*{pv('Social insurance rate, employee')}"
        med = f"{gross}*{pv('Health levy rate')}"
        add = f"MAX(0,{gross}-{pv('Extra levy threshold')})*{pv('Extra levy rate')}"
        return f"({ss})+({med})+({add})"

    def se_contrib(self, net):
        """Self-employment contributions on net business income (both halves)."""
        if self.ca:
            pv = self.pv
            cpp = (f"2*MAX(0,MIN({net},{pv('Max pensionable earnings (YMPE)')})-{pv('Pension basic exemption')})"
                   f"*{pv('Pension plan rate (CPP / QPP), employee')}")
            cpp2 = (f"2*MAX(0,MIN({net},{pv('Second earnings ceiling (YAMPE)')})-"
                    f"{pv('Max pensionable earnings (YMPE)')})*{pv('Second pension rate (CPP2 / QPP2)')}")
            qpip = f"MIN({net},{pv('QPIP max insurable earnings')})*{pv('QPIP rate, self-employed')}"
            return f"({cpp})+({cpp2})+({qpip})"
        pv = lambda k: R(self.S, 8, self.P[k])
        if self.us:
            base = f"MAX(0,{net}*{pv('Self-employment earnings factor')})"
            ss = f"MIN({base},{pv('Social Security wage base')})*2*{pv('Social Security rate, employee')}"
            med = f"{base}*2*{pv('Medicare rate, employee')}"
            add = f"MAX(0,{base}-{pv('Additional Medicare threshold')})*{pv('Additional Medicare rate')}"
            return f"({ss})+({med})+({add})"
        base = f"MAX(0,{net}*{pv('Self-employment earnings factor')})"
        return (f"(MIN({base},{pv('Social insurance earnings cap')})*2*{pv('Social insurance rate, employee')})"
                f"+({base}*2*{pv('Health levy rate')})")

    def se_deductible_half(self, net):
        """Part of self-employment contributions deductible from income (employer half)."""
        if self.ca:
            pv = self.pv
            return (f"(MAX(0,MIN({net},{pv('Max pensionable earnings (YMPE)')})-{pv('Pension basic exemption')})"
                    f"*{pv('Pension plan rate (CPP / QPP), employee')}+MAX(0,MIN({net},"
                    f"{pv('Second earnings ceiling (YAMPE)')})-{pv('Max pensionable earnings (YMPE)')})"
                    f"*2*{pv('Second pension rate (CPP2 / QPP2)')})")
        return f"(({self.se_contrib(net)})-MAX(0,{net}*{R(self.S, 8, self.P['Self-employment earnings factor'])}" \
               f"-{R(self.S, 8, self.P['Additional Medicare threshold' if self.us else 'Extra levy threshold'])})" \
               f"*{R(self.S, 8, self.P['Additional Medicare rate' if self.us else 'Extra levy rate'])})/2"

    def marginal_fed_rate(self, x):
        return f"INDEX({self.FR},MATCH(MAX(0,{x}),{self.FL},1))"


# ---------------------------------------------------------------- python reference (tests)
def py_bracket(x, table):
    """table: [(lo, rate)], progressive."""
    tax = 0.0
    for i, (lo, rt) in enumerate(table):
        hi = table[i + 1][0] if i + 1 < len(table) else float("inf")
        if x > lo:
            tax += (min(x, hi) - lo) * rt
    return tax


def py_ca_tax(x, prov="Ontario"):
    fed = max(0.0, py_bracket(x, CA_FED) - CA_BPA * CA_FED[0][1])
    th, rt, pa, ab = PROV[prov]
    fed *= (1 - ab)
    tbl = list(zip(th, [r / 100 for r in rt]))
    sub = max(0.0, py_bracket(x, tbl) - pa * tbl[0][1])
    return fed, sub


def py_ca_payroll(g, quebec=False):
    rate = 0.064 if quebec else 0.0595
    cpp = max(0.0, min(g, 74600) - 3500) * rate + max(0.0, min(g, 85000) - 74600) * 0.04
    ei = min(g, 68900) * (0.0131 if quebec else 0.0163)
    qpip = min(g, 103000) * 0.00494 if quebec else 0.0
    return cpp + ei + qpip


def py_us_tax(x, state="No state income tax"):
    fed = py_bracket(max(0.0, x - US_STD), US_FED)
    th, rt, ded, lev = STATE[state]
    sub = py_bracket(max(0.0, x - ded), list(zip(th, [r / 100 for r in rt])))
    return fed, sub


def py_us_payroll(g, state="No state income tax"):
    lev = STATE[state][3] / 100
    return min(g, 184500) * 0.062 + g * 0.0145 + max(0.0, g - 200000) * 0.009 + g * lev
