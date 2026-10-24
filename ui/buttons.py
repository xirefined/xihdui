"""The menu buttons in HD, built from the game's own texture (menu buttonto: 64x64, four strips of pill pieces).

Each piece is measured from the game's texels and drawn again at K times, from a model fitted to them:
  shape    a capsule (straight top and bottom, round ends of radius half its height) and the same capsule one texel
           down and right (the game's drop shadow), with exact anti-aliased edges. An end that runs off the texture
           stays open (the game joins pieces there). Height, radius and the ends' centres come from the texels.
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
DEG = 4                                    # the end surfaces' polynomial degree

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

def light(u, v):
    """the lighting's terms, as a function of the surface's direction: the pill is a cylinder with hemispherical
    ends, so at (u, v) (across an end, and down, each -1..1) the surface faces (u, v, sqrt(1 - u^2 - v^2)); on the
    straight stretch u = 0. One smooth function of the direction for body and ends: they meet without a seam."""
    nz = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
    return np.stack([u ** i * v ** j * nz ** k for i in range(DEG) for j in range(DEG) for k in range(2) if i + j + k <= DEG], -1)

if __name__ == '__main__':
    p, kind = load(sys.argv[1])
    H, W = p.shape[:2]
    a = (p[..., 3] > 127)
    L = p[..., :3].astype(np.float32).mean(-1) / 255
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
                if straight: rows[k].append(L[y, x])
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
                samples.append((u, v, L[y, x]))
    sm = np.array(samples, np.float64)
    cg, *_ = np.linalg.lstsq(light(sm[:, 0], sm[:, 1]), sm[:, 2], rcond=None)
    g = lambda u, v: light(u, v) @ cg
    S = float(np.mean(shadow))
    # 3. draw at K times
    yy, xx = np.mgrid[0:H * K, 0:W * K]
    X, Y = (xx + 0.5) / K, (yy + 0.5) / K
    A = np.zeros((H * K, W * K), np.float32); Lhd = np.zeros_like(A)
    for pc in pieces:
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
        f = g(u, v) / np.maximum(g(np.zeros_like(v), v), 1e-3)
        body = np.clip(shade * f, 0, 1)
        cov = np.maximum(c0, c1)
        lum = np.where(c0 > 0, body * c0 + S * (1 - c0) * (c1 > 0), S)   # the capsule over its shadow
        lum = np.where(c0 > 0, (body * c0 + S * c1 * (1 - c0)) / np.maximum(cov, 1e-6), S)
        A = np.where(inb, np.maximum(A, cov), A)
        Lhd = np.where(inb & (cov > 0), lum, Lhd)
    out = np.dstack([Lhd * 255] * 3 + [A * 255]).round().clip(0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save(sys.argv[2])
    a_back = A.reshape(H, K, W, K).mean(axis=(1, 3))
    L_back = (Lhd * A).reshape(H, K, W, K).sum(axis=(1, 3)) / np.maximum(A.reshape(H, K, W, K).sum(axis=(1, 3)), 1e-6)
    print(f'{len(pieces)} pieces; shape agrees on {((a_back > 0.5) == a).mean() * 100:.1f}% of texels; shade off by '
          f'{np.abs(L_back - L)[a].mean() * 255:.1f} levels on average (the game\'s own dither is about {np.abs(L - np.round(L * 8) / 8)[a].mean() * 255:.0f})')
    for pc in pieces:
        print('  rows %d..%d cols %d..%d: radius %.1f, left %s, right %s' % (pc['box'][0], pc['box'][2] - 1, pc['box'][1], pc['box'][3] - 1, pc['rad'],
              'open' if pc['xl'] is None else '%.1f' % pc['xl'], 'open' if pc['xr'] is None else '%.1f' % pc['xr']))
    if len(sys.argv) > 3:
        tint = np.array([0.55, 0.6, 1.0]); bg = np.array([0.12, 0.12, 0.25])
        def comp(Lx, Ax): return (Lx[..., None] * tint * 1.6).clip(0, 1) * Ax[..., None] + bg * (1 - Ax[..., None])
        af = a.astype(np.float32)
        gb = np.asarray(Image.fromarray((np.dstack([L * af, af]) * 255).astype(np.uint8), 'LA').resize((W * K, H * K), Image.BILINEAR), np.float32) / 255
        ga = gb[..., 1]; gl = gb[..., 0] / np.maximum(ga, 1e-3)
        prev = np.concatenate([comp(gl, ga), np.zeros((8, W * K, 3)), comp(Lhd, A)], 0)
        Image.fromarray((prev * 255).astype(np.uint8)).resize((W * K * 3, (H * 2 * K + 8) * 3), Image.NEAREST).save(sys.argv[3])
