"""The nameplates' yellow star (the nameplate icon sheet's texels 192-224, 64-96, its small cell 112-128, 16-32, and the small icon
sheet's 112-128, 16-32), drawn anew, flat: a five-pointed star with straight sides, gold, shaded as the game's (pale along the left
and the top, deeper in the middle, lighter at the lower notch), its thin dark edge melting into the gold. The small cells' star is
the same drawing in their shape, which is a little taller.
Kept in the repository (ui/art/star_flat.png, star_small.png): this is run again only to change them.
usage: star_icon.py <ui/art folder>"""
import os, sys
import numpy as np
import question_mark as q
from question_mark import GX, GY, N, cover, over

# where the star lies (texels of the 32-texel cell): its middle, its points' and notches' distance, its height over its width; fitted to
# the game's large star, and to its small ones (scaled to 32), with every point and side made even
LARGE = (15.60, 17.45, 16.35, 6.62, .977)
SMALL = (15.72, 16.90, 15.70, 6.30, 1.05)
EDGE, EDGE_A, EDGE_IN = (70, 52, 14), .8, .15        # the dark edge, its opacity, and how far inside it the gold begins (texels)
# the gold, a smooth gradient over the star (its middle 0, a point 1 out): a polynomial in across (u) and down (v), each term u^i v^j's
# red, green and blue, fitted to the game's shading, its contrast raised by 60%
TERMS = [(i, j) for i in range(6) for j in range(6 - i)]
GOLD = [[246, 190, 51], [2, -10, -19], [1, 62, 120], [-30, 65, 131], [19, -82, -172], [29, -133, -273], [-3, -17, -37], [-24, 92, 182],
        [-18, -188, -389], [28, -9, 20], [47, 295, 494], [-7, 74, 152], [-77, -135, -197], [-36, -103, -250], [40, 159, 302], [-3, 70, 199],
        [-25, -242, -301], [-62, 11, 41], [6, -73, -127], [72, 46, 79], [-5, -67, -140]]

def distance(cx, cy, R, r, st):
    """the star's edge, as a signed distance (texels; inside below 0)"""
    a = np.arange(10) * np.pi / 5; rr = np.where(np.arange(10) % 2, r, R); px, py = cx + rr * np.sin(a), cy - rr * np.cos(a) * st
    d = np.full(GX.shape, 1e9); ins = np.zeros(GX.shape, bool)
    for i in range(10):
        ax, ay, bx, by = px[i], py[i], px[(i + 1) % 10], py[(i + 1) % 10]; ex, ey = bx - ax, by - ay
        w = (((GX - ax) * ex + (GY - ay) * ey) / (ex * ex + ey * ey)).clip(0, 1); d = np.minimum(d, np.hypot(GX - ax - w * ex, GY - ay - w * ey))
        ins ^= ((ay > GY) != (by > GY)) & (GX < ex * (GY - ay) / (ey if abs(ey) > 1e-9 else 1e-9) + ax)
    return np.where(ins, -d, d)

def star(cx, cy, R, r, st):
    # (the points: a hair rounder than a mathematical point, so none ends in one lone texel)
    d = distance(cx, cy, R + .5, r, st); rad = np.hypot(GX - cx, (GY - cy) / st * .977); d = np.where(rad > R, np.maximum(d, rad - R), d)
    u, v = (GX - cx) / LARGE[2], (GY - cy) / (LARGE[2] * st / .977)
    gold = (np.stack([u ** i * v ** j for i, j in TERMS], -1) @ np.array(GOLD, float)).clip(0, 255)
    f, a = over(np.zeros((N, N, 3)), np.zeros((N, N)), np.broadcast_to(np.array(EDGE, float), (N, N, 3)), cover(d) * EDGE_A)
    t = np.clip((-d - EDGE_IN) / .55, 0, 1); t = t * t * (3 - 2 * t)
    return over(f, a, gold, np.where(d < 0, t, 0))

if __name__ == '__main__':
    q.cell(*star(*LARGE)).save(os.path.join(sys.argv[1], 'star_flat.png')); q.cell(*star(*SMALL)).save(os.path.join(sys.argv[1], 'star_small.png'))
    print('star_flat.png and star_small.png written')
