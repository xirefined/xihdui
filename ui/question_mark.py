"""The new adventurer's question mark (the nameplate icon sheet's texels 224-256, 0-32), drawn anew: Times New Roman's "?"
(it is what the game's is: of the fonts tried, by far the nearest), white with a red outline of one width, its dot round
and in front, its ring as wide as the outline. The picture used is rendered in Blender from this shape
(ui\\art\\question_cg.png: ui\\blender_question.py). Two more: question_drawn.png, lit by code as a computer rendering of the early
2000s (used without it), and question_flat.png (and .svg), flat with the game's gradients (used without both). All are kept in the
repository: this is run again only to change them.
usage: question_mark.py <ui\\art folder> [times.ttf]"""
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw

# where it lies on the 32-texel icon: the glyph's width, height, left, top; the outline; the dot's middle and white
# radius; where the white's tail ends. Fitted to the game's, the dot kept round and the outline even.
W, H, X, Y, OUTLINE, DOT_X, DOT_Y, DOT, TAIL = 14.773, 27.914, 8.012, 2.179, 2.059, 15.032, 27.4, 2.098, 22.45
# gradients: from, to (texels), the colours along them, read from the game's
RED = (8, 3), (18.5, 20), [(0, (250, 4, 3)), (.45, (236, 4, 3)), (.8, (184, 3, 3)), (1, (168, 3, 3))]
WHITE = (16, 6.9), (17.9, 12.3), [(0, (252, 253, 251)), (.12, (250, 251, 249)), (.65, (212, 212, 208)), (1, (198, 199, 197))]
DOT_RED = (DOT_X - 3.4, DOT_Y - 3.2), (DOT_X + 3.6, DOT_Y + 3.6), [(0, (255, 10, 9)), (.4, (236, 6, 5)), (.75, (170, 4, 4)), (1, (112, 8, 8))]
DOT_WHITE = (DOT_X - 1, DOT_Y - 2.2), (DOT_X + 1, DOT_Y + 2.2), [(0, (250, 250, 246)), (.6, (246, 240, 234)), (1, (230, 208, 205))]
# the CG picture's light: its direction (degrees: 180 left, 270 above), the relief of the red and the white, the red's
# dark, middle and bright, the share of the flat picture's gradients, the white's dark, the dark edge, the dot's shadow
CG = dict(az=232., el=50., red=1.12, white=.62, over=.75, rd=128., rm=226., rh=248., lo=.127, hi=1., grad=.32, wd=176., wl=.244,
          wgrad=.32, rim=.26, crease=.06, shadow=.32, gloss=.42)
N, ORG, SPAN = 1024, -1.0, 34.0                         # (the pictures' working size; the icon, and a texel round it)
K = N / SPAN

