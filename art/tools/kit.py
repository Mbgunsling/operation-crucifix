"""Shared drawing board set-up: every coordinate is a sprite pixel measured on the owner's render. No outlines; edges by value; light from the upper left."""
import random; from pathlib import Path
from PIL import Image, ImageDraw
import px; from px import Board
A = Path(__file__).resolve().parent.parent
px.RAMPS.update(k=['08080a'], c=['0d0e0c', '151712', '1f211a', '2b2d24', '3a3c30', '4c4e40', '636454'], a=['0c0d0d', '161817', '212422', '2e312e', '3f433f', '555a54', '737870', '9ca096'], t=['0c0d0b', '181a16', '262923', '363a32', '494e44', '5f6558', '7a8071'],
    n=['0c0d0f', '14161a', '1d2024', '292d32', '383d43', '4a5056', '616870'], v=['0d0e10', '181b1e', '23272b', '31363b', '434a4f', '596166', '737c80'], g=['0a0b0c', '17191c', '24282b', '363b3f', '4e5559', '737b7e', 'a3a9a8'],
    s=['2e1e17', '553a2d', '80593f', 'a67b5e', 'c49b7c', 'd9b698'], w=['24130d', '45241a', '6b3a26', '8a5236'], b=['2c1d0e', '5a3d1c', '94692e', 'c79a52'], r=['331416', '642523', '8b3a34'], h=['8d9290', 'c2c6c0'], e=['0d3018', '1d7a3a', '56d874', 'c8ffd0'], q=['0f3440', '1f7f9c', '5cc4dc', 'c4eef4'], z=['3b2f27', '5a493c', '75604e', '8d7561'], m=['2a2f22', '414933', '5c664a', '7a8562'], f=['4a4d49', '6c706a', '8e928a'], j=['0b0b0d', '17171a', '26272b', '3a3c41'])
def board(w, h, ox=4, oy=3):
    B = Board(w, h); o = lambda p: tuple((x + ox, y + oy) for x, y in p)
    P = lambda t, *p: B.P(t, *o(p)); L = lambda t, *p, w=1: B.L(t, *o(p), w=w); D = lambda t, *p: B.D(t, *o(p))
    def weave(seed, n, *p, ramp='c'):
        m = Image.new('L', (w, h)); ImageDraw.Draw(m).polygon(o(p), fill=255); R = random.Random(seed); C = [px.HEX(x) for x in px.RAMPS[ramp]]
        for _ in range(n):
            x, y, q = R.randrange(w), R.randrange(h), R.choice((-1, -1, 1))
            for i, j in R.choice((((0, 0), (1, 0)), ((0, 0), (1, 0), (1, 1)), ((0, 0), (0, 1)), ((0, 0), (1, 0), (2, 0)))):
                if x + i < w and y + j < h and m.getpixel((x + i, y + j)):
                    c = B.im.getpixel((x + i, y + j))[:3]
                    if c in C: B.im.putpixel((x + i, y + j), C[max(0, min(6, C.index(c) + q))] + (255,))
    return B, P, L, D, weave
