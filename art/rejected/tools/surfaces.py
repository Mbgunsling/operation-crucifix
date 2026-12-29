"""Map surfaces, 128 px and seamless: brutalist concrete, steel, forest ground, bark; night sky; pines. All computed, nothing sampled."""
from pathlib import Path
import numpy as np
from PIL import Image
T = Path(__file__).resolve().parent.parent / 'textures'; N = 128; R = np.random.default_rng(707)
def noise(p, n=N, m=None, sx=1, sy=1):
    m = m or n; f = np.hypot(np.fft.fftfreq(n)[:, None] * sy * n, np.fft.fftfreq(m)[None] * sx * m); f[0, 0] = 1
    z = np.fft.ifft2(np.fft.fft2(R.normal(size=(n, m))) / f ** p).real; z -= z.mean(); return z / z.std()
def save(name, rgb, col=24): Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).quantize(col, Image.MEDIANCUT, dither=0).convert('RGB').save(T / (name + '.png'))
Y, X = np.mgrid[0:N, 0:N]
def tint(v, c): return v[..., None] * np.array(c)
def light(h, k=9): return k * (h - np.roll(np.roll(h, 1, 0), 1, 1))
def concrete(base=104, stain=1.0):
    v = base + 7 * noise(1.2) + 4 * noise(.2) + 9 * noise(1.8); return v - stain * 11 * np.clip(noise(1.5, sy=.18), 0, 3)
def groove(v, lines, ax, w=2):
    c = Y if ax == 0 else X
    for q in lines: v = np.where((c - q) % N < w, v * .45, v); v = np.where((c - q - w) % N < 1, v * 1.25, v)
    return v
def holes(v, pts, r=3):
    for x, y in pts: d = np.hypot((X - x + 64) % N - 64, (Y - y + 64) % N - 64); v = np.where(d < r, v * .35, v); v = np.where((d >= r) & (d < r + 1) & (Y > y), v * 1.3, v)
    return v
