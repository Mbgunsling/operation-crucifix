"""Cut the owner's reference renders out of their white ground and reduce them to game sprites.
112 px = one standing soldier (drawn at half scale in the game, twice classic Doom's resolution)."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
A = Path(__file__).resolve().parent.parent; REF = A.parent / 'refs'

def cut(path, bg=150, sat=26):
    """RGBA of the whole picture with ground and soft shadow removed; bright parts inside a figure stay."""
    im = np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
    hi, lo = im.max(2), im.min(2); light = (hi > bg) & (hi - lo < sat)
    lab, _ = nd.label(light); edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])); ground = np.isin(lab, edge[edge > 0])
    fig = nd.binary_opening(~ground, iterations=1) | (~ground & (hi < 90))
    lab, n = nd.label(fig); size = nd.sum(fig, lab, range(1, n + 1)); boxes = nd.find_objects(lab)
    out = []
    for i in range(n):
        if size[i] < fig.size * .012: continue
        m = nd.binary_closing(lab == i + 1, iterations=1); s = boxes[i]
        hl, hn = nd.label(m & (lo > 222) & (hi - lo < 14)); hs = nd.sum(m, hl, range(1, hn + 1)); m &= ~np.isin(hl, [k + 1 for k in range(hn) if hs[k] > 60])       # white seen through gaps
        y0, y1 = s[0].start, s[0].stop; low = np.zeros_like(m); low[y1 - int((y1 - y0) * .13):y1] = (y1 - y0) > 300; m &= ~(low & (lo > 84) & (hi - lo < sat))        # floor shadow between the boots
        m = nd.binary_erosion(m, iterations=1); l2, n2 = nd.label(m); m = l2 == 1 + int(np.argmax(nd.sum(m, l2, range(1, n2 + 1))))                                    # drop the light fringe and loose specks
        out.append((s[1].start, Image.fromarray(np.dstack([im.astype(np.uint8), (m * 255).astype(np.uint8)])[s])))
    return [p for _, p in sorted(out, key=lambda t: t[0])]

def grade(rgb, gamma=.62, gain=1.12, cool=(1.0, 1.0, 1.05)):
    """Lift near-black kit so it reads at night, keep the hue."""
    x = rgb / 255.; l = x.max(-1, keepdims=True).clip(1e-3); y = np.clip(l ** gamma * gain - .06, 0, 1)
    return np.clip(x / l * y * np.array(cool), 0, 1) * 255

def sprite(p, h, full=None, colours=28, gamma=.62):
    """full: height of the source figure that counts as h px (so a crouch stays shorter than a stand)."""
    k = h / (full or p.height); w, hh = max(1, round(p.width * k)), max(1, round(p.height * k))
    a = np.asarray(p).astype(float); al = a[..., 3:] / 255; pm = np.dstack([a[..., :3] * al, al * 255]).clip(0, 255).astype(np.uint8)
    s = np.asarray(Image.fromarray(pm).resize((w, hh), Image.BOX)).astype(float); m = s[..., 3] > 118
    rgb = grade((s[..., :3] / np.maximum(s[..., 3:] / 255, .02)).clip(0, 255), gamma)
    blur = np.asarray(Image.fromarray(rgb.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))).astype(float); rgb = (rgb + .75 * (rgb - blur)).clip(0, 255)
    rim = m & ~np.roll(m, 1, 0); rim[0] = m[0]; rgb[rim] = (rgb[rim] * 1.0 + np.array([26, 32, 42])).clip(0, 255)     # moonlight from above
    l = rgb.mean(-1, keepdims=True); d = rgb - l; vivid = (np.abs(d).max(-1) > 16); rgb = np.where(vivid[..., None], l + d * 1.5, rgb).clip(0, 255)
    px = rgb[m].astype(np.uint8); keep = rgb[m & vivid].astype(np.uint8); pal = Image.fromarray(np.concatenate([px, np.repeat(keep, 6, 0)])[None]).quantize(colours, Image.MEDIANCUT); q = np.asarray(pal.convert('RGB'))[0][:len(px)]
    out = np.zeros((hh, w, 4), np.uint8); out[m, :3] = q; out[m, 3] = 255; return Image.fromarray(out)

if __name__ == '__main__':
    J = {}
    for f, code in (('01_rifleman_helmet', 'CXRI'), ('02_officer_greatcoat', 'CXOF'), ('03_nightvision_commando', 'CXNV'), ('04_heavy_gunner', 'CXHG'), ('05_anthony_lehane', 'CXLE'), ('06_gasmask_trooper_g36', 'CXGT')):
        P = cut(REF / 'merczateers' / (f + '.webp')); full = max(p.height for p in P); J[code] = []
        for i, p in enumerate(P):
            s = sprite(p, 122 if code == 'CXHG' else 116, full); s.save(A / 'sprites' / f'{code}_{i}.png'); J[code].append(s.size)
        print(code, len(P), J[code])
    for f, code, n in (('05_mbr_classic_2007_actual', 'MBR', 128), ('06_an_mg_2007_actual', 'ANMG', 120)):
        P = cut(REF / 'alliance' / (f + '.png'), bg=170); p = max(P, key=lambda q: q.width); s = sprite(p, round(p.height * n / p.width), gamma=.5); s.save(A / 'sprites' / f'side_{code}.png'); print(code, len(P), s.size)
