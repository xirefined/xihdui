"""Anything the game draws stretched: for every textured screen-space quad in a capture, the screen pixels per
texel across and down; where they differ, the image is drawn wider (or taller) than its texture. Grouped by texture
and render target, with an example quad, most stretched first.
usage: stretch.py <capture.txt> [...]"""
import sys
import numpy as np
from collections import defaultdict

rows = defaultdict(list)
for cap in sys.argv[1:]:
    tex, rt = None, None
    for line in open(cap):
        f = line.split()
        if not f: continue
        if f[0] == 'G': rt = f[1] + 'x' + f[2]
        elif f[0] == 'T' and f[1] == '0': tex = (f[2], f[3] + 'x' + f[4])
        elif f[0] == 'U' and tex and int(f[3]) == 28 and int(f[4]) & 0xE == 4 and len(f) >= 6 + 28 and f[1] == '5':
            v = np.array([int(x, 16) for x in f[6:6 + 28]], np.uint32).view(np.float32).reshape(4, 7)
            tw, th = map(int, tex[1].split('x'))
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
