"""The female and male signs, drawn again (numpy only).

The character list's pair (charinfo, in the brush hand of its Mistral race names) is traced from the game's own at its
true weight: how far each texel is fill rather than outline (from its brightness between the game's two colours) is
enlarged smoothly and cut at half (the fill's own edge, the anti-aliased texels counted for what they cover, never
thickened), a signed distance field of that smoothed a little (the texel steps gone), and its outline smoothed along
its own length (the last wiggles ironed out without thinning a stroke). The outline round them is added by the sheet,
the same step as the race names' (fonts\\charinfo_art.py).

The window title sheet's pair (menu2fon) is the same two signs made smaller: each fitted into the game's sign there
(fill and outline as tall as its ink, centred on it)."""
import numpy as np
from PIL import Image, ImageDraw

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

def fill_curves(curves, shape, ss=4):
    """closed curves filled even-odd (a ring's hole stays a hole), anti-aliased"""
    h, w = shape; im = np.zeros((h * ss, w * ss), np.uint8)
    for c in curves:
        m = Image.new('L', (w * ss, h * ss), 0)
        ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in c], fill=255)
        im ^= np.asarray(m)
    return np.asarray(Image.fromarray(im).resize((w, h), Image.LANCZOS), np.float32) / 255

def coverage(a, fill, edge):
    """how much of each texel is fill (0-1): its brightness between the outline's and the fill's, opaque texels only"""
    lum = a[..., :3].astype(np.float32).mean(-1)
    return np.clip((lum - float(np.mean(edge))) / (float(np.mean(fill)) - float(np.mean(edge))), 0, 1) * (a[..., 3] > 127)

def brush_sign(a, fill, edge, S, arc=1.0):
    """a character list sign from the game's texels around it (RGBA): its fill at true weight, at S per texel (0-1)"""
    c = coverage(a, fill, edge)
    up = np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((c.shape[1] * S, c.shape[0] * S), Image.BICUBIC), np.float32) / 255
    pad = S * 2
    d = blur(sdf(np.pad(up > 0.5, pad)), 0.5 * S)[pad:-pad, pad:-pad]
    t = np.clip(0.5 - d / 1.2, 0, 1)
    return fill_curves([smooth_loop(c_, arc * S) for c_ in loops(t - 0.5)], t.shape)

def fit_into(m, box, out_w, out_h, margin, S):
    """a fill mask m (any size) scaled to sit in box (x0, y0, x1, y1, inclusive texels) with margin texels of outline
    round it: as tall as the box holds (never wider), centred; returns a mask out_w x out_h texels at S per texel"""
    ys, xs = np.nonzero(m > 0.02)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    bw, bh = box[2] - box[0] + 1 - 2 * margin, box[3] - box[1] + 1 - 2 * margin
    k = min(bw / m.shape[1], bh / m.shape[0]) * S
    nw, nh = max(1, round(m.shape[1] * k)), max(1, round(m.shape[0] * k))
    small = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((nw, nh), Image.LANCZOS), np.float32) / 255
    out = np.zeros((out_h * S, out_w * S), np.float32)
    cx, cy = (box[0] + box[2] + 1) / 2 * S, (box[1] + box[3] + 1) / 2 * S
    x, y = int(round(cx - nw / 2)), int(round(cy - nh / 2))
    out[y:y + nh, x:x + nw] = small
    return out