def glyph(fn, ch):
    """a TrueType glyph's contours: moves, lines and cubics, in font units"""
    b = open(fn, 'rb').read(); n = struct.unpack_from('>H', b, 4)[0]; t = {}
    for i in range(n):
        tag, _, o, l = struct.unpack_from('>4sIII', b, 12 + 16 * i); t[tag.decode()] = o
    o = t['cmap']; gid = None
    for i in range(struct.unpack_from('>H', b, o + 2)[0]):
        q = o + struct.unpack_from('>HHI', b, o + 4 + 8 * i)[2]
        if struct.unpack_from('>H', b, q)[0] != 4: continue
        sc = struct.unpack_from('>H', b, q + 6)[0] // 2
        for g in range(sc):
            end = struct.unpack_from('>H', b, q + 14 + 2 * g)[0]; st = struct.unpack_from('>H', b, q + 16 + 2 * sc + 2 * g)[0]
            if st <= ch <= end:
                dl = struct.unpack_from('>h', b, q + 16 + 4 * sc + 2 * g)[0]; ra = q + 16 + 6 * sc + 2 * g; ro = struct.unpack_from('>H', b, ra)[0]
                gid = (ch + dl) & 0xffff if ro == 0 else (struct.unpack_from('>H', b, ra + ro + 2 * (ch - st))[0] + dl) & 0xffff
                break
        if gid: break
    long_ = struct.unpack_from('>h', b, t['head'] + 50)[0]
    go = t['glyf'] + (struct.unpack_from('>I', b, t['loca'] + 4 * gid)[0] if long_ else 2 * struct.unpack_from('>H', b, t['loca'] + 2 * gid)[0])
    nc = struct.unpack_from('>h', b, go)[0]; ends = struct.unpack_from('>%dH' % nc, b, go + 10)
    p = go + 10 + 2 * nc; p += 2 + struct.unpack_from('>H', b, p)[0]; fl = []
    while len(fl) < ends[-1] + 1:
        f = b[p]; p += 1; fl.append(f)
        if f & 8: r = b[p]; p += 1; fl += [f] * r
    xy = []
    for sh, same in ((2, 16), (4, 32)):
        v, c = 0, []
        for f in fl:
            if f & sh: v += b[p] if f & same else -b[p]; p += 1
            elif not f & same: v += struct.unpack_from('>h', b, p)[0]; p += 2
            c.append(v)
        xy.append(c)
    pts = [(x, y, f & 1) for x, y, f in zip(*xy, fl)]; out, a = [], 0
    for e in ends:
        c = pts[a:e + 1]; a = e + 1; ex = []
        for m, q in enumerate(c):                          # (between two control points, the point in their middle)
            r = c[(m + 1) % len(c)]; ex.append(q)
            if not q[2] and not r[2]: ex.append(((q[0] + r[0]) / 2, (q[1] + r[1]) / 2, 1))
        m = next(m for m, q in enumerate(ex) if q[2]); ex = ex[m:] + ex[:m] + [ex[m]]
        s, k, cur = [('M', [ex[0][:2]])], 1, ex[0]
        while k < len(ex):
            if ex[k][2]: s.append(('L', [ex[k][:2]])); cur = ex[k]; k += 1
            else:
                q, r = ex[k], ex[k + 1]
                s.append(('C', [tuple(cur[z] + 2 / 3 * (q[z] - cur[z]) for z in (0, 1)), tuple(r[z] + 2 / 3 * (q[z] - r[z]) for z in (0, 1)), r[:2]])); cur = r; k += 2
        out.append(s)
    return out

def placed(subs):
    """font units to the icon's texels"""
    p = np.array([q for s in subs for _, a in s for q in a], float); lo, hi = p.min(0), p.max(0)
    return lambda q: (X + (q[0] - lo[0]) / (hi[0] - lo[0]) * W, Y + (hi[1] - q[1]) / (hi[1] - lo[1]) * H)

def outline(s, T):
    """a contour as close points along it, evenly spaced"""
    out, c = [], None
    for k, a in s:
        q = [np.array(T(p)) for p in a]; t = np.linspace(0, 1, 61)[1:, None]
        if k == 'M': c = q[0]; out.append(c[None]); continue
        out.append(c + (q[0] - c) * t if k == 'L' else (1 - t) ** 3 * c + 3 * (1 - t) ** 2 * t * q[0] + 3 * (1 - t) * t * t * q[1] + t ** 3 * q[2])
        c = q[-1]
    p = np.concatenate(out); p = np.concatenate([p, p[:1]]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    u = np.arange(0, L[-1], .012)
    return np.stack([np.interp(u, L, p[:, 0]), np.interp(u, L, p[:, 1])], 1)

yy, xx = np.mgrid[0:N, 0:N]; GX, GY = ORG + (xx + .5) / K, ORG + (yy + .5) / K
def signed(p):
    """the distance to a closed line of points, negative inside (texels)"""
    best = np.full((N, N), 1e9, np.float32)
    for a in p: np.minimum(best, (GX - a[0]) ** 2 + (GY - a[1]) ** 2, out=best)
    m = Image.new('L', (N * 4, N * 4), 0); ImageDraw.Draw(m).polygon([tuple(v) for v in (p - ORG) * K * 4 - .5], fill=255)
    d = np.sqrt(best); return np.where(np.asarray(m.resize((N, N), Image.BOX)) > 127, -d, d)
def cover(s): return np.clip(.5 - s * K, 0, 1)
def blur(a, s):
    r = int(3 * s) + 1; g = np.exp(-(np.arange(-r, r + 1) / s) ** 2 / 2); g /= g.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda c: np.convolve(c, g, 'valid'), ax, np.pad(a, [(r, r) if x == ax else (0, 0) for x in (0, 1)], 'edge'))
    return a
def puffed(inside):
    """a rounded form over a flat shape: the root of the height whose curvature is the same everywhere in it"""
    its, u = (400, 200, 120, 80, 120), None
    for lev in range(4, -1, -1):
        f = 2 ** lev; m = inside.reshape(N // f, f, N // f, f).mean((1, 3)) > .5
        u = np.zeros(m.shape) if u is None else np.repeat(np.repeat(u, 2, 0), 2, 1)
        for _ in range(its[4 - lev]):
            s = np.zeros_like(u); s[1:-1, 1:-1] = u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]; u = np.where(m, (s + (f / K) ** 2) / 4, 0)
    return np.sqrt(2 * np.maximum(u, 0))
