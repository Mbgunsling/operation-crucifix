"""Soldier sprites, drawn at sprite size on the art folder's drawing board.

The owner's rules (art/README.md): real pixel art placed by hand in sprite
pixels, never a shrunken render, not stylised, light from the upper left.

The six Merczateer fronts in art/drawn are the starting points. This file adds
the side and back views in the same method and palette, a front for the AN
marine, and the frames made from them (crouch, firing, hit, down).

Every view is 122 px tall with the figure 116 px crown to sole, drawn at
Scale 0.5 in the game.
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "art" / "tools"))
import kit  # noqa: E402
import px  # noqa: E402

px.RAMPS["R"] = ["2a0c0e", "4a1216", "6e181b", "942222", "b5362c", "cf5644", "e08060"]   # AN red
px.RAMPS["o"] = ["241808", "4a3210", "86601c", "c2922c", "e6bd52", "f6dc8a", "fff2c0"]   # brass, flash

# Which ramp each part of a character uses: C cloth, V vest and gear, G metal.
LOOKS = {
    "merc6": dict(C="n", V="v", G="g"),          # all black, gas mask
    "merc4": dict(C="c", V="t", G="g"),          # olive, bare head, belts
    "marine": dict(C="n", V="R", G="g"),         # black undersuit, red plate
}
W, H = 74, 122


class Sheet:
    """A drawing board whose colour names go through a character's look."""

    def __init__(self, look, width=W):
        self.look = LOOKS[look]
        self.name = look
        self.B, self._P, self._L, self._D, self.weave = kit.board(width, H)

    def t(self, tone):
        return self.look.get(tone[0], tone[0]) + tone[1:]

    def P(self, tone, *p):
        self._P(self.t(tone), *p)

    def L(self, tone, *p, w=1):
        self._L(self.t(tone), *p, w=w)

    def D(self, tone, *p):
        self._D(self.t(tone), *p)


# ---- shared parts ---------------------------------------------------------

def legs_back(s):
    P, L = s.P, s.L
    P("C2", (12, 50), (37, 50), (37, 60), (12, 60))
    P("C2", (12, 56), (24, 57), (23, 78), (21, 96), (20, 106), (12, 106), (11, 88), (12, 70))
    P("C3", (13, 58), (18, 58), (17, 78), (13, 78))
    P("C1", (21, 58), (24, 58), (22, 80), (20, 104), (19, 104), (20, 80))
    P("C2", (26, 57), (37, 56), (38, 70), (37, 88), (37, 106), (30, 106), (28, 96), (27, 78))
    P("C3", (27, 58), (31, 58), (31, 76), (28, 77))
    P("C1", (34, 58), (37, 58), (37, 104), (35, 104), (34, 80))
    L("C1", (24, 52), (25, 60))
    for q in (((13, 84), (20, 85)), ((29, 85), (36, 84)), ((14, 98), (19, 99)), ((31, 99), (35, 98))):
        L("C1", *q)
    for q in (((13, 83), (18, 84)), ((29, 84), (33, 83))):
        L("C4", *q)
    P("C3", (13, 90), (17, 90), (16, 102), (13, 102))
    P("C3", (30, 90), (33, 90), (33, 102), (31, 102))
    for x in (11, 30):
        P("V1", (x, 107), (x + 9, 107), (x + 9, 116), (x, 116))
        P("V3", (x + 1, 108), (x + 4, 108), (x + 4, 113), (x + 1, 113))
        L("V4", (x + 1, 108), (x + 3, 108))
        L("V0", (x, 116), (x + 9, 116))
        L("V2", (x + 1, 115), (x + 8, 115))


def belt(s, x1=13, x2=37):
    P, L = s.P, s.L
    P("C1", (x1, 46), (x2, 46), (x2, 50), (x1, 50))
    L("C3", (x1, 46), (x1 + 8, 46))
    x = x1 + 1
    while x + 3 < x2:
        P("V1", (x, 47), (x + 3, 47), (x + 3, 54), (x, 54))
        L("V4", (x, 47), (x + 2, 47))
        L("V3", (x, 48), (x, 53))
        x += 5 if x != x1 + 11 else 9


