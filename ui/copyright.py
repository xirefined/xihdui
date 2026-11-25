"""The copyright lines on the title screen's sheet ("titlwin", its top left corner, and again smaller on the right) in HD, in the
game's own face, Arial Black: each block's letters at one size (its width and height found), each letter at its own place, all
found where they agree best with the game's. The rest of the sheet is left as it is.
usage: copyright.py <titlwin.tex> <ariblk.ttf ...>   (prints how well they agree)"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROWS = ['© 2002 , SQUARE ENIX', 'CO., LTD. All Rights', 'Reserved. · -', '1 2 3 4 5 6 7 8 9 0 ,']
# (block: x0, x1, then each line's rows)
BLOCKS = [(0, 490, [(10, 54), (58, 102), (106, 150), (154, 198)]), (670, 1000, [(26, 50), (50, 74), (74, 98), (98, 122)])]
EM = 400

def glyph(font, ch):
    """(a letter's coverage drawn large, its left and top from the pen and the baseline)"""
    x0, y0, x1, y1 = font.getbbox(ch, anchor='ls')
    g = Image.new('L', (x1 - x0 + 8, y1 - y0 + 8))
    ImageDraw.Draw(g).text((4 - x0, 4 - y0), ch, 255, font=font, anchor='ls')
    return g, x0 - 4, y0 - 4

def put(dst, g, sx, sy, pen, base, k, n=8):
    """a letter added to dst (k times the sheet) at its pen and baseline (texels)"""
    im, gx, gy = g
    w, h = im.size
    x, y = (pen + gx * sx) * k, (base + gy * sy) * k
    ix, iy = int(np.floor(x)), int(np.floor(y))
    W, H = int(np.ceil(w * sx * k)) + 2, int(np.ceil(h * sy * k)) + 2
    # (sampled n times each way, then averaged)
    q = im.transform((W * n, H * n), Image.AFFINE, (1 / sx / k / n, 0, (ix - x) / sx / k, 0, 1 / sy / k / n, (iy - y) / sy / k), Image.BILINEAR)
    a = np.asarray(q, np.float32).reshape(H, n, W, n).mean((1, 3)) / 255
    y0, y1, x0, x1 = max(iy, 0), min(iy + H, dst.shape[0]), max(ix, 0), min(ix + W, dst.shape[1])
    if y1 > y0 and x1 > x0: dst[y0:y1, x0:x1] = np.maximum(dst[y0:y1, x0:x1], a[y0 - iy:y1 - iy, x0 - ix:x1 - ix])

def ink(v):
    e = np.diff(np.r_[0, (v > 0.25).astype(int), 0])
    return list(zip(np.where(e == 1)[0], np.where(e == -1)[0]))

def fit_block(cells, font):
    """(width and height of a font unit, each line's baseline, each letter's pen, what disagrees of the ink, the letters), in texels"""
    G = {c: glyph(font, c) for t in ROWS for c in t if c != ' '}
    box = lambda t: font.getbbox(t, anchor='ls')
    def err(i, sx, sy, base, pens, only=None, at=0):
        """how line i disagrees (or, only=j: about its letter j, when at the pen at)"""
        cell, t = cells[i], ROWS[i]
        a, b = 0, cell.shape[1]
        if only is not None:
            bx = box(t[only]); a, b = max(0, int(at + bx[0] * sx) - 4), min(b, int(at + bx[2] * sx) + 5)
        o = np.zeros((cell.shape[0], b - a), np.float32)
        for j, (c, p) in enumerate(zip(t, pens)):
            if c != ' ' and (only is None or abs(j - only) < 3): put(o, G[c], sx, sy, p - a, base, 1, 4)
        return float(((o - cell[:, a:b]) ** 2).sum())
    # a first size from the first line's last letter (an X: its ink's width and height)
    xs = ink(cells[0].max(0))[-1]; col = cells[0][:, xs[0]:xs[1]]; bx = box('X')
    sy, sx = col.max(1).sum() / (bx[3] - bx[1]), col.max(0).sum() / (bx[2] - bx[0])
    bases, pens = [], []
    for i, (cell, t) in enumerate(zip(cells, ROWS)):
        runs = ink(cell.max(0)); ws = [(m, w) for m, w in zip(np.cumsum([0] + [len(w) + 1 for w in t.split(' ')]), t.split(' '))]
        cut = sorted(sorted(range(len(runs) - 1), key=lambda n: runs[n][1] - runs[n + 1][0])[:len(ws) - 1])   # (the widest gaps)
        s, p = 0, [0.0] * len(t)
        for (at, w), e in zip(ws, cut + [len(runs) - 1]):
            a, b = runs[s][0], runs[e][1]; s = e + 1
            full = box(w); f = (b - a) / ((full[2] - full[0]) * sx) if len(w) > 1 else 1
            for j in range(len(w)): p[at + j] = a - box(w[0])[0] * sx + font.getlength(w[:j]) * sx * f
        pens.append(p)
        bases.append(min((err(i, sx, sy, b, p), b) for b in np.arange(cell.shape[0] * 0.3, cell.shape[0], 0.5))[1])
    def settle(step):
        for i, t in enumerate(ROWS):
            e = err(i, sx, sy, bases[i], pens[i])
            for s in (step, -step):
                while (f := err(i, sx, sy, bases[i] + s, pens[i])) < e: bases[i] += s; e = f
            for j, c in enumerate(t):
                if c == ' ': continue
                for s in (step, -step):
                    while True:
                        was = pens[i]; new = list(was); new[j] += s
                        if err(i, sx, sy, bases[i], new, j, was[j]) >= err(i, sx, sy, bases[i], was, j, was[j]): break
                        pens[i] = new
    total = lambda sx, sy: sum(err(i, sx, sy, b, p) for i, (b, p) in enumerate(zip(bases, pens)))
    for step in (1, 0.5, 0.25, 0.125):
        settle(step)
        for s in (0.02 * step, -0.02 * step):
            while total(sx * (1 + s), sy) < total(sx, sy): sx *= 1 + s
            while total(sx, sy * (1 + s)) < total(sx, sy): sy *= 1 + s
        settle(step)
    return sx, sy, bases, pens, total(sx, sy) / sum(float((c ** 2).sum()) for c in cells), G

def build(alpha, font_path, k):
    """(the lines' coverage at k times the sheet, each block's opacity and fit); alpha: the game's, 0-1"""
    font = ImageFont.truetype(font_path, EM, layout_engine=ImageFont.Layout.BASIC)
    out = np.zeros((alpha.shape[0] * k, alpha.shape[1] * k), np.float32); info = []
    for x0, x1, rows in BLOCKS:
        full = alpha[rows[0][0]:rows[-1][1], x0:x1]; op = float(full[full > 0.4].mean())
        sx, sy, bases, pens, e, G = fit_block([np.clip(alpha[a:b, x0:x1] / op, 0, 1) for a, b in rows], font)
        info.append(dict(size=(sx * EM, sy * EM), disagree=e, opacity=op))
        for (a, b), t, base, pp in zip(rows, ROWS, bases, pens):
            for c, p in zip(t, pp):
                if c != ' ': put(out, G[c], sx, sy, p + x0, base + a, k)
    return out, info

if __name__ == '__main__':
    from hud import load
    p, _ = load(sys.argv[1])
    for fp in sys.argv[2:]:
        o, e = build(p[..., 3].astype(np.float32) / 255, fp, 2)
        print(os.path.basename(fp), '; '.join('%.2f x %.2f, disagree %.4f' % (*i['size'], i['disagree']) for i in e), flush=True)
        if len(sys.argv) == 3: Image.fromarray((o[:400] * 255).astype(np.uint8)).save('copyright_test.png')
