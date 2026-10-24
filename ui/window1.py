"""Window type 1 in HD.
  background  the game's 128x128 stripes (2 texels light, 2 dark), which it draws at half size on the menu canvas:
              repeated exactly at K texels per texel, so every mip level down to the size it is drawn at keeps hard,
              even stripes (smoothing the game's own copy blurs them into bands)
  lines       the frame's thin lines (the sides; the title lines are ui\\lines.py's): crisp at K times, their exact
              width and an anti-aliased edge, their shade across them a smooth curve
usage: window1.py <out folder> background:<bg.tex> [lines:<piece.tex> ...]   (writes <name>.png per texture)"""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
sys.path.insert(0, here)
from textures import load
import lines

K = 8

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for arg in sys.argv[2:]:
        kind, path = arg.split(':', 1)
        p, fmt = load(path)
        name = os.path.splitext(os.path.basename(path))[0]
        if kind == 'background':
            hd = np.repeat(np.repeat(p, K, 0), K, 1)
        else:
            lines.K = K
            hd = lines.soft(p)
        Image.fromarray(hd, 'RGBA').save(os.path.join(out, name + '.png'))
        print(name, kind, p.shape[1], 'x', p.shape[0], fmt, '->', hd.shape[1], 'x', hd.shape[0])