def rifle_side(s, long=False):
    """Held low and forward, muzzle to the viewer's right."""
    P, L = s.P, s.L
    end = 62 if long else 56
    P("G2", (25, 26), (29, 25), (40, 32), (50, 39), (end, 43), (end - 1, 46), (48, 43), (38, 37), (27, 31))
    L("G4", (29, 25), (end - 1, 43))
    L("G0", (27, 31), (48, 43))
    P("G2", (36, 36), (40, 38), (38, 45), (34, 43))
    L("G4", (36, 36), (34, 42))
    L("G0", (34, 44), (38, 46))
    L("G2", (end, 44), (end + 5, 47), w=2)
    L("G4", (end, 44), (end + 4, 46))
    if long:        # the belt-fed gun's box and belt
        P("m1", (40, 39), (47, 42), (46, 50), (39, 48))
        L("m3", (40, 39), (46, 42))
        L("o3", (36, 33), (41, 39))
        L("o2", (37, 33), (42, 39))


# ---- back views -----------------------------------------------------------

def back(look):
    s = Sheet(look)
    P, L, D = s.P, s.L, s.D
    legs_back(s)
    P("G1", (37, 58), (40, 59), (40, 72), (37, 71))        # holster, seen from behind
    L("G3", (38, 59), (38, 70))
    # arms, elbows out, hands forward on the weapon
    P("C2", (11, 19), (8, 22), (5, 30), (3, 37), (6, 42), (12, 40), (13, 30), (13, 22))
    P("C3", (9, 23), (7, 29), (5, 35), (8, 35), (10, 29))
    L("C4", (8, 24), (5, 32))
    L("C1", (6, 41), (12, 40))
    P("C2", (37, 19), (40, 22), (43, 30), (45, 37), (42, 42), (36, 40), (35, 30), (35, 22))
    P("C1", (41, 24), (44, 31), (45, 37), (43, 40), (42, 32))
    P("C3", (37, 22), (39, 24), (40, 30), (38, 30))
    L("G2", (-2, 51), (5, 44), w=2)                         # fore-end past the left arm
    L("G4", (-2, 50), (4, 44))
    L("G2", (41, 33), (46, 31), w=2)                        # stock past the right arm
    # vest
    P("V1", (12, 18), (18, 16), (31, 16), (37, 18), (37, 46), (12, 46))
    P("V2", (13, 19), (24, 17), (24, 45), (14, 45))
    P("V0", (34, 20), (36, 20), (36, 44), (34, 44))
    for y in (22, 27, 32, 37, 42):
        L("V0", (14, y), (35, y))
        L("V3", (14, y + 1), (22, y + 1))
    if look == "merc6":
        P("V2", (18, 20), (31, 20), (32, 35), (17, 35))     # the back pouch
        P("V3", (18, 20), (25, 20), (25, 34), (18, 34))
        L("V5", (18, 20), (29, 20))
        L("V0", (18, 26), (31, 26))
        L("V0", (17, 35), (32, 35))
        D("g5", (24, 28), (25, 28))
        P("G1", (8, 21), (12, 21), (12, 34), (8, 34))       # radio
        L("G3", (8, 21), (8, 33))
        L("G2", (10, 12), (10, 21))
    elif look == "merc4":
        for a, b in (((13, 18), (36, 44)), ((36, 18), (13, 44))):     # crossed belts
            L("o1", a, b, w=4)
            L("o3", a, b, w=2)
        P("m1", (17, 22), (32, 22), (32, 38), (17, 38))     # radio pack and aerial
        P("m2", (18, 23), (26, 23), (26, 37), (18, 37))
        L("m3", (18, 23), (30, 23))
        L("G2", (19, 2), (19, 22))
        P("s2", (9, 24), (5, 31), (8, 34), (11, 30))        # bare forearms
        P("s2", (39, 24), (43, 31), (40, 34), (37, 30))
    else:
        P("V3", (18, 19), (31, 19), (32, 30), (17, 30))     # back plate
        P("V4", (19, 20), (25, 20), (25, 29), (19, 29))
        L("V5", (19, 20), (28, 20))
        P("g2", (20, 31), (29, 31), (30, 44), (19, 44))     # the booster pack
        P("g3", (21, 32), (25, 32), (25, 43), (21, 43))
        L("g5", (21, 32), (27, 32))
        P("g0", (21, 40), (23, 40), (23, 44), (21, 44))
        P("g0", (26, 40), (28, 40), (28, 44), (26, 44))
        for x in (11, 35):                                   # shoulder plates
            P("V3", (x, 17), (x + 5, 17), (x + 5, 24), (x, 24))
            L("V5", (x, 17), (x + 4, 17))
    belt(s)
    # collar and head
    P("C1", (17, 13), (32, 13), (33, 17), (16, 17))
    L("C3", (17, 13), (22, 14))
    if look == "merc4":
        P("s1", (20, 2), (28, 2), (30, 5), (30, 12), (28, 15), (21, 15), (19, 12), (19, 5))
        P("s2", (20, 3), (25, 2), (25, 12), (20, 12))
        P("z1", (20, 1), (28, 1), (30, 4), (30, 7), (19, 7), (19, 4))      # cropped hair
        P("z2", (20, 2), (25, 1), (25, 6), (20, 6))
        L("s0", (21, 13), (28, 13))
    elif look == "marine":
        P("V3", (19, 1), (29, 1), (31, 5), (31, 10), (18, 10), (18, 5))    # helmet
        P("V4", (20, 2), (25, 1), (25, 7), (19, 7))
        L("V5", (20, 1), (24, 1))
        P("f0", (18, 9), (31, 9), (31, 13), (18, 13))                      # grey band
        L("f1", (18, 9), (25, 9))
        P("s1", (21, 13), (28, 13), (28, 15), (21, 15))
        L("G2", (25, -3), (25, 1))
    else:
        P("C2", (20, 1), (28, 1), (30, 4), (30, 12), (28, 15), (21, 15), (19, 12), (19, 4))
        P("C3", (20, 2), (24, 1), (24, 10), (20, 11))
        L("C5", (21, 1), (23, 1))
        P("C1", (28, 3), (30, 5), (30, 12), (28, 14))
        L("G1", (19, 6), (30, 6))
        L("G1", (19, 10), (30, 10))
        L("G1", (24, 2), (24, 14))
    s.weave(11, 380, (12, 50), (38, 50), (38, 106), (12, 106), ramp=s.look["C"])
    return s.B.im


