"""The GM sign (the game's nameplate icon for a Game Master, and the small icon sheet's): "GM" in a bold serif, white with
a dark outline, over a red triangle rising behind the M and a red bar under the letters; drawn again in HD, its parts
where the game's are (measured on the nameplate sheet's 32x32 cell), the letters from Bookman Old Style Bold or Times New
Roman Bold (the game's bracketed serifs), its colours and opacity the game cell's own.
usage: gm_sign.py <ustatshd.tex> <out.png>   the nameplate icon sheet in HD (4 a texel): enlarged smoothly, the GM
                                             sign (texels 96-128, 96-128) drawn again"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# the letters: Bookman Old Style Bold (closest to the game's heavy bracketed serifs, by the native-size check: 75.5),
# else Times New Roman Bold, thickened (74.5; it comes with Windows, Bookman with Office), and how much thicker
_FONTS = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
FONT, BOLD = ((os.path.join(_FONTS, 'BOOKOSB.TTF'), 0.4) if os.path.exists(os.path.join(_FONTS, 'BOOKOSB.TTF'))
              else (os.path.join(_FONTS, 'timesbd.ttf'), 0.9))
# the parts in the 32-texel cell's units
TRIANGLE = [(15.0, 12.5), (26.6, 0.6), (28.9, 1.0), (31.2, 8), (31.2, 13)]   # (above the letters, bright)
BACK_RED = [(12.0, 12.5), (31.2, 12.5), (31.2, 26), (12.0, 26)]              # (behind the M: dark red)
BACK_DARK = [(0.4, 12.5), (12.0, 12.5), (12.0, 26), (0.4, 26)]               # (behind the G: dark)
BAR = [(3.5, 26), (32, 26), (32, 30), (1, 30), (1, 28)]
LETTERS = (1.2, 14, 30.6, 26)            # the letters' ink: left, cap top, right, baseline
OUTLINE = 0.75                           # the dark outline round the letters, in texels

def colours(cell):
    """the game cell's white, red, dark and opacity (rgba 0-255)"""
    c = cell.astype(np.float32); a = c[..., 3] > 60
    white = np.percentile(c[a & (c[..., :3].min(-1) > 170)][:, :3], 90, 0)   # (the cores, not the edges the
    red = np.percentile(c[a & (c[..., 0] > c[..., 1] + 50)][:, :3], 90, 0)    # compression darkened)
    dark = np.median(c[a & (c[..., :3].max(-1) < 90)][:, :3], 0) if (a & (c[..., :3].max(-1) < 90)).any() else np.zeros(3)
    return white, red, dark, float(np.median(c[..., 3][a]))

def sign(cell, px):
    """the sign px pixels square (rgba uint8), from the game's cell (any size: the design is in 32ths of it)"""
    white, red, dark, alpha = colours(cell)
    S = 4                                                       # supersampling
    N = px * S; k = N / 32
    def poly(pts):
        im = Image.new('L', (N, N), 0); ImageDraw.Draw(im).polygon([(x * k, y * k) for x, y in pts], fill=255)
        return np.asarray(im, np.float32) / 255
    tri, bar, back_red, back_dark = poly(TRIANGLE), poly(BAR), poly(BACK_RED), poly(BACK_DARK)
    # the red: lit toward the top right, darker toward the bottom left (as the game's), the bar a little darker
    yy, xx = np.mgrid[0:N, 0:N] / N
    shade = 0.95 + 0.25 * np.clip(xx - yy + 0.5, 0, 1)
    # (behind the letters, below their cap line, the red is the game's dark red; the bar dark along its top half)
    behind = np.where(yy * 32 > LETTERS[1] - 0.5, 0.55, 1.0)
    bar_shade = np.where(yy * 32 < 28, 0.55, 1.0)
    # the letters, fitted to the game's ink box
    l, t, r, b = LETTERS
    f = ImageFont.truetype(FONT, 400)
    probe = Image.new('L', (1200, 600), 0); ImageDraw.Draw(probe).text((50, 500), 'GM', font=f, fill=255, anchor='ls')
    g = np.asarray(probe); ys, xs = np.nonzero(g > 127)
    gw, gh = xs.max() + 1 - xs.min(), 500 - ys.min()
    sx, sy = (r - l) * k / gw, (b - t) * k / gh
    glyph = probe.crop((xs.min(), ys.min(), xs.max() + 1, 500)).resize((max(1, int(gw * sx)), max(1, int(gh * sy))), Image.LANCZOS)
    letters = Image.new('L', (N, N), 0); letters.paste(glyph, (int(l * k), int(t * k)))
    if BOLD > 0: letters = letters.filter(ImageFilter.MaxFilter(2 * max(1, int(BOLD * k)) + 1))
    fill = np.asarray(letters, np.float32) / 255
    rad = max(1, int(OUTLINE * k))
    outline = np.asarray(letters.filter(ImageFilter.MaxFilter(2 * rad + 1)), np.float32) / 255
    # composite: red shape, then the outline, then the letters
    rgb = np.zeros((N, N, 3), np.float32); A = np.zeros((N, N), np.float32)
    def over(col, a):
        nonlocal rgb, A
        rgb = col * a[..., None] + rgb * (1 - a[..., None]); A = a + A * (1 - a)
    over(np.broadcast_to(dark, (N, N, 3)), back_dark)
    over(red[None, None, :] * 0.5, back_red)
    over(red[None, None, :] * shade[..., None], tri)
    over(red[None, None, :] * (shade * bar_shade)[..., None], bar)
    over(np.broadcast_to(dark, (N, N, 3)), outline)
    over(np.broadcast_to(white, (N, N, 3)), fill)
    out = np.dstack([np.where(A[..., None] > 1e-4, rgb / np.maximum(A[..., None], 1e-4), 0), A * 255])
    big = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
    pm = np.asarray(big, np.float32); pm[..., :3] *= pm[..., 3:4] / 255     # (premultiplied while shrunk: no dark fringes)
    small = np.stack([np.asarray(Image.fromarray(pm[..., i]).resize((px, px), Image.BOX)) for i in range(4)], -1)
    a = small[..., 3:4]
    small[..., :3] = np.where(a > 1e-3, small[..., :3] * 255 / np.maximum(a, 1e-3), 0)
    small[..., 3] = small[..., 3] * (alpha / 255)                          # (as see-through as the game's)
    return np.clip(small, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # (run isolated, -I: its own folder too)
    from textures import load
    from icons128 import enlarged
    p, _ = load(sys.argv[1])
    K = 4
    hd = enlarged(p, K).copy()
    hd[96 * K:128 * K, 96 * K:128 * K] = sign(p[96:128, 96:128], 32 * K)
    Image.fromarray(hd, 'RGBA').save(sys.argv[2])
    print(f'nameplate icons: {p.shape[1]}x{p.shape[0]} -> {hd.shape[1]}x{hd.shape[0]}, the GM sign drawn again')
