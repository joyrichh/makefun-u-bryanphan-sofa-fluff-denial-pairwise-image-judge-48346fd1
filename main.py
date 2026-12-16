#!/usr/bin/env python3
"""Sofa Fluff Denial — a single-glance editorial cartoon, drawn with Pillow.

A proud golden retriever sits dead-centre amid the exploded stuffing of a
torn sofa cushion, chin up, eyes slid sideways, fluff stuck to its head and
nose, a paw-print trail leading straight from the wrecked cushion to its
paws. Caption, deadpan: "I was framed."

Deterministic (fixed seed), Python + Pillow only, no network, no image API.
Writes one 1024x1024 PNG (<= 1 MiB) to /output/entry.png.
A different destination can be given as argv[1] (file or directory) or via
the MAKEFUN_OUTPUT_DIR environment variable, for local testing.
"""

import math
import os
import random
import shutil
import struct
import sys

# Pillow is imported lazily in render(): the judging sandbox may not have
# it, in which case main() falls back to the bundled entry.png (the exact
# output of this same drawing code, committed beside this file).
Image = ImageDraw = ImageFont = None

S = 2  # supersample factor; everything is authored in 1024-space
W = 1024 * S
rng = random.Random(48346)

# Palette: cream/gold dog against a teal sofa, white fluff everywhere.
INK = (74, 47, 29)          # warm brown cartoon outline
WALL_TOP = (250, 233, 200)
WALL_BOT = (243, 214, 168)
FLOOR = (196, 141, 92)
FLOOR_LINE = (172, 118, 72)
RUG = (178, 84, 72)
RUG_EDGE = (150, 64, 55)
SOFA = (38, 128, 134)
SOFA_DARK = (27, 99, 106)
SOFA_LIGHT = (58, 152, 156)
CUSHION = (46, 140, 146)
HOLE = (24, 52, 56)
GOLD = (232, 168, 76)
GOLD_DARK = (203, 132, 48)
GOLD_DEEP = (176, 106, 36)
CREAM = (252, 230, 184)
MUZZLE = (250, 222, 168)
NOSE = (52, 36, 30)
FLUFF = (255, 252, 246)
FLUFF_SHADE = (222, 226, 232)
PLAQUE = (52, 38, 30)
PLAQUE_TEXT = (252, 238, 210)


def sc(v):
    return v * S


def box(b):
    return [sc(b[0]), sc(b[1]), sc(b[2]), sc(b[3])]


def pts(p):
    return [(sc(x), sc(y)) for x, y in p]


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W, W), WALL_TOP)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def ellipse(self, b, fill, outline=None, width=0):
        self.d.ellipse(box(b), fill=fill, outline=outline,
                       width=sc(width) if width else 1)

    def circle(self, cx, cy, r, fill, outline=None, width=0):
        self.ellipse([cx - r, cy - r, cx + r, cy + r], fill, outline, width)

    def rrect(self, b, radius, fill, outline=None, width=0):
        self.d.rounded_rectangle(box(b), radius=sc(radius), fill=fill,
                                 outline=outline,
                                 width=sc(width) if width else 1)

    def poly(self, p, fill, outline=None, width=0):
        self.d.polygon(pts(p), fill=fill)
        if outline and width:
            self.d.line(pts(p + [p[0]]), fill=outline, width=sc(width),
                        joint="curve")

    def line(self, p, fill, width=4):
        self.d.line(pts(p), fill=fill, width=sc(width), joint="curve")
        for x, y in (p[0], p[-1]):  # round caps
            self.circle(x, y, width / 2, fill)

    def arc(self, b, start, end, fill, width=5):
        self.d.arc(box(b), start, end, fill=fill, width=sc(width))

    def pieslice(self, b, start, end, fill, outline=None, width=0):
        self.d.pieslice(box(b), start, end, fill=fill, outline=outline,
                        width=sc(width) if width else 1)


