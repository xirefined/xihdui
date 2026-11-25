"""The network window's arrow drawn anew, as docs\\CG_ICONS.md: a cone on a rod, their sizes fitted to the game's head and
shaft (the bright head, texels 18-30, 4-12; a shaft 10 by 4), made even where the game's are not: the head's back straight,
one corner radius, one faint dark outline all round. Lit from straight above (the game mirrors the picture for the lower
arrow: a light from the side would come from two sides). Grey, as the game's: the game tints it green. Opaque, as the
game's. The dark rings the game runs along the shaft are a picture of their own: the DLL moves them."""
import numpy as np

# texels of the arrow (21 by 8; its axis at y 0, the rod's end at x 0); the picture has a texel round it (PAD)
W, H, PAD = 21.0, 8.0, 1.0
ROD, HALF, BASE, TIP, END, ROUND = 2.0, 3.8, 9.6, 20.7, .35, .22     # the rod's half height, the head's, its back, its tip, the rod's end, corners
LINE, DARK, RIM = .4, .4, .3                                        # the outline's width and opacity, the soft dark inside the edge
RING_W, RING_H, RING, RING_DARK = 4.0, 4.0, .95, .42                 # a ring's picture (texels), its half width, how dark
FLAT = [(-1, .84), (-.1, .70), (.15, .62), (1, .34)]                 # the game's shades from top to bottom

def rounded(x, y, pts, r):
    """the distance to a convex polygon with corners of radius r, negative inside"""
    p = np.array(pts, float); e = np.roll(p, -1, 0) - p; e /= np.hypot(*e.T)[:, None]; nrm = np.stack([e[:, 1], -e[:, 0]], -1)
    nrm *= np.sign((nrm * (p - p.mean(0))).sum(1))[:, None]
    off = (nrm * p).sum(1) - r                                       # (each edge moved in by r, then the whole grown by r)
    v = np.array([np.linalg.solve(np.array([nrm[i - 1], nrm[i]]), [off[i - 1], off[i]]) for i in range(len(p))])
    far, inside = np.full(x.shape, 1e9), np.full(x.shape, -1e9)
    for a, b, n, o in zip(v, np.roll(v, -1, 0), nrm, off):
        w = b - a; t = (((x - a[0]) * w[0] + (y - a[1]) * w[1]) / (w @ w)).clip(0, 1)
        far = np.minimum(far, np.hypot(x - a[0] - t * w[0], y - a[1] - t * w[1])); inside = np.maximum(inside, n[0] * x + n[1] * y - o)
    return np.where(inside < 0, inside, far) - r

def soft(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def picture(w, h, cg=True, ss=4):
    """the arrow with its PAD, w by h pixels: grey and alpha (0-1). cg=False: the flat one"""
    yy, xx = np.mgrid[0:h * ss, 0:w * ss]
    x, y = (xx + .5) / (w * ss) * (W + 2 * PAD) - PAD, (yy + .5) / (h * ss) * (H + 2 * PAD) - PAD - H / 2
    head = rounded(x, y, [(BASE, -HALF), (TIP, 0), (BASE, HALF)], ROUND)
    rod = rounded(x, y, [(END, -ROD), (BASE + 2, -ROD), (BASE + 2, ROD), (END, ROD)], ROUND)
    inh, d = head < 0, np.minimum(head, rod); slope = HALF / (TIP - BASE)
    t = np.where(inh, y / np.maximum((TIP - x) * slope, 1e-3), y / ROD).clip(-1, 1)
    g = np.interp(t, *zip(*FLAT)) * np.where(inh, .94, .92)
    if cg:
        nz = np.sqrt(1 - t * t); n = np.stack([0 * t, t, nz], -1); e = np.radians(48.)
        L = np.array([0, -np.cos(e), np.sin(e)]); half = L + [0, 0, 1]; half /= np.linalg.norm(half)
        lit = soft((n @ L + .62) / 1.62)
        g = g * .3 + .7 * np.interp(lit, [0, .3, .68, 1], [.22, .42, .62, .72]) * np.where(inh, .99, .98)
        g = g + (1 - g) * np.where(inh, .16, .18) * (n @ half).clip(0, 1) ** 42          # (one soft highlight)
        own = np.where(inh, head, rod)
        g = g * (1 - .38 * (1 + own / RIM).clip(0, 1) ** 1.5)                             # (the form turning away at its edge)
        g = np.where(inh, g, g * (1 - .3 * np.exp(-np.maximum(head, 0) / .8)))            # (the head's shadow on the rod)
    g = np.where(inh, g, g * (1 - DARK * soft((LINE - head) / .12 + .5)))                 # (the head's outline, on the rod too)
    al, g = np.where(d < 0, 1., DARK * soft((LINE - d) / .12 + .5)), np.where(d < 0, g, 0)
    f = lambda v: v.reshape(h, ss, w, ss).mean((1, 3))
    A = f(al); return f(g * al) / np.maximum(A, 1e-6), A

def ring(w, h, ss=4):
    """a ring's picture: alpha (0-1) of a black drawn over the rod: the same from top to bottom, so the rod keeps its form
    and its width under it; soft at its sides"""
    yy, xx = np.mgrid[0:h * ss, 0:w * ss]; x, y = ((xx + .5) / (w * ss) - .5) * RING_W, ((yy + .5) / (h * ss) - .5) * RING_H
    a = RING_DARK * np.exp(-(x / RING) ** 4) * soft((ROD - .12 - np.abs(y)) / .24 + .5)
    return a.reshape(h, ss, w, ss).mean((1, 3))
