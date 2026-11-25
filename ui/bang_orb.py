"""The nameplates' "!" in a glass ball (green and red: the nameplate icon sheet's texels 64-96 and 224-256, 64-96, and their
small cells), drawn anew: a dark glass ball with the game's light (a crescent just inside its edge, up and left, melting into
a wide grey sheen that ends in a curved line; black from the middle down; the light gathered at its edge low and right), and in
its middle the menus' own "!" (ui\\exclaim.py's, which is this icon's too, moved and enlarged), a rounded solid lit as the
question mark is (ui\\question_mark.py). Every light on the ball is a matter of its surface's direction, or it would look a disc.
Makes ui\\art\\orb_green_drawn.png and orb_red_drawn.png, used without the rendered ones (orb_green.png, orb_red.png:
ui\\blender_orb.py); kept in the repository: this is run again only to change them.
usage: bang_orb.py <ui\\art folder>"""
import os, sys
import numpy as np
from PIL import Image
import question_mark as q
from question_mark import GX, GY, K, N, blur, cover, normals, puffed, ramp, signed

here = os.path.dirname(os.path.abspath(__file__))
C, R = 16.0, 15.8                                          # the ball's middle and radius (texels of the 32-texel icon)
PLACE = (16.977, 15.634, 1.666, 1.628, .019)               # exclaim.png on the game's icon: its middle, its scale across and down, its lean
# the "!": dark, middle, bright, highlight
GREEN = (0, 104, 4), (6, 232, 14), (96, 255, 92), (230, 255, 225)
RED = (124, 1, 1), (248, 10, 8), (255, 92, 80), (255, 222, 214)
_e, _a = np.radians(q.CG['el']), np.radians(q.CG['az'])            # (the question mark's lamp)
LAMP = np.array([np.cos(_a) * np.cos(_e), np.sin(_a) * np.cos(_e), np.sin(_e)]); HALF_ = (LAMP + [0, 0, 1]) / np.linalg.norm(LAMP + [0, 0, 1])
SHEEN, CRESCENT, POOL, EDGE, UPPER = .25, .95, .36, 1.7, .6

def s(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def sm(x, lo, hi): return s((x - lo) / (hi - lo))
def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)

X, Y = (GX - C) / R, -(GY - C) / R
RR, TH = np.hypot(X, Y), np.degrees(np.arctan2(Y, X))
Z = np.sqrt(np.maximum(1 - np.minimum(RR, 1) ** 2, 0)); SURFACE = np.stack([X, Y, Z], -1)
def ang(a): a = np.array(a, float); return np.degrees(np.arccos((SURFACE @ (a / np.linalg.norm(a))).clip(-1, 1)))
def off(c): return (TH - c + 180) % 360 - 180
def lune(c, half, r0, th, k, inner=1.0, sharp=.008, dr=0., pw=1.6, skew=0.):
    """a light along the edge, tapering: its middle at c (degrees round), half its length, its outside at r0 (sharp), th deep (fading inward)"""
    u = off(c) / half; u = np.where(u < 0, u / (1 - skew), u / (1 + skew)); w = np.clip(1 - np.abs(u) ** pw, 0, 1)
    r = r0 + dr; d = (r - RR) / np.maximum(th * w ** .8, 1e-4)
    return k * w ** .55 * sm(r - RR, -sharp, sharp) * np.where(d > 0, np.exp(-np.abs(d) ** (1.15 * inner)), 1)
def rgb(fn, disp): return np.stack([fn(dr) for dr in (disp, 0, -disp)], -1)         # (each colour bent a little differently)

def ball():
    """the ball's light, linear: inside it, at its edge, and on it (in front of what is inside); how much the glass turns away"""
    turn = .30 + .70 * sm(Z, .08, .36)
    pool = POOL * np.exp(-(ang((.60, -.62, .50)) / 17) ** 2) * sm(RR, .62, .92)
    ring = .085 * sm(RR, .66, .95) ** 1.3 * (.30 + .70 * np.exp(-(ang((.45, -.75, .35)) / 62) ** 2) + .22 * np.exp(-(ang((.95, .15, .2)) / 40) ** 2))
    inside = (.0012 + .010 * sm(Y, -.05, .7))[..., None] * np.array([.85, .95, 1.15]) + (pool + ring)[..., None] * np.array([.96, 1, 1.03])
    low = Y - (.04 * X - .42 * (X + .10) ** 2)                    # (the sheen's lower end: bent as the ball's latitudes are)
    sheen = SHEEN * sm(low, -.13, .34) * sm(.36 - X + .30 * Y, -.16, .74) * sm(.955 - RR, -.02, .13) * (.45 + .55 * sm(Y * .72 - X * .70, -.05, .85))
    cres = lune(127, 60, .948, .10, CRESCENT * 1.02, pw=1.15, sharp=.018, inner=.95, skew=-.06) * sm(1 - np.abs(off(127)) / 62, 0, .45)
    cres = cres + lune(128, 74, .94, .26, CRESCENT * .15, pw=1.1, sharp=.05, inner=.9) * sm(1 - np.abs(off(128)) / 76, 0, .6)
    edge = rgb(lambda dr: lune(-46, 50, .978, .040, EDGE, dr=dr, pw=1.2) + lune(128, 44, .976, .022, UPPER, dr=dr, pw=1.2), .005)
    edge = edge + rgb(lambda dr: lune(183, 14, .974, .020, .28, dr=dr), .007) * np.array([1, .93, .70])
    edge = edge + rgb(lambda dr: lune(22, 16, .974, .020, .20, dr=dr), .007) * np.array([.8, .92, 1.15])
    edge = edge + (.045 * np.exp(-((RR - .985) / .008) ** 2))[..., None] * np.array([.85, .95, 1.1])
    return inside * turn[..., None], edge, (sheen + cres)[..., None] * np.array([.98, 1, 1.03]), turn

