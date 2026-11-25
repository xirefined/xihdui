"""Jeuno's crest, drawn anew as shapes: a wooden frame with green corners, a downward triangle (a blue line, a brown band knotted
into a loop at each top corner and crossing over a diamond at its foot, a green line with blue beside it), the sun with four long
rays and eight wavy ones in a blue ring, and the banner "The Grand Duchy of Jeuno"; after the game's manual (nothing of anyone's
copied), from the numbers below (a crest of 900 units, its axis at x 453).
usage: crest_jeuno.py <out.png> [pixels]"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

INK = dict(field=(255, 255, 250), dark=(52, 36, 16), gold=(222, 168, 52), wood=(206, 118, 58), panel=(190, 98, 44), corner=(22, 70, 36), cline=(238, 230, 196),
           blue=(36, 74, 176), maroon=(62, 18, 14), green=(54, 184, 56), red=(236, 54, 22), orange=(252, 146, 28), yellow=(255, 236, 110), core=(255, 253, 236),
           ribbon=(40, 112, 44), text=(56, 126, 70))
X = 450; SUN = (450, 328)
FONT = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'timesbi.ttf')

def bez(*p, n=20):
    return [tuple(sum(math.comb(len(p) - 1, i) * (1 - t) ** (len(p) - 1 - i) * t ** i * q[a] for i, q in enumerate(p)) for a in (0, 1)) for t in (j / n for j in range(n + 1))]
def both(pts): return pts + [(2 * X - x, y) for x, y in reversed(pts)]
def mirror(pts): return [(2 * X - x, y) for x, y in pts]

def draw(px):
    S = 4; k = px * S / 900; size = (px * S, px * S); im = Image.new('RGB', size, INK['field']); d = ImageDraw.Draw(im)
    def P(pts): return [(x * k, y * k) for x, y in pts]
    def poly(pts, col): d.polygon(P(pts), fill=INK[col] if isinstance(col, str) else col)
    def line(pts, w, col, close=False):
        q = P(pts + (pts[:1] if close else [])); d.line(q, fill=INK[col], width=max(1, round(w * k)), joint='curve')
        for x, y in q if not close else []: r = w * k / 2; d.ellipse((x - r, y - r, x + r, y + r), fill=INK[col])
    def box(x0, y0, x1, y1, col): d.rectangle((x0 * k, y0 * k, x1 * k - 1, y1 * k - 1), fill=INK[col])
    # the frame: a dark edge, gold, wood with darker panels, gold, and the green corners split by pale lines
    box(0, 0, 900, 900, 'dark'); box(3, 3, 897, 897, 'gold'); box(10, 10, 890, 890, 'wood'); box(49, 49, 851, 851, 'gold'); box(55, 55, 845, 845, 'field')
    rots = (lambda x, y: (x, y), lambda x, y: (900 - y, x), lambda x, y: (900 - x, 900 - y), lambda x, y: (y, 900 - x))
    for a, b in ((96, 196), (296, 380), (520, 604), (704, 804)):
        for r in rots: poly([r(x, y) for x, y in [(a, 14), (b, 14), (b - 16, 40), (a + 16, 40)]], 'panel')
    for r in rots:
        poly([r(15, 15), r(74, 15), r(15, 74)], 'corner')
        line([r(12, 12), r(44, 44)], 3, 'cline'); line([r(76, 12), r(12, 76)], 3, 'cline')
    # the blue line round it all: in at the top corners, a waist and a swell round the diamond
    blue = [(X, 162), (257, 162), (238, 132), (92, 133), (175, 250), (212, 250), (408, 603), (384, 645), (X, 773)]
    line(both(blue)[:-1], 5, 'blue', True)
    # the green line with blue beside it, and its wedge at each top corner
    for f in (lambda p: p, mirror):
        poly(f([(252, 208), (296, 208), (323, 252), (279, 252)]), 'green'); line(f([(252, 208), (296, 208), (323, 252), (279, 252)]), 2.4, 'blue', True)
        line(f([(296, 205), (X, 205)]), 5, 'green'); line(f([(318, 211), (X, 211)]), 2.4, 'blue')
        line(f([(281, 252), (432, 562)]), 5, 'green'); line(f([(289, 253), (437, 552)]), 2.4, 'blue')
    poly([(X, 584), (466, 597), (X, 610), (440, 597)], 'green')
    # the brown band: a loop at each top corner, the top bar, the sides crossing over into the diamond
    for f in (lambda p: p, mirror):
        line(f([(140, 160), (232, 160), (284, 231), (187, 231)]), 9.5, 'maroon', True)
        line(f([(206, 191), (232, 191)]), 10, 'maroon'); line(f([(262, 190), (X, 190)]), 13, 'maroon')
        line(f([(232, 191), (410, 548), (499, 645), (X, 724)]), 10, 'maroon')
    poly([(X, 616), (470, 634), (X, 654), (436, 634)], 'maroon')
    # the sun: its ring, the wavy rays, the long rays, its middle
    d.ellipse(((SUN[0] - 92) * k, (SUN[1] - 92) * k, (SUN[0] + 92) * k, (SUN[1] + 92) * k), outline=INK['blue'], width=round(4 * k))
    def ribbon_shape(c, w0):
        """a line of points given a width that thins to a point"""
        L, R = [], []
        for i, p in enumerate(c):
            q = c[min(i + 1, len(c) - 1)]; o = c[max(i - 1, 0)]; tx, ty = q[0] - o[0], q[1] - o[1]; n = math.hypot(tx, ty) or 1
            t_ = i / (len(c) - 1); w = w0 * (1 - max(0, (t_ - .55) / .45) ** 1.5) + .8; L.append((p[0] - ty / n * w, p[1] + tx / n * w)); R.append((p[0] + ty / n * w, p[1] - tx / n * w))
        return L + R[::-1]
    for q in range(4):                                                   # (wavy: from the middle, bending one way then the other, the point turned out)
        for j, off in enumerate((28, 62)):
            sg = 1 if q in (0, 2) else -1; base = (-90 - off if q < 2 else 90 + off) if q in (0, 1) else None
            th0 = math.radians([-90 - off, -90 + off, 90 + off, 90 - off][q]); side = [-1, 1, 1, -1][q] * (1 if j == 0 else -1)
            c = []
            for i in range(31):
                t = i / 30; r = 40 + 74 * t; th = th0 + side * (.2 * math.sin(math.pi * 1.4 * t) + (.10 * ((t - .75) / .25) ** 2 if t > .75 else 0))
                c.append((SUN[0] + r * math.cos(th), SUN[1] + r * math.sin(th)))
            poly(ribbon_shape(c, 6), 'red')
    def spindle(ang, r1, w):
        c, s_ = math.cos(ang), math.sin(ang); L, R = [], []
        for i in range(61):
            t = i / 60; r = 36 + (r1 - 36) * t; hw = w / 2 * (.8 + .2 * math.sin(math.pi * t / .3 / 2)) if t < .3 else w / 2 * max(math.cos(math.pi / 2 * (t - .3) / .7), 0) ** .75
            hw = max(hw, .5); L.append((SUN[0] + r * c - hw * s_, SUN[1] + r * s_ + hw * c)); R.append((SUN[0] + r * c + hw * s_, SUN[1] + r * s_ - hw * c))
        return L + R[::-1]
    # the long rays, red, their yellow inside blending softly; the middle white, through yellow and orange to red
    rays = [(-math.pi / 2, 256), (math.pi / 2, 246), (0, 236), (math.pi, 234)]
    for ang, r1 in rays: poly(spindle(ang, r1, 34), 'red')
    glow = Image.new('RGB', size, INK['red']); gm = Image.new('L', size, 0); g = ImageDraw.Draw(glow); gd = ImageDraw.Draw(gm)
    for ang, r1 in rays:
        for w, dr, col in ((22, 16, 'orange'), (10, 50, 'yellow')): g.polygon(P(spindle(ang, r1 - dr, w)), fill=INK[col])
        gd.polygon(P(spindle(ang, r1 - 6, 26)), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(3.5 * k)); gm = gm.filter(ImageFilter.GaussianBlur(2.5 * k))
    im.paste(glow, (0, 0), gm)
    yy, xx = np.mgrid[0:size[1], 0:size[0]]; rr = np.hypot(xx / k - SUN[0], yy / k - SUN[1])
    stops = [(0, INK['core']), (14, INK['core']), (25, INK['yellow']), (36, INK['orange']), (46, INK['red'])]
    col = np.stack([np.interp(rr, [a_ for a_, _ in stops], [c[j] for _, c in stops]) for j in range(3)], -1)
    a_ = np.clip((47 - rr) / 2, 0, 1)[..., None]; base = np.asarray(im, float)
    im = Image.fromarray((base * (1 - a_) + col * a_).round().astype(np.uint8)); d = ImageDraw.Draw(im)
    # the banner: three pieces, edged in green, the side ones with rolled ends; the words
    left = [(232, 748), (372, 748), (394, 778), (226, 778)]
    mid = [(362, 790), (538, 790), (530, 822), (370, 822)]
    for pts in (left, mirror(left)): poly(pts, 'field'); line(pts, 4.5, 'ribbon', True)
    poly(mid, 'field'); line(mid, 4.5, 'ribbon', True)
    for f in (lambda p: p, mirror):
        line(f(bez((232, 748), (206, 746), (206, 768), (226, 768), n=10)), 4.5, 'ribbon')
        line(f(bez((246, 747), (244, 734), (250, 726), (260, 730), n=8)), 4, 'ribbon'); line(f([(256, 730), (262, 745)]), 4, 'ribbon')
    if os.path.exists(FONT):
        for text, cx, cy, size in (('THE GRAND', 306, 763, 22), ('DUCHY OF', 594, 763, 22), ('JEUNO', X, 806, 27)):
            f = ImageFont.truetype(FONT, round(size * k)); t = Image.new('L', (round(200 * k), round(40 * k)), 0); ImageDraw.Draw(t).text((t.width / 2, t.height / 2), text, font=f, fill=255, anchor='mm')
            im.paste(Image.new('RGB', t.size, INK['text']), (round(cx * k - t.width / 2), round(cy * k - t.height / 2)), t)
    return im.resize((px, px), Image.BOX)

if __name__ == '__main__':
    draw(int(sys.argv[2]) if len(sys.argv) > 2 else 512).save(sys.argv[1])
