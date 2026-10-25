"""HUD pieces in HD, drawn again from what each is (not enlarged): each sheet is first enlarged smoothly (whatever
on it is not redrawn keeps its look), then the pieces hdui knows are drawn over it from shapes fitted to the game's
pixels, in the game's colours:
  icons    the white triangles in menu buttons that open a submenu (and, tinted red, beside "Locked"): a clean
           triangle with the game's back stripe and dark edge
  parts    the red flags on either side of the target window: a flat one and a shaded cone
  netarrow the network window's arrows: their heads (two brightnesses) and the shaft pieces they scroll
  bars     the HP/MP/TP bars' fill and back (a smooth gradient, no dither), the round gold caps at their ends (XIUI's style: a three-step gradient, the game's colours; was shaded
           half spheres), the party MP bar and its ends (its two dark specks gone), and the target window's red
           corner (a glowing line, as window type 1's trim)
usage: hud.py <kind> <ref.tex> <out.png> [preview.png]     kind: icons | parts | netarrow | bars"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

SS = 4

class Sheet:
    """an RGBA float sheet K times the game's, built over a smooth enlargement of the game's"""
    def __init__(self, p, K):
        self.K = K; self.S = K * SS
        a = p.astype(np.float32) / 255
        pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
        up = np.stack([np.asarray(Image.fromarray(pm[..., i], 'F').resize((p.shape[1] * K, p.shape[0] * K), Image.BICUBIC)) for i in range(4)], -1).clip(0, 1)
        col = np.where(up[..., 3:4] > 1e-4, up[..., :3] / np.maximum(up[..., 3:4], 1e-4), 0)
        A = up[..., 3:4]
        if set(np.unique(p[..., 3])) <= {0, 255}:                # 1-bit alpha (drawn alpha-tested): hard edges, or the
            A = (A > 0.5).astype(np.float32)                      # smoothing's faint fringe shows as specks
        self.a = np.dstack([col.clip(0, 1), A]).astype(np.float32)
    def clear(self, x0, y0, x1, y1):
        K = self.K
        self.a[int(round(y0 * K)):int(round(y1 * K)), int(round(x0 * K)):int(round(x1 * K))] = 0
    def put(self, rgba, x0, y0):
        """rgba drawn at S per texel with its top left at texel (x0, y0) (whole texels), laid over"""
        h, w = rgba.shape[0] // SS, rgba.shape[1] // SS
        pm = np.dstack([rgba[..., :3] * rgba[..., 3:4], rgba[..., 3:4]])[:h * SS, :w * SS]
        red = pm.reshape(h, SS, w, SS, 4).mean((1, 3))
        a = red[..., 3:4]; c = np.where(a > 0, red[..., :3] / np.maximum(a, 1e-6), 0)
        oy, ox = int(round(y0 * self.K)), int(round(x0 * self.K))
        d = self.a[oy:oy + h, ox:ox + w]
        h, w = d.shape[:2]; a = a[:h, :w]; c = c[:h, :w]
        oa = a + d[..., 3:4] * (1 - a)
        oc = (c * a + d[..., :3] * d[..., 3:4] * (1 - a)) / np.maximum(oa, 1e-6)
        self.a[oy:oy + h, ox:ox + w] = np.dstack([oc, oa])
    def save(self, path):
        Image.fromarray((self.a * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(path)

def grid(S, x0, y0, w, h):
    """pixel centres of a w x h texel area at S per texel, in texel coordinates"""
    yy, xx = np.mgrid[0:h * S, 0:w * S]
    return x0 + (xx + 0.5) / S, y0 + (yy + 0.5) / S

def poly(S, x0, y0, w, h, pts):
    img = Image.new('L', (w * S, h * S), 0)
    ImageDraw.Draw(img).polygon([((x - x0) * S, (y - y0) * S) for x, y in pts], fill=255)
    return np.asarray(img, np.float32) / 255

def grow(m, r, S):
    """the mask grown by r texels (a disc)"""
    R = r * S; n = int(np.ceil(R))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    disc = np.clip(R + 0.5 - np.hypot(yy, xx), 0, 1)
    pad = np.pad(m, n); out = np.zeros_like(m)
    for dy in range(2 * n + 1):
        for dx in range(2 * n + 1):
            if disc[dy, dx] > 0: out = np.maximum(out, pad[dy:dy + m.shape[0], dx:dx + m.shape[1]] * disc[dy, dx])
    return out

def layers(*pairs):
    """[(mask, rgb or rgb image)] bottom first -> RGBA"""
    h, w = pairs[0][0].shape
    rgb = np.zeros((h, w, 3), np.float32); A = np.zeros((h, w), np.float32)
    for m, c in pairs:
        c = np.broadcast_to(np.asarray(c, np.float32), (h, w, 3)) if np.ndim(c) == 1 else c
        rgb = c * m[..., None] + rgb * (1 - m[..., None]); A = m + A * (1 - m)
    return np.dstack([rgb, A])

def mean_rgb(p, x0, y0, x1, y1):
    a = p[int(y0):int(y1), int(x0):int(x1)].astype(np.float32); m = a[..., 3] > 127
    return a[..., :3][m].mean(0) / 255 if m.any() else np.zeros(3, np.float32)

DARK = np.array([0.03, 0.02, 0.02])

def seg_dist(X, Y, a, b):
    ax, ay = a; bx, by = b
    vx, vy = bx - ax, by - ay
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / max(vx * vx + vy * vy, 1e-9), 0, 1)
    return np.hypot(X - (ax + t * vx), Y - (ay + t * vy))

def glassy(rgb, X, Y, shape, ridges, sil, glint_at=None):
    """glass on a faceted piece: bright where the facets meet (ridges) and just inside the edge, and a hot glint"""
    din = np.min([seg_dist(X, Y, shape[i], shape[(i + 1) % len(shape)]) for i in range(len(shape))], 0)
    rim = np.exp(-0.5 * ((din - 0.7) / 0.3) ** 2) * sil
    rl = np.zeros_like(din)
    for a, b in ridges: rl = np.maximum(rl, np.exp(-0.5 * (seg_dist(X, Y, a, b) / 0.3) ** 2))
    rl *= sil
    g = 0
    if glint_at is not None:
        gx, gy, rx, ry = glint_at
        g = np.exp(-0.5 * (((X - gx) / rx) ** 2 + ((Y - gy) / ry) ** 2)) * sil
    lum = rgb.mean(-1); m = lum[sil > 0.5].mean() if (sil > 0.5).any() else 0
    out = rgb + ((lum - m) * 0.35)[..., None] + (rim * 0.22 + rl * 0.25 + g * 0.45)[..., None] * np.array([1.0, 0.85, 0.75])
    return out.clip(0, 1)

# --- triangles (the icons sheet) -----------------------------------------------------------------------------------
def triangle(sh, p, back, top, bot, tip, edge=0.4):
    """a triangle with its back edge at x = back (from top to bot) and its tip at tip (x, y): the game's fill (lighter
    at the top), a darker stripe along the back, a dark edge on the slanted sides"""
    S = sh.S; x0, x1 = min(back, tip[0]) - 1, max(back, tip[0]) + 1; y0, y1 = top - 1, bot + 1
    W, H = int(x1 - x0), int(y1 - y0)
    out = poly(S, x0, y0, W, H, [(back, top), tip, (back, bot)])
    d = 1 if tip[0] > back else -1
    L = tip[0] - back; hh = (bot - top) / 2
    k = edge * np.hypot(L, hh) / hh                          # the tip moves in this far for an edge `edge` wide
    inner = poly(S, x0, y0, W, H, [(back, top + edge * np.hypot(L, hh) / L), (tip[0] - d * k, tip[1]), (back, bot - edge * np.hypot(L, hh) / L)])
    X, Y = grid(S, x0, y0, W, H)
    xs = slice(min(back, tip[0]) + 0, max(back, tip[0]))
    ix0, ix1 = (back + 2, back + 6) if d > 0 else (back - 6, back - 2)     # the fill, clear of the edges and stripe
    fill_top = mean_rgb(p, ix0, int(top + hh) - 3, ix1, int(top + hh))
    fill_bot = mean_rgb(p, ix0, int(top + hh), ix1, int(top + hh) + 3)
    t = np.clip((Y - top) / (bot - top), 0, 1)[..., None]
    fill = fill_top * (1 - t) + fill_bot * t
    stripe_c = mean_rgb(p, back if d > 0 else back - 1, int(top) + 1, back + 1 if d > 0 else back, int(bot) - 1)
    stripe = inner * np.clip(1.0 - np.abs(X - (back + d * 0.5)) * 2.0 + 0.5, 0, 1) * (np.abs(X - back) < 1.0)
    rgba = layers((out, DARK), (inner, fill), (stripe, stripe_c))
    sh.clear(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5)
    sh.put(rgba, x0, y0)

def icons(p, sh):
    triangle(sh, p, 253, 82.0, 94.0, (243.0, 88.0))           # left
    triangle(sh, p, 243, 95.0, 107.0, (253.0, 101.0))         # right
    return ['the submenu triangles']

# --- flags (the parts sheet) ---------------------------------------------------------------------------------------
def parts(p, sh):
    S = sh.S
    # the flat one: bright red, a dark edge
    x0, y0, W, H = 39, 35, 21, 12
    out = poly(S, x0, y0, W, H, [(40, 36), (58.4, 40.7), (40, 46)])
    inner = poly(S, x0, y0, W, H, [(40.6, 37.0), (57.0, 40.7), (40.6, 45.0)])
    red = mean_rgb(p, 41, 38, 50, 44)
    edge_c = mean_rgb(p, 40, 36, 41, 46) * 0.85
    X, Y = grid(S, x0, y0, W, H)
    shape = [(40.6, 37.0), (57.0, 40.7), (40.6, 45.0)]
    t = np.clip((Y - 37.0) / 8.0, 0, 1)[..., None]
    base = red * (1.08 - 0.25 * t)                              # lit from above
    face = glassy(base, X, Y, shape, [((40.6, 40.9), (57.0, 40.7))], inner, (44.5, 38.9, 2.2, 0.8))
    sh.clear(39.5, 35.5, 59.5, 46.5)
    sh.put(layers((out, edge_c * 0.5), (inner, face)), x0, y0)
    # the shaded one (jutting from the target window): a cone, lit from above, a dark crease below its axis (the game's
    # two-texel stub at its back is left out: drawn crisp, it reads as a stem)
    x0, y0, W, H = 35, 49, 27, 13
    X, Y = grid(S, x0, y0, W, H)
    tip = (60.4, 55.7)
    out = poly(S, x0, y0, W, H, [(40, 50), tip, (40, 61.2)])
    inner = poly(S, x0, y0, W, H, [(40.6, 51.0), (58.8, 55.7), (40.6, 60.2)])
    px = lambda x, y: p[y, x, :3].astype(np.float32) / 255
    up_near, up_far, crease_c, low_c = px(42, 53), px(45, 54), px(45, 55), px(45, 57)
    axis = 55.7                                                 # the crease runs along the axis, a little below it
    along = np.clip((X - 40.6) / (tip[0] - 40.6), 0, 1)[..., None]
    upper = up_near * (1 - np.clip(along * 3, 0, 1)) + up_far * np.clip(along * 3, 0, 1)
    shade = np.where((Y < axis)[..., None], upper, low_c) * (1 - 0.25 * along)
    crease = np.exp(-0.5 * ((Y - (axis + 0.35)) / 0.6) ** 2) * inner
    shade = shade * (1 - crease[..., None]) + crease_c * crease[..., None]
    shade = glassy(shade, X, Y, [(40.6, 51.0), (58.8, 55.7), (40.6, 60.2)], [((40.6, axis), (58.8, axis))], inner, (44.0, 53.2, 2.4, 0.8))
    sh.clear(35.5, 49.5, 61.5, 61.5)
    sh.put(layers((out, DARK), (inner, shade)), x0, y0)
    return ['the target window\'s flags']

# --- network arrows ------------------------------------------------------------------------------------------------
def netarrow(p, sh):
    S = sh.S
    # the game's heads and shaft pieces stay as they are (enlarged): hdui draws its own whole arrow in their place
    # hdui's own arrow, one piece (the DLL draws it where the game draws a head, and no shaft): glass, in the style of
    # the menu cursor. One outline: the rod runs into the head through a rounded join (the two shapes' distance fields
    # blended, not two shapes overlapped), and one fold runs down the middle of both, the lit face above it, the shaded
    # one below, softly turned. See-through in the middle and brighter toward the edge, as glass is; a rim of light
    # just inside the edge, a streak along the top, a glint near the tip, a thin dark edge. In the sheet's unused
    # bottom rows (u 1-14.1, v 26.6-31.6); below it, the glint the DLL slides along the rod (u 0-5, v 0-3.5).
    from PIL import Image, ImageFilter
    ax0, ay0, AW, AH = 1.0, 26.6, 13.1, 5.0
    mid = ay0 + 0.5 * AH
    hb = ax0 + 0.46 * AW
    HEAD = [(hb, ay0 + 0.03 * AH), (ax0 + 0.99 * AW, mid), (hb, ay0 + 0.97 * AH)]
    ROD = [(ax0 + 0.02 * AW, mid - 0.19 * AH), (hb + 0.1 * AW, mid - 0.19 * AH), (hb + 0.1 * AW, mid + 0.19 * AH), (ax0 + 0.02 * AW, mid + 0.19 * AH)]
    X, Y = grid(S, 0, 26, 16, 6)
    def sdf(pts):                                                            # signed distance, texels (inside < 0)
        m = poly(S, 0, 26, 16, 6, pts) > 0.5
        d = np.min([seg_dist(X, Y, pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))], 0)
        return np.where(m, -d, d)
    dh, dr = sdf(HEAD), sdf(ROD)
    k = 0.45                                                                 # the join's roundness
    hh = np.clip(0.5 + 0.5 * (dr - dh) / k, 0, 1)
    d = dr * (1 - hh) + dh * hh - k * hh * (1 - hh)                          # smooth union
    px = 1.0 / sh.K
    sil = np.clip(0.5 - d / px, 0, 1)                                        # antialiased at the HD texel
    din = np.maximum(-d, 0)                                                  # depth inside the edge
    edge = np.clip(0.5 - (d + 0.2) / px, 0, 1)                               # the silhouette less its dark edge
    # lit as the menu buttons are: one smooth gradient across the arrow's height, light above, a soft highlight band
    # near the top, darker below, following the shape (the rod's height, widening into the head's and narrowing to
    # its tip), so it runs on from rod to head with no line through it
    tipx = ax0 + 0.99 * AW
    rh, hh0 = 0.19 * AH, 0.47 * AH
    hx = hh0 * np.clip((tipx - X) / (tipx - hb), 0, 1)                      # the head's half height here
    j = np.clip((X - (hb - 0.25)) / 0.8, 0, 1); j = j * j * (3 - 2 * j)       # (eased from rod to head)
    hl = np.maximum(rh * (1 - j) + np.maximum(hx, 0.05) * j, 0.05)
    hl = np.where(X > hb + 0.55, np.maximum(hx, 0.05), hl)
    tt = np.clip((Y - mid) / hl, -1, 1)                                      # -1 at the top edge, 1 at the bottom
    s = (tt + 1) / 2
    lum = 0.98 - 0.52 * s ** 1.6 + 0.12 * np.exp(-0.5 * ((tt + 0.5) / 0.2) ** 2)
    lum = lum * (0.92 + 0.08 * np.clip((X - ax0) / AW, 0, 1))                 # (a touch brighter toward the tip)
    rim = np.exp(-0.5 * ((din - 0.3) / 0.13) ** 2) * (1 - 0.6 * s)          # light just inside the edge, more above
    gx, gy = ax0 + 0.74 * AW, mid - 0.7
    glint = np.exp(-0.5 * (((X - gx) / 0.55) ** 2 + ((Y - gy) / 0.25) ** 2))
    streak = 0 * X
    lum = (lum + rim * 0.22 + glint * 0.45).clip(0, 1)
    col = np.dstack([lum] * 3) * edge[..., None] + 0.2 * (1 - edge[..., None])
    A = sil * np.clip(0.58 + 0.36 * np.exp(-din / 0.45) + 0.4 * glint, 0, 1)   # see-through, as glass
    A = np.maximum(A, (sil - edge).clip(0, 1) * 0.85)
    sh.clear(0, 26, 16, 32)
    sh.put(np.dstack([col.clip(0, 1), A]), 0, 26)
    X, Y = grid(S, 0, 0, 5, 4)
    g = np.exp(-0.5 * (((X - 2.5) / 0.75) ** 2 + ((Y - 1.75) / 0.28) ** 2))   # a small streak of light, not a glow
    sh.clear(0, 0, 5, 3.6)
    sh.put(np.dstack([np.ones(X.shape + (3,), np.float32), g * 0.9]), 0, 0)
    return ['the network arrows']

# --- bars ----------------------------------------------------------------------------------------------------------
def smooth_cols(v, sigma):
    k = np.exp(-0.5 * (np.arange(-3 * sigma, 3 * sigma + 1) / sigma) ** 2); k /= k.sum()
    return np.convolve(np.pad(v, (len(k) // 2, len(k) // 2), mode='edge'), k, mode='valid')

def bars(p, sh):
    S = sh.S; K = sh.K
    a = p.astype(np.float32) / 255
    # the fill (rows 0-7), shaded as XIUI shades its bars: one straight gradient, light at the top to a fifth darker at
    # the bottom (theirs: #fb9494 to #e26c6c for HP), no bands, no dither; in the texture's own hue, so the game's
    # colour for each bar (its vertex colour) tints it as before
    body = a[0:8, :, :3]
    hue = body.reshape(-1, 3).mean(0); hue = hue / max(hue.max(), 1e-3)
    X, Y = grid(S, 0, 0, 64, 8)
    v = np.clip(Y / 8.0, 0, 1)[..., None]
    img = hue * (1.0 - 0.2 * v)
    sh.clear(0, 0, 64, 8)
    sh.put(np.dstack([img.clip(0, 1), np.ones(X.shape, np.float32)]), 0, 0)
    ball = cap_vanilla(a, S)
    sh.clear(0, 8, 8, 16)
    sh.put(ball, 0, 8)
    # the party MP bar (rows 8-15, columns 8-63): its body as smooth rows (the two dark specks gone), its ends kept
    body = a[9:15, 12:60, :3]
    rows = np.median(body, 1)
    X, Y = grid(S, 12, 9, 48, 6)
    yy = np.clip(Y - 9.5, 0, 5)
    img = np.stack([np.interp(yy, np.arange(6), rows[:, i]) for i in range(3)], -1)
    sh.clear(12, 9, 60, 15)
    sh.put(np.dstack([img, np.ones(X.shape, np.float32)]), 12, 9)
    # the target window's red corner (rows 32-54): a glowing line along the top and down the side, its colour along
    # each arm the game's (bright at the corner, dark at the far end)
    X, Y = grid(S, 0, 31, 34, 25)
    top_cols = [a[32:34, x, :3].mean(0) for x in range(1, 33)]
    side_rows = [a[y, 1:3, :3].mean(0) for y in range(32, 55)]
    cy, cx = 33.0, 2.0
    d_top = np.where((X >= cx - 0.3) & (X <= 33.0), np.abs(Y - cy), 9)
    d_side = np.where((Y >= cy - 0.3) & (Y <= 55.0), np.abs(X - cx), 9)
    d = np.minimum(d_top, d_side)
    core = np.clip((0.55 - d) * S / SS * 0.9 + 0.5, 0, 1)
    glow = np.exp(-0.5 * (d / 0.7) ** 2) * np.clip((1.6 - d) * 4, 0, 1)
    A = np.maximum(core, glow * 0.75) * np.clip((Y - 31.9) * 8, 0, 1)   # (its glow kept off the row above: the coin's)
    ct = np.stack([np.interp(np.clip(X - 1.0, 0, 31), np.arange(32), [c[i] for c in top_cols]) for i in range(3)], -1)
    cs = np.stack([np.interp(np.clip(Y - 32.0, 0, 22), np.arange(23), [c[i] for c in side_rows]) for i in range(3)], -1)
    c = np.where((d_top <= d_side)[..., None], ct, cs)
    c = (c * (0.75 + 0.35 * core[..., None])).clip(0, 1)
    sh.clear(0, 31, 33, 55)
    sh.put(np.dstack([c, A]), 0, 31)
    return ['the bars\' fill, gold caps and MP bar', 'the target window\'s red corner']

# --- the compass -----------------------------------------------------------------------------------------------------
# the compass's look: its shapes from the game's design, their brightness and opacity fitted (tools\fit_asset.py)
COMPASS = dict(R=30.6, edge=1.4, inner_r=23.0, band_l=0.72, band_a=0.85, ring_l=0.25, ring_a=-0.14,
               spoke_l=0.78, spoke_a=0.35, mark_l=0.72, mark_a=0.32, centre_l=0.6, centre_a=0.4)
FIT_COMPASS = ('band_l', 'band_a', 'ring_l', 'ring_a', 'spoke_l', 'spoke_a', 'mark_l', 'mark_a', 'centre_l', 'centre_a')

def compassring(p, sh):
    """a quarter of the compass (the game draws it four times, turned, its corner at the middle): a see-through disc,
    its outer band lighter and more opaque than the disc within, a faint ring between them; eight soft rays from the
    middle (here the two along the quarter's inner edges, which the next quarter mirrors, and the diagonal), tapering
    and fading outward; at the top, the side and 45 degrees a soft mark on the rim (a short glow along it and a stub
    toward the middle); at the middle a small bright diamond in a dark ring. All soft, glowing: the game's is."""
    S = sh.S
    P = COMPASS
    a = p.astype(np.float32) / 255
    X, Y = grid(S, 0, 0, 32, 32)
    C = 32.0; R = P['R']
    r = np.hypot(X - C, Y - C)
    disc = np.clip((R - r) * P['edge'] + 0.5, 0, 1)
    yy, xx = np.mgrid[0:32, 0:32]
    rr = np.hypot(xx + 0.5 - C, yy + 0.5 - C)
    m = (a[..., 3] > 0) & (a[..., :3].mean(-1) < 0.42) & (rr < 22) & (xx < 29) & (yy < 29) & (np.abs(xx - yy) > 2)
    base_l, base_a = np.median(a[..., :3].mean(-1)[m]), np.median(a[..., 3][m])
    hue = a[..., :3][m].mean(0); hue = hue / hue.mean()
    band = np.clip((r - P['inner_r']) * 1.5 + 0.5, 0, 1)        # the outer band
    L = base_l * (1 + (P['band_l'] - 1) * band); A = base_a * (1 + (P['band_a'] - 1) * band)
    ring = np.exp(-0.5 * ((r - P['inner_r']) / 0.55) ** 2)
    L = L + P['ring_l'] * ring; A = A + P['ring_a'] * ring
    rgb = L[..., None] * hue; A = A * disc
    def glow_line(a0, b0, s0, s1, rmax):
        """a soft line from a0 to b0, its glow sigma s0 at a0 narrowing to s1 at b0"""
        ax, ay = a0; bx, by = b0
        vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1)
        d = np.hypot(X - (ax + t * vx), Y - (ay + t * vy))
        s = s0 + (s1 - s0) * t
        return np.exp(-0.5 * (d / s) ** 2) * np.clip((1 - t) * 3, 0, 1)
    def over(mask, l, alpha):
        nonlocal rgb, A
        rgb = rgb * (1 - mask[..., None]) + (l * hue) * mask[..., None]
        A = np.maximum(A, mask * alpha)
    # the rays (the axis ones sit on the quarter's edge: half of each is here)
    rays = np.maximum.reduce([glow_line((32.0, 32.0), (32.0, 11.0), 0.75, 0.3, 21), glow_line((32.0, 32.0), (11.0, 32.0), 0.75, 0.3, 21),
                              glow_line((32.0, 32.0), (16.0, 16.0), 0.6, 0.25, 22)])
    over(rays * disc, P['spoke_l'], P['spoke_a'])
    # the marks on the rim: a short soft glow along it and a stub toward the middle
    rimr = 28.8
    for t0, half in ((-np.pi / 2, 4.5), (np.pi, 4.5), (-3 * np.pi / 4, 3.2)):
        ux, uy = np.cos(t0), np.sin(t0); tx, ty = -uy, ux
        bx, by = C + rimr * ux, C + rimr * uy
        dash = np.maximum(glow_line((bx, by), (bx + half * tx, by + half * ty), 0.55, 0.3, 9), glow_line((bx, by), (bx - half * tx, by - half * ty), 0.55, 0.3, 9))
        stub = glow_line((bx, by), (C + 25.6 * ux, C + 25.6 * uy), 0.6, 0.25, 9)
        over(np.maximum(dash, stub) * disc, P['mark_l'], P['mark_a'])
    # the middle: a dark ring, and a small bright diamond in it
    dark = np.exp(-0.5 * ((r - 2.6) / 0.6) ** 2)
    rgb = rgb * (1 - 0.35 * dark[..., None]); A = np.maximum(A, dark * base_a * 1.6)
    diamond = np.clip((1.7 - (np.abs(X - C) + np.abs(Y - C))) * S / SS * 0.8 + 0.5, 0, 1)
    over(diamond, P['centre_l'], P['centre_a'])
    sh.clear(0, 0, 32, 32)
    sh.put(np.dstack([rgb.clip(0, 1), A.clip(0, 1)]), 0, 0)
    return ['the compass']
