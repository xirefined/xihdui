"""The red triangles beside "Locked" (the Target window): one picture, drawn mirrored for the other. The game's are the submenu
triangles tinted red and drawn with hard edges; beside the HD word they want its outline: a flat triangle a little darker toward
its edges, in a black outline as thick as the word's (titles: radius 1.2, tools\build.py), with smooth edges (xihdui draws it
blended, dll\hdui\draw.c, which knows this picture's 16x16 and where the game's 10x12 is in it: 3 texels right, 2 down).
usage: locktri.py <icons256.tex> <out.png>"""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

S, N = 16, 16                # HD pixels a texel; texels
OUTLINE, SHADE, DEPTH = 1.1, 0.8, 1.2
A, B, C = (3.5, 2.4), (3.5, 13.6), (12.9, 8.0)      # the back edge's ends and the tip (the game's: its quad's corners, its tip cut)

if __name__ == '__main__':
    p = load(sys.argv[1])[0]
    fill = p[98:104, 245:249, :3].astype(np.float32).mean((0, 1)) / 255       # (the game's, clear of its edges)
    n = 4; m = S * n * N
    X, Y = np.meshgrid((np.arange(m) + 0.5) / (S * n), (np.arange(m) + 0.5) / (S * n))
    cx, cy = (A[0] + B[0] + C[0]) / 3, (A[1] + B[1] + C[1]) / 3
    near, far = np.full(X.shape, 99.0), np.full(X.shape, 99.0)               # inside: how far in; outside: how far off
    for (ax, ay), (bx, by) in ((A, B), (B, C), (C, A)):
        ex, ey = bx - ax, by - ay; L = np.hypot(ex, ey)
        v = (ex * (Y - ay) - ey * (X - ax)) / L
        if (ex * (cy - ay) - ey * (cx - ax)) < 0: v = -v
        near = np.minimum(near, v)
        t = np.clip(((X - ax) * ex + (Y - ay) * ey) / L ** 2, 0, 1)
        far = np.minimum(far, np.hypot(X - ax - t * ex, Y - ay - t * ey))
    inside = near > 0
    t = np.clip(near / DEPTH, 0, 1); t = t * t * (3 - 2 * t)
    lum = np.where(inside, SHADE + (1 - SHADE) * t, 0.1)       # (the outline nearly black, as the word's)
    a = (inside | (far < OUTLINE)).astype(np.float32)
    avg = lambda z: z.reshape(S * N, n, S * N, n).mean((1, 3))
    aa = avg(a); ll = avg(lum * a) / np.maximum(aa, 1e-6)
    img = np.dstack([np.clip(ll[..., None] * fill, 0, 1), aa])
    Image.fromarray((img * 255).round().astype(np.uint8), 'RGBA').save(sys.argv[2])
    print('the triangles beside Locked:', S * N, 'x', S * N)
