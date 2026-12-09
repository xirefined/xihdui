"""HUD pieces in HD, drawn again from what each is (not enlarged): each sheet is first enlarged smoothly (whatever
on it is not redrawn keeps its look), then the pieces xihdui knows are drawn over it from shapes fitted to the game's
pixels, in the game's colours:
  icons    the white triangles in menu buttons that open a submenu (those beside "Locked": ui\\locktri.py): a smooth
           triangle, one even white as the buttons' letters (no back stripe, no dark edge), its corners a little round
  parts    the red flags on either side of the target window: a flat one and a shaded cone
  bracket  the chat log's auto-translate brackets (a green and a red ball, half of each drawn): the bars' cap ball
  netarrow the network window's arrows: their heads (two brightnesses) and the shaft pieces they scroll
  bars     the HP/MP/TP bars' fill and back (a smooth gradient, no dither), the round gold caps at their ends (XIUI's style: a three-step gradient, the game's colours; was shaded
           half spheres), the party MP bar and its ends (its two dark specks gone), and the target window's red
           corner (a glowing line, as window type 1's trim)
usage: hud.py <kind> <ref.tex> <out.png> [preview.png]     kind: icons | parts | netarrow | bars | bracket"""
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
    """the mask grown by r texels (a disc, its rim soft): each point the most of the mask round it, weighted by the
    disc. The disc's whole-weight points make one run in each of its rows (a sliding max across, made once for each
    run's width, then the rows' maxes down); only its soft rim's points are taken one by one. The same numbers as
    taking every point one by one (float64, as those products were)"""
    R = r * S; n = int(np.ceil(R))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    disc = np.clip(R + 0.5 - np.hypot(yy, xx), 0, 1)
    pad = np.pad(m, n); H, W = m.shape
    out = np.zeros((H, W), np.float64)
    runs = {}                                     # half-width -> the rows dy whose whole-weight run is that wide
    for dy in range(2 * n + 1):
        full = np.nonzero(disc[dy] >= 1)[0]
        if len(full): runs.setdefault(n - int(full[0]), []).append(dy)
        for dx in np.nonzero((disc[dy] > 0) & (disc[dy] < 1))[0]:
            out = np.maximum(out, pad[dy:dy + H, dx:dx + W] * disc[dy, dx])
    hm = pad[:, n:n + W].copy(); k = 0             # the max of each pad row over [x - k, x + k], grown one step at a time
    for want in sorted(runs):
        while k < want:
            k += 1
            np.maximum(hm, pad[:, n - k:n - k + W], out=hm); np.maximum(hm, pad[:, n + k:n + k + W], out=hm)
        for dy in runs[want]: out = np.maximum(out, hm[dy:dy + H])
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

def faithful_face(p, S, x0, y0, W, H, facets, detail=0.8):
    """a piece's faces as the game's (as the menu cursor's faithful style, ui\\cursor.py): each facet a curved colour
    surface fitted to the game's texels on it, plus the game's own detail there (its texels enlarged smoothly, less
    the fitted surface enlarged the same way), so its shading and texture are the game's, only its edges crisp.
    facets: polygons in sheet texels. Returns the rgb image (S per texel) of the W x H area at (x0, y0)."""
    X, Y = grid(S, x0, y0, W, H)
    g = p[y0:y0 + H, x0:x0 + W].astype(np.float32) / 255
    gx, gy = np.meshgrid(np.arange(W) + x0 + 0.5, np.arange(H) + y0 + 0.5)
    rgb = np.zeros((H * S, W * S, 3), np.float32); cover = np.zeros((H * S, W * S), np.float32)
    low = np.zeros((H, W, 3), np.float32); lowc = np.zeros((H, W), np.float32)
    def T(x, y, quad): return np.stack([np.ones_like(x), x, y] + ([x * x * 0.05, x * y * 0.05, y * y * 0.05] if quad else []), -1)
    for pts in facets:
        m = poly(S, x0, y0, W, H, pts)
        cov = m.reshape(H, S, W, S).mean((1, 3))
        ok = (cov > 0.6) & (g[..., 3] > 0.5)
        ys, xs = np.nonzero(ok)
        if len(xs) < 3: continue
        quad = len(xs) >= 10
        coef = np.linalg.lstsq(T(gx[ys, xs], gy[ys, xs], quad), g[ys, xs, :3], rcond=None)[0]
        rgb += (T(X, Y, quad) @ coef).clip(0, 1) * m[..., None]; cover += m
        low += (T(gx, gy, quad) @ coef).clip(0, 1) * cov[..., None]; lowc += cov
    rgb = rgb / np.maximum(cover, 1e-6)[..., None]
    low = low / np.maximum(lowc, 1e-6)[..., None]
    def up(a): return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((W * S, H * S), Image.BICUBIC), np.float32) for i in range(a.shape[-1])], -1)
    # (the game's own edge, its jagged darker texels against what it does not draw, is no detail of the face: there
    # the fitted surface stands in, or it would show as dark blotches inside the crisp edge)
    on = g[..., 3] > 0.5
    nb = np.zeros_like(on)
    nb[1:] |= ~on[:-1]; nb[:-1] |= ~on[1:]; nb[:, 1:] |= ~on[:, :-1]; nb[:, :-1] |= ~on[:, 1:]
    inner = on & ~nb
    src = np.where(inner[..., None], g[..., :3], low)
    return (rgb + (up(src) - up(low)) * detail).clip(0, 1)

def edge_rgb(p, x0, y0, x1, y1):
    """the game's edge colour on a piece: its drawn texels next to an undrawn one"""
    a = p[y0:y1, x0:x1].astype(np.float32); on = a[..., 3] > 127
    nb = np.zeros_like(on)
    nb[1:] |= ~on[:-1]; nb[:-1] |= ~on[1:]; nb[:, 1:] |= ~on[:, :-1]; nb[:, :-1] |= ~on[:, 1:]
    m = on & nb
    return a[..., :3][m].mean(0) / 255 if m.any() else DARK

# --- triangles (the icons sheet) -----------------------------------------------------------------------------------
def poly_aa(S, x0, y0, w, h, pts, n=4):
    """poly, its edges smoothed (drawn n times finer, averaged)"""
    m = poly(S * n, x0, y0, w, h, pts)
    return m.reshape(h * S, n, w * S, n).mean((1, 3))

TRI_ROUND = 0.15    # its corners' radius (texels)
TRI_FILL = 1.0      # white, as the letters beside it

