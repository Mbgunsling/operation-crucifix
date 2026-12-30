"""World textures, scenery, pickups, first-person weapons, HUD pieces, the
title screen, menu and briefing pictures. All drawn at their final size in
pixels; nothing is a shrunken render or photograph.

Run tools/gen_assets.py to write everything into game/.
"""
import math
import struct
import zlib
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/BarlowCondensed-Bold.ttf"     # the Alliance brand face for headings


# ---- helpers ----------------------------------------------------------------

def grab(im, left, top):
    """PNG bytes with the engine's offset chunk (where the picture's origin is)."""
    buf = BytesIO()
    im.save(buf, "PNG")
    data = buf.getvalue()
    body = struct.pack(">ii", left, top)
    chunk = struct.pack(">I", 8) + b"grAb" + body + struct.pack(">I", zlib.crc32(b"grAb" + body))
    return data[:33] + chunk + data[33:]


def plain(im):
    buf = BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def noise(w, h, cell, seed):
    """Smooth noise from 0 to 1 that tiles on both edges."""
    rng = np.random.default_rng(seed)
    gw, gh = max(1, w // cell), max(1, h // cell)
    g = rng.random((gh, gw))
    ys, xs = np.mgrid[0:h, 0:w]
    fx, fy = xs / cell, ys / cell
    x0, y0 = np.floor(fx).astype(int) % gw, np.floor(fy).astype(int) % gh
    x1, y1 = (x0 + 1) % gw, (y0 + 1) % gh
    tx, ty = fx - np.floor(fx), fy - np.floor(fy)
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    return (g[y0, x0] * (1 - tx) + g[y0, x1] * tx) * (1 - ty) + (g[y1, x0] * (1 - tx) + g[y1, x1] * tx) * ty


def fbm(w, h, seed, cell=32, octaves=4):
    out = np.zeros((h, w))
    amp, total = 1.0, 0.0
    for o in range(octaves):
        out += noise(w, h, max(1, cell >> o), seed + o * 17) * amp
        total += amp
        amp *= 0.5
    return out / total


def grain(w, h, seed):
    return np.random.default_rng(seed).random((h, w))


def tones(v, ramp):
    """Map 0..1 values onto a short ramp of colours: few tones, hard steps."""
    ramp = np.array(ramp, dtype=np.uint8)
    idx = np.clip((v * len(ramp)).astype(int), 0, len(ramp) - 1)
    return ramp[idx]


def image(a):
    return Image.fromarray(a.astype(np.uint8), "RGB")


def shade(a, mask, amount):
    """Darken (negative) or lighten (positive) the masked pixels."""
    a = a.astype(int)
    a[mask] = np.clip(a[mask] + amount, 0, 255)
    return a


# ---- ground and walls ---------------------------------------------------------

GRASS = [(9, 18, 11), (13, 26, 14), (18, 34, 17), (24, 44, 21), (32, 56, 26), (44, 70, 32)]
EARTH = [(30, 22, 15), (42, 31, 21), (54, 41, 28), (66, 51, 35), (80, 63, 44)]
STONE = [(34, 34, 34), (48, 48, 47), (62, 62, 60), (78, 78, 74), (96, 96, 90)]
CONC = [(60, 60, 58), (72, 72, 69), (84, 84, 80), (95, 95, 90), (106, 106, 100)]
SLAB = [(46, 46, 45), (56, 56, 54), (66, 66, 63), (76, 76, 72)]
TAR = [(20, 20, 22), (27, 27, 30), (34, 34, 38), (43, 43, 47)]
WOOD = [(48, 31, 17), (66, 44, 24), (84, 58, 32), (104, 74, 42), (124, 92, 54)]
STEEL = [(36, 40, 46), (48, 53, 60), (60, 66, 74), (76, 82, 90), (96, 102, 110)]


def grass(size=128):
    v = fbm(size, size, 1, 32) * 0.55 + grain(size, size, 2) * 0.45
    a = tones(v, GRASS).astype(int)
    rng = np.random.default_rng(3)
    for _ in range(size * 3):                       # blades: a short lit stroke
        x, y, n = rng.integers(size), rng.integers(size), rng.integers(2, 5)
        tone = GRASS[rng.integers(3, 6)]
        for i in range(n):
            a[(y - i) % size, x] = tone
        a[(y + 1) % size, x] = GRASS[0]
    return image(a)


def dirt(size=128):
    v = fbm(size, size, 4, 32) * 0.7 + grain(size, size, 5) * 0.3
    a = tones(v, EARTH).astype(int)
    rng = np.random.default_rng(6)
    for _ in range(size // 2):                      # pebbles, lit above, dark below
        x, y = rng.integers(size), rng.integers(size)
        a[y, x] = a[y, (x + 1) % size] = (104, 92, 76)
        a[(y + 1) % size, x] = a[(y + 1) % size, (x + 1) % size] = (22, 16, 11)
    return image(a)


def rock(size=128):
    v = fbm(size, size, 7, 32) * 0.75 + grain(size, size, 8) * 0.25
    a = tones(v, STONE).astype(int)
    rng = np.random.default_rng(9)
    for _ in range(7):                              # cracks
        x, y = rng.integers(size), rng.integers(size)
        for _ in range(rng.integers(14, 40)):
            a[y % size, x % size] = (16, 16, 16)
            a[(y + 1) % size, (x + 1) % size] = (104, 104, 98)
            x += rng.integers(-1, 2)
            y += 1
    return image(a)


def concrete_wall(size=128):
    """Poured concrete: board marks, pour lines, tie holes, rain streaks."""
    v = fbm(size, size, 10, 32) * 0.5 + grain(size, size, 11) * 0.2 + 0.15
    v += (noise(size, size, 4, 12)[:, :1] - 0.5) * 0.12          # faint board bands
    a = tones(np.clip(v, 0, 0.99), CONC).astype(int)
    rng = np.random.default_rng(13)
    for _ in range(9):                                            # streaks
        x, y, n = rng.integers(size), rng.integers(size), rng.integers(20, 70)
        for i in range(n):
            if rng.random() < 0.8:
                a[(y + i) % size, x] -= 12
    for y in range(0, size, 32):                                  # pour lines
        a[y] = (44, 44, 43)
        a[(y + 1) % size] += 10
    for x in range(0, size, 64):
        a[:, x] = (46, 46, 45)
        a[:, (x + 1) % size] += 8
    for x in range(16, size, 32):                                 # tie holes
        for y in range(16, size, 32):
            a[y:y + 2, x:x + 2] = (30, 30, 30)
            a[y + 2, x:x + 2] = (116, 116, 110)
    return image(np.clip(a, 0, 255))


def concrete_floor(size=128):
    v = fbm(size, size, 14, 32) * 0.6 + grain(size, size, 15) * 0.3
    a = tones(v, SLAB).astype(int)
    stain = fbm(size, size, 16, 64, 2) > 0.62
    a = shade(a, stain, -12)
    for k in range(0, size, 64):
        a[k], a[:, k] = (28, 28, 28), (28, 28, 28)
        a[(k + 1) % size] += 9
        a[:, (k + 1) % size] += 9
    rng = np.random.default_rng(17)
    x, y = 20, 0
    for _ in range(size):                                         # one long crack
        a[y % size, x % size] = (24, 24, 24)
        x += rng.integers(-1, 2)
        y += 1
    return image(np.clip(a, 0, 255))


def panel_wall(size=128):
    """Machine-room wall: riveted steel panels over a hazard-striped kick plate."""
    v = fbm(size, size, 31, 32) * 0.45 + grain(size, size, 32) * 0.25 + 0.15
    a = tones(np.clip(v, 0, 0.99), STEEL).astype(int)
    for x in range(0, size, 64):                                  # panel seams
        a[:, x] = (22, 25, 30)
        a[:, (x + 1) % size] += 14
    for y in (0, 80):
        a[y] = (22, 25, 30)
        a[(y + 1) % size] += 14
    for x in range(6, size, 64):                                  # rivets
        for y in list(range(8, 80, 16)) + [88]:
            for dx in (0, 52):
                a[y:y + 2, (x + dx) % size:(x + dx) % size + 2] = (118, 124, 132)
                a[y + 2, (x + dx) % size:(x + dx) % size + 2] = (20, 22, 26)
    yy, xx = np.mgrid[0:size, 0:size]
    band = (yy >= 104) & (yy < 122)                               # kick plate: black and amber
    stripe = ((xx + yy) // 10) % 2 == 0
    a[band] = (a[band] * 0.45).astype(int)                        # a dark kick plate (no stripes: the wall tiles upward)
    a[103] = (16, 16, 18)
    a[104] = (92, 98, 106)
    return image(np.clip(a, 0, 255))


def service_wall(size=128):
    """Corridor wall: concrete with a painted dado, a cable tray and two conduits."""
    a = np.array(concrete_wall(size).convert("RGB")).astype(int)
    a[72:128] = (a[72:128] * 0.55 + np.array((26, 38, 34)) * 0.9).astype(int)      # dark green dado
    a[70:72] = (150, 44, 36)                                      # red line above it
    a[20:27] = (30, 32, 36)                                       # cable tray
    a[27] = (96, 100, 108)
    a[19] = (70, 74, 80)
    for x in range(0, size, 32):
        a[14:20, x:x + 3] = (54, 58, 64)                          # hangers
    for y, c in ((40, (92, 60, 40)), (48, (70, 76, 84))):         # two conduits
        a[y:y + 4] = c
        a[y] = np.minimum(255, np.array(c) + 40)
        a[y + 4] = (26, 26, 28)
        for x in range(8, size, 64):
            a[y - 1:y + 5, x:x + 4] = (40, 42, 46)                # clips
    return image(np.clip(a, 0, 255))


def tile_wall(size=64):
    """Barracks wall: off-white glazed tile, stained, over a grey skirting."""
    v = fbm(size, size, 41, 32) * 0.5 + grain(size, size, 42) * 0.2 + 0.2
    ramp = [(96, 98, 92), (112, 114, 106), (126, 128, 118), (138, 140, 128)]
    a = tones(np.clip(v, 0, 0.99), ramp).astype(int)
    for k in range(0, size, 16):
        a[k], a[:, k] = (58, 60, 58), (58, 60, 58)
    stain = fbm(size, size, 43, 32, 2) > 0.64
    a = shade(a, stain, -22)
    a[52:64] = (52, 54, 56)
    a[52] = (84, 86, 88)
    return image(np.clip(a, 0, 255))


def machine_face(size=64):
    """The side of a machine: louvres, an access panel, two gauges and a warning plate."""
    v = fbm(size, size, 51, 16) * 0.4 + grain(size, size, 52) * 0.2 + 0.25
    ramp = [(40, 46, 44), (52, 60, 57), (64, 73, 69), (78, 88, 83)]
    a = tones(np.clip(v, 0, 0.99), ramp).astype(int)
    a[0], a[:, 0] = (20, 22, 22), (20, 22, 22)
    a[1], a[:, 1] = (104, 112, 108), (104, 112, 108)
    for y in range(8, 30, 4):                                     # louvres
        a[y, 6:34] = (16, 18, 18)
        a[y + 1, 6:34] = (96, 104, 100)
    a[6:32, 40:60] = (34, 38, 38)                                 # access panel
    a[6, 40:60] = a[31, 40:60] = (18, 20, 20)
    a[18:20, 56:58] = (150, 150, 140)
    for cx in (12, 28):                                           # gauges
        yy, xx = np.mgrid[0:size, 0:size]
        d = (yy - 44) ** 2 + (xx - cx) ** 2
        a[d <= 30] = (18, 20, 20)
        a[d <= 18] = (176, 180, 168)
        a[43:45, cx:cx + 4] = (150, 40, 30)
    a[38:50, 42:60] = (170, 124, 30)                              # warning plate
    a[40:42, 44:58] = a[45:47, 44:58] = (26, 24, 20)
    a[56:64] = (a[56:64] * 0.5).astype(int)
    return image(np.clip(a, 0, 255))


def light_panel(size=64):
    """A ceiling light: two tubes behind a grille."""
    a = np.zeros((size, size, 3), int) + (34, 36, 40)
    for x0 in (10, 38):
        a[4:60, x0:x0 + 16] = (232, 236, 214)
        a[4:60, x0 + 7:x0 + 9] = (255, 255, 240)
    for y in range(4, 60, 8):
        a[y, 8:56] = (70, 74, 78)
    return image(np.clip(a, 0, 255))


def roofing(size=64):
    v = fbm(size, size, 18, 16) * 0.5 + grain(size, size, 19) * 0.5
    a = tones(v, TAR).astype(int)
    for y in range(0, size, 32):
        a[y] = (12, 12, 14)
        a[(y + 1) % size] += 8
    return image(np.clip(a, 0, 255))


def planks(size=64):
    v = noise(size, size, 4, 20)[:1, :].repeat(size, 0) * 0.35 + fbm(size, size, 21, 8)[:, :1].repeat(size, 1) * 0.0
    stretch = np.repeat(grain(size // 16 + 1, size, 22), 16, axis=1)[:, :size]      # long grain down each plank
    v = v + stretch * 0.25 + grain(size, size, 23) * 0.2 + 0.1
    a = tones(np.clip(v, 0, 0.99), WOOD).astype(int)
    for x in range(0, size, 16):
        a[:, x] = (26, 16, 8)
        a[:, (x + 1) % size] += 12
        for y in (6, size - 8):                                   # nails
            a[y, x + 7] = (150, 150, 150)
            a[y + 1, x + 7] = (20, 12, 6)
    return image(np.clip(a, 0, 255))


def bark(size=64):
    """A fallen trunk: long furrows, moss on top."""
    v = np.repeat(grain(size // 8 + 1, size, 31), 8, axis=1)[:, :size] * 0.5 + grain(size, size, 32) * 0.25 + 0.1
    a = tones(np.clip(v, 0, 0.99), EARTH).astype(int)
    moss = fbm(size, size, 33, 6) > 0.62
    a[moss] = np.array(GRASS[3])
    return image(np.clip(a, 0, 255))


def tread_plate(size=64):
    v = fbm(size, size, 24, 32) * 0.5 + grain(size, size, 25) * 0.15 + 0.15
    a = tones(v, STEEL).astype(int)
    for y in range(0, size, 8):                                   # raised lozenges
        for x in range((y // 8 % 2) * 4, size, 8):
            for i in range(4):
                a[(y + i) % size, (x + i) % size] += 26
                a[(y + i + 1) % size, (x + i) % size] -= 22
    a[0], a[:, 0] = (20, 22, 26), (20, 22, 26)
    a[1] += 14
    a[:, 1] += 14
    return image(np.clip(a, 0, 255))


def hazard(size=64):
    a = np.array(tread_plate(size)).astype(int)
    ys, xs = np.mgrid[0:size, 0:size]
    band = ((xs + ys) // 8) % 2 == 0
    a[band] = a[band] * 0.3 + np.array((170, 120, 20)) * 0.7
    a[~band] = a[~band] * 0.45
    return image(np.clip(a, 0, 255))


def forest_wall(w=256, h=128):
    """The edge of the woods at night: trunks in front of blackness."""
    a = tones(fbm(w, h, 26, 32) * 0.45, [(4, 8, 6), (6, 12, 8), (9, 17, 11), (12, 22, 14)]).astype(int)
    rng = np.random.default_rng(27)
    x = 0
    while x < w - 6:
        width = int(rng.integers(5, 15))
        depth = rng.random()                                       # far trunks are darker
        base = np.array((34, 27, 20)) * (0.45 + 0.55 * depth)
        for i in range(width):
            lit = 1.25 if i < width * 0.3 else (0.7 if i > width * 0.7 else 1.0)
            bark = 0.8 + 0.4 * rng.random(h)
            a[:, (x + i) % w] = np.outer(bark * lit, base)
        for _ in range(int(width * 1.5)):                          # bark furrows
            fx, fy, fl = x + rng.integers(width), rng.integers(h), rng.integers(4, 14)
            a[fy:fy + fl, fx % w] = a[fy:fy + fl, fx % w] * 0.55
        x += width + int(rng.integers(4, 26))
    fern = fbm(w, h, 28, 16)                                       # undergrowth along the bottom
    ys = np.mgrid[0:h, 0:w][0]
    low = (fern + (ys - h + 34) / 40) > 1.0
    a[low] = tones(fern[low], [(8, 16, 9), (12, 24, 13), (18, 34, 17), (26, 46, 22)])
    return image(np.clip(a, 0, 255))


def night_sky(w=1024, h=400):
    """Stars, thin cloud, and the glow of a war on the horizon."""
    ys, xs = np.mgrid[0:h, 0:w]
    depth = ys / h
    a = np.zeros((h, w, 3))
    a[..., 0] = 5 + 26 * depth ** 3
    a[..., 1] = 7 + 14 * depth ** 2.5
    a[..., 2] = 16 + 12 * depth
    glow = np.exp(-((xs - 700) / 190.0) ** 2) * np.clip((depth - 0.45) * 2.2, 0, 1) ** 2      # fires to the east
    a[..., 0] += glow * 120
    a[..., 1] += glow * 46
    cloud = fbm(w, h, 29, 128, 5)
    band = np.clip((cloud - 0.5) * 4, 0, 1) * np.clip(depth * 1.6, 0.15, 1)
    a += band[..., None] * np.array((16, 15, 22)) + (band * glow)[..., None] * np.array((90, 40, 10))
    a = (a // 6) * 6                                               # hard steps, no smooth gradient
    rng = np.random.default_rng(30)
    for _ in range(900):
        x, y = rng.integers(w), int(rng.random() ** 1.6 * h * 0.8)
        if band[y, x] < 0.25:
            v = rng.integers(90, 230)
            a[y, x] = (v, v, min(255, v + 20))
    ridge = (h - 26 - fbm(w, 1, 31, 64, 4)[0] * 22).astype(int)   # treeline
    for x in range(w):
        top = ridge[x] - (3 if (x * 7) % 5 == 0 else 0)
        a[top:, x] = (3, 5, 5)
    return image(np.clip(a, 0, 255))


SURFACES = {
    "CXGRASS": grass, "CXDIRT": dirt, "CXROCK": rock, "CXCONC": concrete_wall, "CXWALL": concrete_wall, "CXPANL": panel_wall, "CXMACH": machine_face, "CXLITE": light_panel, "CXSERV": service_wall, "CXTILE": tile_wall,
    "CXCONF": concrete_floor, "CXFLOOR": concrete_floor, "CXROOF": roofing, "CXCEIL": roofing,
    "CXWOOD": planks, "CXBARK": bark, "CXMETAL": tread_plate, "CXLEDGE": hazard, "CXTREES": forest_wall, "CXSKY": night_sky,
}


# ---- scenery -----------------------------------------------------------------

def canvas(w, h):
    im = Image.new("RGBA", (w, h))
    return im, ImageDraw.Draw(im)


def speckle(im, seed, amount=10):
    """Break up flat fills with a little value noise, keeping edges crisp."""
    a = np.array(im).astype(int)
    n = (grain(im.width, im.height, seed) - 0.5) * 2 * amount
    a[..., :3] = np.clip(a[..., :3] + n[..., None].astype(int), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def tree():
    """A spruce, 96 by 240: drooping tiers, lit from the upper left."""
    im, d = canvas(96, 240)
    d.rectangle((44, 150, 51, 239), fill=(40, 30, 22, 255))
    d.rectangle((44, 150, 46, 239), fill=(58, 44, 32, 255))
    d.rectangle((50, 150, 51, 239), fill=(24, 18, 13, 255))
    rng = np.random.default_rng(40)
    for tier in range(11):
        top = 4 + tier * 17
        half = 9 + tier * 3.6
        for y in range(top, top + 30):
            t = (y - top) / 30
            reach = half * (0.25 + 0.75 * t)
            for x in range(int(48 - reach), int(48 + reach) + 1):
                if rng.random() < 0.13 * (0.3 + abs(x - 48) / reach):
                    continue
                lit = (48 - x) / reach * 0.5 + (1 - t) * 0.5
                g = GRASS[int(np.clip(1.2 + lit * 2.6 + rng.random() * 1.3, 0, 5))]
                im.putpixel((x, y), g + (255,))
    return im, 48, 238


def _clump(w, h, seed, tones_, lean=0.0, gaps=0.2):
    """A mound of leaves: lighter up and to the left."""
    im, d = canvas(w, h)
    rng = np.random.default_rng(seed)
    for y in range(h):
        t = y / h
        reach = (w / 2 - 1) * (0.35 + 0.65 * np.sin(min(1.0, t * 1.15) * np.pi / 2))
        for x in range(w):
            off = x - w / 2 - lean * (h - y)
            if abs(off) > reach * (0.8 + 0.2 * rng.random()) or rng.random() < gaps * (0.4 + abs(off) / max(reach, 1)):
                continue
            lit = -off / max(reach, 1) * 0.5 + (1 - t) * 0.6
            im.putpixel((x, y), tones_[int(np.clip(1.0 + lit * 2.6 + rng.random() * 1.5, 0, 5))] + (255,))
    return im


def bush():
    im = _clump(72, 46, 70, GRASS)
    return im, 36, 45


def fern():
    im, d = canvas(56, 30)
    rng = np.random.default_rng(71)
    for k in range(9):                                  # arching fronds from one root
        ang = -math.pi * (0.08 + 0.84 * k / 8)
        length = 20 + rng.integers(0, 8)
        for s in range(length):
            x = 28 + math.cos(ang) * s
            y = 29 + math.sin(ang) * s * 0.9 + (s / length) ** 2 * 7
            for wdt in range(-2, 3):
                if abs(wdt) <= 2 - s * 2 // length and 0 <= int(y) + wdt < 30 and 0 <= int(x) < 56:
                    im.putpixel((int(x), int(y) + wdt), GRASS[int(np.clip(2 + (1 - k / 8) * 2 + rng.random() * 1.4, 0, 5))] + (255,))
    return im, 28, 29


def stump():
    im, d = canvas(30, 26)
    d.rectangle((5, 6, 24, 25), fill=EARTH[1] + (255,))
    for x in range(5, 25, 3):
        d.line((x, 7, x, 25), fill=EARTH[0] + (255,))
    d.line((5, 6, 5, 25), fill=EARTH[3] + (255,))
    d.ellipse((4, 1, 25, 10), fill=EARTH[4] + (255,), outline=EARTH[2] + (255,))
    d.ellipse((10, 3, 19, 8), outline=EARTH[2] + (255,))
    return speckle(im, 72, 6), 15, 25


def dead_tree():
    im, d = canvas(70, 200)
    d.polygon(((30, 199), (40, 199), (37, 40), (33, 40)), fill=EARTH[1] + (255,))
    d.line((31, 199, 34, 40), fill=EARTH[3] + (255,))
    for x1, y1, x2, y2 in ((35, 120, 60, 84), (34, 96, 8, 60), (36, 70, 56, 36), (35, 52, 18, 20), (35, 40, 38, 4)):
        d.line((x1, y1, x2, y2), fill=EARTH[1] + (255,), width=3)
        d.line((x1, y1 - 1, x2, y2 - 1), fill=EARTH[3] + (255,))
    return speckle(im, 73, 6), 35, 198


def boulder():
    im, d = canvas(64, 40)
    d.polygon(((2, 39), (8, 16), (24, 3), (44, 6), (58, 20), (62, 39)), fill=STONE[2] + (255,))
    d.polygon(((8, 16), (24, 3), (44, 6), (30, 18)), fill=STONE[4] + (255,))
    d.polygon(((30, 18), (44, 6), (58, 20), (62, 39), (40, 39)), fill=STONE[1] + (255,))
    for x in range(4, 30, 3):
        im.putpixel((x, 38), GRASS[3] + (255,))
    return speckle(im, 74, 8), 32, 39


def drop_pod():
    """The marine's pod where it struck: a scorched steel capsule, hatch blown."""
    im, d = canvas(72, 120)
    for x in range(8, 64):                                         # round body, shaded across
        t = (x - 8) / 55
        v = int(96 - 70 * abs(t - 0.32) ** 0.9)
        top = 14 + int(16 * abs(t - 0.5) ** 2 * 4)
        d.line((x, top, x, 106), fill=(v, v + 2, v + 6, 255))
    d.polygon(((24, 14), (48, 14), (40, 2), (32, 2)), fill=(60, 62, 68, 255))       # nose
    d.line((33, 2, 26, 13), fill=(110, 112, 118, 255))
    d.rectangle((8, 44, 63, 52), fill=(122, 26, 24, 255))                           # the AN's red band
    d.rectangle((8, 44, 28, 46), fill=(170, 48, 40, 255))
    d.rectangle((26, 56, 46, 100), fill=(10, 10, 12, 255))                          # open hatch
    d.line((26, 56, 26, 100), fill=(120, 122, 128, 255))
    d.line((27, 100, 46, 100), fill=(30, 30, 32, 255))
    for x in (12, 20, 52, 60):
        d.line((x, 20, x, 104), fill=(30, 32, 36, 255))
    for fx in (2, 58):                                             # landing legs
        d.polygon(((fx + 6, 96), (fx + 12, 96), (fx + 12, 119), (fx, 119)), fill=(44, 46, 50, 255))
    a = np.array(im).astype(int)                                   # scorching up from the ground
    ys = np.mgrid[0:120, 0:72][0]
    burn = (fbm(72, 120, 41, 16) * 60 + (ys - 70)).clip(0, 60)
    a[..., :3] = np.clip(a[..., :3] - burn[..., None], 0, 255)
    return speckle(Image.fromarray(a.astype(np.uint8), "RGBA"), 42, 6), 36, 119


def crate(broken=False):
    if broken:
        im, d = canvas(48, 14)
        rng = np.random.default_rng(43)
        for _ in range(26):
            x, y = int(rng.integers(0, 44)), int(rng.integers(3, 12))
            d.line((x, y, x + int(rng.integers(3, 9)), y + int(rng.integers(-3, 3))), fill=WOOD[int(rng.integers(0, 5))] + (255,))
        return im, 24, 14
    im, d = canvas(40, 40)
    im.paste(planks(64).crop((0, 0, 40, 40)))
    im.putalpha(255)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 39, 39), outline=WOOD[0] + (255,))
    d.rectangle((1, 1, 38, 4), fill=WOOD[3] + (255,))
    d.rectangle((1, 35, 38, 38), fill=WOOD[1] + (255,))
    d.line((2, 6, 37, 33), fill=WOOD[1] + (255,), width=3)
    d.line((2, 5, 37, 32), fill=WOOD[4] + (255,))
    return im, 20, 40


def lamp():
    im, d = canvas(24, 108)
    d.rectangle((11, 14, 13, 107), fill=(52, 54, 58, 255))
    d.line((11, 14, 11, 107), fill=(86, 88, 92, 255))
    d.rectangle((9, 100, 15, 107), fill=(40, 42, 46, 255))
    d.polygon(((4, 6), (20, 6), (17, 14), (7, 14)), fill=(46, 48, 52, 255))
    d.rectangle((7, 14, 17, 17), fill=(255, 238, 190, 255))
    d.line((7, 18, 17, 18), fill=(200, 160, 90, 255))
    return im, 12, 107


def console(used=False):
    im, d = canvas(44, 56)
    d.rectangle((0, 8, 43, 55), fill=(44, 48, 54, 255))
    d.rectangle((0, 8, 2, 55), fill=(70, 76, 84, 255))
    d.rectangle((40, 8, 43, 55), fill=(28, 30, 34, 255))
    d.polygon(((0, 8), (43, 8), (40, 0), (3, 0)), fill=(58, 62, 70, 255))
    screen = (22, 40, 28) if used else (30, 150, 70)
    d.rectangle((5, 12, 38, 32), fill=screen + (255,))
    for y in range(13, 32, 2):
        d.line((6, y, 37 - (y * 7) % 13, y), fill=((40, 70, 48) if used else (130, 255, 160)) + (255,))
    for x in range(6, 38, 4):
        for y in (38, 43):
            d.rectangle((x, y, x + 2, y + 2), fill=(96, 100, 108, 255))
    d.rectangle((30, 48, 37, 51), fill=((60, 20, 20) if used else (220, 60, 40)) + (255,))
    return im, 22, 56


def antenna():
    im, d = canvas(40, 220)
    for y in range(0, 216, 18):
        w0, w1 = 3 + y // 22, 3 + (y + 18) // 22
        d.line((20 - w0, y, 20 - w1, y + 18), fill=(96, 100, 106, 255))
        d.line((20 + w0, y, 20 + w1, y + 18), fill=(60, 62, 68, 255))
        d.line((20 - w0, y, 20 + w1, y + 18), fill=(70, 74, 80, 255))
        d.line((20 - w1, y + 18, 20 + w1, y + 18), fill=(82, 86, 92, 255))
    d.rectangle((19, 0, 21, 2), fill=(255, 50, 40, 255))
    d.ellipse((8, 60, 18, 70), outline=(120, 124, 130, 255))
    return im, 20, 219


def target(frame):
    """Range target: a plywood figure on a post. A standing, B down, C struck."""
    if frame == "B":
        im, d = canvas(60, 10)
        d.rectangle((0, 3, 59, 9), fill=WOOD[2] + (255,))
        d.line((0, 3, 59, 3), fill=WOOD[4] + (255,))
        return im, 30, 10
    im, d = canvas(36, 60)
    body = (236, 232, 214) if frame == "C" else WOOD[3]
    edge = (255, 255, 255) if frame == "C" else WOOD[4]
    d.rectangle((16, 40, 19, 59), fill=WOOD[1] + (255,))
    d.polygon(((6, 18), (30, 18), (33, 44), (3, 44)), fill=body + (255,))
    d.ellipse((11, 2, 25, 18), fill=body + (255,))
    d.line((6, 18, 3, 44), fill=edge + (255,))
    d.arc((11, 2, 25, 18), 150, 300, fill=edge + (255,))
    for r in (3, 7):
        d.ellipse((18 - r, 30 - r, 18 + r, 30 + r), outline=(30, 26, 22, 255))
    return im, 18, 60


# ---- pickups -------------------------------------------------------------------

def _box(w, h, base, lid=None):
    im, d = canvas(w, h)
    d.rectangle((0, 0, w - 1, h - 1), fill=base + (255,))
    d.line((0, 0, w - 1, 0), fill=tuple(min(255, c + 50) for c in base) + (255,))
    d.line((0, 0, 0, h - 1), fill=tuple(min(255, c + 30) for c in base) + (255,))
    d.line((w - 1, 1, w - 1, h - 1), fill=tuple(c // 2 for c in base) + (255,))
    d.line((0, h - 1, w - 1, h - 1), fill=tuple(c // 2 for c in base) + (255,))
    if lid:
        d.rectangle((1, 1, w - 2, 3), fill=lid + (255,))
    return im, d


def pickup(letter):
    if letter == "A":                                   # MSP magazine
        im, d = _box(8, 16, (70, 72, 78))
        d.line((2, 3, 2, 12), fill=(20, 20, 22, 255))
        d.rectangle((1, 0, 6, 1), fill=(190, 150, 70, 255))
    elif letter == "B":                                 # MBR magazine, curved
        im, d = canvas(14, 22)
        d.polygon(((2, 0), (11, 0), (13, 21), (5, 21)), fill=(32, 34, 38, 255))
        d.line((2, 0, 5, 21), fill=(80, 84, 90, 255))
        d.line((3, 0, 10, 0), fill=(190, 150, 70, 255))
        for y in (6, 11, 16):
            d.line((4, y, 11, y), fill=(18, 18, 20, 255))
    elif letter == "C":                                 # 12 gauge, a box
        im, d = _box(18, 12, (120, 30, 26), (200, 160, 70))
        d.rectangle((6, 6, 11, 9), fill=(230, 220, 190, 255))
    elif letter == "D":                                 # AN-MG drum
        im, d = canvas(22, 22)
        d.ellipse((0, 0, 21, 21), fill=(52, 64, 50, 255))
        d.arc((0, 0, 21, 21), 140, 300, fill=(110, 126, 100, 255))
        d.ellipse((7, 7, 14, 14), fill=(30, 36, 30, 255))
        d.rectangle((8, 0, 13, 2), fill=(190, 150, 70, 255))
    elif letter == "E":                                 # .410 shells, three
        im, d = canvas(14, 12)
        for x in (0, 5, 10):
            d.rectangle((x, 0, x + 3, 8), fill=(150, 34, 30, 255))
            d.line((x, 0, x, 8), fill=(210, 80, 60, 255))
            d.rectangle((x, 9, x + 3, 11), fill=(200, 160, 70, 255))
    elif letter == "F":                                 # the AN-MG itself
        im, d = canvas(64, 20)
        d.rectangle((10, 6, 44, 13), fill=(40, 44, 48, 255))
        d.line((10, 6, 44, 6), fill=(96, 102, 110, 255))
        d.rectangle((44, 8, 63, 10), fill=(30, 32, 36, 255))
        d.polygon(((0, 5), (10, 7), (10, 13), (0, 15)), fill=(28, 30, 34, 255))
        d.rectangle((20, 13, 32, 19), fill=(52, 64, 50, 255))
        d.rectangle((14, 13, 17, 19), fill=(28, 30, 34, 255))
    elif letter == "I":                                 # launcher round
        im, d = canvas(8, 24)
        d.polygon(((3, 0), (4, 0), (7, 6), (7, 17), (0, 17), (0, 6)), fill=(74, 84, 62, 255))
        d.rectangle((0, 6, 2, 17), fill=(150, 164, 124, 255))
        d.rectangle((0, 9, 7, 10), fill=(220, 190, 70, 255))
        d.rectangle((1, 18, 6, 23), fill=(150, 120, 60, 255))
    elif letter == "K":                                 # the MGL
        im, d = canvas(60, 20)
        d.polygon(((0, 6), (12, 6), (12, 10), (0, 13)), fill=(30, 32, 36, 255))
        d.rectangle((12, 7, 22, 10), fill=(58, 62, 70, 255))
        d.rectangle((22, 2, 36, 16), fill=(96, 102, 110, 255))
        d.line((22, 2, 36, 2), fill=(190, 196, 204, 255))
        d.rectangle((36, 6, 59, 10), fill=(58, 62, 70, 255))
        d.rectangle((16, 10, 20, 19), fill=(24, 26, 30, 255))
    elif letter == "L":                                 # 28 mm rounds
        im, d = canvas(15, 12)
        for x in (0, 5, 10):
            d.rectangle((x, 3, x + 3, 11), fill=(74, 84, 62, 255))
            d.rectangle((x, 0, x + 3, 3), fill=(210, 190, 80, 255))
            d.line((x, 3, x, 11), fill=(150, 164, 124, 255))
    elif letter == "M":                                 # the Type 2 AMR
        im, d = canvas(76, 16)
        d.polygon(((0, 5), (14, 5), (14, 12), (0, 14)), fill=(40, 44, 48, 255))
        d.rectangle((14, 6, 40, 11), fill=(52, 56, 62, 255))
        d.rectangle((40, 7, 75, 9), fill=(30, 32, 36, 255))
        d.rectangle((20, 1, 38, 5), fill=(30, 32, 36, 255))
        d.line((20, 1, 38, 1), fill=(60, 110, 140, 255))
        d.rectangle((20, 11, 25, 15), fill=(24, 26, 30, 255))
    elif letter == "N":                                 # AMR magazine
        im, d = canvas(10, 16)
        d.rectangle((0, 0, 9, 15), fill=(52, 56, 62, 255))
        d.line((0, 0, 0, 15), fill=(120, 126, 134, 255))
        d.rectangle((2, 0, 7, 2), fill=(200, 160, 70, 255))
    elif letter == "O":                                 # the PPC
        im, d = canvas(64, 18)
        d.rectangle((4, 4, 46, 12), fill=(96, 104, 74, 255))
        d.line((4, 4, 46, 4), fill=(160, 170, 130, 255))
        d.polygon(((46, 2), (63, 6), (63, 10), (46, 14)), fill=(52, 56, 62, 255))
        d.rectangle((14, 12, 19, 17), fill=(24, 26, 30, 255))
        d.rectangle((26, 12, 36, 15), fill=(60, 200, 210, 255))
    elif letter == "P":                                 # PPC cell
        im, d = canvas(10, 14)
        d.rectangle((0, 0, 9, 13), fill=(52, 56, 62, 255))
        d.rectangle((2, 3, 7, 10), fill=(60, 200, 210, 255))
        d.line((0, 0, 0, 13), fill=(120, 126, 134, 255))
    elif letter == "J":                                 # the launcher itself
        im, d = canvas(72, 18)
        d.rectangle((6, 5, 66, 11), fill=(58, 62, 70, 255))
        d.line((6, 5, 66, 5), fill=(170, 178, 186, 255))
        d.polygon(((0, 2), (6, 5), (6, 11), (0, 14)), fill=(30, 32, 36, 255))
        d.rectangle((66, 4, 71, 12), fill=(150, 30, 26, 255))
        d.rectangle((30, 11, 35, 17), fill=(24, 26, 30, 255))
        d.rectangle((40, 1, 46, 4), fill=(60, 110, 140, 255))
    elif letter == "H":                                 # armour plate
        im, d = canvas(18, 20)
        d.polygon(((2, 0), (15, 0), (17, 4), (17, 13), (9, 19), (0, 13), (0, 4)), fill=(74, 84, 92, 255))
        d.line((2, 0, 0, 4, 0, 13), fill=(150, 166, 178, 255))
        d.line((2, 0, 15, 0), fill=(150, 166, 178, 255))
        d.line((17, 5, 17, 13, 9, 19), fill=(36, 42, 48, 255))
        d.line((4, 6, 13, 6), fill=(110, 124, 134, 255))
        d.line((4, 10, 13, 10), fill=(110, 124, 134, 255))
    else:                                               # G: medical kit, the star in a diamond
        im, d = _box(18, 14, (58, 74, 52), (84, 104, 74))
        d.polygon(((9, 3), (14, 8), (9, 13), (4, 8)), outline=(230, 236, 224, 255))
        d.line((9, 5, 9, 11), fill=(230, 236, 224, 255))
        d.line((6, 8, 12, 8), fill=(230, 236, 224, 255))
    return im, im.width // 2, im.height


def charge(frame):
    """A satchel charge on its mount: A waiting, B set with the lamp lit, C lamp dark."""
    im, d = _box(20, 14, (62, 70, 50), (88, 98, 72))
    d.line((3, 2, 3, 13), fill=(30, 34, 26, 255))
    d.line((16, 2, 16, 13), fill=(30, 34, 26, 255))
    if frame == "A":
        d.rectangle((7, 5, 12, 9), outline=(150, 160, 130, 255))
    else:
        d.rectangle((7, 4, 12, 9), fill=(255, 60, 40, 255) if frame == "B" else (90, 24, 20, 255))
    return im, im.width // 2, im.height


CHAFF_BAND, FOAM_BAND = 5, 6
GRENADE_BANDS = [(96, 130, 70), (70, 100, 190), (236, 236, 236), (140, 140, 140),
                 (230, 100, 50), (220, 220, 130), (236, 226, 196), (70, 226, 255)]


def grenade(n, scale=1):
    """The Mk 5 body with its payload band."""
    im, d = canvas(10, 15)
    d.rectangle((1, 3, 8, 14), fill=(46, 50, 44, 255))
    d.line((1, 3, 1, 14), fill=(92, 98, 86, 255))
    d.line((8, 4, 8, 14), fill=(24, 26, 22, 255))
    d.rectangle((1, 7, 8, 9), fill=GRENADE_BANDS[n] + (255,))
    if n == CHAFF_BAND:                                 # chaff: a striped band
        for x in range(1, 9, 2):
            d.line((x, 7, x, 9), fill=(46, 50, 44, 255))
    if n == FOAM_BAND:                                  # foam: two bands
        d.rectangle((1, 6, 8, 7), fill=GRENADE_BANDS[n] + (255,))
        d.rectangle((1, 8, 8, 9), fill=(46, 50, 44, 255))
        d.rectangle((1, 10, 8, 11), fill=GRENADE_BANDS[n] + (255,))
    d.rectangle((3, 0, 6, 2), fill=(120, 124, 128, 255))
    d.line((7, 1, 9, 5), fill=(150, 154, 158, 255))
    return im, 5, 15


def blob(size, colour, alpha, seed, hot=None):
    """A soft-edged, lumpy cloud: smoke, fire, a burst."""
    ys, xs = np.mgrid[0:size, 0:size]
    r = np.hypot(xs - size / 2, ys - size / 2) / (size / 2)
    lump = fbm(size, size, seed, max(4, size // 4), 3)
    v = 1 - r + (lump - 0.5) * 0.7
    a = np.zeros((size, size, 4))
    a[..., :3] = colour
    if hot:
        core = np.clip(v * 1.6 - 0.5, 0, 1)[..., None]
        a[..., :3] = a[..., :3] * (1 - core) + np.array(hot) * core
    a[..., :3] = (a[..., :3] * (0.7 + 0.5 * lump[..., None]) // 8) * 8
    a[..., 3] = np.where(v > 0.28, alpha, 0)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), size // 2, size // 2


# ---- first-person weapons ------------------------------------------------------

GUN = [(14, 15, 17), (26, 28, 31), (40, 43, 47), (58, 62, 67), (84, 89, 95), (122, 128, 134)]
VIEW_W, VIEW_H = 150, 130
VIEW_LEFT, VIEW_TOP = -172, -46        # where the picture sits on the 320 by 200 screen


def _along(t, half, rear=(118, 124), muzzle=(22, 40)):
    """A point on the gun's centre line (t from 0 at the rear to 1 at the
    muzzle) pushed half a width to each side. The far end is narrower."""
    x = rear[0] + (muzzle[0] - rear[0]) * t
    y = rear[1] + (muzzle[1] - rear[1]) * t
    dx, dy = muzzle[0] - rear[0], muzzle[1] - rear[1]
    n = math.hypot(dx, dy)
    px_, py_ = -dy / n, dx / n
    k = half * (1 - 0.55 * t)
    return (x + px_ * k, y + py_ * k), (x - px_ * k, y - py_ * k)


def _slab(d, t0, t1, half, top, drop=0, side=None):
    """One length of the gun: its top face, and a side face below if it has depth."""
    (a, b), (c, e) = _along(t0, half), _along(t1, half)
    if drop:
        k0, k1 = drop * (1 - 0.55 * t0), drop * (1 - 0.55 * t1)
        d.polygon((b, e, (e[0], e[1] + k1), (b[0], b[1] + k0)), fill=GUN[side if side is not None else max(0, top - 2)] + (255,))
        d.polygon((a, c, (c[0], c[1] + k1), (a[0], a[1] + k0)), fill=GUN[max(0, top - 1)] + (255,))
    d.polygon((a, b, e, c), fill=GUN[top] + (255,))
    d.line((a, c), fill=GUN[min(5, top + 1)] + (255,))


def weapon_view(kind, frame):
    """Looking down the weapon from behind and to the right, Doom fashion.
    Frames: A at rest, B firing, C lowered to reload, D thrust forward."""
    im, d = canvas(VIEW_W, VIEW_H)
    wood = [(58, 36, 20), (84, 54, 30), (112, 76, 44)]
    if kind == "CXMS":                                      # MSP pistol: slide, sights, hand
        _slab(d, 0.30, 0.74, 13, 3, 22, 1)
        _slab(d, 0.30, 0.36, 5, 5)                          # rear sight
        _slab(d, 0.70, 0.74, 3, 5)
        _slab(d, 0.74, 0.80, 6, 1, 10, 0)                   # muzzle
        d.polygon(((92, 110), (128, 96), (144, 108), (140, 129), (100, 129)), fill=(22, 24, 26, 255))   # glove
        d.polygon(((94, 110), (124, 99), (132, 104), (102, 118)), fill=(44, 47, 50, 255))
    elif kind == "CXSG":                                    # M1897: wood, steel tube, pump
        _slab(d, 0.0, 0.34, 15, 1, 18, 0)
        (a, b), (c, e) = _along(0.0, 15), _along(0.34, 15)
        d.polygon((a, b, e, c), fill=wood[1] + (255,))
        d.line((a, c), fill=wood[2] + (255,))
        _slab(d, 0.34, 0.56, 12, 3, 20, 1)                  # receiver
        _slab(d, 0.56, 1.0, 6, 2, 8, 0)                     # barrel
        _slab(d, 0.60, 0.84, 9, 1, 14, 0)                   # pump
        (a, b), (c, e) = _along(0.60, 9), _along(0.84, 9)
        d.polygon((a, b, e, c), fill=wood[1] + (255,))
        d.line((a, c), fill=wood[2] + (255,))
        _slab(d, 0.97, 1.0, 2, 5)                           # bead
    elif kind == "CXMG":                                    # AN-MG: blocky, top cover, box
        _slab(d, 0.0, 0.26, 16, 1, 22, 0)
        _slab(d, 0.26, 0.62, 19, 2, 30, 0)
        _slab(d, 0.30, 0.58, 12, 4)                         # feed cover
        _slab(d, 0.62, 0.92, 10, 1, 14, 0)                  # barrel jacket
        for t in (0.66, 0.72, 0.78, 0.84):
            _slab(d, t, t + 0.02, 10, 0)
        _slab(d, 0.92, 1.0, 5, 2, 6, 0)
        _slab(d, 0.26, 0.30, 5, 5)
        d.polygon(((60, 92), (84, 82), (92, 112), (66, 122)), fill=(44, 56, 44, 255))    # ammunition box
        d.line((60, 92, 84, 82), fill=(92, 110, 88, 255))
        for i in range(5):                                  # belt up into the cover
            d.rectangle((70 + i * 3, 84 - i * 3, 72 + i * 3, 86 - i * 3), fill=(200, 160, 70, 255))
    else:                                                   # MBR Classic, black furniture
        _slab(d, 0.0, 0.30, 13, 1, 20, 0)                   # stock
        _slab(d, 0.30, 0.60, 13, 2, 24, 0)                  # receiver
        _slab(d, 0.33, 0.57, 7, 4)                          # top rail
        _slab(d, 0.60, 0.86, 10, 1, 16, 0)                  # hand guard
        _slab(d, 0.86, 1.0, 4, 2, 5, 0)                     # barrel
        _slab(d, 0.30, 0.34, 4, 5)                          # rear sight
        _slab(d, 0.84, 0.87, 3, 5)                          # front post
        d.polygon(((70, 96), (84, 90), (90, 116), (78, 122)), fill=GUN[1] + (255,))      # magazine
        d.line((70, 96, 78, 122), fill=GUN[3] + (255,))
        (a, b), (c, e) = _along(0.97, 2), _along(1.22, 0.4)     # the BAK bayonet under the muzzle
        d.polygon((a, b, e, c), fill=(150, 156, 162, 255))
        d.line((a, c), fill=(214, 220, 226, 255))
    if kind != "CXMS":                                      # sleeve and glove at the grip
        d.polygon(((104, 108), (132, 94), (144, 104), (140, 129), (112, 129)), fill=(20, 22, 24, 255))
        d.polygon(((106, 108), (128, 98), (136, 103), (114, 116)), fill=(42, 45, 48, 255))
    im = speckle(im, hash(kind) % 1000, 4)
    out = Image.new("RGBA", (VIEW_W, VIEW_H))
    shift = {"A": (0, 0), "B": (4, 5), "C": (16, 40), "D": (-22, -20)}[frame]
    out.paste(im, shift)
    if frame == "B":
        tip = {"CXMS": 0.82, "CXSG": 1.02, "CXMG": 1.02}.get(kind, 1.02)
        (a, b) = _along(tip, 0)
        fx, fy = int(a[0]) + shift[0], int(a[1]) + shift[1]
        d2 = ImageDraw.Draw(out)
        for r, col in ((15, (255, 150, 40)), (10, (255, 212, 100)), (5, (255, 248, 216))):
            d2.polygon([(fx + math.cos(k * math.pi / 4) * (r if k % 2 == 0 else r * 0.45),
                         fy + math.sin(k * math.pi / 4) * (r if k % 2 == 0 else r * 0.45)) for k in range(8)],
                       fill=col + (255,))
    return out


# ---- HUD pieces ------------------------------------------------------------------

def armour_icon():
    """A small plate for the HUD, the size of the medical icon."""
    im, d = canvas(20, 22)
    d.polygon(((3, 1), (16, 1), (18, 5), (18, 14), (10, 20), (1, 14), (1, 5)), outline=(240, 235, 223, 255))
    d.line((6, 8, 13, 8), fill=(240, 235, 223, 255))
    d.line((6, 12, 13, 12), fill=(240, 235, 223, 255))
    return im


def plate(w, h, cut=8, edge=True):
    """A dark steel panel with one clipped corner."""
    im, d = canvas(w, h)
    shape = ((0, 0), (w - cut - 1, 0), (w - 1, cut), (w - 1, h - 1), (0, h - 1))
    d.polygon(shape, fill=(14, 17, 20, 214))
    d.line((0, 0, w - cut - 1, 0), fill=(92, 102, 110, 255))
    d.line((w - cut - 1, 0, w - 1, cut), fill=(92, 102, 110, 255))
    d.line((0, 0, 0, h - 1), fill=(60, 68, 74, 255))
    d.line((0, h - 1, w - 1, h - 1), fill=(6, 8, 10, 255))
    d.line((w - 1, cut, w - 1, h - 1), fill=(6, 8, 10, 255))
    if edge:
        d.rectangle((4, 4, 6, h - 5), fill=(182, 0, 1, 255))      # the AN's red edge
    return im


def text(words, size, colour=(240, 235, 223), font=FONT):
    """Hard-edged lettering, no smoothing."""
    f = ImageFont.truetype(font, size)
    box = f.getbbox(words)
    im = Image.new("RGBA", (box[2] - box[0] + 2, box[3] - box[1] + 2))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((1 - box[0], 1 - box[1]), words, font=f, fill=colour + (255,))
    return im


def digit(n):
    im = Image.new("RGBA", (12, 20))
    t = text(str(n), 22)
    im.paste(t, ((12 - t.width) // 2, (20 - t.height) // 2), t)
    return im


def med_icon():
    im, d = canvas(22, 22)
    d.polygon(((11, 0), (21, 11), (11, 21), (0, 11)), fill=(30, 44, 30, 255), outline=(150, 210, 140, 255))
    d.polygon(((11, 3), (13, 9), (18, 11), (13, 13), (11, 19), (9, 13), (4, 11), (9, 9)), fill=(196, 240, 186, 255))
    return im


def segment(on, colour=(120, 200, 110)):
    im, d = canvas(9, 16)
    d.polygon(((2, 0), (8, 0), (6, 15), (0, 15)), fill=(colour if on else (34, 40, 40)) + (255,))
    if on:
        d.line((2, 0, 8, 0), fill=tuple(min(255, c + 60) for c in colour) + (255,))
    return im


def weapon_icon(n):
    """Side silhouettes for the HUD: MSP, MBR Classic, M1897, AN-MG."""
    im, d = canvas(84, 26)
    c, hi = (188, 194, 190, 255), (236, 240, 234, 255)
    if n == 0:
        d.rectangle((26, 6, 58, 12), fill=c)
        d.polygon(((30, 12), (40, 12), (37, 25), (28, 25)), fill=c)
        d.line((26, 6, 58, 6), fill=hi)
    elif n == 1:
        d.polygon(((0, 8), (18, 7), (18, 14), (0, 17)), fill=c)
        d.rectangle((18, 6, 52, 13), fill=c)
        d.rectangle((52, 8, 70, 12), fill=c)
        d.rectangle((70, 9, 83, 10), fill=c)
        d.polygon(((34, 13), (42, 13), (45, 25), (38, 25)), fill=c)
        d.polygon(((22, 13), (27, 13), (24, 21), (20, 21)), fill=c)
        d.line((18, 6, 52, 6), fill=hi)
        d.line((74, 12, 83, 12), fill=hi)
    elif n == 2:
        d.polygon(((0, 9), (20, 7), (20, 13), (0, 18)), fill=c)
        d.rectangle((20, 6, 40, 13), fill=c)
        d.rectangle((40, 7, 83, 9), fill=c)
        d.rectangle((40, 11, 76, 13), fill=c)
        d.rectangle((48, 10, 64, 15), fill=c)
        d.line((20, 6, 83, 6), fill=hi)
    elif n == 5:                                        # MGL
        d.polygon(((0, 8), (16, 8), (16, 12), (0, 16)), fill=c)
        d.rectangle((16, 9, 30, 12), fill=c)
        d.rectangle((30, 4, 48, 20), fill=c)
        d.rectangle((48, 8, 80, 13), fill=c)
        d.rectangle((22, 12, 27, 24), fill=c)
        d.rectangle((54, 13, 60, 22), fill=c)
        d.line((30, 4, 48, 4), fill=hi)
    elif n == 6:                                        # Type 2 AMR
        d.polygon(((0, 7), (16, 7), (16, 16), (0, 18)), fill=c)
        d.rectangle((16, 8, 44, 14), fill=c)
        d.rectangle((44, 10, 83, 12), fill=c)
        d.rectangle((24, 3, 44, 7), fill=c)
        d.rectangle((22, 14, 28, 25), fill=c)
        d.rectangle((76, 8, 83, 14), fill=c)
        d.line((24, 3, 44, 3), fill=hi)
    elif n == 7:                                        # PPC
        d.rectangle((6, 6, 60, 15), fill=c)
        d.polygon(((60, 4), (83, 8), (83, 13), (60, 17)), fill=c)
        d.rectangle((18, 15, 24, 25), fill=c)
        d.rectangle((34, 15, 46, 20), fill=c)
        d.rectangle((0, 8, 6, 13), fill=c)
        d.line((6, 6, 60, 6), fill=hi)
    elif n == 4:                                        # launcher
        d.polygon(((0, 5), (8, 8), (8, 16), (0, 19)), fill=c)
        d.rectangle((8, 8, 76, 16), fill=c)
        d.rectangle((76, 6, 83, 18), fill=c)
        d.rectangle((36, 16, 42, 25), fill=c)
        d.rectangle((48, 3, 56, 7), fill=c)
        d.line((8, 8, 76, 8), fill=hi)
    else:
        d.polygon(((0, 7), (14, 7), (14, 15), (0, 13)), fill=c)
        d.rectangle((14, 4, 50, 15), fill=c)
        d.rectangle((50, 7, 74, 12), fill=c)
        d.rectangle((74, 9, 83, 10), fill=c)
        d.rectangle((26, 15, 42, 25), fill=c)
        d.polygon(((18, 15), (23, 15), (21, 23), (16, 23)), fill=c)
        d.line((14, 4, 50, 4), fill=hi)
    return im


def small(kind):
    if kind == "mag":
        im, d = canvas(6, 12)
        d.polygon(((0, 0), (4, 0), (5, 11), (1, 11)), fill=(170, 176, 172, 255))
        d.line((0, 0, 4, 0), fill=(214, 172, 84, 255))
    elif kind == "shell":
        im, d = canvas(5, 12)
        d.rectangle((0, 0, 4, 8), fill=(176, 44, 38, 255))
        d.rectangle((0, 9, 4, 11), fill=(214, 172, 84, 255))
    elif kind == "shell0":
        im, d = canvas(5, 12)
        d.rectangle((0, 0, 4, 11), outline=(154, 154, 148, 255))
    elif kind == "pip":
        im, d = canvas(5, 5)
        d.rectangle((0, 0, 4, 4), fill=(214, 172, 84, 255))
    elif kind == "mark":                                  # objective chevron
        im, d = canvas(14, 14)
        d.polygon(((0, 0), (7, 6), (0, 13), (5, 13), (13, 6), (5, 0)), fill=(255, 235, 175, 255))
    elif kind == "radio":
        im, d = canvas(16, 14)
        for i, h in enumerate((4, 9, 13, 7, 11, 5)):
            d.line((1 + i * 3, 13 - h, 1 + i * 3, 13), fill=(120, 220, 130, 255), width=2)
    else:                                                 # crosshair: four ticks round a gap
        im, d = canvas(18, 18)                            # even canvas: exactly on the screen centre
        ink = (240, 235, 223, 255)
        for box in ((8, 0, 9, 5), (8, 12, 9, 17), (0, 8, 5, 9), (12, 8, 17, 9), (8, 8, 9, 9)):
            d.rectangle(box, fill=ink)
    return im


# ---- screens -----------------------------------------------------------------------

def skyline(d, w, base, seed, tone, count):
    """A row of brutalist slabs and towers along the horizon."""
    rng = np.random.default_rng(seed)
    x = -10
    while x < w:
        bw, bh = int(rng.integers(26, 90)), int(rng.integers(22, 120))
        d.rectangle((x, base - bh, x + bw, base), fill=tone)
        if rng.random() < 0.5:                             # stepped crown
            d.rectangle((x + bw // 4, base - bh - 12, x + bw * 3 // 4, base - bh), fill=tone)
        if rng.random() < 0.3:                             # mast
            d.line((x + bw // 2, base - bh - 40, x + bw // 2, base - bh), fill=tone)
        x += bw + int(rng.integers(-6, 22))


def title_screen(w=640, h=400):
    """Graznovik under attack: drop pods falling on a brutalist skyline."""
    im = night_sky(w, h).convert("RGBA")
    a = np.array(im).astype(int)
    ys, xs = np.mgrid[0:h, 0:w]
    fire = np.exp(-((xs - 380) / 240.0) ** 2) * np.clip((ys - 150) / 190.0, 0, 1) ** 1.6
    a[..., 0] += (fire * 170).astype(int)
    a[..., 1] += (fire * 62).astype(int)
    a[..., :3] = (np.clip(a[..., :3], 0, 255) // 8) * 8
    im = Image.fromarray(a.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    skyline(d, w, 330, 50, (34, 20, 18, 255), 20)          # far city, lit by fire
    rng = np.random.default_rng(51)
    for _ in range(9):                                     # pods coming down, and their trails
        x, y = int(rng.integers(40, 600)), int(rng.integers(60, 250))
        n = int(rng.integers(50, 150))
        for i in range(n):
            v = 255 - i * 200 // n
            d.point((x + i * 0.42, y - i), fill=(v, max(0, v - 60), max(0, v - 150), 255))
        d.rectangle((x - 1, y, x + 1, y + 4), fill=(255, 244, 214, 255))
    skyline(d, w, 356, 52, (10, 8, 9, 255), 14)            # near city, black
    d.rectangle((0, 356, w, h), fill=(6, 5, 6, 255))
    for _ in range(70):                                    # lit windows and fires
        x, y = int(rng.integers(0, w)), int(rng.integers(300, 352))
        if im.getpixel((x, y))[:3] == (10, 8, 9):
            d.point((x, y), fill=(250, 170, 60, 255))
    # the cross: two searchlight beams over the city
    for (x0, x1) in ((200, 440), (440, 200)):
        for k in range(-3, 4):
            d.line((x0 + k, 356, x1 + k * 5, 20), fill=(60, 66, 80, 255) if abs(k) > 1 else (96, 104, 122, 255))
    logo = title_logo()
    im.alpha_composite(logo, ((w - logo.width) // 2, 34))
    return im.convert("RGB")


def title_logo():
    """OPERATION over CRUCIFIX, with the AN's red bar."""
    top = text("O P E R A T I O N", 30, (214, 218, 210))
    main = text("CRUCIFIX", 104, (232, 234, 226))
    w = max(top.width, main.width) + 24
    im = Image.new("RGBA", (w, top.height + main.height + 22))
    d = ImageDraw.Draw(im)
    shadow = Image.new("RGBA", main.size, (0, 0, 0, 255))
    im.paste(shadow, ((w - main.width) // 2 + 3, top.height + 11), main)
    im.alpha_composite(top, ((w - top.width) // 2, 0))
    im.alpha_composite(main, ((w - main.width) // 2, top.height + 8))
    y = top.height + main.height + 14
    d.rectangle((12, y, w - 12, y + 3), fill=(182, 0, 1, 255))
    return im


def menu_item(words):
    return text(words, 34, (222, 226, 218))


def menu_selector():
    im, d = canvas(22, 26)
    d.polygon(((0, 2), (10, 13), (0, 24), (8, 24), (20, 13), (8, 2)), fill=(255, 235, 175, 255))
    return im


def map_sketch(level, scale=1):
    """A plan of a level from its builder, one pixel per grid cell: flat forest,
    trails, and the post's floors and buildings."""
    xs = [c[0] for c in level.cells]
    ys = [c[1] for c in level.cells]
    x0, y1 = min(xs), max(ys)
    im = Image.new("RGBA", (max(xs) - x0 + 1, y1 - min(ys) + 1))
    for (cx, cy), sec in level.cells.items():
        s = level.sectors[sec]
        if s["ftex"] == "CXDIRT" and s["floor"] < 300:
            c = (86, 70, 50)
        elif s["ftex"] in ("CXGRASS", "CXBARK", "CXROCK", "CXDIRT"):
            c = (41, 60, 41)
        elif s["floor"] >= 100:
            c = (150, 156, 150)
        else:
            c = (70, 74, 78)
        im.putpixel((cx - x0, y1 - cy), c + (255,))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST), x0, y1


def briefing(level, heading, lines, route, stops=(0, 4, 7, 10, 14), ring=None):
    """The screen before a map: a plan of the ground with the way through it, a
    heading, three short lines. route is in grid cells."""
    w, h = 640, 400
    im = Image.new("RGBA", (w, h), (8, 10, 12, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 5), fill=(182, 0, 1, 255))
    im.alpha_composite(text(heading, 46), (28, 14))
    for s in (4, 3, 2):                                 # the largest plan that leaves room for the lines
        plan, x0, y1 = map_sketch(level, s)
        if plan.width <= 584 and plan.height <= 200:
            break
    px0, py0 = (w - plan.width) // 2, 68
    d.rectangle((px0 - 4, py0 - 4, px0 + plan.width + 3, py0 + plan.height + 3), outline=(92, 102, 110, 255))
    im.alpha_composite(plan, (px0, py0))
    pts = [(px0 + (x - x0) * s, py0 + (y1 - y) * s) for x, y in route]
    for a, b in zip(pts, pts[1:]):
        d.line((a, b), fill=(255, 235, 175, 255), width=2)
    for i, p in enumerate(pts):
        if i in tuple(stops) + (len(pts) - 1,):
            d.rectangle((p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4), fill=(255, 235, 175, 255) if i else (120, 220, 130, 255))
    if ring:                                            # the objective, circled
        rx, ry = px0 + (ring[0] - x0) * s, py0 + (y1 - ring[1]) * s
        d.ellipse((rx - 30, ry - 30, rx + 30, ry + 30), outline=(255, 235, 175, 255), width=2)
    y = py0 + plan.height + 10
    drawn = [text(line, 24) for line in lines]
    left = 30                                           # under the heading's left edge
    for t in drawn:
        im.alpha_composite(t, (left, y))
        y += 27
    go = text("FIRE TO BEGIN", 22, (120, 220, 130))             # always alone in the bottom right corner
    im.alpha_composite(go, (w - 28 - go.width, h - 16 - go.height))
    return im.convert("RGB")


def complete_card():
    im = plate(420, 68, 14)
    t = text("MISSION COMPLETE", 50)
    im.alpha_composite(t, ((420 - t.width) // 2, (68 - t.height) // 2 - 2))
    return im


def glyphs(size, colour=(240, 235, 223)):
    """The game's lettering as one picture per character: {code point: image}.
    Every picture is the full line height, so the letters sit on one baseline."""
    f = ImageFont.truetype(FONT, size)
    up, down = f.getmetrics()
    out = {}
    for code in range(33, 127):
        ch = chr(code)
        w = max(2, int(f.getlength(ch)) + 1)
        im = Image.new("RGBA", (w, up + down))
        d = ImageDraw.Draw(im)
        d.fontmode = "1"
        d.text((0, 0), ch, font=f, fill=colour + (255,))
        out[code] = im
    return out


def scope(n=800):
    """The AMR's sight picture: black tube, round clear view, fine cross with range ticks."""
    from PIL import Image, ImageDraw, ImageFilter
    ss = 2
    N = n * ss
    c = N // 2
    r = int(N * 0.47)
    mask = Image.new("L", (N, N), 255)
    ImageDraw.Draw(mask).ellipse((c - r, c - r, c + r, c + r), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(N * 0.012))       # soft shadow at the rim
    lines = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(lines)
    thin, thick, gap = ss * 1, ss * 5, int(N * 0.012)
    d.line((c - r, c, c - gap, c), fill=255, width=thin); d.line((c + gap, c, c + r, c), fill=255, width=thin)
    d.line((c, c - r, c, c - gap), fill=255, width=thin); d.line((c, c + gap, c, c + r), fill=255, width=thin)
    post = int(r * 0.45)
    d.line((c - r, c, c - post, c), fill=255, width=thick); d.line((c + post, c, c + r, c), fill=255, width=thick)
    d.line((c, c + post, c, c + r), fill=255, width=thick)
    for i in range(1, 6):                                        # hold-over ticks below centre
        y = c + i * int(r * 0.075)
        w = int(r * (0.05 if i % 2 else 0.03))
        d.line((c - w, y, c + w, y), fill=255, width=thin)
    d.ellipse((c - ss * 2, c - ss * 2, c + ss * 2, c + ss * 2), fill=255)
    alpha = Image.composite(Image.new("L", (N, N), 255), mask, lines)
    im = Image.new("RGBA", (N, N), (0, 0, 0, 255))
    im.putalpha(alpha)
    return im.resize((n, n), Image.LANCZOS)