def outlines():
    """the "!"'s stem and dot (ui\\art\\exclaim.png: 32 a texel, where its middle is 4.8, 6.65) placed here, its middle at the ball's"""
    e = np.asarray(Image.open(os.path.join(here, 'art', 'exclaim.png')).convert('L'), float) / 255
    n = 2048; yy, xx = np.mgrid[0:n, 0:n]; x, y = (xx + .5) * 32 / n, (yy + .5) * 32 / n; cx, cy, kx, ky, lean = PLACE
    u, v = ((x - cx - lean * (cy - y)) / kx + 4.8) * 32 - .5, ((y - cy) / ky + 6.65) * 32 - .5; u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); m = np.zeros((n, n))
    for dv in (0, 1):
        for du in (0, 1):
            a, b = v0 + dv, u0 + du; ok = (a >= 0) & (b >= 0) & (a < e.shape[0]) & (b < e.shape[1])
            m[ok] += (e[a[ok], b[ok]] * (np.where(dv, v - v0, 1 - v + v0) * np.where(du, u - u0, 1 - u + u0))[ok])
    m = m > .5; rows = np.nonzero(m.any(1))[0]; out = []
    for part in np.split(rows, np.nonzero(np.diff(rows) > 1)[0] + 1):      # (row by row down one side and up the other, evenly spaced, a little smoothed)
        ys = list(part[::6]) + [part[-1]]; ends = [np.nonzero(m[r])[0][[0, -1]] for r in ys]
        p = np.array([(a, r) for (a, _), r in zip(ends, ys)][::-1] + [(b + 1, r) for (_, b), r in zip(ends, ys)], float); p = np.vstack([p, p[:1]])
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; w = np.linspace(0, L[-1], 401)[:-1]; p = np.stack([np.interp(w, L, p[:, i]) for i in (0, 1)], 1)
        k = np.exp(-(np.arange(-8, 9) / 3.) ** 2 / 2); k /= k.sum()
        out.append(np.stack([np.convolve(np.r_[p[-8:, i], p[:, i], p[:8, i]], k, 'valid') for i in (0, 1)], 1) * 32 / n)
    every = np.vstack(out); mid = (every.min(0) + every.max(0)) / 2
    return [p - mid + C for p in out]

def orb(hue, light, parts):
    """the picture (rgb, alpha) with the "!" in these colours; parts: its stem's and dot's distances and rounded heights"""
    inside, edge, front, turn = light; dk, md, br, hi = hue
    m_, col = np.zeros((N, N)), np.zeros((N, N, 3)); back = np.array([.62, .45, .64]); back /= np.linalg.norm(back)   # (light back up from the ball's bright edge)
    for d, h in parts:
        n = normals(h); t = s((n @ LAMP - q.CG['lo']) / (q.CG['hi'] - q.CG['lo']))
        c = ramp(t, [(0, dk), (.28, [(a + b) / 2 for a, b in zip(dk, md)]), (.55, md), (1, br)])
        c = c + (np.array(hi) - c).clip(0) * (.42 * np.clip(n @ HALF_, 0, 1) ** 34)[..., None]
        c = c + (np.array(br) - c).clip(0) * (.40 * s((n @ back - .55) / .45) * s(1 + (d + .05) / 1.1))[..., None]
        c = c * (1 - .38 * np.clip(1 + d / .17, 0, 1))[..., None]
        m = cover(d); col = col * (1 - m[..., None]) + c * m[..., None]; m_ = np.maximum(m_, m)
    M = m_[..., None]; tint = lin(np.array(md) / 255.)
    glow = blur(m_, 34) * .020 + .05 * np.exp(-(ang((.30, -.80, .5)) / 24) ** 2) * sm(RR, .66, .9) * turn     # (its colour in the glass, and gathered at the edge)
    behind = inside * (1 - .5 * blur(m_, 20) * (1 - m_))[..., None] + tint * glow[..., None]
    over = front * (1 - .30 * M) * (1 - M * .35 * (1 - col.max(-1, keepdims=True) / 255))                     # (the sheen over it, its shade kept pure)
    c = behind * (1 - M) + lin(col / 255) * M + over + edge
    c = srgb(np.minimum(c, 1)) * 255 * (1 - .85 * s(1 + (RR - 1) * R / .45))[..., None]
    return c, cover((RR - 1) * R)

if __name__ == '__main__':
    light = ball(); parts = [(d, blur(puffed(d < 0), 11)) for d in map(signed, outlines())]
    for name, hue in (('green', GREEN), ('red', RED)): q.cell(*orb(hue, light, parts)).save(os.path.join(sys.argv[1], f'orb_{name}_drawn.png'))
    print('orb_green_drawn.png and orb_red_drawn.png written')
