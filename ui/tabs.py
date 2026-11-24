"""The chat window's tabs in HD (menu feppal, 64x64: a tab's body, texels 0-63 x 0-19, and its right end, 0-21 x 20-39;
the game draws the top 12 rows of each, squeezed across to 3/4). The two are one rounded button 86 texels wide, drawn
again at K times as the game's was made, in lines that follow the outline round its corners:
  the outline   a texel wide: dark round the corners, down the right and along the bottom, grey down the left
  the bevel     the next texel in: bright along the top and the left, dark on the right and at the bottom
  the face      a smooth surface (a low polynomial: the game's own light falling off to the right, without its dither)
The outline is a rounded rectangle, its corners' radii those that fit best; every line keeps its width and its sharp
edge round them. A line's shade on each side, and at each corner's middle, comes from the game's texels (least squares,
each texel the mean of its K x K pixels), joined smoothly round the corner. The game draws a tab without blending, all
that is not clear whole; the DLL blends its edge (TEXT_TABS in dll\hdui.c). The rest of the sheet (an On and Off and
input mode marks, not seen drawn) is the game's, enlarged.
usage: tabs.py <chattab.tex> <out.png>"""
import itertools, os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load
from icons128 import enlarged

K = 8
W, H = 86, 20
SOFT = 0.35                                 # texels: how soft a line's edge is
CORNER = 0.3                               # how far a corner's shade is held to its sides' (a few texels set it)

def grid(k):
    y, x = np.mgrid[0:H * k, 0:W * k]
    return (x + .5) / k, (y + .5) / k

ease = lambda t: t * t * (3 - 2 * t)

def shape(X, Y, r):
    """distance to the edge (inside positive) and the direction it faces; r: corner radii tl, tr, br, bl. Inside, the
    lines of one distance are the outline's own offsets, round about the same middle"""
    left, top = X < W / 2, Y < H / 2
    R = np.where(top, np.where(left, r[0], r[1]), np.where(left, r[3], r[2]))
    dx = np.minimum(X, W - X); dy = np.minimum(Y, H - Y)
    cx, cy = np.maximum(R - dx, 0), np.maximum(R - dy, 0)
    corner = (cx > 0) & (cy > 0)
    d = np.where(corner, R - np.hypot(cx, cy), np.minimum(dx, dy))
    nx = np.where(left, -1, 1) * np.where(corner, cx, np.where(dx <= dy, 1, 0)); ny = np.where(top, -1, 1) * np.where(corner, cy, np.where(dx <= dy, 0, 1))
    return d, np.arctan2(ny, nx) % (2 * np.pi)

NODES = {}                                  # (line, direction) -> its first term
def basis(X, Y, d, th):
    """the model's terms at each pixel"""
    out = []
    step = lambda e: ease(np.clip((d - e) / SOFT + .5, 0, 1))
    s1, s2 = step(1), step(2)
    a = th / (np.pi / 4)
    for line, w in enumerate((1 - s1, s1 - s2)):
        for i in range(8):
            NODES[line, i] = len(out)
            h = w * ease(np.clip(1 - np.minimum((a - i) % 8, (i - a) % 8), 0, 1))
            out.append(h)
            if i == 4: out += [h * (Y / H - .5)]                    # (the left side's by height: lighter at its top)
            if i in (2, 6): out += [h * (X / W - .5)]   # (the top's and bottom's along them)
    x, y = X / W - .5, Y / H - .5
    for i in range(5):
        for j in range(4):
            if i + j <= 4: out.append(s2 * x ** i * y ** j)
    return np.stack(out, -1)

def fit(L, A, r, k=K):
    X, Y = grid(k); d, th = shape(X, Y, r)
    cov = np.clip(d * k + .5, 0, 1)
    B = basis(X, Y, d, th)
    down = lambda v: v.reshape(H, k, W, k, -1).mean((1, 3))
    ca = down(cov)[..., 0]; Bd = down(B * cov[..., None]) / np.maximum(ca, 1e-6)[..., None]
    m = (A > .5) & (ca > .3)
    M = Bd[m]; lam = 1e-3 * np.eye(M.shape[1])
    for line in (0, 1):
        for i in (1, 3, 5, 7):
            q = np.zeros(M.shape[1]); q[NODES[line, i]] = 1; q[NODES[line, i - 1]] = q[NODES[line, (i + 1) % 8]] = -.5
            lam += CORNER * np.outer(q, q)
    c = np.linalg.solve(M.T @ M + lam, M.T @ L[m])
    e = float(np.abs(Bd @ c - L)[m].mean()) + 60 * float(np.abs(ca - A).mean())
    return e, c, cov, B

if __name__ == '__main__':
    p, _ = load(sys.argv[1])
    g = np.concatenate([p[0:20, 0:64], p[20:40, 0:22]], 1).astype(np.float64)
    L, A = g[..., :3].mean(-1), (g[..., 3] > 127).astype(float)
    best = min(((fit(L, A, r, 4)[0], r) for r in itertools.product((3, 3.5, 4), (3.5, 4, 4.5, 5), (4, 4.5, 5), (3, 3.5, 4))), key=lambda t: t[0])
    r = best[1]
    e, c, cov, B = fit(L, A, r)
    v = (B @ c).clip(g[..., :3].mean(-1)[A > .5].min(), np.percentile(L[A > .5], 99.5))   # (no darker or brighter than the game's)
    hd = enlarged(p, K).copy()
    img = np.dstack([v, v, v, cov * 255]).round().clip(0, 255).astype(np.uint8)
    hd[0:20 * K, 0:64 * K] = img[:, :64 * K]
    hd[20 * K:40 * K, 0:22 * K] = img[:, 64 * K:]
    Image.fromarray(hd, 'RGBA').save(sys.argv[2])
    print(f'chat tabs: corners {r}, shade off by {e:.1f} levels on average')
