"""A mock scene (flat perspective, not the engine) to judge the look: sky, listening post, pines, soldiers."""
from pathlib import Path
import numpy as np
from PIL import Image
A = Path(__file__).resolve().parent.parent; t = lambda n: np.asarray(Image.open(A / 'textures' / (n + '.png')).convert('RGB')).astype(float); W, H, HZ, F = 640, 360, 170, 330.
out = np.zeros((H, W, 3)); z = np.full((H, W), 1e9); sky = t('CXSKY'); xs = np.arange(W); out[:HZ + 10] = sky[(np.arange(HZ + 10) + 226 - HZ).clip(0, 239)][:, (xs + 380) % 1024]
eye = 41.; gy = np.arange(HZ + 1, H); d = eye * F / (gy - HZ); g = t('CXGRASS'); fl = t('CXFLOOR'); mud = t('CXMUD')
for y, dd in zip(gy, d):
    wx = (xs - W / 2) * dd / F; u, v = (wx * 1).astype(int) % 128, int(dd) % 128; path = np.abs(wx + 30 - .12 * dd) < 70 + 8 * np.sin(dd / 23); out[y] = np.where(path[:, None], mud[v, u], g[v, u]); z[y] = dd
def shade(c, dd): return c * np.clip(1.25 - np.asarray(dd) / 900., .28, 1.15)[..., None]
out[HZ + 1:] = shade(out[HZ + 1:], z[HZ + 1:, :1])
def wall(x0, d0, x1, d1, h0, h1, tex):
    T = t(tex); a, b = W / 2 + x0 * F / d0, W / 2 + x1 * F / d1; L = np.hypot(x1 - x0, d1 - d0)
    for sx in range(max(0, int(np.ceil(a))), min(W, int(b) + 1)):
        s = (sx - a) / (b - a); q = 1 / ((1 - s) / d0 + s / d1); w = s / d1 * q; yt, yb = HZ + (eye - h1) * F / q, HZ + (eye - h0) * F / q
        for sy in range(max(0, int(yt)), min(H, int(yb))):
            if z[sy, sx] > q or sy <= HZ: v = h1 - (sy - yt) / (yb - yt) * (h1 - h0); out[sy, sx] = shade(T[int(h1 - v) % 128, int(w * L) % 128], q) * (.8 if d0 != d1 else 1); z[sy, sx] = q
wall(40, 560, 420, 560, 0, 128, 'CXWALL'); wall(40, 760, 40.1, 560, 0, 128, 'CXWALL2'); wall(150, 610, 330, 610, 128, 230, 'CXWALL2'); wall(40, 558, 420, 558, 120, 142, 'CXLEDGE'); wall(205, 556, 269, 556, 0, 96, 'CXSTEEL'); wall(-330, 700, -120, 640, 0, 80, 'CXCORR')
for x in (75, 120, 340, 385):                                                                             # lit windows
    a = int(W / 2 + x * F / 557); y = int(HZ + (eye - 96) * F / 557); out[y:y + 8, a:a + 15] = [226, 168, 74]; out[y:y + 8, a + 7] = [60, 48, 34]
def bill(f, x, dd, s=.5, flip=False, lit=1.):
    I = Image.open(A / 'sprites' / f); k = s * F / dd; w, h = int(I.width * k), int(I.height * k); I = I.resize((w, h), 0); a = np.asarray(I)[:, ::-1 if flip else 1]; X0, Y0 = int(W / 2 + x * F / dd - w / 2), int(HZ + eye * F / dd - h)
    for j in range(h):
        for i in range(w):
            if a[j, i, 3] and 0 <= X0 + i < W and 0 <= Y0 + j < H and z[Y0 + j, X0 + i] >= dd: out[Y0 + j, X0 + i] = shade(a[j, i, :3].astype(float), dd) * lit; z[Y0 + j, X0 + i] = dd
for f, x, dd in (('CXPNA0.png', -300, 520), ('CXPNB0.png', -380, 640), ('CXPNC0.png', -215, 560), ('CXPNA0.png', -150, 300), ('CXPNB0.png', 330, 420), ('CXPNA0.png', 210, 235), ('CXPNC0.png', -470, 760)): bill(f, x, dd, 1.05)
for f, x, dd in (('CXRI_0.png', 95, 480), ('CXOF_2.png', 40, 400), ('CXGT_0.png', -78, 250), ('CXNV_1.png', 92, 205), ('CXRI_1.png', 0, 290), ('CXHG_0.png', -20, 175)): bill(f, x, dd)
Image.fromarray(out.clip(0, 255).astype(np.uint8)).resize((W * 2, H * 2), 0).save(A / 'sheets' / 'mock_scene.png')
