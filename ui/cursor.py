"""The menu cursor in HD. The game's is six frames of a faceted pointer, a kite-shaped tail and a concave-backed head,
whose facets catch a glint that moves from frame to frame. Each frame is drawn again from its shapes: the head's two
faces (above and below the ridge from its notch to its tip) and the tail's four, each filled with the colour
gradient that best fits the game's own pixels on that facet (so the glint moves as it did), a dark edge around, at
the game's opacity.
Variants: faithful (as above); polished (a specular streak along the upper face and a bright rim on its top edge);
soft (the facets' joins softened); crystal (a cut glass gem on the game's outline, its facets the game's colours frame
by frame, one sheen sweeping up it as the game's does: see gem below).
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

# the head's back is bevelled: a narrow face along its concave back edge (the game's light chevron there in some
# frames), BEVEL texels wide; each facet's colour a curved surface (QUAD: a + bx + cy + dx^2 + exy + fy^2, so a
# light that moves across a facet from frame to frame moves on ours too), else a plane
BEVEL = 2.2
QUAD = True
DETAIL = 0.8                                   # how much of the game's own detail rides on the fitted facets (0 none)

def _meet(p0, p1, q0, q1):
    """where line p0-p1 meets line q0-q1"""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p0, p1, q0, q1
    d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    a, b = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
    return ((a * (x3 - x4) - (x1 - x2) * b) / d, (a * (y3 - y4) - (y1 - y2) * b) / d)

def facets():
    t = TAIL
    tail = [[t[0], t[1], TAIL_C], [t[1], t[2], TAIL_C], [t[2], t[3], TAIL_C], [t[3], t[0], TAIL_C]]
    if not BEVEL:
        return [[HEAD[0], TIP, NOTCH], [NOTCH, TIP, HEAD[2]]] + tail
    n1 = (NOTCH[0] + BEVEL, NOTCH[1])                         # the bevel's inner edge: the back edges moved in
    a1 = _meet((HEAD[0][0] + BEVEL, HEAD[0][1]), n1, HEAD[0], TIP)
    b1 = _meet((HEAD[2][0] + BEVEL, HEAD[2][1]), n1, HEAD[2], TIP)
    return [[HEAD[0], a1, n1, NOTCH], [a1, TIP, n1], [n1, TIP, b1], [NOTCH, n1, b1, HEAD[2]]] + tail

def seg_dist(X, Y, a, b):
    ax, ay = a; bx, by = b
    vx, vy = bx - ax, by - ay
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / max(vx * vx + vy * vy, 1e-9), 0, 1)
    return np.hypot(X - (ax + t * vx), Y - (ay + t * vy))

def edge_dist(X, Y, pts):
    return np.min([seg_dist(X, Y, pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))], 0)

def fit(p, cell, pts, quad=None):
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
    return np.linalg.lstsq(terms(xs + 0.5, ys + 0.5, len(xs), quad), col, rcond=None)[0]   # rows: the terms' coefficients

def terms(x, y, n=None, quad=None):
    """the colour surface's terms at x, y: a plane, or (QUAD, with pixels enough) a curved surface"""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    if (QUAD if quad is None else quad) and (n is None or n >= 10):
        return np.stack([np.ones_like(x), x, y, x * x * 0.05, x * y * 0.05, y * y * 0.05], -1)
    return np.stack([np.ones_like(x), x, y], -1)

def surface(coef, X, Y):
    """a facet's colour at X, Y from its fit (plane or curved, by how many coefficients it has)"""
    T = terms(X, Y) if len(coef) == 6 else np.stack([np.ones_like(X), X, Y], -1)
    return T @ coef

def edge_colour(p, cell):
    cx, cy = cell
    a = p[cy:cy + 21, cx:cx + 32].astype(np.float32)
    m = (a[..., 3] > 0) & (a[..., 3] < 60)
    return a[m][:, :3].mean(0) / 255 if m.any() else np.array([0.2, 0.12, 0.06])

