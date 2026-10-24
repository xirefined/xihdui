"""The small font in the top left of the "font    font" sheet (menus: the clock and map grid, the network panel, item
counts; the period and comma inside names). Each glyph is found as a box of ink (fill and its black outline) in
reading order and named from SMALL below. The game draws these with a texture rectangle around the box; hdui
recognises them by that rectangle containing the box.
usage: small_font.py <51.DAT> <out.json> [preview.png]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import sheet

REGION = (0, 0, 128, 128)         # x0, y0, x1, y1 in sheet texels
# the glyphs in reading order; private names for the symbols that are not ASCII
SMALL = (list('!"#$%&\'()*+,-./0123456789:;<=>?@ABCD') + ['â€¦'] + list('EFGHIJKLMNOPQRSTUVWXYZ[\\]^_`') +
         list('abcdefghijklmnopqrs') + ['Â©'] + list('tuvwxyz{') + ['cursor', '}', 'circle', 'triangle', 'square', 'cross'] +
         ['tiny' + d for d in '0123456789'] + ['|', '~'] + ['small' + d for d in '0123456789'])

def components(m):
    """4-connected components of a mask: a list of (top, left, bottom, right) boxes, exclusive bottom/right"""
    seen = np.zeros(m.shape, bool); out = []
    for y, x in zip(*np.nonzero(m)):
        if seen[y, x]: continue
        st = [(y, x)]; seen[y, x] = True; t, l, b, r = y, x, y, x
        while st:
            cy, cx = st.pop()
            t, l, b, r = min(t, cy), min(l, cx), max(b, cy), max(r, cx)
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < m.shape[0] and 0 <= nx < m.shape[1] and m[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; st.append((ny, nx))
        out.append((t, l, b + 1, r + 1))
    return out

def find(rgba):
    """glyph boxes in reading order: the fill (bright texels) of each glyph, its parts joined when they share
    columns (i, j, :, %), grown by the one-texel black outline"""
    x0, y0, x1, y1 = REGION
    r = rgba[y0:y1, x0:x1].astype(np.float32)
    fill = (r[..., 3] > 0) & (r[..., :3].mean(-1) > 100)
    rows = fill.any(axis=1)
    bands, y = [], 0
    while y < fill.shape[0]:
        if not rows[y]: y += 1; continue
        t = y
        while y < fill.shape[0] and rows[y]: y += 1
        bands.append((t, y))
    comps = components(fill)
    boxes = []
    for t, b in bands:
        cs = sorted([c for c in comps if t <= c[0] < b], key=lambda c: c[1])
        merged = []
        for c in cs:
            if merged and c[1] <= merged[-1][3]:         # shares or touches columns with the previous part: one glyph
                m = merged[-1]; merged[-1] = (min(m[0], c[0]), m[1], max(m[2], c[2]), max(m[3], c[3]))
            else:
                merged.append(c)
        for (ct, cl, cb, cr) in merged:
            boxes.append((cl - 1 + x0, ct - 1 + y0, cr - cl + 2, cb - ct + 2))
    # the ellipsis is three dots
    for i in range(len(boxes) - 2):
        a, b2, c = boxes[i:i + 3]
        if max(a[2], a[3], b2[2], b2[3], c[2], c[3]) <= 4 and a[1] == b2[1] == c[1]:
            boxes[i:i + 3] = [(a[0], a[1], c[0] + c[2] - a[0], a[3])]
            break
    # the double quote is two strokes side by side
    if len(boxes) > 2 and boxes[2][0] - (boxes[1][0] + boxes[1][2]) <= 0 and boxes[1][1] == boxes[2][1]:
        a, b2 = boxes[1], boxes.pop(2)
        boxes[1] = (a[0], a[1], b2[0] + b2[2] - a[0], max(a[3], b2[3]))
    return bands, boxes

if __name__ == '__main__':
    d, rgba = sheet(sys.argv[1])
    bands, boxes = find(rgba)
    print(f'{len(bands)} rows, {len(boxes)} glyphs (expected {len(SMALL)})')
    for t, b in bands: print('  row', t, b, sum(1 for bx in boxes if t <= bx[1] + 1 - REGION[1] < b))
    # each row's baseline: the most common bottom of the fills in it (descenders and symbols go below or above it)
    r = rgba.astype(np.float32)
    fillmask = (r[..., 3] > 0) & (r[..., :3].mean(-1) > 100)
    out = {}
    for name, bx in zip(SMALL, boxes):
        x, y, w, h = map(int, bx)
        band = next(i for i, (t, b) in enumerate(bands) if t <= y + 1 - REGION[1] < b)
        out[name] = dict(ink=[x, y, w, h], fill=[x + 1, y + 1, w - 2, h - 2], row=band,
                         mask=fillmask[y + 1:y + h - 1, x + 1:x + w - 1].astype(int).tolist())
    for i in range(len(bands)):
        bottoms = [g['fill'][1] + g['fill'][3] for g in out.values() if g['row'] == i]
        base = max(set(bottoms), key=bottoms.count)
        for g in out.values():
            if g['row'] == i: g['baseline'] = base
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    if len(sys.argv) > 3:
        x0, y0, x1, y1 = REGION; k = 8
        a = rgba[y0:y1, x0:x1].astype(np.float32)
        img = Image.fromarray((a[..., :3].mean(-1) * a[..., 3] / 0x88 + 60 * (1 - a[..., 3] / 0x88)).astype(np.uint8))
        img = img.resize((img.width * k, img.height * k), Image.NEAREST).convert('RGB')
        dr = ImageDraw.Draw(img)
        for name, bx in zip(SMALL, boxes):
            x, y, w, h = bx
            dr.rectangle([(x - x0) * k, (y - y0) * k, (x - x0 + w) * k - 1, (y - y0 + h) * k - 1], outline=(255, 60, 60))
            dr.text(((x - x0) * k + 1, (y - y0) * k - 9), name[:3], fill=(255, 255, 0))
        img.save(sys.argv[3])
