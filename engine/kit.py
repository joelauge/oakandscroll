"""Oak & Scroll workbook kit: brand styles + layout helpers shared by every archetype.

Compatibility rules (Excel + Google Sheets import):
  * Only functions in ALLOWED_FUNCTIONS (checked by verify.lint_formulas).
  * No structured refs, no dynamic arrays, no LET/LAMBDA/XLOOKUP.
  * Data validation lists either inline ("Yes,No") or plain A1 ranges.
  * Conditional formats use CellIs / expression rules with simple fills/fonts.
"""
import datetime as dt
import hashlib
import random
import re

from openpyxl import Workbook
from openpyxl.chart import AreaChart, BarChart, DoughnutChart, LineChart, PieChart, Reference
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.chart.series import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.workbook.properties import CalcProperties
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties

from regions import region_info

# ---------------------------------------------------------------- brand
INK, PAPER, OAK, MOSS, CLAY, LINE = "14130F", "F6F2EA", "6B4E2E", "3F5B45", "A8502F", "DCD5C7"
INPUT = "FBF7EF"
MOSS_TINT, CLAY_TINT, OAK_TINT = "E3EBE3", "F4E2DA", "EFE6D8"
MUTED = "6E675C"
SERIF, SANS = "Georgia", "Arial"
CHART_COLORS = [OAK, MOSS, CLAY, "B89B72", "8FA894", "D19A7C", "4A463E", "C9BBA0", "5E7B8C", "9C7FA0"]
WORDMARK = "O A K   &   S C R O L L"
SITE = "oakandscroll.com"
VERSION = "1.0"
EDITION = "2027 Edition"

ALLOWED_FUNCTIONS = {
    "SUM", "SUMIF", "SUMIFS", "SUMPRODUCT", "COUNT", "COUNTA", "COUNTIF", "COUNTIFS", "COUNTBLANK",
    "AVERAGE", "AVERAGEIF", "AVERAGEIFS", "MIN", "MAX", "ROUND", "ROUNDUP", "ROUNDDOWN", "ABS",
    "IF", "IFERROR", "AND", "OR", "NOT", "INDEX", "MATCH", "EOMONTH", "EDATE", "DATE", "YEAR",
    "MONTH", "DAY", "TODAY", "WEEKDAY", "PMT", "IPMT", "PPMT", "FV", "PV", "NPER", "RATE", "LN",
    "POWER", "INT", "MOD", "LEFT", "RIGHT", "LEN", "UPPER", "ISNUMBER", "ISBLANK", "CEILING", "FLOOR",
    "LARGE", "SMALL", "ROW", "COLUMN", "RANK", "NA", "VLOOKUP", "MEDIAN", "SQRT", "EXP", "ROWS", "COLUMNS", "N", "TEXT", "REPT",
}


I18N = {
    "fr": {"shaded = you type here": "ombré = vous saisissez ici",
           "  unshaded = calculated, leave as is": "  non ombré = calculé, ne pas modifier",
           "How to use this template": "Mode d'emploi", "Colour key": "Légende des couleurs",
           "What's inside": "Contenu", "Good to know": "Bon à savoir", "unshaded = calculated": "non ombré = calculé",
           "On track": "Dans le budget", "Over": "Dépassé", "Version": "Version"},
    "es": {"shaded = you type here": "sombreado = escriba aquí",
           "  unshaded = calculated, leave as is": "  sin sombra = calculado, no modificar",
           "How to use this template": "Cómo usar esta plantilla", "Colour key": "Clave de colores",
           "What's inside": "Contenido", "Good to know": "Bueno saber", "unshaded = calculated": "sin sombra = calculado",
           "On track": "En camino", "Over": "Excedido", "Version": "Versión"},
}


def solid(color):
    return PatternFill(fill_type="solid", start_color=color, end_color=color)


def font(size=10, bold=False, italic=False, color=INK, serif=False):
    return Font(name=SERIF if serif else SANS, size=size, bold=bold, italic=italic, color=color)


S_LINE = Side(style="thin", color=LINE)
S_HAIR = Side(style="hair", color=LINE)
S_OAK = Side(style="medium", color=OAK)
S_OAK_THIN = Side(style="thin", color=OAK)
S_INK = Side(style="thin", color=INK)
UNLOCKED = Protection(locked=False)
LOCKED = Protection(locked=True)


def q(title):
    return "'" + title.replace("'", "''") + "'"


