"""The Target window's side wedges, for the place the game draws them (10 wide, 44 tall, its base on the window's red
frame): the game draws the small shaded flag (the parts sheet, texels 40-60 by 50-61) squeezed across and stretched
down, adding it onto what is behind. This is a picture for that shape, drawn in its place:
- its outline: from the frame's corners to a slightly rounded tip;
- its shading: the flag's own, from its solid texels (its half-dark edge texels, four times taller here, made a dark
  fade at the frame's corners);
- its colour: at the frame, the light the frame itself adds there (its texture's side, in the game's tint), easing to
  the flag's red at the tip, so the two meet without a line.
The wedge is in the middle of the picture (U0-U1, V0-V1: hdui.c's WEDGE_), its base carried on past U0 so nothing else
is filtered into the join.
usage: wedge.py <parts.tex> <bars.tex> <out.png>"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hud import load

PW, PH, SS = 256, 512, 2
U0, U1, V0, V1 = 1 / 8, 7 / 8, 1 / 16, 15 / 16
W, H, ROUND, SOFT = 10.0, 44.0, 4.0, 0.35                 # (the menu's pixels: the wedge, its tip's radius, its edge)
TINT = np.array([0x80, 0x61, 0x61]) / 128                 # (the colour the game draws the frame's sides in)

def flag_colour(flag):
    """colour(u, v): the flag's solid texels (lit, and lit above and below) as a smooth surface, u from the base to the
    tip; by the angle from the tip, so it carries on to the outline"""
    L = flag.sum(-1); solid = np.zeros_like(L, bool)
    solid[1:-1] = (L[1:-1] > 90) & (np.minimum(L[:-2], L[2:]) > 25)
    solid[:, 0] = False
    ti, tj = np.nonzero(solid); tu, tv = (tj + 0.5) / 20, (ti + 0.5) / 11
    angle = lambda u, v: (v - 0.5) / np.maximum(1 - u, 0.12)
    tr, col = angle(tu, tv), flag[solid]
    def f(u, v):
        r = angle(u, v); out = np.zeros(u.shape + (3,)); d = np.zeros(u.shape)
        for a, b, c in zip(tu, tr, col):
            k = np.exp(-0.5 * (((u - a) / 0.10) ** 2 + ((r - b) / 0.07) ** 2)) + 1e-9 / (1e-3 + (u - a) ** 2 + (r - b) ** 2)
            out += k[..., None] * c; d += k
        return out / d[..., None]
    return f

def frame_light(bars):
    """the light the frame's side adds down its height (v, 0 to 1): its texture's side (texels 1-3, from row 32 at each
    corner to row 54 at the middle: the corner piece mirrored), smoothed as the HD frame's, in the game's tint"""
    blocks = [bars[32 + 4 * b:36 + 4 * b, 1:3, :3].reshape(-1, 3).mean(0) for b in range(6)]
    mids = np.array([2.0 + 4 * b for b in range(6)])
    f = np.linspace(-2, 24, 400); lin = np.stack([np.interp(f, mids, [b[i] for b in blocks]) for i in range(3)], -1)
    k = np.exp(-0.5 * (np.arange(-60, 61) * (f[1] - f[0]) / 1.4) ** 2); k /= k.sum()
    sm = np.stack([np.convolve(np.pad(lin[:, i], 60, mode='edge'), k, 'valid') for i in range(3)], -1) * TINT
    return lambda v: np.stack([np.interp(np.minimum(v, 1 - v) * 44, f, sm[:, i]) for i in range(3)], -1)

def outline(u, v):
    """0-1: inside the wedge, its sides from the frame's corners tangent to its round tip"""
    cx = W - ROUND; ang = np.arctan2(H / 2, -cx) - np.arccos(ROUND / np.hypot(cx, H / 2))
    nx, ny = np.cos(ang), np.sin(ang)
    X, Y = u * W, np.abs(v - 0.5) * H
    side = -(X * nx + (Y - H / 2) * ny); tip = ROUND - np.hypot(X - cx, Y)
    e = np.where(ny * (X - cx) - nx * Y > 0, np.minimum(side, tip), side)
    return np.clip(np.where(X > cx + ROUND * nx, tip, e) / SOFT, 0, 1)

def wedge(parts, bars):
    colour, light = flag_colour(parts[50:61, 40:60, :3] * (parts[50:61, 40:60, 3:] > 0)), frame_light(bars)
    X, Y = np.meshgrid((np.arange(PW * SS) + 0.5) / (PW * SS), (np.arange(PH * SS) + 0.5) / (PH * SS))
    u, v = (X - U0) / (U1 - U0), (Y - V0) / (V1 - V0)
    A = outline(np.maximum(u, 0), v) * ((u <= 1) & (v >= 0) & (v <= 1))
    u, v = u.clip(0, 1), v.clip(0, 1)
    e = colour(u, v); lum = lambda c: c @ np.array([0.4, 0.35, 0.25])
    shade = (lum(e) / np.maximum(lum(colour(np.full_like(u, 0.06), v)), 1)).clip(0.45, 1.5)      # (its own, against its base's)
    ease = lambda t: (lambda x: x * x * (3 - 2 * x))(np.clip(t, 0, 1))[..., None]
    meet = light(v) * (1 + (shade[..., None] - 1) * ease(u / 0.35))
    col = meet * (1 - ease(u / 0.8)) + e * ease(u / 0.8)
    mean = lambda x: x.reshape(PH, SS, PW, SS, -1).mean((1, 3))
    a = mean(A[..., None]); c = mean(col * A[..., None]) / np.maximum(a, 1e-6)
    flat = mean(col)                                       # (its colour kept under its clear edge)
    return np.dstack([np.where(a > 1e-3, c, flat), a * 255]).clip(0, 255).round().astype(np.uint8)

if __name__ == '__main__':
    parts, bars, out = sys.argv[1:4]
    Image.fromarray(wedge(load(parts)[0].astype(float), load(bars)[0].astype(float)), 'RGBA').save(out)
    print('wedge ->', out)
