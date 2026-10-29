"""The character list's information font (World, Race, Job, the name: a brush script, MistralMN) on the game's
256x256 sheet (with the race names and the female and male signs): its three rows of letters and digits, each split
where a column of the row is empty (its thin strokes break into pieces at this size, so not by connected ink), and
named from ROWS. Same JSON as title_font.py (cells in the sheet's texels: the ink's box and a texel round it), so
make_glyph_atlas.py --titles builds a glyph set from it.
usage: charinfo_font.py <sheet.tex> <out.json> [preview.png]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load

# each row: its letters' band (tops to their baseline and descenders) and its letters in order
ROWS = [((139, 153), '0123456789ABCDEFGHIJKLM'), ((155, 173), 'NOPQRSTUVWXYZabcdefghijk'), ((171, 189), 'lmnopqrstuvwxyz')]
# and the row of the character creator's stats above them, each a picture of a whole word (gaps of 3 or more between):
# the game draws STR, DEX, AGI and INT, and the colon, from it (VIT, MND and CHR in letters: the row's are the old STA,
# WIS and CHA); glyphs of their own, written whole
WORDS = ((123, 137), ['STR', 'DEX', 'STA', 'AGI', 'WIS', 'INT', 'CHA', ':'])

def find_words(ink):
    (y0, y1), names = WORDS
    band = ink[y0:y1]
    xs = np.nonzero(band.any(axis=0))[0]
    runs, s, p = [], xs[0], xs[0]
    for x in xs[1:]:
        if x - p > 2: runs.append((s, p)); s = x
        p = x
    runs.append((s, p))
    if len(runs) != len(names): return []
    out = []
    for name, (s, e) in zip(names, runs):
        ys = np.nonzero(band[:, s:e + 1].any(axis=1))[0]
        out.append((name, (int(s), y0 + int(ys.min()), int(e - s + 1), int(ys.max() - ys.min() + 1))))
    return out

def find(rgba):
    ink = rgba[..., 3] > 40
    out = []
    for (y0, y1), chars in ROWS:
        band = ink[y0:y1].copy()
        if y0 > 155:                                   # (row 3's band starts within row 2's descenders: only what
            band[:2] &= False                          #  starts in it)
        cols = band.any(axis=0)
        boxes, x = [], 0
        while x < band.shape[1]:
            if not cols[x]: x += 1; continue
            s = x
            while x < band.shape[1] and cols[x]: x += 1
            occ = band[:, s:x].any(axis=1)
            # (the next row's tall letters reach up into this band: a piece below an empty row that starts where
            # the next row does is not this letter's; an i's dot, above an empty row, is)
            nxt = next((b0 for (b0, b1), c in ROWS if b0 > y0), None)
            keep = occ.copy()
            if nxt is not None:
                r = nxt - 1 - y0
                while r < len(occ) and r > 0 and occ[r] and occ[r - 1]: r -= 1       # (to the piece's top)
                if 0 < r < len(occ) and not occ[r - 1] and r >= nxt - y0 - 3: keep[r:] = False   # (a piece starting there)
            ys = np.nonzero(keep)[0]
            if not len(ys): continue                                              # (only the next row's)
            boxes.append((s, y0 + ys.min(), x - s, ys.max() - ys.min() + 1))
        out.append((chars, boxes))
    return out, ink

if __name__ == '__main__':
    rgba, kind = load(sys.argv[1])
    rows, ink = find(rgba)
    print('rows:', [len(b) for c, b in rows], 'expected', [len(c) for c, b in rows], '(at least)')
    glyphs = {}
    for ri, (chars, boxes) in enumerate(rows):
        if len(boxes) < len(chars): print('  row', ri, 'does not match: skipped'); continue
        for ch, (x, y, w, h) in zip(chars, boxes):
            glyphs[ch] = dict(ink=[int(x) - 1, int(y) - 1, int(w) + 2, int(h) + 2], fill=[int(x), int(y), int(w), int(h)], row=ri,
                              mask=ink[y:y + h, x:x + w].astype(int).tolist())
    words = find_words(ink)
    if not words: print('  the stats row does not match: skipped')
    for name, (x, y, w, h) in words:
        glyphs[name] = dict(ink=[x - 1, y - 1, w + 2, h + 2], fill=[x, y, w, h], row=len(rows), word=len(name) > 1,
                            mask=ink[y:y + h, x:x + w].astype(int).tolist())
    for ri in range(len(rows) + 1):                    # each row's baseline: the most common bottom of its letters
        bottoms = [g['fill'][1] + g['fill'][3] for g in glyphs.values() if g['row'] == ri]
        if not bottoms: continue
        base = max(set(bottoms), key=bottoms.count)
        for g in glyphs.values():
            if g['row'] == ri: g['baseline'] = base
    json.dump(glyphs, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(glyphs), 'glyphs ->', sys.argv[2])
    if len(sys.argv) > 3:
        k = 5
        a = rgba[130:195].astype(np.float32)
        img = Image.fromarray((a[..., :3].mean(-1) * (a[..., 3] / 255) + 40 * (1 - a[..., 3] / 255)).astype(np.uint8)).resize((256 * k, 65 * k), Image.NEAREST).convert('RGB')
        dr = ImageDraw.Draw(img)
        for name, g in glyphs.items():
            x, y, w, h = g['fill']
            dr.rectangle([x * k, (y - 130) * k, (x + w) * k - 1, (y - 130 + h) * k - 1], outline=(255, 60, 60))
            dr.text((x * k + 1, (y - 130) * k + 1), name, fill=(255, 255, 0))
        img.save(sys.argv[3])
