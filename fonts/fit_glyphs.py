"""Per-letter fit of a font to FFXI's nameplate glyphs. The slant and stroke weight stay global (one font); each
letter gets its own horizontal scale (Square Enix squeezed wide letters into their cells), vertical scale and
sub-pixel position. The fit runs at 8x; the result is rendered again at 16x for the HD panels.
Writes glyph_fit.json and contact sheets: game / rebuilt at game size / rebuilt in HD.
usage: fit_glyphs.py <glyphs.json> <font> <slant> <weight_px> <outline_px> <out folder> [chars] [options]
options (defaults: the nameplate font):
  --caps <px>          cap height the font is sized to (19)
  --margin <h> <v>     the fill stays this far inside its cell, left/right and top/bottom (2.6 1.8)
  --gradient <t> <b>   fill brightness from the top of the fill to its bottom (0.98 0.98: flat)
  --outlum <l>         the outline's brightness, to tell fill from outline in the game's pixels (0.21)
  --prefix <p>         output names: glyph_fit<p>.json, hd4_cells<p>.npz, compare_all<p>_N.png
  --radius <px>        a fixed outline radius (default: the one that matches the game's ink mask best)"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

gj, fpath, sl, wpx, opx, outdir = sys.argv[1:7]
sl, wpx, opx = float(sl), float(wpx), float(opx)
rest = sys.argv[7:]
only = rest.pop(0) if rest and not rest[0].startswith('--') else None
def opt(name, n, default):
    if name not in rest: return default
    i = rest.index(name); v = rest[i + 1:i + 1 + n]
    return v[0] if n == 1 else v
CAPS = float(opt('--caps', 1, 19.0)); OUTLUM = float(opt('--outlum', 1, 0.21)); BG = 0.45
GRAD = [float(v) for v in opt('--gradient', 2, [0.98, 0.98])]
PREFIX = opt('--prefix', 1, '')
glyphs = json.load(open(gj, encoding='utf-8'))
# render canvas and text origin, in game pixels: room for the largest cell
CW = max(44, max(g['cell'][2] for g in glyphs.values()) * 2 + 30); CHT = max(44, max(g['cell'][3] for g in glyphs.values()) + 20)
DX, DY = 10, 4

fonts = {}
def font(S):
    if S not in fonts:
        f0 = ImageFont.truetype(fpath, 100)
        im = Image.new('L', (200, 200), 0); ImageDraw.Draw(im).text((20, 20), 'H', font=f0, fill=255)
        ys = np.nonzero(np.asarray(im).max(axis=1) > 127)[0]
        fonts[S] = ImageFont.truetype(fpath, int(round(100 * CAPS * S / (ys.max() - ys.min() + 1))))
    return fonts[S]

def render(ch, S, xs, ys):
    img = Image.new('L', (CW * S, CHT * S), 0)
    ImageDraw.Draw(img).text((DX * S, DY * S), ch, font=font(S), fill=255)
    X0, Y0 = CW * S / 2, (DY + 20) * S        # scale/shear about the middle of the baseline
    a, b = 1 / xs, sl / xs
    img = img.transform(img.size, Image.AFFINE, (a, b, X0 - a * X0 - b * Y0, 0, 1 / ys, Y0 - Y0 / ys), resample=Image.BILINEAR)
    k = int(round(wpx * S))
    if k > 0: img = img.filter(ImageFilter.MaxFilter(2 * k + 1))
    return np.asarray(img, np.float32) / 255

# the outlined letter must fit its cell: fill at least MARGIN game px from the left and right edges, VMARGIN from top
# and bottom (the nameplate sheet trims its outline there too, to about 2 px)
MARGIN, VMARGIN = (float(v) for v in opt('--margin', 2, [2.6, 1.8]))
PENALTY = 0.05 # score lost per game pixel of outline past a cell edge

def extents(hf):
    ys = np.nonzero(hf.max(axis=1) > 0.5)[0]; xs = np.nonzero(hf.max(axis=0) > 0.5)[0]
    return (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1) if len(ys) else (0, 0, 0, 0)

def score_at(t, hf, S, oy, ox, ext=None):
    h, w = t.shape
    if oy < 0 or ox < 0: return -1.0, None
    c = hf[oy:oy + h * S, ox:ox + w * S]
    if c.shape != (h * S, w * S): return -1.0, None
    sm = c.reshape(h, S, w, S).mean(axis=(1, 3))
    sc = 1 - np.abs(sm - t).sum() / (sm + t).sum()
    if ext is not None:   # Square Enix squeezed letters so the outline stays inside the cell; so do we
        top, bot, left, right = ext; m, v = MARGIN * S, VMARGIN * S
        over = (max(0, v - (top - oy)) + max(0, v - (oy + h * S - bot)) +
                max(0, m - (left - ox)) + max(0, m - (ox + w * S - right))) / S
        sc -= PENALTY * over
    return sc, sm

def place(t, hf, S, start=None):
    """best position of render hf over the game's fill t, to 1/S px: coarse half-pixel grid, then hill-climb"""
    ext = extents(hf)
    if start is None:
        yy, xx = np.nonzero(hf > 0.5); ty, tx = np.nonzero(t > 0.5)
        if not len(yy): return (0.0, 0, 0, None)
        by = int(round((yy.min() + yy.max() + 1) / 2 - (ty.min() + ty.max() + 1) / 2 * S))
        bx = int(round((xx.min() + xx.max() + 1) / 2 - (tx.min() + tx.max() + 1) / 2 * S))
        best = max(((score_at(t, hf, S, by + dy, bx + dx, ext)[0], by + dy, bx + dx)
                    for dy in range(-S, S + 1, S // 2) for dx in range(-S, S + 1, S // 2)), key=lambda r: r[0])
    else:
        best = (score_at(t, hf, S, *start, ext=ext)[0],) + tuple(start)
    step = max(1, S // 4)
    while True:
        cand = max(((score_at(t, hf, S, best[1] + dy, best[2] + dx, ext)[0], best[1] + dy, best[2] + dx)
                    for dy in (-step, 0, step) for dx in (-step, 0, step)), key=lambda r: r[0])
        if cand[0] > best[0]: best = cand
        elif step > 1: step //= 2
        else: break
    sc, sm = score_at(t, hf, S, best[1], best[2], ext)
    return sc, best[1], best[2], sm

def distance(fill, S):
    """exact distance (game px) from every pixel to the letter; the outline is a round pen of radius opx around it.
    Exact within the farthest any outline reaches (the radius searched up to, or --radius, half a game px more); past
    that only "far" (the outline and its checks never look there). The squared distance in whole pixels, by columns
    then rows (each column's to its nearest letter pixel, then the least over the columns near enough): the same
    numbers the old search over every pair gave (the float64 root of the least square), far faster"""
    m = fill > 0.5
    H, W = m.shape
    cap = int(np.ceil((max(MARGIN, VMARGIN, float(opt('--radius', 1, 0) or 0)) + 0.5) * S))
    BIG = 1 << 30
    ys = np.arange(H, dtype=np.int64)[:, None]
    up = np.maximum.accumulate(np.where(m, ys, -BIG), axis=0)                  # the nearest letter row above (or at)
    dn = np.minimum.accumulate(np.where(m, ys, 2 * BIG)[::-1], axis=0)[::-1]   # and below
    gv = np.minimum(ys - up, dn - ys)
    G = np.where(gv <= cap, gv * gv, BIG).astype(np.int64)
    D = G.copy()
    for dx in range(1, min(cap, W - 1) + 1):
        d2 = dx * dx
        np.minimum(D[:, dx:], G[:, :-dx] + d2, out=D[:, dx:])
        np.minimum(D[:, :-dx], G[:, dx:] + d2, out=D[:, :-dx])
    dist = np.where(D >= BIG, 1e9, np.sqrt(D.astype(np.float64)))
    return np.where(m, 0, dist) / S               # (float64, as the old search's were)

def outline(dist, r, soft):
    return np.clip((r - dist) / soft + 0.5, 0, 1)

def fit_one(ch):
    """one letter's fit (each letter on its own: run on all the cores at once); returns its fit, its tile and its line"""
    g = glyphs[ch]
    a = np.array(g['alpha']); lum = np.array(g['lum'])
    t = np.clip((lum - OUTLUM) / (min(GRAD) - OUTLUM), 0, 1) * a
    h, w = t.shape
    best = None
    for xs in np.arange(0.62, 1.13, 0.04):                     # coarse, at 4x
        for ys in (0.94, 0.97, 1.0, 1.03):
            sc = place(t, render(ch, 4, xs, ys), 4)[0]
            if best is None or sc > best[0]: best = (sc, xs, ys)
    _, xs0, ys0 = best
    for xs in np.arange(xs0 - 0.03, xs0 + 0.031, 0.01):        # fine, at 8x
        for ys in np.arange(ys0 - 0.015, ys0 + 0.016, 0.005):
            sc = place(t, render(ch, 8, xs, ys), 8)[0]
            if sc > best[0] or best[0] is None: best = (sc, xs, ys)
    _, xs, ys = best
    S = 16
    hf = render(ch, S, xs, ys)
    sc, oy, ox, sm = place(t, hf, S)
    hi_f = hf[oy:oy + h * S, ox:ox + w * S]
    fit = dict(score=round(float(sc), 4), xscale=round(float(xs), 3), yscale=round(float(ys), 3),
                    origin_px=[round(DY - oy / S, 4), round(DX - ox / S, 4)], cell=g['cell'])
    tile = [ch, sc, lum * a + BG * (1 - a), sm, hi_f, distance(hi_f, S), a, lum]
    line = f'{ch} {sc:.3f} xscale {xs:.2f} yscale {ys:.3f}'.encode('ascii', 'replace').decode()
    return fit, tile, line

if __name__ == '__main__':
    # (the letters on all the cores: each worker imports this file, so everything from here runs only once)
    import multiprocessing
    chars = [ch for ch in glyphs if not (only and ch not in only)]
    jobs = int(os.environ.get('XIHDUI_JOBS', '0')) or max(1, (os.cpu_count() or 1) - 2)
    if jobs > 1 and len(chars) > 8:
        with multiprocessing.Pool(jobs) as pool: results = pool.map(fit_one, chars, chunksize=1)
    else:
        results = [fit_one(ch) for ch in chars]
    fits, tiles = {}, []
    for ch, (fit, tile, line) in zip(chars, results):
        fits[ch] = fit; tiles.append(tile); print(line, flush=True)

    # The outline. The sheet's alpha is a hard mask: 0 or "opaque" (0x80, stored by DXT3 as 0x77/0x88), with no fading
    # edge; the anti-aliasing lives only in the colour, where the white fill blends into a dark outline. So: ink = within
    # radius r of the letter (a game pixel is ink when at least half of it is), colour = fill blended with OUTLUM.
    FILLUM = GRAD[0]
    def fill_lum(hi_f):
        """the fill's brightness per pixel: GRAD[0] at the top of the fill to GRAD[1] at its bottom"""
        rows = np.nonzero((hi_f > 0.5).any(axis=1))[0]
        if GRAD[0] == GRAD[1] or not len(rows): return np.full(hi_f.shape, GRAD[0], np.float32)
        t = np.clip((np.arange(hi_f.shape[0]) - rows.min()) / max(1, rows.max() - rows.min()), 0, 1)
        return (GRAD[0] + (GRAD[1] - GRAD[0]) * t)[:, None] * np.ones((1, hi_f.shape[1]), np.float32)
    gl = [np.array(glyphs[t[0]]['lum']) for t in tiles]
    OUTLUM = float(np.median(np.concatenate([l[(t[6] > 0.5) & (l < 0.5)] for t, l in zip(tiles, gl)])))
    def lo(m, h, w): return m.reshape(h, 16, w, 16).mean(axis=(1, 3))
    best = None
    RADIUS = opt('--radius', 1, None)   # a fixed outline radius instead of the search
    for r in ([float(RADIUS)] if RADIUS else np.arange(0.5, max(MARGIN, VMARGIN) + 0.001, 0.05)):
        agree = np.mean([((lo((t[5] <= r).astype(np.float32), *t[2].shape) >= 0.5) == (t[6] > 0.5)).mean() for t in tiles])
        if best is None or agree > best[0]: best = (agree, r)
    agree, opx = best
    print(f'outline: radius {opx:.2f} px (ink mask agrees on {agree:.1%} of pixels), colour {OUTLUM:.3f}, fill {FILLUM}')
    err, hd4 = [], {}
    for tl in tiles:
        ch, sc, game, sm, hi_f, d, a, lum = tl
        h, w = game.shape
        ink_lo = lo((d <= opx).astype(np.float32), h, w)
        A = (ink_lo >= 0.5).astype(np.float32)
        fl = fill_lum(hi_f); fl_lo = fl.reshape(h, 16, w, 16).mean(axis=(1, 3))
        col = (sm * fl_lo + np.maximum(ink_lo - sm, 0) * OUTLUM) / np.maximum(ink_lo, 1e-6)
        low = col * A + BG * (1 - A)
        ink_hi = np.clip((opx - d) * 16 + 0.5, 0, 1)                 # crisp edge, anti-aliased at the HD pixel
        hd = (hi_f * fl + (1 - hi_f) * OUTLUM) * ink_hi + BG * (1 - ink_hi)
        err.append(np.abs(low - game).mean())
        # the HD cell at 4x for the sheet builder: opacity and (un-premultiplied) brightness, 4x4 means of the 16x render
        a4 = ink_hi.reshape(h * 4, 4, w * 4, 4).mean(axis=(1, 3))
        p4 = (ink_hi * (hi_f * fl + (1 - hi_f) * OUTLUM)).reshape(h * 4, 4, w * 4, 4).mean(axis=(1, 3))
        hd4[ch] = (a4.astype(np.float32), (p4 / np.maximum(a4, 1e-6)).astype(np.float32))
        tl[3:] = [low, hd]
    print('mean abs error at game size %.4f (soft-ring model was 0.0507)' % np.mean(err))

    json.dump(dict(font=fpath, slant=sl, weight_px=wpx, outline=dict(radius_px=round(float(opx), 3), colour=round(OUTLUM, 3), fill=FILLUM, gradient=GRAD, alpha="hard mask, opaque = 0x80"), canvas=[CW, CHT, DX, DY], glyphs=fits),
              open(os.path.join(outdir, f'glyph_fit{PREFIX}.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('mean %.4f' % np.mean([f['score'] for f in fits.values()]))
    np.savez_compressed(os.path.join(outdir, f'hd4_cells{PREFIX}.npz'), chars=np.array(list(hd4)),
                        **{f'a{i}': v[0] for i, v in enumerate(hd4.values())}, **{f'l{i}': v[1] for i, v in enumerate(hd4.values())})

    # contact sheets: 12 letters per row; each letter = game (top), rebuilt at game size, rebuilt in HD
    Z = 8
    TW = (max(g['cell'][2] for g in glyphs.values()) + 2) * Z; TH = (max(g['cell'][3] for g in glyphs.values()) + 1) * Z
    PER = max(1, 2400 // (TW + 10))
    try: lab = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 22)
    except OSError: lab = ImageFont.load_default()
    def tile(m, h, w, smooth):
        im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
        return im.resize((w * Z, h * Z), Image.LANCZOS if smooth else Image.NEAREST)
    for part in range(0, len(tiles), 36):
        chunk = tiles[part:part + 36]
        nrow = (len(chunk) + PER - 1) // PER
        W = 100 + PER * (TW + 10); H = nrow * (3 * (TH + 8) + 44) + 10
        img = Image.new('L', (W, H), 30); dr = ImageDraw.Draw(img)
        for i, (ch, sc, game, low, hd, *_) in enumerate(chunk):
            r, c = divmod(i, PER)
            x = 100 + c * (TW + 10); y = 10 + r * (3 * (TH + 8) + 44)
            for k, (m, smooth) in enumerate(((game, False), (low, False), (hd, True))):
                img.paste(tile(m, *game.shape, smooth), (x, y + k * (TH + 8)))
            dr.text((x, y + 3 * (TH + 8)), f'{ch}   {sc:.2f}', font=lab, fill=200)
            if c == 0:
                for k, name in enumerate(('game', 'rebuilt', 'HD')):
                    dr.text((8, y + k * (TH + 8) + TH // 2 - 12), name, font=lab, fill=160)
        img.save(os.path.join(outdir, f'compare_all{PREFIX}_{part // 36 + 1}.png'))
