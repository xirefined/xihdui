"""The title screen's logo (the sheet "titlwin", 1024x1024: the logo in rows 304-866; the rest of the sheet smoothly
enlarged, and its copyright lines drawn again in Arial Black, see copyright.py) in HD, from a larger one (ui\\art\\logo.png: Square Enix's, cut out by the project's owner). The picture is used as it
is: only scaled and laid on the game's own (found by the two opacities agreeing best), at the game's opacity.
usage: logo.py <titlwin.tex> <logo.png> <out.png> [ariblk.ttf]"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hud import load
import copyright

Y0, Y1, K = 304, 866, 2                                    # (the logo's rows on the sheet; the HD sheet's scale)

def soft(a, n):
    """a picture's opacity (0-1) at n texels across its box"""
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize(n, Image.BOX), np.float32) / 255

def fit(game, logo):
    """(scale x, scale y, x, y): the logo's pixels to the sheet's texels, where the two opacities agree best"""
    H, W = game.shape
    ys, xs = np.nonzero(game > 0.3); lys, lxs = np.nonzero(logo > 0.3)
    sx = (xs.max() - xs.min() + 1) / (lxs.max() - lxs.min() + 1); sy = (ys.max() - ys.min() + 1) / (lys.max() - lys.min() + 1)
    best = [sx, sy, xs.min() - lxs.min() * sx, ys.min() - lys.min() * sy]
    im = Image.fromarray((logo * 255).astype(np.uint8))
    def err(p):
        sx, sy, x, y = p                                   # (the logo reduced to the sheet, by area)
        q = im.transform((W * 2, H * 2), Image.AFFINE, (1 / sx / 2, 0, -x / sx, 0, 1 / sy / 2, -y / sy), Image.BILINEAR)
        a = np.asarray(q, np.float32).reshape(H, 2, W, 2).mean((1, 3)) / 255
        return float(((a - game) ** 2).mean())
    step = [0.01, 0.01, 4.0, 4.0]; e = err(best)
    while step[2] > 0.02:
        moved = False
        for i in range(4):
            for s in (1, -1):
                p = list(best); p[i] += s * step[i]
                if i < 2:                                  # (a scale changed about the picture's middle)
                    c = (logo.shape[1 - i]) / 2; p[2 + i] -= s * step[i] * c
                f = err(p)
                if f < e: best, e, moved = p, f, True
        if not moved: step = [v / 2 for v in step]
    return best, e

def build(tex, logo_png, letters=None):
    p, _ = load(tex); sheet = p.astype(np.float32) / 255
    logo = np.asarray(Image.open(logo_png).convert('RGBA'))
    ga = sheet[Y0:Y1, :, 3]
    op = float(ga[ga > 0.4].mean())                        # (the game's full opacity here, dithered: about a half, drawn doubled)
    game = np.clip(ga / op, 0, 1)
    (sx, sy, x, y), e = fit(game, logo[..., 3].astype(np.float32) / 255)
    a = logo.astype(np.float32) / 255
    H, W = (Y1 - Y0) * K, 1024 * K
    pm = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
    ov = 2                                                 # (sampled twice each way, then averaged: premultiplied)
    chans = [np.asarray(Image.fromarray(pm[..., i]).transform((W * ov, H * ov), Image.AFFINE, (1 / sx / K / ov, 0, -x / sx, 0, 1 / sy / K / ov, -y / sy), Image.BICUBIC)) for i in range(4)]
    pm = np.stack(chans, -1).reshape(H, ov, W, ov, 4).mean((1, 3)).clip(0, 1)
    A = pm[..., 3:]; rgb = np.where(A > 1e-4, pm[..., :3] / np.maximum(A, 1e-4), 0).clip(0, 1)
    up = np.asarray(Image.fromarray(p, 'RGBA').resize((1024 * K, 1024 * K), Image.BICUBIC)).copy()
    up[Y0 * K:Y1 * K] = (np.dstack([rgb, A * op]).clip(0, 1) * 255).round().astype(np.uint8)
    info = dict(scale=(sx, sy), at=(x, y), err=e, opacity=op)
    if letters:                                            # (the copyright lines' font: white at the game's opacity there)
        cov, info['copyright'] = copyright.build(sheet[..., 3], letters, K)
        for (x0, x1, rows), i in zip(copyright.BLOCKS, info['copyright']):
            r = np.s_[rows[0][0] * K:rows[-1][1] * K, x0 * K:x1 * K]
            up[r][..., :3] = 255; up[r][..., 3] = (cov[r] * i['opacity'] * 255).round().astype(np.uint8)
    return up, info

if __name__ == '__main__':
    out, info = build(*sys.argv[1:3], *sys.argv[4:5])
    Image.fromarray(out, 'RGBA').save(sys.argv[3])
    print('logo ->', sys.argv[3], info)
