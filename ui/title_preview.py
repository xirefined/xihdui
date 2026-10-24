"""Window titles composed as the game draws them (each letter's cell after the last, overlapping by a texel, over a
title line), from the game's sheet and from ours, side by side: to check letter spacing and the line around them.
usage: title_preview.py <menu2fon.tex> <hd menu2fon.png> <title_font.json> <out.png> [word ...]"""
import json, os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

K = 4
def compose(sheet, k, S, word):
    """sheet: RGBA float at k px per texel; returns the word over a line, 4 screen px per texel"""
    cells = [S[c]['ink'] for c in word if c in S]
    W = sum(c[2] - 1 for c in cells) + 40; H = 16
    bg = np.zeros((H * K, W * K, 3), np.float32) + np.array([0.16, 0.16, 0.3])
    line_y = 7
    bg[line_y * K:(line_y + 2) * K, :] = np.array([0.75, 0.72, 0.95])    # the title line, under the whole title
    x = 20
    for (ix, iy, iw, ih) in cells:
        cell = sheet[iy * k:(iy + ih) * k, ix * k:(ix + iw) * k]
        cell = np.asarray(Image.fromarray((cell * 255).astype(np.uint8), 'RGBA').resize((iw * K, ih * K), Image.BILINEAR), np.float32) / 255
        a = np.clip(cell[..., 3:4] * 255 / 128, 0, 1)
        y0 = 2
        reg = bg[y0 * K:(y0 + ih) * K, x * K:(x + iw) * K]
        reg[:] = reg * (1 - a) + cell[..., :3] * a
        x += iw - 1
    return bg

if __name__ == '__main__':
    p, kind = load(sys.argv[1])
    hd = np.asarray(Image.open(sys.argv[2]).convert('RGBA'), np.float32) / 255
    S = json.load(open(sys.argv[3], encoding='utf-8'))
    words = sys.argv[5:] or ['Commands', 'Network', 'Status', 'Solo', 'Help', 'Party']
    rows = []
    for w in words:
        a = compose(p.astype(np.float32) / 255, 1, S, w); b = compose(hd, K, S, w)
        rows.append(np.concatenate([a, np.zeros((a.shape[0], 8, 3)), b], 1))
    Wm = max(r.shape[1] for r in rows)
    out = np.concatenate([np.pad(r, ((0, 6), (0, Wm - r.shape[1]), (0, 0))) for r in rows], 0)
    Image.fromarray((out.clip(0, 1) * 255).astype(np.uint8)).save(sys.argv[4])
