"""The nameplates' three blue dots (the nameplate icon sheet's texels 96-128, 64-96, and its small cells), drawn anew: one ball, white,
its border blue, three round dimples of one size across it, the outer two just inside the border. The picture used is rendered in
Blender (ui/art/dots_cg.png: ui/blender_icons.py, piece dots); this makes ui/art/dots_flat.png, flat with the game's colours, used
without it. Both are kept in the repository: this is run again only to change the flat one.
usage: dots_icon.py <ui/art folder>"""
import os, sys
import numpy as np
import question_mark as q
from question_mark import GX, GY, N, cover, over, ramp

# the middle; the ball's radius; where its border begins: fitted to the game's
C, R, INNER = 16.0, 15.7, 12.35
SPAN = np.radians(12.6)                                                  # a dot's radius on the ball, as an angle; the outer two end at the border
BLUE = [(0, (34, 92, 148)), (.5, (24, 82, 124)), (1, (34, 72, 124))]     # the border, from the top down
WHITE = [(0, (222, 232, 246)), (1, (210, 222, 236))]
DOTS = [(0, (56, 112, 156)), (1, (46, 100, 146))]
RIM, LINE = (6, 22, 62), (14, 46, 108)

def s(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
D = np.hypot(GX - C, GY - C)
Z = np.sqrt(np.maximum(1 - (D / R) ** 2, 0)); SURFACE = np.stack([(GX - C) / R, (GY - C) / R, Z], -1)
def dots():
    """each dot's edge, as a distance (texels): a round cap of the ball"""
    turn = np.arcsin(INNER / R) - SPAN - np.radians(1.4)
    for k in (-1, 1, 0):
        a = np.arccos((SURFACE @ np.array([np.sin(k * turn), 0, np.cos(k * turn)])).clip(-1, 1)); gy, gx = np.gradient(a * q.K)
        yield (a - SPAN) / np.maximum(np.hypot(gx, gy), .02)

def flat():
    d = D - R; i = D - INNER; f, a = np.zeros((N, N, 3)), np.zeros((N, N)); y = (GY - C + R) / (2 * R)
    b = ramp(y, BLUE); f, a = over(f, a, b + (np.array(RIM) - b) * s(1 + d / 1.0)[..., None], cover(d))
    f, a = over(f, a, ramp(y, WHITE), cover(i))
    for o in dots(): f, a = over(f, a, ramp(y, DOTS), cover(o))
    return f, a

if __name__ == '__main__':
    q.cell(*flat()).save(os.path.join(sys.argv[1], 'dots_flat.png')); print('dots_flat.png written')