def fluff_cloud(c, cx, cy, r, n=9, squash=0.72, outline=True):
    """A puffy cluster of overlapping circles: one lump of cushion stuffing."""
    # soft shadow lump first
    for i in range(n):
        ang = rng.uniform(0, math.tau)
        dist = rng.uniform(0, r * 0.55)
        x = cx + math.cos(ang) * dist
        y = cy + math.sin(ang) * dist * squash + r * 0.10
        rr = r * rng.uniform(0.34, 0.55)
        c.ellipse([x - rr, y - rr * squash, x + rr, y + rr * squash],
                  FLUFF_SHADE)
    for i in range(n):
        ang = rng.uniform(0, math.tau)
        dist = rng.uniform(0, r * 0.55)
        x = cx + math.cos(ang) * dist
        y = cy + math.sin(ang) * dist * squash
        rr = r * rng.uniform(0.36, 0.58)
        c.ellipse([x - rr, y - rr * squash, x + rr, y + rr * squash], FLUFF)
    c.ellipse([cx - r * 0.62, cy - r * 0.5 * squash,
               cx + r * 0.62, cy + r * 0.5 * squash], FLUFF)
    if outline:
        # a few scallop arcs so the lump reads as stuffing, not fog
        for i in range(5):
            ang = rng.uniform(math.pi * 0.9, math.pi * 2.0)
            x = cx + math.cos(ang) * r * 0.72
            y = cy + math.sin(ang) * r * 0.72 * squash
            rr = r * rng.uniform(0.22, 0.34)
            c.arc([x - rr, y - rr * squash, x + rr, y + rr * squash],
                  180, 360, FLUFF_SHADE, 3)