def ramp(t, st): return np.stack([np.interp(t, [a for a, _ in st], [c[j] for _, c in st]) for j in range(3)], -1)
def linear(g):
    (a, b, st) = g; d = (b[0] - a[0], b[1] - a[1])
    return ramp(((GX - a[0]) * d[0] + (GY - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2), st)
def over(dst, da, c, a):
    na = a + da * (1 - a); return (c * a[..., None] + dst * (da * (1 - a))[..., None]) / np.maximum(na, 1e-6)[..., None], na
def normals(h):
    gy, gx = np.gradient(h * K); n = 1 / np.sqrt(gx * gx + gy * gy + 1); return np.stack([-gx * n, -gy * n, n], -1)

class Shape:
    """the four parts, as distances: the red and the white of the top, the red and the white of the dot"""
    def __init__(self, font):
        subs = glyph(font, 63); self.T = placed(subs)
        subs.sort(key=lambda s: -max(self.T(p)[1] for _, a in s for p in a)); self.hook = subs[1]   # (the dot is the lowest: ours is a circle)
        p = outline(self.hook, self.T); d = signed(p)
        end = p[abs(p[:, 1] - TAIL) < .02]; self.ex, self.er = (end[:, 0].max() + end[:, 0].min()) / 2, (end[:, 0].max() - end[:, 0].min()) / 2
        self.red = d - OUTLINE
        self.white = np.minimum(np.maximum(d, GY - TAIL), np.hypot(GX - self.ex, GY - TAIL) - self.er)
        self.dot_red = np.hypot(GX - DOT_X, GY - DOT_Y) - DOT - OUTLINE; self.dot_white = self.dot_red + OUTLINE
        m = Image.new('L', (N * 8, N * 8), 0); dr = ImageDraw.Draw(m); dr.polygon([tuple(v) for v in (p - ORG) * K * 8 - .5], fill=255)
        dr.rectangle((0, (TAIL - ORG) * K * 8, N * 8, N * 8), fill=0); cx, cy, r = (self.ex - ORG) * K * 8, (TAIL - ORG) * K * 8, self.er * K * 8
        dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255); self.white_cover = np.asarray(m.resize((N, N), Image.BOX), float) / 255
    def parts(self):
        return ((self.red, self.white, self.white_cover, RED, WHITE), (self.dot_red, self.dot_white, cover(self.dot_white), DOT_RED, DOT_WHITE))

def flat(sh):
    f, fa = np.zeros((N, N, 3)), np.zeros((N, N))
    for red, white, wc, gr, gw in sh.parts():
        f, fa = over(f, fa, linear(gr), cover(red)); f, fa = over(f, fa, linear(gw), wc)
    return f, fa

def cg(sh, p=CG):
    f, fa = np.zeros((N, N, 3)), np.zeros((N, N)); e, a = math.radians(p['el']), math.radians(p['az'])
    L = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); half = (L + [0, 0, 1]) / np.linalg.norm(L + [0, 0, 1])
    s = lambda t: t * t * (3 - 2 * t)
    for i, (red, white, wc, gr, gw) in enumerate(sh.parts()):
        h, hw = blur(puffed(red < 0), 4), blur(puffed(white < 0), 3); n = normals(h * p['red'])
        c = ramp(s(np.clip((n @ L - p['lo']) / (p['hi'] - p['lo']), 0, 1)), [(0, (p['rd'], 2, 2)), (.5, (p['rm'], 4, 3)), (1, (p['rh'], 10, 8))])
        c = c * (1 - p['grad']) + linear(gr) * p['grad']
        c = c + (np.array([255, 128, 116]) - c).clip(0) * (p['gloss'] * np.clip(n @ half, 0, 1) ** 38)[..., None]
        t = s(np.clip((normals(hw * p['white'] + h * p['over']) @ L - p['wl']) / (1 - p['wl']), 0, 1))
        w = ramp(t, [(0, (p['wd'],) * 3), (.55, ((p['wd'] + 255) / 2 + 8,) * 3), (1, (255, 255, 254))]); w = w * (1 - p['wgrad']) + linear(gw) * p['wgrad']
        c = c * (1 - p['crease'] * np.exp(-np.maximum(white, 0) / .14)[..., None]); c = c * (1 - wc[..., None]) + w * wc[..., None]
        c = c * (1 - p['rim'] * np.clip(1 + red / .14, 0, 1)[..., None])
        if i: f = f * (1 - p['shadow'] * blur(cover(red), 5))[..., None]        # (the dot, in front of the top)
        f, fa = over(f, fa, c, cover(red))
    return f, fa

