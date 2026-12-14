"""Loaf Achieved variant B: close-up, the loaf is winning.

The robot presents its enormous sagging sourdough at chest height and
glances up at it, half proud, half alarmed. Pure-stdlib PNG renderer.
"""
import math
import os
import random
import struct
import zlib

SIZE = 1024
buf = bytearray(SIZE * SIZE * 3)


def blend(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hline(y, x0, x1, rgb, alpha=1.0):
    if not 0 <= y < SIZE:
        return
    x0 = max(0, int(x0)); x1 = min(SIZE - 1, int(x1))
    if x1 < x0:
        return
    off = y * SIZE * 3
    if alpha >= 1.0:
        buf[off + x0 * 3:off + (x1 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)
    else:
        for x in range(x0, x1 + 1):
            i = off + x * 3
            buf[i] = int(buf[i] * (1 - alpha) + rgb[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * (1 - alpha) + rgb[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * (1 - alpha) + rgb[2] * alpha)


def disc(cx, cy, rx, ry, rgb, alpha=1.0, to=None):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry if ry else 0.0
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        hline(y, cx - half, cx + half,
              blend(rgb, to, (t + 1) / 2) if to else rgb, alpha)


def box(x0, y0, x1, y1, r, rgb, alpha=1.0, to=None):
    for y in range(int(y0), int(y1) + 1):
        cut = 0.0
        if y < y0 + r:
            d = (y0 + r - y) / r
            cut = r * (1 - math.sqrt(max(0.0, 1 - d * d)))
        elif y > y1 - r:
            d = (y - (y1 - r)) / r
            cut = r * (1 - math.sqrt(max(0.0, 1 - d * d)))
        hline(y, x0 + cut, x1 - cut,
              blend(rgb, to, (y - y0) / max(1, y1 - y0)) if to else rgb, alpha)


def shape(points, rgb, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        hits = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            hline(y, hits[i], hits[i + 1], rgb, alpha)


def stroke(x1, y1, x2, y2, w, rgb, alpha=1.0):
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
    for i in range(n + 1):
        t = i / n
        disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, rgb, alpha)


def curve(cx, cy, rx, ry, start, end, w, rgb, alpha=1.0):
    n = max(10, int(abs(end - start) * 42))
    last = None
    for i in range(n + 1):
        a = start + (end - start) * i / n
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if last:
            stroke(last[0], last[1], p[0], p[1], w, rgb, alpha)
        last = p


GLYPHS = {
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    '.': ["00000", "00000", "00000", "00000", "00000", "00000", "00100"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    '?': ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def caption(s, cx, y, scale, rgb):
    total = len(s) * 6 * scale - scale
    x = cx - total / 2
    for ch in s:
        for r, row in enumerate(GLYPHS[ch]):
            for c, bit in enumerate(row):
                if bit == '1':
                    box(x + c * scale, y + r * scale,
                        x + (c + 1) * scale - 1, y + (r + 1) * scale - 1,
                        scale * 0.3, rgb)
                    box(x + c * scale + 2, y + r * scale,
                        x + (c + 1) * scale + 1, y + (r + 1) * scale - 1,
                        scale * 0.3, rgb)
        x += 6 * scale


def cloud(cx, cy, s, alpha=0.85):
    for dx, dy, r in [(-0.75, 0.2, 0.55), (-0.2, -0.3, 0.8), (0.45, -0.15, 0.7),
                      (0.85, 0.25, 0.5), (0.1, 0.35, 0.6)]:
        disc(cx + dx * s, cy + dy * s, r * s, r * s * 0.75,
             (255, 252, 243), alpha)


def draw():
    rng = random.Random(99)
    # mint tile kitchen, warm pool of light on the right
    for y in range(SIZE):
        hline(y, 0, SIZE - 1, blend((196, 228, 204), (126, 184, 160), y / SIZE))
    for gx in range(0, SIZE, 128):
        box(gx, 0, gx + 4, 800, 2, (255, 255, 255), 0.16)
    for gy in range(0, 820, 128):
        box(0, gy, SIZE, gy + 4, 2, (255, 255, 255), 0.16)
    disc(720, 360, 400, 400, (255, 240, 190), 0.45)
    disc(720, 360, 290, 290, (255, 246, 210), 0.4)
    # hanging pans, top left, out of the joke's way
    for cx, r in [(120, 62), (252, 46)]:
        stroke(cx, 0, cx, 92, 10, (96, 110, 112))
        disc(cx, 92 + r, r, r, (120, 138, 140))
        disc(cx, 92 + r, r - 14, r - 14, (156, 174, 172))
        disc(cx - r * 0.35, 92 + r * 0.6, r * 0.3, r * 0.18,
             (255, 255, 255), 0.35)
    # counter
    box(-20, 806, 1044, 1044, 26, (140, 96, 64), to=(104, 66, 44))
    box(-20, 806, 1044, 838, 14, (180, 130, 86))
    disc(430, 880, 330, 40, (80, 50, 36), 0.45)

    # flour explosion behind the loaf
    cloud(700, 190, 120, 0.55)
    cloud(920, 300, 90, 0.5)
    cloud(560, 130, 80, 0.5)

    # ---- enormous loaf, slumping off the right of the board ----
    shape([(790, 330), (930, 360), (962, 500), (906, 566), (838, 500),
           (800, 420)], (188, 110, 54))                    # sagging skirt
    disc(902, 560, 44, 38, (188, 110, 54))
    disc(712, 318, 286, 168, (226, 154, 78), to=(172, 96, 46))
    disc(574, 268, 164, 112, (240, 178, 100))
    disc(796, 288, 180, 128, (216, 138, 66))
    disc(916, 372, 92, 92, (202, 122, 58))
    disc(640, 226, 150, 62, (255, 214, 150), 0.55)        # crust shine
    for i in range(4):                                     # scoring slashes
        x = 540 + i * 108
        stroke(x, 252 - i * 6, x + 66, 206 - i * 8, 17, (252, 228, 176))
        stroke(x + 8, 262 - i * 6, x + 70, 218 - i * 8, 7, (196, 124, 62), 0.6)
    for _ in range(110):                                   # flour on crust
        x = rng.gauss(700, 170); y = rng.gauss(235, 55)
        if 450 < x < 980 and 150 < y < 400:
            disc(x, y, rng.uniform(3, 11), rng.uniform(2, 6),
                 (255, 250, 238), rng.uniform(0.35, 0.85))
    # board tilting under it
    shape([(404, 512), (986, 448), (1000, 492), (418, 560)], (172, 110, 64))
    shape([(404, 512), (986, 448), (992, 468), (410, 534)], (206, 142, 86))
    stroke(470, 536, 940, 478, 5, (138, 84, 46), 0.6)

    # ---- robot, big-headed, on the left ----
    # arms reaching right and up to hold the board
    stroke(470, 700, 620, 596, 56, (232, 128, 84))
    stroke(620, 596, 700, 512, 50, (240, 142, 92))
    stroke(452, 760, 590, 680, 56, (222, 116, 76))
    stroke(590, 680, 640, 566, 50, (232, 128, 84))
    disc(706, 506, 42, 30, (250, 214, 170))
    disc(646, 560, 40, 30, (250, 214, 170))
    for fx in (-22, 0, 22):
        disc(706 + fx, 486, 11, 18, (250, 214, 170))
        disc(646 + fx, 540, 11, 18, (250, 214, 170))
    # torso with striped apron
    box(196, 640, 520, 910, 96, (246, 166, 96), to=(222, 124, 70))
    shape([(262, 664), (454, 664), (492, 904), (224, 904)], (252, 246, 228))
    for i in range(5):
        x = 258 + i * 46
        shape([(x, 700), (x + 20, 700), (x + 30, 900), (x + 4, 900)],
              (116, 168, 196), 0.75)
    box(318, 792, 404, 862, 14, (240, 230, 204))
    # feet peeking below the counter line of the body
    disc(286, 930, 62, 28, (84, 140, 150))
    disc(452, 930, 62, 28, (84, 140, 150))
    # head
    disc(358, 452, 212, 196, (252, 232, 198), to=(238, 204, 160))
    disc(358, 430, 184, 164, (54, 66, 78), to=(36, 46, 58))
    disc(150, 468, 32, 50, (116, 168, 196))
    disc(566, 468, 32, 50, (116, 168, 196))
    disc(150, 468, 16, 28, (250, 204, 120))
    disc(566, 468, 16, 28, (250, 204, 120))
    # antenna with a tiny whisk, bent by the flour blast
    stroke(358, 262, 330, 196, 13, (120, 130, 134))
    curve(330, 168, 30, 40, math.radians(90), math.radians(450), 7, (160, 170, 172))
    curve(330, 168, 15, 40, math.radians(90), math.radians(450), 6, (160, 170, 172))
    # both eyes wide, pupils slid up toward the loaf
    for ex in (282, 434):
        disc(ex, 428, 52, 62, (255, 252, 244))
        disc(ex + 16, 404, 27, 32, (66, 52, 44))
        disc(ex + 24, 390, 10, 13, (255, 255, 255))
        curve(ex, 356, 52, 30, math.radians(205), math.radians(335), 12,
              (255, 214, 150))
    # small round mouth: proud, and slightly worried
    disc(358, 548, 30, 36, (124, 54, 50))
    disc(358, 566, 19, 16, (240, 126, 120))
    disc(238, 522, 40, 23, (246, 140, 120), 0.8)
    disc(478, 522, 40, 23, (246, 140, 120), 0.8)
    # flour everywhere: face, apron, shoulders
    for cx, cy, s in [(206, 322, 34), (500, 318, 32), (358, 286, 26),
                      (300, 720, 44), (448, 842, 38), (210, 650, 34),
                      (520, 640, 30), (404, 590, 26)]:
        cloud(cx, cy, s, 0.85)
    for _ in range(80):
        x = rng.uniform(160, 560); y = rng.uniform(270, 900)
        disc(x, y, rng.uniform(2, 7), rng.uniform(2, 5),
             (255, 252, 244), rng.uniform(0.3, 0.75))

    # eggs and rolling pin on the counter, right foreground
    stroke(742, 918, 946, 918, 44, (214, 164, 108))
    stroke(700, 918, 748, 918, 22, (172, 112, 66))
    stroke(940, 918, 988, 918, 22, (172, 112, 66))
    for ex, ey in [(640, 900), (688, 914), (614, 926)]:
        disc(ex, ey, 30, 38, (252, 240, 220))
        disc(ex - 9, ey - 12, 10, 14, (255, 255, 250), 0.8)
    cloud(820, 862, 60, 0.7)
    for _ in range(110):
        x = rng.uniform(40, 990); y = rng.uniform(50, 780)
        disc(x, y, rng.uniform(2, 6), rng.uniform(2, 6),
             (255, 252, 244), rng.uniform(0.2, 0.55))

    # caption
    box(212, 946, 812, 1008, 30, (52, 84, 78))
    box(220, 952, 804, 1002, 26, (255, 246, 222))
    caption("IT'S... BREAD?", 512, 961, 5, (146, 76, 42))


def write_png(path):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        raw += buf[y * SIZE * 3:(y + 1) * SIZE * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    data += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    draw()
    write_png("/output/entry.png" if os.path.isdir("/output") else "entry.png")