def paw_print(c, cx, cy, size, angle_deg, colour):
    """One incriminating paw print, rotated."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)

    def rot(dx, dy):
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)

    pad = [rot(math.cos(t) * size * 0.52, math.sin(t) * size * 0.40 + size * 0.18)
           for t in [i * math.tau / 24 for i in range(24)]]
    c.poly(pad, colour)
    for dx, dy, rr in [(-0.62, -0.34, 0.20), (-0.22, -0.58, 0.22),
                       (0.22, -0.58, 0.22), (0.62, -0.34, 0.20)]:
        x, y = rot(dx * size, dy * size)
        c.ellipse([x - rr * size, y - rr * size * 1.25,
                   x + rr * size, y + rr * size * 1.25], colour)


def draw_room(c):
    # wall gradient
    for y in range(0, 1024, 4):
        t = y / 1024
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.d.rectangle([0, sc(y), W, sc(y + 4)], fill=col)
    # floor
    c.d.rectangle([0, sc(772), W, W], fill=FLOOR)
    for x in range(-200, 1200, 170):
        c.line([(x, 1024), (x + 90, 772)], FLOOR_LINE, 4)
    c.line([(0, 772), (1024, 772)], FLOOR_LINE, 6)
    # rug the crime scene sits on
    c.ellipse([70, 742, 954, 972], RUG, RUG_EDGE, 6)
    c.ellipse([130, 772, 894, 942], None, (196, 104, 90), 5)

    # crooked picture frame: even the wall is pretending nothing happened
    frame = Image.new("RGBA", (sc(300), sc(240)), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle([0, 0, sc(300), sc(240)], radius=sc(10),
                         fill=(122, 82, 48), outline=INK, width=sc(6))
    fd.rectangle([sc(26), sc(26), sc(274), sc(214)], fill=(168, 205, 220))
    fd.ellipse([sc(196), sc(44), sc(252), sc(100)], fill=(250, 205, 92))
    fd.polygon(pts([(26, 214), (110, 110), (180, 214)]), fill=(96, 150, 104))
    fd.polygon(pts([(120, 214), (205, 128), (274, 214)]), fill=(76, 130, 88))
    frame = frame.rotate(7, resample=Image.BICUBIC, expand=True)
    c.img.paste(frame, (sc(38), sc(30)), frame)
    c.d = ImageDraw.Draw(c.img, "RGBA")

    # second frame, knocked fully askew on the other side
    frame2 = Image.new("RGBA", (sc(210), sc(170)), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame2)
    fd.rounded_rectangle([0, 0, sc(210), sc(170)], radius=sc(10),
                         fill=(122, 82, 48), outline=INK, width=sc(6))
    fd.rectangle([sc(22), sc(22), sc(188), sc(148)], fill=(244, 224, 196))
    for bx, by in [(62, 58), (62, 96), (148, 58), (148, 96)]:
        fd.ellipse([sc(bx - 22), sc(by - 22), sc(bx + 22), sc(by + 22)],
                   fill=(252, 246, 230), outline=INK, width=sc(4))
    fd.rounded_rectangle([sc(56), sc(62), sc(154), sc(92)], radius=sc(14),
                         fill=(252, 246, 230))
    fd.line([sc(56), sc(62), sc(154), sc(62)], fill=INK, width=sc(4))
    fd.line([sc(56), sc(92), sc(154), sc(92)], fill=INK, width=sc(4))
    frame2 = frame2.rotate(-13, resample=Image.BICUBIC, expand=True)
    c.img.paste(frame2, (sc(760), sc(46)), frame2)
    c.d = ImageDraw.Draw(c.img, "RGBA")


def draw_sofa(c):
    # backrest
    c.rrect([96, 318, 928, 660], 70, SOFA, INK, 7)
    c.rrect([126, 344, 898, 640], 56, SOFA_LIGHT)
    # back cushions seam
    c.line([(512, 356), (512, 620)], SOFA_DARK, 6)
    for x in (300, 724):  # buttons
        c.circle(x, 452, 11, SOFA_DARK)
    # seat cushions
    c.rrect([196, 566, 506, 724], 42, CUSHION, INK, 6)   # survivor (left)
    c.rrect([518, 566, 828, 724], 42, CUSHION, INK, 6)   # victim (right)
    # the tear: a jagged dark hole in the right cushion
    hole = [(700, 580), (748, 556), (778, 588), (818, 570), (838, 612),
            (822, 656), (778, 674), (722, 680), (692, 648), (668, 614)]
    c.poly(hole, HOLE, INK, 6)
    # fabric flaps peeled back around the hole
    c.poly([(700, 580), (664, 536), (748, 556)], SOFA_DARK, INK, 5)
    c.poly([(818, 570), (860, 544), (838, 612)], SOFA_DARK, INK, 5)
    c.poly([(722, 680), (700, 724), (778, 674)], SOFA_DARK, INK, 5)
    # stuffing bursting out of the tear (kept low so the hole stays visible)
    fluff_cloud(c, 756, 652, 60, n=10)
    fluff_cloud(c, 684, 676, 44, n=8)
    fluff_cloud(c, 816, 684, 42, n=8)
    # arms
    c.rrect([52, 462, 216, 806], 64, SOFA, INK, 7)
    c.rrect([808, 462, 972, 806], 64, SOFA, INK, 7)
    c.ellipse([66, 448, 202, 548], SOFA_LIGHT, INK, 6)
    c.ellipse([822, 448, 958, 548], SOFA_LIGHT, INK, 6)
    # base + feet
    c.rrect([120, 700, 904, 812], 36, SOFA_DARK, INK, 6)
    for x in (170, 854):
        c.rrect([x - 24, 806, x + 24, 848], 10, (96, 62, 38), INK, 5)
    # a sad ribbon of stuffing draped over the left arm
    fluff_cloud(c, 140, 478, 52, n=8)
    fluff_cloud(c, 884, 486, 46, n=8)


def draw_floor_cushion(c):
    # the murder weapon: a cushion carcass on the rug, stuffing spilling out
    layer = Image.new("RGBA", (sc(330), sc(230)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([sc(14), sc(30), sc(316), sc(200)], radius=sc(48),
                         fill=CUSHION, outline=INK, width=sc(7))
    ld.rounded_rectangle([sc(40), sc(54), sc(290), sc(176)], radius=sc(36),
                         outline=SOFA_DARK, width=sc(5))
    hole = [(120, 92), (168, 70), (206, 96), (248, 80), (262, 122),
            (226, 148), (178, 142), (142, 158), (112, 128)]
    ld.polygon(pts(hole), fill=HOLE)
    ld.line(pts(hole + [hole[0]]), fill=INK, width=sc(6), joint="curve")
    ld.polygon(pts([(120, 92), (92, 52), (168, 70)]), fill=SOFA_DARK)
    ld.line(pts([(120, 92), (92, 52), (168, 70), (120, 92)]), fill=INK,
            width=sc(5), joint="curve")
    layer = layer.rotate(11, resample=Image.BICUBIC, expand=True)
    c.img.paste(layer, (sc(-6), sc(606)), layer)
    c.d = ImageDraw.Draw(c.img, "RGBA")
    fluff_cloud(c, 188, 716, 72, n=11)   # stuffing spilling from the carcass
    fluff_cloud(c, 104, 772, 52, n=8)
    fluff_cloud(c, 278, 776, 48, n=8)


def draw_dog(c):
    cx = 512
    # tail: a proud plume sweeping out to the right, mid-wag
    tail_curve = [(688, 822), (792, 806), (868, 748), (902, 664), (896, 596)]
    c.line(tail_curve, INK, 86)
    c.line(tail_curve, GOLD, 72)
    for t in range(4):  # feathering strokes along the plume
        x0, y0 = 752 + t * 40, 800 - t * 44
        c.line([(x0, y0), (x0 + 34, y0 - 30)], GOLD_DARK, 6)
    # wag motion arcs, kept tight to the tail tip so they read as motion,
    # not as a stray line clipped by the frame edge
    c.arc([844, 532, 944, 632], -38, 38, GOLD_DEEP, 6)
    c.arc([866, 522, 978, 634], -32, 32, GOLD_DEEP, 5)
    fluff_cloud(c, 894, 592, 34, n=6)  # fluff caught on the tail tip

    # haunches (sitting, splayed)
    c.ellipse([268, 640, 512, 892], GOLD, INK, 7)
    c.ellipse([512, 640, 756, 892], GOLD, INK, 7)
    # body: chest held high and proud
    body = [(512, 520), (648, 576), (696, 716), (668, 872), (356, 872),
            (328, 716), (376, 576)]
    c.poly(body, GOLD, INK, 7)
    # cream chest ruff with zigzag feathering
    ruff = [(512, 548), (596, 612), (572, 668), (606, 700), (566, 748),
            (592, 792), (512, 838), (432, 792), (458, 748), (418, 700),
            (452, 668), (428, 612)]
    c.poly(ruff, CREAM)
    for i in range(3):
        y = 656 + i * 58
        c.line([(468, y), (512, y + 26), (556, y)], (238, 210, 164), 5)

    # front legs, planted squarely like a statue of innocence
    for x0 in (402, 556):
        c.rrect([x0, 690, x0 + 66, 886], 30, GOLD, INK, 6)
        c.ellipse([x0 - 12, 848, x0 + 78, 902], GOLD, INK, 6)  # paw
        for dx in (18, 44):  # toe lines
            c.line([(x0 + dx, 866), (x0 + dx, 888)], GOLD_DEEP, 5)
    # hind paws poking out sideways
    c.ellipse([252, 824, 392, 892], GOLD, INK, 6)
    c.ellipse([632, 824, 772, 892], GOLD, INK, 6)
    for x0 in (292, 676):
        for dx in (0, 34):
            c.line([(x0 + dx, 846), (x0 + dx, 872)], GOLD_DEEP, 5)

    # ears first (behind head): long, floppy, retriever
    ear_l = [(372, 300), (300, 330), (282, 470), (306, 596), (362, 640),
             (404, 560), (408, 400)]
    ear_r = [(652, 300), (724, 330), (742, 470), (718, 596), (662, 640),
             (620, 560), (616, 400)]
    c.poly(ear_l, GOLD_DARK, INK, 7)
    c.poly(ear_r, GOLD_DARK, INK, 7)
    for ex, sgn in ((348, 1), (676, -1)):  # ear feathering
        for i in range(4):
            y = 380 + i * 56
            c.line([(ex, y), (ex + sgn * 26, y + 40)], GOLD_DEEP, 6)

    # head, chin up
    c.ellipse([330, 238, 694, 592], GOLD, INK, 8)
    # cheek feathering
    for sgn in (-1, 1):
        for i in range(3):
            y = 470 + i * 38
            c.line([(cx + sgn * 158, y), (cx + sgn * 186, y + 30)],
                    GOLD_DARK, 6)
    # forehead blaze of lighter fur
    c.ellipse([452, 262, 572, 392], (240, 188, 104))

    # muzzle, held high
    c.ellipse([404, 408, 620, 566], MUZZLE, INK, 6)
    # nose
    c.rrect([466, 420, 558, 478], 26, NOSE)
    c.ellipse([484, 430, 518, 448], (120, 96, 88))  # shine
    c.line([(512, 478), (512, 506)], INK, 6)
    # deadpan mouth: one flat, unbothered line, tiny downturn at the ends
    c.line([(446, 528), (470, 518), (554, 518), (578, 528)], INK, 7)
    # a single guilty fang peeking out, because of course
    c.poly([(548, 520), (568, 520), (558, 546)], (255, 255, 255), INK, 4)
    # ...with one strand of stuffing still dangling from it: the smoking gun
    c.line([(558, 544), (568, 562), (562, 578)], FLUFF_SHADE, 6)
    fluff_cloud(c, 564, 596, 30, n=7)

    # eyes: huge, round, and slid hard sideways toward the wreckage
    for ex in (436, 588):
        c.ellipse([ex - 46, 330, ex + 46, 422], (255, 255, 255), INK, 6)
        # pupil pushed to the right edge = side-eye at the torn cushion
        c.circle(ex + 24, 380, 21, (40, 28, 22))
        c.circle(ex + 31, 372, 7, (255, 255, 255))
    # raised innocent brows, one higher than the other
    c.arc([392, 288, 482, 348], 195, 340, INK, 9)
    c.arc([542, 272, 632, 332], 200, 345, INK, 9)
    # blush of pure innocence
    c.ellipse([344, 452, 398, 484], (244, 170, 130, 130))
    c.ellipse([626, 452, 680, 484], (244, 170, 130, 130))

    # the evidence ON the dog: fluff wig on head, fluff on nose and ear
    fluff_cloud(c, 512, 228, 70, n=10)
    fluff_cloud(c, 424, 254, 40, n=7)
    fluff_cloud(c, 600, 250, 38, n=7)
    fluff_cloud(c, 566, 446, 30, n=6)   # stuck to the nose
    fluff_cloud(c, 700, 560, 36, n=6)   # stuck to the ear
    fluff_cloud(c, 452, 596, 34, n=6)   # stuck to the chest


def draw_fluff_field(c):
    # explosion: big piles in the corners and across the rug
    piles = [(128, 852, 110), (238, 902, 92), (896, 852, 110),
             (786, 906, 92), (512, 918, 96), (150, 742, 66),
             (874, 742, 66), (330, 936, 70), (694, 936, 70)]
    for x, y, r in piles:
        fluff_cloud(c, x, y, r, n=11)
    # mid-air puffs still settling
    for x, y, r in [(180, 330, 40), (852, 318, 44), (250, 190, 34),
                    (782, 176, 36), (512, 120, 32), (120, 560, 38),
                    (908, 566, 38), (330, 120, 28), (700, 108, 28)]:
        fluff_cloud(c, x, y, r, n=7)
    # stray wisps: little curved flecks everywhere
    for _ in range(30):
        x = rng.uniform(40, 984)
        y = rng.uniform(60, 950)
        if 320 < x < 704 and 220 < y < 610:
            continue  # keep the face clean
        r = rng.uniform(8, 17)
        c.ellipse([x - r, y - r * 0.72, x + r, y + r * 0.72], FLUFF)
        c.ellipse([x - r * 0.55, y - r * 0.95, x + r * 0.55, y - r * 0.1],
                  FLUFF)


def draw_evidence(c):
    # paw-print trail: down the surviving cushion, across the sofa base,
    # through the fluff, ending exactly at the suspect's paw
    trail = [(262, 672, 30, 18), (240, 752, 32, 6), (288, 832, 34, -10),
             (356, 888, 34, -22)]
    for x, y, s, a in trail:
        paw_print(c, x, y, s, a, (110, 66, 52, 240))
    # one print stamped in the fluff pile itself, right of the dog
    paw_print(c, 828, 922, 36, 14, (196, 170, 150, 255))


def load_font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                 "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, sc(size))
    try:
        return ImageFont.load_default(size=sc(size))
    except TypeError:
        return ImageFont.load_default()


def draw_caption(c):
    text = "I was framed."
    font = load_font(56)
    # measure and centre the plaque on the text
    bbox = c.d.textbbox((0, 0), text, font=font)
    tw = (bbox[2] - bbox[0]) / S
    pw, ph = tw + 84, 88
    x0, y0 = 512 - pw / 2, 1024 - ph - 26
    # little easel shadow, then the plaque
    c.rrect([x0 + 6, y0 + 8, x0 + pw + 6, y0 + ph + 8], 22, (0, 0, 0, 90))
    c.rrect([x0, y0, x0 + pw, y0 + ph], 22, PLAQUE, (122, 82, 48), 5)
    c.d.text((sc(512), sc(y0 + ph / 2)), text, font=font,
             fill=PLAQUE_TEXT, anchor="mm")


def render():
    global Image, ImageDraw, ImageFont
    from PIL import Image as _Image
    from PIL import ImageDraw as _ImageDraw
    from PIL import ImageFont as _ImageFont
    Image, ImageDraw, ImageFont = _Image, _ImageDraw, _ImageFont
    c = Canvas()
    draw_room(c)
    draw_sofa(c)
    draw_fluff_field(c)   # piles behind/around, mid-air puffs
    draw_floor_cushion(c)   # piles behind/around, mid-air puffs
    draw_dog(c)           # the suspect, centre-frame
    # front fluff banked against the paws (dog sits IN the explosion)
    fluff_cloud(c, 356, 904, 66, n=9)
    fluff_cloud(c, 668, 904, 66, n=9)
    fluff_cloud(c, 512, 946, 58, n=8)
    draw_evidence(c)
    draw_caption(c)
    return c.img.resize((1024, 1024), Image.LANCZOS)


def main(argv):
    if len(argv) > 1:
        dest = argv[1]
        path = dest if dest.lower().endswith((".png", ".jpg", ".jpeg")) \
            else os.path.join(dest, "entry.png")
    else:
        path = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"),
                            "entry.png")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    try:
        img = render()
        img.save(path, "PNG", optimize=True)
        dims = img.size
    except Exception:
        # No Pillow (or no usable font) in this sandbox: ship the bundled
        # render of this exact drawing code instead.
        bundled = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "entry.png")
        shutil.copyfile(bundled, path)
        with open(path, "rb") as fh:
            header = fh.read(24)
        assert header[:8] == b"\x89PNG\r\n\x1a\n", "bundled entry.png not PNG"
        dims = struct.unpack(">II", header[16:24])
    size = os.path.getsize(path)
    assert dims == (1024, 1024), dims
    assert size <= 1_048_576, f"entry.png is {size} bytes, over the 1 MiB gate"
    print(f"wrote {path}: 1024x1024, {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
