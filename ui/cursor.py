"""The menu cursor in HD. The game's is six frames of a faceted pointer, a kite-shaped tail and a concave-backed head,
whose facets catch a glint that moves from frame to frame. Each frame is drawn again from its shapes: the head's two
faces (above and below the ridge from its notch to its tip) and the tail's four, each filled with the colour
gradient that best fits the game's own pixels on that facet (so the glint moves as it did), a dark edge around, at
the game's opacity.
Variants: faithful (as above); polished (a specular streak along the upper face and a bright rim on its top edge);
soft (the facets' joins softened); glass (see-through, bright where the facets meet and just inside the edge, a
crisp glint where each frame's light is brightest, a little more opaque toward the edge); grey (the glass cursor in
greys, as bright as the game's arrows' white: hdui draws the network window's arrows with it, tinted by their green).
usage: cursor.py <cursor.tex> <out.png> [variant] [comparison.png]"""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
sys.path.insert(0, here)
from textures import load
from hud import Sheet, poly, grid

K = 8
CELLS = [(0, 1), (32, 1), (0, 22), (32, 22), (0, 43), (32, 43)]   # each frame's top left: where its shape starts (32 x 21;
# the first two rows' frames start a texel below their 21-texel cells, the last row's at its top: drawn alike, the
# frames would hop a texel as the cursor animates)
# in a frame's own texels: the head (its notch at the back), the tail, and where the facets meet
HEAD = [(10.0, 0.0), (31.9, 9.6), (10.0, 19.8), (14.0, 9.6)]
NOTCH, TIP = (14.0, 9.6), (31.9, 9.6)
TAIL_C = (5.6, 9.6)
TAIL = [(0.0, 9.6), (5.0, 4.2), (12.8, 9.6), (5.0, 15.0)]

def facets():
    up = [HEAD[0], TIP, NOTCH]
    lo = [NOTCH, TIP, HEAD[2]]
    t = TAIL
    return [up, lo, [t[0], t[1], TAIL_C], [t[1], t[2], TAIL_C], [t[2], t[3], TAIL_C], [t[3], t[0], TAIL_C]]

def seg_dist(X, Y, a, b):
    ax, ay = a; bx, by = b
    vx, vy = bx - ax, by - ay
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / max(vx * vx + vy * vy, 1e-9), 0, 1)
    return np.hypot(X - (ax + t * vx), Y - (ay + t * vy))

def edge_dist(X, Y, pts):
    return np.min([seg_dist(X, Y, pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))], 0)

def fit(p, cell, pts):
    """the least-squares colour plane (rgb = a + b x + c y) of the game's pixels well inside the facet"""
    cx, cy = cell
    S = 16
    m = poly(S, 0, 0, 32, 21, pts)
    # pixels of the frame whose centre is inside the facet, by more than an edge's width
    cov = m.reshape(21, S, 32, S).mean((1, 3))
    a = p[cy:cy + 21, cx:cx + 32].astype(np.float32)
    ok = (cov > 0.95) & (a[..., 3] > 60)
    ys, xs = np.nonzero(ok)
    if len(xs) < 3:
        ok = (cov > 0.5) & (a[..., 3] > 30); ys, xs = np.nonzero(ok)
    col = a[ys, xs, :3] / 255
    M = np.stack([np.ones(len(xs)), xs + 0.5, ys + 0.5], 1)
    coef, *_ = np.linalg.lstsq(M, col, rcond=None)
    return coef                                                 # 3 x 3: rows a, b, c

def edge_colour(p, cell):
    cx, cy = cell
    a = p[cy:cy + 21, cx:cx + 32].astype(np.float32)
    m = (a[..., 3] > 0) & (a[..., 3] < 60)
    return a[m][:, :3].mean(0) / 255 if m.any() else np.array([0.2, 0.12, 0.06])

