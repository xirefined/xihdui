"""Three of the nameplates' event team marks (the nameplate icon sheet's texels 96-192, 128-160: a sakura petal, a snowflake, a crescent
moon), drawn anew, flat as the game's: each a clean shape filled with a gradient fitted to the game's, outlined in its own dark.
  the petal: a real sakura petal (a narrow base, broadest two thirds up, two round lobes and a V notch), as curves; placed, sized and
             turned as the game's
  the snowflake: six arms, each a stem with two pairs of branches at 60 degrees, fitted to the game's; its arms' branches kept just
             apart, where the game's run together
  the moon: one circle less another, fitted to the game's
Kept in the repository (ui/art/mark_petal.png, mark_snow.png, mark_moon.png): this is run again only to change them.
usage: marks_icon.py <ui/art folder>"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw

N = 512; S = N / 32
YY, XX = (np.mgrid[0:N, 0:N] + .5) / S                               # (texels of the 32-texel cell)
LINE = dict(petal=.7, snow=.7, moon=.7)                               # the outlines' widths (texels)

# each: its fill (the mean, its value at the cell's top left, its change per texel right and down; contrast raised by 20%) and its outline
PETAL = dict(mean=(252.8, 200.7, 187.9), at0=(251.59, 200.16, 186.78), dx=(-0.161, -0.17, -0.188), dy=(0.224, 0.194, 0.247), ink=(90, 66, 54))
SNOW = dict(mean=(180.9, 222.5, 252.4), at0=(176.68, 215.05, 249.81), dx=(-0.005, 0.031, -0.082), dy=(0.263, 0.422, 0.234), ink=(76, 113, 149))
MOON = dict(mean=(254.2, 252.3, 129.9), at0=(253.38, 252.75, 130.46), dx=(-0.133, -0.027, -0.082), dy=(0.113, -0.006, 0.018), ink=(80, 70, 38))
CONTRAST = 1.2
# the shapes: the petal's middle, length, width (over length), turn (degrees) and notch depth; the snowflake's middle, turn, stem length
# and width, its branches' places and lengths, their width; the moon's two circles (middle and radius each)
PETAL_SHAPE = (13.516, 18.891, 34.516, .35, 45.94, .12)
SNOW_SHAPE = (15.45, 16.466, 90.25, 14.125, 4.197, 7.125, 3.85, 10.3125, 4.405, 2.975)
MOON_SHAPE = (15.38, 15.64, 15.45, 21.16, 9.77, 11.45)

def sdf(m):
    """signed distance (texels) to a mask's edge"""
    e = m ^ np.roll(m, 1, 0) | m ^ np.roll(m, 1, 1); p = np.argwhere(e).astype(np.float32)
    d = np.full(m.shape, 1e9, np.float32); Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
    for i in range(0, len(p), 128): d = np.minimum(d, np.sqrt((Y[..., None] - p[i:i + 128, 0]) ** 2 + (X[..., None] - p[i:i + 128, 1]) ** 2).min(-1))
    return np.where(m, -d, d) / S

def bez(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3

def petal():
    cx, cy, L, W, th, nd = PETAL_SHAPE; P = lambda u, v: np.array([u, v], float)
    h = np.vstack([bez(P(0, 0), P(.10 * W / .45, .18), P(W, .38), P(W, .66)),                     # (the side, out to the broadest)
                   bez(P(W, .66), P(W, .90), P(.30 * W / .45, 1.02), P(.08, .99))[1:],             # (the lobe, round over the top)
                   bez(P(.08, .99), P(.05, .96), P(.02, 1 - nd + .03), P(0, 1 - nd))[1:]])         # (into the notch)
    pts = np.vstack([h, (h * [-1, 1])[::-1][1:]]) - [0, .5]; a = math.radians(th); ca, sa = math.cos(a), math.sin(a)
    u, v = pts[:, 0] * L, -pts[:, 1] * L
    im = Image.new('L', (N, N), 0); ImageDraw.Draw(im).polygon([((cx + x * ca - y * sa) * S, (cy + x * sa + y * ca) * S) for x, y in zip(u, v)], fill=255)
    return sdf(np.asarray(im) > 127)

def seg(ax, ay, bx, by):
    ex, ey = bx - ax, by - ay; w = (((XX - ax) * ex + (YY - ay) * ey) / (ex * ex + ey * ey)).clip(0, 1)
    return np.hypot(XX - ax - w * ex, YY - ay - w * ey)

def snow():
    cx, cy, th, L, w0, p1, b1, p2, b2, w1 = SNOW_SHAPE; d = np.full(XX.shape, 1e9)
    for k in range(6):
        a = math.radians(th + 60 * k); ux, uy = math.cos(a), -math.sin(a)
        d = np.minimum(d, seg(cx, cy, cx + L * ux, cy + L * uy) - w0 / 2)
        for at, bl in ((p1, b1), (p2, b2)):
            sx, sy = cx + at * ux, cy + at * uy
            for s in (1, -1):
                b = a + s * math.radians(60); d = np.minimum(d, seg(sx, sy, sx + bl * math.cos(b), sy - bl * math.sin(b)) - w1 / 2)
    return d

def moon():
    x1, y1, r1, x2, y2, r2 = MOON_SHAPE
    return np.maximum(np.hypot(XX - x1, YY - y1) - r1, r2 - np.hypot(XX - x2, YY - y2))

def draw(d, c, line):
    mean, at0, dx, dy = (np.array(c[k], float) for k in ('mean', 'at0', 'dx', 'dy'))
    fill = (mean + (at0 + dx * XX[..., None] + dy * YY[..., None] - mean) * CONTRAST).clip(0, 255)
    cov = np.clip(.5 - d * S, 0, 1); inner = np.clip(.5 - (d + line) * S, 0, 1)
    rgb = np.array(c['ink'], float) * (1 - inner[..., None]) + fill * inner[..., None]
    return Image.fromarray(np.dstack([rgb, cov * 255]).clip(0, 255).round().astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    for name, d, c in (('petal', petal(), PETAL), ('snow', snow(), SNOW), ('moon', moon(), MOON)):
        draw(d, c, LINE[name]).save(os.path.join(sys.argv[1], f'mark_{name}.png'))
    print('mark_petal.png, mark_snow.png and mark_moon.png written')
