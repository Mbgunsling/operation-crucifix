"""Generate the palette, colour map and placeholder textures. Nothing here comes from Doom."""
import math
import struct
import zlib
from pathlib import Path

import art

ROOT = Path(__file__).resolve().parent.parent

def palette():
    """216 colours in a 6x6x6 cube, then 40 greys."""
    cols = [(r * 51, g * 51, b * 51) for r in range(6) for g in range(6) for b in range(6)]
    cols += [(round(i * 255 / 39),) * 3 for i in range(40)]
    return cols


def nearest(pal, c):
    return min(range(256), key=lambda i: sum((pal[i][k] - c[k]) ** 2 for k in range(3)))


def playpal(pal):
    """The engine expects 14 palettes; the same one is repeated."""
    return bytes(v for c in pal for v in c) * 14


def colormap(pal):
    """32 light levels, one inverted grey map, one black map."""
    out = bytearray()
    for level in range(32):
        f = (32 - level) / 32
        out += bytes(nearest(pal, tuple(int(v * f) for v in c)) for c in pal)
    out += bytes(
        nearest(pal, (255 - (c[0] * 299 + c[1] * 587 + c[2] * 114) // 1000,) * 3) for c in pal
    )
    out += bytes([nearest(pal, (0, 0, 0))] * 256)
    return bytes(out)


def png(width, height, pixel):
    """A plain RGB PNG. pixel(x, y) returns (r, g, b)."""
    raw = b"".join(
        b"\x00" + bytes(v for x in range(width) for v in pixel(x, y)) for y in range(height)
    )

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


def grid(base, line):
    return lambda x, y: line if x % 32 == 0 or y % 32 == 0 else base


def arrow(x, y):
    """The menu selector: a light triangle pointing right on black."""
    return (216, 216, 216) if abs(y - 7.5) <= (15 - x) / 2 else (0, 0, 0)


def thrust(seconds, low, high, seed):
    """A booster burst as 16-bit mono WAV data: filtered noise that fades out."""
    import io
    import random
    import wave

    rate = 22050
    rng = random.Random(seed)
    count = int(rate * seconds)
    frames = bytearray()
    level = 0.0
    for i in range(count):
        t = i / count
        smooth = low + (high - low) * t
        level += (rng.uniform(-1, 1) - level) * smooth
        fade = min(1.0, i / (rate * 0.01)) * (1 - t) ** 2
        frames += struct.pack("<h", int(max(-1, min(1, level * 3 * fade)) * 30000))
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return out.getvalue()


def sprite(width, height, pixel, left, top):
    """An RGBA PNG with the engine's offset chunk. pixel(x, y) returns (r, g, b, a)."""
    raw = b"".join(
        b"\x00" + bytes(v for x in range(width) for v in pixel(x, y)) for y in range(height)
    )

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"grAb", struct.pack(">ii", left, top))
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )


# name, seconds, low, high, seed (see thrust)
SOUNDS = [
    ("cxmsp", 0.18, 0.7, 0.2, 11), ("cxmspq", 0.12, 0.15, 0.05, 12),
    ("cxmbr", 0.20, 0.8, 0.15, 13), ("cxshotgn", 0.35, 0.6, 0.05, 14),
    ("cxmg", 0.16, 0.9, 0.2, 15), ("cxwrist", 0.30, 0.7, 0.08, 16),
    ("cxempty", 0.04, 0.9, 0.9, 17), ("cxreload", 0.25, 0.3, 0.5, 18),
    ("cxshell", 0.08, 0.6, 0.6, 19), ("cxstab", 0.12, 0.2, 0.4, 20),
    ("cxboom", 0.90, 0.3, 0.02, 21), ("cxflash", 0.30, 0.95, 0.6, 22),
    ("cxhiss", 1.50, 0.4, 0.4, 23), ("cxpickup", 0.08, 0.5, 0.9, 24),
    ("cxbounce", 0.06, 0.5, 0.3, 25), ("cxthrow", 0.15, 0.1, 0.3, 26),
    ("cxenfire", 0.18, 0.6, 0.25, 31), ("cxcall", 0.14, 0.25, 0.8, 32),
    ("cxradio", 0.10, 0.05, 0.95, 33), ("cxbreak", 0.25, 0.5, 0.2, 34),
]


def write_fonts(game):
    for name, size in (("cxsmall", 20), ("cxbig", 26)):
        out = game / "fonts" / name
        out.mkdir(parents=True, exist_ok=True)
        for code, im in art.glyphs(size).items():
            (out / f"{code:04X}.png").write_bytes(art.plain(im))
        (out / "font.inf").write_text(f"SpaceWidth {size // 3}\nKerning 0\n")


WEAPON_RENDERS = {"CXMS": "msp", "CXMB": "mbr", "CXSG": "sg", "CXMG": "mg", "CXMW": "maw", "CXGL": "mgl", "CXAM": "amr", "CXPP": "ppc"}


