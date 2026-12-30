"""Episode 1, map 3: The Dish. First playable draft.

PROPOSAL by Claude under the owner's clearance (2026-12-28), the nine-map
outline (docs/CAMPAIGN.md) and Syxx's staging notes. The lift comes out on the
relay's roof at night. Take the launcher from the shelter, fight through the
pipe run while the stairwells empty, set three charges under the dish, kill
the Merczateer heavy that comes out of the bunker, and reach the pad before
the charges go.
"""
from pathlib import Path

from levelkit import Level
from make_e1m1 import (MARK, COVER, TROOPER, GUNNER, MARINE, RAIDER, BREACHER, MARKSMAN, LAMP, ANTENNA,
                       PLATE, MEDKIT, MAG_MSP, MAG_MBR, SHELLS, DRUM, FRAG, FLASH, SMOKE, LIGHT)

ROOT = Path(__file__).resolve().parent.parent
START = (-1824, 1280)
HMAW, ROCKET, HEAVY, CHARGE = 20021, 20015, 20105, 20230
ROOF, DISH, BOSS, ESCORT = 11, 12, 30, 31       # thing ids
DOOR_BUNKER, GATE_PAD = 903, 904                # sector tags the mission script lowers
MARK_PAD, MARK_DISH, MARK_BOWL, MARK_WAVE = 5, 6, 7, 20
MARK_AMBUSH, AMBUSH_TID, AMBUSH_TAG = 60, 40, 910
UP = 64                                         # the dish platform stands this far above the roof


