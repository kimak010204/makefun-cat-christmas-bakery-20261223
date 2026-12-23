#!/usr/bin/env python3
"""A cat secretly running a Christmas bakery.

Pure-stdlib storybook illustration rendered deterministically at 2x and
downsampled to a 1024x1024 PNG.  Writes only to $MAKEFUN_OUTPUT_DIR/entry.png
(falling back to /output/entry.png).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
BW, BH = W * SS, H * SS
BUF = bytearray(BW * BH * 3)

# palette
INK = (74, 42, 32)
CREAM = (255, 243, 214)
PAPER = (250, 231, 196)
RED = (178, 44, 44)
DRED = (128, 30, 38)
GREEN = (38, 105, 70)
DGREEN = (24, 72, 54)
GOLD = (238, 178, 74)
ORANGE = (232, 138, 55)
DORANGE = (196, 102, 38)
PINK = (244, 164, 164)
BROWN = (122, 76, 44)
DBROWN = (84, 50, 30)
WHITE = (255, 252, 244)


def _span(y, x0, x1, c):
    if y < 0 or y >= BH:
        return
    x0 = max(0, x0)
    x1 = min(BW - 1, x1)
    if x1 < x0:
        return
    i = (y * BW + x0) * 3
    n = x1 - x0 + 1
    BUF[i:i + n * 3] = bytes(c) * n


def rect(x, y, w, h, c):
    x0, x1 = int(x * SS), int((x + w) * SS) - 1
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    if rx <= 0 or ry <= 0:
        return
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int((cx - dx) * SS), int((cx + dx) * SS), c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c)


def line(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def curve(pts, w, c):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c)


def bez(p0, p1, p2, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    ':': ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    ' ': ["00000"] * 7,
}


def text(s, cx, y, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for r, row in enumerate(glyph):
            for col, bit in enumerate(row):
                if bit == '1':
                    rect(x + col * scale, y + r * scale, scale, scale, c)
        x += 6 * scale


def rnd(i):
    v = math.sin(i * 127.1 + 311.7) * 43758.5453
    return v - math.floor(v)


# ---------------------------------------------------------------- scene pieces
def background():
    top, bot = (26, 66, 62), (66, 92, 66)
    for yy in range(BH):
        t = yy / BH
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        _span(yy, 0, BW - 1, c)
    # warm halo behind the cat, in soft steps
    for i in range(26, 0, -1):
        t = i / 26
        c = (int(26 + 86 * (1 - t)), int(66 + 62 * (1 - t)), int(62 + 22 * (1 - t)))
        ellipse(512, 470, 120 + 340 * t, (120 + 340 * t) * 0.92, c)
    # wall boards
    for x in range(64, 1024, 128):
        rect(x, 0, 3, 720, (22, 56, 54))


def window():
    # arched snowy window, left
    poly([(70, 520), (70, 230)] + [(70 + 130 + 130 * math.cos(a),
         230 - 130 * math.sin(a)) for a in
         [math.pi - i * math.pi / 24 for i in range(25)]] + [(330, 520)], DBROWN)
    poly([(88, 505), (88, 235)] + [(200 + 112 * math.cos(a),
         235 - 112 * math.sin(a)) for a in
         [math.pi - i * math.pi / 24 for i in range(25)]] + [(312, 505)],
         (38, 62, 96))
    circle(258, 196, 34, (250, 240, 200))          # moon
    circle(242, 186, 30, (38, 62, 96))
    for i in range(90):                              # snow
        x = 96 + rnd(i) * 208
        y = 140 + rnd(i + 500) * 350
        circle(x, y, 2 + rnd(i + 900) * 3, WHITE)
    ellipse(200, 512, 125, 34, (226, 238, 246))      # snowdrift sill
    rect(194, 128, 10, 380, DBROWN)                  # mullions
    rect(88, 320, 224, 10, DBROWN)
    rect(52, 512, 296, 22, BROWN)
    # wreath on the window
    for i in range(26):
        a = i / 26 * 2 * math.pi
        circle(200 + 52 * math.cos(a), 268 + 52 * math.sin(a), 17,
               GREEN if i % 2 else DGREEN)
    for i in range(9):
        a = i / 9 * 2 * math.pi + 0.3
        circle(200 + 52 * math.cos(a), 268 + 52 * math.sin(a), 6, RED)
    poly([(186, 322), (200, 306), (200, 340)], RED)  # bow
    poly([(214, 322), (200, 306), (200, 340)], RED)
    circle(200, 322, 8, DRED)
    # hanging CLOSED sign -- the humans are away
    rrect(118, 514, 164, 56, 10, INK)
    rrect(124, 520, 152, 44, 8, PAPER)
    text("CLOSED", 200, 532, 3.4, DRED)


def oven():
    # brick oven, right
    rrect(706, 300, 272, 420, 26, (146, 74, 56))
    for row, y in enumerate(range(322, 706, 34)):
        rect(714, y, 256, 4, (116, 56, 44))
        off = 32 if row % 2 else 0
        for x in range(714 + off, 970, 64):
            rect(x, y - 30, 4, 30, (116, 56, 44))
    rect(806, 196, 54, 120, (120, 62, 50))           # chimney
    rect(796, 184, 74, 20, DBROWN)
    for i, (x, y, r) in enumerate(((836, 164, 11), (850, 140, 15), (870, 112, 19))):
        circle(x, y, r, (168, 182, 178))
    # arched fire door, glowing
    poly([(762, 640), (762, 500)] + [(842 + 80 * math.cos(a),
         500 - 80 * math.sin(a)) for a in
         [math.pi - i * math.pi / 20 for i in range(21)]] + [(922, 640)], INK)
    poly([(776, 628), (776, 506)] + [(842 + 66 * math.cos(a),
         506 - 66 * math.sin(a)) for a in
         [math.pi - i * math.pi / 20 for i in range(21)]] + [(908, 628)],
         (250, 150, 52))
    ellipse(842, 600, 58, 34, (252, 196, 84))
    for x, h, c in ((800, 66, (244, 110, 40)), (842, 92, (250, 150, 52)),
                    (884, 60, (244, 110, 40)), (842, 58, (255, 224, 130))):
        poly([(x - 20, 626), (x, 626 - h), (x + 20, 626)], c)
    rect(748, 640, 188, 14, DBROWN)
    # tray of mince pies baking on top of the oven mouth ledge
    rect(730, 272, 224, 14, (90, 90, 96))
    for i in range(4):
        pie(762 + i * 54, 266, 24)
    # oven thermometer + mitt hanging
    circle(842, 372, 26, PAPER)
    circle(842, 372, 26, PAPER)
    line(842, 372, 858, 356, 5, RED)
    circle(842, 372, 5, INK)
    # garland swag across the oven top
    gar = bez((716, 318), (842, 366), (968, 318), 36)
    curve(gar, 13, DGREEN)
    for i in range(2, 36, 4):
        x, y = gar[i]
        circle(x, y + 6, 6, RED if (i // 4) % 2 else GOLD)


def pie(cx, cy, r):
    ellipse(cx, cy, r, r * 0.42, (196, 128, 62))
    ellipse(cx, cy - r * 0.12, r * 0.82, r * 0.32, (222, 164, 88))
    line(cx - r * 0.6, cy - r * 0.28, cx + r * 0.6, cy + r * 0.05, 4, (176, 106, 50))
    line(cx - r * 0.6, cy + r * 0.05, cx + r * 0.6, cy - r * 0.28, 4, (176, 106, 50))


def gingerbread(cx, cy, s):
    c = (166, 104, 54)
    line(cx - 26 * s, cy + 6 * s, cx + 26 * s, cy + 6 * s, 15 * s, c)   # arms
    line(cx, cy + 26 * s, cx - 16 * s, cy + 56 * s, 15 * s, c)          # legs
    line(cx, cy + 26 * s, cx + 16 * s, cy + 56 * s, 15 * s, c)
    rrect(cx - 17 * s, cy - 6 * s, 34 * s, 42 * s, 14 * s, c)
    circle(cx, cy - 24 * s, 19 * s, c)
    circle(cx - 7 * s, cy - 28 * s, 3 * s, WHITE)
    circle(cx + 7 * s, cy - 28 * s, 3 * s, WHITE)
    for i, cc in enumerate((RED, GREEN, GOLD)):
        circle(cx, cy + (4 + i * 12) * s, 4 * s, cc)


def string_lights():
    cols = [RED, GOLD, (84, 190, 120), (96, 160, 240), (244, 140, 180)]
    for (p0, p1, p2) in (((-10, 60), (256, 190), (522, 52)),
                         ((502, 52), (768, 190), (1034, 60))):
        pts = bez(p0, p1, p2, 48)
        curve(pts, 4, (30, 40, 36))
        for i in range(2, 47, 4):
            x, y = pts[i]
            c = cols[(i // 4) % len(cols)]
            circle(x, y + 16, 17, (120, 118, 84))
            rect(x - 4, y, 8, 10, INK)
            ellipse(x, y + 20, 9, 13, c)
            circle(x - 3, y + 15, 3, WHITE)


def shelf():
    # wall clock at midnight -- the secret shift -- and a stocking
    circle(688, 202, 40, DBROWN)
    circle(688, 202, 33, PAPER)
    for a in range(12):
        ang = a * math.pi / 6
        circle(688 + 26 * math.sin(ang), 202 - 26 * math.cos(ang), 3, INK)
    line(688, 202, 688, 178, 6, INK)
    line(688, 202, 700, 214, 6, RED)
    circle(688, 202, 5, INK)
    poly([(348, 150), (378, 150), (378, 196), (404, 218), (404, 244),
          (374, 244), (348, 218)], RED)
    rect(344, 142, 38, 15, CREAM)


def counter():
    rect(0, 726, 1024, 298, (104, 64, 38))
    for x in range(0, 1024, 128):
        rect(x, 726, 4, 298, (84, 50, 30))
    rect(0, 700, 1024, 34, (150, 98, 56))            # worktop
    rect(0, 700, 1024, 8, (186, 132, 80))
    # glass display of bakes
    rrect(70, 782, 884, 196, 18, DBROWN)
    rrect(84, 796, 856, 168, 12, (66, 44, 34))
    rect(84, 884, 856, 10, BROWN)
    for i in range(5):
        gingerbread(150 + i * 84, 828, 0.72)
    for i in range(3):
        pie(606 + i * 78, 856, 32)
    for i in range(6):
        x = 150 + i * 140
        ellipse(x, 940, 40, 16, (196, 128, 62))
        ellipse(x, 928, 34, 18, [RED, GREEN, GOLD, PINK, (150, 90, 200), RED][i])
        circle(x, 912, 7, RED)
    # glass hint: a pale top edge only, so no bake is hidden
    rect(96, 802, 832, 5, (110, 88, 66))


def counter_props():
    # flour sack, left, with spilled flour + pawprints
    poly([(96, 706), (112, 596), (196, 596), (212, 706)], (222, 204, 168))
    poly([(112, 596), (196, 596), (188, 626), (120, 626)], (198, 176, 138))
    ellipse(154, 600, 38, 12, WHITE)
    text("FLOUR", 154, 648, 2.6, BROWN)
    ellipse(252, 714, 66, 13, WHITE)
    for x, y in ((232, 712), (268, 718), (300, 710)):
        ellipse(x, y, 8, 6, (214, 196, 168))
    # gingerbread house, left of cat
    rect(286, 618, 104, 84, (166, 104, 54))
    poly([(274, 622), (338, 556), (402, 622)], (140, 82, 42))
    poly([(274, 622), (338, 556), (402, 622), (390, 622), (338, 570), (286, 622)], WHITE)
    rrect(322, 650, 32, 52, 14, DBROWN)
    circle(306, 646, 10, GOLD)
    circle(370, 646, 10, GOLD)
    for x in (296, 322, 354, 380):
        circle(x, 616, 6, RED)
    # small mixing bowl tucked by the oven, clear of the rolling pin
    ellipse(812, 714, 52, 11, (70, 50, 40))
    poly([(766, 678), (858, 678), (838, 714), (786, 714)], (64, 120, 140))
    ellipse(812, 678, 46, 10, (246, 226, 184))
    line(832, 676, 854, 644, 9, BROWN)
    ellipse(857, 638, 10, 13, BROWN)
    # yule log far right
    rrect(884, 668, 112, 40, 18, (110, 66, 40))
    ellipse(996, 688, 14, 20, (196, 150, 100))
    ellipse(996, 688, 7, 11, (160, 112, 68))
    for x in (906, 940, 968):
        circle(x, 664, 8, RED)
    line(922, 660, 946, 646, 7, GREEN)


def cat():
    cx = 512
    # tail curling round, tip holding the joke: balancing a mince pie
    tail = bez((600, 676), (726, 700), (724, 576), 30) + \
        bez((724, 576), (724, 492), (676, 452), 20)[1:]
    curve(tail, 40, INK)
    curve(tail, 30, ORANGE)
    for i in (10, 20, 30, 40):                        # tail bands
        x, y = tail[i]
        x2, y2 = tail[min(i + 2, len(tail) - 1)]
        dx, dy = x2 - x, y2 - y
        m = max(1.0, math.hypot(dx, dy))
        line(x - dy / m * 14, y + dx / m * 14, x + dy / m * 14, y - dx / m * 14,
             9, DORANGE)
    pie(684, 446, 38)                                 # pie balanced on tail tip
    # feet on the counter
    ellipse(448, 714, 52, 20, INK)
    ellipse(576, 714, 52, 20, INK)
    ellipse(448, 708, 48, 18, ORANGE)
    ellipse(576, 708, 48, 18, ORANGE)
    for fx in (448, 576):
        for dx in (-22, 0, 22):
            line(fx + dx, 696, fx + dx, 714, 4, DORANGE)
    # body
    ellipse(cx, 586, 138, 140, INK)
    ellipse(cx, 586, 130, 132, ORANGE)
    ellipse(cx, 620, 84, 96, (252, 226, 188))
    for sx, sy in ((404, 540), (398, 596), (620, 540), (626, 596)):
        line(sx, sy, sx + (26 if sx < cx else -26), sy + 12, 10, DORANGE)
    # raised left arm: caught mid-wave / mid-order, holding oven mitt
    curve(bez((410, 540), (330, 500), (318, 404), 24), 52, INK)
    curve(bez((410, 540), (330, 500), (318, 404), 24), 42, ORANGE)
    ellipse(316, 376, 34, 46, RED)                    # mitt
    ellipse(316, 376, 34, 46, RED)
    ellipse(316, 412, 36, 15, CREAM)
    circle(348, 392, 15, RED)
    # right arm down to the rolling pin
    curve(bez((614, 548), (676, 612), (664, 668), 24), 52, INK)
    curve(bez((614, 548), (676, 612), (664, 668), 24), 42, ORANGE)
    # rolling pin under the paw, over dough at cat's side
    ellipse(664, 702, 78, 13, (240, 218, 178))
    rrect(576, 664, 176, 30, 15, (198, 146, 90))
    rect(548, 672, 34, 14, BROWN)
    rect(742, 672, 34, 14, BROWN)
    ellipse(664, 664, 34, 24, ORANGE)                 # paw on pin
    for dx in (-16, 0, 16):
        line(664 + dx, 648, 664 + dx, 664, 4, DORANGE)
    # apron
    poly([(452, 500), (572, 500), (606, 700), (418, 700)], INK)
    poly([(458, 506), (566, 506), (598, 694), (426, 694)], RED)
    line(458, 506, 486, 452, 12, DRED)
    line(566, 506, 538, 452, 12, DRED)
    rrect(472, 612, 80, 56, 10, DRED)                 # pocket
    line(472, 612, 552, 612, 6, CREAM)
    # flour pawprint on the apron
    ellipse(512, 566, 20, 16, WHITE)
    for dx, dy in ((-24, -16), (-8, -24), (8, -24), (24, -16)):
        ellipse(512 + dx, 566 + dy, 7, 10, WHITE)
    # head
    poly([(412, 330), (392, 196), (486, 262)], INK)   # ears
    poly([(612, 330), (632, 196), (538, 262)], INK)
    poly([(420, 318), (406, 222), (474, 270)], ORANGE)
    poly([(604, 318), (618, 222), (550, 270)], ORANGE)
    poly([(426, 300), (418, 242), (458, 272)], PINK)
    poly([(598, 300), (606, 242), (566, 272)], PINK)
    ellipse(cx, 372, 146, 128, INK)
    ellipse(cx, 372, 138, 120, ORANGE)
    for dx in (-44, 0, 44):                           # forehead stripes
        line(cx + dx, 262, cx + dx, 296, 11, DORANGE)
    for sx, sy, ex in ((392, 380, 428), (398, 424, 432), (632, 380, 596), (626, 424, 592)):
        line(sx, sy, ex, sy + 8, 9, DORANGE)
    ellipse(cx, 428, 74, 52, (252, 226, 188))         # muzzle
    # wide caught eyes, looking straight at the viewer
    for ex in (462, 562):
        ellipse(ex, 362, 34, 40, WHITE)
        ellipse(ex, 366, 24, 30, (74, 140, 84))
        ellipse(ex, 366, 11, 24, (26, 26, 30))
        circle(ex - 8, 350, 8, WHITE)
        line(ex - 30, 312, ex + 26, 300, 8, DORANGE)  # raised brows
    poly([(496, 410), (528, 410), (512, 428)], (214, 92, 104))  # nose
    ellipse(cx, 452, 13, 16, INK)                     # small "o" of being caught
    ellipse(cx, 452, 8, 11, (150, 60, 66))
    circle(524, 406, 6, WHITE)                        # flour dust on the nose
    circle(446, 440, 6, WHITE)
    for sgn in (-1, 1):                               # whiskers
        for dy, tilt in ((-8, -16), (6, 0), (20, 16)):
            line(cx + sgn * 52, 424 + dy, cx + sgn * 168, 424 + dy + tilt, 4, WHITE)
    # tilted chef hat with holly
    ellipse(470, 238, 66, 52, INK)
    ellipse(552, 228, 72, 58, INK)
    ellipse(512, 206, 66, 54, INK)
    ellipse(470, 238, 58, 45, WHITE)
    ellipse(552, 228, 64, 51, WHITE)
    ellipse(512, 206, 58, 47, WHITE)
    poly([(446, 252), (580, 238), (584, 282), (450, 296)], INK)
    poly([(452, 254), (574, 241), (577, 276), (456, 289)], (244, 240, 230))
    for dx, dy in ((0, 0), (16, -8), (8, 12)):
        circle(566 + dx, 252 + dy, 9, RED)
    poly([(562, 250), (534, 230), (540, 254), (556, 260)], GREEN)
    poly([(574, 248), (600, 232), (596, 256), (580, 260)], GREEN)


def foreground():
    # chalkboard menu on the counter front, right
    rrect(806, 800, 168, 150, 10, BROWN)
    rrect(816, 810, 148, 130, 8, (44, 62, 56))
    text("TONIGHT", 890, 822, 2.4, CREAM)
    text("HOT", 890, 852, 2.4, GOLD)
    text("MINCE", 890, 882, 2.4, GOLD)
    text("PIES", 890, 912, 2.4, GOLD)
    # string of paper stars along the counter top edge
    for i in range(9):
        x = 70 + i * 112
        y = 752 + (10 if i % 2 else 0)
        for a in range(5):
            ang = -math.pi / 2 + a * 2 * math.pi / 5
            line(x, y, x + 16 * math.cos(ang), y + 16 * math.sin(ang), 7, GOLD)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * BW * 3
        r1 = (2 * y + 1) * BW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (BUF[i0] + BUF[i0 + 3] + BUF[i1] + BUF[i1 + 3]) >> 2
            out[j + 1] = (BUF[i0 + 1] + BUF[i0 + 4] + BUF[i1 + 1] + BUF[i1 + 4]) >> 2
            out[j + 2] = (BUF[i0 + 2] + BUF[i0 + 5] + BUF[i1 + 2] + BUF[i1 + 5]) >> 2
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    window()
    shelf()
    oven()
    string_lights()
    counter()
    counter_props()
    cat()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
