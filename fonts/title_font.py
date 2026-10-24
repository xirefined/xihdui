"""The window title letters ("Status", "Say", "Network") and the job and race abbreviations on the game's menu2fon
sheet (menu menu2fon in ROM/119/51.DAT, here read from a capture's saved texture). Each glyph is found as a box of
ink (fill and its dark outline), row by row, and named from ROWS: the titles' alphabet as plain letters, the
abbreviations' letters as <letter>@<x>,<y> (each word's letters are drawn on the sheet once). Same JSON as
small_font.py, so small_render.py and fit_small.py work on it.
usage: title_font.py <menu2fon.tex> <out.json> [preview.png]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from small_font import components
from textures import load

REGION = (0, 160, 256, 224)
ROWS = ['ABCDEFGHIJKLMNOPQRSTUVWX', 'YZabcdefghijklmnopqrstuvwxyz',
        'WARMNKWHMBLMRDMTHFPLDDRKBSTBRD', 'RNGSAMNINDRGSMN0123456789',
        'HumElvTarGalMit/SanBasWin[]', 'BLUCORPUPDNCSCHäéüßGEORUN']

def find(rgba):
    x0, y0, x1, y1 = REGION
    r = rgba[y0:y1, x0:x1].astype(np.float32)
    fill = (r[..., 3] > 0) & (r[..., :3].mean(-1) > 100)
    occ = fill.any(axis=1)
    bands, y = [], 0
    while y < fill.shape[0]:
        if not occ[y]: y += 1; continue
        t = y
        while y < fill.shape[0] and occ[y]: y += 1
        bands.append((t, y))
    comps = components(fill)
    rows = []
    for t, b in bands:
        cs = sorted([c for c in comps if t <= c[0] < b], key=lambda c: c[1])
        merged = []
        for c in cs:                                    # parts sharing columns (i, j, the umlauts' dots): one glyph
            if merged and (c[1] < merged[-1][3] or (c[1] == merged[-1][3] and c[3] - merged[-1][1] <= 12)):   # touching: if one glyph wide
                m = merged[-1]; merged[-1] = (min(m[0], c[0]), m[1], max(m[2], c[2]), max(m[3], c[3]))
            else:
                merged.append(c)
        rows.append([(cl - 1 + x0, ct - 1 + y0, cr - cl + 2, cb - ct + 2) for (ct, cl, cb, cr) in merged])
    return bands, rows, fill

if __name__ == '__main__':
    rgba, kind = load(sys.argv[1])
    bands, rows, fill = find(rgba)
    print(f'{len(bands)} rows:', [len(r) for r in rows], 'expected', [len(s) for s in ROWS])
    out = {}
    full = np.zeros(rgba.shape[:2], bool)
    full[REGION[1]:REGION[3], REGION[0]:REGION[2]] = fill
    for ri, (chars, boxes) in enumerate(zip(ROWS, rows)):
        if len(chars) != len(boxes): print('  row', ri, 'does not match: skipped'); continue
        for ch, (x, y, w, h) in zip(chars, boxes):
            name = ch if ri < 2 else f'{ch}@{x},{y}'
            out[name] = dict(ink=[int(x), int(y), int(w), int(h)], fill=[int(x) + 1, int(y) + 1, int(w) - 2, int(h) - 2], row=ri,
                             mask=full[y + 1:y + h - 1, x + 1:x + w - 1].astype(int).tolist())
    for ri in range(len(ROWS)):                         # each row's baseline: the most common bottom of its fills
        bottoms = [g['fill'][1] + g['fill'][3] for g in out.values() if g['row'] == ri]
        if not bottoms: continue
        base = max(set(bottoms), key=bottoms.count)
        for g in out.values():
            if g['row'] == ri: g['baseline'] = base
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(out), 'glyphs ->', sys.argv[2])
    if len(sys.argv) > 3:
        x0, y0, x1, y1 = REGION; k = 6
        a = rgba[y0:y1, x0:x1].astype(np.float32)
        al = np.clip(a[..., 3] * 2 / 255, 0, 1)
        img = Image.fromarray((a[..., :3].mean(-1) * al + 60 * (1 - al)).astype(np.uint8)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST).convert('RGB')
        dr = ImageDraw.Draw(img)
        for name, g in out.items():
            x, y, w, h = g['ink']
            dr.rectangle([(x - x0) * k, (y - y0) * k, (x - x0 + w) * k - 1, (y - y0 + h) * k - 1], outline=(255, 60, 60))
            dr.text(((x - x0) * k + 1, (y - y0) * k + 1), name[0], fill=(255, 255, 0))
        img.save(sys.argv[3])
