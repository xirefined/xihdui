"""The nameplates' blue "i" (the nameplate icon sheet's texels 32-64, 160-192), drawn anew in the question mark's manner
(ui/question_mark.py, whose lamp and forms these are): a blue ball, the game's light at its top and deep below, a white "i"
raised on it (a round dot and a round cornered bar, outlined in dark blue, one width round both), in the ball's middle.
Makes ui/art/info_cg.png, lit, and info_flat.png, flat with the game's gradients (used without it); both are kept in the
repository: this is run again only to change them.
usage: info_icon.py <ui/art folder>"""
import os, sys
import numpy as np
import question_mark as q
from question_mark import GX, GY, N, blur, cover, normals, over, puffed, ramp

# the ball; the bar's left, right, top, bottom, corners; the dot's middle and radius; the outline's width: fitted to the game's, and
# made even (the game's sit up to a quarter of a texel off the middle)
C, R = 16.0, 15.7
BAR, DOT, OUTLINE = (13.52, 18.48, 11.86, 28.34, 1.25), (16.0, 6.35, 2.62), .88
# the game's blues, from the top down, and its rim and outline (smoothed: its checks are the compression's)
BLUE = [(0, (126, 186, 226)), (.18, (104, 158, 206)), (.36, (78, 124, 184)), (.55, (62, 100, 170)), (1, (58, 92, 160))]
RIM, LINE = (14, 20, 62), (22, 52, 132)
CG = dict(dome=.80, dark=(12, 28, 104), mid=(36, 84, 184), bright=(112, 182, 244), grad=.36, gloss=.46, white=.62, shadow=.50)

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

def cg(p=CG):
    d, b, o = shapes(); i = np.minimum(b, o); e, az = np.radians(q.CG['el']), np.radians(q.CG['az'])
    L = np.array([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)]); half = (L + [0, 0, 1]) / np.linalg.norm(L + [0, 0, 1])
    # the ball: its own form, a third of the game's gradient, one soft highlight, light back up at its foot, a dark edge
    z = np.sqrt(np.maximum(1 - ((GX - C) ** 2 + (GY - C) ** 2) / R ** 2, 0)); n = np.stack([(GX - C) / R * p['dome'], (GY - C) / R * p['dome'], z + (1 - p['dome']) * .6], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    t = s((n @ L + .12) / 1.10)
    c = ramp(t, [(0, p['dark']), (.5, p['mid']), (.86, [(x + y) / 2 for x, y in zip(p['mid'], p['bright'])]), (1, p['bright'])])
    c = c * (1 - p['grad']) + ramp((GY - C + R) / (2 * R), BLUE) * p['grad']
    c = c + (np.array([226, 244, 255]) - c).clip(0) * (p['gloss'] * np.clip(n @ half, 0, 1) ** 44)[..., None]
    back = np.array([.48, .72, .50]); back /= np.linalg.norm(back)
    c = c + (np.array([96, 168, 255]) - c).clip(0) * (.36 * s((n @ back - .70) / .30) * s(1 + (d + 1.3) / 2.6))[..., None]
    c = c + (np.array(RIM) - c) * (.92 * s(1 + d / .85))[..., None]
    # the "i": its shadow on the ball, its outline pressed in, its white a rounded solid lit by the same lamp
    sh = blur(np.roll(np.roll(cover(i - OUTLINE * .6), 22, 0), 18, 1), 13); c = c * (1 - p['shadow'] * sh)[..., None]
    line = np.array(LINE, float) * (.80 + .30 * t)[..., None]; m = cover(i - OUTLINE)[..., None]; c = c * (1 - m) + line * m
    c = c + (np.array([120, 178, 240]) - c).clip(0) * (.30 * np.exp(-((i - OUTLINE - .10) / .13) ** 2) * s((GX - C + GY - C) / 26 + .42))[..., None]
    for k in (b, o):
        nw = normals(blur(puffed(k < 0), 16) * p['white']); w = s((nw @ L - .20) / .80)
        wc = ramp(w, [(0, (158, 176, 206)), (.5, (232, 238, 246)), (1, (255, 255, 255))]); wc = wc * (1 - .16 * np.clip(1 + k / .16, 0, 1))[..., None]
        m = cover(k)[..., None]; c = c * (1 - m) + wc * m
    return c, cover(d)

if __name__ == '__main__':
    q.cell(*cg()).save(os.path.join(sys.argv[1], 'info_cg.png')); q.cell(*flat()).save(os.path.join(sys.argv[1], 'info_flat.png'))
    print('info_cg.png and info_flat.png written')