def A(col, row, abs_=True):
    """A1 address from numeric col/row."""
    c = CL(col) if isinstance(col, int) else col
    return f"${c}${row}" if abs_ else f"{c}{row}"


def R(sheet, col, row, abs_=True):
    return f"{q(sheet)}!{A(col, row, abs_)}"


def RNG(sheet, c1, r1, c2, r2):
    rng = f"{A(c1, r1)}:{A(c2, r2)}"
    return f"{q(sheet)}!{rng}" if sheet else rng


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-") or "template"


def as_list(value, default=None):
    """Tolerate params that are lists of strings, lists of dicts, comma strings, or junk."""
    out = []
    if isinstance(value, str):
        value = [v for v in re.split(r"[,;\n]", value)]
    if isinstance(value, (list, tuple)):
        for v in value:
            if isinstance(v, dict):
                v = v.get("name") or v.get("label") or v.get("title") or v.get("category") or ""
            v = str(v).strip() if v is not None else ""
            if v and v.lower() not in [o.lower() for o in out]:
                out.append(v[:60])
    return out if out else list(default or [])


def pick(value, allowed, default):
    v = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    for a in allowed:
        if v == a:
            return a
    for a in allowed:  # fuzzy: "50/30/20" -> 50_30_20, "bi-weekly" -> biweekly
        if a.replace("_", "") == re.sub(r"[^a-z0-9]", "", v):
            return a
    return default


