"""The nameplates' red status ball (the nameplate icon sheet's texels 0-32, 96-128: PlayOnline's Friend List status, offline), drawn flat
as the Friend List's other status pictures (ui/flat_icons.py, the "..." among them): the same ring, face and thin dark line round them,
in the game's red and pale ring, and two pale dashes across its middle that run out of the ring, a gap between them. Fitted to the
game's 32 texels, made even and in the middle. Kept in the repository (ui/art/offline_flat.png): this is run again only to change it.
usage: offline_icon.py <ui/art folder>"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flat_icons as f
from flat_icons import X, Y, C, cover, over, flow, s

RIM = (60, 8, 8)                                                     # the thin dark line round it
RING = (250, 215, 210), (235, 170, 165)                             # (two colours each: at the top, at the bottom)
FACE = (220, 70, 40), (190, 50, 28)
SIGN = (250, 235, 232), (240, 220, 215)
OUTER, INNER = 15.9, 13.4                                            # the ring's outside and inside (texels from the middle)
GAP, BAR = 10.5, 2.6                                                 # the gap between the dashes, and their thickness

def rect(x0, x1, y0, y1, r):
    """a rectangle with round corners, as a distance"""
    qx, qy = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(qx.clip(0), qy.clip(0)) + np.minimum(np.maximum(qx, qy), 0) - r

def picture():
    """(colour, opacity), f.N across"""
    f.RIM, f.RING, f.FACE = RIM, RING, FACE
    rr = np.hypot(X - C, Y - C); outer, inner = rr - OUTER, rr - INNER
    dashes = [rect(-2, C - GAP / 2, C - BAR / 2, C + BAR / 2, .5), rect(C + GAP / 2, 34, C - BAR / 2, C + BAR / 2, .5)]
    d = np.min([flow(q, -inner, f.FLOW) for q in dashes], 0)          # (each flows into the ring where it meets it)
    rgb = f.ground(outer, np.maximum(inner, -d))
    return over(rgb, f.tone(SIGN), cover(d) * (1 - s((inner + .6) / 1.8))), cover(outer)

def reduced(n):
    rgb, a = picture(); k = f.N // n
    m = lambda v: v.reshape((n, k, n, k) + v.shape[2:]).mean((1, 3)); A = m(a); P = m(rgb * a[..., None])
    return np.dstack([np.where(A[..., None] > 1e-3, P / np.maximum(A, 1e-3)[..., None], np.array(RIM)), A * 255]).round().clip(0, 255).astype(np.uint8)

if __name__ == '__main__':
    Image.fromarray(reduced(512), 'RGBA').save(os.path.join(sys.argv[1], 'offline_flat.png')); print('offline_flat.png written')