def compassring_sharp(p, sh, denoise=0.55, amount=0.9, radius=1.1):
    """the compass from the game's own picture: enlarged smoothly (its 4-bit alpha's steps and the colour blocks
    smoothed first), then its detail sharpened (what stands out from a blur of radius texels, made `amount` stronger),
    so the rose, the rim's marks and the rings come out crisper without changing what they are"""
    from PIL import ImageFilter
    K = sh.K
    a = p.astype(np.float32) / 255
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    up = np.stack([np.asarray(Image.fromarray(pm[..., i], 'F').resize((p.shape[1] * K, p.shape[0] * K), Image.LANCZOS)) for i in range(4)], -1)
    def blur(x, s):                                             # a separable Gaussian, s game texels
        sig = s * K; n = int(np.ceil(3 * sig))
        k = np.exp(-0.5 * (np.arange(-n, n + 1) / sig) ** 2); k /= k.sum()
        pad = np.pad(x, ((n, n), (n, n), (0, 0)), mode='edge')
        y = np.apply_along_axis(lambda v: np.convolve(v, k, mode='valid'), 0, pad)
        return np.apply_along_axis(lambda v: np.convolve(v, k, mode='valid'), 1, y)
    up = blur(up, denoise)
    up = up + amount * (up - blur(up, radius))
    up = up.clip(0, 1)
    col = np.where(up[..., 3:4] > 1e-4, up[..., :3] / np.maximum(up[..., 3:4], 1e-4), 0).clip(0, 1)
    sh.a = np.dstack([col, up[..., 3:4]]).astype(np.float32)
    return ['the compass (the game\'s, sharpened)']
