"""Bastok's crest (ui\\art\\crests\\bastok.png, kept in the repository: this is run again only to change it), drawn anew as shapes: a gear of sixteen teeth, a disc with the arms of a cross, a shield with five towers, and the
patterned border; after the game's
manual (its border's layout read with the help of fuzzyren's flag; nothing of either copied), from the numbers below (a crest of 900 units), drawn as large as asked.
usage: crest_bastok.py <out.png> [pixels] [game|print]"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

# gear, disc and cross arms, shield's rim, the ring and its marks, field, border, gold, orange (the sides), tan (above and below), green, outline, towers
COLOURS = {
    'game': dict(gear=(39, 42, 147), disc=(11, 13, 133), arm=(73, 81, 167), rim=(104, 129, 211), ring=(158, 186, 236), field=(249, 241, 222), band=(54, 34, 104),
                 gold=(181, 165, 62), orange=(172, 144, 153), tan=(176, 152, 150), green=(60, 70, 146), line=(43, 27, 83), tower=(39, 42, 147), white=(234, 246, 255)),
    'print': dict(gear=(7, 49, 146), disc=(4, 33, 110), arm=(33, 94, 162), rim=(42, 108, 191), ring=(91, 188, 242), field=(254, 250, 229), band=(18, 48, 124),
                  gold=(212, 170, 34), orange=(201, 105, 54), tan=(208, 154, 74), green=(46, 84, 98), line=(8, 14, 44), tower=(5, 48, 143), white=(255, 255, 255)),
}
C = 450
TEETH, TIP, ROOT = 16, 386.7, 320.9                            # the gear: its teeth's ends, and the circle they stand on
TOOTH = 32.6, 23, 6.8                                          # half a tooth's width at its root and its end, its corners' roundness
DOT_R, DOT, RING, RING_W, MARK = 296.1, 7.4, 267, 6, 291     # the rivets, the ring, the marks out of it

def draw(px, look):
    c = COLOURS[look]; S = 4; k = px * S / 900; im = Image.new('RGB', (px * S, px * S), c['field']); d = ImageDraw.Draw(im)
    def P(pts): return [(x * k, y * k) for x, y in pts]
    def poly(pts, col): d.polygon(P(pts), fill=col)
    def box(x0, y0, x1, y1, col): d.rectangle((x0 * k, y0 * k, x1 * k - 1, y1 * k - 1), fill=col)
    def disc(x, y, r, col): d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=col)
    def turned(pts, a): co, si = math.cos(a), math.sin(a); return [(C + x * co - y * si, C + x * si + y * co) for x, y in pts]
    def rounded(pts, r, n=6):
        """a polygon with its corners rounded (those given a radius)"""
        out = []
        for i, (x, y) in enumerate(pts):
            if not r[i]: out.append((x, y)); continue
            (ax, ay), (bx, by) = pts[i - 1], pts[(i + 1) % len(pts)]; la, lb = math.hypot(ax - x, ay - y), math.hypot(bx - x, by - y)
            p = (x + (ax - x) / la * r[i], y + (ay - y) / la * r[i]); q = (x + (bx - x) / lb * r[i], y + (by - y) / lb * r[i])
            for j in range(n + 1): t = j / n; out.append(((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * x + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * y + t * t * q[1]))
        return out
    def bez(*p, n=24):
        return [tuple(sum(math.comb(len(p) - 1, i) * (1 - t) ** (len(p) - 1 - i) * t ** i * q[a] for i, q in enumerate(p)) for a in (0, 1)) for t in (j / n for j in range(n + 1))]
    def mirrored(half): return half + [(2 * C - x, y) for x, y in reversed(half)]
    # the border
    b = c['band']
    for r in ((0, 0, 900, 58), (0, 842, 900, 900), (0, 0, 58, 900), (842, 0, 900, 900)): box(*r, b)
    for x, y in ((0, 0), (778, 0), (0, 778), (778, 778)): box(x, y, x + 122, y + 122, b)
    for fx in (lambda v: v, lambda v: 900 - v):
        for fy in (lambda v: v, lambda v: 900 - v):
            def q(x0, y0, x1, y1, col): box(min(fx(x0), fx(x1)), min(fy(y0), fy(y1)), max(fx(x0), fx(x1)), max(fy(y0), fy(y1)), col)
            q(17, 19, 63, 65, c['gold'])
            q(77, 19, 109, 109, c['green']); q(19, 77, 109, 109, c['green'])               # (the corner's bracket: a slot in each arm, a hole where they meet)
            q(90, 19, 96, 70, b); disc(fx(93), fy(70), 3, b); q(19, 90, 70, 96, b); disc(fx(70), fy(93), 3, b); disc(fx(92), fy(92), 11, b)
            q(121, 19, 424, 47, c['tan']); q(17, 121, 46, 424, c['orange'])
            for i in range(5): disc(fx(31.5), fy(141 + 65.75 * i), 10, b)
            for x in (121, 211.5, 306.5, 401): q(x, 29, x + (23 if x in (121, 401) else 27), 47, c['green'])     # (blocks toward the field, and between them T's hanging from the edge)
            for x in (177.5, 272.5, 367): q(x - 20.5, 27, x + 20.5, 37, c['green']); q(x - 10, 19, x + 10, 28, c['green'])
    for x, y in ((450, 33), (450, 867), (31.5, 450), (868.5, 450)): box(x - 13.5, y - 14, x + 13.5, y + 14, c['gold'])
    w = 4
    for r in ((0, 0, 900, w), (0, 900 - w, 900, 900), (0, 0, w, 900), (900 - w, 0, 900, 900)): box(*r, c['line'])
    # the gear, its rivets, the disc and its ring
    a, e, r = TOOTH
    for i in range(TEETH):
        t = 2 * math.pi * i / TEETH
        poly(turned(rounded([(-a, -ROOT + 14), (-a * .98, -ROOT), (-e, -TIP), (e, -TIP), (a * .98, -ROOT), (a, -ROOT + 14)], [0, 0, r, r, 0, 0]), t), c['gear'])
    disc(C, C, ROOT, c['gear'])
    for i in range(TEETH):
        t = 2 * math.pi * i / TEETH; disc(C + DOT_R * math.sin(t), C - DOT_R * math.cos(t), DOT, c['white'])
        poly(turned([(-1.7, -MARK), (1.7, -MARK), (1.7, -RING), (-1.7, -RING)], t + math.pi / TEETH), c['ring'])
    disc(C, C, RING + RING_W / 2, c['ring']); disc(C, C, RING - RING_W / 2, c['disc'])
    # (a cross's arms, clear of the ring and of the shield: the upper, and two at the sides, wide toward the shield, their ends along its sides)
    arc = lambda h: [(x, C - math.sqrt(253 ** 2 - (x - C) ** 2)) for x in (C - h + 2 * h * j / 8 for j in range(9))]
    poly(arc(15.5) + bez((465.5, 198), (461, 222), (463, 234), (468.5, 252)) + bez((431.5, 252), (437, 234), (439, 222), (434.5, 198)), c['arm'])
    for m_ in (lambda x: x, lambda x: 2 * C - x):
        edge = [(C - math.sqrt(255 ** 2 - y * y), C + y) for y in (14 - 28 * j / 8 for j in range(9))]
        poly([(m_(x), y) for x, y in edge + bez((195, 436), (216, 442), (246, 436), (271.5, 424.5)) + bez((274.5, 475.5), (247, 464), (216, 458), (195, 464))], c['arm'])
    # the shield
    rim = mirrored([(C, 264)] + [(269.5, 264), (286, 500)] + bez((286, 500), (292, 602), (352, 664), (C, 707)))
    field = mirrored([(C, 286)] + [(292, 286), (309, 500)] + bez((309, 500), (315, 589), (368, 641), (C, 678)))
    poly(rim, c['rim']); poly(field, c['white'])
    # its towers, cut to the shield
    m = Image.new('L', im.size, 0); dm = ImageDraw.Draw(m); t_ = Image.new('L', im.size, 0); dt = ImageDraw.Draw(t_)
    inner = mirrored([(C, 286)] + [(296.5, 286), (313.5, 500)] + bez((313.5, 500), (319.5, 585), (371, 636), (C, 672)))
    dm.polygon(P(inner), fill=255)
    def tower(x, top, neck, y_neck, wide, shoulder, foot, inward=0):
        left = [(x - neck, top + 3), (x - neck + 3, top)]; left = left[::-1]
        left += [(x - neck, y_neck)] + bez((x - neck, y_neck), (x - neck - 1, y_neck + (shoulder - y_neck) * .42), (x - wide, shoulder - (shoulder - y_neck) * .46), (x - wide, shoulder)) + [(x - foot, 720)]
        return left + [(2 * x - px_, y) for px_, y in reversed(left)]
    for s in (-1, 1): dt.polygon(P(rounded([(C + s * 65 - 12.5, 371), (C + s * 65 + 12.5, 371), (C + s * 65 + 12.5, 522), (C + s * 65 - 12.5, 522)], [3, 3, 0, 0])), fill=255)     # (the two behind)
    def cut(shape, g):                                     # (each tower in front stands clear of those behind it)
        n = Image.new('L', im.size, 0); dn = ImageDraw.Draw(n); dn.polygon(P(shape), fill=255); dn.line(P(shape + shape[:1]), fill=255, width=round(g * 2 * k), joint='curve')
        t_.paste(0, (0, 0), n); dt.polygon(P(shape), fill=255)
    side = rounded([(338, 426), (359.5, 426), (359.5, 474)], [3, 3, 0])                    # (the two at the sides: steep outside, sweeping out toward the middle one)
    side += bez((359.5, 474), (358.5, 499), (371, 508), (391.5, 525)) + [(391.5, 720), (300, 720), (300, 560)] + bez((316, 523), (328, 506), (338, 499), (338, 474))
    for m_ in (lambda x: x, lambda x: 2 * C - x): cut([(m_(x), y) for x, y in side], 4.5)
    cut(tower(C, 293, 17, 444, 49.5, 530, 49), 8)
    im.paste(Image.new('RGB', im.size, c['tower']), (0, 0), Image.fromarray(np.minimum(np.asarray(m), np.asarray(t_))))
    return im.resize((px, px), Image.BOX)

if __name__ == '__main__':
    draw(int(sys.argv[2]) if len(sys.argv) > 2 else 512, sys.argv[3] if len(sys.argv) > 3 else 'game').save(sys.argv[1])
