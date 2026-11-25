"""The Friend List's online status pictures (the sheet "msgicon": Invisible's question mark, a page, Online's pulse, Away's dots) in HD,
drawn flat as the game's are, in the proportions of PlayOnline's own larger copies (a thinner ring, a larger face): one ring, one pale face and one blue for all, each sign flowing into the ring where it meets it. The
question mark is TeX Gyre Heros Cn Bold's (fonts/free), placed on the game's. The dots are the nameplates' Away icon too
(ui/art/dots_flat.png). Fitted to the game's 32 texels, made even and in the middle.
usage: flat_icons.py <msgicon.tex> <out.png>     the sheet
       flat_icons.py --art <ui/art folder>       dots_flat.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

N = 1024                                                   # (drawn this large, then reduced)
Y, X = (np.mgrid[0:N, 0:N] + 0.5) * 32 / N                 # texels
RIM, RING, SIGN = (3, 36, 62), ((12, 76, 117), (8, 64, 102)), ((50, 106, 152), (46, 99, 144))
FACE = (219, 234, 248), (210, 227, 243)                    # (two colours: at the top, at the bottom)
C, OUTER, INNER = 16.0, 15.9, 13.55
DOT, SIDE = 3.5, 10.05                                     # the dots' radius; how far out the outer two are
PULSE, PULSE_W = [(1, 16), (8.6, 16), (12.5, 9.0), (19.5, 23.0), (23.4, 16), (31, 16)], 4.1
PULSE_T = 3.4                                              # (the slanted strokes' width)
MARK = (8.95, 4.9, 14.6, 17.45)                            # the question mark's box (its hook: left, top, width, height)
MARK_DOT = (16.0, 28.3, 4.15)
PAGE = [(1.4, 3.3), (15.8, 3.3), (30.6, 16.2), (30.6, 28.7), (1.4, 28.7)]    # (the middle of its outline)
PAGE_W = 2.2                                              # (its outline, as wide as the rings)
PAGE_STYLE = 'b'                                           # the folded corner: a, outlined; b, its back shaded; c, its fold in the signs' blue
FLAP = (232, 241, 250), (170, 198, 222)                    # (b: the corner's back, from its fold to its tip)
FLOW = 1.1                                                 # (how far a sign's edge flows along the ring's where they meet)

def s(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def cover(d): return np.clip(0.5 - d * N / 32, 0, 1)
def circle(x, y, r): return np.hypot(X - x, Y - y) - r

def rounded(p, radii):
    """a polygon's points, its corners rounded (one radius each)"""
    p = np.array(p, float); n = len(p); out = []
    for i, r in enumerate(radii):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = (a - b) / np.hypot(*(a - b)), (c - b) / np.hypot(*(c - b))
        if r <= 0: out.append(b[None]); continue
        half = np.arccos(np.clip(u @ v, -1, 1)) / 2; t = r / np.tan(half)
        o = b + (u + v) / np.hypot(*(u + v)) * r / np.sin(half)
        a0 = np.arctan2(*(b + u * t - o)[::-1]); a1 = np.arctan2(*(b + v * t - o)[::-1])
        d = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
        k = a0 + d * np.linspace(0, 1, 25); out.append(o + r * np.stack([np.cos(k), np.sin(k)], 1))
    return np.concatenate(out)

def polygon(p):
    """the distance to a closed line, negative inside"""
    p = np.asarray(p, float); best = np.full(X.shape, 1e9); inside = np.zeros(X.shape, bool)
    for (x0, y0), (x1, y1) in zip(p, np.roll(p, -1, 0)):
        dx, dy = x1 - x0, y1 - y0; L = dx * dx + dy * dy
        if L < 1e-12: continue
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L, 0, 1)
        np.minimum(best, (X - x0 - t * dx) ** 2 + (Y - y0 - t * dy) ** 2, out=best)
        if dy: inside ^= ((y0 > Y) != (y1 > Y)) & (X < dx * (Y - y0) / dy + x0)
    d = np.sqrt(best); return np.where(inside, -d, d)

