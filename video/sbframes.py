"""Storyboard frames (1920x1080) composed from real renders of the workbook."""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, '..', 'ads', 'fonts')
PAPER = (246, 242, 234); INK = (20, 19, 15); OAK = (107, 78, 46); MOSS = (63, 91, 69); MUTED = (94, 88, 77); CLAY = (168, 80, 47)
SERIF = lambda s: ImageFont.truetype(os.path.join(FD, 'instrument-serif-400.ttf'), s)
SANS = lambda s, w=500: ImageFont.truetype(os.path.join(FD, f'inter-tight-{w}.ttf'), s)
R = os.path.join(HERE, 'renders')
OUT = os.path.join(HERE, 'storyboard', 'frames'); os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080


def load(n):
    return Image.open(os.path.join(R, n + '.png')).convert('RGB')


def crop(im, box):
    w, h = im.size
    return im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))


def place(c, im, cx, cy, width, rot=0, shadow=True):
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    x, y = int(cx - im.width / 2), int(cy - im.height / 2)
    if shadow:
        sh = Image.new('RGBA', (im.width + 120, im.height + 120), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((60, 72, 60 + im.width, 72 + im.height), 18, fill=(50, 35, 15, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(26))
        c.paste(sh, (x - 60, y - 60), sh)
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 16, fill=255)
    c.paste(im, (x, y), m)
    return (x, y, im.width, im.height)


def ring(c, rect, frac, color=MOSS):
    x, y, w, h = rect
    b = (x + frac[0] * w - 8, y + frac[1] * h - 8, x + frac[2] * w + 8, y + frac[3] * h + 8)
    ImageDraw.Draw(c).rounded_rectangle(b, 12, outline=color, width=5)


def caption(c, step, text):
    d = ImageDraw.Draw(c)
    if step:
        d.text((96, H - 150), step, font=SANS(26, 600), fill=OAK)
    d.text((96, H - 112), text, font=SERIF(58), fill=INK)


def save(c, n):
    c.save(os.path.join(OUT, f'{n}.jpg'), quality=90)


def canvas():
    return Image.new('RGB', (W, H), PAPER)


# 1 desk overview
c = canvas()
names = ['base/start-here', 'base/dashboard', 'base/debts', 'base/payment-log', 'base/payoff-plan', 'base/plan-vs-actual', 'base/scenarios', 'base/lump-sums']
pos = [(260, 300), (720, 260), (1220, 300), (1680, 280), (300, 760), (760, 800), (1230, 760), (1680, 790)]
for n, (x, y) in zip(names, pos):
    im = load(n); im = crop(im, (0, 0, 1, min(1, 0.62 * im.width / im.height)))
    place(c, im, x, y, 400)
d = ImageDraw.Draw(c)
d.rounded_rectangle((560, 470, 1360, 610), 20, fill=PAPER)
tw = d.textlength('Debt Payoff Tracker', font=SERIF(96)); d.text(((W - tw) / 2, 478), 'Debt Payoff Tracker', font=SERIF(96), fill=INK)
save(c, 1)

# 2 start here steps
c = canvas(); im = crop(load('base/start-here'), (0, 0.0, 1, 0.33)); r = place(c, im, W / 2, 470, 1100)
caption(c, '', 'Opens with sample data. Clear it, and it is yours.'); save(c, 2)

# 3 debts
c = canvas(); im = crop(load('base/debts'), (0, 0.14, 0.66, 0.62)); r = place(c, im, W / 2, 450, 1700)
ring(c, r, (0.0, 0.02, 0.32, 0.25)); caption(c, 'STEP 1', 'List your debts and pick a plan.'); save(c, 3)

# 4 payoff plan
c = canvas(); im = crop(load('base/payoff-plan'), (0, 0.0, 0.42, 0.68)); r = place(c, im, W / 2, 440, 1250)
ring(c, r, (0.0, 0.19, 0.68, 0.34)); caption(c, 'STEP 2', 'Pay what the plan says. Type Y.'); save(c, 4)

# 5 payment log typed row
c = canvas(); im = crop(load('lump/payment-log'), (0, 0.06, 0.9, 0.47)); r = place(c, im, W / 2, 440, 1250)
ring(c, r, (0.02, 0.88, 0.98, 0.99), CLAY); caption(c, 'STEP 3', 'Paid something else? Log it.'); save(c, 5)

# 6 dashboard after
c = canvas(); im = crop(load('lump/dashboard'), (0, 0.10, 0.86, 0.33)); r = place(c, im, W / 2, 420, 1700)
ring(c, r, (0.0, 0.03, 0.27, 0.43)); ring(c, r, (0.48, 0.03, 0.66, 0.43)); caption(c, 'STEP 4', 'Your real debt-free date: 2 months ahead.'); save(c, 6)

# 7 plan vs actual
c = canvas(); im = crop(load('lump/plan-vs-actual'), (0, 0.13, 0.48, 0.62)); r = place(c, im, W / 2, 450, 1200)
ring(c, r, (0.0, 0.355, 0.5, 0.47)); caption(c, '', 'Plan against reality, month by month.'); save(c, 7)

# 8 scenarios
c = canvas(); im = crop(load('base/scenarios'), (0, 0.15, 0.63, 0.48)); r = place(c, im, W / 2, 440, 1700)
caption(c, '', 'Compare strategies. Find the payment for a target date.'); save(c, 8)

# 9 trio
c = canvas()
for n, x, rot in [('base/lump-sums', 480, 0), ('base/statement-checks', 960, 0), ('base/rate-changes', 1440, 0)]:
    im = load(n); im = crop(im, (0, 0, 1, 0.42)); place(c, im, x, 430, 480)
caption(c, '', 'Tax refunds, statement balances, rate changes.'); save(c, 9)

# 10 canada
c = canvas(); im = crop(load('ca/debts'), (0, 0.29, 0.66, 0.62)); r = place(c, im, W / 2, 440, 1750)
ring(c, r, (0.0, 0.14, 0.38, 0.63), CLAY); caption(c, 'CANADA EDITION', 'Lines of credit, HELOCs, CRA balances, in CAD.'); save(c, 10)

# 11 end card
c = canvas(); d = ImageDraw.Draw(c)
for txt, f, y, col in [('OAK & SCROLL', SANS(30, 600), 330, OAK), ('Debt Payoff Tracker', SERIF(120), 390, INK), ('$19 once  ·  Excel & Google Sheets  ·  No bank login', SANS(36, 500), 560, MUTED), ('oakandscroll.com', SANS(40, 600), 680, INK)]:
    tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, y), txt, font=f, fill=col)
save(c, 11)
print('ok')