def frame(p, cell, variant, S):
    W, H = 32, 21
    X, Y = grid(S, 0, 0, W, H)
    out = np.maximum(poly(S, 0, 0, W, H, HEAD), poly(S, 0, 0, W, H, TAIL))
    from hud import grow
    edge_w = 0.55
    sil = out
    body = np.clip(sil - (grow(1 - sil, edge_w, S) > 0.5) * 1.0, 0, 1)   # the silhouette less an edge
    rgb = np.zeros((H * S, W * S, 3), np.float32)
    cover = np.zeros((H * S, W * S), np.float32)
    fs = facets()
    for i, pts in enumerate(fs):
        m = poly(S, 0, 0, W, H, pts)
        if variant == 'soft':
            from hud import grow as g2
            m = np.clip(m * 0.85 + g2(m, 0.5, S) * 0.15, 0, 1)
        coef = fit(p, cell, pts)
        c = coef[0] + coef[1] * X[..., None] + coef[2] * Y[..., None]
        rgb += c.clip(0, 1) * m[..., None]; cover += m
    rgb = rgb / np.maximum(cover, 1e-6)[..., None]
    if variant == 'polished':
        # a streak of light along the upper face, near its top edge, and a bright rim along that edge
        ax, ay = HEAD[0]; bx, by = TIP
        ux, uy = bx - ax, by - ay; L = np.hypot(ux, uy); ux, uy = ux / L, uy / L
        dist = (X - ax) * (-uy) + (Y - ay) * ux                 # from the top edge, into the face
        along = ((X - ax) * ux + (Y - ay) * uy) / L
        up = poly(S, 0, 0, W, H, fs[0])
        streak = np.exp(-0.5 * ((dist - 2.2) / 0.9) ** 2) * np.clip(1 - np.abs(along - 0.45) * 2.2, 0, 1) * up
        rim = np.exp(-0.5 * ((dist - 0.75) / 0.35) ** 2) * up * np.clip(along * 3, 0, 1)
        rgb = rgb + (streak * 0.35 + rim * 0.25)[..., None]
    A0 = p[cell[1]:cell[1] + 21, cell[0]:cell[0] + 32, 3].max() / 255.0   # the game's opacity
    A = sil * A0
    if variant == 'glass':
        lum = rgb.mean(-1)
        ridge = np.minimum(seg_dist(X, Y, NOTCH, TIP), np.minimum(np.minimum(seg_dist(X, Y, TAIL[0], TAIL[2]), seg_dist(X, Y, TAIL[1], TAIL[3])), 9))
        ridge_l = np.exp(-0.5 * (ridge / 0.45) ** 2) * sil      # (soft: a fold catching the light, not a drawn line)
        din = np.minimum(np.where(poly(S, 0, 0, W, H, HEAD) > 0.5, edge_dist(X, Y, HEAD), 9), np.where(poly(S, 0, 0, W, H, TAIL) > 0.5, edge_dist(X, Y, TAIL), 9))
        rim = np.exp(-0.5 * ((din - 0.75) / 0.3) ** 2) * sil      # light caught just inside the edge
        # the glint: where this frame's light is brightest on the head, a small hot spot
        head = poly(S, 0, 0, W, H, HEAD)
        hl = np.where(head > 0.5, lum, -1); iy, ix = np.unravel_index(np.argmax(hl), hl.shape)
        gx, gy = X[iy, ix], Y[iy, ix]
        glint = np.exp(-0.5 * (((X - gx) / 1.6) ** 2 + ((Y - gy) / 0.8) ** 2)) * head
        boost = (lum - lum[sil > 0.5].mean()) * 0.25              # the facets' contrast, a little stronger
        rgb = (rgb + boost[..., None] + (ridge_l * 0.05 + rim * 0.2 + glint * 0.5)[..., None]).clip(0, 1)
        # the folds across the middle: the facets blended into each other there, so the fold is a turn of the light,
        # not an edge
        from PIL import ImageFilter
        soft = np.stack([np.asarray(Image.fromarray((rgb[..., i] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9 * S)), np.float32) / 255 for i in range(3)], -1)
        w = np.exp(-0.5 * (ridge / 0.9) ** 2)[..., None] * 0.85
        rgb = rgb * (1 - w) + soft * w
        A = sil * np.clip(A0 * (1.0 + 0.45 * np.exp(-0.5 * (din / 0.9) ** 2) + 0.5 * glint + 0.25 * ridge_l), 0, 1)
    if variant == 'crystal':
        rgb, A = crystal(p, cell, rgb, sil, body, X, Y, S)
        return np.dstack([rgb, A]).astype(np.float32)
    rgb = rgb.clip(0, 1)
    ec = edge_colour(p, cell) * 0.7
    col = rgb * body[..., None] + ec * (1 - body[..., None])
    if variant == 'glass': A = np.maximum(A, (1 - body) * sil * min(1.0, A0 * 1.4))
    return np.dstack([col, A]).astype(np.float32)

def alpha_fit(p, cell, pts):
    """the least-squares opacity plane (a + b x + c y) of the game's pixels inside the facet"""
    cx, cy = cell
    S = 16
    cov = poly(S, 0, 0, 32, 21, pts).reshape(21, S, 32, S).mean((1, 3))
    a = p[cy:cy + 21, cx:cx + 32, 3].astype(np.float32) / 255
    ys, xs = np.nonzero(cov > 0.6)
    if len(xs) < 3: return np.array([a[cov > 0.2].mean() if (cov > 0.2).any() else 0.3, 0, 0])
    M = np.stack([np.ones(len(xs)), xs + 0.5, ys + 0.5], 1)
    coef, *_ = np.linalg.lstsq(M, a[ys, xs], rcond=None)
    return coef