def frame(p, cell, variant, S):
    if variant == 'crystal':
        return gem(p, cell, S)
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
        c = surface(coef, X, Y)
        rgb += c.clip(0, 1) * m[..., None]; cover += m
    rgb = rgb / np.maximum(cover, 1e-6)[..., None]
    if variant in ('faithful', 'crystal') and DETAIL:
        # the game's own detail on each facet (its light, which moves from frame to frame across a facet, and the
        # sparkle it animates with: about 30 levels from texel to texel, no smooth surface carries it): the game's
        # frame enlarged smoothly, less its fitted surfaces enlarged the same way, added back, inside the facets'
        # crisp edges
        g = p[cell[1]:cell[1] + H, cell[0]:cell[0] + W].astype(np.float32) / 255
        ga = g[..., 3:4]
        prem = np.dstack([g[..., :3] * ga, ga])
        def up(a): return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((W * S, H * S), Image.BICUBIC), np.float32) for i in range(a.shape[-1])], -1)
        U = up(prem); ua = np.maximum(U[..., 3:4], 1e-3)
        gc = np.where(U[..., 3:4] > 0.02, U[..., :3] / ua, rgb)    # the game's colours, enlarged (un-premultiplied)
        # (its fitted surfaces at the game's resolution, enlarged the same way: what is left is its detail)
        fitlo = rgb.reshape(H, S, W, S, 3).mean((1, 3))
        fl = np.stack([np.asarray(Image.fromarray(fitlo[..., i]).resize((W * S, H * S), Image.BICUBIC), np.float32) for i in range(3)], -1)
        rgb = (rgb + (gc - fl) * DETAIL).clip(0, 1)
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
    rgb = rgb.clip(0, 1)
    ec = edge_colour(p, cell) * 0.7
    col = rgb * body[..., None] + ec * (1 - body[..., None])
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

# The crystal style: a cut gem on the game's own outline (its corners fitted to the game's six frames, the solid body
# grown 0.7 texel to where its dark edge ends): the head's two faces either side of the ridge from its notch to its tip,
# the tail's four (the + on top). Each facet a plane in the colour fitted to the game's pixels on it, frame by frame
# (so the light moves as the game's does), the planes a little apart; the ridge and the + a thin sharp light line; one
# small glint; glass (its edges catching more light, less see-through there than in its middle, light coming out along
# the far edge of the dark facets); a thin even border in the game's edge colour. Over that, one sheen sweeping up the
# stone from its lower left, as the game's does: a soft band (a flat bright core, soft falling sides), lighter on the
# facets facing the way it goes, in the game's colours. The game's six frames put their bright band at the bottom, the
# middle or the top (and one has none, the band gone past): sorted that way, ours step evenly from below the stone to
# its top, and the frame with none has it past the stone.
GEM_FIT = dict(TIP=(30.9, 9.97), WT=(10.95, 1.5), NOTCH=(16.2, 10.1), WB=(10.95, 18.43),
               TAIL=[(0.98, 9.97), (4.8, 5.92), (12.97, 10.1), (4.92, 14.03)])
GEM_GROW = 0.7
GEM_CON, GEM_LINE, GEM_BORDER, GEM_GLINT = 1.3, 0.45, 0.3, 0.6
# the sweep: its direction (degrees; -90 straight up the screen), its strength, its core's width and its sides' (texels),
# how much more the facets facing its way catch it
SWEEP_ANG, SWEEP_AMP, SWEEP_W, SWEEP_SOFT, SWEEP_FAC = -70, 0.18, 1.5, 1.5, 0.35

def grown(pts, g):
    """the outline moved g texels outward (each corner along its mitre)"""
    pts = [np.array(q, float) for q in pts]; n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)); s = -1 if area > 0 else 1
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        def nrm(a, b): d = (b - a) / np.linalg.norm(b - a); return np.array([-d[1], d[0]]) * s
        n1, n2 = nrm(p0, p1), nrm(p1, p2); out.append(tuple(p1 + (n1 + n2) * (g / max(0.25, 1 + n1 @ n2))))
    return out

def gem_shape():
    """the head (top barb, tip, bottom barb, notch), the tail, its middle, the facets and the raised edges"""
    f = GEM_FIT
    tip, wt, notch, wb = grown([f['TIP'], f['WT'], f['NOTCH'], f['WB']], GEM_GROW); tail = grown(f['TAIL'], GEM_GROW)
    tc = ((tail[0][0] + tail[2][0]) / 2, (tail[1][1] + tail[3][1]) / 2)
    head = [wt, tip, wb, notch]
    facets = [[wt, tip, notch], [notch, tip, wb]] + [[tail[i], tail[(i + 1) % 4], tc] for i in range(4)]
    ridges = [(notch, tip)] + [(tc, t) for t in tail]
    return head, tail, tc, facets, ridges

