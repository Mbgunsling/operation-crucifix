"""Write the test rooms as UDMF maps: game/maps/TEST01.wad (movement and
weapons) and TEST02.wad (soldiers).

The engine builds the map's nodes itself when it loads a UDMF map without them.
"""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CEILING = 512
ROOM = (0, 0, 2048, 1536)
# name, x1, y1, x2, y2, floor height
STATIONS = [
    ("step", 256, 256, 512, 512, 24),
    ("ledge", 640, 256, 896, 512, 56),
    ("platform", 1024, 256, 1280, 512, 100),
    ("trench", 256, 768, 656, 1280, -64),
    ("pillar", 1024, 896, 1088, 1152, 192),
]
START = (128, 640)
# editor number (see DoomEdNums in game/mapinfo.txt), x, y
THINGS = [
    (20002, 300, 460),                                           # use-key test switch
    (20001, 700, 600), (20001, 1250, 690), (20001, 1900, 640),   # targets
    (20010, 220, 700), (20011, 260, 700), (20011, 300, 700),     # magazines
    (20012, 340, 700), (20012, 380, 700), (20014, 420, 700),     # shells
    (20020, 480, 700), (20013, 520, 700), (20013, 560, 700),     # AN-MG and drums
    (20030, 220, 580), (20031, 260, 580), (20032, 300, 580),     # grenades
    (20033, 340, 580), (20034, 380, 580), (20035, 420, 580),
    (20036, 460, 580), (20037, 500, 580),
    (20022, 220, 640), (20016, 260, 640), (20016, 290, 640),     # MGL and 28 mm rounds
    (20023, 340, 640), (20017, 390, 640), (20017, 420, 640),     # Type 2 AMR and magazines
    (20024, 470, 640), (20018, 520, 640), (20018, 550, 640),     # PPC and cells
]


# The soldier test room. Low crates (40 high) are cover; the tall wall in the
# middle hides the two sides from each other.
SOLDIER_CRATES = [
    (380, 520, 420, 680), (380, 880, 420, 1040),                      # by the start
    (700, 200, 740, 360), (700, 1180, 740, 1340), (640, 700, 680, 860),   # mid field
    (1150, 140, 1190, 300), (1150, 1240, 1190, 1400),                 # the flanks
    (1400, 300, 1440, 460), (1400, 700, 1440, 860), (1400, 1100, 1440, 1260),
    (1700, 480, 1740, 640), (1700, 920, 1740, 1080),
]
SOLDIER_STATIONS = [("crate", *c, 40) for c in SOLDIER_CRATES] + [
    ("wall", 960, 560, 1024, 980, 160),
]
SOLDIER_START = (128, 768)
# A cover point on each side of every crate; a soldier only uses the side the
# marine cannot see.
SOLDIER_COVER = [
    (20100, x, (y1 + y2) // 2) for x1, y1, x2, y2 in SOLDIER_CRATES for x in (x1 - 24, x2 + 24)
]
# Soldiers face east, away from the start, so the fight begins when the player
# chooses. A fourth number is the thing's facing angle.
SOLDIER_THINGS = SOLDIER_COVER + [
    (20106, 1560, 380, 0), (20106, 1560, 780, 0), (20106, 1560, 1180, 0),  # riflemen
    (20106, 1880, 780, 0), (20106, 1880, 500, 0), (20106, 1880, 1060, 0),
    (20040, 200, 700), (20040, 200, 840),                            # medical kits
    (20011, 240, 700), (20011, 240, 740), (20011, 240, 780),         # rifle magazines
    (20012, 240, 820), (20012, 240, 860), (20014, 280, 700),         # shells
    (20030, 280, 760), (20030, 280, 800), (20032, 280, 840), (20033, 280, 880),
]


def rect_clockwise(x1, y1, x2, y2):
    """Clockwise with y up, so each line's front (right) side faces inward."""
    return [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]


def textmap(stations=STATIONS, start=START, things=THINGS):
    verts, lines, sides, sectors = [], [], [], []

    def sector(floor, floor_texture):
        sectors.append((floor, floor_texture))
        return len(sectors) - 1

    def side(sec, two_sided):
        sides.append((sec, two_sided))
        return len(sides) - 1

    def loop(points, front, back):
        base = len(verts)
        verts.extend(points)
        n = len(points)
        for i in range(n):
            two = back is not None
            lines.append(
                (base + i, base + (i + 1) % n, side(front, two), side(back, two) if two else None)
            )

    room = sector(0, "CXFLOOR")
    loop(rect_clockwise(*ROOM), room, None)
    for _name, x1, y1, x2, y2, height in stations:
        loop(rect_clockwise(x1, y1, x2, y2), sector(height, "CXLEDGE"), room)

    out = ['namespace = "zdoom";']
    for x, y in verts:
        out.append(f"vertex {{ x = {x}.0; y = {y}.0; }}")
    for v1, v2, front, back in lines:
        tail = "blocking = true;" if back is None else f"sideback = {back}; twosided = true;"
        out.append(f"linedef {{ v1 = {v1}; v2 = {v2}; sidefront = {front}; {tail} }}")
    for sec, two in sides:
        tex = (
            'texturetop = "CXLEDGE"; texturebottom = "CXLEDGE";'
            if two
            else 'texturemiddle = "CXWALL";'
        )
        out.append(f"sidedef {{ sector = {sec}; {tex} }}")
    for floor, floor_texture in sectors:
        out.append(
            f"sector {{ heightfloor = {floor}; heightceiling = {CEILING}; "
            f'texturefloor = "{floor_texture}"; textureceiling = "CXCEIL"; lightlevel = 192; }}'
        )
    skills = " ".join(f"skill{i} = true;" for i in range(1, 6))
    out.append(
        f"thing {{ x = {start[0]}.0; y = {start[1]}.0; angle = 0; type = 1; "
        f"{skills} single = true; coop = true; dm = true; class1 = true; }}"
    )
    for number, x, y, *facing in things:
        angle = facing[0] if facing else 180
        out.append(
            f"thing {{ x = {x}.0; y = {y}.0; angle = {angle}; type = {number}; "
            f"{skills} single = true; coop = true; dm = true; class1 = true; }}"
        )
    return "\n".join(out) + "\n"


def wad(lumps):
    data, table, pos = b"", b"", 12
    for name, body in lumps:
        table += struct.pack("<ii8s", pos, len(body), name.encode("ascii"))
        data += body
        pos += len(body)
    return b"PWAD" + struct.pack("<ii", len(lumps), 12 + len(data)) + data + table


def main(out=ROOT / "game" / "maps" / "TEST01.wad"):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(
        wad([("TEST01", b""), ("TEXTMAP", textmap().encode("ascii")), ("ENDMAP", b"")])
    )
    soldiers = textmap(SOLDIER_STATIONS, SOLDIER_START, SOLDIER_THINGS)
    (out.parent / "TEST02.wad").write_bytes(
        wad([("TEST02", b""), ("TEXTMAP", soldiers.encode("ascii")), ("ENDMAP", b"")])
    )
    return out


if __name__ == "__main__":
    print(main())
