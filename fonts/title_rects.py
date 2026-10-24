"""The rectangles the game really draws each window title letter from, collected from captures (/hdui capture). The
game's rectangles are often tighter than a letter's ink and vary from window to window, so a redrawn letter must sit
inside the part every one of them shows: their intersection, per letter.
usage: title_rects.py <title_font.json> <out.json> <capture.txt> [<capture.txt> ...]"""
import json, sys
import numpy as np

S = json.load(open(sys.argv[1], encoding='utf-8'))
seen = {}
for cap in sys.argv[3:]:
    tex, rt = None, None
    for line in open(cap):
        f = line.split()
        if not f: continue
        if f[0] == 'G': rt = f[1]
        elif f[0] == 'T' and f[1] == '0': tex = (f[3], f[4], f[6])
        elif f[0] == 'U' and rt != '3840' and tex == ('256', '256', '0') and int(f[3]) == 28 and len(f) >= 6 + 28:
            v = np.array([int(x, 16) for x in f[6:6 + 28]], np.uint32).view(np.float32).reshape(4, 7)
            x, y = round(v[0, 5] * 256), round(v[0, 6] * 256)
            w, h = round((v[3, 5] - v[0, 5]) * 256), round((v[3, 6] - v[0, 6]) * 256)
            if not (150 <= y <= 190 and 0 < w < 16 and 0 < h < 16): continue
            for k, g in S.items():
                if len(k) != 1: continue
                fx, fy, fw, fh = g['fill']
                # the rectangle covers most of this letter's fill (the game sometimes leaves its outline out)
                ox = min(x + w, fx + fw) - max(x, fx); oy = min(y + h, fy + fh) - max(y, fy)
                if ox >= fw - 2 and oy >= fh - 2 and ox > 0 and oy > 0:
                    seen.setdefault(k, []).append((x, y, w, h))
out = {}
for k, rs in seen.items():
    x0 = max(r[0] for r in rs); y0 = max(r[1] for r in rs)
    x1 = min(r[0] + r[2] for r in rs); y1 = min(r[1] + r[3] for r in rs)
    common = max(set(rs), key=rs.count)            # the box drawn most often: titles look right there
    out[k] = dict(always=[x0, y0, x1 - x0, y1 - y0], common=list(common), seen=len(rs))
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), indent=0)
print(len(out), 'letters seen in', len(sys.argv) - 3, 'captures ->', sys.argv[2])
