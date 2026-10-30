"""Two picture operations the letter scripts use often, in numpy, exact and much faster than the plain way:
  rank(img, size, kind)  Pillow's MaxFilter / MinFilter (a square size x size window), as a row pass then a column
                         pass (the square's max is the max of its rows' maxes); the same pixels, edges included
  sq_dist(mask, cap)     the squared distance in whole pixels from every pixel to the nearest True one, exact up to
                         cap pixels, BIG past that: each column's to its nearest, then the least over the columns near
                         enough (the separable form of the exact distance transform)"""
import numpy as np
from PIL import Image

BIG = 1 << 30

def rank(img, size, kind='max'):
    """img (a Pillow L or F picture) through a size x size max or min filter; size odd. Pillow pads with the edge's
    own pixels, as here"""
    r = size // 2
    if r <= 0: return img.copy()
    a = np.asarray(img)
    op = np.maximum if kind == 'max' else np.minimum
    p = np.pad(a, r, mode='edge')
    h, w = a.shape
    row = p[:, 0:w].copy()                        # across: each pixel's window of its row
    for d in range(1, 2 * r + 1): op(row, p[:, d:d + w], out=row)
    out = row[0:h].copy()                         # then down
    for d in range(1, 2 * r + 1): op(out, row[d:d + h], out=out)
    return Image.fromarray(out, img.mode)

def sq_dist(m, cap):
    """m: a boolean picture. Each pixel's squared distance to the nearest True pixel (0 on one), exact where it is
    at most cap (pixels), BIG beyond"""
    H, W = m.shape
    ys = np.arange(H, dtype=np.int64)[:, None]
    up = np.maximum.accumulate(np.where(m, ys, -BIG), axis=0)                  # the nearest True row above (or at)
    dn = np.minimum.accumulate(np.where(m, ys, 2 * BIG)[::-1], axis=0)[::-1]   # and below
    gv = np.minimum(ys - up, dn - ys)
    G = np.where(gv <= cap, gv * gv, BIG).astype(np.int64)
    D = G.copy()
    for dx in range(1, min(int(cap), W - 1) + 1):
        d2 = dx * dx
        np.minimum(D[:, dx:], G[:, :-dx] + d2, out=D[:, dx:])
        np.minimum(D[:, :-dx], G[:, dx:] + d2, out=D[:, :-dx])
    return D
