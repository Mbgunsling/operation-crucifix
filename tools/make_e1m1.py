"""Map one: E1M1 "The Landing".

A big forest grown by rule, then the listening post. The forest is clearings
joined by wandering trails with loops and dead-end caches: landing, link-up,
picquet camp, gully, road checkpoint, each of the last three a fight that
lowers a log barrier when won. Thickets beside the trails hide ambush parties
that break out as the marine passes. Fallen logs, mounds, boulders, brush.
"""
import math
import random
from pathlib import Path

import levelkit
from levelkit import Level

ROOT = Path(__file__).resolve().parent.parent

# Editor numbers, see DoomEdNums in game/mapinfo.txt.
MARK, COVER, TROOPER, GUNNER, MARINE = 20200, 20100, 20106, 20104, 20150
RAIDER, BREACHER, MARKSMAN = 20101, 20102, 20103
TREE, POD, CRATE, LAMP, CONSOLE, ANTENNA = 20210, 20211, 20212, 20213, 20214, 20215
BUSH, FERN, STUMP, DEADTREE, BOULDER, TREEBIG = 20216, 20217, 20218, 20219, 20220, 20221
PLATE = 20041
MEDKIT, MAG_MSP, MAG_MBR, SHELLS, DRUM, SHELL410, ANMG = 20040, 20010, 20011, 20012, 20013, 20014, 20020
FRAG, FLASH, SMOKE = 20030, 20032, 20033
LIGHT = 9800

# Thing ids the mission script counts.
CAMP, GULLY, CHECKPOINT, POST = 11, 12, 13, 20
# Sector tags of the three barriers the mission script lowers.
GATE1, GATE2, GATE3 = 901, 902, 903
# The listening post sits this far from where it was first drawn.
OX, OY = 2304, 1152
# Mark numbers the mission script looks for.
MARK_LINKUP, MARK_GATE, MARK_ROOF = 1, 3, 9
MARK_WAVE_FIRST, MARK_WAVE_LAST = 50, 55
# Ambush n: trail mark, soldiers' thing id and the thicket's sector tag (see cx_mission.zs).
MARK_AMBUSH, AMBUSH_TID, AMBUSH_TAG = 60, 40, 910
G = 32      # one grid cell

START = (576, 576)


TERRAIN_BLOCK = 8    # size of one ground square (two triangles), in 32-unit cells
HILL_SCALE = 1.0
ROLL = 1.0          # strength of the gentle roll between the hills
TREES = 800          # most trees, stumps and boulders to scatter
FERNS = 1500        # most low brush to scatter
CUT_CORNERS = True
BEND = 56            # how far, in map units, the forest is bent off the grid (0 = square)


