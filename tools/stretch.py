"""Anything the game draws stretched: for every textured screen-space quad in a capture, the screen pixels per
texel across and down; where they differ, the image is drawn wider (or taller) than its texture. Grouped by texture
and render target, with an example quad, most stretched first.
usage: stretch.py <capture.txt> [...]"""
import os, sys
import numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capfile

rows = defaultdict(list)
for cap in sys.argv[1:]:
    for d in capfile.draws(cap)[0]:
        if d['prim'] == 5 and d['v'] is not None and d['n'] >= 4:
            v = d['v'][:4]
            rt = '%dx%d' % d['rt'] if d['rt'] else None
            tex = (d['tex'][0], '%dx%d' % d['tex'][1:3])
            tw, th = d['tex'][1:3]
            if tw == 0: continue
            dx, dy = v[3, 0] - v[0, 0], v[3, 1] - v[0, 1]
            du, dv = (v[3, 5] - v[0, 5]) * tw, (v[3, 6] - v[0, 6]) * th
            if abs(du) < 2 or abs(dv) < 2 or abs(dx) < 2 or abs(dy) < 2: continue
            sx, sy = abs(dx / du), abs(dy / dv)
            rows[(rt, tex[0], tex[1])].append((sx / sy, sx, sy, v[0, 0], v[0, 1], dx, dy, du, dv))
out = []
for k, r in rows.items():
    a = np.array([x[0] for x in r])
    med = float(np.median(a))
    out.append((abs(np.log(med)), k, med, len(r), r[len(r) // 2]))
for score, k, med, n, ex in sorted(out, reverse=True)[:40]:
    flag = '  <-- stretched' if score > 0.06 else ''
    print(f'{k[0]:>10} tex {k[1]} {k[2]:>9}: across/down {med:.3f} over {n} quads; e.g. at {ex[3]:.0f},{ex[4]:.0f} '
          f'{ex[5]:.0f}x{ex[6]:.0f} px from {abs(ex[7]):.0f}x{abs(ex[8]):.0f} texels{flag}')