def game_ramp(p):
    """the game's cursor colours, darkest to lightest (its solid pixels' colours at nine steps of brightness)"""
    g = p.astype(np.float32) / 255
    px = g[g[..., 3] > g[..., 3].max() * .7][:, :3]; lum = px.mean(1)
    qs = np.linspace(0, 1, 9); rl = np.array([np.quantile(lum, q) for q in qs])
    rc = np.array([px[np.abs(lum - np.quantile(lum, q)) < .03].mean(0) for q in qs])
    def ramp(L):
        o = np.stack([np.interp(L, rl, rc[:, i]) for i in range(3)], -1)
        hi = np.clip((L - rl[-1]) / .15, 0, 1)[..., None]; lo = np.clip((rl[0] - L) / .2, 0, 1)[..., None]
        return o * (1 - hi) * (1 - lo) + rc[-1] * hi + rc[0] * .6 * lo   # (no lighter than the game's lightest)
    return ramp

def game_top(p):
    """the game's lightest cursor colour (its solid texels' brightest 3%): what the gem's light is lightened toward, not
    white (the game's highlights are cream, never white)"""
    g = p.astype(np.float32) / 255; px = g[g[..., 3] > g[..., 3].max() * .7][:, :3]; l = px.mean(1)
    return px[l >= np.quantile(l, .97)].mean(0)

def gem_planes(p, cell, S, glass):
    """the facets, lines, glint, (glass,) border and opacity; the colour, the opacity, the border's cover"""
    W, H = 32, 21
    head, tail, tc, facets, ridges = gem_shape()
    X, Y = grid(S, 0, 0, W, H)
    hm, tm = poly(S, 0, 0, W, H, head), poly(S, 0, 0, W, H, tail); sil = np.maximum(hm, tm)
    rgb = np.zeros((H * S, W * S, 3), np.float32); cov = np.zeros(sil.shape, np.float32); cs = []
    for pts in facets:
        m = poly(S, 0, 0, W, H, pts); c = surface(fit(p, cell, pts, quad=False), X, Y)
        rgb += c * m[..., None]; cov += m; cs.append(c[m > .5].mean(0) if (m > .5).any() else np.zeros(3))
    rgb /= np.maximum(cov, 1e-6)[..., None]
    mean = np.mean(cs, 0)
    rgb = mean + (rgb - mean) * GEM_CON                         # the planes a little apart
    d = np.min([seg_dist(X, Y, a, b) for a, b in ridges], 0)    # the ridge and the +: a thin sharp light line
    line = np.clip((.16 - d) * S + .5, 0, 1) * sil
    top = game_top(p)
    rgb = rgb + (top - rgb) * (line * GEM_LINE)[..., None]
    lum = np.where(hm > .5, rgb.mean(-1), -9); iy, ix = np.unravel_index(np.argmax(lum), lum.shape)
    gx, gy = (ix + .5) / S, (iy + .5) / S                       # one small glint, where the head is brightest
    gl = np.exp(-.5 * (((X - gx) / .9) ** 2 + ((Y - gy) / .35) ** 2)) * hm
    rgb = rgb + (top - rgb) * (gl * GEM_GLINT)[..., None]
    din = np.minimum(np.where(hm > .5, edge_dist(X, Y, head), 9), np.where(tm > .5, edge_dist(X, Y, tail), 9))
    fres = np.zeros_like(sil)
    if glass:
        fres = np.exp(-np.maximum(din - GEM_BORDER, 0) / .9) * sil
        dark = np.clip((mean.mean() - rgb.mean(-1)) * 6, 0, 1)
        glow = np.exp(-np.maximum(din - GEM_BORDER, 0) / 1.4) * dark * sil
        rgb = rgb + (top - rgb) * (fres * .22 + glow * .35)[..., None]
    bd = np.clip((GEM_BORDER - din) * S + .5, 0, 1) * sil       # a thin even border, the game's edge colour
    rgb = rgb * (1 - bd[..., None]) + edge_colour(p, cell) * .7 * bd[..., None]
    A = np.zeros_like(sil); cv = np.zeros_like(sil)
    for pts in facets:
        m = poly(S, 0, 0, W, H, pts); c = alpha_fit(p, cell, pts)
        A += np.clip(c[0] + c[1] * X + c[2] * Y, .05, 1) * m; cv += m
    A = A / np.maximum(cv, 1e-6)
    if glass: A = A * (1 - .25 * (1 - fres))                   # (see-through in the middle)
    A = np.clip(A * (1 + .4 * gl + .5 * glass * fres) + .1 * bd, 0, 1) * sil
    q = lambda a: np.round(np.clip(a, 0, 1) * 255) / 255        # (each as an 8-bit picture, as the drafts were)
    return q(rgb), q(A), bd, sil, [poly(S, 0, 0, W, H, f) > .9 for f in facets]

