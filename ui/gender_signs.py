"""The female and male signs, drawn again (numpy only).

The character list's pair (charinfo, in the brush hand of its Mistral race names) is traced from the game's own: each
sign's texels enlarged as blocks, a signed distance field of that smoothed a little (the texel steps gone, its strokes as
thick as the game's), thickened to the stroke weight of the Mistral race names on the same sheet (measured as the sheet is
built), and its outline smoothed along its own length (the last wiggles ironed out without thinning a stroke).

The window title sheet's pair (menu2fon) is too small to trace (about 11 texels): a ring with a filled arrowhead and a
ring with a cross, true shapes (the arrow at 45 degrees, the stem straight down the ring's middle, the bar centred on it)
placed and sized on the game's, at its weight (a texel)."""
import math
import numpy as np
from PIL import Image, ImageDraw

# --- shapes as distance fields (texels; negative inside) ------------------------------------------------------------
def grid(S, x0, y0, w, h):
    y, x = np.mgrid[0:h * S, 0:w * S]
    return x0 + (x + 0.5) / S, y0 + (y + 0.5) / S

def seg(X, Y, ax, ay, bx, by, w):
    dx, dy = bx - ax, by - ay; L2 = max(dx * dx + dy * dy, 1e-9)
    t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
    return np.hypot(X - (ax + t * dx), Y - (ay + t * dy)) - w / 2

def ring(X, Y, cx, cy, r, w):
    return np.abs(np.hypot(X - cx, Y - cy) - r) - w / 2

def tri(X, Y, pts):
    (ax, ay), (bx, by), (cx, cy) = pts
    d = np.minimum(np.minimum(seg(X, Y, ax, ay, bx, by, 0), seg(X, Y, bx, by, cx, cy, 0)), seg(X, Y, cx, cy, ax, ay, 0))
    side = lambda px, py, qx, qy: (qx - px) * (Y - py) - (qy - py) * (X - px)
    s1, s2, s3 = side(ax, ay, bx, by), side(bx, by, cx, cy), side(cx, cy, ax, ay)
    inside = ((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))
    return np.where(inside, -d, d)

# the window title sheet's pair: fitted to the game's texels (menu2fon, texels 114-162 by 0-18) by score, 2026-11-30
MALE = dict(cx=121.1, cy=11.9, r=2.5, w=1.0, shaft=7.9, head=4.0)     # (ring; shaft beyond it at 45 degrees; head's length)
FEMALE = dict(cx=139.65, cy=7.25, r=2.35, w=1.0, foot=15.4, bar_y=11.4, bar=3.15)

def male(X, Y, cx, cy, r, w, shaft, head):
    a = -math.pi / 4; tx, ty = cx + (r + shaft) * math.cos(a), cy + (r + shaft) * math.sin(a)
    ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
    d = np.minimum(ring(X, Y, cx, cy, r, w), seg(X, Y, ex, ey, tx - head * 0.5 * math.cos(a), ty - head * 0.5 * math.sin(a), w))
    bx, by = tx - head * math.cos(a), ty - head * math.sin(a); nx, ny = -math.sin(a), math.cos(a)
    return np.minimum(d, tri(X, Y, [(tx, ty), (bx + nx * head * 0.55, by + ny * head * 0.55), (bx - nx * head * 0.55, by - ny * head * 0.55)]))

def female(X, Y, cx, cy, r, w, foot, bar_y, bar):
    d = np.minimum(ring(X, Y, cx, cy, r, w), seg(X, Y, cx, cy + r, cx, foot, w))
    return np.minimum(d, seg(X, Y, cx - bar, bar_y, cx + bar, bar_y, w))

def title_pair(S, x0=114, y0=0, x1=162, y1=18):
    """the window title sheet's two signs as one fill mask at S per texel over (x0, y0)-(x1, y1)"""
    X, Y = grid(S, x0, y0, x1 - x0, y1 - y0)
    d = np.minimum(male(X, Y, **MALE), female(X, Y, **FEMALE))
    return np.clip(0.5 - d * S / 1.2, 0, 1)

# --- tracing (the character list's pair) ----------------------------------------------------------------------------
def sdf(binary):
    """signed distance (pixels) to the edge, negative inside (two-pass 3-4 chamfer: the signs are small)"""
    def dt(m):
        h, w = m.shape; d = np.where(m, 0.0, 1e9)
        for y in range(h):
            row = d[y]
            if y > 0:
                up = d[y - 1]; row = np.minimum(row, up + 3)
                row[1:] = np.minimum(row[1:], up[:-1] + 4); row[:-1] = np.minimum(row[:-1], up[1:] + 4)
            for x in range(1, w): row[x] = min(row[x], row[x - 1] + 3)
            d[y] = row
        for y in range(h - 1, -1, -1):
            row = d[y]
            if y < h - 1:
                dn = d[y + 1]; row = np.minimum(row, dn + 3)
                row[1:] = np.minimum(row[1:], dn[:-1] + 4); row[:-1] = np.minimum(row[:-1], dn[1:] + 4)
            for x in range(w - 2, -1, -1): row[x] = min(row[x], row[x + 1] + 3)
            d[y] = row
        return d / 3.0
    return dt(binary) - dt(~binary)

