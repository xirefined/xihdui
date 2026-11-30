"""The menu buttons in HD, classic style (the game's own shading, measured and blended), built from the game's own texture (menu buttonto: 64x64, four strips of pill pieces).

Each piece is measured from the game's texels and drawn again at K times, from a model fitted to them:
  shape    a capsule (straight top and bottom, round ends of radius half its height) and the same capsule one texel
           down and right (the game's drop shadow), with exact anti-aliased edges. An end that runs off the texture
           stays open (the game joins pieces there). Height, radius and the ends' centres come from the texels.
  ball     the round piece (the chat log's - and +, the software keyboard's keys, the title screen's config buttons)
           is a ball of its own, lit from the upper left, which the pills' lighting can't follow: drawn as a lit sphere,
           fitted to its own texels alone (see "the round piece" below)
  shading  the vertical gradient: the mean shade of each row over every straight stretch of every piece (the
           texture's compression dithers it; averaged, the dither goes), joined smoothly; the round ends: a smooth
           surface (a polynomial in the position within the end) fitted to all the left ends' texels, and one to the
           right ends', as a factor on the gradient (the highlight on the left, the darker right); the shadow: its
           mean shade.
The game tints the texture per state (blue, orange, grey); the tint is applied when drawn, as before.
Checked by reducing the result back to the game's size and comparing with its texels (printed).
usage: buttons.py <buttons.tex> <out.png> [preview.png]"""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

K = 4
BLEND = 1.4                                # rows: how much the vertical gradient is blended
END_SOFT = 0.6                             # the ends' lighting kept (1 = the game's contrast)
DEG = 3                                    # the lighting's polynomial degree (low: smooth, not the game's steps)