# ---- side views (facing the viewer's right) -------------------------------

def side(look):
    s = Sheet(look)
    P, L, D = s.P, s.L, s.D
    # far leg and boot
    P("C1", (24, 56), (33, 57), (33, 78), (32, 96), (33, 106), (26, 106), (25, 92), (24, 76))
    P("V1", (26, 107), (34, 107), (38, 112), (38, 116), (26, 116))
    # near leg
    P("C2", (19, 52), (31, 52), (32, 64), (31, 78), (30, 90), (30, 106), (22, 106), (21, 94), (20, 78), (19, 64))
    P("C3", (20, 56), (24, 56), (24, 78), (22, 92), (22, 104), (21, 104), (21, 92), (20, 78))
    P("C1", (29, 58), (31, 58), (31, 78), (30, 104), (28, 104), (29, 80))
    L("C4", (20, 58), (21, 76))
    L("C1", (21, 79), (29, 80))
    L("C1", (22, 99), (29, 98))
    P("V1", (27, 80), (32, 80), (33, 84), (32, 89), (28, 90))            # knee pad
    P("V3", (28, 81), (31, 81), (31, 86), (29, 88))
    L("V5", (28, 81), (30, 81))
    P("V1", (21, 107), (30, 107), (35, 111), (36, 116), (21, 116))       # boot
    P("V3", (22, 108), (27, 108), (31, 112), (23, 113))
    L("V4", (22, 108), (26, 108))
    L("V0", (21, 116), (36, 116))
    L("V2", (22, 115), (35, 115))
    L("V1", (19, 64), (32, 65))                                          # holster and straps
    L("V1", (19, 69), (32, 70))
    P("G1", (22, 60), (27, 60), (27, 73), (23, 74))
    L("G3", (23, 61), (23, 72))
    D("G4", (24, 60), (25, 60))
    # body
    P("V1", (19, 18), (30, 17), (34, 22), (34, 46), (19, 46), (18, 30))
    P("V2", (19, 19), (25, 18), (25, 45), (20, 45), (19, 30))
    L("V3", (19, 19), (24, 18))
    for y in (26, 35):                                                   # chest pouches
        P("V1", (31, y), (35, y), (35, y + 8), (31, y + 8))
        L("V4", (31, y), (34, y))
        L("V0", (31, y + 8), (35, y + 8))
    if look == "merc6":
        P("V2", (14, 21), (19, 20), (19, 36), (15, 36))                  # back pouch
        L("V4", (14, 21), (18, 20))
        L("V0", (15, 36), (19, 36))
        L("G2", (17, 11), (17, 20))
    elif look == "merc4":
        P("m1", (13, 21), (19, 20), (19, 38), (14, 38))                  # radio pack
        L("m3", (13, 21), (18, 20))
        L("G2", (15, 1), (15, 21))
        L("o1", (22, 18), (33, 44), w=4)                                 # belt across the chest
        L("o3", (22, 18), (33, 44), w=2)
    else:
        P("V3", (22, 19), (33, 21), (34, 34), (24, 34))                  # chest plate
        P("V4", (23, 20), (28, 20), (28, 33), (24, 33))
        L("V5", (23, 20), (31, 21))
        P("g2", (12, 30), (19, 29), (19, 45), (13, 45))                  # the booster pack
        P("g3", (13, 31), (17, 30), (17, 44), (14, 44))
        L("g5", (13, 31), (18, 30))
        P("g0", (13, 42), (16, 42), (16, 46), (13, 46))
        L("G2", (16, 22), (16, 30))
    P("C1", (19, 46), (34, 46), (34, 50), (19, 50))
    P("V1", (24, 47), (29, 47), (29, 55), (24, 55))
    L("V4", (24, 47), (28, 47))
    rifle_side(s, long=look == "merc4")
    # near arm
    arm = "s" if look == "merc4" else "C"
    P("C2", (21, 19), (28, 19), (29, 26), (27, 35), (22, 35), (20, 27))
    P("C3", (22, 20), (25, 20), (24, 33), (22, 33))
    L("C5", (22, 20), (24, 20))
    if look == "marine":
        P("V3", (20, 18), (29, 18), (29, 26), (20, 26))                  # shoulder plate
        P("V4", (21, 19), (25, 19), (25, 25), (21, 25))
        L("V5", (21, 19), (27, 19))
    P(arm + "2", (22, 31), (27, 31), (38, 38), (37, 43), (31, 42), (23, 37))
    L(arm + "3", (24, 32), (35, 38))
    L(arm + "0", (23, 37), (36, 43))
    P("V1", (36, 38), (41, 40), (41, 44), (36, 44))                      # glove
    P("V3", (37, 39), (40, 40), (39, 42), (37, 42))
    P("V2", (45, 40), (50, 42), (49, 46), (44, 45))                      # far hand on the fore-end
    # neck and head
    P("C1", (21, 13), (30, 13), (31, 18), (20, 18))
    if look == "merc4":
        P("s2", (21, 2), (28, 2), (31, 5), (32, 10), (31, 14), (27, 16), (22, 15), (20, 11), (20, 5))
        P("s3", (21, 4), (25, 3), (25, 12), (21, 12))
        P("s1", (29, 6), (32, 10), (31, 14), (28, 15))
        P("z1", (21, 1), (28, 1), (31, 4), (30, 6), (20, 6))             # hair
        P("z2", (21, 2), (25, 1), (25, 5), (21, 5))
        D("k", (30, 8))
        L("s0", (29, 12), (31, 12))
        D("h1", (32, 12), (33, 12))                                      # the cigarette
    elif look == "marine":
        P("s2", (23, 8), (30, 8), (31, 12), (29, 15), (23, 15))          # face
        P("s3", (24, 9), (27, 9), (27, 14), (24, 14))
        D("k", (29, 10))
        P("V3", (20, 1), (29, 1), (32, 5), (32, 8), (19, 9), (19, 5))    # helmet
        P("V4", (21, 2), (25, 1), (25, 7), (20, 7))
        L("V5", (21, 1), (24, 1))
        P("f0", (19, 8), (32, 8), (33, 10), (19, 11))                    # band and peak
        L("f1", (19, 8), (26, 8))
        P("g1", (20, 9), (23, 9), (23, 14), (20, 14))                    # headset
        L("g2", (23, 14), (29, 15))
        L("G2", (25, -3), (25, 1))
    else:
        P("C2", (21, 1), (28, 1), (31, 4), (31, 12), (29, 15), (22, 15), (20, 11), (20, 4))
        P("C3", (21, 2), (25, 1), (25, 10), (21, 11))
        L("C5", (22, 1), (24, 1))
        L("G1", (20, 6), (28, 6))
        P("G0", (28, 5), (31, 5), (31, 9), (28, 9))                      # eyepiece
        D("G4", (28, 5), (29, 5))
        D("s0", (29, 7))
        P("G1", (30, 9), (34, 10), (35, 14), (31, 15), (29, 13))         # filter
        P("G2", (30, 10), (33, 10), (33, 13), (30, 13))
        L("G4", (30, 9), (33, 10))
    s.weave(12, 260, (19, 52), (33, 52), (33, 106), (19, 106), ramp=s.look["C"])
    return s.B.im


