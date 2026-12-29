"""Drawing board for pixel art at native size. Everything is placed by hand in sprite pixels: no scaling, no smoothing, no source image."""
from PIL import Image, ImageDraw
HEX = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
RAMPS = dict(                                    # dark to light, shadows lean blue, lights lean warm
    k=['07090d'], c=['0e1216', '171d1e', '232b28', '343f36', '4b5847', '68755b'], a=['10151b', '1c242b', '2d3840', '465560', '6b7d84', '9fb0ae'],
    g=['0c0e12', '1d2026', '363b43', '5f6871', '9aa5a9', 'd3dad4'], w=['2a1412', '52281b', '864726', 'b87438'], s=['3f2222', '7a4636', 'b17a59', 'dcab7e'], e=['0b2a18', '1c8a3c', '6cf06a', 'e2ffd0'], b=['3a2410', '8a5a1c', 'd9a03a', 'ffe08a'], r=['3a0d10', '7e1a1a', 'c23a28'])
class Board:
    def __init__(s, w, h): s.w, s.h = w, h; s.im = Image.new('RGBA', (w, h)); s.d = ImageDraw.Draw(s.im)
    def c(s, t): return HEX(RAMPS[t[0]][int(t[1:] or 0)]) + (255,)
    def P(s, t, *p): s.d.polygon(p, fill=s.c(t))
    def L(s, t, *p, w=1): s.d.line(p, fill=s.c(t), width=w)
    def D(s, t, *p):
        for q in p: s.im.putpixel(q, s.c(t))
    def outline(s, t='k'):
        a = s.im.copy(); A = a.load(); o = s.im.load()
        for y in range(s.h):
            for x in range(s.w):
                if A[x, y][3] == 0 and any(0 <= x + i < s.w and 0 <= y + j < s.h and A[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))): o[x, y] = s.c(t)
    def save(s, f): s.im.save(f)
def show(files, out, k=8, bg=(74, 82, 92)):
    I = [Image.open(f) for f in files]; S = Image.new('RGB', (sum(i.width * k + 24 for i in I) + 24, max(i.height for i in I) * k + 40), bg); x = 24
    for i in I: j = i.resize((i.width * k, i.height * k), 0); S.paste(j, (x, 20), j); S.paste(i, (x, 4), i) if k > 9 else None; x += j.width + 24
    S.save(out)
