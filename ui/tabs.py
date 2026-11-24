"""The chat window's tabs in HD (menu feppal, 64x64: a tab's body, texels 0-63 x 0-19, and its right end, 0-21 x 20-39;
the game draws the top 12 rows of each, squeezed across to 3/4). The two are one rounded button 86 texels wide.
  shape  a rounded rectangle, its corners' radii close to the game's
  face   the game's own light, falling off to the right: a smooth surface (a low polynomial) fitted to its texels,
         without its dither
  rim    one even bevel all the way round, lit from the upper left: a thin edge line, the face's shade made darker the
         more it faces away from the light, and a soft highlight just inside it along the top and the left
The rim is not the game's (nearly black at the corners, down the right and along the bottom, which at this size looks like
dirt round the tab): drawn freely, at the project author's request (2026-11-24). The game draws a tab without blending, all
that is not clear whole; the DLL blends its edge (TEXT_TABS in dll\hdui.c). The rest of the sheet (an On and Off and
input mode marks, not seen drawn) is the game's, enlarged.
usage: tabs.py <chattab.tex> <out.png>"""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load
from icons128 import enlarged

K = 8
W, H = 86, 20
SQUEEZE = 0.75                              # (the game draws it narrower by this: the rim is made even and round as drawn)
RADII = (3.6, 3.6, 4.0, 3.6)                # corners, texels down: top left, top right, bottom right, bottom left
LINE = 0.65                                 # the edge line's width, texels
DARK = {'left': .30, 'top': 0.06, 'right': .42, 'bottom': .48}      # how much darker it is than the face, each way it faces
LIGHT = {'left': 20, 'top': 24, 'right': 3, 'bottom': 0}            # the highlight, levels added
GLOW = 1.3                                  # its width, texels

def shape(X, Y):
    """distance to the edge (inside positive) and the direction it faces; the lines of one distance are round about the
    same middle at each corner"""
    X = X * SQUEEZE; WS = W * SQUEEZE
    left, top = X < WS / 2, Y < H / 2
    R = np.where(top, np.where(left, RADII[0], RADII[1]), np.where(left, RADII[3], RADII[2]))
    dx = np.minimum(X, WS - X); dy = np.minimum(Y, H - Y)
    cx, cy = np.maximum(R - dx, 0), np.maximum(R - dy, 0)
    corner = (cx > 0) & (cy > 0)
    h = np.maximum(np.hypot(cx, cy), 1e-6)
    d = np.where(corner, R - h, np.minimum(dx, dy))
    nx = np.where(corner, cx / h, (dx <= dy) * 1.0); ny = np.where(corner, cy / h, (dx > dy) * 1.0)
    return d, nx * np.where(left, -1, 1), ny * np.where(top, -1, 1)

def facing(nx, ny, v):
    """a value of each side's, turned evenly round the corners"""
    return nx * nx * np.where(nx < 0, v['left'], v['right']) + ny * ny * np.where(ny < 0, v['top'], v['bottom'])

def terms(X, Y):
    x, y = X / W - .5, Y / H - .5
    return np.stack([x ** i * y ** j for i in range(5) for j in range(4) if i + j <= 4], -1)

if __name__ == '__main__':
    p, _ = load(sys.argv[1])
    L = np.concatenate([p[0:20, 0:64], p[20:40, 0:22]], 1)[..., :3].astype(np.float64).mean(-1)
    ty, tx = np.mgrid[3:15, 4:82]                       # the face's texels, clear of the rim
    c = np.linalg.lstsq(terms(tx + .5, ty + .5).reshape(tx.size, -1), L[3:15, 4:82].ravel(), rcond=None)[0]
    y, x = np.mgrid[0:H * K, 0:W * K]; X, Y = (x + .5) / K, (y + .5) / K
    d, nx, ny = shape(X, Y)
    face = terms(np.clip(X, 3, W - 3), np.clip(Y, 2.5, H - 4)) @ c
    ease = lambda t: t * t * (3 - 2 * t)
    line = 1 - ease(np.clip((d - LINE + .25) / .5, 0, 1))
    glow = (1 - line) * ease(np.clip(1 - (d - LINE) / GLOW, 0, 1))
    v = face * (1 - line * facing(nx, ny, DARK)) + glow * facing(nx, ny, LIGHT)
    cov = np.clip(d * K + .5, 0, 1)
    img = np.dstack([v, v, v, cov * 255]).round().clip(0, 255).astype(np.uint8)
    hd = enlarged(p, K).copy()
    hd[0:20 * K, 0:64 * K] = img[:, :64 * K]
    hd[20 * K:40 * K, 0:22 * K] = img[:, 64 * K:]
    Image.fromarray(hd, 'RGBA').save(sys.argv[2])
    print('chat tabs drawn')
