"""The triangle after "Storage Options" (the equipment screen), beside the one for "Locked" in one picture (two cells of 16x16
texels, the game's 10x12 triangle at 3, 2 in each: ui\locktri.py's first). As a letter of the words it follows: their flat fill
(0.98: on screen the same grey), their black outline (as wide on screen) and, drawn blended by xihdui (dll\hdui\draw.c), their
opacity. At the project author's request (2026-11-24); the game's is a darker grey, drawn opaque with hard edges.
usage: tabtri.py <locktri.png> <out.png>"""
import sys
import numpy as np
from PIL import Image

S, N, SS = 16, 16, 4                                # HD pixels a texel; texels; samples a pixel each way
TRI = ((3.88, 2.9), (3.88, 13.1), (12.9, 8.0))       # the face's corners: top, bottom, tip (its outline's left at the game's, 3)
OUTLINE, FILL = 0.9, 0.98                          # (a texel as the words', less a little: straight edges read heavier than letters')
INK = 0.75                                          # the words' opacity: their outline, and their fill over that (so most of what is behind it is hidden)
TWICE = 1.5                                         # (the game draws this picture at twice its alpha times that opacity)

if __name__ == '__main__':
    m = S * SS * N
    X, Y = np.meshgrid((np.arange(m) + .5) / (S * SS), (np.arange(m) + .5) / (S * SS))
    cx, cy = np.mean(TRI, 0)
    near, far = np.full(X.shape, 99.0), np.full(X.shape, 99.0)          # inside: how far in; outside: how far off
    for (ax, ay), (bx, by) in zip(TRI, TRI[1:] + TRI[:1]):
        ex, ey = bx - ax, by - ay; L = np.hypot(ex, ey); s = np.sign(ex * (cy - ay) - ey * (cx - ax))
        near = np.minimum(near, s * (ex * (Y - ay) - ey * (X - ax)) / L)
        t = np.clip(((X - ax) * ex + (Y - ay) * ey) / L ** 2, 0, 1)
        far = np.minimum(far, np.hypot(X - ax - t * ex, Y - ay - t * ey))
    avg = lambda z: z.astype(np.float64).reshape(S * N, SS, S * N, SS).mean((1, 3))
    fill, ink = avg(near > 0), avg((near > 0) | (far < OUTLINE))
    a = ink * INK * (1 - fill * INK) + fill * INK       # (the outline, the fill over it)
    g = FILL * fill * INK / np.maximum(a, 1e-6)
    img = (np.dstack([g, g, g, a / TWICE]) * 255).round().clip(0, 255).astype(np.uint8)
    lock = np.asarray(Image.open(sys.argv[1]).convert('RGBA'))
    if lock.shape != img.shape: sys.exit('tabtri: %s is not %d by %d' % (sys.argv[1], S * N, S * N))
    Image.fromarray(np.concatenate([lock, img], 1), 'RGBA').save(sys.argv[2])
    print('the triangles beside Locked and after Storage Options:', 2 * S * N, 'x', S * N)
