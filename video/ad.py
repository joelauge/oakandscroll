"""15-second Debt Payoff Tracker ad (9:16 and 4:5): one continuous camera over the real workbook.
Shots per the approved storyboard: hook on the debt-free date, log a lump sum, the date moves, end card."""
import os
import subprocess
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import (Camera, Scene, CLAY, INK, MOSS, MUTED, OAK, PAPER, SANS5, SANS6, SERIF, LINE, bgr, blit_rgba,
                    draw_ring, ease, ramp, text_img, window, words_in)

HERE = os.path.dirname(os.path.abspath(__file__))
HI = os.path.join(HERE, 'hi')
VO = os.path.join(HERE, 'vo')
LINES_PRICE = [os.path.join(VO, f'adt-{n:02d}.wav') for n in (1, 2, 3, 4)]
LINES_OFFER = [os.path.join(VO, f'adt-{n:02d}.wav') for n in (1, 2, 3, 5)]  # review-offer version
LINES = LINES_PRICE


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True).stdout)


def timeline(lines=None):
    d = [dur(p) for p in (lines or LINES)]
    gaps = [0.15, 0.2, 0.33, 0.36]
    VA, t = [], 0.0
    for g, x in zip(gaps, d):
        t += g
        VA.append(t)
        t += x
    return VA, d, t + 0.55


CAPS = ['Tracks what you actually paid.', 'Log a payment.', 'Your debt-free date moves.']


