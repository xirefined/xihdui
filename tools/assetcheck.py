"""How closely each HD asset matches the game's own, at the game's size: the HD image is reduced to the original's
size (premultiplied, box-averaged) and compared with it, texel by texel.
  shape   how much of the game's opaque area and ours overlap (intersection over union, alpha above half)
  alpha   the mean alpha difference where either is drawn, in levels (0-255)
  colour  the mean colour difference where both are opaque, in levels (premultiplied)
  score   one number for the lot (100 is the same picture): shape, less the alpha and colour differences
A region (x0,y0,x1,y1 in game texels) checks just that part (a piece drawn again; the rest of a sheet is only
enlarged). Writes <name>.png per asset beside the report: the game's, ours reduced, and their difference (x4).
usage: assetcheck.py <ref folder> <hd folder> <out folder> [name[:x0,y0,x1,y1] ...]   (default: every pair)"""
import os, sys, glob
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from textures import load

def reduce(hd, w, h):
    K = hd.shape[1] // w
    a = hd.astype(np.float32) / 255
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])[:h * K, :w * K]
    return pm.reshape(h, K, w, K, 4).mean((1, 3))

def check(ref_path, hd_path, region=None):
    p, fmt = load(ref_path)
    g = p.astype(np.float32) / 255
    amax = max(g[..., 3].max(), 1e-6)
    g = np.dstack([g[..., :3] * g[..., 3:4], g[..., 3:4]])
    hd = np.asarray(Image.open(hd_path).convert('RGBA'))
    o = reduce(hd, p.shape[1], p.shape[0])
    if region:
        x0, y0, x1, y1 = region
        g, o = g[y0:y1, x0:x1], o[y0:y1, x0:x1]
    ga, oa = g[..., 3] / amax, o[..., 3] / amax               # (at the game's alpha scale: 0x88 or 0xff is opaque)
    gs, os_ = ga > 0.5, oa > 0.5
    union = gs | os_
    shape = (gs & os_).sum() / max(union.sum(), 1)
    drawn = (ga > 0.02) | (oa > 0.02)
    alpha = np.abs(ga - oa)[drawn].mean() * 255 if drawn.any() else 0
    both = gs & os_
    gc = g[..., :3] / np.maximum(g[..., 3:4], 1e-6); oc = o[..., :3] / np.maximum(o[..., 3:4], 1e-6)
    colour = np.abs(gc - oc)[both].mean() * 255 if both.any() else 0
    score = 100 * shape - alpha * 0.25 - colour * 0.25
    return dict(shape=shape, alpha=alpha, colour=colour, score=score), g, o, amax

def picture(g, o, amax, path, scale):
    def comp(x):
        a = np.clip(x[..., 3:4] / amax, 0, 1)
        c = x[..., :3] / np.maximum(x[..., 3:4], 1e-6)
        yy, xx = np.mgrid[0:x.shape[0], 0:x.shape[1]]
        bg = np.where((((yy + xx) % 2) == 0)[..., None], 0.22, 0.30)
        return c * a + bg * (1 - a)
    d = np.clip(np.abs(comp(g) - comp(o)) * 4, 0, 1)
    im = np.concatenate([comp(g), np.ones((g.shape[0], 1, 3)), comp(o), np.ones((g.shape[0], 1, 3)), d], 1)
    im = np.repeat(np.repeat(im, scale, 0), scale, 1)
    Image.fromarray((im * 255).clip(0, 255).astype(np.uint8)).save(path)

if __name__ == '__main__':
    ref_dir, hd_dir, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    want = sys.argv[4:]
    jobs = []
    if want:
        for w in want:
            name, _, reg = w.partition(':')
            jobs.append((name, tuple(int(v) for v in reg.split(',')) if reg else None))
    else:
        jobs = [(os.path.splitext(os.path.basename(f))[0], None) for f in sorted(glob.glob(os.path.join(ref_dir, '*.tex')))
                if os.path.exists(os.path.join(hd_dir, os.path.splitext(os.path.basename(f))[0] + '.png'))]
    print('%-28s %6s %7s %7s %6s' % ('asset', 'shape', 'alpha', 'colour', 'score'))
    for name, reg in jobs:
        ref, hd = os.path.join(ref_dir, name + '.tex'), os.path.join(hd_dir, name + '.png')
        if not (os.path.exists(ref) and os.path.exists(hd)): print('%-28s missing' % name); continue
        r, g, o, amax = check(ref, hd, reg)
        label = name + ('@%d,%d,%d,%d' % reg if reg else '')
        print('%-28s %5.1f%% %7.1f %7.1f %6.1f' % (label, r['shape'] * 100, r['alpha'], r['colour'], r['score']))
        picture(g, o, amax, os.path.join(out, label.replace('@', '_').replace(',', '-') + '.png'), max(1, 256 // max(g.shape[:2])))
