"""The GM sign (the game's nameplate icon for a Game Master, and the small icon sheet's), drawn anew in HD: a red
triangle (the game's: from its edges), and "GM" over it in Georgia Bold Italic, white, each letter outlined in see-through
black as the names are; the colours and the opacity the game cell's own.
usage: gm_sign.py <ustatshd.tex> <out.png>   the nameplate icon sheet in HD (4 a texel): enlarged smoothly, each icon on its own, the GM
                                             sign (texels 96-128, 96-128), the new adventurer's question mark
                                             (texels 224-256, 0-32) the "!" orbs (64-96 and 224-256, 64-96), the blue "i" (32-64, 160-192)
                                             and the yellow star (192-224, 64-96)
                                             drawn anew"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def font():
    """the letters' font: the gmsign role's (tools\\fontroles.py: Georgia Bold Italic, heavy and slanted, with Windows), as
    chosen for the build; None: none (the sign stays the game's)"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    import fontroles
    return fontroles.path('gmsign')
FONT = None                                              # (a font file to use instead: tests)
# in the 32-texel cell's units
TRIANGLE = [(1.3, 30.5), (25.72, 1.3), (30.7, 30.5)]   # the game's, from its edges (the left one 0.92 across a row,
                                                         # the right one 0.185), down to the cell's red bottom (what
                                                         # shows under the letters is its base); scaled to sit a texel
                                                         # inside the cell all round, so no point or outline is cut
                                                         # (the game draws exactly the cell)
LETTERS = (2.0, 13.5, 30.0, 25.0)                        # the letters' ink: left, cap top, right, baseline (their
                                                         # outline inside the cell too)
WEIGHT = 0.25                                            # texels the letters are made heavier (the game's are heavy)
OUTLINE = 0.9                                            # the outline round each letter, texels
OUTLINE_A = 0.65                                         # its black's opacity: see-through, as the names' outlines
TRI_OUTLINE, TRI_OUTLINE_A = 0.6, 0.55                   # the triangle's: thinner and lighter (the letters stay on top)

def colours(cell):
    """the game cell's white, red and opacity: the cores, not the edges the compression darkened"""
    c = cell.astype(np.float32); a = c[..., 3] > 60
    white = np.percentile(c[a & (c[..., :3].min(-1) > 170)][:, :3], 90, 0)
    red = np.percentile(c[a & (c[..., 0] > c[..., 1] + 50)][:, :3], 90, 0)
    return white, red, float(np.median(c[..., 3][a]))

def sign(cell, px):
    """the sign px pixels square (rgba uint8), from the game's cell (any size: the design is in 32ths of it); None
    without a font for its letters"""
    path = FONT or font()
    if not path: return None
    white, red, alpha = colours(cell)
    S = 4                                                        # supersampling
    N = px * S; k = N / 32
    def poly(pts):
        im = Image.new('L', (N, N), 0); ImageDraw.Draw(im).polygon([(x * k, y * k) for x, y in pts], fill=255)
        return np.asarray(im, np.float32) / 255
    tri = poly(TRIANGLE)
    # (round the triangle, outside it only, a thinner, lighter see-through black: its edge kept on bright ground)
    tri_img = Image.fromarray((tri * 255).astype(np.uint8))
    tri_ring = np.clip(np.asarray(tri_img.filter(ImageFilter.MaxFilter(2 * max(1, int(TRI_OUTLINE * k)) + 1))
                                  .filter(ImageFilter.GaussianBlur(k * 0.2)), np.float32) / 255 - tri, 0, 1)
    yy = np.mgrid[0:N, 0:N][0] / N
    light = (1.05 - 0.25 * yy)[..., None]                        # (a little lighter toward the top)
    # the letters, fitted to their box
    l, t, r, b = LETTERS
    f = ImageFont.truetype(path, 400)
    probe = Image.new('L', (1200, 600), 0); ImageDraw.Draw(probe).text((50, 500), 'GM', font=f, fill=255, anchor='ls')
    g = np.asarray(probe); ys, xs = np.nonzero(g > 127)
    gw, gh = xs.max() + 1 - xs.min(), 500 - ys.min()             # (the cap height: top to the baseline)
    sx, sy = (r - l) * k / gw, (b - t) * k / gh
    # (cut at the ink's bottom, not the baseline: the G's round foot dips below it, as round letters do)
    glyph = probe.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    glyph = glyph.resize((max(1, int(glyph.width * sx)), max(1, int(glyph.height * sy))), Image.LANCZOS)
    letters = Image.new('L', (N, N), 0); letters.paste(glyph, (int(l * k), int(t * k)))
    if WEIGHT > 0: letters = letters.filter(ImageFilter.MaxFilter(2 * max(1, int(WEIGHT * k)) + 1))
    fill = np.asarray(letters, np.float32) / 255
    ring = np.asarray(letters.filter(ImageFilter.MaxFilter(2 * max(1, int(OUTLINE * k)) + 1)).filter(ImageFilter.GaussianBlur(k * 0.3)), np.float32) / 255
    rgb = np.zeros((N, N, 3), np.float32); A = np.zeros((N, N), np.float32)
    def over(col, a):
        nonlocal rgb, A
        rgb = col * a[..., None] + rgb * (1 - a[..., None]); A = a + A * (1 - a)
    over(np.zeros((N, N, 3)), tri_ring * TRI_OUTLINE_A)
    over(np.clip(red * light, 0, 255), tri)
    over(np.zeros((N, N, 3)), ring * OUTLINE_A)                     # (the outline: round each letter, as the names' are)
    over(np.broadcast_to(white, (N, N, 3)), fill)
    pm = np.dstack([rgb * A[..., None], A * 255])                    # (premultiplied while shrunk: no dark fringes)
    small = np.stack([np.asarray(Image.fromarray(pm[..., i].astype(np.float32)).resize((px, px), Image.BOX)) for i in range(4)], -1)
    a = small[..., 3:4] / 255
    small[..., :3] = np.where(a > 1e-3, small[..., :3] / np.maximum(a, 1e-3), 0)
    small[..., 3] = small[..., 3] * (alpha / 255)                    # (as see-through as the game's)
    return np.clip(small, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # (run isolated, -I: its own folder too)
    from textures import load
    from icons128 import enlarged_cells, own_cells
    p, _ = load(sys.argv[1])
    K = 4
    hd = enlarged_cells(p, K, own_cells('ustatshd'))
    gm = sign(p[96:128, 96:128], 32 * K)
    if gm is not None: hd[96 * K:128 * K, 96 * K:128 * K] = gm
    # the new adventurer's question mark (question_mark.py's pictures), as see-through as the game's
    from question_mark import icon
    for y, x, n in ((0, 224, 32), (16, 16, 16)):             # (its small cell too: the same picture)
        q, qn = icon(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art'), n * K, p[y:y + n, x:x + n])
        if q is not None: hd[y * K:(y + n) * K, x * K:(x + n) * K] = q
    # the "!" orbs (bang_orb.py's pictures): green, red, the green's small cell
    # the blue "i" and the three dots (info_icon.py's: the lit one, else the flat one; flat_icons.py's)
    for y, x, n, o in ((64, 64, 32, ('orb_green.png', 'orb_green_drawn.png')), (64, 224, 32, ('orb_red.png', 'orb_red_drawn.png')), (0, 48, 16, ('orb_green.png', 'orb_green_drawn.png')), (48, 48, 16, ('orb_red.png', 'orb_red_drawn.png')),
                       (160, 32, 32, ('info_cg.png', 'info_flat.png')), (64, 96, 32, ('dots_flat.png',)), (0, 32, 16, ('dots_flat.png',))):
        a, _ = icon(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art'), n * K, p[y:y + n, x:x + n], o)
        if a is not None: hd[y * K:(y + n) * K, x * K:(x + n) * K] = a
    # the yellow star (star_icon.py's pictures: the small cell's a little taller, as the game's)
    # the Square Enix ball and the two arrows (blender_orb.py's pictures; the arrows' small cell too), the M globe (blender_icons.py's), the wakaba mark (wakaba_icon.py's), the red status ball (offline_icon.py's), the petal, snowflake and moon (marks_icon.py's), the red and blue banners (banner_marks.py's, both sizes), the three flags (flag_icons.py's), the chest (blender_chest.py's, both sizes)
    for y, x, n, o in ((64, 192, 32, 'star_flat.png'), (16, 112, 16, 'star_small.png'), (96, 192, 32, 'se_ball.png'), (96, 224, 32, 'orb_arrows.png'), (32, 96, 16, 'orb_arrows.png'), (96, 64, 32, 'globe_cg.png'), (64, 160, 32, 'wakaba.png'), (96, 0, 32, 'offline_flat.png'), (128, 96, 32, 'mark_petal.png'), (128, 128, 32, 'mark_snow.png'), (128, 160, 32, 'mark_moon.png'), (128, 0, 32, 'banner_red.png'), (128, 32, 32, 'banner_blue.png'), (48, 96, 16, 'banner_red.png'), (48, 112, 16, 'banner_blue.png'), (128, 192, 32, 'flag_tan.png'), (128, 224, 32, 'flag_silver.png'), (160, 0, 32, 'flag_gold.png'), (0, 16, 16, 'offline_flat.png'), (48, 16, 16, 'wakaba.png'), (32, 80, 16, 'globe_cg.png'), (32, 128, 32, 'chest_cg.png'), (48, 0, 16, 'chest_cg.png')):
        a, _ = icon(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art'), n * K, p[y:y + n, x:x + n], (o,))
        if a is not None: hd[y * K:(y + n) * K, x * K:(x + n) * K] = a
    # the blue sphere (PlayOnline's, made by the build: ui\\pol_icons.py --sphere), when there is one
    pa = sys.argv[4] if len(sys.argv) > 4 else None     # (the folder of pictures the build made from PlayOnline)
    if pa and os.path.exists(os.path.join(pa, 'sphere.png')):
        for y, x, n in ((32, 224, 32), (0, 0, 16)):
            a, _ = icon(pa, n * K, p[y:y + n, x:x + n], ('sphere.png',))
            if a is not None: hd[y * K:(y + n) * K, x * K:(x + n) * K] = a
    # the linkpearl (blender_pearl.py's picture), both sizes
    a, _ = icon(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art'), 32 * K, p[64:96, 0:32], ('linkpearl.png',))
    if a is not None: hd[64 * K:96 * K, 0:32 * K] = a
    a, _ = icon(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art'), 16 * K, p[16:32, 0:16], ('linkpearl.png',))
    if a is not None: hd[16 * K:32 * K, 0:16 * K] = a
    gm2 = sign(p[32:48, 16:32], 16 * K)                     # (the GM sign's small cell, as the small icon sheet's)
    if gm2 is not None: hd[32 * K:48 * K, 16 * K:32 * K] = gm2
    from icons128 import FROM_LARGE, from_large             # (the small cells of icons not drawn anew: their large cell made small)
    for x, y, lx, ly in FROM_LARGE: hd[y * K:(y + 16) * K, x * K:(x + 16) * K] = from_large(p[ly:ly + 32, lx:lx + 32], p[y:y + 16, x:x + 16], 16 * K)
    import ball_icons                                         # (the plain balls: the pale stone ball, the white ball and bead, the red-triangle ball)
    ball_icons.cells(hd, p, K, ((128, 64, 32, 'pale'), (64, 32, 16, 'pale'), (0, 32, 16, 'white'), (64, 48, 16, 'white'), (32, 48, 16, 'triangle')), p[96:128, 96:128])
    import crests                                            # (the nations' crests: the player's flags, else xihdui's own)
    crests.cells(hd, p, ((128, 0, 32, 'sandoria'), (160, 0, 32, 'bastok'), (192, 0, 32, 'windurst'),
                         (64, 0, 16, 'sandoria'), (80, 0, 16, 'bastok'), (96, 0, 16, 'windurst')), sys.argv[3] if len(sys.argv) > 3 else None)
    # round the Square Enix ball, whose ball ends inside its cell: the neighbouring cells' outermost texel at the shared edges left clear, or the
    # game's filtering pulls their edge in beside the ball (a dark bump: the cell to its right is a ring that touches its own edge)
    G_ = 2                                                   # (HD texels)
    y0, x0, n0 = 96, 192, 32
    for ys, xs in ((slice(y0 * K, (y0 + n0) * K), slice((x0 + n0) * K, (x0 + n0) * K + G_)), (slice(y0 * K, (y0 + n0) * K), slice(x0 * K - G_, x0 * K)),
                   (slice(y0 * K - G_, y0 * K), slice(x0 * K, (x0 + n0) * K)), (slice((y0 + n0) * K, (y0 + n0) * K + G_), slice(x0 * K, (x0 + n0) * K))):
        hd[ys, xs, 3] = 0
    Image.fromarray(hd, 'RGBA').save(sys.argv[2])
    print(f'nameplate icons: {p.shape[1]}x{p.shape[0]} -> {hd.shape[1]}x{hd.shape[0]}, ' +
          (f'the GM sign drawn anew ({os.path.basename(FONT or font())})' if gm is not None else 'the GM sign the game\'s (no font for it)') +
          (f', the question mark from {qn}' if qn else ''))