def build(W=1080, H=1920, fps=25, offer=False):
    VA, D, END = timeline(LINES_OFFER if offer else LINES_PRICE)
    sc = Scene(W, H, fps)
    DASH = sc.add('dash', f'{HI}/dashboard.png', 0, 0)
    PL = sc.add('log', f'{HI}/payment-log.png', 300, DASH.h + 260)
    port = H / W > 1.5          # 9:16 gets a little more air around the tiles than 4:5

    # ---- typing the lump sum into the Payment Log (real edited workbook, revealed left to right)
    ty0 = VA[1] + 0.15
    segs = [(0.380, 0.457), (0.457, 0.530)]
    seg_t = [0.55, 0.45]
    starts = [ty0, ty0 + seg_t[0] + 0.15]
    type_end = starts[1] + seg_t[1]

    def reveal_x(t):
        x = 0.380
        for (a, b), s0, st in zip(segs, starts, seg_t):
            if t >= s0:
                x = a + (b - a) * min(1.0, (t - s0) / st)
        return x

    sc.alt('log', f'{HI}/payment-log-l.png', lambda t: (1.0 if t >= ty0 - 0.6 else 0.0, (0.055, 0.552, 0.380, 0.590), None))
    sc.alt('log', f'{HI}/payment-log-l.png', lambda t: (1.0 if t >= ty0 else 0.0, (0.380, 0.552, 0.712, 0.590), reveal_x(t)))
    sc.alt('log', f'{HI}/payment-log-l.png', lambda t: (ease(ramp(t, type_end + 0.05, type_end + 0.4)), (0.780, 0.552, 0.860, 0.590), None))

    # ---- the date flips once the camera is back on the tile
    flip = VA[2] + 0.95
    sc.alt('dash', f'{HI}/dashboard-l.png', lambda t: (ease(ramp(t, flip, flip + 0.55)), (0.0, 0.10, 1.0, 0.31), None))

    # ---- camera: one continuous move, push in -> down to the log -> back up -> across to "ahead" -> pull out
    date = DASH.pt(0.115, 0.155)
    ahead = DASH.pt(0.472, 0.155)
    cell = PL.pt(0.455, 0.571)
    w_tile = 880 if port else 1000
    K = [(0.0, date[0], date[1] + 20, w_tile * 1.45),
         (VA[1] - 0.55, date[0], date[1], w_tile * 1.05),
         (VA[1] + 0.25, cell[0], cell[1], 980),
         (type_end + 0.35, cell[0] + 30, cell[1], 940),
         (flip - 0.1, date[0], date[1], w_tile * 1.1),
         (flip + 0.9, date[0] + 40, date[1], w_tile * 1.05),
         (VA[2] + 2.0, ahead[0], ahead[1], w_tile * 1.05),
         (VA[3] + 0.2, ahead[0] - 80, ahead[1] + 30, w_tile * 1.25),
         (END, (date[0] + ahead[0]) / 2, ahead[1] + 200, w_tile * 3.2)]
    sc.camera = Camera(K)
    sc.desk_alpha = lambda t: 1 - ease(ramp(t, VA[3] - 0.05, VA[3] + 0.75))
    ov = sc.overlays

    def ring_on(sheet, fr, t0, t1, color=MOSS, width=5):
        def f(frame, t, v):
            a = window(t, t0, t1, 0.35, 0.35)
            if a > 0:
                draw_ring(frame, sc.rect_screen(v, sheet.rect(*fr)), color, a, width=width, radius=12)
        ov.append(f)

    # date tile shimmer in the hook: a soft ring that comes and goes once
    ring_on(DASH, (0.016, 0.118, 0.215, 0.192), 1.2, 2.9)

    def caret(frame, t, v):
        if not (ty0 <= t <= type_end + 0.3):
            return
        x = reveal_x(t)
        if t > type_end and int(t * 2.5) % 2 == 1:
            return
        x0, y0 = sc.to_screen(v, *PL.pt(x, 0.558))
        x1, y1 = sc.to_screen(v, *PL.pt(x, 0.585))
        cv2.line(frame, (int(x0) + 4, int(y0)), (int(x1) + 4, int(y1)), bgr(INK), 3, cv2.LINE_AA)
    ov.append(caret)
    ring_on(PL, (0.375, 0.548, 0.535, 0.594), type_end + 0.1, flip - 0.5, CLAY)

    def fly(frame, t, v):
        t0, t1 = type_end + 0.3, flip - 0.05
        if not (t0 <= t <= t1):
            return
        p = ease(ramp(t, t0, t1))
        a, b = PL.pt(0.42, 0.571), DASH.pt(0.115, 0.155)
        x = a[0] + (b[0] - a[0]) * p
        y = a[1] + (b[1] - a[1]) * p
        sx, sy = sc.to_screen(v, x, y)
        img = text_img('$2,400', SANS6, 54, MOSS)
        blit_rgba(frame, img, sx - img.shape[1] / 2, sy - img.shape[0] / 2, alpha=window(t, t0, t1, 0.2, 0.3))
    ov.append(fly)
    ring_on(DASH, (0.016, 0.118, 0.215, 0.192), flip - 0.1, VA[2] + 1.9)
    ring_on(DASH, (0.396, 0.118, 0.548, 0.192), VA[2] + 1.7, VA[3] + 0.4)

    # ---- on-screen lines for sound-off viewing (match the voiceover)
    def caps(frame, t, v):
        spans = [(VA[0] + 0.1, VA[1] - 0.2), (VA[1], VA[2] - 0.1), (VA[2], VA[3] - 0.1)]
        y = int(H * (0.17 if port else 0.12))
        a = max([window(t, t0 - 0.1, t1 + 0.6, 0.35, 0.45) for t0, t1 in spans] + [0])
        if a > 0:
            y1 = int(y + H * 0.13)
            g = np.linspace(1, 0, y1)[:, None, None]
            m = np.clip(g * 1.9, 0, 0.95) * a
            frame[:y1] = (frame[:y1] * (1 - m) + np.array(PAPER, np.float32) * m).astype(np.uint8)
        for (t0, t1), line in zip(spans, CAPS):
            if t0 - 0.1 <= t <= t1 + 0.6:
                words_in(frame, line, SERIF, 76 if port else 70, INK, W / 2, y, t, t0, center=True, out_t=t1,
                         max_w=W * 0.84)
    ov.append(caps)

    def end_card(frame, t, v):
        t0 = VA[3] + 0.25
        if t < t0:
            return
        c = H * 0.40
        words_in(frame, 'OAK & SCROLL', SANS6, 34, OAK, W / 2, c - 150, t, t0, center=True)
        words_in(frame, 'Debt Payoff Tracker', SERIF, 112, INK, W / 2, c - 100, t, t0 + 0.15, center=True, max_w=W * 0.9)
        if offer:
            # Review offer: voice says "We're new, and we need reviews. The first fifty reviewers get it free."
            words_in(frame, "We're new and need reviews", SANS5, 50, MUTED, W / 2, c + 140, t, t0 + 0.75, center=True, max_w=W * 0.9)
            words_in(frame, 'FREE for the first 50 reviewers', SANS6, 64, INK, W / 2, c + 225, t, t0 + 1.6, center=True, max_w=W * 0.92)
            if t >= t0 + 2.6:
                a = min(1.0, (t - t0 - 2.6) / 0.4)
                img = text_img('Code FIRST50', SANS6, 60, INK)
                pad_x, pad_y = 36, 18
                bw, bh = img.shape[1] + 2 * pad_x, img.shape[0] + 2 * pad_y
                x0, y0 = int(W / 2 - bw / 2), int(c + 300)
                roi = frame[y0:y0 + bh, x0:x0 + bw]
                fill = np.array(bgr((243, 234, 216)), np.float32)
                roi[:] = (roi * (1 - a) + fill * a).astype(np.uint8)
                cv2.rectangle(frame, (x0, y0), (x0 + bw, y0 + bh), bgr(INK), 3, cv2.LINE_AA)
                blit_rgba(frame, img, x0 + pad_x, y0 + pad_y, alpha=a)
            words_in(frame, 'oakandscroll.com', SANS6, 54, MOSS, W / 2, c + 470, t, t0 + 3.4, center=True)
        else:
            words_in(frame, '$19 once', SANS6, 60, INK, W / 2, c + 150, t, t0 + 0.9, center=True)
            words_in(frame, 'Excel & Google Sheets', SANS5, 46, MUTED, W / 2, c + 230, t, t0 + 2.2, center=True, stagger=0.05)
            words_in(frame, 'oakandscroll.com', SANS6, 54, MOSS, W / 2, c + 360, t, t0 + 3.0, center=True)
    ov.append(end_card)
    return sc, VA, D, END


if __name__ == '__main__':
    sc, VA, D, END = build()
    print([round(x, 2) for x in VA], [round(x, 2) for x in D], round(END, 2))