# ---- the marine's front -----------------------------------------------------

def marine_front():
    s = Sheet("marine")
    P, L, D = s.P, s.L, s.D
    legs_back(s)
    for x in (12, 29):                                                   # knee pads
        P("g2", (x, 80), (x + 8, 80), (x + 9, 84), (x + 7, 89), (x + 1, 89), (x, 85))
        P("g3", (x + 1, 81), (x + 6, 81), (x + 5, 86), (x + 2, 87))
        L("g5", (x + 2, 81), (x + 5, 81))
    for x in (11, 30):                                                   # red shin plates
        P("V3", (x + 1, 92), (x + 8, 92), (x + 8, 105), (x + 1, 105))
        P("V4", (x + 2, 93), (x + 5, 93), (x + 5, 104), (x + 2, 104))
        L("V5", (x + 2, 93), (x + 6, 93))
    for x in (11, 31):                                                   # thigh plates
        P("V2", (x, 57), (x + 7, 57), (x + 6, 72), (x + 1, 72))
        P("V3", (x + 1, 58), (x + 4, 58), (x + 4, 71), (x + 1, 71))
    # far arm
    P("C2", (35, 20), (39, 22), (43, 32), (46, 39), (44, 45), (38, 42), (37, 34), (34, 28))
    P("C1", (40, 25), (43, 32), (46, 39), (45, 42), (42, 38))
    # chest
    P("C1", (12, 18), (18, 16), (32, 16), (37, 19), (37, 46), (12, 46))
    P("V3", (14, 18), (35, 18), (35, 34), (31, 38), (18, 38), (14, 34))
    P("V4", (15, 19), (25, 19), (25, 37), (19, 37), (15, 33))
    L("V5", (15, 19), (30, 19))
    L("V1", (25, 19), (25, 37))
    P("V2", (30, 20), (34, 20), (34, 33), (30, 36))
    for q in ((22, 25), (23, 24), (24, 23), (25, 24), (26, 25), (27, 26), (24, 26), (23, 26), (25, 26)):   # the A
        D("o4", q)
    P("V2", (17, 39), (32, 39), (31, 45), (18, 45))                      # belly plate
    L("V4", (18, 39), (26, 39))
    for x in (10, 34):                                                   # shoulder plates
        P("V3", (x, 17), (x + 6, 17), (x + 6, 25), (x, 25))
        P("V4", (x + 1, 18), (x + 4, 18), (x + 4, 24), (x + 1, 24))
        L("V5", (x + 1, 17), (x + 4, 17))
    belt(s)
    # near arm
    P("C2", (11, 22), (13, 26), (12, 32), (10, 37), (16, 39), (17, 45), (12, 44), (4, 41), (1, 37), (2, 33), (5, 29), (8, 24))
    P("C3", (9, 25), (10, 27), (7, 31), (4, 35), (3, 33), (7, 29))
    L("C0", (4, 41), (16, 45))
    # MBR Classic, black furniture: stock, body, barrel
    L("n0", (6, 33), (22, 38), (40, 46), (62, 52), w=2)
    P("G1", (4, 32), (9, 30), (20, 34), (21, 39), (8, 37), (4, 38))      # stock
    L("G3", (5, 32), (9, 30), (20, 34))
    P("G2", (21, 33), (26, 33), (42, 40), (42, 46), (28, 44), (21, 40))  # receiver
    L("G4", (22, 33), (26, 33), (42, 40))
    L("G0", (21, 41), (28, 45), (42, 47))
    P("G1", (29, 45), (34, 46), (33, 55), (28, 54))                      # magazine
    L("G3", (29, 45), (28, 53))
    P("G1", (42, 41), (56, 46), (56, 51), (42, 46))                      # hand guard
    L("G3", (42, 41), (56, 46))
    L("G2", (56, 48), (65, 51), w=2)                                     # barrel
    L("G4", (56, 48), (64, 50))
    # gloves
    P("C1", (16, 40), (22, 40), (27, 44), (24, 46), (20, 48), (17, 45))
    P("C3", (17, 41), (21, 41), (21, 44), (18, 44))
    P("C1", (44, 45), (50, 47), (50, 51), (45, 51))
    # collar, face, helmet
    P("C1", (17, 13), (31, 14), (33, 17), (16, 17))
    P("s2", (20, 6), (29, 6), (29, 12), (27, 15), (22, 15), (20, 12))
    P("s3", (21, 7), (25, 7), (25, 13), (22, 13))
    D("k", (22, 9), (27, 9))
    L("s0", (23, 13), (26, 13))
    P("V3", (19, 1), (30, 1), (32, 5), (32, 8), (17, 8), (17, 5))
    P("V4", (20, 2), (25, 1), (25, 6), (18, 6))
    L("V5", (20, 1), (24, 1))
    P("f0", (17, 7), (32, 7), (32, 9), (17, 9))
    L("f1", (17, 7), (25, 7))
    P("g1", (17, 8), (19, 8), (19, 13), (17, 13))
    P("g1", (30, 8), (32, 8), (32, 13), (30, 13))
    L("G2", (25, -3), (25, 1))
    s.weave(13, 300, (12, 50), (38, 50), (38, 106), (12, 106), ramp="n")
    return s.B.im


