#!/usr/bin/env python3
"""Regenerate Oak & Scroll brand SVGs (wordmark, mark, favicon).

Glyph outlines come from Instrument Serif (SIL OFL 1.1) and are converted to
paths so the SVGs render identically without any font installed.

Usage:
  python3 scripts/build_brand.py --regular /path/InstrumentSerif-Regular.ttf \
      --italic /path/InstrumentSerif-Italic.ttf
Fonts: https://github.com/google/fonts/tree/main/ofl/instrumentserif
"""
import argparse, os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

INK, PAPER, OAK, MOSS = "#14130F", "#F6F2EA", "#6B4E2E", "#3F5B45"
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")


def glyph_path(font, ch, size, x=0.0, y=0.0):
    gs = font.getGlyphSet(); g = gs[font.getBestCmap()[ord(ch)]]
    s = size / font["head"].unitsPerEm
    pen = SVGPathPen(gs); g.draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
    bp = BoundsPen(gs); g.draw(TransformPen(bp, (s, 0, 0, -s, x, y)))
    return pen.getCommands(), g.width * s, bp.bounds


def text_path(reg, ita, text, size, tracking, baseline):
    x = 0.0; ds = []; amp = ""; xmin = ymin = 1e9; xmax = ymax = -1e9
    for ch in text:
        f = ita if ch == "&" else reg
        if ch == " ":
            x += reg.getGlyphSet()[reg.getBestCmap()[32]].width * size / reg["head"].unitsPerEm * 1.0
            continue
        d, adv, b = glyph_path(f, ch, size, x, baseline)
        if ch == "&":
            amp = d
        else:
            ds.append(d)
        if b:
            xmin, ymin, xmax, ymax = min(xmin, b[0]), min(ymin, b[1]), max(xmax, b[2]), max(ymax, b[3])
        x += adv + tracking
    return " ".join(ds), amp, (xmin, ymin, xmax, ymax)


def rings(cx, cy, r, stroke):
    # Eccentric growth rings: each inner ring drifts toward lower-left,
    # the way real heartwood sits off-centre in an oak cross-section.
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{stroke}" stroke-width="{r*0.055:.2f}"/>']
    for i, k in enumerate((0.84, 0.70)):
        out.append(f'<circle cx="{cx - r*0.035*(i+1):.2f}" cy="{cy + r*0.03*(i+1):.2f}" r="{r*k:.2f}" fill="none" '
                   f'stroke="{stroke}" stroke-opacity="{0.55 - i*0.18:.2f}" stroke-width="{r*0.028:.2f}"/>')
    return "\n  ".join(out)


def mark_svg(ita, fg, bg=None, size=64):
    r = size / 2 - size * 0.04
    cx = cy = size / 2
    amp, _, b = glyph_path(ita, "&", size * 0.78)
    w, h = b[2] - b[0], b[3] - b[1]
    tx, ty = cx - (b[0] + w / 2), cy - (b[1] + h / 2) + size * 0.01
    bgrect = f'<rect width="{size}" height="{size}" rx="{size*0.22:.1f}" fill="{bg}"/>\n  ' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" role="img" aria-label="Oak &amp; Scroll">\n'
            f'  <title>Oak &amp; Scroll</title>\n  {bgrect}{rings(cx, cy, r, fg)}\n'
            f'  <path fill="{fg}" transform="translate({tx:.2f} {ty:.2f})" d="{amp}"/>\n</svg>\n')


def logo_svg(reg, ita, fg, accent=None):
    accent = accent or fg
    H = 64
    d, ampd, b = text_path(reg, ita, "Oak & Scroll", 50, 0.2, 0)
    gap = 16
    ty = H / 2 - (b[1] + b[3]) / 2
    tx = H + gap - b[0]
    W = H + gap + (b[2] - b[0]) + 2
    r = H / 2 - H * 0.04
    amp, _, ab = glyph_path(ita, "&", H * 0.78)
    aw, ah = ab[2] - ab[0], ab[3] - ab[1]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H}" role="img" aria-label="Oak &amp; Scroll">\n'
            f'  <title>Oak &amp; Scroll</title>\n  {rings(H/2, H/2, r, fg)}\n'
            f'  <path fill="{fg}" transform="translate({H/2-(ab[0]+aw/2):.2f} {H/2-(ab[1]+ah/2)+H*0.01:.2f})" d="{amp}"/>\n'
            f'  <path fill="{fg}" transform="translate({tx:.2f} {ty:.2f})" d="{d}"/>\n'
            f'  <path fill="{accent}" transform="translate({tx:.2f} {ty:.2f})" d="{ampd}"/>\n</svg>\n'), (W, H, d, tx, ty)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regular", required=True); ap.add_argument("--italic", required=True)
    a = ap.parse_args()
    reg, ita = TTFont(a.regular), TTFont(a.italic)
    open(os.path.join(ASSETS, "mark.svg"), "w").write(mark_svg(ita, INK))
    open(os.path.join(ASSETS, "mark-paper.svg"), "w").write(mark_svg(ita, PAPER))
    open(os.path.join(ASSETS, "favicon.svg"), "w").write(mark_svg(ita, PAPER, bg=INK))
    svg, _ = logo_svg(reg, ita, INK, OAK); open(os.path.join(ASSETS, "logo.svg"), "w").write(svg)
    svg, _ = logo_svg(reg, ita, PAPER, "#C9A57A"); open(os.path.join(ASSETS, "logo-paper.svg"), "w").write(svg)
    # currentColor variant used inline in page headers
    svg, _ = logo_svg(reg, ita, "currentColor", "var(--amp, currentColor)"); open(os.path.join(ASSETS, "logo-inline.svg"), "w").write(svg)
    import re, glob
    for f in glob.glob(os.path.join(ASSETS, "*.svg")):
        t = open(f).read()
        t = re.sub(r"-?\d+\.\d{3,}", lambda m: ("%.2f" % float(m.group())).rstrip("0").rstrip("."), t)
        open(f, "w").write(t)
    print("wrote brand SVGs to", os.path.abspath(ASSETS))