def crystal(p, cell, rgb, sil, body, X, Y, S):
    """The cursor as a cut crystal (the author's picture of it), in the game's own colours: each facet a flat face in
    the colour fitted to the game's pixels on it (so the light moves from frame to frame as the game's does), the
    faces' contrast a little stronger, lit from within along its ridge, crisp light along the ridges, its edges
    catching the light on the upper left and shaded on the lower right, a glint at the tip (every highlight a lighter
    shade of the colour under it, every shadow a darker one); as see-through as the game's cursor, facet by facet (its
    opacity fitted as its colours are), a little more where light is caught."""
    W, H = 32, 21
    def lighter(c, k): return c + (1 - c) * k
    lum = rgb.mean(-1)
    inside = sil > 0.5
    mean = lum[inside].mean() if inside.any() else 0.5
    col = rgb * (1 + (lum - mean)[..., None] * 0.35)              # the faces apart
    hr = seg_dist(X, Y, NOTCH, TIP)                             # the head's ridge, and the tail's two crossing
    tr = np.minimum(seg_dist(X, Y, TAIL[0], TAIL[2]), seg_dist(X, Y, TAIL[1], TAIL[3]))
    core = np.exp(-0.5 * (hr / 2.6) ** 2) * sil                 # lit from within, along the ridge
    col = lighter(col, core[..., None] * 0.2)
    line = (np.exp(-0.5 * (hr / 0.22) ** 2) + 0.45 * np.exp(-0.5 * (tr / 0.2) ** 2)).clip(0, 1) * sil   # the ridges: crisp light
    col = lighter(col, line[..., None] * 0.4)
    head, tail = poly(S, 0, 0, W, H, HEAD), poly(S, 0, 0, W, H, TAIL)
    din = np.minimum(np.where(head > 0.5, edge_dist(X, Y, HEAD), 9), np.where(tail > 0.5, edge_dist(X, Y, TAIL), 9))
    rim = np.exp(-0.5 * ((din - 0.45) / 0.25) ** 2) * sil
    upper = (Y < 9.6).astype(np.float32)[..., None]              # (the edges above the middle face the light)
    col = lighter(col, rim[..., None] * upper * 0.35) * (1 - rim[..., None] * (1 - upper) * 0.3)
    glint = np.exp(-0.5 * (((X - (TIP[0] - 3.0)) / 1.8) ** 2 + ((Y - (TIP[1] - 0.6)) / 0.6) ** 2)) * head
    col = lighter(col, glint[..., None] * 0.55)
    edge = np.clip(1 - body, 0, 1) * sil                        # the outline: the game's edge colour
    col = col * (1 - edge[..., None]) + edge_colour(p, cell) * 0.7 * edge[..., None]
    # opacity: the game's, facet by facet, a little more where light is caught
    A = np.zeros_like(sil); cover = np.zeros_like(sil)
    for pts in facets():
        m = poly(S, 0, 0, W, H, pts)
        c = alpha_fit(p, cell, pts)
        A += np.clip(c[0] + c[1] * X + c[2] * Y, 0.05, 1) * m; cover += m
    A = A / np.maximum(cover, 1e-6)
    A = np.clip(A * (1 + 0.6 * line + 0.5 * rim + 0.6 * glint) + 0.12 * edge, 0, 1) * sil
    return col.clip(0, 1), A

def build(p, variant):
    sh = Sheet(p, K)
    S = sh.S
    for cell in CELLS:
        sh.clear(cell[0], cell[1], cell[0] + 32, cell[1] + 21)
        sh.put(frame(p, cell, variant, S), cell[0], cell[1])
    return sh

def on_blue(rgba):
    a = np.clip(rgba[..., 3:4] * 1.5, 0, 1)                    # as the game draws it: vertex alpha 0xc0, doubled
    bg = np.array([0.13, 0.12, 0.30])
    return (rgba[..., :3] * a + bg * (1 - a)).clip(0, 1)

if __name__ == '__main__':
    p, _ = load(sys.argv[1])
    variant = sys.argv[3] if len(sys.argv) > 3 else 'faithful'
    sh = build(p, 'glass' if variant == 'grey' else variant)
    if variant == 'grey':
        lum = sh.a[..., :3].mean(-1)
        ref = np.percentile(lum[sh.a[..., 3] > 0.3], 99) if (sh.a[..., 3] > 0.3).any() else 1.0
        sh.a[..., :3] = np.clip(lum / max(ref, 1e-3), 0, 1)[..., None]
        sh.a[..., 3] = np.clip(sh.a[..., 3] * 1.3, 0, 1)             # (as opaque as the cursor: the arrows' vertex alpha is lower)
    sh.save(sys.argv[2])
    print('cursor (%s) ->' % variant, sys.argv[2])
    if len(sys.argv) > 4:                                       # every variant's six frames, beside the game's
        rows = []
        g = np.repeat(np.repeat(p.astype(np.float32) / 255, K, 0), K, 1)
        sheets = [('the game\'s', g)] + [(v, build(p, v).a) for v in ('faithful', 'glass', 'crystal')]
        for name, a in sheets:
            frames = [on_blue(a[c[1] * K:(c[1] + 21) * K, c[0] * K:(c[0] + 32) * K]) for c in CELLS]
            row = np.concatenate([np.pad(f, ((6, 6), (6, 6), (0, 0)), constant_values=1) for f in frames], 1)
            rows.append(row)
        im = np.concatenate(rows, 0)
        Image.fromarray((im * 255).astype(np.uint8)).save(sys.argv[4])
