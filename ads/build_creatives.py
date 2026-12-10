"""Build Meta ad creatives for the Debt Payoff Tracker from real renders of the workbook.

Outputs ads/creatives/<name>-feed.jpg (1080x1350, 4:5) and <name>-story.jpg (1080x1920, 9:16).
Every number shown is a real render of templates/debt-payoff-tracker.xlsx (sample data).
"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "renders")
OUT = os.path.join(HERE, "creatives")
F = os.path.join(HERE, "fonts")

INK = (20, 19, 15)
PAPER = (246, 242, 234)
PAPER2 = (237, 231, 218)
OAK = (107, 78, 46)
MOSS = (63, 91, 69)
MUTED = (94, 88, 77)
LINE = (220, 213, 199)


def font(name, size):
    return ImageFont.truetype(os.path.join(F, name), size)


SERIF = lambda s: font("instrument-serif-400.ttf", s)
SERIF_I = lambda s: font("instrument-serif-400-italic.ttf", s)
SANS = lambda s, w=400: font(f"inter-tight-{w}.ttf", s)


def wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def tracked(draw, xy, text, fnt, fill, spacing):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + spacing
    return x


def card(canvas, img, box, radius=14):
    """Paste a render as a paper card with a soft shadow, fitted to box width, cropped to box height."""
    x0, y0, x1, y1 = box
    w = x1 - x0
    im = img.copy()
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    vis = min(w, canvas.width - x0)  # a card wider than the canvas bleeds off the right edge
    im = im.crop((0, 0, vis, min(im.height, y1 - y0)))
    w = vis
    h = im.height
    shadow = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((40, 48, 40 + w, 48 + h), radius, fill=(40, 30, 15, 60))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas.paste(shadow, (x0 - 40, y0 - 40), shadow)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    canvas.paste(im.convert("RGB"), (x0, y0), mask)
    ImageDraw.Draw(canvas).rounded_rectangle((x0, y0, x0 + w - 1, y0 + h - 1), radius, outline=LINE, width=2)
    return y0 + h


def frame(size, headline, sub, eyebrow="DEBT PAYOFF TRACKER"):
    W, H = size
    c = Image.new("RGB", size, PAPER)
    d = ImageDraw.Draw(c)
    m = 64
    top = 72 if H < 1600 else 150
    tracked(d, (m, top), "OAK & SCROLL", SANS(22, 600), OAK, 5)
    ew = d.textlength(eyebrow, font=SANS(20, 500)) + 2.5 * len(eyebrow)
    tracked(d, (W - m - ew, top + 1), eyebrow, SANS(20, 500), MUTED, 2.5)
    d.line((m, top + 46, W - m, top + 46), fill=OAK, width=2)
    hs = 84 if H < 1600 else 96
    y = top + 84
    for ln in wrap(d, headline, SERIF(hs), W - 2 * m):
        d.text((m, y), ln, font=SERIF(hs), fill=INK)
        y += int(hs * 1.02)
    y += 26
    for ln in wrap(d, sub, SANS(32), W - 2 * m):
        d.text((m, y), ln, font=SANS(32), fill=MUTED)
        y += 44
    return c, d, y + 36


def footer(c, d, text="$19 once  ·  Excel & Google Sheets  ·  oakandscroll.com"):
    W, H = c.size
    band = 128 if H < 1600 else 260
    d.rectangle((0, H - band, W, H), fill=INK)
    f = SANS(30, 500)
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, H - band + (band - 38) / 2 if H < 1600 else H - band + 60), text, font=f, fill=PAPER)


def ensure(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def build(name, size, headline, sub, cards, bleed=1.0):
    c, d, y = frame(size, headline, sub)
    W, H = size
    band = 128 if H < 1600 else 260
    bottom = H - band - 56
    imgs = []
    for img, crop in cards:
        src = Image.open(os.path.join(R, img)).convert("RGB")
        sw, sh = src.size
        imgs.append(src.crop((int(crop[0] * sw), int(crop[1] * sh), int(crop[2] * sw), int(crop[3] * sh))))
    cw = int((W - 128) * bleed)
    gap = 36
    total = sum(int(i.height * cw / i.width) for i in imgs) + gap * (len(imgs) - 1)
    room = bottom - y
    if total > room:  # shrink cards to fit
        cw = int(cw * room / total)
        total = room
    yy = y + max(0, (room - total) // 2)
    for i in imgs:
        x0 = 64 if bleed > 1 else (W - cw) // 2
        yy = card(c, i, (x0, yy, x0 + cw, bottom)) + gap
    footer(c, d)
    out = ensure(os.path.join(OUT, f"{name}-{'feed' if H < 1600 else 'story'}.jpg"))
    c.save(out, quality=92)
    return out


def checklist(size):
    c, d, y = frame(size, "$19 once. No bank login. No subscription.",
                    "A debt payoff tracker you own: one file for Excel and Google Sheets.")
    W, H = size
    items = [
        "Log each payment with its date and amount",
        "Snowball, avalanche or your own order",
        "Lump sums, 0% promos and paused debts",
        "Up to 30 debts, including a loan from family",
        "Canada edition for lines of credit and CRA balances",
    ]
    y += 6
    for it in items:
        d.ellipse((64, y + 10, 64 + 22, y + 32), fill=MOSS)
        d.line((70, y + 21, 74, y + 26), fill=PAPER, width=3)
        d.line((74, y + 26, 81, y + 15), fill=PAPER, width=3)
        for k, ln in enumerate(wrap(d, it, SANS(36, 500), W - 200)):
            d.text((108, y + k * 46), ln, font=SANS(36, 500), fill=INK)
        y += 46 * len(wrap(d, it, SANS(36, 500), W - 200)) + 26
    band = 128 if H < 1600 else 260
    src = Image.open(os.path.join(R, "dashboard.png")).convert("RGB")
    sw, sh = src.size
    src = src.crop((0, int(0.13 * sh), int(0.70 * sw), int(0.32 * sh)))
    card(c, src, (64, y + 24, W - 64, H - band - 56))
    footer(c, d)
    out = ensure(os.path.join(OUT, f"own-it-{'feed' if H < 1600 else 'story'}.jpg"))
    c.save(out, quality=92)
    return out


CONCEPTS = [
    ("actual-date", "A debt-free date from real payments, not just the plan.",
     "Log each payment and the tracker works out the date from what was paid, next to the plan.",
     [("dashboard.png", (0.0, 0.13, 0.70, 0.32)), ("dashboard.png", (0.02, 0.40, 0.56, 0.74))], 1.0),
    ("log-it", "Log the payment. Watch the date move.",
     "Date, debt, amount, type. Paid early for January? It counts for January.",
     [("payment-log.png", (0.03, 0.175, 0.79, 0.42))], 1.55),
    ("your-order", "Snowball, avalanche, or your own order.",
     "Compare strategies side by side, and find the payment you need for a target date.",
     [("scenarios.png", (0.01, 0.21, 0.43, 0.38))], 1.0),
]

if __name__ == "__main__":
    outs = []
    for size in [(1080, 1350), (1080, 1920)]:
        for n, h, s, cards, bleed in CONCEPTS:
            outs.append(build(n, size, h, s, cards, bleed))
        outs.append(checklist(size))
    print("\n".join(outs))