def stroke(p, w):
    """a line of points as wide as w (one width, or one for each piece), its corners sharp: the polygon round it"""
    p = np.asarray(p, float); n = len(p); w = np.broadcast_to(np.asarray(w, float), (n - 1,))
    d = np.diff(p, axis=0); d /= np.hypot(*d.T)[:, None]; nrm = np.stack([-d[:, 1], d[:, 0]], 1); sides = []
    for sg in (1, -1):
        q = [p[0] + sg * nrm[0] * w[0] / 2]
        for i in range(1, n - 1):                          # (where the two pieces' edges meet)
            a, b = p[i] + sg * nrm[i - 1] * w[i - 1] / 2, p[i] + sg * nrm[i] * w[i] / 2
            cr = d[i - 1][0] * d[i][1] - d[i - 1][1] * d[i][0]
            q.append(b if abs(cr) < 1e-6 else a + d[i - 1] * (((b - a)[0] * d[i][1] - (b - a)[1] * d[i][0]) / cr))
        sides.append(q + [p[-1] + sg * nrm[-1] * w[-1] / 2])
    return np.array(sides[0] + sides[1][::-1])

def letter(ch, font, box):
    """a letter's upper part (its dot left out) in a box, as a distance"""
    f = ImageFont.truetype(font, 1400); x0, y0, x1, y1 = f.getbbox(ch)
    im = Image.new('L', (x1 - x0, y1 - y0)); ImageDraw.Draw(im).text((-x0, -y0), ch, 255, font=f)
    a = np.asarray(im) > 127; rows = a.any(1); cut = next(y for y in range(len(rows) * 2 // 5, len(rows)) if not rows[y]); a = a[:cut]
    xs = np.where(a.any(0))[0]; a = a[:, xs[0]:xs[-1] + 1]
    # the outline's points (where a row's or column's coverage changes), placed in the box
    h, w = a.shape; e = np.pad(a, 1); pts = []
    ys, xs = np.nonzero(e[1:-1, 1:] != e[1:-1, :-1]); pts.append(np.stack([xs, ys + 0.5], 1))
    ys, xs = np.nonzero(e[1:, 1:-1] != e[:-1, 1:-1]); pts.append(np.stack([xs + 0.5, ys], 1))
    p = np.concatenate(pts) * [box[2] / w, box[3] / h] + [box[0], box[1]]
    u = ((X - box[0]) / box[2] * w).astype(int); v = ((Y - box[1]) / box[3] * h).astype(int)
    inside = np.zeros(X.shape, bool); ok = (X >= box[0]) & (Y >= box[1]) & (u < w) & (v < h); inside[ok] = a[v[ok], u[ok]]
    best = np.full(X.shape, 4.0)
    near = (X > box[0] - 1.5) & (X < box[0] + box[2] + 1.5) & (Y > box[1] - 1.5) & (Y < box[1] + box[3] + 1.5)
    gx, gy = X[near], Y[near]; b = np.full(gx.shape, 16.0); cell = {}
    for q in p: cell.setdefault((int(q[0] // 1.5), int(q[1] // 1.5)), []).append(q)
    kx, ky = (gx // 1.5).astype(int), (gy // 1.5).astype(int)
    for cx, cy in set(zip(kx.tolist(), ky.tolist())):
        m = (kx == cx) & (ky == cy); c = [q for i in (-1, 0, 1) for k in (-1, 0, 1) for q in cell.get((cx + i, cy + k), [])]
        if not c: continue
        c = np.array(c); o = b[m]; mx, my = gx[m], gy[m]
        for t in range(0, len(c), 64): o = np.minimum(o, ((mx[:, None] - c[t:t + 64, 0]) ** 2 + (my[:, None] - c[t:t + 64, 1]) ** 2).min(1))
        b[m] = o
    best[near] = np.sqrt(b); return np.where(inside, -best, best)

def flow(a, b, k):
    """two shapes joined, the corner between them filled round (distances)"""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)

def tone(c):
    t = ((Y - 2) / 28).clip(0, 1)[..., None]; return np.array(c[0], float) + (np.array(c[1], float) - np.array(c[0], float)) * t
def over(rgb, c, a): return rgb + (np.asarray(c, float) - rgb) * a[..., None]

def ground(outer, inner):
    """the ring, a thin dark line round it, and the face inside it (two distances), each edge clean"""
    rgb = over(tone(RING), RIM, 1 - cover(outer + 0.55))
    return over(rgb, tone(FACE), cover(inner))

def shapes(name):
    """a round picture's signs, as distances"""
    if name == 'dots': return [circle(C + k * SIDE, C, DOT) for k in (-1, 0, 1)]
    if name == 'pulse':
        # (its tips a little blunt, the corners inside it round)
        p = stroke(PULSE, [PULSE_W, PULSE_T, PULSE_T, PULSE_T, PULSE_W]); n = len(p)
        area = lambda i: np.cross(p[i] - p[i - 1], p[(i + 1) % n] - p[i]); turn = np.sign(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(n)))
        return [polygon(rounded(p, [0.18] * n))]
    here = os.path.dirname(os.path.abspath(__file__))
    return [letter('?', os.path.join(here, '..', 'fonts', 'free', 'texgyreheroscn-bold.otf'), MARK), circle(*MARK_DOT)]

def picture(name):
    """(colour, opacity), 0-255 and 0-1, N across"""
    if name == 'page':
        mid = polygon(rounded(PAGE, (1.5, 0, 0, 1.5, 1.5))); outer, inner = mid - PAGE_W / 2, mid + PAGE_W / 2
        a, b = PAGE[1], PAGE[2]; corner = (a[0], b[1])
        fold = polygon(stroke([(a[0], a[1] - 2), corner, (b[0] + 2, b[1])], PAGE_W))
        flap = polygon([a, corner, b])
        rgb = ground(outer, np.maximum(inner, -fold))
        if PAGE_STYLE == 'b':                              # (the paper's back, darker toward the tip: across the corner)
            t = (((X - corner[0]) * (b[0] - corner[0]) + (corner[1] - Y) * (corner[1] - a[1])) / ((b[0] - corner[0]) * (corner[1] - a[1]))).clip(0, 1)
            back = np.array(FLAP[0], float) + (np.array(FLAP[1], float) - np.array(FLAP[0], float)) * t[..., None]
            rgb = over(rgb, back, cover(np.maximum(flap, -fold)) * cover(inner))
        if PAGE_STYLE == 'c': rgb = over(rgb, tone(SIGN), cover(fold) * cover(inner))
        return rgb, cover(outer)
    else:
        rr = np.hypot(X - C, Y - C); outer, inner = rr - OUTER, rr - INNER; signs = shapes(name)
    d = np.min([flow(q, -inner, 0.35 if name == 'page' else FLOW) for q in signs], 0)  # (outside the face everything is ring: only the face's part shows)
    rgb = ground(outer, np.maximum(inner, -d))
    return over(rgb, tone(SIGN), cover(d) * (1 - s((inner + 0.6) / 1.8))), cover(outer)      # (it runs into the ring)

def reduced(name, n):
    """the picture n pixels across, RGBA"""
    rgb, a = picture(name); k = N // n
    m = lambda v: v.reshape((n, k, n, k) + v.shape[2:]).mean((1, 3))
    A = m(a); P = m(rgb * a[..., None]); rgb_ = np.where(A[..., None] > 1e-3, P / np.maximum(A, 1e-3)[..., None], np.array(RIM))
    return np.dstack([rgb_, A * 255]).round().clip(0, 255).astype(np.uint8)

CELLS = {'mark': (0, 0), 'page': (32, 0), 'pulse': (0, 32), 'dots': (32, 32)}

if __name__ == '__main__':
    if sys.argv[1] == '--art':
        Image.fromarray(reduced('dots', N), 'RGBA').save(os.path.join(sys.argv[2], 'dots_flat.png')); print('dots_flat.png written')
    else:
        K = 8
        out = np.zeros((64 * K, 64 * K, 4), np.uint8)
        for name, (x, y) in CELLS.items(): out[y * K:(y + 32) * K, x * K:(x + 32) * K] = reduced(name, 32 * K)
        Image.fromarray(out, 'RGBA').save(sys.argv[2]); print('msgicon: four flat pictures ->', sys.argv[2])