W = [.97, 1.0, 1.0]
board = concrete(100) + 5 * np.sin(np.floor(Y / 16) * 2.4)                                                # board-marked wall
v = groove(board, range(0, 128, 16), 0, 1); v = groove(v, [0], 1); v = holes(v, [(24, 32), (104, 32), (24, 96), (104, 96)]); save('CXWALL', tint(v, W))
v = concrete(88, 1.8); v = groove(v, [0, 64], 0); v = groove(v, [0], 1); g = noise(1.6); v = np.where(g > 1.7, v * .62, v); rust = np.clip(noise(1.4, sy=.12), 0, 2)[..., None] * [15, 5, -4]; save('CXWALL2', tint(v, W) + rust)
v = 84 + 5 * noise(1) + 4 * noise(.1); v = groove(v, [0, 64], 0); v = groove(v, [0, 64], 1); save('CXFLOOR', tint(v, [1, 1.0, .96]))
v = 58 + 4 * noise(1.1) + 2 * noise(.1); v = groove(v, [0], 0, 3); v = groove(v, [0, 42, 85], 1, 2); save('CXCEIL', tint(v, [.96, 1, 1.05]))
v = concrete(92, .5)[..., None] * np.array(W); band = Y < 22; stripe = ((X + Y) % 32) < 16; wear = noise(1) > 1.1; v = np.where((band & ~wear)[..., None], np.where(stripe[..., None], [178, 132, 38], [38, 36, 34]) + 5 * noise(.5)[..., None], v); v[22:24] *= .4; save('CXLEDGE', v)
v = 74 + 5 * noise(1.2) + 3 * noise(.1, sy=.1); v = groove(v, [0], 0); v = groove(v, [0, 64], 1); v = holes(v, [(8 + 16 * i, y) for i in range(8) for y in (7, 121)], 2); ru = np.clip(noise(1.5) - .6, 0, 2)[..., None] * [34, 12, -8]; save('CXSTEEL', tint(v, [.92, 1, .9]) + ru)
v = 66 + 22 * np.sin(X / 128 * 2 * np.pi * 8) + 5 * noise(1); ru = np.clip(noise(1.5, sy=.3) - .3, 0, 2)[..., None] * [26, 8, -10]; save('CXCORR', tint(v, [.92, .98, 1]) + ru)
h = noise(1.1); m = noise(1.7); v = 44 + 9 * h + light(h, 6) + 5 * noise(0); c = np.where((m > .2)[..., None], tint(v, [.72, .92, .52]), tint(v, [1.05, .86, .62])); save('CXGRASS', c, 28)
h = noise(1.0, sy=.22); v = 46 + 13 * h + light(h, 7); save('CXBARK', tint(v, [1.0, .86, .72]))
v = 40 + 14 * noise(1.3) + light(noise(1.2), 4); save('CXMUD', tint(v, [1.06, .9, .74]))
# night sky, 1024 wide, wraps
H, L = 240, 1024; y = np.linspace(0, 1, H)[:, None, None]; sky = (1 - y) * np.array([9, 13, 27]) + y * np.array([44, 52, 62]); cl = noise(1.7, H, L, 1, .8) + 1.5 * y[..., 0] - .8; sky = sky + np.clip(cl, 0, 2.5)[..., None] * [11, 12, 15]
st = R.random((H, L)) > .9983; sky[st & (cl < 0)] = [170, 180, 190]; glow = np.exp(-((np.arange(L) - 700) / 95.) ** 2)[None, :] * y[..., 0] ** 5; sky += glow[..., None] * [120, 52, 18]
ang = np.arange(L) / L * 2 * np.pi; rid = 190 + 9 * np.sin(3 * ang) + 5 * np.sin(8 * ang + 1); yy = np.arange(H)[:, None]; sky = np.where((yy > rid[None])[..., None], [17, 23, 29], sky); tr = np.zeros(L) + 300
for x in range(0, L, 5):
    t = R.uniform(9, 26); hw = t * .2
    for dx in range(-6, 7): tr[(x + dx) % L] = min(tr[(x + dx) % L], 226 - t + abs(dx) * t / max(hw, 1))
sky = np.where((yy > tr[None])[..., None], [7, 10, 12], sky); Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).quantize(64, Image.MEDIANCUT, dither=0).convert('RGB').save(T / 'CXSKY.png')
# three pines, cut out, bottom centre is the foot
for n, (h, wd) in enumerate(((250, 104), (220, 90), (184, 84))):
    a = np.zeros((h, wd, 4), np.uint8); cx = wd // 2; tw = 4
    for yv in range(h): w = 2 + tw * yv // h; k = 34 + 14 * np.sin(np.arange(-w, w) * 1.1 + yv * .1) + R.normal(0, 5, 2 * w); a[yv, cx - w:cx + w, :3] = np.clip(k[:, None] * [1, .85, .7], 0, 255); a[yv, cx - w:cx + w, 3] = 255
    yb = 6
    while yb < h * .84:
        half = (yb / h) ** .8 * wd * .5 + 3
        for side in (-1, 1):
            ln = half * R.uniform(.72, 1.0)
            for i in np.arange(0, ln, .5):
                for d in range(int(2 + 6 * (1 - i / ln))):
                    xx, yv = int(cx + side * i), int(yb + i * .42 + d + R.integers(-1, 2))
                    if 0 <= xx < wd and yv < h: b = 30 + 20 * (d < 2) * (.4 + i / ln) + R.normal(0, 4); a[yv, xx] = [*np.clip(np.array([.62, .95, .72]) * b, 0, 255), 255]
        yb += R.uniform(5, 9)
    Image.fromarray(a).save(T.parent / 'sprites' / f'CXPN{"ABC"[n]}0.png')
print('surfaces', len(list(T.glob('*.png'))))
