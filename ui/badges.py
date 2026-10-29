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
CELLS = [((0, 0), 'Aug'), ((16, 0), 'Rare'), ((0, 16), 'Ex'), ((16, 16), 'Tmp')]

def pixel_size(font_path):
    """the font's own pixel size: the smallest size it draws with no partial pixels"""
    for s in range(6, 41):
        f = ImageFont.truetype(font_path, s)
        im = Image.new('L', (8 * s, 2 * s), 0); ImageDraw.Draw(im).text((2, 2), 'RareEx', font=f, fill=255)
        a = np.asarray(im)
        if (a > 0).any() and ((a > 0) & (a < 255)).sum() == 0: return s
    return None

def word_size(font_path, side):
    """one size for every badge's word: the largest whole multiple of the font's pixel size at which the widest
    word fits 7/8 of the ball across"""
    base = pixel_size(font_path) or 16
    best = base
    for m in range(1, 12):
        f = ImageFont.truetype(font_path, base * m)
        if max(f.getbbox(t)[2] - f.getbbox(t)[0] for _, t in CELLS) > side * 7 / 8: break
        best = base * m
    return best

def word(text, font_path, side, size):
    """the word as a mask, centred on the ball"""
    f = ImageFont.truetype(font_path, size)
    l, t, r, b = f.getbbox(text)
    im = Image.new('L', (side, side), 0)
    ImageDraw.Draw(im).text(((side - (r - l)) // 2 - l, (side - (b - t)) // 2 - t), text, font=f, fill=255)
    return np.asarray(im, np.float32) / 255

def badge(cell, ball, font_path, text, size, outline=0.5):
    """one badge: the ball in the cell's colours (each point of the render takes the game ball's colour of the same
    brightness rank, so its light and dark balance the game's), the word on it in the game's letters' colour"""
    side = ball.shape[0]
    px = cell[cell[..., 3] > 127][:, :3].astype(np.float32) / 255
    sat = px.max(1) - px.min(1); lum = px.mean(1)
    # the letters: the cell's most coloured dark pixels (the outline round the ball is dark but grey)
    dark = lum < np.percentile(lum, 35)
    ink = px[dark][np.argsort(sat[dark])[-max(1, dark.sum() // 4):]].mean(0)
    body = px[~dark] if (~dark).sum() > 8 else px
    ranked = body[np.argsort(body.mean(1))]
    L = ball[..., :3].mean(-1); A = ball[..., 3]
    inside = A > 0.5
    rank = np.zeros_like(L)
    order = np.argsort(L[inside]); r = np.empty(order.size); r[order] = np.linspace(0, 1, order.size); rank[inside] = r
    idx = np.clip(rank * (len(ranked) - 1), 0, len(ranked) - 1)
    col = np.stack([np.interp(idx, np.arange(len(ranked)), ranked[:, i]) for i in range(3)], -1)
    hi = np.percentile(L[inside], 97)
    col = col + (1 - col) * np.clip((L - hi) / max(1 - hi, 1e-3), 0, 1)[..., None] * 0.6   # (its glints toward white)
    w = word(text, font_path, side, size)
    rim = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    light = ranked[-1]
    col = col * (1 - rim[..., None] * 0.6) + light * rim[..., None] * 0.6
    col = col * (1 - w[..., None]) + ink * w[..., None]
    # the game's dark ring round each ball (its darkest grey), outline texels wide, over the ball's edge
    if outline > 0:
        dkpx = px[np.argsort(lum)[:max(1, len(px) // 20)]].mean(0)
        r = max(1, int(round(outline * K)))
        inner = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * r + 1)), np.float32) / 255
        ring = np.clip(A - inner, 0, 1)
        col = col * (1 - ring[..., None]) + dkpx * ring[..., None]
    return np.dstack([col.clip(0, 1), A])

if __name__ == '__main__':
    ref, ball_path, font_path, out = sys.argv[1:5]
    rgba, _ = load(ref)
    side = 16 * K
    ball = np.asarray(Image.open(ball_path).convert('RGBA').resize((side, side), Image.LANCZOS), np.float32) / 255
    sheet = np.zeros((rgba.shape[0] * K, rgba.shape[1] * K, 4), np.float32)
    size = word_size(font_path, side)
    for (x, y), text in CELLS:
        sheet[y * K:(y + 16) * K, x * K:(x + 16) * K] = badge(rgba[y:y + 16, x:x + 16], ball, font_path, text, size)
    Image.fromarray((sheet * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(out)
    print('badges ->', out)