def compassdot(p, sh):
    """the dot on the compass (and, stretched, the line of your facing): a small shaded ball, lit from the upper left"""
    S = sh.S
    a = p.astype(np.float32) / 255
    px = a[a[..., 3] > 0.4][:, :3]
    order = np.argsort(px.mean(1))
    ramp = np.stack([px[order[int((len(order) - 1) * q)]] for q in (0.05, 0.3, 0.55, 0.8, 0.98)])
    X, Y = grid(S, 0, 0, 8, 8)
    cx, cy, r = 4.0, 4.0, 3.85
    dx, dy = (X - cx) / r, (Y - cy) / r
    rr = np.hypot(dx, dy)
    disc = np.clip((1 - rr) * r * S / SS * 0.8 + 0.5, 0, 1)
    nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    lit = np.clip(0.5 + 0.5 * (-0.5 * dx - 0.6 * dy + 0.6 * nz) / 0.98, 0, 1) ** 1.4
    idx = lit * (len(ramp) - 1)
    col = np.stack([np.interp(idx, np.arange(len(ramp)), ramp[:, i]) for i in range(3)], -1)
    amax = a[..., 3].max()
    sh.clear(0, 0, 8, 8)
    sh.put(np.dstack([col, disc * amax]), 0, 0)
    return ['the compass dot']

