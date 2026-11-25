"""The triangle after "Storage Options" (the equipment screen), shaded as the chat window's tabs are (ui\tabs.py): a grey face
whose light falls off to the right, one thin bevel all the way round lit from the upper left (an edge line, the face's shade made
darker the more it faces away, and a soft highlight inside it), round corners, no black outline. Drawn blended by xihdui
(dll\hdui\draw.c, which knows the picture: two cells of 16x16 texels, the game's 10x12 triangle at 3, 2 in each; the second the
same, white at its brightest, for a triangle the game tints).
At the project author's request (2026-11-24); the game's is a flat grey with a black edge.
usage: tabtri.py <out.png>"""
import sys
import numpy as np
from PIL import Image

S, N, SS = 16, 16, 4                                # HD pixels a texel; texels; samples a pixel each way
TRI = ((3.0, 2.0), (3.0, 14.0), (13.6, 8.0))        # its corners, clockwise from the top left reversed (top, bottom, tip)
ROUND = 0.9                                         # its corners' radius
FACE = (206, 158)                                   # grey, left to right
LINE, GLOW = 0.55, 1.3
DARK = {'left': .30, 'top': .20, 'bottom': .48}     # how much darker the edge line is, each side
LIGHT = {'left': 24, 'top': 22, 'bottom': 0}        # the highlight, levels added

def picture():
    m = S * SS * N
    X, Y = np.meshgrid((np.arange(m) + .5) / (S * SS), (np.arange(m) + .5) / (S * SS))
    cx, cy = np.mean(TRI, 0)
    sides = (('left', TRI[0], TRI[1]), ('bottom', TRI[1], TRI[2]), ('top', TRI[2], TRI[0]))
    ds, near = [], []
    for _, (ax, ay), (bx, by) in sides:             # the distance to each side, moved in by the corners' radius
        ex, ey = bx - ax, by - ay; L = np.hypot(ex, ey)
        s = np.sign(ex * (cy - ay) - ey * (cx - ax))
        ds.append(s * (ex * (Y - ay) - ey * (X - ax)) / L - ROUND)
    D = np.stack(ds); P = []
    # outside the moved-in triangle: the distance to it (its sides' segments)
    inner = []
    for i in range(3):                              # its corners: where two moved-in sides meet
        a, b = sides[i - 1], sides[i]
        M, r = [], []
        for _, (ax, ay), (bx, by) in (a, b):
            ex, ey = bx - ax, by - ay; L = np.hypot(ex, ey); s = np.sign(ex * (cy - ay) - ey * (cx - ax))
            M.append((-s * ey / L, s * ex / L)); r.append(ROUND + s * (ex * ay - ey * ax) / L)
        inner.append(np.linalg.solve(M, r))
    far = np.full(X.shape, 99.0); wt = np.zeros((3,) + X.shape)
    for i in range(3):
        (ax, ay), (bx, by) = inner[i], inner[(i + 1) % 3]
        ex, ey = bx - ax, by - ay
        t = np.clip(((X - ax) * ex + (Y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        far = np.minimum(far, np.hypot(X - ax - t * ex, Y - ay - t * ey))
    d = np.where(D.min(0) >= 0, D.min(0) + ROUND, ROUND - far)      # distance to the rounded edge, inside positive
    w = np.exp(-(D - D.min(0)) / 0.35); w /= w.sum(0)               # which side it faces, turned evenly at the corners
    facing = lambda v: sum(w[i] * v[sides[i][0]] for i in range(3))
    ease = lambda t: t * t * (3 - 2 * t)
    face = FACE[0] + (FACE[1] - FACE[0]) * np.clip((X - 3) / 10, 0, 1)
    line = 1 - ease(np.clip((d - LINE + .25) / .5, 0, 1))
    glow = (1 - line) * ease(np.clip(1 - (d - LINE) / GLOW, 0, 1))
    v = face * (1 - line * facing(DARK)) + glow * facing(LIGHT)
    cov = np.clip(d * S + .5, 0, 1)
    avg = lambda z: z.reshape(S * N, SS, S * N, SS).mean((1, 3))
    a = avg(cov); g = avg(v * cov) / np.maximum(a, 1e-6)
    return np.where(a > 1e-6, g, FACE[1]), a

if __name__ == '__main__':
    g, a = picture()
    cell = lambda g: np.dstack([g, g, g, a * 255])
    img = np.concatenate([cell(g), cell(np.minimum(g * 255 / g[a > .5].max(), 255))], 1)
    Image.fromarray(img.round().clip(0, 255).astype(np.uint8), 'RGBA').save(sys.argv[1])
    print('the triangle after Storage Options: 2 cells of', S * N)
