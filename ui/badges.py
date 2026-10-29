"""The item badges (Aug, Rare, Ex, Tmp: the small glass balls in an item's description; 119/51.DAT "itemgenr", four
16x16 cells) at 4x: each a glass ball (ui\\art\\glass_ball.png, rendered in Blender from "Glass ball II" by
N03LL3_1S_T13RD, CC BY 4.0: ASSETS.md) in that badge's own colours (the render's shading mapped through the game cell's
ball colours, darkest to lightest), and its word in the badge font (the player's: a pixel font, drawn at a whole
multiple of its pixel size so its pixels stay square) in the cell's darkest colour, with a soft rim of its lightest so
it reads on the glass.
usage: badges.py <itemgenr.tex> <glass_ball.png> <font> <out.png>"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load

K = 4
EDGE = int(os.environ.get('BADGE_EDGE', '2'))        # the letters' dark edge, in pixels at 4x
INK_A = float(os.environ.get('BADGE_INK', '0.8'))    # how opaque the letters' core is
EDGE_A = float(os.environ.get('BADGE_EDGEA', '0.6')) # and their edge
BULGE = float(os.environ.get('BADGE_BULGE', '0.5'))  # how much the word bends with the ball
SOFT = float(os.environ.get('BADGE_SOFT', '0.7'))    # and how soft it is, in pixels at 4x
CELLS = [((0, 0), 'Aug'), ((16, 0), 'Rare'), ((0, 16), 'Ex'), ((16, 16), 'Tmp')]

def pixel_size(font_path):
    """the font's own pixel size: the smallest size it draws with no partial pixels"""
    for s in range(6, 41):
        f = ImageFont.truetype(font_path, s)
        im = Image.new('L', (8 * s, 2 * s), 0); ImageDraw.Draw(im).text((2, 2), 'RareEx', font=f, fill=255)
        a = np.asarray(im)
        if (a > 0).any() and ((a > 0) & (a < 255)).sum() == 0: return s
    return None

def word_size(font_path, text, side, fill):
    """a word's size: the largest whole multiple of the font's pixel size (its pixels stay square) at which it fits
    `fill` of the ball across"""
    base = pixel_size(font_path) or 16
    best = base
    for m in range(1, 24):
        f = ImageFont.truetype(font_path, base * m // 2)
        l, _, r, _ = f.getbbox(text)
        if r - l > side * fill: break
        best = base * m // 2
    return best

def word(text, font_path, side, size):
    """the word as a mask, centred on the ball by its drawn pixels (a font's box has room for accents and descenders
    the word may not use)"""
    f = ImageFont.truetype(font_path, size)
    big = Image.new('L', (side * 3, side * 3), 0)
    ImageDraw.Draw(big).text((side, side), text, font=f, fill=255)
    l, t, r, b = big.getbbox()
    im = Image.new('L', (side, side), 0)
    im.paste(big.crop((l, t, r, b)), ((side - (r - l)) // 2, (side - (b - t)) // 2))
    return np.asarray(im, np.float32) / 255

def bulge(m, a):
    """a mask bent as if on the ball's front: each point taken from nearer the middle the nearer it is to the middle
    (the middle a little larger, the rim drawn in), `a` how much"""
    n = m.shape[0]; R = n / 2
    yy, xx = np.mgrid[0:n, 0:n] + 0.5 - R
    r = np.hypot(xx, yy) / R
    rs = np.where(r < 1, (1 - a) * r + a * np.arcsin(np.clip(r, 0, 1)) * 2 / np.pi, r)
    k = np.where(r > 1e-6, rs / np.maximum(r, 1e-6), 1 - a + a * 2 / np.pi)
    sx, sy = xx * k + R - 0.5, yy * k + R - 0.5
    x0, y0 = np.clip(np.floor(sx).astype(int), 0, n - 2), np.clip(np.floor(sy).astype(int), 0, n - 2)
    fx, fy = np.clip(sx - x0, 0, 1), np.clip(sy - y0, 0, 1)
    return (m[y0, x0] * (1 - fx) * (1 - fy) + m[y0, x0 + 1] * fx * (1 - fy) +
            m[y0 + 1, x0] * (1 - fx) * fy + m[y0 + 1, x0 + 1] * fx * fy)

def soften(m):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(SOFT)), np.float32) / 255

def smooth_fit(cell):
    """the game ball's shading without its word: each colour a smooth (cubic) surface over the cell, fitted to the
    ball's pixels, the word's (the darkest against the fit) left out. Returns (fit(x, y) -> rgb, the word's pixels'
    colours, the ball's opaque pixels)"""
    a = cell.astype(np.float32) / 255
    op = a[..., 3] > 0.5
    inner = np.asarray(Image.fromarray(op.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3)), bool)   # (not the outline)
    ys, xs = np.nonzero(inner)
    rgb = a[ys, xs, :3]
    def terms(x, y):
        x, y = (x - 7.5) / 8, (y - 7.5) / 8
        return np.stack([x ** i * y ** j for i in range(4) for j in range(4 - i)], -1)
    T = terms(xs + 0.0, ys + 0.0)
    keep = np.ones(len(xs), bool)
    for _ in range(4):
        c, *_ = np.linalg.lstsq(T[keep], rgb[keep], rcond=None)
        res = (rgb - T @ c).mean(1)
        keep = res > -0.06
    lo, hi = rgb[keep].min(0), rgb[keep].max(0)
    return (lambda x, y: np.clip(terms(x, y) @ c, lo, hi)), rgb[~keep], rgb

