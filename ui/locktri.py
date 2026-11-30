"""The red triangles beside "Locked" (the Target window): one picture, drawn mirrored for the other. The shape is the
triangle after "Storage Options" (ui\\tabtri.py): its corners and its black outline, as wide on screen. Its fill fades from
the game's own red at the bottom to the red of the word "Locked" at the top. The game tints this picture red as it draws
it (its texels times 0x80, 0x21, 0x21, doubled: a grey of 0.65 is the game's red, 165 42 42; 0.91 the word's, 231 59 59),
so the picture is that grey, fading. xihdui draws it blended (dll/xh/draw.c, which knows this picture's 16x16 and where
the game's 10x12 is in it: 3 texels right, 2 down).
At the project author's request (2026-11-29).
usage: locktri.py <icons256.tex> <out.png>"""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

S, N, SS = 16, 16, 4                                # HD pixels a texel; texels; samples a pixel each way
TRI = ((3.88, 2.9), (3.88, 13.1), (12.9, 8.0))       # tabtri.py's: top, bottom, tip
OUTLINE = 0.9                                       # tabtri.py's outline (as wide on screen as the words')
OUTLINE_GREY = 0.1                                  # (nearly black, as the word's outline, under the game's tint)
BOTTOM, TOP = 165 / 255, 231 / 255                  # the greys the game's tint turns into its red and the word's

if __name__ == '__main__':
    load(sys.argv[1])                              # (the game's sheet: the build makes this from it)
    m = S * SS * N
    X, Y = np.meshgrid((np.arange(m) + .5) / (S * SS), (np.arange(m) + .5) / (S * SS))
    cx, cy = np.mean(TRI, 0)
    near, far = np.full(X.shape, 99.0), np.full(X.shape, 99.0)          # inside: how far in; outside: how far off
    for (ax, ay), (bx, by) in zip(TRI, TRI[1:] + TRI[:1]):
        ex, ey = bx - ax, by - ay; L = np.hypot(ex, ey); s = np.sign(ex * (cy - ay) - ey * (cx - ax))
        near = np.minimum(near, s * (ex * (Y - ay) - ey * (X - ax)) / L)
        t = np.clip(((X - ax) * ex + (Y - ay) * ey) / L ** 2, 0, 1)
        far = np.minimum(far, np.hypot(X - ax - t * ex, Y - ay - t * ey))
    inside = near > 0
    v = np.clip((Y - TRI[0][1]) / (TRI[1][1] - TRI[0][1]), 0, 1)        # (0 at the top, 1 at the bottom)
    lum = np.where(inside, TOP + (BOTTOM - TOP) * v, OUTLINE_GREY)
    a = (inside | (far < OUTLINE)).astype(np.float64)
    avg = lambda z: z.reshape(S * N, SS, S * N, SS).mean((1, 3))
    aa = avg(a); ll = avg(lum * a) / np.maximum(aa, 1e-6)
    img = np.dstack([ll, ll, ll, aa])
    Image.fromarray((img * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(sys.argv[2])
    print('the triangles beside Locked:', S * N, 'x', S * N)
