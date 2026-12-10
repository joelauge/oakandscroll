from sbframes import *
import sbframes as S
K = lambda n: Image.open(os.path.join(R, 'kit', n + '.png')).convert('RGB')
def save2(c, n): c.save(os.path.join(OUT, n + '.jpg'), quality=90)
# kit 1: five files fanned
c = canvas(); d = ImageDraw.Draw(c)
labels = ['00  Contents & planner', '01  Debt Payoff Tracker', '02  Credit Card Payoff', '03  Sinking Funds', '04  Biweekly Paycheck']
for i, l in enumerate(labels):
    x = 260 + i * 350; d.rounded_rectangle((x - 140, 330, x + 140, 690), 18, fill=(255, 253, 248), outline=(220, 213, 199), width=3)
    d.rectangle((x - 140, 330, x + 140, 380), fill=(63, 91, 69) if i else (107, 78, 46))
    d.text((x - 120, 341), 'XLSX', font=SANS(22, 600), fill=PAPER)
    num, name = l.split('  ')
    d.text((x - 120, 420), num, font=SERIF(80), fill=INK)
    for k, ln in enumerate(name.split(' ', 1) if len(name) > 14 else [name]):
        d.text((x - 120, 540 + k * 40), ln, font=SANS(30, 500), fill=MUTED)
caption(c, '', 'Debt-Free Kit: four templates that work together.'); save2(c, 'k1')
# kit 2 tracker
c = canvas(); r = place(c, crop(load('base/dashboard'), (0, 0.1, 0.86, 0.75)), W / 2, 450, 1250); caption(c, '01', 'Plan the payoff. Log what you pay.'); save2(c, 'k2')
# kit 3 cc
c = canvas(); r = place(c, K('cc-dashboard'), W / 2, 430, 1600); ring(c, r, (0.0, 0.68, 0.44, 0.99)); caption(c, '02', 'What an extra payment buys on one card.'); save2(c, 'k3')
# kit 4 sinking
c = canvas(); r = place(c, crop(K('sf-dashboard'), (0, 0, 1, 0.62)), W / 2, 440, 900); caption(c, '03', 'Set aside money for irregular bills.'); save2(c, 'k4')
# kit 5 paycheck plan
c = canvas(); r = place(c, crop(K('pp-plan'), (0, 0, 0.62, 0.7)), W / 2, 440, 1250); caption(c, '04', 'Every bill matched to the paycheck before it.'); save2(c, 'k5')
# kit 6 contents planner
c = canvas(); place(c, crop(K('c-cash-flow-plan'), (0, 0, 1, 0.9)), 700, 430, 1050); place(c, crop(K('c-money-calendar'), (0, 0, 1, 0.55)), 1500, 430, 560)
caption(c, '00', 'A year of cash flow and a money calendar.'); save2(c, 'k6')
# kit 7 end
c = canvas(); d = ImageDraw.Draw(c)
for txt, f, y, col in [('OAK & SCROLL', SANS(30, 600), 330, OAK), ('Debt-Free Kit', SERIF(120), 390, INK), ('$34 once  ·  4 templates  ·  US and Canada editions', SANS(36, 500), 560, MUTED), ('oakandscroll.com', SANS(40, 600), 680, INK)]:
    tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, y), txt, font=f, fill=col)
save2(c, 'k7')
# ad frames 1080x1920
def vcanvas(): return Image.new('RGB', (1080, 1920), PAPER)
def vcap(c, t, y=1450):
    d = ImageDraw.Draw(c)
    for k, ln in enumerate(t.split('\n')):
        tw = d.textlength(ln, font=SERIF(84)); d.text(((1080 - tw) / 2, y + k * 92), ln, font=SERIF(84), fill=INK)
D = load('base/dashboard'); DL = load('lump/dashboard')
c = vcanvas(); place(c, crop(D, (0, 0.13, 0.27, 0.25)), 540, 800, 960); vcap(c, 'A debt-free date\nfrom real payments.'); save2(c, 'a1')
c = vcanvas(); place(c, crop(load('lump/payment-log'), (0.02, 0.41, 0.62, 0.47)), 540, 820, 1000); vcap(c, 'Log what you paid.'); save2(c, 'a2')
c = vcanvas(); place(c, crop(DL, (0, 0.13, 0.66, 0.25)), 540, 800, 1000); vcap(c, 'Two months ahead.'); save2(c, 'a3')
c = vcanvas(); d = ImageDraw.Draw(c)
for txt, f, y, col in [('OAK & SCROLL', SANS(30, 600), 700, OAK), ('Debt Payoff', SERIF(120), 760, INK), ('Tracker', SERIF(120), 880, INK), ('$19 once · Excel & Sheets', SANS(40, 500), 1060, MUTED), ('oakandscroll.com', SANS(44, 600), 1150, INK)]:
    tw = d.textlength(txt, font=f); d.text(((1080 - tw) / 2, y), txt, font=f, fill=col)
save2(c, 'a4')
print('ok')
