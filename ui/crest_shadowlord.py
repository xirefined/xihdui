"""The Shadow Lord's crest, drawn anew as shapes: on slate, a red sign (a ring round a red eye, a bar across it with horns rising at
each end, a stem below with an upturned crescent at its foot), edged in pale grey; dark red strips at the sides. Read from the game's
own 32-texel crest (there is no larger one), from the numbers below (texels of it).
usage: crest_shadowlord.py <out.png> [pixels]"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = dict(slate=(84, 96, 112), dark=(44, 52, 66), pale=(160, 156, 164), red=(106, 0, 16), deep=(74, 4, 16), lit=(128, 44, 60))
C = (15.5, 15.6)
RING, EYE, HOLE = 7.4, 4.6, 2.4                     # the ring's outside, its grey inside, the red eye
BAR = (9.0, 11.6)                                   # the bar's top and bottom
HORN = [(3.2, 11.0), (3.4, 8.4), (5.2, 5.6), (8.2, 3.9), (10.4, 3.7)]   # a horn's middle line, from the bar to its point
HORN_W = (2.0, 1.1)                                 # its half width at the bar and at the point
STEM = (14.0, 17.9, 28.8)                           # the stem's sides, its foot
FOOT = [(7.2, 24.6), (8.0, 26.6), (10.4, 27.7), (13.0, 27.9)]           # the crescent's arm, from its point to the stem
EDGE = 1.0                                          # the pale edge round the sign

def bez(p, n=40):
    return [tuple(sum(math.comb(len(p) - 1, i) * (1 - t) ** (len(p) - 1 - i) * t ** i * q[a] for i, q in enumerate(p)) for a in (0, 1)) for t in (j / n for j in range(n + 1))]
def mirror(pts): return [(31 - x, y) for x, y in pts]

def draw(px):
    S = 4; k = px * S / 32; size = (px * S, px * S)
    yy, xx = np.mgrid[0:size[1], 0:size[0]] / k
    r = np.hypot(xx - 15.5, yy - 15.5) / 22
    ground = np.array(INK['slate'], float) * (1 - r[..., None] * .5) + np.array(INK['dark'], float) * (r[..., None] * .5)
    im = Image.fromarray(ground.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for x0 in (0, 30.4): d.rectangle((x0 * k, 7.6 * k, (x0 + 1.6) * k, 19.6 * k), fill=INK['deep'])
    sign = Image.new('L', size, 0); s = ImageDraw.Draw(sign)
    def P(pts): return [(x * k, y * k) for x, y in pts]
    def tube(c, w0, w1):
        c = bez(c); L, R = [], []
        for i, p in enumerate(c):
            q = c[min(i + 1, len(c) - 1)]; o = c[max(i - 1, 0)]; tx, ty = q[0] - o[0], q[1] - o[1]; n = math.hypot(tx, ty) or 1; w = w0 + (w1 - w0) * i / (len(c) - 1)
            L.append((p[0] - ty / n * w, p[1] + tx / n * w)); R.append((p[0] + ty / n * w, p[1] - tx / n * w))
        s.polygon(P(L + R[::-1]), fill=255); x, y = c[-1]; s.ellipse(((x - w1) * k, (y - w1) * k, (x + w1) * k, (y + w1) * k), fill=255)
    s.ellipse(((C[0] - RING) * k, (C[1] - RING) * k, (C[0] + RING) * k, (C[1] + RING) * k), fill=255)
    s.rectangle((3.2 * k, BAR[0] * k, 27.8 * k, BAR[1] * k), fill=255)
    for f in (lambda p: p, mirror): tube(f(HORN), *HORN_W); tube(f(FOOT), 1.1, 1.3)
    s.rectangle((STEM[0] * k, 20 * k, STEM[1] * k, STEM[2] * k), fill=255)
    s.rectangle((10.4 * k, 26.6 * k, 20.6 * k, 28.6 * k), fill=255)
    halo = sign.filter(ImageFilter.GaussianBlur(EDGE * k * .6)).point(lambda v: min(255, max(0, (v - 14) * 40)))
    im.paste(Image.new('RGB', size, INK['pale']), (0, 0), halo); im.paste(Image.new('RGB', size, INK['red']), (0, 0), sign)
    d = ImageDraw.Draw(im)
    d.ellipse(((C[0] - EYE) * k, (C[1] - EYE) * k, (C[0] + EYE) * k, (C[1] + EYE) * k), fill=INK['pale'])
    d.ellipse(((C[0] - HOLE) * k, (C[1] - HOLE) * k, (C[0] + HOLE) * k, (C[1] + HOLE) * k), fill=INK['red'])
    return im.resize((px, px), Image.BOX)

if __name__ == '__main__':
    draw(int(sys.argv[2]) if len(sys.argv) > 2 else 512).save(sys.argv[1])
