"""The chat window's tabs in HD (menu feppal, 64x64: a tab's body, texels 0-63 x 0-19, and its right end, 0-21 x 20-39;
the game draws the top 12 rows of each, squeezed across to 3/4). The two are one rounded button 86 texels wide, drawn
again at K times from a model fitted to the game's texels:
  shape    a rounded rectangle, exact anti-aliased edges, each corner's radius the one that fits best
  shading  a bevel: the edge's shade at 0.5, 1.5 and 2.5 texels in, by the direction the edge faces (eight of them, the
           left side's also by height), joined smoothly; inside, a smooth surface (a low polynomial: the game's own
           light falling off to the right, without its dither)
fitted by least squares to the game's texels, each the mean of its K x K pixels. The rest of the sheet (an On and Off and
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
RINGS = (0.5, 1.5, 2.5)
CORNER = 0.3
TURN = 5.0                                  # texels: how wide the shading turns each corner

def grid(k):
    y, x = np.mgrid[0:H * k, 0:W * k]
    return (x + .5) / k, (y + .5) / k

def shape(X, Y, r):
    """distance to the edge (inside positive) and the direction it faces; r: corner radii tl, tr, br, bl"""
    left, top = X < W / 2, Y < H / 2
    R = np.where(top, np.where(left, r[0], r[1]), np.where(left, r[3], r[2]))
    dx = np.minimum(X, W - X); dy = np.minimum(Y, H - Y)
    cx, cy = np.maximum(R - dx, 0), np.maximum(R - dy, 0)
    corner = (cx > 0) & (cy > 0)
    d = np.where(corner, R - np.hypot(cx, cy), np.minimum(dx, dy))
    # (inside: lines of even shade round the corner on a wider curve, so none has a crease; the edge's own is kept)
    ex, ey = np.maximum(TURN - dx, 0), np.maximum(TURN - dy, 0)
    wide = np.where((ex > 0) & (ey > 0), TURN - np.hypot(ex, ey), np.minimum(dx, dy))
    t = np.clip(d / 2, 0, 1); t = t * t * (3 - 2 * t)
    inner = d + (np.maximum(wide, 0) - d) * t
    # the facing, turned smoothly round each corner
    c2 = (ex > 0) & (ey > 0)
    nx = np.where(left, -1, 1) * np.where(c2, ex, np.where(dx <= dy, 1, 0)); ny = np.where(top, -1, 1) * np.where(c2, ey, np.where(dx <= dy, 0, 1))
    return d, inner, np.arctan2(ny, nx) % (2 * np.pi)

def basis(X, Y, d, th):
    """the model's terms at each pixel"""
    out = []
    # rings: piecewise smooth in d through RINGS, the inside from the last
    xs = list(RINGS) + [3.5]
    dd = np.clip(d, xs[0], xs[-1])
    ease = lambda t: t * t * (3 - 2 * t)
    hats = [ease(np.clip(1 - np.abs(dd - x), 0, 1)) for x in xs]
    a = th / (np.pi / 4)
    for h in hats[:3]:
        for i in range(8):
            w = ease(np.clip(1 - np.minimum((a - i) % 8, (i - a) % 8), 0, 1))
            out.append(h * w)
            if i == 4: out.append(h * w * (Y / H - .5))         # the left side by height
            if i == 2: out.append(h * w * (X / W - .5))         # the bottom and top along their length
            if i == 6: out.append(h * w * (X / W - .5))
    x, y = X / W - .5, Y / H - .5
    for i in range(5):
        for j in range(4):
            if i + j <= 4: out.append(hats[3] * x ** i * y ** j)
    return np.stack(out, -1)

def fit(L, A, r, k=K):
    X, Y = grid(k); d, din, th = shape(X, Y, r)
    cov = np.clip(d * k + .5, 0, 1)
    B = basis(X, Y, din, th)
    down = lambda v: v.reshape(H, k, W, k, -1).mean((1, 3))
    ca = down(cov)[..., 0]; Bd = down(B * cov[..., None]) / np.maximum(ca, 1e-6)[..., None]
    m = (A > .5) & (ca > .3)
    M = Bd[m]; lam = 1e-3 * np.eye(M.shape[1])
    # (a corner's shade not far from between its two sides': a few texels alone would set it)
    at, n = {}, 0
    for k2 in range(3):
        for i in range(8): at[k2, i] = n; n += 1 + (i in (2, 4, 6))
    for k2 in range(3):
        for i in (1, 3, 5, 7):
            q = np.zeros(M.shape[1]); q[at[k2, i]] = 1; q[at[k2, i - 1]] = q[at[k2, (i + 1) % 8]] = -.5
            lam += CORNER * np.outer(q, q)
    c = np.linalg.solve(M.T @ M + lam, M.T @ L[m])
    e = float(np.abs(Bd @ c - L)[m].mean()) + 60 * float(np.abs(ca - A).mean())
    return e, c, cov, B

if __name__ == '__main__':
    p, _ = load(sys.argv[1])
    g = np.concatenate([p[0:20, 0:64], p[20:40, 0:22]], 1).astype(np.float64)
    L, A = g[..., :3].mean(-1), (g[..., 3] > 127).astype(float)
    best = min(((fit(L, A, r, 4)[0], r) for r in itertools.product((2.5, 3, 3.5), (3, 3.5, 4, 4.5), (3, 4, 5), (2.5, 3, 3.5))), key=lambda t: t[0])
    r = best[1]
    e, c, cov, B = fit(L, A, r)
    v = (B @ c).clip(0, 255)
    hd = enlarged(p, K).copy()
    img = np.dstack([v, v, v, cov * 255]).round().clip(0, 255).astype(np.uint8)
    hd[0:20 * K, 0:64 * K] = img[:, :64 * K]
    hd[20 * K:40 * K, 0:22 * K] = img[:, 64 * K:]
    Image.fromarray(hd, 'RGBA').save(sys.argv[2])
    print(f'chat tabs: corners {r}, shade off by {e:.1f} levels on average')