def components(m):
    seen = np.zeros(m.shape, bool); out = []
    for y, x in zip(*np.nonzero(m)):
        if seen[y, x]: continue
        st = [(y, x)]; seen[y, x] = True; t, l, b, r = y, x, y, x
        while st:
            cy, cx = st.pop(); t, l, b, r = min(t, cy), min(l, cx), max(b, cy), max(r, cx)
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < m.shape[0] and 0 <= nx < m.shape[1] and m[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; st.append((ny, nx))
        out.append((t, l, b + 1, r + 1))
    return out

def capsule_sdf(X, Y, xl, xr, yc, rad):
    """signed distance (texels, negative inside) to a horizontal capsule; an end given as None is open"""
    cx = np.clip(X, -1e9 if xl is None else xl, 1e9 if xr is None else xr)
    return np.hypot(X - cx, Y - yc) - rad

def pchip(xs, ys, x):
    """monotone cubic through (xs, ys) (Fritsch-Carlson): smooth, and never overshoots between the points"""
    xs, ys = np.asarray(xs, np.float64), np.asarray(ys, np.float64)
    h = np.diff(xs); d = np.diff(ys) / h
    m = np.zeros_like(ys)
    for i in range(1, len(ys) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(np.asarray(x, np.float64), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
    t = (x - xs[i]) / h[i]
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]

def light(u, v):
    """the lighting's terms, as a function of the surface's direction: the pill is a cylinder with hemispherical
    ends, so at (u, v) (across an end, and down, each -1..1) the surface faces (u, v, sqrt(1 - u^2 - v^2)); on the
    straight stretch u = 0. One smooth function of the direction for body and ends: they meet without a seam."""
    nz = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
    # no term linear in u: the lighting then changes slope nowhere where an end begins (u = 0), so no line there;
    # u^3 still lets the left end differ from the right
    # down the pill (v) up to degree 6: the game's bright band in the upper third is narrow; across the ends less
    return np.stack([u ** i * v ** j * nz ** k for i in (0, 2, 3) for j in range(7) for k in range(2) if (i == 0 or j + k <= DEG)], -1)

if __name__ == '__main__':
    # --title <pill.tex> <out.png>: the title screen's buttons too (one capsule on its own texture, its top half;
    # the game draws it in three pieces, stretching the middle, and its drop shadow itself, the same texture in
    # black), drawn with the menu buttons' lighting at its size and brightness, so the two match
    title = None
    if '--title' in sys.argv:
        i = sys.argv.index('--title'); title = sys.argv[i + 1:i + 3]; del sys.argv[i:i + 3]
    p, kind = load(sys.argv[1])
    H, W = p.shape[:2]
    a = (p[..., 3] > 127)
    RGB = p[..., :3].astype(np.float32) / 255           # the texture is a cool grey whose hue shifts down the pill
    L = RGB.mean(-1)
    pieces = []
    for (t, l, b, r) in components(a):
        if b - t < 6: continue
        top, bot = t, b - 2                    # capsule rows top..bot; the last row is the shadow's
        rad = (bot + 1 - top) / 2              # in texels, edges on texel boundaries
        yc = top + rad
        left_open = a[top, 0] and l == 0        # the top row runs to the edge: the piece goes on past it
        right_open = a[top, W - 1] and r == W
        xl = None if left_open else l + rad
        xr = None if right_open else (r - 1) - rad   # the last column is the shadow's
        pieces.append(dict(box=(t, l, b, r), top=top, bot=bot, rad=rad, yc=yc, xl=xl, xr=xr))
    rad = pieces[0]['rad']
    yy, xx = np.mgrid[0:H, 0:W]
    Xc, Yc = xx + 0.5, yy + 0.5               # texel centres
    # 1. the vertical gradient: each capsule row's mean over the straight stretches
    rows = [[] for _ in range(int(round(2 * rad)))]
    rowsc = [[] for _ in range(int(round(2 * rad)))]
    shadow = []
    cap_l, cap_r = [], []                      # (u, v, ratio) samples of the ends
    for pc in pieces:
        t, l, b, r = pc['box']
        for y in range(t, b):
            for x in range(l, r):
                if not a[y, x]: continue
                inside = capsule_sdf(np.float32(Xc[y, x]), np.float32(Yc[y, x]), pc['xl'], pc['xr'], pc['yc'], pc['rad']) < 0
                if not inside: shadow.append(L[y, x]); continue
                k = y - pc['top']
                straight = (pc['xl'] is None or x + 0.5 > pc['xl']) and (pc['xr'] is None or x + 0.5 < pc['xr'])
                if straight: rows[k].append(L[y, x]); rowsc[k].append(RGB[y, x])
    P = np.array([np.mean(v) for v in rows], np.float32)
    def prof(vrow):                            # vrow: position down the capsule in texels (0..2rad), smooth
        im = Image.fromarray(P[None, :], 'F').resize((len(P) * 16, 1), Image.BICUBIC)
        pp = np.asarray(im, np.float32)[0]
        idx = np.clip(vrow * 16 - 0.5, 0, len(pp) - 1)
        return np.interp(idx, np.arange(len(pp)), pp)
    # 2. the lighting over the surface's direction, fitted to every capsule texel (body and ends)
    samples = []
    for pc in pieces:
        t, l, b, r = pc['box']
        for y in range(t, b):
            for x in range(l, r):
                if not a[y, x]: continue
                X0, Y0 = Xc[y, x], Yc[y, x]
                if capsule_sdf(np.float32(X0), np.float32(Y0), pc['xl'], pc['xr'], pc['yc'], pc['rad']) >= 0: continue
                v = (Y0 - pc['yc']) / pc['rad']
                u = 0.0
                if pc['xl'] is not None and X0 < pc['xl']: u = (X0 - pc['xl']) / pc['rad']
                if pc['xr'] is not None and X0 > pc['xr']: u = (X0 - pc['xr']) / pc['rad']
                samples.append((u, v, *RGB[y, x]))
    sm = np.array(samples, np.float64)
    # one lighting per colour channel (the same smooth terms), so the hue follows the game's too
    cgs = [np.linalg.lstsq(light(sm[:, 0], sm[:, 1]), sm[:, 2 + c], rcond=None)[0] for c in range(3)]
    g = lambda u, v: np.stack([light(u, v) @ cg for cg in cgs], -1)
    # the rows' colours at their centres: the curve the body follows
    PCr = np.array([np.mean(c, 0) for c in rowsc], np.float64)
    # The bright band in the upper part reads as a pill on a pill: blended into the rest of the gradient by
    # smoothing the rows' curve (a Gaussian over rows; the top and bottom rows, the rim, are kept)
    sgr = BLEND
    idx = np.arange(len(PCr)); kk = np.exp(-0.5 * ((idx[:, None] - idx[None, :]) / sgr) ** 2); kk /= kk.sum(1, keepdims=True)
    PC = kk @ PCr
    PC[0], PC[-1] = PCr[0], PCr[-1]
    PX = np.arange(len(PC)) + 0.5
    shadowc = []
    for pc in pieces:
        t, l, b, r = pc['box']
        for y in range(t, b):
            for x in range(l, r):
                if a[y, x] and capsule_sdf(np.float32(Xc[y, x]), np.float32(Yc[y, x]), pc['xl'], pc['xr'], pc['yc'], pc['rad']) >= 0: shadowc.append(RGB[y, x])
    S = np.mean(shadowc, 0).astype(np.float32)
    # the round piece: a lit sphere. Its colour is a smooth function of the surface's normal n = (across, down, toward
    # the eye): ambient, a hemisphere term (lighter facing up), a side term (lighter facing left), diffuse light
    # (Lambert, sharpened by a power), a highlight (Blinn) and the edge's darkening (in 1 - nz), per colour; the light's
    # direction and the two powers are searched, the rest is a least-squares fit to the piece's own texels. Read no
    # further out than the outermost texel's centre (past it the fit is a guess)
    def ball_normal(X0, Y0, pc, rmax=None):
        nx, ny = (X0 - pc['xl']) / pc['rad'], (Y0 - pc['yc']) / pc['rad']
        if rmax is not None:
            rr = np.hypot(nx, ny); sc = np.minimum(rr, rmax) / np.maximum(rr, 1e-6); nx, ny = nx * sc, ny * sc
        return nx, ny, np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    def ball_terms(nx, ny, nz, Ld, dk, pw):
        nd = np.clip(nx * Ld[0] + ny * Ld[1] + nz * Ld[2], 0, None) ** dk
        H = np.array([Ld[0], Ld[1], Ld[2] + 1]); H /= np.linalg.norm(H)
        sp = np.clip(nx * H[0] + ny * H[1] + nz * H[2], 0, None) ** pw
        return np.stack([np.ones_like(nx), -ny, -nx, nd, sp, 1 - nz, (1 - nz) ** 2], -1)
    ball = {}
    for pi, pc in enumerate(pieces):
        if pc['xl'] is None or pc['xl'] != pc['xr']: continue
        t, l, b, r = pc['box']; smp = []
        for y in range(t, b):
            for x in range(l, r):
                if a[y, x] and capsule_sdf(np.float32(Xc[y, x]), np.float32(Yc[y, x]), pc['xl'], pc['xr'], pc['yc'], pc['rad']) < 0:
                    smp.append((*ball_normal(Xc[y, x], Yc[y, x], pc), *RGB[y, x]))
        smp = np.array(smp, np.float64); best = None
        for lx in np.linspace(-0.9, 0.9, 19):
            for ly in np.linspace(-0.9, 0.9, 19):
                if lx * lx + ly * ly > 0.95: continue
                Ld = np.array([lx, ly, np.sqrt(1 - lx * lx - ly * ly)])
                for dk in (1, 1.5, 2, 3):
                    for pw in (2, 4, 8, 16, 32, 64):
                        M = ball_terms(smp[:, 0], smp[:, 1], smp[:, 2], Ld, dk, pw)
                        c_ = np.linalg.lstsq(M, smp[:, 3:], rcond=None)[0]
                        e = np.abs(M @ c_ - smp[:, 3:]).mean()
                        if best is None or e < best[0]: best = (e, Ld, dk, pw, c_)
        e, Ld, dk, pw, c_ = best
        ball[pi] = (Ld, dk, pw, c_, np.hypot(smp[:, 0], smp[:, 1]).max())
        print('round piece: a sphere lit from (%.2f, %.2f, %.2f), diffuse power %.1f, highlight power %d, off by %.1f levels' % (*Ld, dk, pw, e * 255))
    # 3. draw at K times
    yy, xx = np.mgrid[0:H * K, 0:W * K]
    X, Y = (xx + 0.5) / K, (yy + 0.5) / K
    A = np.zeros((H * K, W * K), np.float32); Lhd = np.zeros((H * K, W * K, 3), np.float32)
    for pi, pc in enumerate(pieces):
        t, l, b, r = pc['box']
        inb = (Y >= t) & (Y < b) & (X >= l) & (X < r)
        d0 = capsule_sdf(X, Y, pc['xl'], pc['xr'], pc['yc'], pc['rad'])
        d1 = capsule_sdf(X - 1, Y - 1, pc['xl'], pc['xr'], pc['yc'], pc['rad'])
        c0, c1 = np.clip(0.5 - d0 * K, 0, 1), np.clip(0.5 - d1 * K, 0, 1)
        v = np.clip((Y - pc['yc']) / pc['rad'], -1, 1)
        shade = prof(np.clip(Y - pc['top'], 0, 2 * pc['rad']))
        f = np.ones_like(shade)
        u = np.zeros_like(v)                   # across the ends: the lighting relative to the body's at that height
        if pc['xl'] is not None: u = np.where(X < pc['xl'], np.clip((X - pc['xl']) / pc['rad'], -1, 0), u)
        if pc['xr'] is not None: u = np.where(X > pc['xr'], np.clip((X - pc['xr']) / pc['rad'], 0, 1), u)
        # one smooth lighting over the whole pill (body: u = 0), so no bands and no line where an end begins;
        # u eased in over the body's first half radius, so the ends' shading rounds into it
        # the vertical gradient: the game's own rows, through a monotone curve (smooth, no overshoot: no crease),
        # the ends: the smooth lighting's change from the body's at that height
        vr = np.clip(Y - pc['top'], 0, 2 * pc['rad'])
        prof3 = np.stack([pchip(PX, PC[:, c], vr) for c in range(3)], -1)
        g0 = g(np.zeros_like(v), v)
        ratio = g(u, v) / np.maximum(g0, 1e-3)
        body = np.clip(prof3 * np.maximum(ratio, 0.05) ** END_SOFT, 0, 1)       # the ends' highlight and shade, gentler
        if pi in ball:                                                           # the round piece: its own lit sphere
            Ld, dk, pw, c_, rmax = ball[pi]
            body = np.clip(ball_terms(*ball_normal(X, Y, pc, rmax), Ld, dk, pw) @ c_, 0, 1)
        cov = np.maximum(c0, c1)
        C0, C1, CV = c0[..., None], c1[..., None], cov[..., None]
        lum = np.where(C0 > 0, (body * C0 + S * C1 * (1 - C0)) / np.maximum(CV, 1e-6), S)   # the capsule over its shadow
        A = np.where(inb, np.maximum(A, cov), A)
        Lhd = np.where((inb & (cov > 0))[..., None], lum, Lhd)
    out = np.dstack([Lhd * 255, A[..., None] * 255]).round().clip(0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save(sys.argv[2])
    if title:
        tp, _ = load(title[0])
        TH, TW = tp.shape[:2]
        ta = tp[..., 3] > 127
        ys_, xs_ = np.nonzero(ta)
        ttop, tbot, tl, tr = ys_.min(), ys_.max(), xs_.min(), xs_.max()
        trad = (tbot + 1 - ttop) / 2; tyc = ttop + trad
        txl, txr = tl + trad, tr + 1 - trad
        TK = 4
        yy, xx = np.mgrid[0:TH * TK, 0:TW * TK]
        X, Y = (xx + 0.5) / TK, (yy + 0.5) / TK
        d = capsule_sdf(X, Y, txl, txr, tyc, trad)
        cov = np.clip(0.5 - d * TK, 0, 1)
        v = np.clip((Y - tyc) / trad, -1, 1)
        u = np.where(X < txl, np.clip((X - txl) / trad, -1, 0), np.where(X > txr, np.clip((X - txr) / trad, 0, 1), 0))
        vr = np.clip((Y - ttop) / trad, 0, 2) * rad           # down the pill, in the menu buttons' texels
        prof3 = np.stack([pchip(PX, PC[:, c], vr) for c in range(3)], -1)
        ratio = g(u, v) / np.maximum(g(np.zeros_like(v), v), 1e-3)
        # the menu buttons' own colours: the game tints both alike (#616180 blue) and adds them over what is
        # behind, so on the same background they look the same (a menu button looks brighter only by its window
        # showing through, and the window's colour is the player's choice: not made up for here)
        body = np.clip(prof3 * np.maximum(ratio, 0.05) ** END_SOFT, 0, 1)
        # its round ends: each a lit sphere fitted to the game's texels of that end, as the round menu button is (the game's
        # left end has a bright ball-like highlight; drawn with the pill's own shading it read as a flat half-disc); its middle
        # the same light on a straight tube (each end's sphere along its join column), the left end's light turning into the
        # right's across it. One shape: no line where an end begins, the middle never darker than the ends meeting it
        tc = tp[..., :3].astype(np.float64) / 255
        tyy, txx = np.mgrid[0:TH, 0:TW] + 0.5
        ends = {}
        for side, cx in (('left', txl), ('right', txr)):
            pcs = {'xl': cx, 'yc': tyc, 'rad': trad}
            m = ta & ((txx < cx) if side == 'left' else (txx > cx)) & (np.hypot(txx - cx, tyy - tyc) < trad - 0.5)
            smp = np.column_stack([*ball_normal(txx[m], tyy[m], pcs), tc[m]])
            best = None
            for lx in np.linspace(-0.9, 0.9, 19):
                for ly in np.linspace(-0.9, 0.9, 19):
                    if lx * lx + ly * ly > 0.95: continue
                    Ld = np.array([lx, ly, np.sqrt(1 - lx * lx - ly * ly)])
                    for dk in (1, 1.5, 2, 3):
                        for pw in (2, 4, 8, 16, 32, 64):
                            M = ball_terms(smp[:, 0], smp[:, 1], smp[:, 2], Ld, dk, pw)
                            c_ = np.linalg.lstsq(M, smp[:, 3:], rcond=None)[0]
                            e = np.abs(M @ c_ - smp[:, 3:]).mean()
                            if best is None or e < best[0]: best = (e, Ld, dk, pw, c_)
            e, Ld, dk, pw, c_ = best
            rmax = np.hypot(smp[:, 0], smp[:, 1]).max()
            print('title pill, %s end: a sphere lit from (%.2f, %.2f, %.2f), diffuse power %.1f, highlight power %d, off by %.1f levels' % (side, *Ld, dk, pw, e * 255))
            lit = lambda XX: np.clip(ball_terms(*ball_normal(XX, Y, pcs, rmax), Ld, dk, pw) @ c_, 0, 1)
            ends[side] = (lit(X), lit(np.full_like(X, cx)))           # (the sphere, and the tube: the sphere along its join)
        # the middle the same all the way across (the two ends' tubes, halfway): the game draws the button in three pieces
        # that stretch different stretches of it (the left end's piece shows the middle's right part, the middle piece its
        # left), so anything changing across the middle shows as a seam where two pieces meet
        body = (ends['left'][1] + ends['right'][1]) * 0.5
        # each end: the tube, and its own sphere's change from its join eased in (it grows smoothly from nothing), so it
        # meets the middle exactly and its edge's darkening starts gently: no line where it begins
        for side, cx in (('left', txl), ('right', txr)):
            t = np.clip(((cx - X) if side == 'left' else (X - cx)) / trad, 0, 1)
            w = np.clip(t / 0.7, 0, 1); w = (w * w * (3 - 2 * w))[..., None]
            out = (X < cx) if side == 'left' else (X > cx)
            body = np.where(out[..., None], body + (ends[side][0] - ends[side][1]) * w, body)
        tout = np.dstack([body * 255, cov[..., None] * 255]).round().clip(0, 255).astype(np.uint8)
        Image.fromarray(tout, 'RGBA').save(title[1])
        print(f'title pill: rows {ttop}..{tbot}, cols {tl}..{tr}, radius {trad:.1f}, x{TK}')
    a_back = A.reshape(H, K, W, K).mean(axis=(1, 3))
    Lm = Lhd.mean(-1)
    L_back = (Lm * A).reshape(H, K, W, K).sum(axis=(1, 3)) / np.maximum(A.reshape(H, K, W, K).sum(axis=(1, 3)), 1e-6)
    print(f'{len(pieces)} pieces; shape agrees on {((a_back > 0.5) == a).mean() * 100:.1f}% of texels; shade off by '
          f'{np.abs(L_back - L)[a].mean() * 255:.1f} levels on average (the game\'s own dither is about {np.abs(L - np.round(L * 8) / 8)[a].mean() * 255:.0f})')
    for pc in pieces:
        print('  rows %d..%d cols %d..%d: radius %.1f, left %s, right %s' % (pc['box'][0], pc['box'][2] - 1, pc['box'][1], pc['box'][3] - 1, pc['rad'],
              'open' if pc['xl'] is None else '%.1f' % pc['xl'], 'open' if pc['xr'] is None else '%.1f' % pc['xr']))
    if len(sys.argv) > 3:
        tint = np.array([0.55, 0.6, 1.0]); bg = np.array([0.12, 0.12, 0.25])
        def comp(Lx, Ax):
            Lx = Lx if Lx.ndim == 3 else Lx[..., None]
            return (Lx * tint * 1.6).clip(0, 1) * Ax[..., None] + bg * (1 - Ax[..., None])
        af = a.astype(np.float32)
        gb = np.asarray(Image.fromarray((np.dstack([RGB * af[..., None], af]) * 255).astype(np.uint8), 'RGBA').resize((W * K, H * K), Image.BILINEAR), np.float32) / 255
        ga = gb[..., 3]; gl = gb[..., :3] / np.maximum(ga, 1e-3)[..., None]
        prev = np.concatenate([comp(gl, ga), np.zeros((8, W * K, 3)), comp(Lhd, A)], 0)
        Image.fromarray((prev * 255).astype(np.uint8)).resize((W * K * 3, (H * 2 * K + 8) * 3), Image.NEAREST).save(sys.argv[3])
