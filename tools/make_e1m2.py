"""Episode 1, map 2: The Relay. First playable draft.

PROPOSAL by Claude under the owner's clearance (2026-12-28) and the nine-map
outline (docs/CAMPAIGN.md). The marine and two squadmates break into the
jammer relay station: a guarded yard, an entry hall, the generator hall with a
mezzanine, the control room that opens the blast door, and the lift to the dish.
"""
from pathlib import Path

from levelkit import Level
from make_e1m1 import (MARK, COVER, TROOPER, GUNNER, MARINE, RAIDER, BREACHER, MARKSMAN, CRATE, LAMP, CONSOLE,
                       PLATE, MEDKIT, MAG_MSP, MAG_MBR, SHELLS, DRUM, FRAG, FLASH, SMOKE, LIGHT)

ROOT = Path(__file__).resolve().parent.parent
START = (192, 1280)
YARD = 11                           # thing id of the yard guard
DOOR_IN, DOOR_BLAST = 901, 902      # sector tags the mission script lowers
MARK_LIFT = 5
MARK_AMBUSH, AMBUSH_TID, AMBUSH_TAG = 60, 40, 910


def build():
    L = Level()
    PF, T = L.fill, L.thing
    out = dict(wall="CXCONC", side="CXCONC")
    yard = L.sector(ftex="CXCONF", light=150, **out)

    def room(ceil, light=160, floor=0, ftex="CXCONF"):
        return L.sector(floor=floor, ceil=ceil, light=light, ftex=ftex, ctex="CXCONC", **out)

    def door(tag, ceil=128):
        return L.sector(floor=ceil, ceil=ceil, light=150, ftex="CXMETAL", ctex="CXMETAL", wall="CXCONC",
                        side="CXMETAL", tag=tag)

    cover = []

    def block(sec, x1, y1, x2, y2):
        PF(sec, x1, y1, x2, y2)
        cover.append((x1, y1, x2, y2))

    # ---- 1. The yard -----------------------------------------------------------
    PF(yard, 64, 640, 1024, 1920)
    box = L.sector(floor=40, ftex="CXWOOD", light=150, wall="CXCONC", side="CXWOOD")
    for b in [(384, 1184, 416, 1376), (544, 896, 672, 928), (544, 1632, 672, 1664), (736, 1216, 768, 1344)]:
        block(box, *b)
    block(L.sector(floor=72, ftex="CXMETAL", light=150, wall="CXCONC", side="CXMETAL"), 800, 1504, 992, 1600)   # truck
    tall = L.sector(floor=104, ftex="CXMETAL", light=150, wall="CXCONC", side="CXMETAL")
    block(tall, 256, 1120, 320, 1440)                               # container screening the start from the yard
    block(tall, 480, 1216, 512, 1344)
    PF(door(DOOR_IN), 1024, 1216, 1056, 1344)

    # ---- 2. Entry hall and guard room -----------------------------------------
    hall = room(160, 156)
    PF(hall, 1056, 960, 1664, 1600)
    block(L.sector(floor=40, ceil=160, light=156, ftex="CXWOOD", ctex="CXCONC", wall="CXCONC", side="CXWOOD"),
          1280, 1184, 1312, 1376)
    PF(room(104, 150), 1216, 1600, 1280, 1632)                      # doorway
    PF(room(128, 172), 1056, 1632, 1440, 1984)                      # guard room
    PF(room(128, 140), 1664, 1216, 1984, 1344)                      # corridor east

    # ---- 3. The generator hall -------------------------------------------------
    HIGH = 416
    PF(room(HIGH, 168), 1984, 704, 3136, 1856)
    gen = L.sector(floor=96, ceil=HIGH, light=190, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    for b in [(2240, 1088, 2432, 1280), (2240, 1440, 2432, 1632), (2624, 1088, 2816, 1280), (2624, 1440, 2816, 1632)]:
        block(gen, *b)
    for i in range(10):                                             # stairs up the south wall
        PF(L.sector(floor=16 * (i + 1), ceil=HIGH, light=168, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC",
                    side="CXMETAL"), 2048 + 32 * i, 704, 2080 + 32 * i, 832)
    mezz = L.sector(floor=160, ceil=HIGH, light=176, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    PF(mezz, 2368, 704, 3136, 832)
    # Control room off the mezzanine's east end.
    PF(room(264, 180, floor=160), 3136, 736, 3168, 800)
    PF(room(320, 190, floor=160), 3168, 704, 3616, 1088)
    PF(door(DOOR_BLAST), 3136, 1216, 3168, 1344)

    # ---- 4. To the lift -------------------------------------------------------
    PF(room(128, 136), 3168, 1216, 3808, 1344)
    PF(room(192, 150), 3808, 1024, 4256, 1536)                      # lift lobby
    closet = room(128, 120)
    PF(closet, 3936, 1568, 4128, 1696)
    PF(door(AMBUSH_TAG + 0), 3936, 1536, 4128, 1568)
    PF(closet, 3936, 864, 4128, 992)
    PF(door(AMBUSH_TAG + 1), 3936, 992, 4128, 1024)
    PF(L.sector(floor=0, ceil=160, light=200, ftex="CXMETAL", ctex="CXMETAL", wall="CXMETAL", side="CXMETAL"),
       4256, 1216, 4384, 1344)                                     # the lift

    # ---- Things ---------------------------------------------------------------
    for x1, y1, x2, y2 in cover:
        if x2 - x1 <= y2 - y1:
            T(COVER, x1 - 24, (y1 + y2) // 2)
            T(COVER, x2 + 24, (y1 + y2) // 2)
        else:
            T(COVER, (x1 + x2) // 2, y1 - 24)
            T(COVER, (x1 + x2) // 2, y2 + 24)

    def light(x, y, colour, reach, height=96):
        T(LIGHT, x, y, height=height, args=colour + (reach,))

    T(MARINE, 160, 1184, 0)
    T(MARINE, 160, 1376, 0)
    # The yard guards are not watching the gate: the marine picks the moment.
    for n, (kind, x, y, a) in enumerate([(TROOPER, 640, 1040, 90), (TROOPER, 704, 1504, 0), (TROOPER, 900, 1280, 0),
                                         (RAIDER, 832, 896, 90), (TROOPER, 928, 1728, 270)]):
        T(kind, x, y, a, tid=YARD)
    T(PLATE, 128, 1232)
    T(PLATE, 128, 1328)
    T(LAMP, 960, 1152)
    light(960, 1152, (255, 210, 140), 420, 100)
    T(LAMP, 960, 1408)
    light(960, 1408, (255, 210, 140), 420, 100)
    light(300, 1280, (120, 150, 220), 380)
    for kind, x, y in [(MEDKIT, 320, 1500), (MAG_MBR, 352, 1056)]:
        T(kind, x, y)

    for kind, x, y in [(TROOPER, 1408, 1088), (TROOPER, 1504, 1472), (BREACHER, 1568, 1280)]:
        T(kind, x, y, 180)
    light(1360, 1280, (255, 230, 200), 420)
    T(RAIDER, 1248, 1824, 270)
    for n, kind in enumerate([20023, 20017, 20017]):                # Type 2 AMR and two magazines
        T(kind, 1104 + 48 * n, 1700)
    for n, kind in enumerate([MEDKIT, PLATE, MAG_MBR, MAG_MBR, SHELLS, FRAG]):
        T(kind, 1104 + 48 * n, 1936)
    light(1248, 1808, (200, 255, 200), 300, 80)
    light(1824, 1280, (255, 120, 80), 220, 80)

    for kind, x, y, a in [(TROOPER, 2528, 1360, 180), (TROOPER, 2912, 1008, 180), (TROOPER, 2912, 1712, 180),
                          (TROOPER, 2144, 1712, 270), (BREACHER, 2528, 976, 180), (BREACHER, 2960, 1392, 180),
                          (GUNNER, 2912, 768, 135), (MARKSMAN, 2592, 768, 135)]:
        T(kind, x, y, a)
    for x, y in [(2336, 1360), (2720, 1360), (2528, 1700), (2528, 880)]:
        light(x, y, (140, 190, 255), 460, 200)
    for kind, x, y in [(MEDKIT, 2016, 1820), (MAG_MBR, 2064, 1820), (SHELLS, 3090, 1820), (MEDKIT, 3090, 1760),
                       (DRUM, 3072, 768), (FLASH, 2032, 880)]:
        T(kind, x, y)

    for kind, x, y in [(RAIDER, 3392, 896), (RAIDER, 3488, 1008)]:
        T(kind, x, y, 180)
    T(CONSOLE, 3568, 896)
    light(3520, 896, (120, 255, 160), 320, 60)
    for kind, x, y in [(MEDKIT, 3216, 1040), (PLATE, 3264, 1040), (MAG_MBR, 3312, 1040), (FRAG, 3360, 1040)]:
        T(kind, x, y)

    T(TROOPER, 3520, 1280, 180)
    T(GUNNER, 4160, 1280, 180)
    light(3488, 1280, (255, 120, 80), 240, 80)
    light(4032, 1280, (255, 230, 200), 460, 120)
    T(MARK, 3872, 1280, args=(MARK_AMBUSH + 0,))
    T(MARK, 3968, 1280, args=(MARK_AMBUSH + 1,))
    for kind, x in [(BREACHER, 3984), (RAIDER, 4032), (BREACHER, 4080)]:
        T(kind, x, 1632, 270, tid=AMBUSH_TID + 0)
    for kind, x in [(TROOPER, 3984), (BREACHER, 4032), (TROOPER, 4080)]:
        T(kind, x, 928, 90, tid=AMBUSH_TID + 1)
    for kind, x, y in [(MEDKIT, 3840, 1056), (MEDKIT, 3840, 1504), (MAG_MBR, 3888, 1056), (SHELLS, 3888, 1504)]:
        T(kind, x, y)
    T(MARK, 4320, 1280, args=(MARK_LIFT,))
    light(4320, 1280, (255, 255, 255), 200, 100)

    for t in L.things:
        d = L.sectors[L.sector_at(t[1], t[2])] if L.sector_at(t[1], t[2]) is not None else None
        assert d is not None and not d["tag"], ("thing in a wall or a door", t)
    return L


def main(out=ROOT / "game" / "maps" / "E1M2.wad"):
    return build().write(out, "E1M2", START)


if __name__ == "__main__":
    print(main())
