"""The green "!" of the menus' OK and Take buttons (the bars' sheet, texels 1-8 x 18-30), its shape found as the question mark's
was (docs\\CG_ICONS.md). The game's texture keeps each of its texels black, half or full green, so a shape is its shape when the
part of every texel it covers is stored as the game's is. Of the fonts' "!", slanted, the heavy serif ones do, once the dot (an
oval) has its own tilt: Bodoni, Latin, Garamond and Times New Roman bold, 0 texels of 84 differing; the pixels cannot tell them
apart. Times New Roman Bold (a little emboldened) is used, the game's "?" being Times New Roman. Flat, as the game's: its
half-green texels are only its edge. The stem is cut where the game's gap is.
Makes ui\art\\exclaim.png: how much of each point is inside, 32 a texel, texels 0-9 x 17-31 (kept in the repository: run again only
to change it). The red "-" of Cancel and Drop beside it is drawn in ui\\hud.py.
usage: exclaim.py <timesbd.ttf> <out.png>"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# fitted to the game's texels: the stem's left, top, width, height, slant (texels over 11.5 tall, about the line 29.5) and where it
# is cut; the dot's middle, half width, half height, tilt; how much the stem is emboldened (of the font's height)
X, Y, W, H, SLANT, END = 1.677, 17.910, 4.728, 7.864, 1.570, 25.273
CX, CY, RX, RY, TILT = 4.123, 27.535, 2.470, 1.783, 0.295
BOLD = 5 / 220
S, SS, EM = 32, 4, 1760

if __name__ == '__main__':
    sw = round(BOLD * EM); f = ImageFont.truetype(sys.argv[1], EM); b = f.getbbox('!', stroke_width=sw)
    im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), '!', fill=255, font=f, stroke_width=sw)
    m = np.asarray(im) > 127; rows = np.nonzero(m.any(1))[0]; m = m[rows[0]:rows[-1] + 1]
    gap = np.nonzero(~m.any(1))[0][0]; m = m[:gap]; cols = np.nonzero(m.any(0))[0]; m = m[:, cols[0]:cols[-1] + 1]   # (the stem alone)
    yy, xx = np.mgrid[0:14 * S * SS, 0:9 * S * SS]; py, px = 17 + (yy + .5) / (S * SS), (xx + .5) / (S * SS)
    sx = px - SLANT * (29.5 - py) / 11.5
    u, v = np.floor((sx - X) / W * m.shape[1]).astype(int), np.floor((py - Y) / H * m.shape[0]).astype(int)
    ok = (u >= 0) & (v >= 0) & (u < m.shape[1]) & (v < m.shape[0]) & (py < END); o = np.zeros(px.shape, bool); o[ok] = m[v[ok], u[ok]]
    o |= ((px - CX - TILT * (CY - py)) / RX) ** 2 + ((py - CY) / RY) ** 2 < 1
    c = o.astype(np.float32).reshape(14 * S, SS, 9 * S, SS).mean((1, 3))
    Image.fromarray((c * 255).round().astype(np.uint8)).save(sys.argv[2])
    print('the green !:', c.shape)