def sweep_axis():
    return np.array([np.cos(np.radians(SWEEP_ANG)), np.sin(np.radians(SWEEP_ANG))])

def sweep_positions(p):
    """where each frame's band is along the sweep (texels): the game's frames sorted by where their bright band sits
    (their brightest fifth of solid texels, its middle, along the sweep), stepped evenly from just below the stone to its
    top; the one darkest overall (no band) past the stone's end"""
    head, tail, *_ = gem_shape()
    ax = sweep_axis(); proj = np.array(head + tail) @ ax; lo, hi = proj.min(), proj.max()
    g = p.astype(np.float32) / 255; amax = g[..., 3].max()
    cent, mean = [], []
    for x, y in CELLS:
        f = g[y:y + 21, x:x + 32]; a = f[..., 3] > amax * .7; l = f[..., :3].mean(-1)
        ys, xs = np.nonzero((l > np.quantile(l[a], .8)) & a)
        cent.append(np.array([xs.mean() + .5, ys.mean() + .5]) @ ax); mean.append(l[a].mean())
    rest = int(np.argmin(mean))
    order = sorted([i for i in range(len(CELLS)) if i != rest], key=lambda i: cent[i])
    pos = np.zeros(len(CELLS))
    for k, i in enumerate(order): pos[i] = lo - SWEEP_W / 2 + (hi - lo + SWEEP_W) * k / (len(order) - 1)
    pos[rest] = hi + SWEEP_W + 2 * SWEEP_SOFT
    return pos

def gem(p, cell, S):
    W, H = 32, 21
    g, A, bd, sil, _ = gem_planes(p, cell, S, True)
    head, tail, tc, facets, ridges = gem_shape()
    X, Y = grid(S, 0, 0, W, H); ax = sweep_axis()
    d = np.abs(X * ax[0] + Y * ax[1] - sweep_positions(p)[CELLS.index(cell)])
    band = np.where(d < SWEEP_W / 2, 1.0, np.exp(-.5 * ((d - SWEEP_W / 2) / SWEEP_SOFT) ** 2))
    # (the facets facing its way catch it more: the head's upper face and the tail's upper two)
    k = [1 + SWEEP_FAC, 1 - SWEEP_FAC * .5, 1 + SWEEP_FAC * .5, 1 + SWEEP_FAC * .5, 1 - SWEEP_FAC * .5, 1 - SWEEP_FAC * .5]
    fw = np.zeros_like(X); cv = np.zeros_like(X)
    for f, kf in zip(facets, k):
        m = poly(S, 0, 0, W, H, f); fw += m * kf; cv += m
    fw = fw / np.maximum(cv, 1e-6)
    body = (1 - bd) * sil                                       # (inside the border)
    ramp = game_ramp(p); L = g.mean(-1)
    out = g + (ramp(L + SWEEP_AMP * band * fw) - ramp(L)) * body[..., None]
    return np.dstack([out.clip(0, 1), A]).astype(np.float32)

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
    sh = build(p, variant)
    sh.save(sys.argv[2])
    print('cursor (%s) ->' % variant, sys.argv[2])
    if len(sys.argv) > 4:                                       # every variant's six frames, beside the game's
        rows = []
        g = np.repeat(np.repeat(p.astype(np.float32) / 255, K, 0), K, 1)
        sheets = [('the game\'s', g)] + [(v, build(p, v).a) for v in ('faithful', 'crystal')]
        for name, a in sheets:
            frames = [on_blue(a[c[1] * K:(c[1] + 21) * K, c[0] * K:(c[0] + 32) * K]) for c in CELLS]
            row = np.concatenate([np.pad(f, ((6, 6), (6, 6), (0, 0)), constant_values=1) for f in frames], 1)
            rows.append(row)
        im = np.concatenate(rows, 0)
        Image.fromarray((im * 255).astype(np.uint8)).save(sys.argv[4])