# ---- frames made from a view ------------------------------------------------

def pad(im, width):
    """Centre a view on a wider canvas so every frame of a set lines up."""
    out = Image.new("RGBA", (width, im.height))
    out.paste(im, ((width - im.width) // 2, 0))
    return out


def crouch(im):
    """Kneeling: the upper body as drawn, over legs folded to half height."""
    top, legs = im.crop((0, 0, im.width, 61)), im.crop((0, 61, im.width, H))
    legs = legs.resize((im.width, legs.height // 2), Image.NEAREST)
    out = Image.new("RGBA", im.size)
    drop = H - 61 - legs.height
    out.paste(top, (0, drop))
    out.paste(legs, (0, 61 + drop))
    return out


def flash(im, at):
    """Firing: a muzzle flash at a point, or a glow past the body from behind."""
    out = im.copy()
    x, y = at
    tones = [px.HEX(c) + (255,) for c in px.RAMPS["o"]]
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            d = abs(dx) + abs(dy)
            if d <= 5 and 0 <= x + dx < out.width and 0 <= y + dy < out.height:
                out.putpixel((x + dx, y + dy), tones[6 - min(d, 4)])
    return out


def hit(im):
    """Struck: the body above the belt thrown back two pixels."""
    out = Image.new("RGBA", im.size)
    out.paste(im.crop((0, 0, im.width, 52)), (-2, 1))
    out.alpha_composite(im.crop((0, 52, im.width, H)), (0, 52))
    return out


def down(side_view):
    """On the ground: the side view laid on its back."""
    lying = side_view.rotate(90, expand=True)
    box = lying.getbbox()
    lying = lying.crop(box)
    return lying.resize((lying.width, max(8, lying.height * 3 // 5)), Image.NEAREST)


# Soldier sprites are made from the renders of our own models
# (tools/blender/soldiers.py writes them to renders/soldiers).
RENDERED = ROOT / "renders" / "soldiers"
SIZE, TOP, HIGH = 161, 15, 138      # render brought to this many pixels; rows kept


def _sprite(path):
    im = Image.open(path).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS)
    alpha = im.getchannel("A").point(lambda v: 255 if v > 110 else 0)
    rgb = im.convert("RGB").quantize(48, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")
    rgb.putalpha(alpha)
    return rgb.crop((0, TOP, SIZE, TOP + HIGH))


def character(look):
    """All the frames of one soldier: {frame letter: {rotation: image}}.

    Letters: A ready, B behind cover, C firing, D hit, E down, F G H I walk,
    J aiming, K L falling. Eight rotations each; the falls have one.
    """
    frames = {}
    for path in sorted(RENDERED.glob(f"{look}_*.png")):
        letter, rotation = path.stem[-2], int(path.stem[-1])
        frames.setdefault(letter, {})[rotation] = _sprite(path)
    assert len(frames) == 12, f"renders of {look} are missing: run tools/blender/soldiers.py"
    half = 4
    for f in frames.values():
        for im in f.values():
            box = im.getbbox()
            half = max(half, im.width // 2 - box[0], box[2] - im.width // 2)
    half = min(half + 2, SIZE // 2)
    out = {}
    for letter, f in frames.items():
        out[letter] = {}
        for r, im in f.items():
            cut = im.crop((SIZE // 2 - half, 0, SIZE // 2 + half, HIGH))
            if letter == "E":           # the body on the ground: only the rows it fills
                cut = cut.crop((0, cut.getbbox()[1], cut.width, HIGH))
            out[letter][r] = cut
    return out


def sheet(path, scale=3):
    """Every soldier's frames on one page, for review."""
    looks = ["trooper", "raider", "breacher", "marksman", "gunner", "pathfinder", "marine", "hellhawk"]
    sets = [character(look) for look in looks]
    w = max(im.width for c in sets for f in c.values() for im in f.values())
    cols = [(l, r) for l in "AFGHIJCBD" for r in (1, 2, 3, 5)] + [("K", 0), ("L", 0), ("E", 0)]
    page = Image.new("RGB", (len(cols) * w, len(sets) * HIGH), (60, 68, 60))
    for y, c in enumerate(sets):
        for x, (l, r) in enumerate(cols):
            im = c[l][r]
            page.paste(im, (x * w + (w - im.width) // 2, y * HIGH + HIGH - im.height), im)
    page.resize((page.width * scale // 2, page.height * scale // 2), Image.NEAREST).save(path)

if __name__ == "__main__":
    sheet(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "build" / "figures.png"), 2)