def armory_weapon(kind, frame):
    """A first-person weapon frame from the armory renders (tools/blender/weapons.py),
    centred on the screen, front sight just under the crosshair. A at rest, B firing,
    C lowered, D strike, E and F recoil, G H K I the reload (K: the hand with the
    magazine, box or shell), J the pump gun's stroke.
    A frame with no render of its own falls back to the rest frame."""
    from PIL import Image
    name = WEAPON_RENDERS[kind]
    folder = ROOT / "renders" / "weapons"
    letter = frame if frame != "C" and (folder / f"{name}_{frame}.png").exists() else "A"
    mask = lambda im: im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    rest = mask(Image.open(folder / f"{name}_A.png").convert("RGBA"))
    src = Image.open(folder / f"{name}_{letter}.png").convert("RGBA")
    box = mask(src)
    half = max(320 - box[0], box[2] - 320)
    src = src.crop((320 - half, box[1], 320 + half, 400))
    im = src.resize((max(2, int(src.width * 0.8)), int(src.height * 0.8)), Image.LANCZOS)
    alpha = im.getchannel("A").point(lambda v: 255 if v > 110 else 0)
    gamma = {"CXMS": 0.62, "CXMG": 0.62, "CXMB": 0.7, "CXSG": 0.85, "CXMW": 0.7, "CXGL": 0.88, "CXAM": 0.85, "CXPP": 0.95}[kind]
    rgb = im.convert("RGB").point(lambda v: int(255 * (v / 255) ** gamma))
    try:
        rgb = rgb.quantize(64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")
    except ValueError:                                  # the fast method refuses some frames: use the default one
        rgb = rgb.quantize(64, dither=Image.Dither.NONE).convert("RGB")
    im = Image.merge("RGBA", (*rgb.split(), alpha))
    drop = {"C": 44, "D": -16 if letter == "A" else 0}.get(frame, 0)
    top = 80 + drop - int((rest[1] - box[1]) * 0.8)
    return im, -(160 - im.width // 2), -top


def write_art(game):
    import figures
    import make_e1m1

    tex, spr, gfx = game / "textures", game / "sprites", game / "graphics"
    for d in (tex, spr, gfx):
        d.mkdir(parents=True, exist_ok=True)
    for old in list(spr.glob("*.png")) + list(tex.glob("*.png")) + list(gfx.glob("*.png")):
        old.unlink()
    for name, draw in art.SURFACES.items():
        (tex / f"{name}.png").write_bytes(art.plain(draw()))

    (tex / "F_SKY1.png").write_bytes(art.plain(art.night_sky().crop((0, 0, 64, 64))))     # the sky marker flat

    def put(name, drawn):
        im, left, top = drawn
        (spr / f"{name}.png").write_bytes(art.grab(im, left, top))

    # soldiers: frames A stand, B crouch, C fire, D hit in eight rotations; E down
    for sprite_name, look in (("CXTP", "trooper"), ("CXRD", "raider"), ("CXBR", "breacher"), ("CXMK", "marksman"),
                              ("CXGN", "gunner"), ("CXMA", "marine"),
                              ("CXPA", "pathfinder"), ("CXHH", "hellhawk")):
        for frame, views in figures.character(look).items():
            for rotation, im in views.items():
                put(f"{sprite_name}{frame}{rotation}", (im, im.width // 2, im.height - 4))
    for kind in WEAPON_RENDERS:
        for frame in "ABCDEFGHIJK":
            put(f"{kind}{frame}0", armory_weapon(kind, frame))
    for frame in "ABC":
        put(f"CXTG{frame}0", art.target(frame))
    for letter in "ABCDEFGHIJKLMNOP":
        put(f"CXPK{letter}0", art.pickup(letter))
    for frame in "ABC":
        put(f"CXDC{frame}0", art.charge(frame))
    put("CXRKA0", art.blob(18, (255, 170, 80), 255, 7, (255, 250, 220)))
    put("CXPBA0", art.blob(28, (60, 220, 240), 255, 11, (235, 255, 255)))
    for n in range(8):
        put(f"CXGR{'ABCDEFGH'[n]}0", art.grenade(n))
        big = art.grenade(n)[0]
        (gfx / f"CXGI{n}.png").write_bytes(art.plain(big.resize((big.width * 2, big.height * 2), 0)))
    put("CXTRA0", art.tree())
    put("CXBUA0", art.bush())
    put("CXFEA0", art.fern())
    put("CXSTA0", art.stump())
    put("CXDTA0", art.dead_tree())
    put("CXBOA0", art.boulder())
    put("CXDPA0", art.drop_pod())
    put("CXCRA0", art.crate())
    put("CXCRB0", art.crate(True))
    put("CXLMA0", art.lamp())
    put("CXCNA0", art.console())
    put("CXCNB0", art.console(True))
    put("CXANA0", art.antenna())
    put("CXBLA0", art.blob(8, (120, 18, 18), 255, 60))
    put("CXPFA0", art.blob(8, (255, 200, 90), 255, 61, (255, 250, 220)))
    put("CXEXA0", art.blob(96, (210, 90, 26), 255, 62, (255, 236, 160)))
    put("CXSMA0", art.blob(96, (130, 132, 136), 160, 63))
    put("CXFLA0", art.blob(12, (255, 240, 220), 255, 64, (255, 255, 255)))
    put("CXRPA0", art.blob(4, (190, 190, 200), 255, 65))
    put("CXCSA0", art.blob(5, (214, 170, 70), 255, 69, (255, 236, 170)))
    put("CXCHA0", art.blob(96, (220, 220, 160), 110, 66))
    put("CXPLA0", art.blob(40, (40, 190, 240), 210, 67, (220, 255, 255)))
    foam = art.blob(48, (226, 216, 186), 255, 68)[0]
    put("CXFMA0", (foam, 24, 44))

    # heads-up display
    pieces = {
        "CXCROSS": art.small("cross"), "CXSCOPE": art.scope(), "CXHPL": art.plate(204, 40), "CXHPR": art.plate(248, 66),
        "CXHOB": art.plate(250, 30, 6, edge=False), "CXMED": art.med_icon(), "CXSEG1": art.segment(True),
        "CXSEG2": art.segment(True, (220, 70, 50)), "CXSEG3": art.segment(True, (150, 170, 186)),
        "CXARM": art.armour_icon(), "CXSEG0": art.segment(False),
        "CXMAG": art.small("mag"), "CXSH1": art.small("shell"), "CXSH0": art.small("shell0"),
        "CXMARK": art.small("mark"), "CXRAD": art.small("radio"), "CXDONE": art.complete_card(),
        "CXARROW": art.menu_selector().resize((11, 13), 0),
    }
    for n in range(10):
        pieces[f"CXD{n}"] = art.digit(n)
    for n in range(8):
        pieces[f"CXWI{n}"] = art.weapon_icon(n)
    for name, im in pieces.items():
        (gfx / f"{name}.png").write_bytes(art.plain(im))
    for side in ("T", "B", "L", "R", "TL", "TR", "BL", "BR"):        # screen border pieces
        (gfx / f"BRDR_{side}.png").write_bytes(art.plain(art.roofing(64).crop((0, 0, 8, 8))))
    (gfx / "TITLEPIC.png").write_bytes(art.plain(art.title_screen()))
    level = make_e1m1.build()
    route = [(14, 14), (34, 26), (30, 44), (14, 52), (22, 60), (40, 56), (52, 70), (70, 78), (86, 78), (86, 56),
             (96, 40), (112, 44), (120, 44), (126, 62), (140, 86), (173, 86), (225, 86)]      # grid cells
    (gfx / "CXBRF1.png").write_bytes(art.plain(art.briefing(
        level, "THE LANDING",
        ["LINK UP WITH YOUR TEAM", "FIND WHAT IS JAMMING THE FLEET", "HOLD FOR EXTRACTION"], route)))
    import make_e1m2
    (gfx / "CXBRF2.png").write_bytes(art.plain(art.briefing(
        make_e1m2.build(), "THE RELAY",
        ["CLEAR THE YARD", "OPEN THE BLAST DOOR FROM THE CONTROL ROOM", "TAKE THE LIFT TO THE DISH"],
        [(6, 40), (33, 40), (62, 40), (64, 24), (86, 24), (104, 24), (110, 40), (135, 40)])))
    import make_e1m3
    (gfx / "CXBRF3.png").write_bytes(art.plain(art.briefing(
        make_e1m3.build(), "THE DISH",
        ["TAKE THE LAUNCHER", "SET THREE CHARGES UNDER THE DISH", "REACH THE PAD BEFORE IT BLOWS"],
        [(6, 40), (20, 44), (29, 60), (40, 44), (52, 40), (70, 40), (86, 40), (98, 40), (112, 40), (134, 40)], stops=(0, 2, 7), ring=(104, 40))))


def main(game=ROOT / "game"):
    pal = palette()
    game.mkdir(parents=True, exist_ok=True)
    (game / "playpal.lmp").write_bytes(playpal(pal))
    (game / "colormap.lmp").write_bytes(colormap(pal))
    (game / "sounds").mkdir(parents=True, exist_ok=True)
    (game / "sounds" / "cxboost.wav").write_bytes(thrust(0.35, 0.5, 0.08, 1))
    (game / "sounds" / "cxdash.wav").write_bytes(thrust(0.25, 0.15, 0.6, 2))
    for name, seconds, low, high, seed in SOUNDS:
        (game / "sounds" / f"{name}.wav").write_bytes(thrust(seconds, low, high, seed))
    write_art(game)
    write_fonts(game)


if __name__ == "__main__":
    main()
