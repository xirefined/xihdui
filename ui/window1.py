"""Window type 1 in HD: its background (horizontal stripes) and its frame pieces (straight lines). They are drawn
from 32x32 and 128x128 textures stretched across the window, so at 4K the stripes and lines go soft; being axis-aligned
pixel art, each texel repeated 4x4 is their exact HD form (and the mip chain keeps them smooth when drawn smaller).
usage: window1.py <ref folder> <out folder>   (ref: background.tex, hframe.tex, vframe.tex, corner.tex from a capture)"""
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load

K = 4
if __name__ == '__main__':
    ref, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    for name in ('background', 'hframe', 'vframe', 'corner'):
        p, kind = load(os.path.join(ref, name + '.tex'))
        hd = np.repeat(np.repeat(p, K, 0), K, 1)
        Image.fromarray(hd, 'RGBA').save(os.path.join(out, name + '.png'))
        print(name, p.shape[1], 'x', p.shape[0], kind, '->', hd.shape[1], 'x', hd.shape[0])