def badge(cell, ball, font_path, text, size, outline=0.5):
    """one badge: the game ball's own shading, smoothed (smooth_fit), with the glass render's light on it (its glints
    and its brighter rim), the word on it in the game's letters' colour with their lighter edge"""
    side = 16 * K
    fit, word_px, ball_px = smooth_fit(cell)
    yy, xx = np.mgrid[0:side, 0:side]
    fx, fy = (xx + 0.5) / K - 8, (yy + 0.5) / K - 8
    k = np.minimum(1, 6.5 / np.maximum(np.hypot(fx, fy), 1e-3))   # (the fit held to the ball's pixels: past them it runs off)
    col = fit(fx * k + 7.5, fy * k + 7.5).reshape(side, side, 3)
    A = ball[..., 3]
    L = np.asarray(Image.fromarray((ball[..., :3].mean(-1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(K / 2)), np.float32) / 255
    inside = A > 0.5
    hi = np.percentile(L[inside], 96)
    rr = np.hypot(xx + 0.5 - side / 2, yy + 0.5 - side / 2) / (side / 2)
    L = L * np.clip((0.88 - rr) / 0.1, 0, 1)   # (none on the very edge: the outline's)
    # the letters, as the game's: a coloured core (the word's pixels' most coloured quarter) edged in their darkest
    n = max(1, len(word_px) // 4)
    if len(word_px):
        core = word_px[np.argsort(word_px.max(1) - word_px.min(1))[-max(1, n // 2):]].mean(0)
        dark = word_px[np.argsort(word_px.mean(1))[:n]].mean(0)
    else: core = dark = ball_px.min(0)
    w = word(text, font_path, side, size)
    edge = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * EDGE + 1)), np.float32) / 255
    # the word inside the glass, not on it: bent with the ball (bigger in the middle, drawn in toward the rim), a
    # little soft, fading toward the rim, and a shade of the ball under it (its light and dark run through the
    # letters), the ball's glints over it
    w, edge = bulge(w, BULGE), bulge(edge, BULGE)
    fade = np.clip((0.95 - rr) / 0.35, 0, 1)
    w, edge = soften(w) * fade, soften(edge) * fade
    mean = np.maximum(ball_px.mean(0), 1e-3)
    col = col * (1 - EDGE_A * edge[..., None]) + np.clip(col * dark / mean, 0, 1) * EDGE_A * edge[..., None]
    col = col * (1 - INK_A * w[..., None]) + np.clip(col * core / mean, 0, 1) * INK_A * w[..., None]
    col = col + (1 - col) * np.clip((L - hi) / max(1 - hi, 1e-3), 0, 1)[..., None] * 0.7   # (the glints toward white)
    # the game's outline: its edge texels' colour (a darker shade of the ball), outline texels wide
    if outline > 0:
        ca = cell[..., 3] > 127
        er = ca & ~np.asarray(Image.fromarray(ca.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3)), bool)
        dk = cell[er][:, :3].astype(np.float32).mean(0) / 255
        r = max(1, int(round(outline * K)))
        inner = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * r + 1)), np.float32) / 255
        ring = np.clip(A - inner, 0, 1)
        col = col * (1 - ring[..., None]) + dk * ring[..., None]
    return np.dstack([col.clip(0, 1), A])

def filled(ball, side):
    """the render cropped to its ball and sized to fill the cell (the game's balls fill theirs)"""
    im = Image.fromarray((ball * 255).astype(np.uint8), 'RGBA')
    return np.asarray(im.crop(im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()).resize((side, side), Image.LANCZOS), np.float32) / 255

if __name__ == '__main__':
    ref, ball_path, font_path, out = sys.argv[1:5]
    rgba, _ = load(ref)
    side = 16 * K
    ball = filled(np.asarray(Image.open(ball_path).convert('RGBA'), np.float32) / 255, side)
    sheet = np.zeros((rgba.shape[0] * K, rgba.shape[1] * K, 4), np.float32)
    fill = float(os.environ.get('BADGE_FILL', '0.94'))
    shared = min(word_size(font_path, t, side, fill) for t in ('Aug', 'Tmp'))   # (one letter height, as the game's)
    for (x, y), text in CELLS:
        size = min(shared, word_size(font_path, text, side, fill))
        sheet[y * K:(y + 16) * K, x * K:(x + 16) * K] = badge(rgba[y:y + 16, x:x + 16], ball, font_path, text, size)
    Image.fromarray((sheet * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(out)
    print('badges ->', out)