def blur(a, sigma):
    r = int(3 * sigma) + 1; k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    a = np.pad(a, r, mode='edge')
    a = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, a)
    return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, a)

def traced(mask, S, smooth=0.9, grow=0.0):
    """the texels (bool) as a smooth shape at S per texel: coverage 0-1"""
    pad = S * 2
    d = blur(sdf(np.pad(np.repeat(np.repeat(mask, S, 0), S, 1), pad)), smooth * S)[pad:-pad, pad:-pad]
    return np.clip(0.5 - (d - grow * S) / 1.2, 0, 1)

def weight(cov):
    """a shape's stroke weight (pixels): twice the inside distance along its ridges (median)"""
    b = cov > 0.5; d = -sdf(b); d[~b] = 0
    r = ((d >= np.roll(d, 1, 0)) & (d >= np.roll(d, -1, 0))) | ((d >= np.roll(d, 1, 1)) & (d >= np.roll(d, -1, 1)))
    r &= d > 1.5
    return 2 * float(np.median(d[r])) if r.any() else 0.0

def loops(f):
    """the zero line of f (inside > 0) as closed curves (marching squares), in pixels"""
    h, w = f.shape; f = np.pad(f, 1, constant_values=-1.0); out = []
    lerp = lambda a, b, pa, pb: (pa[0] + (pb[0] - pa[0]) * a / (a - b), pa[1] + (pb[1] - pa[1]) * a / (a - b))
    for y in range(h + 1):
        for x in range(w + 1):
            v = (f[y, x], f[y, x + 1], f[y + 1, x + 1], f[y + 1, x])
            inside = [q > 0 for q in v]
            if all(inside) or not any(inside): continue
            p = ((x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)); e = {}
            for i in range(4):
                j = (i + 1) % 4
                if inside[i] != inside[j]: e[i] = lerp(v[i], v[j], p[i], p[j])
            k = list(e)
            if len(k) == 2: out.append((e[k[0]], e[k[1]]))
            else: out.append((e[0], e[1])); out.append((e[2], e[3]))
    key = lambda q: (round(q[0], 4), round(q[1], 4)); adj = {}
    for a, b in out:
        adj.setdefault(key(a), []).append(key(b)); adj.setdefault(key(b), []).append(key(a))
    seen, res = set(), []
    for start in list(adj):
        if start in seen: continue
        lp = [start]; seen.add(start); prev, cur = None, start
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt: break
            prev, cur = cur, nxt[0]; seen.add(cur); lp.append(cur)
        if len(lp) > 8: res.append(np.array(lp, np.float64) - 1.0)
    return res

def smooth_loop(pts, sigma):
    """a closed curve smoothed along its own length (sigma: pixels of arc)"""
    seg_ = np.hypot(*np.diff(np.vstack([pts, pts[:1]]), axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg_)]); L = s[-1]
    n = max(16, int(L / 0.5)); t = np.linspace(0, L, n, endpoint=False)
    xs = np.interp(t, s, np.append(pts[:, 0], pts[0, 0])); ys = np.interp(t, s, np.append(pts[:, 1], pts[0, 1]))
    sd = sigma / (L / n); r = int(3 * sd) + 1; k = np.exp(-0.5 * (np.arange(-r, r + 1) / sd) ** 2); k /= k.sum()
    wrap = lambda v: np.convolve(np.concatenate([v[-r:], v, v[:r]]), k, 'valid')
    return np.column_stack([wrap(xs), wrap(ys)])

def fill(curves, shape, ss=4):
    """closed curves filled even-odd (a ring's hole stays a hole), anti-aliased"""
    h, w = shape; im = np.zeros((h * ss, w * ss), np.uint8)
    for c in curves:
        m = Image.new('L', (w * ss, h * ss), 0)
        ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in c], fill=255)
        im ^= np.asarray(m)
    return np.asarray(Image.fromarray(im).resize((w, h), Image.LANCZOS), np.float32) / 255

def brush_sign(mask, S, mistral_weight, smooth=0.9, arc=1.0):
    """a character list sign: traced, at the Mistral race names' stroke weight (texels), its outline smoothed along it"""
    t = traced(mask, S, smooth)
    t = traced(mask, S, smooth, (mistral_weight - weight(t) / S) / 2)
    return fill([smooth_loop(c, arc * S) for c in loops(t - 0.5)], t.shape)
