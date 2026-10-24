"""Cut the big damage digits 0-9 and 'Miss!' (upper-right of the "font font" sheet in ROM/119/51.DAT) into a
glyphs.json in the same format as ../measure.py writes, so a fit_fonts-style fitter can score fonts against them.
Fill = bright interior (gradient white->grey), ink = fill + dark outline.
usage: dmg_glyphs.py <51.DAT> <out dir>"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ffxitex import decode  # noqa: E402

d = open(sys.argv[1], 'rb').read()
_, rgba, _ = decode(d, d.find(b'\xa1font    font    '))
a = rgba[..., 3] / rgba[..., 3].max()
lum = rgba[..., :3].mean(2) / 255
reg = (slice(0, 110), slice(128, 256))
ink = (a > 0.5)
ink[:, :128] = False; ink[110:] = False

def components(m):
    lab = np.zeros(m.shape, int); n = 0
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]: continue
        n += 1; st = [(y, x)]; lab[y, x] = n
        while st:
            cy, cx = st.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not lab[yy, xx]:
                        lab[yy, xx] = n; st.append((yy, xx))
    boxes = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) > 15: boxes.append((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return boxes

ordered = []
for y0, y1 in ((0, 38), (38, 75), (75, 107)):   # three bands: 0-4, 5-9, Miss!
    band = np.zeros_like(ink); band[y0:y1] = ink[y0:y1]
    ordered += sorted(components(band))
print(len(ordered), ordered)
names = list('0123456789') + ['Miss!']
glyphs = {}
if len(ordered) == 11:
    for ch, (x0, y0, x1, y1) in zip(names, ordered):
        sl = (slice(y0, y1), slice(x0, x1))
        glyphs[ch] = dict(cell=[int(x0), int(y0), int(x1 - x0), int(y1 - y0)], alpha=a[sl].round(3).tolist(), lum=lum[sl].round(3).tolist(),
                          fill=((a[sl] > .5) & (lum[sl] > .55)).astype(int).tolist(), ink=(a[sl] > .5).astype(int).tolist())
    os.makedirs(sys.argv[2], exist_ok=True)
    json.dump(glyphs, open(os.path.join(sys.argv[2], 'glyphs.json'), 'w'))
    for ch in names:
        f = np.array(glyphs[ch]['fill']); ys = np.nonzero(f.any(1))[0]
        print(ch, glyphs[ch]['cell'], 'fill height', ys.max() - ys.min() + 1)