class Book:
    """One workbook under construction."""

    def __init__(self, spec, anchor=None, edition=None):
        spec = spec if isinstance(spec, dict) else {}
        self.edition = str(edition or "site").lower()
        self.site = "" if self.edition == "etsy" else SITE
        self.spec = spec
        self.name = str(spec.get("name") or spec.get("title") or "Oak & Scroll Template").strip()
        self.slug = str(spec.get("slug") or slugify(self.name))
        self.summary = str(spec.get("summary") or spec.get("description") or "").strip()
        p = spec.get("params")
        self.params = p if isinstance(p, dict) else {}
        self.region = region_info(spec.get("region"))
        self.anchor = anchor or dt.date(2027, 1, 1)
        seed = int(hashlib.sha1(self.slug.encode()).hexdigest()[:8], 16)
        self.rng = random.Random(seed)
        sym = self.region["symbol"]
        self.cur = f'"{sym}"#,##0.00;-"{sym}"#,##0.00'
        self.cur0 = f'"{sym}"#,##0;-"{sym}"#,##0'
        self.pct = "0.0%"
        self.pct0 = "0%"
        self.date = "mmm d, yyyy"
        self.month = "mmm yyyy"
        self.mon = "mmm"
        self.num = "#,##0"
        self.num1 = "#,##0.0"
        self.num2 = "#,##0.00"
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.start_ws = self.wb.create_sheet("Start Here")
        self.notes = []          # (sheet title, description) for Start Here
        self.lists_ws = None
        self._lists_next_col = 2
        self.lang = str(self.params.get("language") or spec.get("language") or "en").lower()[:2]
        self.charts = 0

    def t(self, text):
        return I18N.get(self.lang, {}).get(text, text)

    # ------------------------------------------------------------ sheets
    def sheet(self, title, heading=None, subtitle="", desc="", widths=None, ncols=10, tab=OAK,
              legend=True, gridlines=False):
        ws = self.wb.create_sheet(title[:31])
        ws.sheet_properties.tabColor = tab
        ws.sheet_view.showGridLines = gridlines
        ws.sheet_view.zoomScale = 100
        ws.column_dimensions["A"].width = 2.5
        if widths:
            items = widths.items() if isinstance(widths, dict) else enumerate(widths, start=2)
            for c, w in items:
                ws.column_dimensions[CL(c)].width = w
        last = max(ncols + 1, 8)
        for r in range(1, 5):
            for c in range(1, last + 1):
                ws.cell(r, c).fill = solid(PAPER)
        for c in range(1, last + 1):
            ws.cell(4, c).border = Border(bottom=S_OAK)
        ws.row_dimensions[1].height = 8
        ws.row_dimensions[2].height = 30
        ws.row_dimensions[3].height = 17
        ws.row_dimensions[4].height = 20
        ws.row_dimensions[5].height = 10
        self.label(ws, 2, 2, heading or title, size=20, serif=True)
        self.label(ws, 3, 2, subtitle or self.name, size=10, italic=True, serif=True, color=OAK)
        wm = ws.cell(2, last, WORDMARK)
        wm.font = font(9, color=OAK, serif=True)
        wm.alignment = Alignment(horizontal="right", vertical="center")
        if self.site:
            ws.cell(3, last, self.site).font = font(8, color=MUTED)
            ws.cell(3, last).alignment = Alignment(horizontal="right")
        if legend:
            span_end, acc = 2, 0.0
            for cc_ in range(2, last):
                acc += ws.column_dimensions[CL(cc_)].width or 8.43
                span_end = cc_
                if acc >= 22:
                    break
            if span_end > 2:
                ws.merge_cells(start_row=4, start_column=2, end_row=4, end_column=span_end)
            sw = ws.cell(4, 2, self.t("shaded = you type here"))
            sw.fill = solid(INPUT)
            sw.font = font(8, italic=True, color=OAK)
            sw.alignment = Alignment(vertical="center", indent=1)
            sw.border = Border(left=S_OAK_THIN, top=S_LINE, bottom=S_OAK, right=S_LINE)
            cc = ws.cell(4, span_end + 1, self.t("  unshaded = calculated, leave as is"))
            cc.font = font(8, italic=True, color=MUTED)
            cc.alignment = Alignment(vertical="center")
        # print setup: landscape, fit to width
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.print_options.horizontalCentered = True
        ws.page_margins.left = ws.page_margins.right = 0.4
        ws.page_margins.top = ws.page_margins.bottom = 0.5
        ws.oddFooter.center.text = ("Oak & Scroll  ·  " + self.site + "  ·  &P / &N") if self.site \
            else "Oak & Scroll  ·  &P / &N"
        ws.oddFooter.center.size = 8
        if desc:
            self.notes.append((ws.title, desc))
        return ws

    # ------------------------------------------------------------ cells
    def label(self, ws, r, c, text, size=10, bold=False, italic=False, color=INK, serif=False,
              align=None, wrap=False, indent=0):
        cell = ws.cell(r, c, text)
        cell.font = font(size, bold, italic, color, serif)
        if align or wrap or indent:
            cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=wrap, indent=indent)
        return cell

    def note(self, ws, r, c, text):
        return self.label(ws, r, c, text, size=8, italic=True, color=MUTED)

    def section(self, ws, r, c, text, span=4):
        cell = self.label(ws, r, c, text, size=12, serif=True, color=OAK)
        for cc in range(c, c + span):
            ws.cell(r, cc).border = Border(bottom=S_LINE)
        ws.row_dimensions[r].height = 22
        return cell

    def header(self, ws, r, c, labels, height=30):
        for i, text in enumerate(labels):
            cell = ws.cell(r, c + i, str(text).upper())
            cell.font = font(8, bold=True, color=OAK)
            cell.fill = solid(PAPER)
            cell.alignment = Alignment(horizontal="center" if i else "left", vertical="center",
                                       wrap_text=True, indent=0 if i else 1)
            cell.border = Border(top=S_LINE, bottom=S_OAK_THIN)
        ws.row_dimensions[r].height = height
        return list(range(c, c + len(labels)))

    def inp(self, ws, r, c, value=None, fmt=None, align=None, bold=False):
        cell = ws.cell(r, c)
        if value is not None:
            cell.value = value
        cell.fill = solid(INPUT)
        cell.font = font(10, bold=bold)
        cell.border = Border(bottom=S_LINE, right=Side(style="hair", color="EAE3D6"))
        cell.protection = UNLOCKED
        if fmt:
            cell.number_format = fmt
        if align:
            cell.alignment = Alignment(horizontal=align, vertical="center")
        return cell

    def calc(self, ws, r, c, value, fmt=None, bold=False, size=10, color=INK, serif=False,
             align=None, border=True):
        cell = ws.cell(r, c, value)
        cell.font = font(size, bold, color=color, serif=serif)
        cell.protection = LOCKED
        if border:
            cell.border = Border(bottom=S_HAIR)
        if fmt:
            cell.number_format = fmt
        if align:
            cell.alignment = Alignment(horizontal=align, vertical="center")
        return cell

    def total(self, ws, r, c, value, fmt=None, label=False):
        cell = ws.cell(r, c, value)
        cell.font = font(10, bold=True, serif=label)
        cell.border = Border(top=S_INK, bottom=S_INK)
        cell.protection = LOCKED
        if fmt:
            cell.number_format = fmt
        return cell

    def kpi(self, ws, r, c, label, formula, fmt=None, span=2, color=INK):
        if span > 1:
            ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=c + span - 1)
            ws.merge_cells(start_row=r + 1, start_column=c, end_row=r + 1, end_column=c + span - 1)
        lab = ws.cell(r, c, label.upper())
        lab.font = font(8, bold=True, color=OAK)
        lab.alignment = Alignment(horizontal="left", vertical="bottom", indent=1)
        val = ws.cell(r + 1, c, formula)
        val.font = font(18, color=color, serif=True)
        val.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        if fmt:
            val.number_format = fmt
        for cc in range(c, c + span):
            ws.cell(r, cc).fill = solid(PAPER)
            ws.cell(r + 1, cc).fill = solid(PAPER)
            ws.cell(r + 1, cc).border = Border(bottom=S_OAK)
        ws.row_dimensions[r].height = 18
        ws.row_dimensions[r + 1].height = 32
        return val

    def input_block(self, ws, r, c, rows, label_width_cols=1):
        """rows: list of (label, value, fmt[, note]). Returns {label: address}."""
        addr = {}
        for i, row in enumerate(rows):
            lab, val, fmt = row[0], row[1], row[2]
            self.label(ws, r + i, c, lab)
            self.inp(ws, r + i, c + label_width_cols, val, fmt)
            if len(row) > 3 and row[3]:
                self.note(ws, r + i, c + label_width_cols + 1, row[3])
            addr[lab] = (c + label_width_cols, r + i)
        return addr

    # ------------------------------------------------------------ validation & formats
    def dv_list(self, ws, sqref, source, prompt=None, strict=False):
        """source: python list (inline) or a range string like "'Lists'!$B$7:$B$40"."""
        if isinstance(source, (list, tuple)):
            formula = '"' + ",".join(str(s).replace(",", " ") for s in source) + '"'
        else:
            formula = source
        dv = DataValidation(type="list", formula1=formula, allow_blank=True)
        dv.errorStyle = "stop" if strict else "warning"
        dv.error = "Pick from the list (edit lists on the Lists sheet)."
        dv.errorTitle = "Oak & Scroll"
        dv.showErrorMessage = True
        if prompt:
            dv.prompt = prompt
            dv.showInputMessage = True
        ws.add_data_validation(dv)
        dv.add(sqref)
        return dv

    def dv_number(self, ws, sqref, minimum=0):
        dv = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1=str(minimum),
                            allow_blank=True)
        dv.errorStyle = "warning"
        dv.error = "Expected a number."
        dv.showErrorMessage = True
        ws.add_data_validation(dv)
        dv.add(sqref)

    def cf_expr(self, ws, sqref, formula, color=None, fill=None, bold=False):
        ws.conditional_formatting.add(sqref, FormulaRule(
            formula=[formula], font=Font(color=color, bold=bold) if (color or bold) else None,
            fill=solid(fill) if fill else None, stopIfTrue=False))

    def cf_cell(self, ws, sqref, op, values, color=None, fill=None, bold=False):
        ws.conditional_formatting.add(sqref, CellIsRule(
            operator=op, formula=[str(v) for v in values],
            font=Font(color=color, bold=bold) if (color or bold) else None,
            fill=solid(fill) if fill else None))

    def cf_status(self, ws, sqref, topleft, good=("On track",), bad=("Over",), warn=()):
        for t in bad:
            self.cf_expr(ws, sqref, f'{topleft}="{t}"', CLAY, CLAY_TINT, True)
        for t in good:
            self.cf_expr(ws, sqref, f'{topleft}="{t}"', MOSS, MOSS_TINT, True)
        for t in warn:
            self.cf_expr(ws, sqref, f'{topleft}="{t}"', OAK, OAK_TINT, True)

    def cf_signed(self, ws, sqref):
        self.cf_cell(ws, sqref, "lessThan", [0], CLAY)
        self.cf_cell(ws, sqref, "greaterThan", [0], MOSS)

    # ------------------------------------------------------------ lists sheet
    def lists(self):
        if self.lists_ws is None:
            self.lists_ws = self.sheet(
                "Lists", "Dropdown Lists", "Edit these to change every dropdown in the workbook",
                desc="Your dropdown lists. Rename, add or delete items here.", ncols=12, tab=LINE)
            self.note(self.lists_ws, 6, 2, "Type over any item, or add new ones in the shaded rows below "
                                           "each list. Dropdowns update automatically.")
        return self.lists_ws

    def add_list(self, title, values, capacity=40):
        ws = self.lists()
        c = self._lists_next_col
        self._lists_next_col += 2
        ws.column_dimensions[CL(c)].width = 26
        ws.column_dimensions[CL(c + 1)].width = 3
        self.header(ws, 8, c, [title])
        for i in range(capacity):
            self.inp(ws, 9 + i, c, values[i] if i < len(values) else None)
        ws.freeze_panes = "A9"
        return RNG("Lists", c, 9, c, 8 + capacity)

    # ------------------------------------------------------------ charts
    def _style_chart(self, ch, title, w, h):
        ch.title = title
        ch.width, ch.height = w, h
        ch.style = 2
        try:
            ch.legend.position = "b"
        except AttributeError:
            pass
        for ax_name in ("x_axis", "y_axis"):
            ax = getattr(ch, ax_name, None)
            if ax is not None:
                ax.delete = False
                try:
                    ax.majorGridlines = None if ax_name == "x_axis" else ax.majorGridlines
                    if ax_name == "y_axis" and ax.majorGridlines is not None:
                        ax.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill=LINE))
                except Exception:
                    pass
        self.charts += 1
        return ch

    def _color_series(self, ch, colors=None, line=False):
        colors = colors or CHART_COLORS
        for i, s in enumerate(ch.series):
            col = colors[i % len(colors)]
            if line:
                s.graphicalProperties.line.solidFill = col
                s.graphicalProperties.line.width = 28000
                s.smooth = False
            else:
                s.graphicalProperties.solidFill = col
                s.graphicalProperties.line.solidFill = col

    def bar_chart(self, ws, anchor, cats, series, title, w=17, h=8.5, horizontal=False,
                  stacked=False, colors=None, numfmt=None):
        """series: list of (sheet, col, r_header, r_last) - header row gives the series name."""
        ch = BarChart()
        ch.type = "bar" if horizontal else "col"
        if stacked:
            ch.grouping = "stacked"
            ch.overlap = 100
        else:
            ch.overlap = -10
        ch.gapWidth = 60
        for (sws, col, r0, r1) in series:
            ch.add_data(Reference(sws, min_col=col, min_row=r0, max_row=r1), titles_from_data=True)
        ch.set_categories(cats)
        self._style_chart(ch, title, w, h)
        self._color_series(ch, colors)
        if numfmt:
            ch.y_axis.numFmt = numfmt
            ch.y_axis.number_format = numfmt
        if horizontal:
            ch.x_axis.scaling.orientation = "maxMin"
            ch.x_axis.tickLblSkip = 1
        ws.add_chart(ch, anchor)
        return ch

    def line_chart(self, ws, anchor, cats, series, title, w=17, h=8.5, colors=None, numfmt=None):
        ch = LineChart()
        for (sws, col, r0, r1) in series:
            ch.add_data(Reference(sws, min_col=col, min_row=r0, max_row=r1), titles_from_data=True)
        ch.set_categories(cats)
        self._style_chart(ch, title, w, h)
        self._color_series(ch, colors, line=True)
        for s in ch.series:
            s.marker.symbol = "none"
        if numfmt:
            ch.y_axis.numFmt = numfmt
            ch.y_axis.number_format = numfmt
        ws.add_chart(ch, anchor)
        return ch

    def area_chart(self, ws, anchor, cats, series, title, w=17, h=8.5, stacked=True, numfmt=None):
        ch = AreaChart()
        ch.grouping = "stacked" if stacked else "standard"
        for (sws, col, r0, r1) in series:
            ch.add_data(Reference(sws, min_col=col, min_row=r0, max_row=r1), titles_from_data=True)
        ch.set_categories(cats)
        self._style_chart(ch, title, w, h)
        self._color_series(ch)
        if numfmt:
            ch.y_axis.numFmt = numfmt
            ch.y_axis.number_format = numfmt
        ws.add_chart(ch, anchor)
        return ch

    def pie_chart(self, ws, anchor, cats, data_ref, title, w=12, h=8.5, n=8, doughnut=True):
        ch = DoughnutChart(holeSize=55) if doughnut else PieChart()
        ch.add_data(data_ref, titles_from_data=True)
        ch.set_categories(cats)
        ch.title = title
        ch.width, ch.height = w, h
        ch.legend.position = "r"
        s = ch.series[0]
        for i in range(n):
            pt = DataPoint(idx=i)
            pt.graphicalProperties.solidFill = CHART_COLORS[i % len(CHART_COLORS)]
            pt.graphicalProperties.line.solidFill = "FFFFFF"
            s.dPt.append(pt)
        self.charts += 1
        ws.add_chart(ch, anchor)
        return ch

    # ------------------------------------------------------------ start here
    def build_start(self, steps, tips=None, headline=None):
        ws = self.start_ws
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.tabColor = INK
        ws.column_dimensions["A"].width = 3
        ws.column_dimensions["B"].width = 5
        ws.column_dimensions["C"].width = 30
        ws.column_dimensions["D"].width = 70
        ws.column_dimensions["E"].width = 4
        for r in range(1, 60):
            for c in range(1, 6):
                ws.cell(r, c).fill = solid(PAPER)
        ws.row_dimensions[2].height = 22
        wm = ws.cell(2, 2, WORDMARK)
        wm.font = font(11, color=OAK, serif=True)
        ws.cell(3, 2).border = Border(bottom=S_OAK)
        for c in range(2, 5):
            ws.cell(3, c).border = Border(bottom=S_OAK)
        ws.row_dimensions[5].height = 46
        ws.merge_cells("B5:D5")
        t = ws.cell(5, 2, self.name)
        t.font = font(24, serif=True)
        t.alignment = Alignment(vertical="center", wrap_text=True)
        ws.merge_cells("B6:D6")
        sub = headline or self.summary or "A calm, well-made spreadsheet for your money."
        s = ws.cell(6, 2, sub)
        s.font = font(11, italic=True, color=OAK, serif=True)
        s.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[6].height = max(20, 16 * (1 + len(sub) // 95))

        r = 8
        self.label(ws, r, 2, self.t("How to use this template"), size=13, serif=True)
        for c in range(2, 5):
            ws.cell(r, c).border = Border(bottom=S_LINE)
        r += 1
        for i, (head, body) in enumerate(steps[:4], start=1):
            n = ws.cell(r, 2, i)
            n.font = font(16, serif=True, color=OAK)
            n.alignment = Alignment(horizontal="center", vertical="top")
            self.label(ws, r, 3, head, bold=True).alignment = Alignment(vertical="top", wrap_text=True)
            b = ws.cell(r, 4, body)
            b.font = font(10)
            b.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[r].height = max(30, 15 * (1 + len(body) // 80))
            r += 1

        r += 1
        self.label(ws, r, 2, self.t("Colour key") if self.region["spelling"] != "us" else "Color key",
                   size=13, serif=True)
        for c in range(2, 5):
            ws.cell(r, c).border = Border(bottom=S_LINE)
        r += 1
        key = ws.cell(r, 3, self.t("shaded = you type here"))
        key.fill = solid(INPUT)
        key.font = font(10, color=OAK)
        key.border = Border(left=S_OAK_THIN, top=S_LINE, bottom=S_LINE, right=S_LINE)
        self.label(ws, r, 4, "Shaded cells are yours: type over the sample data or clear it "
                             "(select, then Delete).", wrap=True)
        r += 1
        self.label(ws, r, 3, self.t("unshaded = calculated"))
        self.label(ws, r, 4, "Formulas live here. Leave them be and they will do the maths for you."
                   if self.region["spelling"] != "us" else
                   "Formulas live here. Leave them be and they will do the math for you.", wrap=True)
        r += 1
        self.label(ws, r, 3, "On track", bold=True, color=MOSS).fill = solid(MOSS_TINT)
        self.label(ws, r, 4, "Moss means you are within plan.")
        r += 1
        self.label(ws, r, 3, "Over", bold=True, color=CLAY).fill = solid(CLAY_TINT)
        self.label(ws, r, 4, "Clay means over budget, behind, or worth a second look.")
        r += 2

        self.label(ws, r, 2, self.t("What's inside"), size=13, serif=True)
        for c in range(2, 5):
            ws.cell(r, c).border = Border(bottom=S_LINE)
        r += 1
        for title, desc in self.notes:
            cell = self.label(ws, r, 3, title, bold=True)
            cell.hyperlink = f"#{q(title)}!A1"
            cell.font = font(10, bold=True, color=OAK)
            self.label(ws, r, 4, desc, wrap=True)
            ws.row_dimensions[r].height = max(16, 15 * (1 + len(desc) // 85))
            r += 1
        r += 1

        self.label(ws, r, 2, self.t("Good to know"), size=13, serif=True)
        for c in range(2, 5):
            ws.cell(r, c).border = Border(bottom=S_LINE)
        r += 1
        base_tips = [
            ("Google Sheets", "Upload the .xlsx to Google Drive, then File > Import > Upload "
                              "(or open it and choose File > Save as Google Sheets). Everything here "
                              "uses formulas that work in both Excel and Sheets."),
            ("Currency", f"Amounts are in {self.region['code']} ({self.region['country']}). "
                         "Change the format via Format > Number if you need to."),
            ("Lock formulas", "Optional: Review > Protect Sheet (Excel) or Data > Protect ranges "
                              "(Sheets). Shaded input cells are already set as unlocked."),
            ("Sample data", "The workbook opens with example numbers so you can see it working. "
                            "Clear the shaded cells and add your own."),
        ]
        for head, body in (tips or []) + base_tips:
            self.label(ws, r, 3, head, bold=True).alignment = Alignment(vertical="top")
            b = self.label(ws, r, 4, body, wrap=True)
            b.alignment = Alignment(wrap_text=True, vertical="top")
            ws.row_dimensions[r].height = max(16, 15 * (1 + len(body) // 80))
            r += 1
        r += 1
        for c in range(2, 5):
            ws.cell(r, c).border = Border(top=S_OAK)
        self.label(ws, r + 1, 2, WORDMARK, size=9, serif=True, color=OAK)
        self.label(ws, r + 1, 4, f"Version {VERSION}  ·  {EDITION}" + (f"  ·  {self.site}" if self.site else ""), size=9,
                   color=MUTED, align="right")
        self.label(ws, r + 2, 4, "For personal planning and education. Not financial, tax or "
                                 "legal advice.", size=8, italic=True, color=MUTED, align="right")
        for rr in range(r, r + 4):
            for c in range(1, 6):
                ws.cell(rr, c).fill = solid(PAPER)
        ws.page_setup.orientation = "portrait"
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0

    # ------------------------------------------------------------ finish
    def _fit_labels(self):
        """Widen a column when a label would be cut off by a filled cell to its right."""
        for ws in self.wb.worksheets:
            if ws.title == "Start Here":
                continue
            merged = set()
            for mr in ws.merged_cells.ranges:
                for r in range(mr.min_row, mr.max_row + 1):
                    for c in range(mr.min_col, mr.max_col + 1):
                        merged.add((r, c))
            need = {}
            for row in ws.iter_rows(min_row=5):
                for c in row:
                    v = c.value
                    if not isinstance(v, str) or v.startswith("=") or (c.row, c.column) in merged:
                        continue
                    if c.alignment is not None and c.alignment.wrap_text:
                        continue
                    right = ws.cell(c.row, c.column + 1).value
                    if right is None or right == "":
                        continue
                    size = (c.font.sz or 10) if c.font else 10
                    w = len(v) * size / 10.0 * (1.1 if c.font is not None and c.font.b else 1.0) + 1.5
                    need[c.column] = max(need.get(c.column, 0), min(w, 58))
            for col, w in need.items():
                cd = ws.column_dimensions[CL(col)]
                if (cd.width or 8.43) < w:
                    cd.width = round(w, 1)

    def finalize(self):
        self._fit_labels()
        if self.lists_ws is not None:
            self.wb.move_sheet(self.lists_ws, offset=len(self.wb.sheetnames) - 1 -
                               self.wb.sheetnames.index(self.lists_ws.title))
        self.wb.active = 0
        for ws in self.wb.worksheets:
            ws.sheet_view.tabSelected = ws.title == "Start Here"
        self.wb.calculation = CalcProperties(fullCalcOnLoad=True)
        props = self.wb.properties
        props.creator = "Oak & Scroll"
        props.lastModifiedBy = "Oak & Scroll"
        props.title = self.name
        props.subject = self.summary[:250]
        props.keywords = self.site or "Oak & Scroll"
        props.created = dt.datetime(2026, 12, 1)
        props.modified = dt.datetime(2026, 12, 1)

    def save(self, path):
        self.finalize()
        self.wb.save(path)
        return path


def month_starts(year, n=12, start_month=1):
    out = []
    y, m = year, start_month
    for _ in range(n):
        out.append(dt.date(y, m, 1))
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return out
