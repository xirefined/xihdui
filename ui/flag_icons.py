"""The nameplates' three flags (the nameplate icon sheet's texels 192-224 and 224-256, 128-160: a tan pennant, a silver flag; and
0-32, 160-192: a gold flag, its end furled), drawn anew as cloth in the wind: each cloth an outline of points placed by hand, curves
through them (sharp where marked '!'), the whole placed on the game's cell by the asset check's fit (a scale and a shift); the
silver one's top and bottom one wave, the same wave shifted down, both its ends straight. The cloth hangs an even texel from its
pole, which is a round-ended rod lit across from the left. Each part takes the game's colour under it (a plane over the cell), the
cloth lightly shaded along its folds (light on the crests, darker in the troughs and on the gold's underside); a thin dark outline.
Kept in the repository (ui/art/flag_tan.png, flag_silver.png, flag_gold.png): this is run again only to change them.
usage: flag_icons.py <ustatshd.tex> <ui/art folder>"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

N = 512; S = N / 32; SS = 4; M = N * SS; Q = S * SS                 # (drawn four times larger, then reduced; Q: pixels per texel)
LINE = .5; GAP = 1.0                                                 # the outline's width, the cloth's gap from its pole (texels)
YY, XX = (np.mgrid[0:M, 0:M] + .5) / Q

def spline(pts, n=24):
    """an open Catmull-Rom curve through pts (centripetal), its ends' tangents along their chords"""
    P = [np.array(p, float) for p in pts]
    if len(P) == 2: return np.linspace(P[0], P[1], n)
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0; t1 = t0 + np.linalg.norm(p1 - p0) ** .5 + 1e-6; t2 = t1 + np.linalg.norm(p2 - p1) ** .5 + 1e-6; t3 = t2 + np.linalg.norm(p3 - p2) ** .5 + 1e-6
        for t in np.linspace(t1, t2, n, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-2]); return np.array(out)

def outline(spec):
    """a closed outline: the runs of points between sharp ones, each a smooth curve"""
    pts = [(tuple(float(v) for v in t.strip('!').split(',')) if isinstance(t, str) else t) for t in spec]
    sharp = [isinstance(t, str) for t in spec]; k = sharp.index(True)
    pts = pts[k:] + pts[:k] + [pts[k]]; sharp = sharp[k:] + sharp[:k] + [True]
    out, run = [], [pts[0]]
    for p, s in zip(pts[1:], sharp[1:]):
        run.append(p)
        if s: out.append(spline(run)[:-1]); run = [p]
    return np.vstack(out)

def canvas(): return Image.new('RGBA', (M, M), (0, 0, 0, 0))

def shrink(im):
    a = np.asarray(im).astype(float); pm = np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3:]])
    pm = pm.reshape(N, SS, N, SS, 4).mean((1, 3)); rgb = np.where(pm[..., 3:] > 0, pm[..., :3] * 255 / np.maximum(pm[..., 3:], 1e-6), 0)
    return rgb, pm[..., 3] / 255

def plane(game, cov):
    """the game's colour under a part: a plane over the cell, from the texels the part covers whole"""
    c = (cov.reshape(32, 16, 32, 16).min((1, 3)) > .99) & (game[..., 3] > 100)
    ys, xs = np.nonzero(c); col = game[ys, xs, :3]
    A = np.stack([np.ones(len(xs)), xs + .5, ys + .5], 1); k = np.linalg.lstsq(A, col, rcond=None)[0]; mean = col.mean(0)
    return lambda x, y: mean + (k[0] + k[1] * x[..., None] + k[2] * y[..., None] - mean) * 1.05

