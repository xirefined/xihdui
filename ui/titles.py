"""The window title letters in HD: the game's menu2fon sheet at 4x, each title glyph ("Status", "Say", "Network"...)
drawn again in its own place from a font fitted to the game's pixels (fonts\\fit_small.py on fonts\\title_font.py's
glyphs: Bookman Old Style Bold slanted scores best), with the game's white fill and dark one-texel outline; everything else on
the sheet (the PlayOnline logo, the job and race abbreviations) smoothly enlarged. The game keeps drawing titles its
own way, letter by letter; xihdui binds this sheet in place of its own (tools\\build_textures.py).
usage: titles.py <menu2fon.tex> <title_font.json> <font spec> <title fit.json> <out.png>"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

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
    rj = os.path.join(os.path.dirname(os.path.abspath(gj)), 'title_rects.json')
    RECTS = json.load(open(rj, encoding='utf-8')) if os.path.exists(rj) else {}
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
        cx0, cy0, cx1, cy1 = ix * K, iy * K, (ix + iw) * K, (iy + ih) * K       # the cell (the letter's ink box)
        # the box the game most often shows of this letter (title_rects.py; else its ink box): our letter, its soft rim
        # included, fills it, its width to the box's width, centred, standing on the box's bottom
        bx, by, bw, bh = RECTS.get(name, {}).get('common', g['ink'])
        bx0, by0, bx1, by1 = bx * K, by * K, (bx + bw) * K, (by + bh) * K
        M = 1                                            # the rim's room, inside the box
        ys_, xs_ = np.nonzero(ink > 0.02)
        iwp, ihp = xs_.max() + 1 - xs_.min(), ys_.max() + 1 - ys_.min()
        sy = 1.0                                          # every letter at the font's one size (the game's caps' height)
        sx = min(max((bx1 - bx0 - 2 * M) / iwp, 0.8 * sy), 1.7 * sy)
        h, w = fill.shape
        nh, nw = max(1, int(round(h * sy))), max(1, int(round(w * sx)))
        rs = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize((nw, nh), Image.LANCZOS), np.float32).clip(0, 1)
        fill, ink = rs(fill), rs(ink)
        ys_, xs_ = np.nonzero(ink > 0.02)
        x0 = (bx0 + bx1) / 2 - (xs_.min() + xs_.max() + 1) / 2
        y0 = g['baseline'] * K - oy                      # standing on the game's baseline
        L, R_, T, B = x0 + xs_.min() - M, x0 + xs_.max() + 1 + M, y0 + ys_.min() - M, y0 + ys_.max() + 1 + M
        cx0, cy0, cx1, cy1 = min(cx0, bx0), min(cy0, by0), max(cx1, bx1), max(cy1, by1)
        x0 += max(0, cx0 - L) - max(0, R_ - cx1); y0 += max(0, cy0 - T) - max(0, B - cy1)   # nudged inside
        x0, y0 = int(round(x0)), int(round(y0))
        # The game's letter goes; in its place a dark backing around ours (a thin soft rim around its outline, as the game's own letters have): the
        # title line the game draws under the whole title stays hidden near the letters, so it fades into them as in
        # the game (the game's own letter shape is not kept: where it differs from ours it would show)
        cell = (slice(cy0, cy1), slice(cx0, cx1))
        A[cell] = 0
        h, w = fill.shape
        ys, xs = slice(max(cy0, y0), min(cy1, y0 + h)), slice(max(cx0, x0), min(cx1, x0 + w))
        f = fill[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
        k = ink[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
        back = np.asarray(Image.fromarray((k * 255).astype(np.uint8), 'L').filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
        A[ys, xs] = np.maximum(A[ys, xs], back * AMAX * 0.6); C[ys, xs] = np.where((back > 0)[..., None], 0.06, C[ys, xs])
        a_new = k * AMAX
        lum_new = FILL * f + 0.08 * (1 - f)              # white fill, a dark outline as the game's
        keep = a_new >= A[ys, xs]
        C[ys, xs] = np.where(keep[..., None], lum_new[..., None], C[ys, xs])
        A[ys, xs] = np.maximum(a_new, A[ys, xs])
    img = np.dstack([C * 255, A[..., None] * 255]).clip(0, 255).round().astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(out)
    print(len([n for n in S if len(n) == 1]), 'title glyphs redrawn ->', out, img.shape[1], 'x', img.shape[0])
