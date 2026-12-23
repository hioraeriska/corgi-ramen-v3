#!/usr/bin/env python3
"""Noodle Orbit: a corgi astronaut whose escaped ramen noodle rings Earth.

Pure standard library, deterministic. Renders at 2x and box-downsamples
to a 1024x1024 PNG written to MAKEFUN_OUTPUT_DIR/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        elif alpha > 0.0:
            buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    r = max(rx, ry) + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
        dy = y - cy
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            dx = x - cx
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            d = u * u + v * v
            if d <= 1.0:
                a = alpha if d < 0.92 else alpha * max(0.0, (1.0 - d) / 0.08)
                blend(x, y, color, a)


def ring(cx, cy, rx, ry, width, color, alpha=1.0, rot=0.0, a0=0.0, a1=6.2832):
    cx, cy, rx, ry, width = cx * SS, cy * SS, rx * SS, ry * SS, width * SS
    r = max(rx, ry) + width + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
        dy = y - cy
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            dx = x - cx
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            d = math.sqrt(u * u + v * v)
            ang = math.atan2(v, u)
            if ang < 0:
                ang += 6.2832
            if a0 <= ang <= a1 and abs(d - 1.0) * min(rx, ry) <= width / 2:
                blend(x, y, color, alpha)


def line(x0, y0, x1, y1, width, color, alpha=1.0):
    x0, y0, x1, y1, width = x0 * SS, y0 * SS, x1 * SS, y1 * SS, width * SS
    pad = width / 2 + 2
    vx, vy = x1 - x0, y1 - y0
    ln = vx * vx + vy * vy or 1.0
    for y in range(max(0, int(min(y0, y1) - pad)), min(H, int(max(y0, y1) + pad) + 1)):
        for x in range(max(0, int(min(x0, x1) - pad)), min(W, int(max(x0, x1) + pad) + 1)):
            t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / ln))
            dx, dy = x - (x0 + t * vx), y - (y0 + t * vy)
            if dx * dx + dy * dy <= (width / 2) ** 2:
                blend(x, y, color, alpha)


def curve(points, width, color, alpha=1.0):
    for i in range(len(points) - 1):
        line(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1],
             width, color, alpha)


def bez(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def poly(points, color, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, alpha)


# ---- palette ----
NAVY_T, NAVY_B = (16, 24, 64), (6, 8, 30)
CREAM = (255, 243, 220)
FUR = (232, 145, 62)
FUR_D = (196, 106, 40)
FUR_L = (250, 190, 110)
PINK = (250, 150, 150)
SUIT = (240, 244, 248)
SUIT_S = (186, 200, 216)
ORANGE = (245, 116, 36)
NOODLE = (250, 205, 92)
NOODLE_D = (224, 160, 52)
BROTH = (214, 110, 44)
INK = (38, 28, 30)


def background():
    for y in range(H):
        t = y / H
        c = tuple(int(NAVY_T[i] * (1 - t) + NAVY_B[i] * t) for i in range(3))
        row = bytes(c) * W
        buf[y * W * 3:(y + 1) * W * 3] = row
    # nebula washes
    ellipse(180, 150, 320, 170, (64, 48, 130), 0.35, -0.4)
    ellipse(900, 880, 360, 200, (30, 80, 140), 0.30, 0.5)
    ellipse(850, 120, 260, 140, (120, 50, 110), 0.22, 0.3)
    # deterministic stars
    seed = 987654321
    for _ in range(420):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        s = 1 + seed % 3
        a = 0.35 + (seed % 60) / 100.0
        ellipse(x, y, s, s, (255, 255, 240), a)
        if s == 3:
            line(x - 7, y, x + 7, y, 1.6, (255, 255, 240), 0.35)
            line(x, y - 7, x, y + 7, 1.6, (255, 255, 240), 0.35)


def earth_window():
    cx, cy, r = 742, 330, 252
    # cabin wall panel behind window
    ellipse(cx, cy, r + 58, r + 58, (52, 66, 96))
    ellipse(cx, cy, r + 58, r + 58, (70, 88, 124), 0.5)
    ring(cx, cy, r + 40, r + 40, 26, (150, 168, 196))
    ring(cx, cy, r + 40, r + 40, 8, (210, 224, 242), 0.8)
    for i in range(12):
        a = i * math.pi / 6
        ellipse(cx + (r + 40) * math.cos(a), cy + (r + 40) * math.sin(a),
                9, 9, (96, 112, 140))
        ellipse(cx + (r + 37) * math.cos(a), cy + (r + 37) * math.sin(a),
                4, 4, (200, 214, 234))
    # space inside window
    ellipse(cx, cy, r, r, (8, 14, 44))
    seed = 13579
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = cx - r + seed % (2 * r)
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = cy - r + seed % (2 * r)
        if (x - cx) ** 2 + (y - cy) ** 2 < (r - 8) ** 2:
            ellipse(x, y, 2, 2, (255, 255, 240), 0.8)
    # Earth
    ex, ey, er = cx, cy + 26, 168
    ellipse(ex, ey, er + 14, er + 14, (90, 180, 255), 0.35)
    ellipse(ex, ey, er, er, (38, 110, 205))
    ellipse(ex - 46, ey - 40, er - 40, er - 60, (70, 150, 230), 0.55)
    # continents
    for (x, y, rx, ry, rot) in [(ex - 78, ey - 62, 62, 40, -0.5),
                                 (ex - 40, ey + 38, 44, 66, 0.4),
                                 (ex + 66, ey - 30, 70, 46, 0.3),
                                 (ex + 92, ey + 62, 46, 34, -0.3),
                                 (ex + 8, ey + 108, 58, 30, 0.1)]:
        ellipse(x, y, rx, ry, (72, 176, 96), 0.95, rot)
        ellipse(x - rx * 0.25, y - ry * 0.25, rx * 0.6, ry * 0.6,
                (110, 205, 120), 0.8, rot)
    # polar cap + clouds
    ellipse(ex, ey - er + 22, 86, 30, (245, 250, 255), 0.95)
    for (x, y, rx, ry) in [(ex - 90, ey - 10, 74, 17), (ex + 40, ey - 84, 88, 19),
                            (ex + 96, ey + 22, 66, 15), (ex - 30, ey + 82, 92, 18),
                            (ex - 120, ey + 66, 52, 13)]:
        ellipse(x, y, rx, ry, (255, 255, 255), 0.82)
    # night-side shading
    ellipse(ex + 96, ey + 30, er - 30, er - 8, (10, 30, 80), 0.30)
    ring(ex, ey, er, er, 5, (160, 215, 255), 0.9)
    # THE GAG: escaped noodle ringing Earth like Saturn
    ring(ex, ey, er + 74, 52, 13, NOODLE_D, 1.0, -0.16)
    ring(ex, ey, er + 74, 52, 8, NOODLE, 1.0, -0.16)
    ring(ex, ey, er + 92, 64, 6, NOODLE, 0.75, -0.16)
    # redraw front half of Earth over the ring's back arc illusion:
    # (ring drawn after Earth reads as front; add small broth beads on ring)
    for t in (0.15, 0.38, 0.62, 0.85):
        a = t * 6.2832
        x = ex + (er + 74) * math.cos(a)
        y = ey + 52 * math.sin(a) - 0.16 * (er + 74) * math.cos(a) * 0.0
        ellipse(x, y, 8, 8, BROTH, 0.95)
        ellipse(x - 3, y - 3, 3, 3, (255, 200, 150), 0.9)
    # window glass glints
    ellipse(cx - 130, cy - 150, 120, 34, (255, 255, 255), 0.13, -0.6)
    ellipse(cx + 150, cy + 170, 90, 24, (255, 255, 255), 0.08, -0.6)


def corgi():
    # backpack + hose behind body
    ellipse(168, 640, 96, 150, (120, 138, 168), 1.0, 0.25)
    ellipse(168, 640, 78, 130, (160, 178, 204), 1.0, 0.25)
    ellipse(150, 560, 34, 34, ORANGE)
    ellipse(150, 560, 20, 20, (255, 180, 90))
    curve(bez((210, 560), (300, 500), (330, 600), (392, 640)), 20, SUIT_S)
    curve(bez((210, 560), (300, 500), (330, 600), (392, 640)), 11, (210, 222, 236))

    # tail wag (motion arcs + tail)
    for i, a in enumerate((0.5, 0.85, 1.2)):
        ring(196, 806, 66 + i * 22, 66 + i * 22, 7, (255, 220, 170),
             0.45 - i * 0.12, 0, a, a + 0.7)
    ellipse(214, 800, 52, 34, FUR, 1.0, -0.7)
    ellipse(196, 786, 30, 20, CREAM, 1.0, -0.7)

    # stubby legs paddling (suit legs + boots)
    ellipse(300, 866, 74, 44, SUIT, 1.0, 0.55)
    ellipse(252, 902, 46, 34, ORANGE, 1.0, 0.55)
    ellipse(470, 884, 74, 44, SUIT, 1.0, -0.35)
    ellipse(516, 912, 46, 34, ORANGE, 1.0, -0.35)
    ring(300, 866, 74, 44, 6, SUIT_S, 0.7, 0.55)
    ring(470, 884, 74, 44, 6, SUIT_S, 0.7, -0.35)

    # body suit, tilted, belly toward viewer
    ellipse(382, 690, 196, 214, SUIT, 1.0, 0.18)
    ellipse(382, 690, 196, 214, (255, 255, 255), 0.35, 0.18)
    ellipse(470, 760, 130, 150, SUIT_S, 0.45, 0.18)
    ellipse(330, 640, 128, 150, CREAM, 0.9, 0.18)
    # suit stripes + chest control pack
    curve(bez((238, 610), (360, 560), (470, 580), (548, 660)), 16, ORANGE)
    ellipse(398, 700, 74, 58, (70, 88, 120), 1.0, 0.1)
    ellipse(398, 700, 64, 48, (96, 118, 156), 1.0, 0.1)
    for (x, y, c) in [(366, 682, (255, 90, 90)), (398, 676, (90, 220, 140)),
                      (430, 684, (255, 205, 80)), (382, 716, (120, 200, 255)),
                      (418, 716, (255, 255, 255))]:
        ellipse(x, y, 13, 13, c)
        ellipse(x - 4, y - 4, 5, 5, (255, 255, 255), 0.85)
    # mission patch: tiny ramen bowl
    ellipse(292, 596, 34, 34, (30, 60, 130))
    ring(292, 596, 34, 34, 5, (255, 220, 120))
    ellipse(292, 600, 20, 11, (255, 255, 255))
    ellipse(292, 594, 18, 7, NOODLE)
    line(300, 588, 314, 572, 4, (160, 100, 50))

    # left arm reaching to cup, right arm up with chopsticks (drawn later over cup)
    ellipse(252, 736, 88, 44, SUIT, 1.0, -0.55)
    ring(252, 736, 88, 44, 6, SUIT_S, 0.6, -0.55)
    ellipse(386, 800, 42, 36, FUR, 1.0, -0.4)   # paw gripping cup edge
    ellipse(386, 800, 30, 25, FUR_L, 1.0, -0.4)
    for (x, y) in [(366, 782), (388, 776), (408, 784)]:
        ellipse(x, y, 11, 14, CREAM)

    # helmet bubble behind/around head (open front: ring + glass sheen)
    ellipse(404, 392, 238, 238, (170, 220, 255), 0.10)
    ring(404, 392, 238, 238, 10, (190, 225, 250), 0.55)
    ellipse(282, 252, 110, 36, (255, 255, 255), 0.20, -0.65)

    # ears, floating up in zero-G
    for (x, y, rot) in [(268, 268, -0.42), (540, 262, 0.42)]:
        ellipse(x, y, 66, 118, FUR_D, 1.0, rot)
        ellipse(x, y, 54, 104, FUR, 1.0, rot)
        ellipse(x, y + 8, 32, 76, PINK, 0.95, rot)
        ellipse(x, y + 16, 18, 52, (255, 190, 190), 0.9, rot)

    # head: big, round, charming
    ellipse(404, 430, 196, 176, FUR_D)
    ellipse(404, 424, 190, 170, FUR)
    ellipse(404, 470, 150, 128, FUR_L, 0.55)
    # white blaze + muzzle
    ellipse(404, 470, 74, 118, CREAM)
    ellipse(404, 516, 118, 78, CREAM)
    ellipse(318, 500, 62, 52, CREAM, 0.95)
    ellipse(490, 500, 62, 52, CREAM, 0.95)
    # cheek fluff
    for (x, y) in [(232, 486), (576, 486)]:
        ellipse(x, y, 38, 30, FUR_L, 0.85)
    # blush
    ellipse(282, 512, 40, 24, PINK, 0.55, -0.2)
    ellipse(526, 512, 40, 24, PINK, 0.55, 0.2)
    # eyes: huge, shiny, looking up-right at the escaping noodle
    for x in (322, 486):
        ellipse(x, 428, 37, 44, (255, 255, 255))
        ellipse(x + 9, 424, 27, 34, INK)
        ellipse(x + 17, 410, 11, 13, (255, 255, 255))
        ellipse(x - 2, 440, 6, 7, (255, 255, 255), 0.9)
    # brows raised in delight
    curve(bez((282, 372), (316, 350), (348, 352), (366, 368)), 11, FUR_D)
    curve(bez((444, 368), (464, 350), (496, 350), (528, 372)), 11, FUR_D)
    # nose + open slurping mouth with tongue
    ellipse(404, 496, 34, 24, INK)
    ellipse(392, 488, 12, 8, (255, 255, 255), 0.75)
    ellipse(404, 552, 56, 44, (120, 40, 48))
    ellipse(404, 570, 42, 28, (240, 110, 130))
    ellipse(404, 560, 26, 14, (255, 150, 165))
    curve(bez((348, 540), (376, 566), (432, 566), (460, 540)), 9, FUR_D)
    # collar ring of suit
    curve(bez((262, 586), (340, 636), (468, 636), (546, 586)), 26, (150, 168, 196))
    curve(bez((262, 586), (340, 636), (468, 636), (546, 586)), 12, (205, 220, 238))


def ramen_cup_and_noodles():
    # escaped noodle: from cup, waving up to join Earth's ring (story line)
    pts = (bez((566, 730), (650, 690), (618, 606), (694, 566), 24)
           + bez((694, 566), (756, 534), (742, 470), (812, 440), 24)[1:])
    curve(pts, 15, NOODLE_D)
    curve(pts, 9, NOODLE)
    # broth beads trailing the escape
    for (x, y, r) in [(618, 684, 10), (676, 622, 8), (728, 566, 11),
                      (772, 512, 7), (660, 664, 6)]:
        ellipse(x, y, r, r, BROTH, 0.95)
        ellipse(x - r * 0.3, y - r * 0.3, r * 0.35, r * 0.35,
                (255, 205, 160), 0.9)

    # cup body (trapezoid with curved shading)
    poly([(392, 742), (628, 742), (596, 946), (424, 946)], (250, 250, 252))
    poly([(520, 742), (628, 742), (596, 946), (520, 946)], (205, 216, 232))
    poly([(392, 742), (628, 742), (622, 796), (398, 796)], ORANGE)
    poly([(404, 850), (616, 850), (608, 892), (412, 892)], (245, 150, 60))
    # paw-print label
    ellipse(510, 822, 30, 24, (255, 255, 255), 0.95)
    for (x, y) in [(478, 798), (500, 788), (524, 788), (544, 800)]:
        ellipse(x, y, 11, 14, (255, 255, 255), 0.95)
    # rim + broth surface
    ellipse(510, 742, 126, 40, (255, 255, 255))
    ellipse(510, 742, 114, 34, BROTH)
    ellipse(510, 738, 100, 27, (232, 138, 62))
    # noodle swirls in broth
    for (x, y, rx) in [(452, 740, 34), (516, 748, 40), (566, 736, 28)]:
        ring(x, y, rx, rx * 0.32, 7, NOODLE)
    # toppings: egg half, narutomaki, greens, chili
    ellipse(448, 728, 34, 22, (255, 252, 240))
    ellipse(448, 728, 17, 13, (255, 176, 32))
    ellipse(572, 752, 24, 17, (255, 252, 248))
    ring(572, 752, 13, 9, 5, (250, 130, 160))
    for (x, y) in [(492, 724), (540, 730), (500, 756), (592, 730)]:
        ellipse(x, y, 10, 6, (80, 190, 90))
    ellipse(524, 718, 9, 6, (235, 60, 50), 1.0, 0.5)

    # lifted noodle bundle: chopsticks -> mouth slurp strands
    for dx in (-18, -6, 6, 18):
        pts = bez((614 + dx, 664), (556 + dx, 612), (486 + dx, 592),
                  (418 + dx // 2, 554), 36)
        curve(pts, 11, NOODLE_D)
        curve(pts, 7, NOODLE)
    # dangling strand with broth drop
    pts = bez((628, 672), (660, 716), (640, 764), (668, 800), 30)
    curve(pts, 8, NOODLE_D)
    curve(pts, 5, NOODLE)
    ellipse(670, 816, 10, 13, BROTH)
    ellipse(666, 810, 4, 5, (255, 205, 160))

    # steam curls floating sideways (zero-G)
    for (x, y) in [(440, 680), (500, 664)]:
        pts = bez((x, y), (x - 24, y - 36), (x + 26, y - 66), (x - 4, y - 100), 30)
        curve(pts, 8, (255, 255, 255), 0.28)

    # right arm + paw gripping chopsticks
    ellipse(606, 706, 78, 42, SUIT, 1.0, 0.6)
    ring(606, 706, 78, 42, 6, SUIT_S, 0.6, 0.6)
    line(612, 676, 716, 566, 13, (146, 92, 46))
    line(628, 690, 742, 592, 13, (146, 92, 46))
    line(612, 676, 716, 566, 5, (196, 140, 84))
    line(628, 690, 742, 592, 5, (196, 140, 84))
    ellipse(640, 672, 44, 38, FUR, 1.0, 0.4)
    ellipse(640, 672, 34, 28, FUR_L, 1.0, 0.4)
    for (x, y) in [(618, 652), (642, 644), (664, 656)]:
        ellipse(x, y, 13, 16, CREAM)

    # floating extras: egg + narutomaki + onion orbiting the cup
    ellipse(700, 830, 36, 26, (255, 252, 240), 1.0, 0.4)
    ellipse(700, 830, 18, 14, (255, 176, 32), 1.0, 0.4)
    ellipse(330, 660, 26, 20, (255, 252, 248), 1.0, -0.3)
    ring(330, 660, 14, 10, 5, (250, 130, 160), 1.0, -0.3)
    for (x, y, r) in [(716, 736, 9), (300, 742, 8), (676, 902, 10),
                      (356, 952, 8), (760, 660, 7)]:
        ellipse(x, y, r, r * 0.6, (80, 190, 90), 0.95, 0.4)


def foreground():
    # warm glow from cup + vignette corners
    ellipse(510, 760, 300, 220, (255, 170, 80), 0.10)
    ellipse(404, 430, 330, 300, (255, 210, 150), 0.07)
    for (x, y) in [(0, 0), (1024, 0), (0, 1024), (1024, 1024)]:
        ellipse(x, y, 420, 420, (0, 0, 10), 0.28)


def write_png(path):
    out_w, out_h = 1024, 1024
    raw = bytearray()
    for y in range(out_h):
        raw.append(0)
        for x in range(out_w):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", out_w, out_h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    earth_window()
    corgi()
    ramen_cup_and_noodles()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
