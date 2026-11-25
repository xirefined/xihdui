"""The nameplates' blue "i" (the nameplate icon sheet's texels 32-64, 160-192), drawn anew: a blue ball, a white "i" raised on it (a round
dot and a round cornered bar, outlined in dark blue, one width round both), in the ball's middle. The picture used is rendered in
Blender (ui/art/info_cg.png: ui/blender_icons.py, piece info); this makes ui/art/info_flat.png, flat with the game's gradients, used
without it. Both are kept in the repository: this is run again only to change the flat one.
usage: info_icon.py <ui/art folder>"""
import os, sys
import numpy as np
import question_mark as q
from question_mark import GX, GY, N, cover, over, ramp

# the ball; the bar's left, right, top, bottom, corners; the dot's middle and radius; the outline's width: fitted to the game's, and
# made even (the game's sit up to a quarter of a texel off the middle)
C, R = 16.0, 15.7
BAR, DOT, OUTLINE = (13.52, 18.48, 11.86, 28.34, 1.25), (16.0, 6.35, 2.62), .88
# the game's blues, from the top down, and its rim and outline (smoothed: its checks are the compression's)
BLUE = [(0, (126, 186, 226)), (.18, (104, 158, 206)), (.36, (78, 124, 184)), (.55, (62, 100, 170)), (1, (58, 92, 160))]
RIM, LINE = (14, 20, 62), (22, 52, 132)

def s(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def bar():
    x0, x1, y0, y1, r = BAR; x, y = np.abs(GX - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(GY - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - r
def shapes():
    return np.hypot(GX - C, GY - C) - R, bar(), np.hypot(GX - DOT[0], GY - DOT[1]) - DOT[2]

def flat():
    d, b, o = shapes(); i = np.minimum(b, o); f, a = np.zeros((N, N, 3)), np.zeros((N, N))
    body = ramp((GY - C + R) / (2 * R), BLUE); body = body + (np.array(RIM) - body) * s(1 + d / 1.1)[..., None]
    f, a = over(f, a, body, cover(d)); f, a = over(f, a, np.broadcast_to(np.array(LINE, float), (N, N, 3)), cover(i - OUTLINE)); return over(f, a, np.broadcast_to(np.array([250., 252, 252]), (N, N, 3)), cover(i))

if __name__ == '__main__':
    q.cell(*flat()).save(os.path.join(sys.argv[1], 'info_flat.png')); print('info_flat.png written')