def cell(f, fa, px=512):
    """the 32-texel cell alone, px pixels square"""
    def ch(a): return np.asarray(Image.fromarray(a.astype(np.float32)).transform((px, px), Image.AFFINE, (32 * K / px, 0, -ORG * K, 0, 32 * K / px, -ORG * K), Image.BICUBIC))
    al = ch(fa).clip(0, 1); c = np.stack([ch(f[..., j] * fa) for j in range(3)], -1) / np.maximum(al, 1e-4)[..., None]
    return Image.fromarray(np.dstack([c.clip(0, 255), al * 255]).round().astype(np.uint8), 'RGBA')

def svg(sh):
    path = ' '.join(k + ' '.join('%.3f,%.3f' % sh.T(p) for p in a) for k, a in sh.hook) + ' Z'
    g = lambda n, v: '<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%g" y1="%g" x2="%g" y2="%g">%s</linearGradient>' % (
        (n,) + v[0] + v[1] + (''.join('<stop offset="%g" stop-color="#%02x%02x%02x"/>' % ((o,) + c) for o, c in v[2]),))
    circle = '<circle fill="url(#%s)" cx="%.3f" cy="%.3f" r="%.3f"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="1024" height="1024"><defs><clipPath id="c"><rect width="32" height="%.3f"/></clipPath>' % TAIL
            + g('r', RED) + g('w', WHITE) + g('d', DOT_RED) + g('e', DOT_WHITE) + '</defs>\n'
            '<g id="top"><path fill="url(#r)" stroke="url(#r)" stroke-width="%.3f" stroke-linejoin="round" d="%s"/><path fill="url(#w)" clip-path="url(#c)" d="%s"/>' % (2 * OUTLINE, path, path)
            + circle % ('w', sh.ex, TAIL, sh.er) + '</g>\n<g id="dot">' + circle % ('d', DOT_X, DOT_Y, DOT + OUTLINE) + circle % ('e', DOT_X, DOT_Y, DOT) + '</g></svg>\n')

def icon(art, px, game, names=('question_cg.png', 'question_drawn.png', 'question_flat.png')):
    """the icon px pixels square (rgba uint8), from the pictures in ui/art: the rendered one, else the drawn one, else the flat one (names: the first there is), else None; as
    see-through as the game's cell"""
    for n in names:
        p = os.path.join(art, n)
        if not os.path.exists(p): continue
        a = np.asarray(Image.open(p).convert('RGBA'), np.float32); pm = np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3]])
        s = np.stack([np.asarray(Image.fromarray(pm[..., j]).resize((px, px), Image.BOX if pm.shape[0] % px == 0 else Image.LANCZOS)) for j in range(4)], -1)
        s[..., :3] = np.where(s[..., 3:] > .3, s[..., :3] * 255 / np.maximum(s[..., 3:], 1e-3), 0)
        ga = game[..., 3].astype(np.float32); s[..., 3] *= float(ga[ga > 100].mean()) / 255
        return s.clip(0, 255).round().astype(np.uint8), n
    return None, None

if __name__ == '__main__':
    sh = Shape(sys.argv[3] if sys.argv[1] == '--shape' and len(sys.argv) > 3 else sys.argv[2] if sys.argv[1] != '--shape' and len(sys.argv) > 2 else os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'times.ttf'))
    if sys.argv[1] == '--shape':                           # (for Blender: each part's distances, 768 over the 34 texels)
        np.savez(sys.argv[2], **{k: np.asarray(Image.fromarray(getattr(sh, k).astype(np.float32)).resize((768, 768), Image.BOX)) for k in ('red', 'white', 'dot_red', 'dot_white')}); print('the shape written'); sys.exit()
    cell(*cg(sh)).save(os.path.join(sys.argv[1], 'question_drawn.png')); cell(*flat(sh)).save(os.path.join(sys.argv[1], 'question_flat.png'))
    open(os.path.join(sys.argv[1], 'question_flat.svg'), 'w', newline='\n').write(svg(sh))
    print('question_drawn.png, question_flat.png and question_flat.svg written')
