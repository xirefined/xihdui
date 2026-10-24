"""The window title letters in HD: the game's menu2fon sheet at 4x, each title glyph ("Status", "Say", "Network"...)
drawn again in its own place from a font fitted to the game's pixels (fonts\\fit_small.py on fonts\\title_font.py's
glyphs: Rockwell Bold Italic scores best), with the game's white fill and dark one-texel outline; everything else on
the sheet (the PlayOnline logo, the job and race abbreviations) smoothly enlarged. The game keeps drawing titles its
own way, letter by letter; hdui binds this sheet in place of its own (tools\\build_textures.py).
usage: titles.py <menu2fon.tex> <title_font.json> <font spec> <title fit.json> <out.png>"""
import json, os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
sys.path.insert(0, os.path.join(here, '..', 'fonts'))
from textures import load
from small_render import Font, parse_spec, ink_of

K = 4                                   # HD pixels per texel

def enlarge(p):
    """the sheet at K times, bilinear as the game samples it (a sharper filter overshoots to dark at the edges of the\n    glow pieces the title lines are drawn from), colour premultiplied (no dark fringes from transparent texels)"""
    a = p[..., 3].astype(np.float32) / 255
    big = lambda ch: np.asarray(Image.fromarray(ch.astype(np.float32), 'F').resize((p.shape[1] * K, p.shape[0] * K), Image.BILINEAR), np.float32)
    A = np.clip(big(a), 0, 1)
    C = np.stack([big(p[..., c] / 255 * a) for c in range(3)], -1) / np.maximum(A, 1e-3)[..., None]
    return np.clip(C, 0, 1), A

if __name__ == '__main__':
    ref, gj, spec, fitj, out = sys.argv[1:6]
    p, kind = load(ref)
    S = json.load(open(gj, encoding='utf-8'))
    path, o = parse_spec(spec)
    font = Font(path, S, K, o.get('upright', 0.0), o.get('weight', 0.0), bool(o.get('fit', 1)), o.get('xs'))
    font.over = json.load(open(fitj, encoding='utf-8'))['glyphs']
    C, A = enlarge(p)
    # the glyphs' own colours on the game's sheet: fill and outline brightness, and the opaque alpha
    lum = p[..., :3].mean(-1) / 255
    fills = [lum[g['fill'][1] + y, g['fill'][0] + x] for g in S.values() for y, row in enumerate(g['mask']) for x, v in enumerate(row) if v]
    FILL = float(np.median(fills))
    AMAX = float(p[..., 3].max()) / 255
    for name, g in S.items():
        if len(name) != 1: continue
        ix, iy, iw, ih = g['ink']
        fill, ox, oy, sq, adv = font.glyph(name, 'game')
        ink = ink_of(fill, K * 1.0)
        # clear the game's glyph, then draw ours with its pen at the ink box's left (plus sq) on the row's baseline
        A[iy * K:(iy + ih) * K, ix * K:(ix + iw) * K] = 0
        x0 = int(round((ix + sq) * K - ox)); y0 = int(round(g['baseline'] * K - oy))
        h, w = fill.shape
        ys, xs = slice(max(0, y0), min(A.shape[0], y0 + h)), slice(max(0, x0), min(A.shape[1], x0 + w))
        f = fill[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
        k = ink[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
        # only inside the letter's own cell: the game samples exactly that, and a neighbour's would show at its edge
        cy0, cx0 = iy * K - ys.start, ix * K - xs.start
        inside = np.zeros_like(k)
        inside[max(0, cy0):max(0, cy0 + ih * K), max(0, cx0):max(0, cx0 + iw * K)] = 1
        k = k * inside; f = f * inside
        a_new = k * AMAX
        lum_new = FILL * f + 0.08 * (1 - f)              # white fill, a dark outline as the game's
        keep = a_new > A[ys, xs]
        A[ys, xs] = np.where(keep, a_new, A[ys, xs])
        C[ys, xs] = np.where(keep[..., None], lum_new[..., None], C[ys, xs])
    img = np.dstack([C * 255, A[..., None] * 255]).clip(0, 255).round().astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(out)
    print(len([n for n in S if len(n) == 1]), 'title glyphs redrawn ->', out, img.shape[1], 'x', img.shape[0])