def part(game, pts, shade, ink, tint=1.0, base_pts=None):
    m = canvas(); ImageDraw.Draw(m).polygon([(x * Q, y * Q) for x, y in pts], fill=(255, 255, 255, 255))
    if base_pts is not None:                                         # (coloured as another part: the underside as the panel)
        bm = canvas(); ImageDraw.Draw(bm).polygon([(x * Q, y * Q) for x, y in base_pts], fill=(255, 255, 255, 255)); _, cov = shrink(bm)
    else: _, cov = shrink(m)
    col = (plane(game, cov)(XX, YY) * (shade(XX, YY) * tint)[..., None]).clip(0, 255)
    im = Image.fromarray(np.dstack([col, np.asarray(m)[..., 3:]]).astype(np.uint8), 'RGBA')
    ImageDraw.Draw(im).line([(x * Q, y * Q) for x, y in np.vstack([pts, pts[:1]])], fill=tuple(ink) + (255,), width=int(LINE * Q), joint='curve')
    return im

def pole(game, a, b, w, ink):
    """a round-ended rod: the game's colour along it (from its texels), lit across it from the left"""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); e = (b - a) / L; n = np.array([e[1], -e[0]])
    t = (XX - a[0]) * e[0] + (YY - a[1]) * e[1]; s = (XX - a[0]) * n[0] + (YY - a[1]) * n[1]
    d = np.hypot(s, np.maximum(-t, 0) + np.maximum(t - L, 0)) - w / 2
    ty, tx = (np.mgrid[0:32, 0:32] + .5)
    tt = (tx - a[0]) * e[0] + (ty - a[1]) * e[1]; st = (tx - a[0]) * n[0] + (ty - a[1]) * n[1]
    m = (np.abs(st) < w / 2 - .5) & (tt > 0) & (tt < L) & (game[..., 3] > 100)
    A = np.stack([np.ones(m.sum()), tt[m] / L], 1); k = np.linalg.lstsq(A, game[..., :3][m], rcond=None)[0]
    base = k[0] + k[1] * np.clip(t / L, .05, .95)[..., None]
    u = np.clip(s / (w / 2), -1, 1); u = -u if n[0] > 0 else u                  # (u -1 at the left side)
    lit = 1 + .30 * np.exp(-((u + .35) / .3) ** 2) - .22 * np.clip(u, 0, 1) ** 1.5
    col = (base * lit[..., None]).clip(0, 255)
    cov = np.clip(.5 - d * Q, 0, 1); inner = np.clip(.5 - (d + LINE) * Q, 0, 1)
    rgb = np.array(ink, float) * (1 - inner[..., None]) + col * inner[..., None]
    return Image.fromarray(np.dstack([rgb, cov * 255]).clip(0, 255).round().astype(np.uint8), 'RGBA')

def band(x, y, curve, soft):
    """0 above the curve (points, x rising), 1 below it, soft over `soft` units"""
    cx, cy = np.array(curve, float).T; return np.clip((y - np.interp(x, cx, cy)) / soft + .5, 0, 1)

def wave(x): return 12 - 4 * math.sin(2 * math.pi * (x - 14.5) / 62)      # (the silver flag's top edge; its bottom 58.5 lower)
SILVER_SPEC = (['17,%.2f!' % wave(17)] + [(round(17 + i * 74 / 24, 2), round(wave(17 + i * 74 / 24), 2)) for i in range(1, 24)]
               + ['91,%.2f!' % wave(91), '91,%.2f!' % (wave(91) + 58.5)]
               + [(round(17 + i * 74 / 24, 2), round(wave(17 + i * 74 / 24) + 58.5, 2)) for i in range(23, 0, -1)] + ['17,%.2f!' % (wave(17) + 58.5)])

