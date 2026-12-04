"""The small icon sheet (128x64, sixteen-texel cells: nation crests, the GM sign, the wakaba mark, the title music's
note in the title screen's config, the conquest map's region balls) in HD: the sheet enlarged smoothly (each of the registry's icons on its own), the music note
(column 5, row 3) drawn again from Segoe UI Symbol's eighth note, fitted to the game's note's box, in its grey and its
opacity, and the two plain balls (the conquest map's grey one, the tan one) the map markers' sphere in their colours.
usage: icons128.py <icons128.tex> <out.png> [font.ttf]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

K = 8                                      # HD texels per game texel
NOTE = (80, 48, 16, 16)                    # the note's cell: x, y, w, h
BALLS = ((0, 32), (64, 32))                # the plain balls' cells (16x16): grey, tan
LEAN = 0.22                                # the note's lean (across per down)

def enlarged(p, k=K):
    """premultiplied, bicubic: colour does not bleed from transparent texels (k HD texels per game texel)"""
    a = p[..., 3:4].astype(np.float32) / 255
    pc = np.dstack([p[..., :3].astype(np.float32) * a, a[..., 0] * 255])
    h, w = p.shape[:2]
    big = np.dstack([np.asarray(Image.fromarray(pc[..., c]).resize((w * k, h * k), Image.BICUBIC), np.float32) for c in range(4)])
    al = np.clip(big[..., 3], 0, 255)
    rgb = big[..., :3] / np.maximum(al[..., None] / 255, 1e-3)
    return np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8)

def own_cells(tex):
    """the cells of tex the registry names as one icon each (x0, y0, x1, y1, in game texels)"""
    from asset_registry import PIECES
    return sorted({c[1] for p in PIECES for c in (p.get('check') or [])
                   if isinstance(c, tuple) and len(c) == 3 and c[0] == tex and c[1]})

def enlarged_cells(p, k, cells, pad=2):
    """the sheet enlarged as enlarged() does, then each of cells again on its own: its edge texels repeated outward
    (pad texels, the bicubic's reach) in place of its neighbours, so no neighbouring icon's colour bleeds over its edge
    (the sheet as a whole mixed them: a line of the frame above along the orange gem's top, blue under the sack)"""
    hd = enlarged(p, k).copy()
    for x0, y0, x1, y1 in cells:
        c = np.pad(p[y0:y1, x0:x1], ((pad, pad), (pad, pad), (0, 0)), mode='edge')
        hd[y0 * k:y1 * k, x0 * k:x1 * k] = enlarged(c, k)[pad * k:-pad * k, pad * k:-pad * k]
    return hd

# the small cells (16 texels) whose icon is not drawn anew: the nameplate sheet's large one (32 texels) made small, which has twice the
# detail of the game's own small one; (small x, small y, large x, large y) on the nameplate sheet, the small icon sheet having the same
# small cells
FROM_LARGE = ((48, 16, 32, 96), (64, 16, 160, 32), (80, 16, 192, 32), (32, 16, 32, 64), (112, 0, 64, 128), (32, 32, 128, 96),
              (48, 32, 160, 96))

def from_large(large, small, px):
    """a large cell of the game's (rgba) enlarged to px pixels square, as see-through as the small cell it stands for"""
    e = enlarged(large, px // large.shape[0]).astype(np.float32)
    ga, la = small[..., 3].astype(np.float32), large[..., 3].astype(np.float32)
    e[..., 3] *= float(ga[ga > 100].mean()) / float(la[la > 100].mean())
    return e.clip(0, 255).round().astype(np.uint8)

def note(p, font):
    x0, y0, w, h = NOTE
    c = p[y0:y0 + h, x0:x0 + w].astype(np.float32)
    m = c[..., 3] > 40
    ys, xs = np.nonzero(m)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1      # the game's note's box, in texels
    grey = np.percentile(c[..., :3].mean(-1)[m], 90)                         # its fill (the light part)
    amax = c[..., 3].max()
    S = 4                                                                    # supersampling
    f = ImageFont.truetype(font, 400)
    im = Image.new('L', (800, 800), 0); ImageDraw.Draw(im).text((200, 600), '\u266a', font=f, fill=255, anchor='ls')
    # leaning as the game's does (its stem moves about two texels right over nine rows): the top moved right
    im = im.transform(im.size, Image.AFFINE, (1, LEAN, -LEAN * 600, 0, 1, 0), Image.BICUBIC)
    g = np.asarray(im); gy, gx = np.nonzero(g > 127)
    glyph = Image.fromarray(g[gy.min():gy.max() + 1, gx.min():gx.max() + 1])
    W, H = (bx1 - bx0) * K, (by1 - by0) * K
    cov = np.asarray(glyph.resize((W * S, H * S), Image.LANCZOS).resize((W, H), Image.BOX), np.float32) / 255
    out = np.zeros((h * K, w * K, 4), np.float32)
    out[..., :3] = grey
    out[by0 * K:by1 * K, bx0 * K:bx1 * K, 3] = np.clip(cov, 0, 1) * amax
    return out.astype(np.uint8)

if __name__ == '__main__':
    p, kind = load(sys.argv[1])
    font = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'seguisym.ttf')   # (the build passes the one chosen)
    hd = enlarged_cells(p, K, own_cells('icons128'))
    x0, y0, w, h = NOTE
    if font != '-':                                     # ('-': no font for the note: the game's, enlarged with the rest)
        hd[y0 * K:(y0 + h) * K, x0 * K:(x0 + w) * K] = note(p, font)
    sys.path.insert(0, here)
    from hud import sphere_ball
    from gm_sign import sign
    gm = sign(p[32:48, 16:32], 16 * K)                     # (the GM sign: drawn again, in the gmsign role's font)
    if gm is not None: hd[32 * K:48 * K, 16 * K:32 * K] = gm
    from question_mark import icon                          # (the new adventurer's question mark: the nameplate's picture)
    q, _ = icon(os.path.join(here, 'art'), 16 * K, p[16:32, 16:32])
    if q is not None: hd[16 * K:32 * K, 16 * K:32 * K] = q
    for y, n in ((0, 'green'), (48, 'red')):                # (the "!" orbs, as the nameplate's)
        o, _ = icon(os.path.join(here, 'art'), 16 * K, p[y:y + 16, 48:64], (f'orb_{n}.png', f'orb_{n}_drawn.png'))
        if o is not None: hd[y * K:(y + 16) * K, 48 * K:64 * K] = o
    o, _ = icon(os.path.join(here, 'art'), 16 * K, p[0:16, 32:48], ('dots_flat.png',))   # (the three dots, as the nameplate's)
    if o is not None: hd[0:16 * K, 32 * K:48 * K] = o
    o, _ = icon(os.path.join(here, 'art'), 16 * K, p[16:32, 112:128], ('star_small.png',))   # (the yellow star, as the nameplate's small one)
    if o is not None: hd[16 * K:32 * K, 112 * K:128 * K] = o
    pa = sys.argv[5] if len(sys.argv) > 5 else None        # (the blue sphere: PlayOnline's, as the nameplate's; the folder the build made it in)
    if pa and os.path.exists(os.path.join(pa, 'sphere.png')):
        o, _ = icon(pa, 16 * K, p[0:16, 0:16], ('sphere.png',))
        if o is not None: hd[0:16 * K, 0:16 * K] = o
    o, _ = icon(os.path.join(here, 'art'), 16 * K, p[32:48, 96:112], ('orb_arrows.png',))   # (the two arrows, as the nameplate's)
    if o is not None: hd[32 * K:48 * K, 96 * K:112 * K] = o
    o, _ = icon(os.path.join(here, 'art'), 16 * K, p[48:64, 0:16], ('chest_cg.png',))   # (the chest, as the nameplate's)
    if o is not None: hd[48 * K:64 * K, 0:16 * K] = o
    for x, c in ((96, 'red'), (112, 'blue')):              # (the red and blue banners, as the nameplate's small ones)
        o, _ = icon(os.path.join(here, 'art'), 16 * K, p[48:64, x:x + 16], (f'banner_{c}.png',))
        if o is not None: hd[48 * K:64 * K, x * K:(x + 16) * K] = o
    for x, y, n in ((16, 0, 'offline_flat.png'), (16, 48, 'wakaba.png'), (80, 32, 'globe_cg.png'), (0, 16, 'linkpearl.png')):
        o, _ = icon(os.path.join(here, 'art'), 16 * K, p[y:y + 16, x:x + 16], (n,))   # (the red status ball, the wakaba mark, the M globe, the linkpearl: as the nameplate's)
        if o is not None: hd[y * K:(y + 16) * K, x * K:(x + 16) * K] = o
    us = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'ustatshd.tex')   # (the nameplate sheet beside this one: its large cells)
    if os.path.exists(us):
        L, _ = load(us)
        for x, y, lx, ly in FROM_LARGE:
            if (x, y) in BALLS: continue                    # (the tan ball: the conquest map's, drawn below)
            hd[y * K:(y + 16) * K, x * K:(x + 16) * K] = from_large(L[ly:ly + 32, lx:lx + 32], p[y:y + 16, x:x + 16], 16 * K)
    for bx, by in BALLS:
        b = sphere_ball(p[by:by + 16, bx:bx + 16].astype(np.float32) / 255, K, 16)
        hd[by * K:(by + 16) * K, bx * K:(bx + 16) * K] = (b * 255 + 0.5).clip(0, 255).astype(np.uint8)
    import ball_icons                                         # (the white bead and the red-triangle ball, as the nameplate's)
    gmc = L[96:128, 96:128] if os.path.exists(us) else p[32:48, 16:32]   # (the red: the nameplate sheet's large GM sign's, as the nameplate's ball)
    ball_icons.cells(hd, p, K, ((64, 48, 16, 'white'), (32, 48, 16, 'triangle')), gmc)
    import crests                                            # (the nations' small crests, as the nameplate's)
    crests.cells(hd, p, ((64, 0, 16, 'sandoria'), (80, 0, 16, 'bastok'), (96, 0, 16, 'windurst')), sys.argv[4] if len(sys.argv) > 4 else None)
    Image.fromarray(hd, 'RGBA').save(sys.argv[2])
    print(f'icons: {p.shape[1]}x{p.shape[0]} -> {hd.shape[1]}x{hd.shape[0]}, the note ' + (f'from {os.path.basename(font)}' if font != '-' else "the game's"))