def triangle(sh, back, top, bot, tip, fill, rnd):
    """a triangle with its back edge at x = back (from top to bot) and its tip at tip (x, y): one even fill, its
    corners rounded by rnd texels, its edge anti-aliased (drawn 8 times finer). No dark edge and no back column: it
    sits with the buttons' letters, and the game draws its shadow (the same picture, down and right) itself."""
    K, n = sh.K, 8
    back = round(back * K) / K                     # (the back edge on a pixel's edge: a part-covered column showed as a grey line)
    x0, x1 = int(min(back, tip[0])) - 1, int(max(back, tip[0])) + 2; y0, y1 = int(top) - 1, int(bot) + 2
    W, H = x1 - x0, y1 - y0
    P = np.array([(back, top), tip, (back, bot)], np.float64)
    L = [np.hypot(*(P[(i + 2) % 3] - P[(i + 1) % 3])) for i in range(3)]      # (each side, opposite its corner)
    inc = (P * np.array(L)[:, None]).sum(0) / sum(L)                              # the incentre
    s_ = sum(L) / 2; area = abs(np.cross(P[1] - P[0], P[2] - P[0])) / 2; ir = area / s_
    Q = inc + (P - inc) * (1 - rnd / ir)                                          # (the triangle drawn in by rnd)
    X, Y = grid(K * n, x0, y0, W, H)
    d = np.full(X.shape, -1e9)
    for i in range(3):                                                            # signed distance to the inner one
        ax, ay = Q[i]; bx, by = Q[(i + 1) % 3]; ex, ey = bx - ax, by - ay
        nx, ny = ey, -ex; ln = np.hypot(nx, ny); nx, ny = nx / ln, ny / ln
        if (inc[0] - ax) * nx + (inc[1] - ay) * ny > 0: nx, ny = -nx, -ny
        d = np.maximum(d, (X - ax) * nx + (Y - ay) * ny)
    outside = d > 0                                                               # (round the corners: the true distance)
    if rnd > 0:
        dd = np.full(X.shape, 1e9)
        for i in range(3):
            ax, ay = Q[i]; bx, by = Q[(i + 1) % 3]; ex, ey = bx - ax, by - ay
            t = np.clip(((X - ax) * ex + (Y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
            dd = np.minimum(dd, np.hypot(X - ax - t * ex, Y - ay - t * ey))
        d = np.where(outside, dd, d)
    cov = (d <= rnd).astype(np.float32).reshape(H * K, n, W * K, n).mean((1, 3))
    r = sh.a[y0 * K:y1 * K, x0 * K:x1 * K]                   # (its own texels: the pair's boxes share a row)
    r[..., 3] = np.maximum(r[..., 3], cov)
    r[..., :3] = fill                              # (its colour under the clear texels round it too: a filtered edge stays white)

def icons(p, sh):
    """the submenu triangles (and the red pair beside "Locked"): each outline its own sprite's, fitted to the game's
    texels by the native-size check (the game's two are not mirror images), drawn smooth and even (triangle)."""
    sh.a[80 * sh.K:108 * sh.K, 240 * sh.K:256 * sh.K] = 0    # (the game's, enlarged, gone: clear, black under it)
    # (the outlines fitted to the game's take in its dark edge, 0.58 texels on the slanted sides, which the game's
    # adding never showed: the white is what is inside it, and stays inside the cell the game draws, 243-253 by 95-107)
    E = 0.58
    for back, top, bot, tip in ((243.16, 94.81, 107.46, (254.06, 101.15)), (252.99, 81.93, 94.51, (242.08, 88.09))):
        d = 1 if tip[0] > back else -1
        L = abs(tip[0] - back); hh = (bot - top) / 2; hyp = np.hypot(L, hh)
        triangle(sh, back, top + E * hyp / L, bot - E * hyp / L, (tip[0] - d * E * hyp / hh, tip[1]),
                 np.full(3, TRI_FILL, np.float32), TRI_ROUND)
    return ['the submenu triangles']

# --- flags (the parts sheet) ---------------------------------------------------------------------------------------
def soften(rgb, sigma):
    """a gentle blur (sigma in pixels), so faces fitted apart meet softly"""
    r = max(1, int(sigma * 3)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    pad = np.pad(rgb, ((r, r), (r, r), (0, 0)), mode='edge')
    h = sum(k[i] * pad[:, i:i + rgb.shape[1]] for i in range(2 * r + 1))
    return sum(k[i] * h[i:i + rgb.shape[0]] for i in range(2 * r + 1))

def gem_flag(p, S, x0, y0, w, h, tri):
    """a red flag cut as a gem, as the menu cursor is (ui\\cursor.py): two faces either side of a ridge from the back's
    middle to the tip, each a plane in the colour fitted to the game's texels on it (the planes a little apart), the ridge
    a thin sharp light line, its edges lit as glass, a thin even border in the game's dark red; every light lightened
    toward the flag's lightest red, never white; solid, as the game's. tri: back top, tip, back bottom (sheet texels).
    Returns the rgba image (S per texel) of the w x h area at (x0, y0)."""
    g = p.astype(np.float32) / 255
    a = g[y0:y0 + h, x0:x0 + w]; px = a[a[..., 3] > .5][:, :3]; lum = px.mean(1)
    top = px[lum >= np.quantile(lum, .9)].mean(0)                    # (the flag's lightest red)
    dk, dl = px[lum > .1], lum[lum > .1]                             # (its black end texels left out: a dark red border)
    edge = dk[dl <= np.quantile(dl, .1)].mean(0) * .8
    bt, tip, bb = tri; bm = (bt[0], (bt[1] + bb[1]) / 2)
    X, Y = grid(S, x0, y0, w, h)
    sil = poly(S, x0, y0, w, h, tri)
    rgb = np.zeros(sil.shape + (3,), np.float32); cov = np.zeros_like(sil); cs = []
    for pts in ([bt, tip, bm], [bm, tip, bb]):
        cv = poly(16, x0, y0, w, h, pts).reshape(h, 16, w, 16).mean((1, 3))
        ys, xs = np.nonzero((cv > .9) & (a[..., 3] > .5))
        if len(xs) < 3: ys, xs = np.nonzero((cv > .4) & (a[..., 3] > .3))
        M = np.stack([np.ones(len(xs)), xs + x0 + .5, ys + y0 + .5], 1)
        c = np.linalg.lstsq(M, a[ys, xs, :3], rcond=None)[0]
        m = poly(S, x0, y0, w, h, pts); sc = np.stack([np.ones_like(X), X, Y], -1) @ c
        rgb += sc * m[..., None]; cov += m; cs.append(sc[m > .5].mean(0))
    rgb /= np.maximum(cov, 1e-6)[..., None]
    mean = np.mean(cs, 0); rgb = mean + (rgb - mean) * 1.3          # (the faces a little apart)
    line = np.clip((.16 - seg_dist(X, Y, bm, tip)) * S + .5, 0, 1) * sil   # the ridge: a thin sharp light line
    rgb = rgb + (top - rgb) * (line * .45)[..., None]
    din = np.min([seg_dist(X, Y, tri[i], tri[(i + 1) % 3]) for i in range(3)], 0) * (sil > .5) + 9 * (sil <= .5)
    fres = np.exp(-np.maximum(din - .3, 0) / .9) * sil              # glass: its edges catch more light, and light comes
    dark = np.clip((mean.mean() - rgb.mean(-1)) * 6, 0, 1)            # out along the far edge of the darker face
    glow = np.exp(-np.maximum(din - .3, 0) / 1.4) * dark * sil
    rgb = rgb + (top - rgb) * (fres * .22 + glow * .35)[..., None]
    bd = np.clip((.3 - din) * S + .5, 0, 1) * sil                    # a thin even border
    rgb = rgb * (1 - bd[..., None]) + edge * bd[..., None]
    return np.dstack([rgb.clip(0, 1), sil])

def parts(p, sh):
    """the red flags on either side of the target window (and the menus' sides), cut as gems as the menu cursor is
    (gem_flag); the days' balls"""
    S = sh.S
    # the flat one, and the shaded one (jutting from the target window): each only within its own texels
    for (x0, y0, w, h), tri, clear in (((39, 35, 21, 12), [(40, 36), (58.4, 40.7), (40, 46)], (39.5, 35.5, 59.5, 46.5)),
                                       ((35, 49, 27, 13), [(40, 50), (60.4, 55.7), (40, 61.2)], (35.5, 49.5, 61.5, 61.5))):
        K = sh.K; img = gem_flag(p, K, x0, y0, w, h, tri)          # (at the sheet's own pixels: its crisp edges as drawn)
        sh.clear(*clear)
        cx0, cy0, cx1, cy1 = (int(v * K) for v in clear)
        region = sh.a[y0 * K:(y0 + h) * K, x0 * K:(x0 + w) * K]
        region[cy0 - y0 * K:cy1 - y0 * K, cx0 - x0 * K:cx1 - x0 * K] = img[cy0 - y0 * K:cy1 - y0 * K, cx0 - x0 * K:cx1 - x0 * K]
    # the days' balls beside the clock (the top half: eight 14x14 balls, the top row from row 1, the next from 16):
    # the glass ball (sphere_ball, below), each tinted its own day's colour
    # (the second row is drawn from rows 16-30 and from 17-31: its balls fit both, centred on 23.5, 13 texels across: as
    # near the top row's 13.3 as both allow)
    a = p.astype(np.float32) / 255
    for x in (0, 16, 32, 48):
        sh.clear(x, 1, x + 14, 15)
        sh.put(sphere_ball(a[1:15, x:x + 14], S, 14), x, 1)
        b = sphere_ball(a[16:30, x:x + 14], S, 14, inset=0.5)
        half = S // 2
        b = np.concatenate([np.zeros((half,) + b.shape[1:], np.float32), b, np.zeros((half,) + b.shape[1:], np.float32)], 0)
        sh.clear(x, 16, x + 14, 31)
        sh.put(b, x, 16)
    done = ['the target window\'s flags', "the days' balls"]
    font = corsiva()
    if font:
        prev_next(p, sh, font)
        done.append('"Prev" and "Next"')
    return done

def corsiva():
    """the compass letters' font (Monotype Corsiva, or the one chosen for the build: tools\\fontroles.py), or None"""
    from fontroles import path
    return path('chancery')

def prev_next(p, sh, font):
    """the parts sheet's "Prev" and "Next" (texels 1-33 x 36-47, 1-37 x 48-63: light letters, a dark outline, as the
    compass letters are) drawn again in Monotype Corsiva, as they are: each word's ink fitted to the game's word's box
    (the game's own lettering, enlarged, has its texels' steps and specks)"""
    from PIL import ImageFont
    sys.path.insert(0, os.path.join(here, '..', 'fonts'))
    from small_render import ink_of
    K = sh.K
    L = p[..., :3].astype(np.float32).mean(-1) / 255
    al = p[..., 3].astype(np.float32) / 255
    for word, (x0, y0, x1, y1) in (('Prev', (0, 34, 40, 48)), ('Next', (0, 48, 40, 64))):
        A = al[y0:y1, x0:x1]; light = (A > 0.3) & (L[y0:y1, x0:x1] > 0.55)
        ys, xs = np.nonzero(A > 0.3)
        bt, bb, bl, br = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1   # the word's box (its outline's), in the region
        fill_v = float(np.percentile(L[y0:y1, x0:x1][light], 90))
        amax = float(A.max())
        f0 = ImageFont.truetype(font, 400)
        im = Image.new('L', (2400, 900), 0); ImageDraw.Draw(im).text((200, 650), word, font=f0, fill=255, anchor='ls')
        g = np.asarray(im); gy, gx = np.nonzero(g > 127)
        crop = im.crop((gx.min(), gy.min(), gx.max() + 1, gy.max() + 1))
        o = 0.6                                             # (the outline's width, in texels: the box is the outline's)
        w = int(round(((br - bl) - 2 * o) * K)); h = int(round(((bb - bt) - 2 * o) * K))
        fill = np.asarray(crop.resize((w * SS, h * SS), Image.LANCZOS), np.float32) / 255
        fill = fill.reshape(h, SS, w, SS).mean(axis=(1, 3))
        cw, ch = (x1 - x0) * K, (y1 - y0) * K
        canvas = np.zeros((ch, cw), np.float32)
        ox, oy = int(round((bl + o) * K)), int(round((bt + o) * K))
        canvas[oy:oy + h, ox:ox + w] = fill[:ch - oy, :cw - ox]
        ink = ink_of(canvas, o * K)
        rgb = (fill_v * canvas + 0.18 * (1 - canvas))[..., None] * np.ones(3, np.float32)
        sh.a[y0 * K:y1 * K, x0 * K:x1 * K] = np.dstack([rgb, ink * amax])

# --- network arrows ------------------------------------------------------------------------------------------------
def netarrow(p, sh):
    # the game's heads and shaft pieces stay as they are (enlarged): xihdui draws its own whole arrow in their place, and
    # its rings (ui\net_arrow.py). The arrow in the sheet's unused bottom rows (u 1-15, v 26.5-31.5), a ring in its
    # unused top left (u 0.5-4.5, v 0.5-3.5): the DLL reads them there
    sys.path.insert(0, here); import net_arrow
    def lay(g, a, x0, y0):
        oy, ox = int(round(y0 * sh.K)), int(round(x0 * sh.K))
        sh.a[oy:oy + a.shape[0], ox:ox + a.shape[1]] = np.dstack([g, g, g, a])
    sh.clear(0, 26, 16, 32); sh.clear(0, 0, 5, 4)
    lay(*net_arrow.picture(14 * sh.K, 5 * sh.K), 1, 26.5)
    a = net_arrow.ring(4 * sh.K, 3 * sh.K)
    lay(0 * a, a, .5, .5)
    return ['the network arrows']

# --- bars ----------------------------------------------------------------------------------------------------------
# The bars' pieces share one light, the gold caps': from the upper left. A cap is a ball (its left half ends a bar on
# the left, its right half on the right, so the two ends are lit differently, as the game's are); a bar's fill is a
# cylinder lit the same way (brightest near its top, a glint along it, darker below); the small bars (the party's MP
# bar, the scroll bars' thumb) are the same: a cylinder with a half ball at each end.
def ball_light(dx, dy):
    """how lit a point of a ball (dx, dy: -1 to 1 across it) is, 0-1: from the upper left, a little from the front"""
    nz = np.sqrt(np.clip(1 - dx * dx - dy * dy, 0, 1))
    return np.clip(0.5 + 0.5 * (-0.45 * dx - 0.75 * dy + 0.5 * nz) / 0.98, 0, 1) ** 1.6

def ball_ramp(px):
    """five colours from the game's cap texels (rgb, 0-1), darkest to lightest"""
    order = np.argsort(px.mean(1))
    return np.stack([px[order[int((len(order) - 1) * q)]] for q in (0.12, 0.3, 0.5, 0.75, 0.95)])

METAL_BALL = os.path.join(here, 'art', 'metal_ball.png')   # (a neutral metal ball rendered in Blender, ui\blender_ball.py,
                                                           #  from "Metal ball" by sannas66, CC BY 4.0: ASSETS.md)
METAL_RIM = 0.8                               # its dark rim, texels wide (the game's ball has one)
METAL_FLOOR = 0.4                             # its shade side, 0-1 of the game's colours (the game's right cap is a mid green)
def metal_ball(ramp, S, d, inset=0.1, glint=0.35, rim=METAL_RIM):
    """the rendered metal ball d texels across, in the ramp's colours: its shading (how bright each point is) mapped
    through the game's own darkest-to-lightest colours, its highlights lifted toward white, a dark rim round it as the
    game's; its soft edge its own"""
    im = Image.open(METAL_BALL).convert('RGBA')
    n = d * S; m = int(round(inset * S))
    a = np.asarray(im.resize((n - 2 * m, n - 2 * m), Image.LANCZOS), np.float32) / 255
    L = a[..., :3].mean(-1); A = a[..., 3]
    inside = A > 0.5
    lo, hi = np.percentile(L[inside], 3), np.percentile(L[inside], 97)
    t = np.clip((L - lo) / max(hi - lo, 1e-3), 0, 1)
    t = METAL_FLOOR + (1 - METAL_FLOOR) * t
    idx = t * (len(ramp) - 1)
    col = np.stack([np.interp(idx, np.arange(len(ramp)), ramp[:, i]) for i in range(3)], -1)
    col = col + (1 - col) * (np.clip((L - hi) / max(1 - hi, 1e-3), 0, 1) * glint)[..., None]   # (above the 97th: a glint)
    k = n - 2 * m; yy, xx = np.mgrid[0:k, 0:k] + 0.5 - k / 2
    w = np.clip(1 - (k / 2 - np.hypot(xx, yy)) / (rim * S), 0, 1) ** 1.5   # (the rim: that far in from the edge)
    col = col * (1 - w[..., None]) + ramp[0] * 0.5 * w[..., None]
    out = np.zeros((n, n, 4), np.float32)
    out[m:n - m, m:n - m] = np.dstack([col.clip(0, 1), A])
    return out

def cap_fit(cap, game, sigma):
    """a cap (S per texel, rgba 0-1) brought to the game's (its texels, rgba 0-1): each point scaled by how the game's
    colour there compares with the cap's, both smoothed (sigma texels: the game's light and colours, not its texels'
    steps). The game's ball is green above and brown below; its right half as dark as the game's, not darker"""
    h, w = game.shape[:2]; S = cap.shape[0] // h
    X, Y = np.meshgrid((np.arange(w * S) + 0.5) / S, (np.arange(h * S) + 0.5) / S)
    ty, tx = np.mgrid[0:h, 0:w] + 0.5
    k = np.exp(-0.5 * ((X[..., None] - tx.ravel()) ** 2 + (Y[..., None] - ty.ravel()) ** 2) / sigma ** 2)
    out = cap.copy()
    mean = lambda v: v.reshape(h, S, w, S, -1).mean((1, 3))
    for _ in range(4):
        cov = mean(out[..., 3:]); ours = mean(out[..., :3] * out[..., 3:]) / np.maximum(cov, 1e-3)
        kw = k * ((game[..., 3] > 0.5) & (cov[..., 0] > 0.5)).ravel()
        sm = lambda v: (kw @ v.reshape(-1, 3)) / np.maximum(kw.sum(-1), 1e-9)[..., None]
        g, o = sm(game[..., :3]), sm(ours)
        out[..., :3] = np.clip(out[..., :3] * np.clip(g / np.maximum(o, 0.004), 0.5, 2), 0, 1)
    return out.astype(np.float32)

def ball(ramp, S, d, inset=0.1):
    """a gold ball d texels across (rgba at S per texel), its colours the ramp by how lit, a glint where most lit;
    no dark outline: its edge soft, inset texels inside the square"""
    X, Y = np.meshgrid((np.arange(d * S) + 0.5) / S, (np.arange(d * S) + 0.5) / S)
    r = d / 2 - inset
    dx, dy = (X - d / 2) / r, (Y - d / 2) / r
    rr = np.hypot(dx, dy)
    disc = np.clip((1 - rr) * r * S / SS * 0.7 + 0.5, 0, 1)
    lit = ball_light(dx, dy)
    idx = np.clip(lit * (len(ramp) - 1), 0, len(ramp) - 1)
    col = np.stack([np.interp(idx, np.arange(len(ramp)), ramp[:, i]) for i in range(3)], -1)
    col = (col + np.clip((lit - 0.88) * 8, 0, 1)[..., None] * 0.25).clip(0, 1)
    return np.dstack([col, disc]).astype(np.float32)

def cylinder(hue, S, w, h):
    """a bar's fill w x h texels lit as the balls are: its brightness down it from the ball's light on its middle
    column (the light from the upper left, so its top is lit), the hue the game's (its vertex colour tints it)"""
    Y = (np.arange(h * S) + 0.5) / S
    dy = (Y - h / 2) / (h / 2)
    lit = ball_light(np.zeros_like(dy), np.clip(dy, -0.98, 0.98))
    b = 0.45 + 0.55 * lit + np.clip((lit - 0.88) * 8, 0, 1) * 0.25
    img = np.clip(hue[None, None, :] * b[:, None, None], 0, 1) * np.ones((h * S, w * S, 1), np.float32)
    return np.dstack([img, np.ones((h * S, w * S), np.float32)]).astype(np.float32)

def tube(hue, S, w, h, inner):
    """a bar's glass tube, w x h texels: its middle rows (inner texels in from the top and the bottom: where the fill
    is drawn) a cylinder lit as the balls are; above and below them the tube's wall, a thin bright edge along its top
    (the light from above) and a softer one along its bottom, darker between, as the game's casing. The game draws
    the tube's rows dim (the track) and the fill tinted over its middle, so the wall shows round the fill as glass."""
    out = np.zeros((h * S, w * S, 4), np.float32)
    ih = h - 2 * inner
    out[int(round(inner * S)):int(round(inner * S)) + ih * S] = cylinder(hue, S, w, ih)
    Y = (np.arange(h * S) + 0.5) / S
    wall = (Y < inner) | (Y > h - inner)
    top_edge = np.exp(-0.5 * ((Y - 0.35 * inner) / (0.22 * inner)) ** 2)
    bot_edge = np.exp(-0.5 * ((Y - (h - 0.4 * inner)) / (0.25 * inner)) ** 2) * 0.55
    lum = 0.32 + 0.68 * np.maximum(top_edge, bot_edge)
    rim = np.clip(hue[None, :] * 0.35 + 0.65, 0, 1) * lum[:, None]
    out[wall] = np.concatenate([np.repeat(rim[wall][:, None, :], w * S, 1), np.ones((wall.sum(), w * S, 1), np.float32)], -1)
    return out

def minibar(hue, ramp, S, game, L=54, H=6):
    """a small bar L x H texels: a cylinder with a half ball (H across) at each end (the metal ball, as the caps', when
    its picture is there, in the colours of the game's ends: game, its L x H texels, rgba 0-1)"""
    out = cylinder(hue, S, L, H)
    ends = np.concatenate([game[:, :H // 2], game[:, -(H // 2):]], 1)
    bl = cap_fit(metal_ball(ramp, S, H, 0.0, rim=0.5), ends, 1.2 * H / 8) if os.path.exists(METAL_BALL) else ball(ramp, S, H)
    hs = H * S // 2
    out[:, :hs] = 0; out[:, -hs:] = 0
    out[:, :hs] = bl[:, :hs]
    out[:, -hs:] = bl[:, hs:]
    return out

def macro_button(c, S):
    """the macro palette's button (the bars' sheet's 32x32 bottom right, drawn stretched to each button): a glass tile,
    its rim (two texels) lit at the upper left and lower right corners, a softer bevel inside it (two more) and a
    graded face. Redrawn from the game's own texels, in its colours: along each side, the rim's and the bevel's colour
    the game's, smoothed along that side (the compression's 4x4 steps and specks gone); the face a smooth surface
    fitted to the game's (a quadratic in x and y); the edges between them kept sharp."""
    n = c.shape[0]
    def smooth(v, sigma=1.4):                       # a 1D profile (texels x channels), smoothed, the ends held
        x = np.arange(len(v)); out = np.empty_like(v)
        for i in range(len(v)):
            w = np.exp(-0.5 * ((x - i) / sigma) ** 2); out[i] = (v * w[:, None]).sum(0) / w.sum()
        return out
    # each band's colour along each side: top and bottom read along x, left and right along y
    bands = []
    for r in (0, 2):                                 # (the rim, rows/columns 0-1; the bevel, 2-3)
        top = smooth(c[r:r + 2, :, :3].mean(0)); bot = smooth(c[n - 2 - r:n - r, :, :3].mean(0))
        left = smooth(c[:, r:r + 2, :3].mean(1)); right = smooth(c[:, n - 2 - r:n - r, :3].mean(1))
        bands.append((top, bot, left, right))
    # the face: a quadratic surface fitted to its texels (4 to n-4)
    yy, xx = np.mgrid[4:n - 4, 4:n - 4].astype(np.float32) + 0.5
    A = np.stack([np.ones_like(xx), xx, yy, xx * xx, yy * yy, xx * yy], -1).reshape(-1, 6)
    coef = np.linalg.lstsq(A, c[4:n - 4, 4:n - 4, :3].reshape(-1, 3), rcond=None)[0]
    X, Y = grid(S, 0, 0, n, n)
    face = (np.stack([np.ones_like(X), X, Y, X * X, Y * Y, X * Y], -1) @ coef).astype(np.float32)
    # distance to each side, in texels, and which side is nearest
    dl, dr, dt, db = X, n - X, Y, n - Y
    d = np.minimum(np.minimum(dl, dr), np.minimum(dt, db))
    def band_colour(b):
        top, bot, left, right = b
        at = lambda prof, t: np.stack([np.interp(t - 0.5, np.arange(n), prof[:, i]) for i in range(3)], -1)
        side = np.argmin(np.stack([dt, db, dl, dr], -1), -1)
        col = np.where((side == 0)[..., None], at(top, X), 0)
        col = np.where((side == 1)[..., None], at(bot, X), col)
        col = np.where((side == 2)[..., None], at(left, Y), col)
        col = np.where((side == 3)[..., None], at(right, Y), col)
        return col
    rim, bevel = band_colour(bands[0]), band_colour(bands[1])
    e = 0.35                                         # (the rim's inner edge: a third of a texel)
    w_rim = np.clip((2.0 - d) / e + 0.5, 0, 1)[..., None]
    w_bev = np.clip((4.0 - d) / 1.2 + 0.5, 0, 1)[..., None]   # (the bevel fades into the face, as the game's does)
    col = face * (1 - w_bev) + bevel * w_bev
    col = col * (1 - w_rim) + rim * w_rim
    return np.dstack([(col / 255).clip(0, 1), np.ones(X.shape, np.float32)]).astype(np.float32)

def bars(p, sh):
    S = sh.S; K = sh.K
    a = p.astype(np.float32) / 255
    ramp = ball_ramp(a[8:16, 0:8][a[8:16, 0:8, 3] > 0.5][:, :3])
    # the bar's fill (rows 1-6, a texel inside the track; the track, rows 0-7, xihdui draws from the game's own picture):
    # a cylinder lit as the caps are, in the texture's own hue (the game tints it per bar), in a tube as the game's
    hue = a[0:8, :, :3].reshape(-1, 3).mean(0); hue = hue / max(hue.max(), 1e-3)
    sh.clear(0, 0, 64, 8)
    sh.put(tube(hue, S, 64, 8, 1), 0, 0)
    # the gold caps (rows 8-15): the ball
    sh.clear(0, 8, 8, 16)
    # (round: squarer scored higher but looked wrong; its colours the game's, green above and brown below, 70.8 against 69.0)
    cap = cap_fit(metal_ball(ramp, S, 8, 0.0, rim=0.5), a[8:16, 0:8], 1.2) if os.path.exists(METAL_BALL) else ball(ramp, S, 8)
    sh.put(cap, 0, 8)
    # the party MP bar (rows 9-14, columns 9-62): a small bar, its body the game's hue, its ends half balls
    hue = np.median(a[9:15, 13:59, :3].reshape(-1, 3), 0); hue = hue / max(hue.max(), 1e-3)
    sh.clear(8, 8, 64, 16)
    sh.put(minibar(hue, ramp, S, a[9:15, 9:63]), 9, 9)   # (its ends the metal ball, as the caps)
    sh.clear(12, 9, 60, 15)                             # (its middle, where its fill is drawn: as the bars')
    sh.put(tube(hue, S, 48, 6, 1), 12, 9)
    # the green "!" of the OK and Take buttons (ui\exclaim.py), flat, in the game's green
    f = os.path.join(here, 'art', 'exclaim.png')
    if os.path.exists(f):
        c = np.asarray(Image.open(f).convert('L').resize((9 * S, 14 * S), Image.LANCZOS), np.float32) / 255
        g = np.median(a[18:29, 3:6, :3][a[18:29, 3:6, 1] > 0.7], 0)
        sh.clear(0, 17, 9, 31)
        # (as the game's: added onto what is behind, so black round it is nothing; opaque a texel round it, as there)
        sh.put(np.dstack([g * c[..., None], np.clip(grow(c, 0.9, S), 0, 1)]), 0, 17)
    # the cyan return arrow of the Return button (the delivery box: texels 19-32, rows 18-29; drawn in 19-32, 17-30): one stroke of
    # even width, down from the top and round a rounded corner to the left, ending in an arrowhead centred on it, in the game's
    # cyan; drawn as the "!" (added onto what is behind, opaque a texel round it)
    W, SX, TOP, BY, R = 3.6, 28.3, 19.0, 24.4, 1.1           # its width; the stem's middle, its top; the bar's middle; the corner's radius (to the middle)
    TIP, BASE, HALF = 19.3, 24.0, 3.6                          # the head: its tip, its back, half its height
    X, Y = grid(S * 4, 19, 17, 13, 13)
    cx, cy = SX - R, BY - R                                      # (the corner's centre)
    stem = np.where((Y >= TOP) & (Y < cy), np.abs(X - SX), np.inf)
    bar = np.where((X <= cx) & (X >= BASE - 0.5), np.abs(Y - BY), np.inf)
    arc = np.where((X > cx) & (Y > cy), np.abs(np.hypot(X - cx, Y - cy) - R), np.inf)
    d = np.minimum(np.minimum(stem, bar), arc) - W / 2           # (the stroke, as a distance: inside it is below 0)
    # the head: a triangle, its tip on the bar's middle
    t = np.clip((X - TIP) / (BASE - TIP), 0, None); head = np.maximum(np.abs(Y - BY) - HALF * t, X - BASE) * (BASE - TIP) / np.hypot(BASE - TIP, HALF)
    head = np.maximum(head, TIP - X)
    d = np.minimum(d, head)
    c = np.clip(0.5 - d * S * 4, 0, 1)
    c = c.reshape(13 * S, 4, 13 * S, 4).mean((1, 3))
    cyan = a[18:29, 19:32, :3].reshape(-1, 3); cyan = cyan[cyan.sum(1).argmax()]
    sh.clear(19, 17, 32, 30)
    sh.put(np.dstack([cyan * c[..., None], np.clip(grow(c, 0.9, S), 0, 1)]), 19, 17)
    # the red underline under a chosen setting (texels 9-19, rows 22-25; drawn added onto what is behind, in three
    # pieces: a left end from 9, the middle stretched from 10-18, a right end to 19): a smooth red line two texels
    # tall with a soft glow, the game's red, fading in at its left end and out at its right; the compression's specks
    # along its top (which showed as notches at its ends) gone. Black is nothing (it is added).
    X, Y = grid(S, 9, 21, 10, 5)
    red = a[23:25, 10:18, :3].reshape(-1, 3).max(0)
    d = np.maximum(np.abs(Y - 24.0) - 1.0, 0)                               # outside the two-texel core
    glow = np.clip(1 - d * S / SS * 0.9, 0, 1) * 0.85 + np.exp(-0.5 * (d / 0.45) ** 2) * 0.15
    ends = np.clip((X - 9.0) / 0.9, 0, 1) * np.clip((19.0 - X) / 0.9, 0, 1)
    c = red * (glow * ends)[..., None]
    sh.clear(9, 21, 19, 26)
    sh.put(np.dstack([c.clip(0, 1), np.ones(X.shape, np.float32)]), 9, 21)
    # the target window's red corner (rows 32-62; the Target window draws to row 54, Wide Scan's crosshair, two of it
    # mirrored, all of it): a glowing line along the top and down the side, its colour along each arm the game's
    # (bright at the corner, dark at the far end). The game's is DXT: its colour steps every four texels, a block
    # each; ours a smooth fall through the blocks' middles
    X, Y = grid(S, 0, 31, 34, 33)
    def smooth_fall(means, mids, t):
        """the colour at t (texels along the arm): through each block's mean at its middle, the corners rounded"""
        f = np.linspace(mids[0] - 4, mids[-1] + 4, 400)
        lin = np.stack([np.interp(f, mids, [m[i] for m in means]) for i in range(3)], -1)
        k = np.exp(-0.5 * (np.arange(-60, 61) * (f[1] - f[0]) / 1.4) ** 2); k /= k.sum()
        sm = np.stack([np.convolve(np.pad(lin[:, i], 60, mode='edge'), k, 'valid') for i in range(3)], -1)
        return np.stack([np.interp(t, f, sm[:, i]) for i in range(3)], -1)
    top_mids = [2.5] + [4 * b + 2.0 for b in range(1, 8)]                       # (texels 1-3, then 4-7 ... 28-31)
    top_means = [a[32:34, 1:4, :3].reshape(-1, 3).mean(0)] + [a[32:34, 4 * b:4 * b + 4, :3].reshape(-1, 3).mean(0) for b in range(1, 8)]
    side_mids = [34.0 + 4 * b for b in range(7)] + [61.5]                       # (rows 32-35 ... 56-59, then 60-62)
    side_means = [a[32 + 4 * b:36 + 4 * b, 1:3, :3].reshape(-1, 3).mean(0) for b in range(7)] + [a[60:63, 1:3, :3].reshape(-1, 3).mean(0)]
    cy, cx = 33.1, 2.0                                  # (a tenth low: room for its soft top edge above row 32)
    d_top = np.where((X >= cx) & (X <= 33.0), np.abs(Y - cy), 9)
    d_side = np.where((Y >= cy) & (Y <= 63.0), np.abs(X - cx), 9)
    # (the corner's outer quarter: square, as the game's; left out, it showed as a dark notch where the arms meet)
    d_corner = np.where((X < cx) & (Y < cy), np.maximum(cx - X, cy - Y), 9)
    d = np.minimum(np.minimum(d_top, d_side), d_corner)
    core = np.clip((1.0 - d) * S / SS * 0.9 + 0.5, 0, 1)   # (two texels thick, as the game's)
    # (a soft edge, as the game's line has when drawn larger, the same either side: the row above is the coin's, so
    # it ends within a texel; in the line's own colour, not darker: a darker one read as a black shadow over the map)
    glow = np.exp(-0.5 * ((d - 1.0).clip(0) / 0.25) ** 2) * np.clip((1.2 - d) * 8, 0, 1)
    # (as strong as the game's: 85% of it, thinner, when the wedges lay over it; they now sit beside it, ui\wedge.py)
    A = np.maximum(core, glow * 0.6) * np.clip((Y - 31.9) * 8, 0, 1)
    ct = smooth_fall(top_means, top_mids, np.clip(X, 1, 32))
    cs = smooth_fall(side_means, side_mids, np.clip(Y, 32, 63))
    c = np.where((d_top <= d_side)[..., None], ct, cs)
    c = c.clip(0, 1)
    sh.clear(0, 31, 32, 64)
    sh.put(np.dstack([c, A])[:, :32 * S], 0, 31)
    # the macro palette's button (32-64, 32-64)
    sh.clear(32, 32, 64, 64)
    sh.put(macro_button(p[32:64, 32:64].astype(np.float32), S), 32, 32)
    return ['the bars\' fill, gold caps and MP bar (lit as one)', 'the red underline', 'the target window\'s red corner',
            'the macro palette\'s button']

# --- the bars' and scroll bars' track: the game's glass, its noise gone --------------------------------------------
def track_profile(a, S, neutral):
    """the game's track across its width (a: texels across x channels, RGBA 0-1), each texel the mean of its row (or
    column) all along the bar: the same glass, light middle and darker walls, its colour blotches (the texture's
    noise, which tinted read as a red or blue haze and wavy edges) gone. Sampled S times a texel, a smooth curve
    through the texels' middles (no steps, its ends held). neutral: each texel's grey, its brightness kept."""
    n = a.shape[0]
    if neutral: a = np.concatenate([np.repeat(a[:, :3].mean(1, keepdims=True), 3, 1), a[:, 3:]], 1)
    t = (np.arange(n * S) + 0.5) / S - 0.5                      # (in texels, from the first texel's middle)
    return np.stack([np.interp(t, np.arange(n), a[:, i]) for i in range(4)], -1).astype(np.float32)

def bars_track(p, sh, neutral=False):
    """the bars' sheet for their track (xihdui draws the track, a selected slider's highlight, the character list's bars
    and the party MP bar's middle from this one; the fill from the other): rows 0-7 and the MP bar's middle (rows
    9-14, columns 12-59), each row the game's, the same all along"""
    done = bars(p, sh)
    S = sh.S; a = p.astype(np.float32) / 255
    # the red "-" of the Cancel and Drop buttons (texels 9-19, rows 22-25; the underline in the other picture): a straight
    # bar (slanted ends made it a rhombus), the game's red, flat
    X, Y = grid(S, 8, 21, 12, 5)
    red = a[23:25, 10:18, :3].reshape(-1, 3).max(0)
    d = np.minimum(np.minimum(X - 9.875, 18.125 - X), np.minimum(Y - 22.75, 25.0 - Y))
    sh.clear(8, 21, 20, 26)
    sh.put(np.dstack([np.broadcast_to(red, X.shape + (3,)), np.clip(d * S + 0.5, 0, 1)]), 8, 21)
    prof = track_profile(a[0:8].mean(1), S, neutral)
    sh.clear(0, 0, 64, 8)
    sh.put(np.repeat(prof[:, None, :], 64 * S, 1), 0, 0)
    prof = track_profile(a[9:15, 12:60].mean(1), S, neutral)
    sh.clear(12, 9, 60, 15)
    sh.put(np.repeat(prof[:, None, :], 48 * S, 1), 12, 9)
    # the Gil item's icon (gilitem.tex beside this sheet: from the game's item DAT) in the small coin's place (32-48, 16-32):
    # drawn by xihdui for the coin beside "Current Gil" (the one beside an amount, under its G, is the other picture's)
    f = os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), 'gilitem.tex')
    if os.path.exists(f):
        g = load(f)[0].astype(np.float32) / 255; n = 16 * sh.K
        pm = np.dstack([g[..., :3] * g[..., 3:4], g[..., 3:4]])
        up = np.stack([np.asarray(Image.fromarray(pm[..., i], 'F').resize((n, n), Image.BICUBIC)) for i in range(4)], -1).clip(0, 1)
        sh.a[16 * sh.K:32 * sh.K, 32 * sh.K:48 * sh.K] = np.dstack([(up[..., :3] / np.maximum(up[..., 3:4], 1e-4)).clip(0, 1) * (up[..., 3:4] > 1e-4), up[..., 3:4]])
        done = done + ['the Gil item\'s icon']
    return done + ['the track: the game\'s rows, smoothed along the bar' + (' (grey)' if neutral else '')]

def scroll_track(p, sh, neutral=False):
    """the scroll bars' sheet for their track and the thumb the game draws from it (columns 56-63): each column the
    game's, the same all the way down"""
    done = scroll(p, sh)
    S = sh.S; a = p.astype(np.float32) / 255
    prof = track_profile(a[:, 56:64].mean(0), S, neutral)
    sh.clear(56, 0, 64, 64)
    sh.put(np.repeat(prof[None, :, :], 64 * S, 0), 56, 0)
    return done + ['the track: the game\'s columns, smoothed along the bar' + (' (grey)' if neutral else '')]

# --- the scroll bars (the sheet with the scroll ball and thumb) ----------------------------------------------------
def scroll(p, sh):
    """the scroll bar's ball (texels 48-56, 0-8: its top half caps the bar's top, its bottom half the bottom) and its
    thumb (49-55, 9-63): the bars' ball and small bar turned a quarter clockwise (as the game's are: their light comes
    from the upper right), the colours this sheet's own"""
    S = sh.S
    a = p.astype(np.float32) / 255
    cap = a[0:8, 48:56]
    ramp = ball_ramp(cap[cap[..., 3] > 0.5][:, :3])
    sh.clear(48, 0, 56, 8)
    bl = np.rot90(metal_ball(ramp, S, 8, 0.0, rim=0.5) if os.path.exists(METAL_BALL) else ball(ramp, S, 8), -1).copy()   # (metal: by score, 89.3 against 85.1)
    sh.put(cap_fit(bl, cap, 1.2) if os.path.exists(METAL_BALL) else bl, 48, 0)   # (in the game's colours, as the bars' caps)
    hue = np.median(a[13:59, 49:55, :3].reshape(-1, 3), 0); hue = hue / max(hue.max(), 1e-3)
    sh.clear(48, 8, 56, 64)
    sh.put(np.rot90(minibar(hue, ramp, S, np.rot90(a[9:63, 49:55])), -1).copy(), 49, 9)
    # the track (texels 56-64, the whole height: the game repeats it down the bar; xihdui now draws it, and the thumb the
    # game draws from it, from the game's own picture, so this is no longer seen): a cylinder centred on the track, lit
    # from the front as the game's is (its highlight a little left of the middle, the edges only a little darker, so
    # neither side goes dark: tinted, a dark side shows as a brown line), the same all the way down (no seam)
    col = a[:, 56:64]
    hue = np.median(col[..., :3].reshape(-1, 3), 0); hue = hue / max(hue.max(), 1e-3)
    X = (np.arange(8 * S) + 0.5) / S + 56
    dx = np.clip((X - 60.0) / 4.0, -1, 1)
    bright = 0.74 + 0.2 * np.sqrt(1 - dx * dx) + 0.1 * np.exp(-0.5 * ((dx + 0.25) / 0.22) ** 2)
    img = np.clip(hue[None, None, :] * bright[None, :, None], 0, 1) * np.ones((64 * S, 1, 1), np.float32)
    # (xihdui draws the track and the thumb from the game's own picture: this one is no longer seen)
    wall = (X < 57) | (X > 63)
    right = np.exp(-0.5 * ((X - 63.65) / 0.22) ** 2)
    left = np.exp(-0.5 * ((X - 56.4) / 0.25) ** 2) * 0.55
    lum = 0.32 + 0.68 * np.maximum(right, left)
    rim = np.clip(hue * 0.35 + 0.65, 0, 1)[None, :] * lum[:, None]
    img[:, wall] = rim[wall][None, :, :]
    sh.clear(56, 0, 64, 64)
    sh.put(np.dstack([img, np.ones((64 * S, 8 * S), np.float32)]).astype(np.float32), 56, 0)
    return ['the scroll bars\' ball, thumb and track']

# --- the compass -----------------------------------------------------------------------------------------------------
# the compass's look: its shapes from the game's design, their brightness and opacity fitted to the game's (once)
COMPASS = dict(R=30.6, edge=1.4, inner_r=23.0, band_l=0.72, band_a=0.85, ring_l=0.25, ring_a=-0.14,
               spoke_l=0.78, spoke_a=0.35, mark_l=0.72, mark_a=0.32, centre_l=0.6, centre_a=0.4)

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
def itemslot(p, sh):
    """the equipment menu's slot tile (32x32, grey: the game tints it): a flat middle in a bevel four texels wide, its
    top and left dark, its right and bottom light, the bands meeting on the diagonals (the right band over the top
    one, the left over the bottom one, as the game's); each the game's own grey, the edges between them sharp (the
    game's are stepped)"""
    a = p.astype(np.float32) / 255
    band = lambda r: np.median(r.reshape(-1, 4), 0)
    top, left, right, bottom, mid = (band(a[0:4, 8:24]), band(a[8:24, 0:4]), band(a[8:24, 28:32]), band(a[28:32, 8:24]),
                                     band(a[8:24, 8:24]))
    X, Y = grid(sh.S, 0, 0, 32, 32)
    W, aa = 4.0, 1.0 / sh.S
    def inside(d): return np.clip(d / aa + 0.5, 0, 1)      # 1 where d > 0, antialiased over one HD pixel
    dl, dr, dt, db = X, 32 - X, Y, 32 - Y
    mid_w = inside(np.minimum.reduce([dl, dr, dt, db]) - W)
    rim = 1 - mid_w
    w_r = rim * inside(dt - dr) * inside(db - dr)                       # the right band: nearest the right edge
    w_l = rim * (1 - w_r) * inside(dt - dl) * inside(db - dl)           # the left: nearest the left
    w_t = rim * (1 - w_r) * (1 - w_l) * inside(db - dt)                 # the top
    w_b = rim * (1 - w_r) * (1 - w_l) * (1 - w_t)                       # the bottom: what is left
    col = sum(w[..., None] * c for w, c in ((mid_w, mid), (w_r, right), (w_l, left), (w_t, top), (w_b, bottom)))
    sh.clear(0, 0, 32, 32)
    sh.put(col.clip(0, 1).astype(np.float32), 0, 0)
    return ['the equipment slot tile']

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

# --- the coloured balls: the chat's auto-translate brackets, the map's markers -------------------------------------
# One picture of a marbled glass ball (ui\art\sphere.png, see ASSETS.md), lit from the upper left, used as it is, only
# tinted for each of the game's balls: its light and shade kept, around the game ball's colour (its glint toward
# white, as light is), as see-through as the game's, and a third of a texel clear of the cell's edge.
_SPHERE = None
def sphere():
    global _SPHERE
    if _SPHERE is None:
        im = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art', 'sphere.png')).convert('RGBA')).astype(np.float32) / 255
        _SPHERE = im
    return _SPHERE

def sphere_ball(c, S, d, inset=0.35, colours=None, picture=None):
    """the sphere d texels across (rgba at S per texel), tinted the colour of the game's ball c (d x d rgba, 0-1; or
    colours: another ball's cell, for one with too few texels of its own), inset texels clear of the cell's edge. A
    thin rim round it, the game ball's own outline colour a touch darker (half a texel wide at 16 across)"""
    src = colours if colours is not None else c
    m = src[..., 3] > 0.5 * src[..., 3].max()                 # (the brackets' are half see-through)
    col = np.median(src[m][:, :3], 0)
    opacity = float(np.median(src[..., 3][m]))
    D = int(round((d - 2 * inset) * S))
    sp = sphere() if picture is None else picture   # (another ball's picture: the item badges')
    pm = np.dstack([sp[..., :3] * sp[..., 3:4], sp[..., 3:4]])
    pm = np.stack([np.asarray(Image.fromarray(pm[..., i], 'F').resize((D, D), Image.LANCZOS)) for i in range(4)], -1).clip(0, 1)
    out = np.zeros((d * S, d * S, 4), np.float32)
    o = (d * S - D) // 2
    out[o:o + D, o:o + D] = pm
    A = out[..., 3]
    rgb = np.where(A[..., None] > 1e-4, out[..., :3] / np.maximum(A[..., None], 1e-4), 0)
    lum = rgb.mean(-1)
    k = lum / max(float(np.median(lum[A > 0.5])), 1e-3)          # the picture's light and shade, around its middle
    new = (col[None, None, :] * k[..., None]).clip(0, 1)
    new = new + (1 - new) * np.clip(k - 1.6, 0, 1)[..., None] * 0.6
    pad = np.pad(m, 1)
    edge = m & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    ev = src[edge][:, :3] if edge.any() else src[m][:, :3]
    ev = ev[np.argsort(ev.mean(1))][:max(1, len(ev) // 3)]              # the game ball's outline: its darker edge texels
    rcol = ev.mean(0) * 0.75                                            # (a touch darker)
    X, Y = np.meshgrid((np.arange(d * S) + 0.5) / S, (np.arange(d * S) + 0.5) / S)
    inside = (d - 2 * inset) / 2 - np.hypot(X - d / 2, Y - d / 2)          # texels in from the ball's edge
    w = max(0.3, d / 32)
    e = np.clip(1 - (inside - 0.25 * w) / (0.75 * w), 0, 1); e = e * e * (3 - 2 * e)
    new = new * (1 - e[..., None]) + rcol * e[..., None]
    return np.dstack([new.clip(0, 1), A * opacity]).astype(np.float32)

BRACKET_LIGHT = (3.0, 3.4)          # where the game's bracket balls are brightest (texels of 8): centre left, a little high
def bracket(p, sh):
    """an auto-translate bracket's 8x8 ball (green: its left half the opening bracket; red: its right half the closing
    one, each stretched to 4x16), lit as the game's: from where its highlight is (BRACKET_LIGHT), one small glint there in
    a lighter shade of the ball's own colour (never white); the red one also lit along its right edge, as the game's red
    ball is (what shows the closing bracket as thick as the opening one). In this ball's own colours, as see-through as
    the game's, out to its cell's edge (as thick as the game's brackets)."""
    a = p.astype(np.float32) / 255
    m = a[..., 3] > 0.5 * a[..., 3].max()                 # (the game's are half see-through)
    ramp = ball_ramp(a[m][:, :3])
    red = a[m][:, 0].mean() > a[m][:, 1].mean()           # (the closing bracket's ball)
    S, d = sh.S, 8
    X, Y = np.meshgrid((np.arange(d * S) + 0.5) / S, (np.arange(d * S) + 0.5) / S)
    r = d / 2; dx, dy = (X - d / 2) / r, (Y - d / 2) / r
    disc = np.clip((1 - np.hypot(dx, dy)) * r * S / SS * 0.7 + 0.5, 0, 1)
    nz = np.sqrt(np.clip(1 - dx * dx - dy * dy, 0, 1))
    hx, hy = BRACKET_LIGHT
    lx, ly = (hx - d / 2) / r, (hy - d / 2) / r; lz = np.sqrt(max(1e-6, 1 - lx * lx - ly * ly))   # (the light: the normal there)
    lit = .25 + .75 * np.clip(dx * lx + dy * ly + nz * lz, 0, 1) ** 1.3
    if red: lit = lit + .9 * np.clip((dx - .35) / .65, 0, 1) ** 1.5 * np.clip(1 - np.abs(dy) * 1.1, 0, 1)
    lit = np.clip(lit, 0, 1)
    idx = np.clip(lit * (len(ramp) - 1), 0, len(ramp) - 1)
    col = np.stack([np.interp(idx, np.arange(len(ramp)), ramp[:, i]) for i in range(3)], -1)
    glint = np.exp(-(((X - hx) / .55) ** 2 + ((Y - hy) / .45) ** 2))
    top = ramp[-1] + (1 - ramp[-1]) * .35
    col = (col + (top - col) * (glint * .8)[..., None]).clip(0, 1)
    bl = np.dstack([col, disc]).astype(np.float32)
    bl[..., 3] *= float(np.median(a[..., 3][m]))
    sh.clear(0, 0, 8, 8)
    sh.put(bl, 0, 0)
    return ["the auto-translate bracket's ball"]

PARTY_CYAN = np.array([0x61, 0x80, 0x80]) * 2 / 255       # a party member's name (its tint c0618080, doubled)
def markblue(p, sh):
    """the blue map dot (8x8: players on the map screen and ximap's map): the bracket's ball (as the red player
    ball), its light and shade the game ball's, in the colour of a party member's name, as see-through as the game's"""
    a = p.astype(np.float32) / 255
    m = a[..., 3] > 0.5 * a[..., 3].max()
    lum = a[m][:, :3].max(1); lum = lum / max(float(lum.max()), 1e-3)
    ramp = ball_ramp(np.clip(lum[:, None] * PARTY_CYAN[None, :], 0, 1))
    b = ball(ramp, sh.S, 8, 0.35)
    b[..., 3] *= float(np.median(a[..., 3][m]))
    sh.clear(0, 0, 8, 8)
    sh.put(b, 0, 0)
    return ["the blue map dot, a party member's name's colour"]

def markers(p, sh):
    """the map markers' sheet (64x64): its balls (the four 16x16 in the top row, the red one under them that is the
    player's marker's stem, the small red dot beside it) the sphere, each in its own colours (xihdui draws them
    upright, so their light never turns); the square gems and the X as the game's, enlarged"""
    a = p.astype(np.float32) / 255
    def redo(x, y, d, colours=None):
        sh.clear(x, y, x + d, y + d)
        sh.put(sphere_ball(a[y:y + d, x:x + d], sh.S, d, colours=colours), x, y)
    for x in (0, 16, 32, 48): redo(x, 0, 16)
    redo(32, 16, 16)
    redo(48, 21, 6, a[16:32, 32:48])                    # (in the red ball's colours: too few texels of its own)
    return ["the map markers' balls"]

# The map's arrowheads drawn as the menu cursor's head is (ui\cursor.py): a cut gem, turned to point down: two faces either
# side of a ridge from the notch to the tip, each face's colour a plane fitted to the game's own light on it (frame by
# frame: the Wide Scan arrow's frames keep their light), a thin sharp light line on the ridge, glass edges catching a
# little more light, a thin even darker border. The corners are the game's (each arrowhead 20 x 23 texels: its barbs at
# its top corners, its notch at the top's middle, its tip below it)
ARROW_CELLS = [(1, 9), (22, 9), (43, 9), (1, 41), (22, 41), (43, 41)]   # (each one's top left; the player's is (1, 41))
ARROW_W, ARROW_H, ARROW_NOTCH, ARROW_TIP_X = 20, 23, 5, 10              # (texels: its size, the notch's depth, the tip's column)
ARROW_LINE, ARROW_BORDER, ARROW_GLASS = 0.45, 0.3, 0.22

def arrow_shape(x, y):
    bl, br = (x, y), (x + ARROW_W, y)
    tip, notch = (x + ARROW_TIP_X + 0.5, y + ARROW_H), (x + ARROW_TIP_X + 0.5, y + ARROW_NOTCH)
    return [bl, notch, br, tip], [[bl, notch, tip], [notch, br, tip]], (notch, tip)

ARROW_SWEEP_W, ARROW_SWEEP_SOFT, ARROW_SWEEP_AMP = 2.5, 2.5, 0.45     # (the Wide Scan arrow's sheen: core, sides (texels), strength)

def arrow_fit(a, x, y):
    """each face's colour plane (rgb = c0 + c1 x + c2 y, x and y from the arrowhead's top left), fitted to the game's
    solid texels on it"""
    bx, by, W, H = x - 1, y - 1, ARROW_W + 2, ARROW_H + 2
    _, faces, _ = arrow_shape(x, y)
    tx, ty = np.meshgrid(np.arange(bx, bx + W) + 0.5, np.arange(by, by + H) + 0.5)
    sub = np.pad(a, ((2, 2), (2, 2), (0, 0)))[by + 2:by + 2 + H, bx + 2:bx + 2 + W]
    solid = sub[..., 3] > sub[..., 3].max() * 0.7
    out = []
    for f in faces:
        ok = (poly(4, bx, by, W, H, f).reshape(H, 4, W, 4).mean((1, 3)) > 0.95) & solid
        M = np.stack([np.ones(ok.sum()), tx[ok] - x, ty[ok] - y], 1)
        out.append(np.linalg.lstsq(M, sub[..., :3][ok], rcond=None)[0])
    return out

def arrow_band(a, x, y):
    """where the game's bright band sits on one of its frames (texels down from its top: the middle of its brightest
    fifth of solid texels), and how light the frame is overall"""
    f = a[y:y + ARROW_H, x:x + ARROW_W]; s = f[..., 3] > f[..., 3].max() * 0.7; l = f[..., :3].mean(-1)
    ys, _ = np.nonzero((l > np.quantile(l[s], .8)) & s)
    return ys.mean() + 0.5, float(l[s].mean())

def arrow_gem(a, x, y, S, base=None, coefs=None, sweep=None):
    """one arrowhead at S per texel over its 22 x 25 box from (x - 1, y - 1): the game's light on each face (a plane of
    its colour; coefs: given planes instead, the Wide Scan frames' shared ones), in base's colour (its brightness the
    game's, gently) when given, else the game's own colours; sweep: where a sheen band crosses it (texels down from its
    top), lightening it toward its lightest"""
    bx, by, W, H = x - 1, y - 1, ARROW_W + 2, ARROW_H + 2
    out, faces, ridge = arrow_shape(x, y)
    X, Y = grid(S, bx, by, W, H)
    tx, ty = np.meshgrid(np.arange(bx, bx + W) + 0.5, np.arange(by, by + H) + 0.5)
    sub = np.pad(a, ((2, 2), (2, 2), (0, 0)))[by + 2:by + 2 + H, bx + 2:bx + 2 + W]   # (the bottom row's box passes the sheet's edge)
    solid = sub[..., 3] > sub[..., 3].max() * 0.7
    sil = poly(S, bx, by, W, H, out)
    lum_all = sub[..., :3].mean(-1)[solid]; med = float(np.median(lum_all))
    rgb = np.zeros(X.shape + (3,), np.float32); cov = np.zeros(X.shape, np.float32)
    for f in faces:
        m = poly(S, bx, by, W, H, f)
        mt = poly(4, bx, by, W, H, f).reshape(H, 4, W, 4).mean((1, 3)) > 0.95
        ok = mt & solid
        coef = coefs[faces.index(f)] if coefs is not None else np.linalg.lstsq(np.stack([np.ones(ok.sum()), tx[ok] - x, ty[ok] - y], 1), sub[..., :3][ok], rcond=None)[0]
        c = np.stack([np.ones_like(X), X - x, Y - y], -1) @ coef
        if base is not None: c = base * np.clip(c.mean(-1, keepdims=True) / max(med, 1e-3), 0.8, 1.2)
        rgb += c * m[..., None]; cov += m
    rgb = rgb / np.maximum(cov, 1e-6)[..., None]
    top = (base * 1.25 if base is not None else sub[..., :3][solid][lum_all >= np.quantile(lum_all, .97)].mean(0)).clip(0, 1)
    if sweep is not None:                                       # (the sheen: a flat core, soft falling sides)
        d = np.abs((Y - y) - sweep)
        band = np.where(d < ARROW_SWEEP_W / 2, 1.0, np.exp(-.5 * ((d - ARROW_SWEEP_W / 2) / ARROW_SWEEP_SOFT) ** 2))
        rgb = rgb + (top - rgb) * (band * ARROW_SWEEP_AMP)[..., None]
    edge = (base * 0.55 if base is not None else sub[..., :3][(sub[..., 3] > 0) & ~solid].mean(0) if ((sub[..., 3] > 0) & ~solid).any() else rgb.mean((0, 1)) * .55)
    d = np.hypot(*(lambda p0, p1: (lambda t: (X - (p0[0] + t * (p1[0] - p0[0])), Y - (p0[1] + t * (p1[1] - p0[1]))))(
        np.clip(((X - p0[0]) * (p1[0] - p0[0]) + (Y - p0[1]) * (p1[1] - p0[1])) / ((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2), 0, 1)))(*ridge))
    line = np.clip((.16 - d) * S + .5, 0, 1) * sil
    rgb = rgb + (top - rgb) * (line * ARROW_LINE)[..., None]
    din = np.full(X.shape, 9.0)
    for i in range(4):
        p0, p1 = out[i], out[(i + 1) % 4]
        t = np.clip(((X - p0[0]) * (p1[0] - p0[0]) + (Y - p0[1]) * (p1[1] - p0[1])) / ((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2), 0, 1)
        din = np.minimum(din, np.hypot(X - p0[0] - t * (p1[0] - p0[0]), Y - p0[1] - t * (p1[1] - p0[1])))
    fres = np.exp(-np.maximum(din - ARROW_BORDER, 0) / .9) * sil
    rgb = rgb + (top - rgb) * (fres * ARROW_GLASS)[..., None]
    bd = np.clip((ARROW_BORDER - din) * S + .5, 0, 1) * sil
    rgb = rgb * (1 - bd[..., None]) + np.asarray(edge, np.float32) * bd[..., None]
    A = sil if base is not None else sil * float(np.median(sub[..., 3][solid]))
    return np.dstack([rgb.clip(0, 1), A]).astype(np.float32)

# the order the game plays each animation in (read live, ximap's /xm status, 2026-12-01): the cursor's frames by their
# cells' top left, the Wide Scan arrow's by its cells (ARROW_CELLS: top row left to right, then the bottom row). Both cycle
CURSOR_PLAY = [(0, 22), (0, 43), (32, 1), (32, 22), (32, 43), (0, 1)]
ARROW_PLAY = ARROW_CELLS

def cursor_heads(cursor_tex, K):
    """the menu cursor's head from each of its HD frames (ui\\cursor.py's), turned to point down, in the order the game
    plays them (CURSOR_PLAY); and its solid texels' opacity"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cursor
    p, _ = load(cursor_tex)
    cs = cursor.build(p).a                                              # (at cursor.K a texel)
    k = cursor.K
    head = cursor.gem_shape()[0]
    hm = poly(k, 0, 0, 32, 21, cursor.grown(head, 0.3))[:, 9 * k:]   # (its head alone, the tail's point left out)
    def cut(c):
        f = cs[c[1] * k:(c[1] + 21) * k, (c[0] + 9) * k:(c[0] + 32) * k].copy(); f[..., 3] *= hm
        return np.rot90(f, -1)                                          # (its barbs to its tip, pointing down)
    frames = [cut(c) for c in CURSOR_PLAY]
    allp = np.concatenate([f[f[..., 3] > 0.5] for f in frames])
    return dict(frames=frames, amed=float(np.median(allp[:, 3])))

def player_red(base_ref):
    """the colour the game's tint for the player's point (0x803141, doubled) turns into the player ball's red"""
    tint = np.array([0x80, 0x31, 0x41], np.float32) / 255 * 2
    mk = load(os.path.join(os.path.dirname(os.path.abspath(base_ref)), 'markers.tex'))[0].astype(np.float32) / 255   # (beside this sheet's)
    red = mk[16:32, 32:48]; red = np.median(red[red[..., 3] > 0.5][:, :3], 0)   # (the player ball's red, as drawn)
    return np.clip(red / tint, 0, 1)

def maparrow(p, sh):
    """the map's arrowheads' sheet (64x64): the six frames of the Wide Scan tracking arrow (tinted blue). The game also
    draws the player's marker's point from the bottom left one, tinted red: that is a picture of its own here
    (maparrow_player, which xihdui and ximap draw it from), so this one is a frame as the others are (as the player's
    red point it showed as a dark frame in the animation). Each frame the menu cursor's head itself (ui\\cursor.py),
    turned to point down, in its own colours (the game's blue tint makes it blue): the arrow's frame at each step of the
    game's play the cursor's frame at the same step (CURSOR_PLAY, ARROW_PLAY), so it animates as the cursor does"""
    a = p.astype(np.float32) / 255
    heads = cursor_heads(os.path.join(os.path.dirname(os.path.abspath(ref)), 'cursor.tex'), sh.K)
    sol = a[a[..., 3] > a[..., 3].max() * 0.7]
    amed = float(np.median(sol[:, 3]))
    K = sh.K
    frames = []
    for (x, y), h in zip(ARROW_PLAY, heads['frames']):
        hd = np.asarray(Image.fromarray((h * 255).astype(np.uint8), 'RGBA').resize((ARROW_W * K, ARROW_H * K), Image.LANCZOS), np.float32) / 255
        frames.append((x, y, hd[..., :3], np.clip(hd[..., 3] * amed / max(heads['amed'], 1e-3), 0, 1)))
    # (as deep in colour and as opaque as the game's arrow, the six together: one factor for all of them, so each frame's
    # shading and the animation stay as they are. Matched by the solid texels' opacity alone it was faint and pale, a
    # third less ink than the game's frames and lighter (measured over the six))
    cells = [a[y:y + ARROW_H, x:x + ARROW_W] for x, y in ARROW_PLAY]
    g_ink = sum(float(c[..., 3].sum()) for c in cells) * K * K
    g_rgb = sum((c[..., :3] * c[..., 3:]).sum((0, 1)) for c in cells) / max(sum(float(c[..., 3].sum()) for c in cells), 1e-6)
    ka = 1.0
    for _ in range(8):                                                   # (the opacity's factor: clipped at 1, so found by steps)
        got = sum(float(np.clip(A * ka, 0, 1).sum()) for _, _, _, A in frames); ka *= g_ink / max(got, 1e-6)
    h_rgb = sum((rgb * A[..., None]).sum((0, 1)) for _, _, rgb, A in frames) / max(sum(float(A.sum()) for *_, A in frames), 1e-6)
    kc = g_rgb / np.maximum(h_rgb, 1e-3)                                  # (the colour's, each channel)
    for x, y, rgb, A in frames:
        # (its thin outline as it was: the deepening fades in over the outer half texel, so the edge stays faint)
        sil = A > 0.05; inner = sil.copy(); w = np.zeros(A.shape, np.float32); n = max(1, int(round(0.5 * K)))
        for step in range(n):
            inner = inner & np.roll(inner, 1, 0) & np.roll(inner, -1, 0) & np.roll(inner, 1, 1) & np.roll(inner, -1, 1)
            w[sil & ~inner & (w == 0)] = step / n
        w[inner] = 1.0
        sh.clear(x - 1, y - 1, x + ARROW_W + 1, y + ARROW_H + 1)
        sh.a[y * K:(y + ARROW_H) * K, x * K:(x + ARROW_W) * K] = np.dstack([np.clip(rgb * (1 + (kc - 1) * w[..., None]), 0, 1),
                                                                            np.clip(A * (1 + (ka - 1) * w), 0, 1)])
    print('  the Wide Scan arrow: opacity x%.2f, colour x%s' % (ka, np.round(kc, 2)))
    return ["the Wide Scan arrow's six frames, as the cursor's head, in the game's play order"]

def maparrow_player(p, sh):
    """the player's map point, a picture of its own (the sheet's size, the point in the bottom left cell, where the game
    draws it from; the rest clear): cut as the menu cursor's head is (arrow_gem), its light the game's, opaque, its colour
    the one the game's red tint turns into the player ball's red (the game's is a third opaque, paler than its ball)"""
    a = p.astype(np.float32) / 255
    sh.a[:] = 0
    sh.put(arrow_gem(a, 1, 41, sh.S, player_red(ref)), 0, 40)
    return ["the player's map point, opaque in the ball's red"]

def slant(p, sh):
    """the character creator's slanted line (32x32, "slant": from the name's box down to the guide's name): its rows
    0-29 a line down at 45 degrees, three texels across (dark, light, dark), its rows 30-31 a level piece (light over
    dark) the game leaves out (its quad stops at row 30: enlarged smoothly, that piece showed as a pale edge below).
    Drawn again: the line anti-aliased, its light core and dark edges the game's colours, cut square at rows 0 and
    30; the level piece the game's, hard edged, apart from it"""
    a = p.astype(np.float32) / 255
    dark = mean_rgb(p, 0, 0, 1, 1)                                  # (row 0: dark, light, dark from its left)
    light = mean_rgb(p, 1, 0, 2, 1)
    S = sh.S
    X, Y = grid(S, 0, 0, 32, 30)
    d = np.abs(X - Y - 1.0) / np.sqrt(2)                            # (from the line through the light texels' centres)
    half, core = 1.5 / np.sqrt(2), 0.5 / np.sqrt(2)                # (three texels across, one of them light)
    aa = 1.0 / S * 1.5
    outer = np.clip((half - d) / aa + 0.5, 0, 1); inner = np.clip((core - d) / aa + 0.5, 0, 1)
    line = layers((outer, dark), (inner, light))
    sh.clear(0, 0, 32, 32)
    sh.put(line, 0, 0)
    sh.a[30 * sh.K:31 * sh.K] = np.concatenate([np.broadcast_to(light, (sh.K, 32 * sh.K, 3)), np.ones((sh.K, 32 * sh.K, 1))], -1)
    sh.a[31 * sh.K:32 * sh.K] = np.concatenate([np.broadcast_to(dark, (sh.K, 32 * sh.K, 3)), np.ones((sh.K, 32 * sh.K, 1))], -1)
    return ["the character creator's slanted line"]

KINDS = {'bracket': (bracket, 8), 'icons': (icons, 4), 'parts': (parts, 8), 'netarrow': (netarrow, 8), 'bars': (bars, 8),
         'compassring': (compassring_sharp, 8), 'compassring_drawn': (compassring, 8), 'compassdot': (compassdot, 8), 'itemslot': (itemslot, 8), 'markblue': (markblue, 8), 'scroll': (scroll, 8), 'bars_track': (bars_track, 8), 'scroll_track': (scroll_track, 8),
         'bars_track_grey': (lambda p, sh: bars_track(p, sh, True), 8), 'scroll_track_grey': (lambda p, sh: scroll_track(p, sh, True), 8), 'markers': (markers, 8), 'maparrow': (maparrow, 8), 'maparrow_player': (maparrow_player, 8),
         'slant': (slant, 8)}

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
