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
    L.soft_wall = ("CXCONC", "CXPANL", "CXSERV", "CXTILE")
    PF, T = L.fill, L.thing
    out = dict(wall="CXCONC", side="CXCONC")
    yard = L.sector(ftex="CXCONF", light=150, **out)

    def room(ceil, light=160, floor=0, ftex="CXCONF", wall="CXCONC"):
        return L.sector(floor=floor, ceil=ceil, light=light, ftex=ftex, ctex="CXCONC", wall=wall, side="CXCONC")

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
    PF(room(128, 140, wall="CXSERV"), 1664, 1216, 1984, 1344)                      # corridor east

    # ---- 3. The generator hall -------------------------------------------------
    HIGH = 416
    PF(room(HIGH, 168, wall="CXPANL"), 1984, 704, 3136, 1856)
    gen = L.sector(floor=96, ceil=HIGH, light=190, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    for n, b in enumerate([(2240, 1088, 2432, 1280), (2240, 1440, 2432, 1632), (2624, 1088, 2816, 1280), (2624, 1440, 2816, 1632)]):
        L.machine(*b, 0, (96, 120, 112, 88)[n], HIGH, light=190, duct_to=(b[0] + 64, b[3], b[0] + 128, 1856) if b[1] == 1440 else None)
        cover.append(b)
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
    PF(room(128, 136, wall="CXSERV"), 3168, 1216, 3808, 1344)
    # ---- 5. The cable gallery: a trench of cable runs with two catwalks over it ----
    GAL = 288
    PF(room(GAL, 150, wall="CXSERV"), 3808, 896, 4448, 1664)
    trench = L.sector(floor=-64, ceil=GAL, light=128, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    PF(trench, 3968, 960, 4288, 1600)
    walk = L.sector(floor=0, ceil=GAL, light=160, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    PF(walk, 3968, 1088, 4288, 1152)
    PF(walk, 3968, 1408, 4288, 1472)
    step = L.sector(floor=-32, ceil=GAL, light=140, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    PF(step, 3968, 1248, 4000, 1312)                                # a step down at each end
    PF(step, 4256, 1248, 4288, 1312)
    reel = L.sector(floor=-16, ceil=GAL, light=128, ftex="CXWOOD", ctex="CXCONC", wall="CXCONC", side="CXWOOD")
    for b in [(4064, 992, 4128, 1056), (4160, 1504, 4224, 1568), (4096, 1216, 4160, 1344)]:
        block(reel, *b)                                             # cable reels down in the trench
    block(L.sector(floor=40, ceil=GAL, light=150, ftex="CXWOOD", ctex="CXCONC", wall="CXCONC", side="CXWOOD"), 4320, 1184, 4352, 1376)
    block(L.sector(floor=40, ceil=GAL, light=150, ftex="CXWOOD", ctex="CXCONC", wall="CXCONC", side="CXWOOD"), 3872, 1504, 3936, 1536)

    # ---- 6. The barracks corridor and four bunk rooms -------------------------
    PF(room(128, 140, wall="CXSERV"), 4320, -64, 4448, 896)
    bunks = []
    for y in (96, 480):
        for x1, x2, d1, d2 in ((3936, 4256, 4256, 4320), (4512, 4832, 4448, 4512)):
            PF(room(120, 164, wall="CXTILE"), x1, y, x2, y + 256)
            PF(room(104, 150), d1, y + 96, d2, y + 160)                # doorway
            bunks.append(((x1 + x2) // 2, y + 128))
            cot = L.sector(floor=24, ceil=120, light=164, ftex="CXWOOD", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
            block(cot, x1 + 32, y + 32, x1 + 96, y + 64)
            block(cot, x2 - 96, y + 192, x2 - 32, y + 224)

    # ---- 7. The cooling plant: tanks, two coolant pits and a gantry ------------
    PH = 384
    PF(room(PH, 160, wall="CXPANL"), 3872, -1088, 5024, -64)
    pit = L.sector(floor=-48, ceil=PH, light=200, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    PF(pit, 4064, -448, 4320, -256)
    PF(pit, 4576, -448, 4832, -256)
    tank = L.sector(floor=176, ceil=PH, light=170, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    for n, b in enumerate([(4096, -768, 4256, -608), (4384, -768, 4544, -608), (4672, -768, 4832, -608)]):
        L.machine(*b, 0, (176, 208, 160)[n], PH, duct_to=(b[0] + 64, -960, b[0] + 96, -768))
        cover.append(b)
    gantry = L.sector(floor=128, ceil=PH, light=176, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL")
    PF(gantry, 3872, -1088, 5024, -960)
    for i in range(8):                                              # stairs up to the gantry, along the west wall
        PF(L.sector(floor=16 * (i + 1), ceil=PH, light=160, ftex="CXMETAL", ctex="CXCONC", wall="CXCONC", side="CXMETAL"),
           3872, -704 - 32 * (i + 1), 3968, -704 - 32 * i)
    PF(room(120, 140), 5024, -576, 5088, -448)                      # out, to the lift lobby

    # ---- 8. The lift lobby ------------------------------------------------------
    PF(room(192, 150), 5088, -768, 5536, -256)
    closet = room(128, 120)
    PF(closet, 5216, -224, 5408, -96)
    PF(door(AMBUSH_TAG + 0), 5216, -256, 5408, -224)
    PF(closet, 5216, -928, 5408, -800)
    PF(door(AMBUSH_TAG + 1), 5216, -800, 5408, -768)
    PF(L.sector(floor=0, ceil=160, light=200, ftex="CXMETAL", ctex="CXMETAL", wall="CXMETAL", side="CXMETAL"),
       5536, -576, 5664, -448)                                     # the lift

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
    light(3488, 1280, (255, 120, 80), 240, 80)

    # Cable gallery.
    for kind, x, y, a in [(TROOPER, 4384, 1040, 180), (TROOPER, 4384, 1560, 180), (RAIDER, 4128, 1120, 180),
                          (BREACHER, 4200, 1280, 180), (TROOPER, 4040, 1540, 90), (GUNNER, 4400, 1280, 180),
                          (MARKSMAN, 4128, 1440, 180)]:
        T(kind, x, y, a)
    for x, y in [(3888, 1000), (3888, 1580), (4128, 1280), (4384, 940)]:
        light(x, y, (255, 170, 90), 380, 120)
    for kind, x, y in [(MEDKIT, 3840, 928), (MAG_MBR, 3888, 928), (SHELLS, 4416, 1632), (FRAG, 4130, 1010), (PLATE, 4190, 1580)]:
        T(kind, x, y)

    # Barracks: men come out of the bunk rooms.
    for n, (x, y) in enumerate(bunks):
        T(TROOPER if n % 2 else BREACHER, x - 48, y, 0 if x < 4384 else 180)
        T(RAIDER if n == 3 else TROOPER, x + 48, y + 40, 0 if x < 4384 else 180)
        light(x, y, (255, 225, 180), 260, 90)
        T([MEDKIT, MAG_MBR, PLATE, SHELLS][n], x, y - 96)
    T(TROOPER, 4384, 400, 90)
    T(TROOPER, 4384, 40, 90)
    light(4384, 420, (255, 120, 80), 240, 80)

    # Cooling plant.
    for kind, x, y, a in [(GUNNER, 4448, -1024, 90), (MARKSMAN, 4900, -1024, 135), (TROOPER, 4176, -540, 90),
                          (TROOPER, 4464, -540, 90), (TROOPER, 4752, -540, 90), (BREACHER, 4440, -200, 90),
                          (BREACHER, 4900, -300, 135), (RAIDER, 3960, -300, 45), (RAIDER, 4920, -800, 135)]:
        T(kind, x, y, a)
    for x, y in [(4192, -352), (4704, -352)]:
        light(x, y, (90, 230, 255), 520, 40)                        # the coolant glows
    for x, y in [(4448, -900), (4000, -160), (4900, -160)]:
        light(x, y, (200, 215, 255), 480, 220)
    for kind, x, y in [(MEDKIT, 4980, -110), (MAG_MBR, 4930, -110), (DRUM, 3920, -1040), (MEDKIT, 4990, -1040),
                       (PLATE, 3920, -110), (SHELLS, 4448, -110), (FLASH, 4448, -480)]:
        T(kind, x, y)

    # Lift lobby.
    T(GUNNER, 5440, -512, 180)
    light(5312, -512, (255, 230, 200), 460, 120)
    T(MARK, 5152, -512, args=(MARK_AMBUSH + 0,))
    T(MARK, 5248, -512, args=(MARK_AMBUSH + 1,))
    for kind, x in [(BREACHER, 5264), (RAIDER, 5312), (BREACHER, 5360)]:
        T(kind, x, -160, 270, tid=AMBUSH_TID + 0)
    for kind, x in [(TROOPER, 5264), (BREACHER, 5312), (TROOPER, 5360)]:
        T(kind, x, -864, 90, tid=AMBUSH_TID + 1)
    for kind, x, y in [(MEDKIT, 5120, -736), (MEDKIT, 5120, -288), (MAG_MBR, 5168, -736), (SHELLS, 5168, -288)]:
        T(kind, x, y)
    T(MARK, 5600, -512, args=(MARK_LIFT,))
    light(5600, -512, (255, 255, 255), 200, 100)

    L.dress()
    for t in L.things:
        d = L.sectors[L.sector_at(t[1], t[2])] if L.sector_at(t[1], t[2]) is not None else None
        assert d is not None and not d["tag"], ("thing in a wall or a door", t)
    return L


def main(out=ROOT / "game" / "maps" / "E1M2.wad"):
    return build().write(out, "E1M2", START)


if __name__ == "__main__":
    print(main())