# --- the bars' gold caps, in several styles (the bars sheet has XIUI's; the others go on a sheet of their own, for
# the DLL's caps setting). Each is the 8x8-texel disc at texels (0, 8) of the bars sheet, at S per texel: its left half
# ends a bar on the left, its right half on the right.
def cap_colours(a):
    def px(x, y): return a[8 + y, x, :3]
    return (px(2, 0) + px(3, 0)) / 2, (px(1, 2) + px(2, 3)) / 2, (px(5, 6) + px(5, 7)) / 2   # mid tone, light, dark

def cap_disc(S):
    X, Y = grid(S, 0, 8, 8, 8)
    cx, cy, r = 4.0, 12.0, 3.9
    rr = np.hypot(X - cx, Y - cy) / r
    return X, Y, cx, cy, r, rr, np.clip((1 - rr) * r * S / SS * 0.7 + 0.5, 0, 1)

def cap_vanilla(a, S):
    """the game's own cap in HD, as the menu buttons were made: each half (the left half ends a bar on the left, the right
    half on the right, each with its own light: the left brighter, greenish above and gold below) shaded down its
    height by the mean colour of each of the game's rows in it (the dark edge texels left out), joined smoothly, on a
    disc with a soft edge in place of the game's dark outline"""
    X, Y, cx, cy, r, rr, disc = cap_disc(S)
    col = np.zeros(X.shape + (3,), np.float32)
    for x0 in (0, 4):
        rows, at = [], []
        for y in range(8):
            c = a[8 + y, x0:x0 + 4]
            c = c[(c[:, 3] > 0.5) & (c[:, :3].mean(1) > 0.16)][:, :3]
            if len(c): rows.append(c.mean(0)); at.append(8 + y + 0.5)
        rows = np.array(rows)
        h = (X >= x0) & (X < x0 + 4)
        yy = np.clip(Y, at[0], at[-1])
        half = np.stack([np.interp(yy, at, rows[:, i]) for i in range(3)], -1)
        col = np.where(h[..., None], half, col)
    return np.dstack([col.clip(0, 1), disc])

