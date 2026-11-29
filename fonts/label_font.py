"""The title screen's button letters ("Select Character", "Accept", "Decline") on the game's 512x512 font sheet (the one
with the kana, read from a capture's saved texture): its rows of Latin letters, found as boxes of ink (fill and dark
outline) as title_font.py finds the window titles' letters, and named from ROWS. Same JSON as title_font.py (cells
in the sheet's own texels), so make_glyph_atlas.py --titles builds a glyph set from it.
usage: label_font.py <sheet.tex> <out.json> [preview.png]
       label_font.py --png <sheet.tex> <out.png>   (the sheet enlarged twice: what is not a letter, the kana, drawn
                                                   from it; the letters xihdui draws itself)"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import title_font
from textures import load

REGION = (0, 355, 512, 430)
ROWS = ['1234567890:-_/@abcdefghijklmnopqrst', 'uvwxyz!?ABCDEFGHIJKLMNOPQRSTUVWX', 'YZ,.']   # (row 3: its first letters)

LUM = 140
BANDS = [(359, 385), (385, 405), (405, 430)]        # the rows by where their letters' tops are (a descender, the y,
                                                     # touches the row below: no blank line between them)

def find(rgba):
    x0, y0, x1, y1 = REGION
    r = rgba[y0:y1, x0:x1].astype(np.float32)
    fill = (r[..., 3] > 0) & (r[..., :3].mean(-1) > LUM)   # (the bright core: neighbours' diagonals touch below it)
    comps = title_font.components(fill)
    rows = []
    for t, b in BANDS:
        cs = sorted([c for c in comps if t <= c[0] + y0 < b], key=lambda c: c[1])
        merged = []
        for c in cs:                                    # parts sharing columns (i, j, the colon, !, ?): one glyph
            small = lambda k: k[2] - k[0] <= 6               # (a dot: only it joins what it shares columns with)
            if merged and c[1] < merged[-1][3] and (small(c) or small(merged[-1])):
                m = merged[-1]; merged[-1] = (min(m[0], c[0]), min(m[1], c[1]), max(m[2], c[2]), max(m[3], c[3]))
            else:
                merged.append(c)
        rows.append([(cl - 1 + x0, ct - 1 + y0, cr - cl + 2, cb - ct + 2) for (ct, cl, cb, cr) in merged])
    return BANDS, rows, fill

if __name__ == '__main__' and sys.argv[1] == '--png':
    rgba, kind = load(sys.argv[2])
    im = Image.fromarray(rgba, 'RGBA')
    im.resize((im.width * 2, im.height * 2), Image.BICUBIC).save(sys.argv[3])
elif __name__ == '__main__':
    rgba, kind = load(sys.argv[1])
    bands, rows, fill = find(rgba)
    print(f'{len(bands)} rows:', [len(r) for r in rows], 'expected', [len(s) for s in ROWS], '(at least)')
    out = {}
    full = np.zeros(rgba.shape[:2], bool)
    full[REGION[1]:REGION[3], REGION[0]:REGION[2]] = fill
    for ri, (chars, boxes) in enumerate(zip(ROWS, rows)):
        if len(boxes) < len(chars) or (ri < 2 and len(boxes) != len(chars)): print('  row', ri, 'does not match: skipped'); continue
        for ch, (x, y, w, h) in zip(chars, boxes):
            out[ch] = dict(ink=[int(x), int(y), int(w), int(h)], fill=[int(x) + 1, int(y) + 1, int(w) - 2, int(h) - 2], row=ri,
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
        x0, y0, x1, y1 = REGION; k = 4
        a = rgba[y0:y1, x0:x1].astype(np.float32)
        al = np.clip(a[..., 3] * 2 / 255, 0, 1)
        img = Image.fromarray((a[..., :3].mean(-1) * al + 60 * (1 - al)).astype(np.uint8)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST).convert('RGB')
        dr = ImageDraw.Draw(img)
        for name, g in out.items():
            x, y, w, h = g['ink']
            dr.rectangle([(x - x0) * k, (y - y0) * k, (x - x0 + w) * k - 1, (y - y0 + h) * k - 1], outline=(255, 60, 60))
            dr.text(((x - x0) * k + 1, (y - y0) * k + 1), name[0], fill=(255, 255, 0))
        img.save(sys.argv[3])
