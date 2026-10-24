"""The window title letters in HD: the game's menu2fon sheet at 4x, each title glyph ("Status", "Say", "Network"...)
drawn again in its own place from a font fitted to the game's pixels (fonts\\fit_small.py on fonts\\title_font.py's
glyphs: Rockwell Bold Italic scores best), with the game's white fill and dark one-texel outline; everything else on
the sheet (the PlayOnline logo, the job and race abbreviations) smoothly enlarged. The game keeps drawing titles its
own way, letter by letter; hdui binds this sheet in place of its own (tools\\build_textures.py).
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
        cx0, cy0, cx1, cy1 = ix * K, iy * K, (ix + iw) * K, (iy + ih) * K       # the cell the game samples
        # where ours lands: pen at the ink box's left (plus sq), on the row's baseline
        x0 = (ix + sq) * K - ox; y0 = g['baseline'] * K - oy
        ys_, xs_ = np.nonzero(ink > 0.02)
        M = 2                                            # the soft rim behind a letter needs this much room too
        L, R_, T, B = x0 + xs_.min() - M, x0 + xs_.max() + 1 + M, y0 + ys_.min() - M, y0 + ys_.max() + 1 + M
        # a letter that does not fit its cell is made smaller (not cut): uniformly, about its middle and its bottom
        # its width fitted so ink and rim fill its cell exactly (the game's spacing is in its cells: a letter narrower
        # than its cell would look padded), its height only made smaller if it does not fit
        ink_w, ink_h = R_ - L - 2 * M, B - T - 2 * M
        sxx = (cx1 - cx0 - 2 * M) / max(ink_w, 1)
        s = min(1.0, (cy1 - cy0) / (B - T))
        sxx = min(max(sxx, 0.8 * s), 1.25 * s)
        if abs(sxx - 1) > 0.01 or s < 0.999:
            h, w = fill.shape
            nh, nw = max(1, int(round(h * s))), max(1, int(round(w * sxx)))
            rs = lambda a: np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize((nw, nh), Image.LANCZOS), np.float32).clip(0, 1)
            midx, bot = (L + R_) / 2, B
            fill, ink = rs(fill), rs(ink)
            ys_, xs_ = np.nonzero(ink > 0.02)
            x0 = midx - (xs_.min() + xs_.max() + 1) / 2; y0 = bot - (ys_.max() + 1)
            L, R_, T, B = x0 + xs_.min() - M, x0 + xs_.max() + 1 + M, y0 + ys_.min() - M, y0 + ys_.max() + 1 + M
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