def cap_xiui(a, S):
    """as XIUI shades its bar ends: a smooth three-step gradient down the cap (the game's mid tone at the top, its light
    a little above the middle, its dark brown at the bottom), no sphere lighting; a dark edge round it"""
    top_c, mid_c, bot_c = cap_colours(a)
    X, Y, cx, cy, r, rr, disc = cap_disc(S)
    v = np.clip((Y - (cy - r)) / (2 * r), 0, 1)[..., None]
    m = 0.38
    col = np.where(v < m, top_c + (mid_c - top_c) * (v / m), mid_c + (bot_c - mid_c) * ((v - m) / (1 - m)))
    return np.dstack([col.clip(0, 1), disc])

def cap_ball(a, S):
    """a shaded ball lit from the upper left, its colours a ramp of the game's cap (hdui 0.8.16 to 0.8.20)"""
    ramp_px = a[8:16, 0:8][a[8:16, 0:8, 3] > 0.5][:, :3]
    order = np.argsort(ramp_px.mean(1))
    ramp = np.stack([ramp_px[order[int((len(order) - 1) * q)]] for q in (0.12, 0.3, 0.5, 0.75, 0.95)])
    X, Y, cx, cy, r, rr, disc = cap_disc(S)
    dx, dy = (X - cx) / r, (Y - cy) / r
    nz = np.sqrt(np.clip(1 - rr ** 2, 0, 1))
    lit = np.clip(0.5 + 0.5 * (-0.45 * dx - 0.75 * dy + 0.5 * nz) / 0.98, 0, 1) ** 1.6
    idx = np.clip(lit * (len(ramp) - 1), 0, len(ramp) - 1)
    col = np.stack([np.interp(idx, np.arange(len(ramp)), ramp[:, i]) for i in range(3)], -1)
    col = (col + np.clip((lit - 0.88) * 8, 0, 1)[..., None] * 0.25).clip(0, 1)
    return np.dstack([col, disc])

