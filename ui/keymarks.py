"""The software keyboard's key icons, drawn: Backspace's arrow, Enter's, Tab's, and the list key's page (a frame, and
the lines in it, two cells the game draws over each other), on the text-input sheet (wordtool, 256x256) at its HD scale.
Their proportions are the game's; what the shapes are (a solid arrowhead on a line, a page with three lines) is plain in
PlayOnline's own keyboard, the same one drawn larger. One even white, as the letters beside them. The DLL draws these
cells solid over a soft shadow (key_icon, dll\\xh\\rows.c: the same cells), and the page and its lines as bars on whole
pixels, all as thick (list_icon): these cells are what shows without that (the shading not even).
usage: keymarks.py <wordtool.png> <out.png>   (the build calls draw)"""
import sys
import numpy as np
from PIL import Image, ImageDraw

LUM = 255                                          # (white, as the letters: drawn solid, not added to the key as the game's are)
SS = 8
CELLS = dict(back=(213, 247, 12, 6), enter=(226, 247, 13, 6), tab=(234, 221, 15, 7), page=(206, 130, 10, 10), lines=(232, 88, 7, 8))

def head(tip, cy, length, half):
    """an arrowhead, its point at tip (pointing right when length is negative)"""
    return [(tip, cy), (tip + length, cy - half), (tip + length, cy + half)]
def box(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def shapes():
    """{cell: polygons}, in the cell's own texels"""
    v = 3.8 / 4.57                                 # (the page is drawn a fifth taller than its cell: its lines across as thick as those down)
    return {
        'back': [head(0.3, 3, 3.9, 3), box(3.9, 2, 11.9, 4)],
        # (a little lower in its cell than Backspace's, so its hook has room to rise)
        'enter': [head(0.3, 3.2, 3.9, 2.75), box(3.9, 2.2, 12.2, 4.2), box(10.2, 0.05, 12.2, 4.2)],
        'tab': [head(13.1, 3.5, -3.4, 3), box(0.2, 2.925, 10, 4.075), box(13.1, 0.1, 14.85, 6.9)],
        'page': [box(0, 0, 10, v), box(0, 10 - v, 10, 10), box(0, 0, 1, 10), box(9, 0, 10, 10)],
        'lines': [box(0.6, y - 0.5, 5.5, y + 0.5) for y in (1.25, 4.0, 6.75)],   # (joined to the page's right side; the gaps down the page equal)
    }

def draw(sheet):
    """the HD sheet (RGBA array) with the icons in their cells"""
    k = sheet.shape[1] // 256; out = sheet.copy()
    for n, polys in shapes().items():
        x, y, w, h = CELLS[n]; im = Image.new('L', (w * k * SS, h * k * SS)); d = ImageDraw.Draw(im)
        for p in polys: d.polygon([(a * k * SS, b * k * SS) for a, b in p], fill=255)
        a = np.asarray(im.resize((w * k, h * k), Image.BOX)); c = np.full(a.shape + (4,), LUM, np.uint8); c[..., 3] = a
        out[y * k:(y + h) * k, x * k:(x + w) * k] = c
    return out

if __name__ == '__main__':
    Image.fromarray(draw(np.asarray(Image.open(sys.argv[1]).convert('RGBA')))).save(sys.argv[2])
