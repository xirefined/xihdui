"""Jeuno's crest, drawn anew as shapes: a wooden frame with raised plates and green corner pieces; a downward triangle in a blue line,
in it a brown band that loops round at each top corner and crosses over itself into a diamond at the foot, a green band and a navy
line inside it; the sun with four long rays and eight curling ones in a navy ring; and the banner "The Grand Duchy of Jeuno". Its
layout after the game's manual, read with the help of fuzzyren's flag (nothing of either copied), in the manual's colours; from the
numbers below (a crest of 900 units, its axis at x 450).
usage: crest_jeuno.py <out.png> [pixels]"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

INK = dict(field=(255, 255, 250), edge=(60, 40, 18), gold=(214, 166, 60), wood=(210, 124, 62), line=(120, 62, 24), corner=(18, 66, 32), cream=(244, 232, 180),
           blue=(36, 74, 176), navy=(34, 46, 110), maroon=(70, 16, 16), green=(48, 176, 72), red=(236, 54, 22), dred=(176, 30, 20), orange=(252, 146, 28),
           yellow=(255, 236, 110), core=(255, 253, 236), ribbon=(46, 116, 46), tab=(40, 96, 40), letter=(186, 222, 170))
X = 450; SUN = (452, 329)
FONT = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'timesi.ttf')

def bez(*p, n=20):
    return [tuple(sum(math.comb(len(p) - 1, i) * (1 - t) ** (len(p) - 1 - i) * t ** i * q[a] for i, q in enumerate(p)) for a in (0, 1)) for t in (j / n for j in range(n + 1))]
def smooth(p, n=8):
    """through the points (Catmull-Rom)"""
    p = [np.array(q, float) for q in p]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for j in range(n): t = j / n; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(p[-2])]
def mirror(pts, axis=X): return [(2 * axis - x, y) for x, y in pts]
def up(pts, dy=-27): return [(x, y + dy) for x, y in pts]          # (the triangle's numbers were read 27 lower)

def draw(px):
    S = 4; k = px * S / 900; size = (px * S, px * S); im = Image.new('RGB', size, INK['field']); d = ImageDraw.Draw(im)
    def P(pts): return [(x * k, y * k) for x, y in pts]
    def poly(pts, col): d.polygon(P(pts), fill=INK[col] if isinstance(col, str) else col)
    def line(pts, w, col, close=False, caps=True):
        q = P(pts + (pts[:1] if close else [])); d.line(q, fill=INK[col], width=max(1, round(w * k)), joint='curve')
        if caps and not close:
            for x, y in (q[0], q[-1]): r = w * k / 2; d.ellipse((x - r, y - r, x + r, y + r), fill=INK[col])
    def box(x0, y0, x1, y1, col): d.rectangle((x0 * k, y0 * k, x1 * k - 1, y1 * k - 1), fill=INK[col])
    def band(pts, w, col, gap=0., close=False):
        """a band with square ends over what is drawn, a white margin round it where gap is given"""
        if gap: line(pts, w + 2 * gap, 'field', close, False)
        line(pts, w, col, close, False)
    # the frame: an edge, gold, wood with a line along each edge rising round two plates on every side, gold; the corner pieces
    box(0, 0, 900, 900, 'edge'); box(2, 2, 898, 898, 'gold'); box(9, 9, 891, 891, 'wood'); box(43, 43, 857, 857, 'gold'); box(48, 48, 852, 852, 'edge'); box(50, 50, 850, 850, 'field')
    rots = (lambda x, y: (x, y), lambda x, y: (900 - y, x), lambda x, y: (900 - x, 900 - y), lambda x, y: (y, 900 - x))
    trace = [(60, 38), (192, 38), (217, 16), (352, 16), (374, 38), (526, 38), (548, 16), (683, 16), (708, 38), (840, 38)]
    for r in rots: line([r(x, y) for x, y in trace], 3.4, 'line', caps=False); line([r(x, y) for x, y in ((60, 14), (840, 14))], 2.4, 'line', caps=False)
    for r in rots:
        for tri in ([(7, 7), (80, 7), (44, 44)], [(7, 7), (7, 80), (44, 44)]): poly([r(*q) for q in tri], 'corner')
        line([r(9, 9), r(44, 44)], 3.4, 'cream', caps=False); line([r(80, 7), r(7, 80)], 3.4, 'cream', caps=False)
    # the triangle's blue line, with a step at each top corner and a waist round the diamond
    blue = up([(X, 186), (260, 186), (240, 159), (90, 160), (175, 282), (200, 282), (402, 637), (383, 672), (X, 805)])
    line(blue + mirror(blue[-2::-1]), 4.6, 'blue', True)
    # inside: the green band and the navy line, with their wedge at each top corner
    for f in (lambda p: p, mirror):
        poly(up(f([(224, 232), (X, 232), (X, 600), (438, 598)])), 'green')
        poly(up(f([(X, 244), (299, 244), (332, 287), (276, 287), (X, 582)])), 'field')
        line(up(f([(X, 241), (295, 241), (327, 284), (271, 284), (X, 586)])), 6, 'navy', caps=False)
    # the brown band: the main one (top bar, sides crossing into the diamond), and the loop at each corner over it
    for f in (lambda p: p, mirror): band(up(f([(X, 221.5), (192, 221.5), (X, 594)])), 11, 'maroon')
    band(up([(X, 594), (494, 668), (X, 758), (406, 668)]), 11, 'maroon', 0, True)
    band(up([(466, 570), (432, 624)]), 11, 'maroon', 3.2)        # (where they cross, one over the other)
    poly(up([(X, 612), (459, 626), (X, 641), (441, 626)]), 'green')
    band(up([(431, 650), (X, 682), (469, 650)]), 11, 'maroon')
    for f in (lambda p: p, mirror):
        band(up(f([(206, 256), (187, 256), (138, 186.5), (232, 186.5), (282, 258), (250, 258)])), 11, 'maroon', 3.2)
    # the sun: its ring, the curling rays, the long rays with their narrow necks, its bright middle
    d.ellipse(((SUN[0] - 93) * k, (SUN[1] - 93) * k, (SUN[0] + 93) * k, (SUN[1] + 93) * k), outline=INK['navy'], width=round(5 * k))
    def tapered(c, w0):
        L, R = [], []
        for i, p in enumerate(c):
            q = c[min(i + 1, len(c) - 1)]; o = c[max(i - 1, 0)]; tx, ty = q[0] - o[0], q[1] - o[1]; n = math.hypot(tx, ty) or 1; t = i / (len(c) - 1)
            w = w0 * (1 - .35 * t) * (1 - max(0, (t - .62) / .38) ** 1.4) + .5; L.append((p[0] - ty / n * w, p[1] + tx / n * w)); R.append((p[0] + ty / n * w, p[1] - tx / n * w))
        return L + R[::-1]
    curls = ([(-22, -42), (-34, -56), (-50, -68), (-64, -84), (-66, -100), (-58, -114), (-50, -120)], [(-42, -22), (-58, -32), (-80, -40), (-100, -46), (-114, -56), (-120, -70), (-117, -80)])
    def ray(ang, r1, w):
        c, s_ = math.cos(ang), math.sin(ang); L, R = [], []; n0 = 26 / (r1 - 40)
        for i in range(81):
            t = i / 80; r = 40 + (r1 - 40) * t
            if t < n0: hw = 10.5
            elif t < .32: hw = 10.5 + (w / 2 - 10.5) * math.sin(math.pi / 2 * min(1, (t - n0) / (.32 - n0)))
            else: hw = w / 2 * max(math.cos(math.pi / 2 * (t - .32) / .68), 0) ** .7
            hw = max(hw, .5); L.append((SUN[0] + r * c - hw * s_, SUN[1] + r * s_ + hw * c)); R.append((SUN[0] + r * c + hw * s_, SUN[1] + r * s_ - hw * c))
        return L + R[::-1]
    rays = [(-math.pi / 2, 257), (math.pi / 2, 262), (0, 236), (math.pi, 236)]
    sun = Image.new('L', size, 0); sd = ImageDraw.Draw(sun)
    for c in curls:
        for sx in (1, -1):
            for sy in (1, -1): sd.polygon(P(tapered([(SUN[0] + sx * x * .95, SUN[1] + sy * y * .95) for x, y in smooth([(x * .92, y * .92) for x, y in c])], 6.6)), fill=255)
    for ang, r1 in rays: sd.polygon(P(ray(ang, r1, 37)), fill=255)
    sd.ellipse(((SUN[0] - 45) * k, (SUN[1] - 45) * k, (SUN[0] + 45) * k, (SUN[1] + 45) * k), fill=255)
    rim = sun.filter(ImageFilter.MaxFilter(2 * round(2.2 * k) + 1))
    im.paste(Image.new('RGB', size, INK['dred']), (0, 0), rim); im.paste(Image.new('RGB', size, INK['red']), (0, 0), sun)
    glow = Image.new('RGB', size, INK['red']); gm = Image.new('L', size, 0); g = ImageDraw.Draw(glow); gd = ImageDraw.Draw(gm)
    for ang, r1 in rays:
        for w, dr, col in ((26, 18, 'orange'), (12, 60, 'yellow')): g.polygon(P(ray(ang, r1 - dr, w)), fill=INK[col])
        gd.polygon(P(ray(ang, r1 - 8, 30)), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(3.5 * k)); gm = gm.filter(ImageFilter.GaussianBlur(2.5 * k)); im.paste(glow, (0, 0), gm)
    yy, xx = np.mgrid[0:size[1], 0:size[0]]; rr = np.hypot(xx / k - SUN[0], yy / k - SUN[1])
    stops = [(0, INK['core']), (13, INK['core']), (24, INK['yellow']), (34, INK['orange']), (44, INK['red'])]
    col = np.stack([np.interp(rr, [a_ for a_, _ in stops], [c_[j] for _, c_ in stops]) for j in range(3)], -1)
    a_ = np.clip((45 - rr) / 4, 0, 1)[..., None]; im = Image.fromarray((np.asarray(im, float) * (1 - a_) + col * a_).round().astype(np.uint8)); d = ImageDraw.Draw(im)
    # the banner: two side pieces with a rolled end and a tab behind, folding down into the middle piece; the words, light in green
    B = 455
    left = [(228, 780), (225, 745), (232, 742), (377, 742), (407, 782)]
    mid = [(365, 784), (545, 784), (536, 821), (377, 821)]
    flap = smooth([(250, 742), (258, 724), (272, 712), (286, 708), (284, 724), (278, 742)])
    roll = smooth([(246, 742), (230, 744), (221, 736), (222, 726), (232, 720), (244, 722), (248, 732), (242, 740)])
    for f in (lambda p: p, lambda p: mirror(p, B)):
        poly(f(flap), 'tab'); line(f(flap), 4, 'ribbon'); 
        poly(f(left), 'field'); line(f(left) + f([(228, 780)]), 5, 'ribbon')
        poly(f(roll), 'field'); line(f(roll), 5, 'ribbon')
    poly(mid, 'field'); line(mid, 5, 'ribbon', True)
    if os.path.exists(FONT):
        for text, cx, cy, size_ in (('THE GRAND', 311, 760, 19), ('DUCHY OF', 600, 759, 19), ('JEUNO', B, 803, 22)):
            fnt = ImageFont.truetype(FONT, round(size_ * k)); t = Image.new('L', (round(220 * k), round(46 * k)), 0); m = Image.new('L', t.size, 0)
            ImageDraw.Draw(t).text((t.width / 2, t.height / 2), text, font=fnt, fill=255, anchor='mm', stroke_width=round(1.2 * k), stroke_fill=255)
            ImageDraw.Draw(m).text((t.width / 2, t.height / 2), text, font=fnt, fill=255, anchor='mm')
            o = (round(cx * k - t.width / 2), round(cy * k - t.height / 2)); im.paste(Image.new('RGB', t.size, INK['ribbon']), o, t); im.paste(Image.new('RGB', t.size, INK['letter']), o, m)
    return im.resize((px, px), Image.BOX)

if __name__ == '__main__':
    draw(int(sys.argv[2]) if len(sys.argv) > 2 else 512).save(sys.argv[1])