def cap_button(a, S):
    """hdui's round menu button (the 14-texel disc at the top left of its button sheet, ui\\buttons.py), its shading
    recoloured to the game's gold: its darkest the cap's dark brown, its middle the mid tone, its brightest the light"""
    top_c, mid_c, bot_c = cap_colours(a)
    src = os.path.join(here, '..', 'fonts', 'out', 'ui', 'buttons.png')
    b = np.asarray(Image.open(src).convert('RGBA'), np.float32) / 255
    k = b.shape[1] // 64
    disc_b = b[0:14 * k, 0:14 * k]                                       # (its shadow, a texel down and right, left out)
    rgba = np.asarray(Image.fromarray((disc_b * 255).astype(np.uint8)).resize((int(7.8 * S), int(7.8 * S)), Image.LANCZOS), np.float32) / 255
    out = np.zeros((8 * S, 8 * S, 4), np.float32)
    o = (8 * S - rgba.shape[0]) // 2
    out[o:o + rgba.shape[0], o:o + rgba.shape[1]] = rgba
    lum = out[..., :3].mean(-1); m = out[..., 3] > 0.5
    lo, hi = (np.percentile(lum[m], 3), np.percentile(lum[m], 97)) if m.any() else (0, 1)
    s = np.clip((lum - lo) / max(hi - lo, 1e-3), 0, 1)[..., None]
    col = np.where(s < 0.5, bot_c + (top_c - bot_c) * (s / 0.5), top_c + (mid_c - top_c) * ((s - 0.5) / 0.5))
    X, Y, cx, cy, r, rr, disc = cap_disc(S)
    return np.dstack([col.clip(0, 1), disc * out[..., 3]])

