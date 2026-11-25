"""Windurst's crest (ui\\art\\crests\\windurst.png, kept in the repository: this is run again only to change it), drawn anew as shapes: the tree with its thin-gapped outline, five stars, and the border's vine with flowers and
berries, after the game's manual (its border's layout read with the help of fuzzyren's flag; nothing of either copied), from the
numbers below (a crest of 900 units).
usage: crest_windurst.py <out.png> [pixels]"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = dict(field=(253, 244, 156), tree=(38, 118, 22), rim=(94, 152, 40), gap=(222, 228, 136), starrim=(102, 162, 50), star=(252, 234, 24), orange=(255, 160, 18), edge=(28, 96, 30), line=(20, 40, 22), pale=(250, 246, 210),
           vine=(108, 186, 66), dark=(30, 104, 24), petal=(228, 66, 34), berry=(18, 98, 112))
C, K, X0 = 450, .9836, 458                                 # (the tree's points were read off a picture 915 wide)
def T(x, y): return C + (x - X0) * K, y * K

# the tree's left half, as strokes: points along each, and half its width at the start, the middle(s) and the end
BRANCHES = [
    ([(445, 351), (432, 319), (407, 294), (372, 275), (331, 258), (290, 242), (255, 228)], [13, 11, 10, 9, 9, 10, 12]),    # the upper bough
    ([(277, 237), (244, 218), (220, 189), (207, 163), (202, 140)], [6, 12, 15, 14, 9]),    # ... its leaf turned up
    ([(290, 240), (250, 232), (216, 246), (196, 282), (189, 323), (187, 352)], [9, 13, 16, 16, 13, 7]),    # ... and the one hanging
    ([(366, 276), (331, 270), (301, 289), (293, 336)], [7, 13, 17, 17]),    # to the side star
    ([(453, 195), (421, 179), (387, 175), (356, 193), (334, 220), (324, 238)], [10, 14, 16, 16, 12, 6]),    # the leaf under the top star
    ([(448, 407), (423, 389), (392, 379), (351, 380), (316, 397), (267, 423)], [30, 24, 18, 14, 12, 9]),    # the lower bough
    ([(290, 411), (244, 435), (200, 444), (159, 424), (139, 384), (133, 344)], [7, 9, 13, 16, 16, 9]),    # ... its leaf turned up
    ([(305, 403), (267, 422), (230, 409), (210, 378)], [5, 10, 12, 6]),    # ... the small one behind the star
    ([(358, 378), (324, 401), (302, 441), (295, 490), (300, 541), (308, 592)], [8, 16, 20, 20, 19, 16]),    # to the lower star
    ([(295, 409), (251, 449), (222, 510), (210, 581), (210, 651), (223, 734)], [7, 12, 18, 22, 22, 7]),    # the long leaf
    ([(453, 269), (453, 242), (444, 222), (436, 196)], [8, 8, 7, 6]),    # the fork under the top star
]
TRUNK = [(449, 250), (447, 300), (440, 336), (424, 362), (416, 392), (419, 424), (432, 456), (417, 480), (411, 506), (419, 544), (431, 584), (438, 630), (438, 668), (426, 700),
         (402, 722), (374, 730), (362, 744), (358, 766), (330, 776), (311, 796), (309, 806)]
STARS = [(458, 160, 54), (264, 358, 50), (653, 358, 50), (294, 616, 50), (622, 616, 50)]
# the border's upper left eighth: the vine, its curl, its leaves (foot, tip), the berries
VINE = [(46, 21), (49, 29), (58, 34), (76, 30), (97, 22), (118, 20), (145, 27), (172, 41), (194, 51), (216, 55), (238, 54), (261, 47), (283, 37), (302, 27), (320, 23.5), (337, 27), (357, 39), (381, 54), (403, 63), (428, 62), (446, 58)]
CURL = [(101, 21), (93, 33), (93, 48), (101, 59), (113, 60), (123, 54), (128, 43)]
LEAVES = [((226, 54), (205, 31)), ((197, 54), (176, 65)), ((295, 30), (269, 18)), ((287, 37), (272, 62)), ((349, 37), (331, 57)), ((381, 50), (367, 22))]
BERRIES = [(66, 45), (74, 52), (82, 59), (83, 49), (75, 43)]
PETALS = [((436, 58), (397, 51), 5.6), ((441, 56), (407, 35), 6.4), ((446, 55), (427, 25), 6.2), ((450, 55), (450, 23), 5)]     # (and mirrored; the outer ones first)

def draw(px):
    S = 4; k = px * S / 900; size = (px * S, px * S); im = Image.new('RGB', size, INK['field'])
    def smooth(p, n=10):
        """through the points (Catmull-Rom)"""
        p = [np.array(q, float) for q in p]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
        for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
            for j in range(n): t = j / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        return out + [p[-2]]
    def stroke(m, pts, half, grow=0., n=28):
        """a line of changing width with round ends, into the mask m"""
        d = ImageDraw.Draw(m); q = smooth(pts, n); w = smooth([(v, 0) for v in half], max(1, round(len(q) / max(1, len(half) - 1)) or 1)); w = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(w)), [v[0] for v in w]) + grow
        L = []; R = []
        for i, p in enumerate(q):
            t = q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]; t = t / max(np.hypot(*t), 1e-6); v = np.array([-t[1], t[0]]) * w[i]; L.append(tuple((p + v) * k)); R.append(tuple((p - v) * k))
            d.ellipse([c * k for c in (p[0] - w[i], p[1] - w[i], p[0] + w[i], p[1] + w[i])], fill=255)
        for i in range(len(q) - 1): d.polygon([L[i], L[i + 1], R[i + 1], R[i]], fill=255)
    def fat(m, pts, grow):
        d = ImageDraw.Draw(m); P = [(x * k, y * k) for x, y in pts]; d.polygon(P, fill=255)
        if grow > 0:
            d.line(P + P[:2], fill=255, width=round(2 * grow * k), joint='curve')
            for x, y in P: d.ellipse((x - grow * k, y - grow * k, x + grow * k, y + grow * k), fill=255)
    def mask(): return Image.new('L', size, 0)
    def lay(m, col): im.paste(Image.new('RGB', size, col), (0, 0), m)
    def both(m): return Image.fromarray(np.maximum(np.asarray(m), np.asarray(m)[:, ::-1]))
    # the tree, a thin pale gap, and its lighter outline
    half = [T(x, y) for x, y in TRUNK]; half = [tuple(v) for v in smooth(half, 6)]; trunk = half + [(2 * C - x, y) for x, y in reversed(half)]
    for grow, col in ((5.6, 'rim'), (2.2, 'gap'), (0, 'tree')):
        m = mask()
        for pts, w in BRANCHES: stroke(m, [T(*q) for q in pts], [v * K - 1.4 for v in w], grow)
        fat(m, trunk, grow); lay(both(m), INK[col])
    # the stars, each in a band of green
    for x, y, r in STARS:
        x, y = T(x, y); r *= K
        p = [(x + (r if i % 2 == 0 else r * .46) * math.sin(math.pi * i / 5), y - (r if i % 2 == 0 else r * .46) * math.cos(math.pi * i / 5)) for i in range(10)]
        for grow, col in ((7, 'starrim'), (0, 'star')): m = mask(); fat(m, p, grow); lay(m, INK[col])
    # the border: its ground, its vine on an eighth of it, turned and mirrored round
    d = ImageDraw.Draw(im)
    def box(x0, y0, x1, y1, col): d.rectangle((x0 * k, y0 * k, x1 * k - 1, y1 * k - 1), fill=col)
    def frame(a, b, col):
        for r in ((a, a, 900 - a, b), (a, 900 - b, 900 - a, 900 - a), (a, a, b, 900 - a), (900 - b, a, 900 - a, 900 - a)): box(*r, col)
    frame(0, 80, INK['orange']); frame(0, 3, INK['line']); frame(3, 6, INK['pale']); frame(6, 12, INK['edge']); frame(79, 88, INK['edge'])
    def round_(m):
        a = np.asarray(m); a = np.maximum(a, a[:, ::-1]); a = np.maximum(a, a[::-1]); return Image.fromarray(np.maximum(a, a.T))
    def leaf(m, a, b, w, grow, tip=.16):
        a, b = np.array(a, float), np.array(b, float); stroke(m, [a + (b - a) * t for t in (0, .3, .62, 1)], [w * .25, w * .9, w, w * tip], grow, 5)
    for grow, col in ((2.6, 'dark'), (0, 'berry')):
        m = mask()
        for x, y in BERRIES: stroke(m, [(x - .1, y), (x + .1, y)], [5, 5], grow * .6)
        lay(round_(m), INK[col])
    for a, b, w in PETALS:                                  # (each over the ones outside it)
        for grow, col in ((2, 'dark'), (0, 'petal')): m = mask(); leaf(m, a, b, w, grow, .74); lay(round_(m), INK[col])
    for grow, col in ((2.4, 'dark'), (0, 'vine')):
        m = mask(); stroke(m, VINE, [1.6, 3.8, 4.8, 4.4, 4, 3.6, 3.4, 3.4, 3.6, 3.8], grow); stroke(m, CURL, [3.4, 4, 3.4, 1], grow)
        for a, b in LEAVES: leaf(m, a, b, 5, grow)
        stroke(m, [(450, 61), (434, 63), (416, 60), (408, 56)], [5, 5, 4, 1.4], grow); stroke(m, [(450, 58), (450, 68)], [5, 1.2], grow)
        lay(round_(m), INK[col])
    return im.resize((px, px), Image.BOX)

if __name__ == '__main__':
    draw(int(sys.argv[2]) if len(sys.argv) > 2 else 512).save(sys.argv[1])
