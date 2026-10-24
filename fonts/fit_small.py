"""Fits each glyph of the small menu font to the game's own pixels: our HD glyph (small_render.Font) is reduced to the
game's resolution and compared with the game's fill, and a per-glyph width, weight and horizontal offset is searched
for the best match. Writes the fit (used by make_glyph_atlas.py through small_render) and a comparison sheet: the
game's pixels, ours before and after, each glyph's score.
usage: fit_small.py <small_font.json> <font spec> <out fit.json> <out sheet.png>   (font spec: small_render.parse_spec)"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from small_render import Font, parse_spec, uniform, char_of

R = 8                                   # render px per texel for the fit
# --keep-weight: only position and width are fitted; the font keeps its own weight (fitting the weight to the game's
# blocky pixels makes letters blobby: their holes fill in)
KEEP_WEIGHT = '--keep-weight' in sys.argv
if KEEP_WEIGHT: sys.argv.remove('--keep-weight')
# --width-only: only each letter's width (it stays centred on the game's, so the spacing stays even)
WIDTH_ONLY = '--width-only' in sys.argv
if WIDTH_ONLY: sys.argv.remove('--width-only')

def coverage(font, name, over):
    """our glyph's fill at the game's resolution (texels), placed in the game's fill box frame: (cov, x0, y0) where
    (x0, y0) is the texel of cov[0, 0] relative to the game's fill box"""
    font.over = {name: over}
    fill, ox, oy, sq, adv = font.glyph(name, 'game')
    g = font.S[name]
    fx, fy, fw, fh = g['fill']
    # the pen (ox, oy px in fill) sits at the game's ink left + sq texels, on the baseline
    pen_x = (g['ink'][0] + sq) - fx                      # texels from the fill box's left
    base_y = g['baseline'] - fy
    left = pen_x - ox / R; top = base_y - oy / R         # where fill[0, 0] lands, texels from the fill box
    # resample onto the texel grid
    lx, ty = int(np.floor(left)), int(np.floor(top))
    shift_x, shift_y = int(round((left - lx) * R)), int(round((top - ty) * R))
    H, W = fill.shape
    big = np.zeros((H + shift_y + R, W + shift_x + R), np.float32)
    big[shift_y:shift_y + H, shift_x:shift_x + W] = fill
    hh, ww = big.shape[0] // R, big.shape[1] // R
    cov = big[:hh * R, :ww * R].reshape(hh, R, ww, R).mean(axis=(1, 3))
    return cov, lx, ty

def score(font, name, over):
    g = font.S[name]
    m = np.array(g['mask'], np.float32)
    cov, x0, y0 = coverage(font, name, over)
    H, W = m.shape
    pad = 6
    A = np.zeros((H + 2 * pad, W + 2 * pad), np.float32); A[pad:pad + H, pad:pad + W] = m
    B = np.zeros_like(A)
    ys, xs = slice(max(0, y0 + pad), min(A.shape[0], y0 + pad + cov.shape[0])), slice(max(0, x0 + pad), min(A.shape[1], x0 + pad + cov.shape[1]))
    cy0, cx0 = ys.start - (y0 + pad), xs.start - (x0 + pad)
    B[ys, xs] = cov[cy0:cy0 + (ys.stop - ys.start), cx0:cx0 + (xs.stop - xs.start)]
    # soft agreement: coverage against the game's on/off texels (the pixel font is a hand-made rasterisation)
    inter = np.minimum(A, B).sum(); union = np.maximum(A, B).sum()
    return float(inter / max(union, 1e-6)), A, B

STEPS = {'dx': [0.25, 0.125, 0.0625], 'xscale': [0.06, 0.03, 0.015], 'weight': [0.08, 0.04, 0.02]}
LIMITS = {'dx': (-1.5, 1.5), 'xscale': (0.75, 1.45), 'weight': (-0.15, 0.6)}

def fit(font, name, base_weight):
    best = {'dx': 0.0, 'xscale': 1.0, 'weight': base_weight}
    bs, _, _ = score(font, name, best)
    for rnd in range(3):
        improved = True
        while improved:
            improved = False
            for k in (('xscale',) if WIDTH_ONLY else ('dx', 'xscale') if KEEP_WEIGHT else ('dx', 'xscale', 'weight')):
                for sgn in (1, -1):
                    c = dict(best); c[k] = min(max(c[k] + sgn * STEPS[k][rnd], LIMITS[k][0]), LIMITS[k][1])
                    s, _, _ = score(font, name, c)
                    if s > bs + 1e-4: best, bs, improved = c, s, True
    return best, bs

if __name__ == '__main__':
    S = json.load(open(sys.argv[1], encoding='utf-8'))
    path, o = parse_spec(sys.argv[2])
    font = Font(path, S, R, o.get('upright', 0.0), o.get('weight', 0.0), bool(o.get('fit', 1)), o.get('xs'))
    names = [n for n in S if uniform(n) and len(char_of(n)) == 1 and char_of(n).isalnum() and not n.startswith(('tiny', 'small'))]
    out, rows = {}, []
    for n in names:
        s0, A, B0 = score(font, n, {'dx': 0.0, 'xscale': 1.0, 'weight': font.weight})
        best, s1 = fit(font, n, font.weight)
        _, _, B1 = score(font, n, best)
        out[n] = {k: round(v, 4) for k, v in best.items()}; out[n]['score'] = round(s1, 3); out[n]['before'] = round(s0, 3)
        rows.append((n, A, B0, B1, s0, s1))
        print(f'{n}: {s0:.3f} -> {s1:.3f}  dx {best["dx"]:+.3f} xscale {best["xscale"]:.3f} weight {best["weight"]:.3f}', flush=True)
    font.over = {}
    json.dump(dict(font=sys.argv[2], glyphs=out), open(sys.argv[3], 'w', encoding='utf-8'), indent=1)
    print('mean %.3f -> %.3f' % (np.mean([r[4] for r in rows]), np.mean([r[5] for r in rows])))
    # sheet: per glyph, the game's pixels | ours before | ours after (each texel 10 px), score under
    K = 10; cw = 3 * (max(r[1].shape[1] for r in rows) * K + 6) + 10; ch = max(r[1].shape[0] for r in rows) * K + 30
    cols = 6
    img = Image.new('RGB', (cols * cw, ((len(rows) + cols - 1) // cols) * ch), (30, 30, 30))
    dr = ImageDraw.Draw(img)
    for i, (n, A, B0, B1, s0, s1) in enumerate(rows):
        x, y = (i % cols) * cw, (i // cols) * ch
        for j, M in enumerate((A, B0, B1)):
            t = Image.fromarray((np.clip(M, 0, 1) * 255).astype(np.uint8)).resize((M.shape[1] * K, M.shape[0] * K), Image.NEAREST)
            img.paste(t, (x + j * (A.shape[1] * K + 6), y))
        dr.text((x, y + A.shape[0] * K + 2), f'{n}  {s0:.2f} -> {s1:.2f}', fill=(255, 255, 0))
    img.save(sys.argv[4])