def build():
    L = Level()
    L.soft_wall = "CXTREES" if CUT_CORNERS else None
    C = L.cells
    rng = random.Random(11)
    woods = dict(wall="CXTREES")
    grass = L.sector(ftex="CXGRASS", side="CXDIRT", light=170, **woods)
    grasses = [grass, grass, grass]      # one floor: the shading comes from the slopes, not from square patches
    dirt = L.sector(ftex="CXDIRT", side="CXDIRT", light=182, **woods)
    mounds = [L.sector(floor=h, ftex="CXGRASS", side="CXDIRT", light=178, **woods) for h in (8, 16)]
    hollow = L.sector(floor=-16, ftex="CXDIRT", side="CXDIRT", light=150, **woods)
    rock = lambda h: L.sector(floor=h, ftex="CXROCK", side="CXROCK", light=178, **woods)
    low_rock, high_rock = rock(40), rock(104)
    log = L.sector(floor=32, ftex="CXBARK", side="CXBARK", light=172, **woods)
    twig = L.sector(floor=16, ftex="CXBARK", side="CXBARK", light=172, **woods)
    GREEN = set(grasses) | set(mounds)
    cover = []          # blocks soldiers can crouch behind: x1, y1, x2, y2
    centre = []         # trail centreline, in cells
    quiet = []          # unmarked secret paths: kept clear of trees, no trodden line
    clearings = []      # cx, cy, r in cells
    barriers = {}       # tag -> sector

    def noise(x, y):
        return random.Random(int(x) * 7349 + int(y) * 1031 + 5).random()

    def disc(cx, cy, r, sec=None, rough=0.3, only=None, fresh=False):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            for y in range(int(cy - r) - 1, int(cy + r) + 2):
                if math.hypot(x + 0.5 - cx, y + 0.5 - cy) > r * (1 - rough * noise(x, y)):
                    continue
                if (only is not None and C.get((x, y)) not in only) or (fresh and (x, y) in C):
                    continue
                C[x, y] = sec if sec is not None else grasses[int(noise(x // 5, y // 5 + 99) * 3)]

    WIDER = 1.35        # the whole forest opened out (owner, 2026-12-29)

    def trail(points, r=7.5, wobble=3.0, mark=True):
        r *= WIDER
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            far = math.hypot(x2 - x1, y2 - y1)
            px, py = -(y2 - y1) / far, (x2 - x1) / far
            n = max(2, int(far * 2))
            for i in range(n + 1):
                t = i / n
                w = math.sin(t * math.pi) * wobble * math.sin(t * far / 5.0)
                x, y = x1 + (x2 - x1) * t + px * w, y1 + (y2 - y1) * t + py * w
                disc(x, y, r + noise(x, y + 500) * 1.5)
                (centre if mark else quiet).append((x, y))

    def clearing(cx, cy, r):
        r *= 1.2
        disc(cx, cy, r, rough=0.2)
        clearings.append((cx, cy, r))

    def low(sec, x1, y1, x2, y2):
        L.fill(sec, x1, y1, x2, y2)
        cover.append((x1, y1, x2, y2))

    def lowc(sec, cx, cy, w, h):
        low(sec, cx * G, cy * G, (cx + w) * G, (cy + h) * G)

    def logs_around(cx, cy, r, n, turn=0.0):
        for k in range(n):
            a = turn + k * 2 * math.pi / n
            d = r * (0.38 + 0.3 * (k % 2))
            x, y = int(cx + math.cos(a) * d), int(cy + math.sin(a) * d)
            lowc(log, x, y, *((1, 4) if abs(math.cos(a)) > abs(math.sin(a)) else (4, 1)))

    def bar(tag, x1, y1, x2, y2):
        sec = L.sector(floor=640, ftex="CXBARK", side="CXBARK", light=172, tag=tag, **woods)
        barriers[tag] = sec
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                if (x, y) in C:
                    C[x, y] = sec

    def PF(sec, x1, y1, x2, y2):
        L.fill(sec, x1 + OX, y1 + OY, x2 + OX, y2 + OY)

    def plow(sec, x1, y1, x2, y2):
        low(sec, x1 + OX, y1 + OY, x2 + OX, y2 + OY)

    T = L.thing

    def TC(number, cx, cy, angle=0, **kw):          # a thing at a cell position
        T(number, int(cx * G) + 5, int(cy * G) + 5, angle, **kw)      # off the grid lines

    def PT(number, x, y, angle=0, **kw):
        T(number, x + OX, y + OY, angle, **kw)

    # ---- The forest floor ----------------------------------------------------
    LAND, LINK, CAMP_AT, GULLY_AT, ROAD_AT = (14, 14), (22, 60), (70, 78), (96, 40), (140, 86)
    clearing(*LAND, 9)
    clearing(*LINK, 10)
    clearing(*CAMP_AT, 14)
    clearing(*GULLY_AT, 14)
    clearing(*ROAD_AT, 15)
    trail([LAND, (34, 26), (30, 44), (14, 52), LINK])                       # the track north
    trail([(34, 26), (52, 14)], r=6)                                          # spur: a cache
    clearing(54, 13, 6)
    trail([LINK, (40, 56), (52, 70), CAMP_AT])                               # main way to the camp
    trail([LINK, (26, 86), (44, 100), (62, 98), CAMP_AT], r=6.5)             # the long way round, to its flank
    trail([CAMP_AT, (86, 78), (86, 56), GULLY_AT])                           # south-east to the gully
    trail([GULLY_AT, (112, 44), (120, 44)])
    trail([(120, 44), (126, 62), ROAD_AT])                                   # direct to the checkpoint
    trail([(120, 44), (126, 24), (150, 28), (156, 58), ROAD_AT], r=6.5)      # the high loop, onto its rear
    trail([(150, 28), (160, 13)], r=6)                                        # spur: a cache
    clearing(161, 12, 6)
    trail([ROAD_AT, (169, 86)], wobble=0)                                    # the road to the gate
    # Side alleys, cut-throughs and dead ends.
    trail([(14, 52), (7, 68), (13, 84), (26, 86)], r=3.5)                    # west of the link-up
    trail([(52, 70), (57, 85), (62, 98)], r=3.5)                             # joins the two ways to the camp
    trail([(44, 100), (40, 110)], r=3.5)                                      # dead end
    clearing(40, 111, 4.5)
    trail([(86, 56), (78, 47), (84, 35)], r=3.5)                             # round the gully's west side
    trail([(126, 62), (139, 53), (156, 58)], r=3.5)                          # across the high loop
    trail([(150, 28), (139, 15)], r=3.5)                                      # dead end
    clearing(138, 14, 4.5)
    # Secret paths: narrow, untrodden, their mouths lost in the brush.
    trail([(54, 13), (66, 22), (67, 35)], r=2.3, wobble=1.5, mark=False)
    clearing(67, 37, 4)
    trail([(126, 24), (119, 13)], r=2.3, wobble=1.5, mark=False)
    clearing(118, 11, 4)
    trail([(156, 58), (165, 68), (159, 79)], r=2.3, wobble=1.5, mark=False)   # a back way into the checkpoint
    trail([(7, 68), (5, 96), (20, 104)], r=2.3, wobble=1.5, mark=False)
    clearing(21, 105, 4)
    for _ in range(0):                                                       # (square mounds and hollows: gone, the ground itself rolls)
        x, y = rng.randrange(4, 168), rng.randrange(4, 112)
        if C.get((x, y)) not in grasses:
            continue
        r = rng.uniform(2, 4.5)
        if rng.random() < 0.2:
            disc(x, y, r, hollow, only=set(grasses))
        else:
            disc(x, y, r, mounds[0], only=set(grasses))
            disc(x, y, r - 1.6, mounds[1], only={mounds[0]})
    for i in range(40, len(centre) - 40, 46):                                # trunks fallen across the trail
        (x, y), (x2, y2) = centre[i], centre[i + 3]
        across = abs(x2 - x) > abs(y2 - y)
        for k in range(-3, 4):
            cell = (int(x), int(y) + k) if across else (int(x) + k, int(y))
            if C.get(cell) in GREEN | {dirt}:
                C[cell] = twig

    # ---- Landing -------------------------------------------------------------
    L.fill(hollow, 320, 320, 480, 480)                                       # the pod's crater
    lowc(low_rock, 19, 17, 3, 1)
    # ---- Picquet camp ----------------------------------------------------------
    logs_around(*CAMP_AT, 14, 7, 0.4)
    L.fill(high_rock, 78 * G, 86 * G, 82 * G, 90 * G)
    L.fill(L.sector(floor=72, ftex="CXROOF", side="CXWOOD", light=172, **woods), 64 * G, 82 * G, 69 * G, 86 * G)   # tent
    # ---- Gully -----------------------------------------------------------------
    gully = L.sector(floor=-96, ftex="CXDIRT", side="CXDIRT", light=150, **woods)
    L.fill(gully, 94 * G, 30 * G, 99 * G, 51 * G)         # too wide to step over, narrow enough for the double jump
    for i, h in enumerate((-80, -64, -48, -32, -16)):        # steps out at the south end
        L.fill(L.sector(floor=h, ftex="CXDIRT", side="CXDIRT", light=160, **woods), 94 * G, (29 - i) * G, 99 * G, (30 - i) * G)
    for x, y, w, h in [(88, 34, 1, 4), (90, 44, 1, 4), (86, 40, 4, 1), (101, 33, 1, 4), (103, 42, 1, 4), (105, 37, 4, 1)]:
        lowc(log, x, y, w, h)
    L.fill(high_rock, 104 * G, 46 * G, 108 * G, 50 * G)   # the marksman's rock
    # ---- Road checkpoint ---------------------------------------------------------
    logs_around(*ROAD_AT, 15, 8, 0.2)
    L.fill(L.sector(floor=72, ftex="CXMETAL", side="CXMETAL", light=178, **woods), 142 * G, 90 * G, 148 * G, 93 * G)   # truck
    L.fill(L.sector(floor=128, ftex="CXWOOD", side="CXWOOD", light=178, **woods), 147 * G, 76 * G, 151 * G, 80 * G)    # watch platform
    # ---- The three barriers --------------------------------------------------------
    bar(GATE1, 76, 65, 96, 67)
    bar(GATE2, 110, 20, 112, 64)
    # ---- Ambush thickets -------------------------------------------------------------
    ambushes = [    # trail point, which way the thicket lies, who waits in it
        ((30, 44), (1, 0), [TROOPER, TROOPER]),
        ((40, 56), (0, -1), [TROOPER, BREACHER]),
        ((52, 70), (0.7, -0.7), [RAIDER, TROOPER, TROOPER]),
        ((44, 100), (0, 1), [BREACHER, BREACHER]),
        ((86, 60), (1, 0), [TROOPER, TROOPER, BREACHER]),
        ((126, 62), (-1, 0), [RAIDER, RAIDER]),
        ((126, 24), (0, -1), [BREACHER, TROOPER]),
        ((156, 58), (-1, 0), [TROOPER, TROOPER, RAIDER]),
        ((158, 86), (0, 1), [BREACHER, BREACHER, TROOPER]),
        ((120, 44), (0.7, 0.7), [TROOPER, RAIDER]),
    ]
    for n, ((px, py), (dx, dy), who) in enumerate(ambushes):
        qx, qy = px + dx * 15, py + dy * 15
        pocket = L.sector(ftex="CXGRASS", side="CXDIRT", light=150, **woods)
        thick = L.sector(floor=640, ftex="CXGRASS", side="CXTREES", light=172, tag=AMBUSH_TAG + n, **woods)
        disc(qx, qy, 4.2, pocket, rough=0.1, fresh=True)
        for step in range(40):                          # a thicket from the pocket back to the trail
            t = step * 0.5
            x, y = qx - dx * t, qy - dy * t
            hit = False
            for k in (-1.2, 0, 1.2):
                cell = (int(x - dy * k), int(y + dx * k))
                if cell not in C:
                    C[cell] = thick
                elif C[cell] not in (pocket, thick):
                    hit = True
            if hit and t > 4.2:
                break
        TC(MARK, px, py, args=(MARK_AMBUSH + n,))
        face = int(math.degrees(math.atan2(-dy, -dx))) % 360
        for k, number in enumerate(who):
            TC(number, qx + (k - 1) * 2.0 * -dy, qy + (k - 1) * 2.0 * dx, face, tid=AMBUSH_TID + n)
        TC(MEDKIT if n % 2 == 0 else MAG_MBR, qx + dx * 2.4, qy + dy * 2.4)

    # ---- Rolling ground: gentle hills and dips as real slopes. The ground is cut
    # into 64-unit tiles and each tile's floor is a tilted plane taken from one
    # smooth height field, so there are no steps.
    HILLS = [(30, 44, 70), (14, 84, 56), (58, 98, 76), (70, 78, 40), (66, 24, 64), (86, 62, 54),
             (120, 44, 50), (142, 28, 60), (134, 54, 56), (128, 76, 28), (40, 110, 60), (120, 12, 72)]

    def ground(x, y):                                   # x, y in grid cells; height in map units
        h = ROLL * (14 * math.sin(x / 11.0 + 1) * math.cos(y / 13.0) + 11 * math.sin((x + y) / 18.0))
        h += sum(top * math.exp(-((x - hx) ** 2 + (y - hy) ** 2) / 420.0) for hx, hy, top in HILLS)
        fade = min(1.0, max(0.0, (160 - x) / 30.0))     # level ground before the post
        return h * fade * fade * (3 - 2 * fade) * HILL_SCALE

    # The ground is one continuous mesh: heights are taken on a grid of
    # TERRAIN_BLOCK cells, every grid square is cut corner to corner into two
    # triangles, and each triangle is one flat tilted piece through its three
    # corner heights. Neighbouring pieces share their edge heights exactly, so
    # there are no steps between them and the engine has no seams to draw.
    # (The browser engine pays for every piece and every seam; see docs/WEB.md.)
    N = TERRAIN_BLOCK
    span = N * levelkit.CELL
    node = {}

    def height(i, j):
        if (i, j) not in node:
            node[i, j] = ground(i * N, j * N)
        return node[i, j]

    def eligible(cell):
        d = L.sectors[C[cell]]
        return cell[0] < 160 and not d["tag"] and d["floor"] < 300

    # The whole forest is bent off the 32-unit grid. Every corner of the ground mesh is
    # pushed up to BEND units in a random direction and everything inside a triangle
    # follows it, so no wall, log or rock keeps a north-south or east-west line.
    # Inside one triangle the bend is a plain skew, so the ground pieces still meet exactly.
    # It fades to nothing before the listening post, which stays square.
    def push(i, j):
        if not BEND:
            return 0.0, 0.0
        r = random.Random(i * 9176 + j * 131 + 77)
        a, m = r.uniform(0, 2 * math.pi), r.uniform(0.35, 1.0) * BEND
        fade = min(1.0, max(0.0, (150 - i * N) / 12.0)) * (0 if i <= 0 or j <= 0 else 1)
        return math.cos(a) * m * fade, math.sin(a) * m * fade

    def bend(x, y):
        u, v = x / span, y / span
        bx, by = math.floor(u), math.floor(v)
        u, v = u - bx, v - by
        if u + v <= 1:
            w = ((1 - u - v), u, v)
            ns = ((bx, by), (bx + 1, by), (bx, by + 1))
        else:
            w = ((u + v - 1), 1 - v, 1 - u)
            ns = ((bx + 1, by + 1), (bx + 1, by), (bx, by + 1))
        dx = sum(k * push(*n)[0] for k, n in zip(w, ns))
        dy = sum(k * push(*n)[1] for k, n in zip(w, ns))
        return x + dx, y + dy

    L.warp = bend
    raised = {}

    def piece(sec, bx, by, upper):
        key = (sec, bx, by, upper)
        if key not in raised:
            corners = [(bx + 1, by + 1), (bx + 1, by), (bx, by + 1)] if upper else [(bx, by), (bx + 1, by), (bx, by + 1)]
            pts = [bend(i * span, j * span) + (height(i, j),) for i, j in corners]
            (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts
            det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            gx = ((z1 - z0) * (y2 - y0) - (z2 - z0) * (y1 - y0)) / det
            gy = ((x1 - x0) * (z2 - z0) - (x2 - x0) * (z1 - z0)) / det
            d = L.sectors[sec]
            # Faces turned to the moon (low in the north-west) are lighter, faces turned away darker.
            shade = int(round(max(-26, min(26, (gx * 0.7 - gy * 0.7) * 150))))
            if max(abs(z) for _x, _y, z in pts) < 0.05:
                raised[key] = sec
            else:
                L.sectors.append(dict(d, floor=d["floor"] + int(round((z0 + z1 + z2) / 3.0)), light=d["light"] + shade,
                                      plane=(-gx, -gy, 1.0, -(d["floor"] + z0 - gx * x0 - gy * y0))))
                raised[key] = len(L.sectors) - 1
                if sec in GREEN:
                    GREEN.add(raised[key])
        return raised[key]

    for cell in [c for c in C if eligible(c)]:
        x, y = cell
        sec = C[cell]
        bx, by = x // N, y // N
        along = (x - bx * N) + (y - by * N)
        if along != N - 1:
            C[cell] = piece(sec, bx, by, along >= N)
            continue
        # This cell lies on the square's diagonal. Cut it in two where it is safely
        # inside open ground; at the forest edge keep it whole on the lower triangle.
        lower, upper = piece(sec, bx, by, False), piece(sec, bx, by, True)
        C[cell] = lower
        if lower != upper and all(C.get((x + i, y + j)) is not None for i in (-1, 0, 1) for j in (-1, 0, 1)):
            L.split[cell] = (lower, upper)

    # ---- 4. The listening post ---------------------------------------------
    yard_look = dict(light=184, wall="CXCONC")
    yard = L.sector(ftex="CXCONF", side="CXCONC", **yard_look)
    PF(yard, 3200, 768, 5632, 2432)
    # A real wall on the other three sides, with the forest beyond it.
    outer = L.sector(floor=352, ftex="CXCONC", side="CXCONC", light=184, wall="CXTREES")
    PF(outer, 3200, 704, 5696, 768)
    PF(outer, 3200, 2432, 5696, 2496)
    PF(outer, 5632, 768, 5696, 2432)
    # The track in from the gate, and the motor pool's hardstanding.
    PF(L.sector(ftex="CXDIRT", side="CXCONC", **yard_look), 3200, 1536, 4480, 1632)
    PF(L.sector(ftex="CXFLOOR", side="CXCONC", **yard_look), 3552, 1184, 3872, 1472)
    PF(L.sector(floor=352, ftex="CXCONC", **yard_look), 3136, 640, 3200, 2560)   # perimeter wall
    PF(L.sector(floor=352, ftex="CXMETAL", side="CXMETAL", tag=GATE3, **yard_look), 3136, 1504, 3200, 1696)   # the gate
    crate = L.sector(floor=40, ftex="CXWOOD", side="CXWOOD", **yard_look)
    for box in [(3424, 1408, 3456, 1536), (3424, 1664, 3456, 1792), (3712, 1120, 3840, 1152),
                (3808, 1504, 3840, 1632), (4128, 1312, 4160, 1440), (4128, 1760, 4160, 1888),
                (4288, 1536, 4320, 1664), (4096, 2176, 4224, 2208), (5440, 1280, 5472, 1408),
                (5440, 1760, 5472, 1888)]:
        plow(crate, *box)
    # Motor pool: the truck stands under a tin awning on four posts.
    shade = dict(slabs=[(160, 176)], slab_tex="CXROOF", slab_light=150)
    PF(L.sector(ftex="CXFLOOR", side="CXCONC", **shade, **yard_look), 3584, 1216, 3840, 1440)
    PF(L.sector(floor=72, ftex="CXMETAL", side="CXMETAL", **shade, **yard_look), 3616, 1280, 3808, 1376)  # truck
    post = L.sector(floor=176, ftex="CXMETAL", side="CXMETAL", **yard_look)
    for px, py in ((3584, 1216), (3808, 1216), (3584, 1408), (3808, 1408)):
        PF(post, px, py, px + 32, py + 32)

    # Fuel dump behind a blast wall.
    tank = L.sector(floor=104, ftex="CXMETAL", side="CXMETAL", **yard_look)
    PF(tank, 3296, 864, 3392, 960)
    PF(tank, 3456, 864, 3552, 960)
    blast = L.sector(floor=48, ftex="CXCONC", side="CXCONC", **yard_look)
    plow(blast, 3264, 1024, 3584, 1056)
    plow(blast, 3616, 832, 3648, 1056)

    # Two watchtowers: a deck on four legs.
    def tower(x, y):
        deck = L.sector(ftex="CXCONF", side="CXCONC", slabs=[(176, 192)], slab_tex="CXMETAL", slab_light=170, **yard_look)
        leg = L.sector(floor=272, ftex="CXMETAL", side="CXMETAL", **yard_look)
        PF(deck, x, y, x + 128, y + 128)
        for px, py in ((x, y), (x + 96, y), (x, y + 96), (x + 96, y + 96)):
            PF(leg, px, py, px + 32, py + 32)
    tower(5504, 768)
    tower(3200, 2304)

    # Gate hut: one small room, a window on the track.
    PF(L.sector(floor=120, ftex="CXROOF", side="CXCONC", **yard_look), 3232, 1696, 3392, 1824)
    PF(L.sector(ftex="CXCONF", slabs=[(104, 120)], slab_tex="CXROOF", slab_light=200, **yard_look), 3264, 1728, 3360, 1792)
    PF(L.sector(ftex="CXCONF", slabs=[(88, 120)], slab_light=200, **yard_look), 3360, 1728, 3392, 1792)
    PF(L.sector(floor=40, ftex="CXCONC", slabs=[(88, 120)], slab_light=200, **yard_look), 3264, 1696, 3328, 1728)

    # The mast stands on its own plinth east of the signals block.
    PF(L.sector(floor=16, ftex="CXCONC", side="CXCONC", **yard_look), 5504, 1472, 5600, 1664)

    # Barracks: one storey, flat roof you can stand on.
    b_wall = L.sector(floor=160, ftex="CXROOF", **yard_look)
    b_room = L.sector(ftex="CXCONF", slabs=[(128, 144)], slab_tex="CXROOF", slab_light=200, **yard_look)
    b_door = L.sector(ftex="CXCONF", slabs=[(104, 160)], slab_light=200, **yard_look)
    b_window = L.sector(floor=40, ftex="CXCONC", slabs=[(96, 160)], slab_light=200, **yard_look)
    PF(b_wall, 3360, 1888, 4000, 2336)
    PF(b_room, 3392, 1920, 3968, 2304)
    PF(b_door, 3648, 1888, 3712, 1920)
    PF(b_door, 3968, 2080, 4000, 2144)
    PF(b_window, 3456, 1888, 3552, 1920)
    PF(b_window, 3808, 1888, 3904, 1920)
    plow(L.sector(floor=40, ftex="CXWOOD", side="CXWOOD", slabs=[(128, 144)], slab_tex="CXROOF", slab_light=200,
                 **yard_look), 3520, 2112, 3552, 2240)
    bunk = L.sector(floor=20, ftex="CXWOOD", side="CXMETAL", slabs=[(128, 144)], slab_tex="CXROOF", slab_light=200, **yard_look)
    for i in range(3):                                  # bunks along the south wall
        PF(bunk, 3424 + 160 * i, 2272, 3520 + 160 * i, 2304)

    # Signals block: two storeys and a roof. Upper floor at 144, roof at 288.
    lit = dict(slab_light=200)
    s_wall = L.sector(floor=304, ftex="CXROOF", **yard_look)
    s_room = L.sector(ftex="CXCONF", slabs=[(128, 144), (272, 288)], **lit, **yard_look)
    s_door = L.sector(ftex="CXCONF", slabs=[(104, 304)], **lit, **yard_look)
    s_win_low = L.sector(floor=40, ftex="CXCONC", slabs=[(96, 304)], **lit, **yard_look)
    s_win_high = L.sector(floor=184, ftex="CXCONC", slabs=[(240, 304)], **lit, **yard_look)
    PF(s_wall, 4480, 1056, 5376, 2112)
    PF(s_room, 4512, 1088, 5344, 2080)
    PF(s_door, 4480, 1536, 4512, 1632)              # west door, from the yard
    PF(s_door, 4896, 2080, 4960, 2112)              # south door
    PF(s_win_low, 4480, 1824, 4512, 1920)
    for y in (1408, 1728, 1952):                   # upper windows over the yard
        PF(s_win_high, 4480, y, 4512, y + 96)
    for x in (4640, 5024):                               # and to the north
        PF(s_win_high, x, 1056, x + 96, 1088)
    # Stairs up the east wall: ground to the upper floor.
    for i in range(9):
        step = L.sector(floor=16 * (i + 1), ftex="CXMETAL", side="CXMETAL", slabs=[(272, 288)], **lit, **yard_look)
        PF(step, 5280, 1728 + 32 * i, 5344, 1760 + 32 * i)
    PF(L.sector(floor=144, ftex="CXMETAL", side="CXMETAL", slabs=[(272, 288)], **lit, **yard_look),
           5280, 2016, 5344, 2080)
    # Stairs up the west wall: upper floor to the roof, open to the sky.
    for i in range(9):
        step = L.sector(floor=144 + 16 * (i + 1), ftex="CXMETAL", side="CXCONC", **yard_look)
        PF(step, 4512, 1120 + 32 * i, 4576, 1152 + 32 * i)
    # Ground-floor crates.
    s_crate = L.sector(floor=40, ftex="CXWOOD", side="CXWOOD", slabs=[(128, 144), (272, 288)], **lit, **yard_look)
    plow(s_crate, 4768, 1472, 4800, 1600)
    plow(s_crate, 5024, 1280, 5056, 1408)
    plow(s_crate, 5024, 1760, 5056, 1888)
    # Three columns carry both floors, and two plant housings stand on the roof.
    column = L.sector(floor=288, ftex="CXROOF", side="CXCONC", **yard_look)
    for cx_, cy_ in ((4672, 1280), (4672, 1856), (5184, 1568)):
        PF(column, cx_, cy_, cx_ + 32, cy_ + 32)
    plant = L.sector(floor=336, ftex="CXMETAL", side="CXMETAL", **yard_look)
    PF(plant, 4608, 1952, 4672, 2016)
    PF(plant, 5152, 1408, 5216, 1472)
    # Equipment racks on the upper floor's east wall, by the console.
    PF(L.sector(floor=200, ftex="CXMETAL", side="CXMETAL", slabs=[(272, 288)], **lit, **yard_look), 5312, 1120, 5344, 1248)

    # ---- Check the route: each barrier really closes the way ------------------------
    def reach(closed):
        seen, todo = set(), [(START[0] // G, START[1] // G)]
        shut = {barriers[t] for t in closed} | {i for i, d in enumerate(L.sectors)
                                                if (d["tag"] >= AMBUSH_TAG or d["floor"] >= 300) and i not in barriers.values()}
        while todo:
            c = todo.pop()
            if c in seen or c not in C or C[c] in shut:
                continue
            seen.add(c)
            todo += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
        return seen
    shut_all = reach((GATE1, GATE2))
    assert LINK in shut_all and CAMP_AT in shut_all and GULLY_AT not in shut_all, "barrier 1 leaks"
    one = reach((GATE2,))
    assert GULLY_AT in one and ROAD_AT not in one, "barrier 2 leaks"
    assert ROAD_AT in reach(()) and (176, 86) not in reach(()), "the post gate leaks"

    # ---- Things -------------------------------------------------------------
    for x1, y1, x2, y2 in cover:
        if x2 - x1 <= y2 - y1:
            T(COVER, x1 - 24, (y1 + y2) // 2)
            T(COVER, x2 + 24, (y1 + y2) // 2)
        else:
            T(COVER, (x1 + x2) // 2, y1 - 24)
            T(COVER, (x1 + x2) // 2, y2 + 24)

    def walkable(x, y):
        d = L.sectors[C[int(x), int(y)]] if (int(x), int(y)) in C else None
        return d is not None and d["ftex"] in ("CXGRASS", "CXDIRT") and not d["tag"] and d["floor"] < 200

    def party(tid, cx, cy, who, face=180):
        placed = 0
        for k in range(60):
            a = k * 2.4
            x, y = cx + math.cos(a) * (1.5 + k * 0.9), cy + math.sin(a) * (1.5 + k * 0.9)
            if placed < len(who) and all(walkable(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                TC(who[placed], x, y, face, tid=tid)
                placed += 1
        assert placed == len(who), (cx, cy)

    def cache(cx, cy, things):
        spots = [(cx + i * 1.2, cy + j * 1.2) for j in range(-4, 5) for i in range(-4, 5)]
        spots = sorted((q for q in spots if walkable(*q)), key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
        for number, (x, y) in zip(things, spots):
            TC(number, x, y)

    TC(POD, 12.5, 12.5)
    TC(LIGHT, 12.5, 12.5, height=48, args=(255, 140, 60, 240))
    cache(20, 20, [MAG_MSP, MAG_MSP, MEDKIT, PLATE])
    cache(32, 30, [MEDKIT])
    # Spur caches, each watched.
    cache(54, 12, [MEDKIT, MEDKIT, SHELLS, SHELLS, FRAG, FRAG, FLASH, MAG_MBR, MAG_MBR, PLATE])
    party(0, 54, 15, [TROOPER, BREACHER], 180)
    cache(161, 11, [MEDKIT, MEDKIT, DRUM, SHELLS, SHELLS, FRAG, SMOKE, MAG_MBR, MAG_MBR])
    party(0, 160, 15, [RAIDER, RAIDER, TROOPER], 270)
    # Link-up: the squad and the first resupply.
    TC(MARK, *LINK, args=(MARK_LINKUP,))
    TC(MARINE, 20, 63, 270)
    TC(MARINE, 25, 57, 270)
    cache(23, 61, [MAG_MBR, MAG_MBR, MAG_MBR, FRAG, FLASH, MEDKIT, MEDKIT, SHELLS, PLATE, PLATE])
    TC(LIGHT, *LINK, height=64, args=(160, 200, 255, 300))
    # Sentries and patrols on the trails.
    party(CAMP, 46, 62, [TROOPER, TROOPER], 180)
    party(0, 28, 88, [TROOPER, RAIDER], 90)
    party(0, 56, 100, [TROOPER, TROOPER, BREACHER], 180)
    cache(36, 94, [MEDKIT, MAG_MBR])
    cache(60, 99, [MEDKIT, SHELLS])
    # The picquet camp.
    party(CAMP, 70, 78, [TROOPER, TROOPER, BREACHER, TROOPER, RAIDER, TROOPER, BREACHER], 180)
    TC(MARKSMAN, 80, 88, 200, height=104, tid=CAMP)
    TC(LAMP, 71, 80)
    TC(LIGHT, 71, 80, height=100, args=(255, 200, 120, 380))
    TC(CRATE, 66, 80)
    TC(CRATE, 74, 73)
    cache(66, 87, [MEDKIT, MEDKIT, SHELLS, SHELLS, MAG_MBR, MAG_MBR, FRAG, PLATE])
    cache(86, 70, [MEDKIT])
    # The gully, held from the east bank.
    party(GULLY, 103, 39, [TROOPER, TROOPER, RAIDER, TROOPER, BREACHER, RAIDER], 180)
    TC(MARKSMAN, 106, 48, 180, height=104, tid=GULLY)
    TC(TROOPER, 91, 47, 90, tid=GULLY)
    TC(MEDKIT, 96, 34, height=-96)
    TC(FRAG, 96, 45, height=-96)
    cache(108, 41, [MEDKIT, MEDKIT, MAG_MBR, MAG_MBR, SHELLS, PLATE])
    TC(LIGHT, 100, 40, height=80, args=(200, 220, 255, 340))
    # The loops beyond the gully.
    party(0, 138, 26, [TROOPER, MARKSMAN, TROOPER], 180)
    cache(140, 30, [MEDKIT, MAG_MBR, FRAG])
    cache(128, 70, [MEDKIT, SHELLS])
    # Dead ends and secrets.
    cache(40, 111, [MEDKIT, SHELLS, FRAG])
    party(0, 40, 109, [BREACHER, TROOPER], 270)
    cache(138, 14, [MEDKIT, MAG_MBR, SMOKE])
    party(0, 139, 16, [RAIDER, BREACHER], 270)
    cache(67, 37, [MEDKIT, MEDKIT, DRUM, FRAG, FRAG, MAG_MBR, MAG_MBR, PLATE, PLATE])
    cache(118, 11, [MEDKIT, MEDKIT, DRUM, SHELLS, SHELLS, FLASH, PLATE, PLATE])
    cache(21, 105, [MEDKIT, MEDKIT, FRAG, FRAG, SHELLS, MAG_MBR, PLATE])
    cache(9, 70, [MEDKIT])
    party(0, 12, 84, [TROOPER, TROOPER], 0)
    party(0, 139, 53, [TROOPER, RAIDER], 180)
    # The road checkpoint.
    party(CHECKPOINT, 140, 86, [TROOPER, BREACHER, TROOPER, GUNNER, TROOPER, RAIDER, BREACHER, TROOPER], 180)
    TC(MARKSMAN, 149, 78, 200, height=128, tid=CHECKPOINT)
    for x, y in [(136, 84), (146, 88)]:
        TC(LAMP, x, y)
        TC(LIGHT, x, y, height=100, args=(255, 230, 180, 380))
    TC(CRATE, 137, 90)
    TC(CRATE, 144, 81)
    cache(150, 94, [MEDKIT, MEDKIT, MEDKIT, MAG_MBR, MAG_MBR, MAG_MBR, FRAG, SMOKE, SHELLS, PLATE, PLATE])
    cache(164, 88, [MEDKIT, MAG_MBR])

    PT(MARK, 3232, 1600, args=(MARK_GATE,))
    # Yard and barracks.
    for x, y, a in [(3500, 1470, 180), (4200, 1380, 180), (4200, 1830, 180),
                    (3700, 1080, 270), (4350, 1600, 180)]:
        PT(TROOPER, x, y, a, tid=POST)
    for x, y, a in [(3460, 2000, 0), (3600, 2250, 90), (3900, 2200, 180)]:
        PT(TROOPER, x, y, a, tid=POST)
    PT(MEDKIT, 3440, 2270)
    PT(PLATE, 3440, 2200)
    PT(MAG_MBR, 3480, 2270)
    PT(MAG_MBR, 3440, 2230)
    PT(FLASH, 3900, 1960)
    PT(LIGHT, 3680, 2112, height=110, args=(255, 220, 160, 220))
    for x, y in [(3300, 1440), (3440, 1860), (4400, 1200), (4400, 2000)]:
        PT(LAMP, x, y)
        PT(LIGHT, x, y, height=100, args=(255, 230, 180, 260))
    for x, y in [(3550, 1700), (3950, 1250), (4250, 2050), (5460, 1600), (3700, 1420), (3320, 1000), (5300, 2300), (4200, 900)]:
        PT(CRATE, x, y)
    # Towers, hut and mast.
    PT(MARKSMAN, 5568, 832, 200, tid=POST, height=192)
    PT(TROOPER, 3264, 2368, 45, tid=POST, height=192)
    for x, y in ((5568, 832), (3264, 2368)):
        PT(LIGHT, x, y, height=300, args=(255, 60, 40, 220))
    PT(MEDKIT, 3290, 1760)
    PT(PLATE, 3330, 1760)
    PT(SHELLS, 3290, 1776)
    PT(LIGHT, 3312, 1760, height=80, args=(255, 220, 160, 160))
    PT(ANTENNA, 5552, 1568, height=16)
    PT(LIGHT, 5552, 1568, height=200, args=(255, 60, 40, 260))
    PT(LIGHT, 3712, 1328, height=140, args=(255, 230, 180, 300))      # under the awning
    PT(LIGHT, 3424, 912, height=150, args=(255, 180, 80, 260))        # fuel dump

    # Signals block, ground floor.
    for x, y, a in [(4850, 1540, 180), (5100, 1340, 180), (5100, 1830, 180)]:
        PT(TROOPER, x, y, a, tid=POST)
    PT(LIGHT, 4900, 1300, height=110, args=(255, 220, 160, 240))
    PT(LIGHT, 4900, 1850, height=110, args=(255, 220, 160, 240))
    PT(SHELLS, 4560, 2040)
    PT(MEDKIT, 5240, 1120)
    PT(PLATE, 5240, 1160)
    # Upper floor: the signals room.
    up = dict(height=144)
    PT(GUNNER, 5000, 1400, 180, tid=POST, **up)
    for x, y, a in [(4700, 1700, 0), (5150, 1250, 270), (4800, 1250, 0)]:
        PT(TROOPER, x, y, a, tid=POST, **up)
    PT(CONSOLE, 5300, 1300, 180, **up)
    PT(LIGHT, 5200, 1300, height=144 + 100, args=(120, 255, 160, 220))
    PT(LIGHT, 4750, 1800, height=144 + 100, args=(255, 220, 160, 220))
    PT(COVER, 4640, 1500, **up)
    PT(COVER, 5100, 1900, **up)
    PT(MEDKIT, 5200, 1960, **up)
    PT(MAG_MBR, 5240, 1960, **up)
    PT(MAG_MBR, 5240, 1920, **up)
    # Roof: the AN-MG for the hold, and the extraction point.
    roof = dict(height=288)
    PT(ANMG, 4900, 1500, **roof)
    PT(DRUM, 4940, 1500, **roof)
    PT(DRUM, 4940, 1540, **roof)
    PT(MEDKIT, 4900, 1560, **roof)
    PT(FRAG, 4860, 1560, **roof)
    PT(FRAG, 4860, 1520, **roof)
    PT(ANTENNA, 5200, 1900, **roof)
    PT(MARK, 4900, 1600, args=(MARK_ROOF,), **roof)
    # Where the counter-attack comes in.
    for n, (x, y) in enumerate([(3264, 1568), (3264, 1632), (3800, 832), (4100, 832), (5560, 2300), (5560, 1000)]):
        PT(MARK, x, y, args=(MARK_WAVE_FIRST + n,))

    # More variety inside the post, and more to heal with.
    PT(BREACHER, 3880, 1570, 180, tid=POST)
    PT(RAIDER, 4380, 1250, 180, tid=POST)
    PT(MARKSMAN, 3680, 2112, 90, height=144, tid=POST)      # on the barracks roof
    for x, y in [(3420, 990), (4300, 2300), (5500, 1000), (4560, 1120), (5300, 2040)]:
        PT(MEDKIT, x, y)

    # ---- Undergrowth: trees off the trails, brush everywhere --------------------------
    grid = {}

    def crowded(x, y, gap):
        bx, by = int(x // 128), int(y // 128)
        return any(abs(x - px) < gap and abs(y - py) < gap
                   for i in (-1, 0, 1) for j in (-1, 0, 1) for px, py in grid.get((bx + i, by + j), ()))

    def note(x, y):
        grid.setdefault((int(x // 128), int(y // 128)), []).append((x, y))

    for t in L.things:
        note(t[1], t[2])
    note(*START)
    line = {}
    for x, y in centre + quiet:
        line.setdefault((int(x // 4), int(y // 4)), []).append((x, y))

    def off_trail(cx, cy):
        best = 99.0
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for px, py in line.get((int(cx // 4) + i, int(cy // 4) + j), ()):
                    best = min(best, math.hypot(cx - px, cy - py))
        return best

    def open_ground(cx, cy):
        return any(math.hypot(cx - x, cy - y) < r * 0.8 for x, y, r in clearings)

    trees = brush = 0
    brush_grid = {}
    # A rank of real trees stands in front of the forest wall all the way round, so the
    # edge of the walkable ground reads as depth and not as a flat curtain.
    fringe = 0
    for (ex, ey), sec in sorted(C.items()):
        if sec not in GREEN or all((ex + i, ey + j) in C for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            continue
        x, y = int((ex + 0.5) * G) + rng.randrange(-10, 11), int((ey + 0.5) * G) + rng.randrange(-10, 11)
        if off_trail(x / G, y / G) > 2.0 and not crowded(x, y, 76):
            T(TREEBIG if rng.random() < 0.35 else TREE, x, y)
            note(x, y)
            fringe += 1
    L.fringe = fringe
    for i in range(14, len(centre), 30):                            # pale pools of moonlight along the way
        T(LIGHT, int(centre[i][0] * G), int(centre[i][1] * G), height=150, args=(105, 135, 205, 340))
    for _ in range(160000):
        x, y = rng.randrange(64, 169 * G, 8), rng.randrange(64, 116 * G, 8)
        cx, cy = x / G, y / G
        if C.get((int(cx), int(cy))) not in GREEN:
            continue
        away = off_trail(cx, cy)
        solid = all(C.get((int((x + dx) / G), int((y + dy) / G))) in GREEN for dx in (-24, 0, 24) for dy in (-24, 0, 24))
        if trees < TREES and solid and away > 2.7 and not open_ground(cx, cy) and not crowded(x, y, 64):
            pick = rng.random()
            T(TREEBIG if pick < 0.22 else DEADTREE if pick < 0.30 else BOULDER if pick < 0.36 else STUMP if pick < 0.42 else TREE, x, y)
            note(x, y)
            trees += 1
        elif brush < FERNS and away > 2.2 and rng.random() < (0.25 if open_ground(cx, cy) else 1.0):
            # Tall bushes stay well back from where the marine walks and are never
            # bunched; only low ferns come near the trail, so he can see along it.
            tall = away > 3.6 and rng.random() < 0.5
            gap = 88 if tall else 44
            bx, by = int(x // 128), int(y // 128)
            if any(abs(x - px) < gap and abs(y - py) < gap for i in (-1, 0, 1) for j in (-1, 0, 1)
                   for px, py in brush_grid.get((bx + i, by + j), ())):
                continue
            T(BUSH if tall else FERN, x, y)
            brush_grid.setdefault((bx, by), []).append((x, y))
            brush += 1
    return L


def main(out=ROOT / "game" / "maps" / "E1M1.wad"):
    return build().write(out, "E1M1", START)


if __name__ == "__main__":
    print(main())
