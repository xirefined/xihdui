"""The item badges (Aug, Rare, Ex, Tmp: the small balls in an item's description; 119/51.DAT "itemgenr", four 16x16
cells) at 4x, drawn as xihdui's other coloured balls are: the marbled glass ball (ui\\hud.py's sphere_ball,
ui\\art\\sphere.png) in each badge's own colours, and its word lettered as xihdui's other small letters are
(ui\\menu2fon_extras.py's outlined: a fill and a round outline), in the big font's Latin letters (the biglatin font
role, Nimbus Sans L Bold Condensed), the fill and the outline the game's letters' own colours.
usage: badges.py <itemgenr.tex> <font> <out.png>"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools')); sys.path.insert(0, here)
from textures import load
from hud import sphere_ball
import menu2fon_extras as mx

K, SS = mx.K, mx.SS; S = mx.S                 # (drawn at S per texel, reduced to K)
CELLS = [((0, 0), 'Aug'), ((16, 0), 'Rare'), ((0, 16), 'Ex'), ((16, 16), 'Tmp')]
CAP = 6.0                                     # the letters' cap height, texels (the game's: 6 to 7)
OUTLINE = 0.75                                # their outline, texels (the thin rank letters')
INSET = 0.0                                   # the ball to its cell's edge, as the game's (by score: 72.1, 61.8 at 0.2)

def split(cell):
    """the game badge's ball without its word (each letter texel filled from round it) and its letters' two colours:
    their fill (the most coloured) and their outline (the darkest)"""
    a = cell.astype(np.float32) / 255
    op = a[..., 3] > 0.5
    rgb, lum = a[..., :3], a[..., :3].mean(-1)
    yy, xx = np.mgrid[0:16, 0:16] + 0.5 - 8
    deep = 8 - np.hypot(xx, yy) > 1.6             # (well inside: not the ball's own outline)
    med = np.array([[np.median(lum[max(0, y - 2):y + 3, max(0, x - 2):x + 3][op[max(0, y - 2):y + 3, max(0, x - 2):x + 3]])
                     for x in range(16)] for y in range(16)])
    sat = rgb.max(-1) - rgb.min(-1)
    word = op & deep & ((lum < med - 0.12) | (sat > 0.32))
    wp = rgb[word]
    fill = wp[np.argsort(wp.max(1) - wp.min(1))[-max(1, len(wp) // 6):]].mean(0)
    edge = wp[np.argsort(wp.mean(1))[:max(1, len(wp) // 5)]].mean(0)
    clean = a.copy(); known = op & ~word
    for _ in range(64):
        s = np.zeros_like(rgb); n = np.zeros(lum.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.roll(np.roll(known, dy, 0), dx, 1)
            s += np.roll(np.roll(clean[..., :3], dy, 0), dx, 1) * k[..., None]; n += k
        new = word & ~known & (n > 0)
        clean[..., :3][new] = s[new] / n[new][:, None]; known = known | new
    return clean, fill, edge

def lettered(text, font_path, fill, edge):
    """the word at S per texel on a 16-texel square: its caps CAP tall and centred on the ball (a tail below the
    line, g and p's, hangs below the middle as the game's do), narrowed to fit; fill and outline as given"""
    f = ImageFont.truetype(font_path, 400)
    cl, ct, cr, cb = f.getbbox('H')
    f = ImageFont.truetype(font_path, max(8, round(400 * CAP * S / (cb - ct))))
    ct, base = f.getbbox('H')[1], f.getbbox('H')[3]
    l, t, r, b = f.getbbox(text)
    n = 16 * S
    im = Image.new('L', (r - l + 2 * n, 3 * n), 0)
    ImageDraw.Draw(im).text((n - l, n - ct), text, font=f, fill=255)   # (the caps' top at row n)
    m = np.asarray(im, np.float32) / 255
    cols = np.nonzero(m.max(0) > 0.02)[0]; m = m[:, cols.min():cols.max() + 1]
    room = (16 - 2 * INSET - 2 * OUTLINE - 1.2) * S
    if m.shape[1] > room:
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((int(room), m.shape[0]), Image.LANCZOS), np.float32) / 255
    out = np.zeros((n, n), np.float32)
    y0 = n // 2 - round((base - ct) / 2) - n      # (where the picture's row 0 goes: the caps' middle on the ball's)
    x0 = (n - m.shape[1]) // 2
    sy = max(0, -y0); dy = max(0, y0); h = min(m.shape[0] - sy, n - dy)
    out[dy:dy + h, x0:x0 + m.shape[1]] = m[sy:sy + h]
    g = mx.outlined(out, OUTLINE)                 # (white fill, dark outline: their brightness says which)
    t = ((g[..., 0] - mx.EDGE) / (mx.FILL - mx.EDGE)).clip(0, 1)[..., None]
    return np.dstack([edge + (fill - edge) * t, g[..., 3]])

def badge(cell, text, font_path):
    clean, fill, edge = split(cell)
    ball = sphere_ball(clean, S, 16, INSET)
    w = lettered(text, font_path, fill, edge)
    A = w[..., 3:4]
    out = np.dstack([ball[..., :3] * (1 - A) + w[..., :3] * A, ball[..., 3]])
    pm = out.copy(); pm[..., :3] *= pm[..., 3:]  # (reduced premultiplied, so no dark fringe)
    small = np.stack([np.asarray(Image.fromarray(pm[..., i].astype(np.float32), 'F').resize((16 * K, 16 * K), Image.BOX)) for i in range(4)], -1)
    small[..., :3] = np.where(small[..., 3:] > 1e-4, small[..., :3] / np.maximum(small[..., 3:], 1e-4), 0)
    return small.clip(0, 1)

if __name__ == '__main__':
    ref, font_path, out = sys.argv[1:4]
    rgba, _ = load(ref)
    sheet = np.zeros((rgba.shape[0] * K, rgba.shape[1] * K, 4), np.float32)
    for (x, y), text in CELLS:
        sheet[y * K:(y + 16) * K, x * K:(x + 16) * K] = badge(rgba[y:y + 16, x:x + 16], text, font_path)
    Image.fromarray((sheet * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(out)
    print('badges ->', out)
