"""The nameplates' plain balls (the pale stone ball, the white ball, the white bead, the white ball with a red triangle), in
HD: the bar caps' soft metal ball (ui/art/metal_ball.png) in each game ball's colour (hud.sphere_ball), with
  the pale ball: a fine granite mottle over it, and the game ball's own light and shade (its brightness, smoothed so its
                 speckle is gone), inside its rim
  the red triangle: the GM sign's triangle and red (gm_sign.py), in the game's triangle's box, a thin see-through dark
                 round it, a little lighter toward its top
Made by the build, from the game's cells; used by gm_sign.py (the nameplate sheet) and icons128.py (the small icon sheet)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

here = os.path.dirname(os.path.abspath(__file__))
MOTTLE = .14                                            # the granite mottle's strength (its light and dark flecks)
TRI_BOX = ((3.5, 4.0), (11.7, 11.0))                    # the game's red triangle's box, in the 16-texel cell
_METAL = None

def metal():
    global _METAL
    if _METAL is None: _METAL = np.asarray(Image.open(os.path.join(here, 'art', 'metal_ball.png')).convert('RGBA')).astype(np.float32) / 255
    return _METAL

def noise(n, seed, octaves, base):
    """smooth value noise, n square, mean 0 and spread 1 (seeded: the same every build)"""
    rng = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); amp, tot = 1.0, 0
    for o in range(octaves):
        r = base * 2 ** o; grid = rng.random((r + 1, r + 1)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(grid, 'F').resize((n, n), Image.BICUBIC)); tot += amp; amp *= .5
    out /= tot; return (out - out.mean()) / (out.std() + 1e-6)

def blur(a, s):
    r = int(3 * s) + 1; t = np.arange(-r, r + 1); k = np.exp(-t * t / (2 * s * s)); k /= k.sum(); p = np.pad(a, r, mode='edge')
    p = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, p); return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, p)

def rim(n, d):
    """the ball's rim (0 inside, 1 on it), as hud.sphere_ball draws it"""
    S = n / d; X, Y = np.meshgrid((np.arange(n) + .5) / S, (np.arange(n) + .5) / S)
    inside = (d - 2 * .35) / 2 - np.hypot(X - d / 2, Y - d / 2); w = max(.3, d / 32)
    e = np.clip(1 - (inside - .25 * w) / (.75 * w), 0, 1); return (e * e * (3 - 2 * e))[..., None]

def pale(c, px):
    """the pale stone ball: c the game's cell (0-1 rgba), px pixels square"""
    from hud import sphere_ball
    d = c.shape[0]; b = sphere_ball(c, px // d, d, picture=metal())
    a = c[..., 3] > .5 * c[..., 3].max(); lum = c[..., :3].mean(-1); mid = float(np.median(lum[a]))
    L = blur(np.where(a, lum, mid), 1.2)                                   # (its light and shade, the speckle smoothed away)
    L = np.asarray(Image.fromarray(L.astype(np.float32), 'F').resize((px, px), Image.BICUBIC)) / mid
    own = b[..., :3].mean(-1); own = own / max(float(np.median(own[b[..., 3] > .3])), 1e-3)
    m = (1 + MOTTLE * np.clip(.6 * noise(px, 5, 4, 14) + .4 * noise(px, 8, 2, 40), -2.5, 2.5) / 2.5)
    lit = (b[..., :3] * (L / np.maximum(own, 1e-3) * m)[..., None]).clip(0, 1)
    e = rim(px, d); out = b.copy(); out[..., :3] = lit * (1 - e) + b[..., :3] * e
    return out

def white(c, px):
    from hud import sphere_ball
    d = c.shape[0]; return sphere_ball(c, px // d, d, picture=metal())

def triangle(c, px, gm):
    """the white ball with the GM sign's red triangle; gm: the sheet's GM cell (uint8 rgba)"""
    from hud import sphere_ball
    import gm_sign
    d = c.shape[0]; red = c[..., 0] > c[..., 1] + .2; src = c.copy(); src[red, 3] = 0
    b = sphere_ball(c, px // d, d, colours=src, picture=metal())            # (the ball in its white, not its red)
    _, gred, _ = gm_sign.colours(gm); gred = np.array(gred, np.float32) / 255
    T = np.array(gm_sign.TRIANGLE); lo, hi = T.min(0), T.max(0); b0, b1 = (np.array(v) * d / 16 for v in TRI_BOX)
    pts = b0 + (T - lo) / (hi - lo) * (b1 - b0); f = px * 4 / d
    m = Image.new('L', (px * 4, px * 4), 0); ImageDraw.Draw(m).polygon([tuple(p * f) for p in pts], fill=255)
    t = np.asarray(m.resize((px, px), Image.LANCZOS)).astype(np.float32)[..., None] / 255
    r = max(1, int(.12 * f * 16 / d)); ring = np.clip(np.asarray(m.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.GaussianBlur(r * .6)).resize((px, px), Image.LANCZOS)).astype(np.float32)[..., None] / 255 - t, 0, 1)   # (a thin dark round it, an eighth of a texel)
    light = (1.05 - .25 * np.mgrid[0:px, 0:px][0] / px)[..., None]
    b[..., :3] = b[..., :3] * (1 - ring * .35); b[..., :3] = b[..., :3] * (1 - t) + (gred * light).clip(0, 1) * t
    return b

def cells(hd, p, K, todo, gm):
    """draw each (x, y, size, kind) of todo into hd (the HD sheet, K a texel) from p (the game's sheet, uint8)"""
    for x, y, n, kind in todo:
        c = p[y:y + n, x:x + n].astype(np.float32) / 255
        b = pale(c, n * K) if kind == 'pale' else triangle(c, n * K, gm) if kind == 'triangle' else white(c, n * K)
        hd[y * K:(y + n) * K, x * K:(x + n) * K] = (b * 255 + .5).clip(0, 255).astype(np.uint8)
