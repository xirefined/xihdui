"""The nameplates' wakaba mark (the trial player's sign: the nameplate icon sheet's texels 160-192, 64-96), drawn anew, flat: the standard
mark (two halves, yellow and green, in a black outline; the halves meet with no line between them, and both run out through the
bottom point), laid on the cell as the game's is (leaning, in perspective: fitted to the game's outline), each half's colour a smooth
gradient fitted to the game's. Kept in the repository (ui/art/wakaba.png): this is run again only to change it.
usage: wakaba_icon.py <ui/art folder>"""
import os, sys
import numpy as np
from PIL import Image

# the mark upright, in its own units (960 x 1500, the mark 880 wide): its outline's outside (the sides, the top edges at 45 degrees meeting
# in the V, the bottom edges at 45 degrees meeting in the point; its top a little taller than the standard's, so its rounded points reach
# as far as the game's); the two halves inside it (40 in at the sides, about 57 at the top and in the V; below, thickening
# from 40 at the sides to 60 at the point); each half's strip, 20 wide, down the middle through the border, ending flush with its outside
OUTER = [(40, -145), (480, 295), (920, -145), (920, 1000), (480, 1440), (40, 1000)]
YEL = [(80, -20), (480, 380), (480, 1355), (80, 983)]
TEA = [(960 - x, y) for x, y in YEL]
BOTH = [(80, -20), (480, 380), (880, -20), (880, 983), (480, 1355), (80, 983)]
STRIP = 20
ROUND_OUT, ROUND_IN = 110, 70                       # (the corners' rounding: the outline's, the halves')
# the mark onto the cell (texels of its 32): a perspective, fitted to the game's outline, yellow and green
H = np.array([[0.015908, -0.016505, 17.422486], [0.015863, 0.016579, -1.662811], [-4.7e-05, 3e-06, 1.]])
# each half's colour: at the cell's top left corner, and its change per texel right and down (fitted to the game's, its contrast raised
# by 30%); the outline's black
YELLOW = ((253.7, 240.5, 16.6), (250.79, 243.13, 14.0), (-0.062, -0.374, 0.234), (0.246, 0.091, 0.01))
GREEN = ((18.8, 122.4, 98.7), (63.85, 121.72, 93.34), (-0.813, -0.056, -0.271), (-1.468, 0.08, 0.482))
CONTRAST, INK = 1.3, (12, 12, 14)

def sd_poly(P, X, Y):
    """distance to a polygon's outline (inside below 0)"""
    d = np.full(X.shape, 1e9); ins = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
        ex, ey = bx - ax, by - ay; w = (((X - ax) * ex + (Y - ay) * ey) / (ex * ex + ey * ey)).clip(0, 1); d = np.minimum(d, np.hypot(X - ax - w * ex, Y - ay - w * ey))
        if ey: ins ^= ((ay > Y) != (by > Y)) & (X < ex * (Y - ay) / ey + ax)
    return np.where(ins, -d, d)

def rounded(sd, rr, q):
    """coverage of a shape (its distance, on a grid q pixels a unit) with its convex corners rounded by rr: shrunk by rr, then grown by
    rr, so the concave corners stay sharp"""
    core = sd < -rr; e = core & ~(np.roll(core, 1, 0) & np.roll(core, -1, 0) & np.roll(core, 1, 1) & np.roll(core, -1, 1)); p = np.argwhere(e).astype(np.float32)
    near = np.abs(sd) < rr * 2 + 6; iy, ix = np.nonzero(near); d = np.full(len(iy), 1e9, np.float32)
    for i in range(0, len(p), 64): d = np.minimum(d, np.sqrt((iy[:, None] - p[i:i + 64, 0]) ** 2 + (ix[:, None] - p[i:i + 64, 1]) ** 2).min(-1))
    out = np.where(sd < 0, -1e9, 1e9).astype(np.float32); out[near] = np.where(core[near], -d, d) / q; out -= rr
    return np.clip(.5 - out * q, 0, 1)

def mark(n=512):
    """the cell, n pixels square (rgba)"""
    Q = .5; W_, H_ = int(960 * Q), int(1540 * Q); xx, yy = np.meshgrid((np.arange(W_) + .5) / Q, (np.arange(H_) + .5) / Q)
    ob = rounded(sd_poly(OUTER, xx, yy), ROUND_OUT, Q)
    cov = rounded(sd_poly(BOTH, xx, yy), ROUND_IN, Q); top = yy < 470                 # (the halves one shape, cut down the middle; each
    yl = np.where(xx < 480, np.where(top, rounded(sd_poly(YEL, xx, yy), ROUND_IN, Q), cov), 0)   #  rounded on its own only where they meet in the V)
    te = np.where(xx >= 480, np.where(top, rounded(sd_poly(TEA, xx, yy), ROUND_IN, Q), cov), 0)
    aa = lambda s: np.clip(.5 - s * Q, 0, 1)                                         # (the strips, after the rounding: narrower than it)
    tip = ob
    yl = np.maximum(np.minimum(yl, ob), np.minimum(aa(np.maximum(np.maximum(480 - STRIP - xx, xx - 480), 1250 - yy)), tip))
    te = np.maximum(np.minimum(te, ob), np.minimum(aa(np.maximum(np.maximum(480 - xx, xx - 480 - STRIP), 1250 - yy)), tip))
    up = Image.fromarray((np.dstack([ob, yl, te]) * 255).astype(np.uint8))
    S = n / 32; T = np.diag([Q, Q, 1]) @ np.linalg.inv(H) @ np.diag([1 / S, 1 / S, 1]); T /= T[2, 2]
    m = np.asarray(up.transform((n, n), Image.PERSPECTIVE, tuple(T.ravel()[:8]), Image.BICUBIC)).astype(float) / 255
    ob, yl, te = m[..., 0], m[..., 1], m[..., 2]
    X, Y = np.meshgrid((np.arange(n) + .5) / S, (np.arange(n) + .5) / S)
    def colour(c):
        mean, at0, dx, dy = (np.array(v, float) for v in c)
        return (mean + (at0 + dx * X[..., None] + dy * Y[..., None] - mean) * CONTRAST).clip(0, 255)
    rgb = np.array(INK, float) * np.ones((n, n, 3)); rgb = rgb * (1 - yl[..., None]) + colour(YELLOW) * yl[..., None]; rgb = rgb * (1 - te[..., None]) + colour(GREEN) * te[..., None]
    return np.dstack([rgb, np.maximum(ob, np.maximum(yl, te)) * 255]).clip(0, 255).round().astype(np.uint8)

if __name__ == '__main__':
    Image.fromarray(mark()).save(os.path.join(sys.argv[1], 'wakaba.png')); print('wakaba.png written')