# each flag in the units its points were placed in; p: those units to texels (scale, the height's own scale, shift) as fitted,
# the pole's width and where its foot ends (texels)
FLAGS = dict(
    tan=dict(cell=(192, 128), ink=(66, 40, 20), pole=((120, 24), (30, 500)),
             parts=[('cloth', ['148,36!', (172, 34), (200, 38), (226, 50), (250, 70), (270, 100), (286, 130), (300, 160), (315, 190), (332, 216),
                               (352, 235), '378,246!', (358, 256), (334, 268), (306, 270), (280, 262), (255, 250), (230, 237), (200, 230), (175, 233),
                               (150, 245), (126, 262), '102,275!'])],
             low=[(100, 262), (140, 228), (170, 200), (200, 190), (240, 193), (280, 210), (330, 238), (380, 250)],
             p=dict(s=.0775, sy=.815, dx=.8, dy=1.65, w=3.490625, bottom=30.0)),
    silver=dict(cell=(224, 128), ink=(58, 58, 66), pole=((13, 11), (13, 128)), parts=[('cloth', SILVER_SPEC)],
                p=dict(s=.305, sy=.88, dx=.7, dy=1.4, w=3.1, bottom=30.6)),
    gold=dict(cell=(0, 160), ink=(92, 72, 20), pole=((40, 52), (152, 500)),
              parts=[('tail', ['286,140!', (320, 143), (350, 141), '376,135!', '328,196!', '380,246!', (352, 258), (320, 266), (285, 270), (250, 268), '224,260!', '215,205!']),
                     ('under', ['215,205!', (250, 200), (282, 204), '301,213!', (302, 224), (290, 233), (262, 240), (238, 248), '224,257!']),
                     ('panel', ['62,44!', (100, 28), (140, 18), (180, 12), (220, 14), (255, 22), (273, 33), (281, 50), (286, 95), (291, 140), (296, 180),
                                '301,213!', (282, 204), (250, 200), (220, 203), (200, 206), (170, 213), (140, 222), '107,235!'])],
              p=dict(s=.06975, sy=.955, dx=1.25, dy=2.675, w=3.5, bottom=29.6)))

def flag(name, game):
    f = FLAGS[name]; p = f['p']; s, sy, dx, dy = p['s'], p['sy'], p['dx'], p['dy']
    T = lambda pts: np.array([(x * s + dx, y * s * sy + dy) for x, y in pts])
    pa, pb = f['pole']; A = T([pa])[0]; e = (T([pb])[0] - A) / np.linalg.norm(T([pb])[0] - A)
    B = A + e * (p['bottom'] - A[1]) / e[1]; n = np.array([e[1], -e[0]]); n = n if n[0] > 0 else -n
    layers = [(kind, T(outline(spec))) for kind, spec in f['parts']]
    att = [pts for kind, pts in layers if kind in ('cloth', 'panel')][0]
    shift = n * (GAP - (np.min([(q - A) @ n for q in att]) - p['w'] / 2))   # (the attached edge GAP from the pole)
    X = lambda x: (x - shift[0] - dx) / s
    panel = [pts + shift for kind, pts in layers if kind == 'panel']
    out = canvas(); out = Image.alpha_composite(out, pole(game, A, B, p['w'], f['ink']))
    for kind, pts in layers:
        pts = pts + shift
        if name == 'tan': sh = lambda x, y: 1 - .08 * band(X(x), (y - shift[1] - dy) / (s * sy), f['low'], 18)    # (the lower half in shade)
        elif name == 'silver': sh = lambda x, y: 1 + .07 * np.cos(2 * np.pi * (X(x) - 31) / 38) - .05 * np.clip(1 - (X(x) - 17) / 8, 0, 1)   # (crests, troughs)
        elif kind == 'panel': sh = lambda x, y: 1 - .08 * np.clip((X(x) - 205) / 50, 0, 1)                         # (its end turning away)
        elif kind == 'tail': sh = lambda x, y: 1 - .12 * np.clip(1 - (X(x) - 290) / 40, 0, 1)                     # (darker where it leaves the panel)
        else: sh = lambda x, y: np.ones_like(x)
        out = Image.alpha_composite(out, part(game, pts, sh, f['ink'], .86, panel[0]) if kind == 'under' else part(game, pts, sh, f['ink']))
    rgb, a = shrink(out)
    return Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).round().astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    sheet = load(sys.argv[1])[0].astype(float)
    for name, f in FLAGS.items():
        cx, cy = f['cell']; flag(name, sheet[cy:cy + 32, cx:cx + 32]).save(os.path.join(sys.argv[2], f'flag_{name}.png'))
    print('flag_tan.png, flag_silver.png and flag_gold.png written')