def barcaps(p, sh):
    """the caps' other styles, on a sheet of their own the size of the bars sheet: at texels (8k, 8), k = 1 XIUI's,
    2 the menu button's in gold, 3 the shaded ball, 4 the game's own (enlarged); k = 0 is the bars sheet's own
    (cap_vanilla)"""
    S = sh.S; K = sh.K
    a = p.astype(np.float32) / 255
    game = sh.a[8 * K:16 * K, 0:8 * K].copy()
    sh.a[:] = 0
    for k, fn in enumerate((cap_vanilla, cap_xiui, cap_button, cap_ball)):
        sh.put(fn(a, S), 8 * k, 8)
    sh.a[8 * K:16 * K, 32 * K:40 * K] = game
    return ['the bars\' caps in five styles (vanilla, XIUI, button, ball, the game\'s)']

KINDS = {'icons': (icons, 4), 'parts': (parts, 8), 'netarrow': (netarrow, 8), 'bars': (bars, 8),
         'compassring': (compassring_sharp, 8), 'compassring_drawn': (compassring, 8), 'compassdot': (compassdot, 8), 'barcaps': (barcaps, 8)}

if __name__ == '__main__':
    kind, ref, out = sys.argv[1:4]
    p, _ = load(ref)
    fn, K = KINDS[kind]
    sh = Sheet(p, K)
    done = fn(p, sh)
    sh.save(out)
    print(kind, '->', out, ':', '; '.join(done))
    if len(sys.argv) > 4:                                       # the game's (nearest) beside ours, on a checkerboard
        g = np.repeat(np.repeat(p.astype(np.float32) / 255, K, 0), K, 1)
        def comp(rgba):
            yy, xx = np.mgrid[0:rgba.shape[0], 0:rgba.shape[1]]
            bg = np.where((((yy // 8 + xx // 8) % 2) == 0)[..., None], np.array([0.24, 0.16, 0.32]), np.array([0.16, 0.24, 0.24]))
            a = rgba[..., 3:4]
            return rgba[..., :3] * a + bg * (1 - a)
        im = np.concatenate([comp(g), np.ones((g.shape[0], 8, 3)), comp(sh.a)], 1)
        Image.fromarray((im * 255).clip(0, 255).astype(np.uint8)).save(sys.argv[4])