def build():
    L = Level()
    L.soft_wall = ("CXCONC", "CXPANL", "CXSERV", "CXTILE")
    PF, T = L.fill, L.thing
    out = dict(wall="CXCONC", side="CXCONC")
    outdoor = set()

    def open_air(**kw):
        sec = L.sector(**{**out, **kw})
        outdoor.add(sec)
        return sec

    def room(ceil, light=150, floor=0, ftex="CXCONF", wall="CXCONC"):
        return L.sector(floor=floor, ceil=ceil, light=light, ftex=ftex, ctex="CXCONC", wall=wall, side="CXCONC")

    def door(tag, floor, ceil):
        return L.sector(floor=ceil, ceil=ceil, light=150, ftex="CXMETAL", ctex="CXMETAL", wall="CXCONC",
                        side="CXMETAL", tag=tag)

    cover = []

    def block(sec, x1, y1, x2, y2):
        PF(sec, x1, y1, x2, y2)
        cover.append((x1, y1, x2, y2))

    # ---- 0. The service level under the roof: lift, motor room, switch hall, stairs up ----
    LOW = -192
    PF(L.sector(floor=LOW, ceil=LOW + 160, light=200, ftex="CXMETAL", ctex="CXMETAL", wall="CXMETAL", side="CXMETAL"),
       -1888, 1216, -1760, 1344)                                    # the lift
    PF(room(0, 150, floor=LOW, wall="CXPANL"), -1760, 960, -1184, 1600)            # motor room
    winch = L.sector(floor=LOW + 96, ceil=0, light=170, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    for n, b in enumerate([(-1568, 1056, -1440, 1184), (-1568, 1376, -1440, 1504), (-1344, 1216, -1280, 1344),
                           (-1696, 1152, -1632, 1408)]):            # the last one screens the lift door
        L.machine(*b, LOW, (88, 104, 72, 96)[n], 0, duct_to=[(b[0], 960, b[0] + 64, b[1]), (b[0], b[3], b[0] + 64, 1600), None, None][n])
        cover.append(b)
    PF(room(LOW + 128, 130, floor=LOW, wall="CXSERV"), -1184, 1216, -928, 1344)    # corridor
    HALL = 96
    PF(room(HALL, 156, floor=LOW, wall="CXPANL"), -928, 832, -288, 1728)           # switch hall
    cab = L.sector(floor=LOW + 104, ceil=HALL, light=176, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    for b in [(-800, 960, -736, 1152), (-800, 1408, -736, 1600), (-608, 1056, -544, 1120), (-608, 1440, -544, 1504),
              (-480, 960, -416, 1152), (-480, 1408, -416, 1600)]:
        L.machine(*b, LOW, 72 + 16 * ((b[0] // 64 + b[1] // 64) % 3), HALL,
                  duct_to=(b[0], 832, b[2], b[1]) if b[1] == 960 else None)        # switchgear, some ducted to the wall
        cover.append(b)
    bal = L.sector(floor=LOW + 112, ceil=HALL, light=170, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    PF(bal, -928, 1632, -288, 1728)                                 # a gallery along the north wall
    for i in range(7):
        PF(L.sector(floor=LOW + 16 * (i + 1), ceil=HALL, light=156, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL"),
           -928, 1408 + 32 * i, -864, 1440 + 32 * i)                # steps up to it, along the west wall
    for i in range(12):                                             # the stair up to the roof door
        PF(L.sector(floor=LOW + 16 * (i + 1), ceil=160, light=150, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL"),
           -288 + 32 * i, 1216, -256 + 32 * i, 1344)

    # ---- 1. Lift head and the west roof --------------------------------------
    PF(room(160, 170, ftex="CXMETAL"), 96, 1216, 256, 1344)
    roof = open_air(ftex="CXROOF", light=132)
    PF(roof, 256, 704, 2560, 1856)
    vent = open_air(floor=48, ftex="CXMETAL", light=132, side="CXMETAL")
    low = open_air(floor=40, ftex="CXCONC", light=132)
    plant = open_air(floor=112, ftex="CXMETAL", light=132, side="CXMETAL")
    for b in [(512, 960, 608, 1056), (512, 1504, 608, 1600), (1152, 832, 1280, 896), (1152, 1664, 1280, 1728)]:
        block(vent, *b)
    block(low, 896, 1216, 928, 1344)
    block(plant, 384, 1152, 448, 1408)                              # plant housing screening the lift door
    block(vent, 320, 896, 448, 960)
    block(vent, 320, 1600, 448, 1664)
    block(plant, 1344, 1184, 1472, 1376)
    # The shelter with the launcher, open to the roof.
    PF(room(136, 176), 768, 1856, 1088, 2112)

    # ---- 2. The pipe run and the two stairwells ------------------------------
    pipe = open_air(floor=40, ftex="CXMETAL", light=132, side="CXMETAL")
    for b in [(1664, 960, 2240, 992), (1856, 1536, 2496, 1568), (2304, 1152, 2336, 1408)]:
        block(pipe, *b)
    block(open_air(floor=160, ftex="CXMETAL", light=132, side="CXMETAL"), 1920, 1184, 2112, 1376)     # tank
    PF(door(AMBUSH_TAG + 0, 0, 128), 1792, 1856, 1984, 1888)
    PF(room(128, 120), 1792, 1888, 1984, 2048)
    PF(door(AMBUSH_TAG + 1, 0, 128), 2144, 672, 2336, 704)
    PF(room(128, 120), 2144, 512, 2336, 672)

    # ---- 3. The dish platform -------------------------------------------------
    for i in range(4):
        PF(open_air(floor=16 * (i + 1), ftex="CXMETAL", light=136, side="CXMETAL"), 2560 + 32 * i, 704, 2592 + 32 * i, 1856)
    deck = open_air(floor=UP, ftex="CXCONF", light=140)
    PF(deck, 2688, 704, 3968, 1856)
    under = open_air(floor=UP, ftex="CXCONF", light=112, slabs=[(UP + 256, UP + 288)], slab_tex="CXMETAL", slab_light=150)
    PF(under, 3008, 960, 3648, 1600)                                # the bowl overhead
    PF(open_air(floor=UP + 256, ftex="CXCONC", light=140), 3200, 1152, 3456, 1408)        # pedestal
    wall = open_air(floor=UP + 40, ftex="CXCONC", light=140)
    for b in [(2880, 1024, 2912, 1216), (2880, 1344, 2912, 1536), (3744, 1024, 3776, 1216), (3744, 1344, 3776, 1536)]:
        block(wall, *b)
    crate = open_air(floor=UP + 40, ftex="CXWOOD", light=140, side="CXWOOD")
    for b in [(3008, 768, 3136, 832), (3520, 1728, 3648, 1792), (3008, 1728, 3104, 1792)]:
        block(crate, *b)
    # The bunker the heavy waits in.
    PF(door(DOOR_BUNKER, UP, UP + 128), 3264, 1856, 3392, 1888)
    PF(room(UP + 128, 130, floor=UP), 3264, 1888, 3392, 1920)
    PF(room(UP + 160, 130, floor=UP), 3136, 1920, 3520, 2176)

    # ---- 4. The pad -----------------------------------------------------------
    gate = L.sector(floor=UP + 96, light=140, ftex="CXMETAL", wall="CXCONC", side="CXMETAL", tag=GATE_PAD)
    outdoor.add(gate)
    PF(gate, 3968, 1216, 4000, 1344)
    PF(open_air(floor=UP, ftex="CXMETAL", light=150), 4000, 1056, 4480, 1504)

    # ---- The roof edge: a parapet with open sky behind it --------------------
    ring, post = {}, {}
    for (cx, cy), sec in list(L.cells.items()):
        if sec not in outdoor or sec == gate:
            continue
        for k in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if k not in L.cells:
                base = min(L.sectors[sec]["floor"], UP) if L.sectors[sec]["floor"] > 16 * 4 else L.sectors[sec]["floor"]
                if base not in ring:
                    ring[base] = L.sector(floor=base + 48, ceil=base + 56, light=120, ftex="CXCONC", **out)
                L.cells[k] = ring[base]
    edge = set(ring.values())
    for (cx, cy), sec in list(L.cells.items()):                     # a pier wherever the parapet meets a building
        if sec not in edge:
            continue
        tall = [L.sectors[n]["ceil"] for n in (L.cells.get(k) for k in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)))
                if n is not None and n not in edge and n not in outdoor]
        if tall:
            h = max(tall)
            if h not in post:
                post[h] = L.sector(floor=h, ceil=h, light=120, ftex="CXCONC", **out)
            L.cells[cx, cy] = post[h]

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

    T(MARINE, -1700, 1200, 0)
    T(MARINE, -1700, 1360, 0)
    T(PLATE, -1730, 1250)
    T(PLATE, -1730, 1310)
    light(-1824, 1280, (255, 255, 255), 200, 100)
    # The motor room crew are at their work, backs to the lift.
    for kind, x, y, a in [(TROOPER, -1400, 1010, 0), (TROOPER, -1400, 1560, 0), (BREACHER, -1240, 1280, 0),
                          (RAIDER, -1400, 1280, 0)]:
        T(kind, x, y, a)
    for x, y in [(-1500, 1100), (-1500, 1460)]:
        light(x, y, (255, 190, 110), 420, 110)
    T(TROOPER, -1000, 1280, 180)
    for kind, x, y, a in [(TROOPER, -700, 1280, 180), (TROOPER, -520, 900, 180), (BREACHER, -640, 1560, 225),
                          (RAIDER, -380, 1280, 180), (GUNNER, -400, 1680, 225), (MARKSMAN, -700, 1680, 225),
                          (TROOPER, -350, 900, 135)]:
        T(kind, x, y, a)
    for x, y in [(-768, 1280), (-448, 1280), (-608, 900), (-608, 1680)]:
        light(x, y, (150, 200, 255), 460, 140)
    for kind, x, y in [(MEDKIT, -1220, 1000), (MAG_MBR, -1220, 1050), (SHELLS, -1220, 1560), (MEDKIT, -330, 870),
                       (MAG_MBR, -380, 870), (FRAG, -900, 870), (DRUM, -330, 1690), (PLATE, -900, 1690), (MEDKIT, 60, 1280)]:
        T(kind, x, y)
    T(PLATE, 128, 1240)
    T(PLATE, 128, 1320)
    light(176, 1280, (255, 255, 255), 220, 100)
    # The roof watch faces outward over the parapets, not at the lift.
    for kind, x, y, a in [(TROOPER, 760, 1008, 90), (TROOPER, 760, 1552, 270), (RAIDER, 1000, 1280, 0),
                          (TROOPER, 1216, 960, 90), (TROOPER, 1216, 1600, 270), (BREACHER, 928, 1760, 270),
                          (MARKSMAN, 1408, 1280, 0)]:
        T(kind, x, y, a, tid=ROOF)
    for x, y in [(640, 1280), (1100, 1280), (1500, 800), (1500, 1760)]:
        T(LAMP, x, y)
        light(x, y, (255, 210, 140), 400, 100)
    T(ANTENNA, 400, 760)
    T(ANTENNA, 400, 1800)
    # the shelter
    T(HMAW, 928, 2000)
    for n, kind in enumerate([20022, 20016, 20016, 20016]):         # MGL and 28 mm rounds
        T(kind, 832 + 48 * n, 1952)
    for n in range(4):
        T(ROCKET, 832 + 48 * n, 2064)
    for kind, x in [(MEDKIT, 800), (PLATE, 848), (MAG_MBR, 1008), (MAG_MBR, 1056), (FRAG, 960)]:
        T(kind, x, 1936)
    light(928, 1984, (200, 255, 200), 320, 90)

    for kind, x, y, a in [(TROOPER, 1760, 1100, 180), (TROOPER, 2000, 1640, 180), (RAIDER, 2200, 880, 180),
                          (BREACHER, 2380, 1280, 180), (GUNNER, 2480, 1700, 180), (TROOPER, 2440, 820, 180)]:
        T(kind, x, y, a)
    for x, y in [(1800, 1280), (2240, 1280), (2440, 1000)]:
        light(x, y, (140, 190, 255), 440, 160)
    T(MARK, 1700, 1280, args=(MARK_AMBUSH + 0,))
    T(MARK, 2100, 1100, args=(MARK_AMBUSH + 1,))
    for n, kind in enumerate([TROOPER, BREACHER, RAIDER]):
        T(kind, 1824 + 64 * n, 1984, 270, tid=AMBUSH_TID + 0)
        T(MARK, 1824 + 64 * n, 1936, args=(MARK_WAVE + n,))
    for n, kind in enumerate([RAIDER, TROOPER, BREACHER]):
        T(kind, 2176 + 64 * n, 576, 90, tid=AMBUSH_TID + 1)
        T(MARK, 2176 + 64 * n, 624, args=(MARK_WAVE + 3 + n,))
    for kind, x, y in [(MEDKIT, 1700, 760), (MAG_MBR, 1740, 760), (SHELLS, 1780, 760), (MEDKIT, 2500, 1800),
                       (PLATE, 2460, 1800), (20024, 2420, 1800), (20018, 2380, 1800), (20018, 2380, 1760), (ROCKET, 2140, 1420), (ROCKET, 2180, 1420), (DRUM, 2500, 760),
                       (FLASH, 1700, 1800), (SMOKE, 1740, 1800)]:
        T(kind, x, y)

    T(MARK, 2800, 1280, args=(MARK_DISH,))
    T(MARK, 3328, 1280, args=(MARK_BOWL,))
    for kind, x, y, a in [(TROOPER, 2960, 1120, 180), (TROOPER, 2960, 1440, 180), (RAIDER, 3100, 900, 180),
                          (BREACHER, 3100, 1660, 180), (GUNNER, 3700, 1280, 180), (TROOPER, 3820, 1120, 180),
                          (TROOPER, 3820, 1440, 180), (MARKSMAN, 3600, 800, 200)]:
        T(kind, x, y, a, tid=DISH)
    T(CHARGE, 3168, 1280, 180)
    T(CHARGE, 3328, 1120, 270)
    T(CHARGE, 3328, 1440, 90)
    for x, y in [(3100, 1280), (3328, 1040), (3328, 1520), (3560, 1280)]:
        light(x, y, (255, 120, 80), 300, UP + 80)
    for x, y in [(2760, 760), (2760, 1800), (3900, 760), (3900, 1800)]:
        T(LAMP, x, y)
        light(x, y, (255, 210, 140), 420, UP + 100)
    for kind, x, y in [(ROCKET, 2740, 1700), (ROCKET, 2780, 1700), (ROCKET, 2820, 1700), (ROCKET, 2860, 1700),
                       (MEDKIT, 2740, 860), (MEDKIT, 2780, 860), (PLATE, 2820, 860), (PLATE, 2860, 860),
                       (MAG_MBR, 2740, 1760), (MAG_MBR, 2780, 1760), (DRUM, 3900, 1700), (MEDKIT, 3900, 880),
                       (SHELLS, 3860, 880), (FRAG, 3860, 1700)]:
        T(kind, x, y)
    T(HEAVY, 3328, 2048, 270, tid=BOSS)
    T(TROOPER, 3200, 2080, 270, tid=ESCORT)
    T(TROOPER, 3456, 2080, 270, tid=ESCORT)
    light(3328, 2040, (255, 60, 40), 300, UP + 100)

    T(MARK, 4288, 1280, args=(MARK_PAD,))
    for x, y in [(4032, 1088), (4448, 1088), (4032, 1472), (4448, 1472)]:
        light(x, y, (120, 255, 160), 200, UP + 24)
    light(4240, 1280, (255, 255, 255), 360, UP + 120)

    L.dress()
    for t in L.things:
        n = L.sector_at(t[1], t[2])
        assert n is not None and L.sectors[n]["tag"] not in (DOOR_BUNKER, GATE_PAD, AMBUSH_TAG, AMBUSH_TAG + 1) and n not in edge and n not in post.values(), \
            ("thing in a wall, a door or the parapet", t)
    return L


def main(out=ROOT / "game" / "maps" / "E1M3.wad"):
    return build().write(out, "E1M3", START)


if __name__ == "__main__":
    print(main())
