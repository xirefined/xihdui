"""The green "!" of the menus' OK and Take buttons (the bars' sheet, texels 1-8 x 18-30), its shape found as the question mark's
was (docs\CG_ICONS.md): of 435 fonts' "!", each placed, slanted and emboldened to score best on the game's texels, the heavy serif
ones slanted by 8 degrees are by far the nearest, Times New Roman Bold among them (the game's "?" is Times New Roman). Its own
curve for the stem, slanted; the dot an oval, slanted with it, as the game's, a clear gap between them. Flat, as the game's is.
Makes ui\art\exclaim.png: how much of each point is inside, 32 a texel, texels 0-9 x 17-31 (kept in the repository: run again only
to change it). The red "-" of Cancel and Drop beside it is drawn in ui\hud.py, its ends at the same slant.
usage: exclaim.py <timesbd.ttf> <out.png>"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# fitted to the game's texels: the stem's left, top, width, height; the slant (texels over 11.5 tall, about the line 29.5); the dot
X, Y, W, H, SLANT, CX, CY, RX, RY = 1.58, 17.94, 5.02, 8.52, 1.59, 3.88, 27.61, 2.50, 1.71
END = 25.5                                          # where the stem is cut: a clear gap above the dot
S, SS = 32, 4

if __name__ == '__main__':
    f = ImageFont.truetype(sys.argv[1], 1600); b = f.getbbox('!')
    im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), '!', fill=255, font=f)
    m = np.asarray(im) > 127; rows = np.nonzero(m.any(1))[0]; m = m[rows[0]:rows[-1] + 1]
    gap = np.nonzero(~m.any(1))[0][0]; m = m[:gap]; cols = np.nonzero(m.any(0))[0]; m = m[:, cols[0]:cols[-1] + 1]   # (the stem alone)
    yy, xx = np.mgrid[0:14 * S * SS, 0:9 * S * SS]; py, px = 17 + (yy + .5) / (S * SS), (xx + .5) / (S * SS)
    sx = px - SLANT * (29.5 - py) / 11.5
    u, v = np.floor((sx - X) / W * m.shape[1]).astype(int), np.floor((py - Y) / H * m.shape[0]).astype(int)
    ok = (u >= 0) & (v >= 0) & (u < m.shape[1]) & (v < m.shape[0]); o = np.zeros(px.shape, bool); o[ok] = m[v[ok], u[ok]]; o &= py < END
    o |= ((sx - CX) / RX) ** 2 + ((py - CY) / RY) ** 2 < 1
    c = o.astype(np.float32).reshape(14 * S, SS, 9 * S, SS).mean((1, 3))
    Image.fromarray((c * 255).round().astype(np.uint8)).save(sys.argv[2])
    print('the green !:', c.shape)
