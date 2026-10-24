"""Measure FFXI's nameplate glyphs (the lower half of the "font font" sheet): fill vs outline, outline
thickness, slant, stem widths, cap and x-heights. Writes glyphs.json (char -> cell + masks) for later steps.
usage: measure.py <51.DAT> <out folder>"""
import json, os, struct, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
CHARS = '0123456789AB' 'CDEFGHIJKLMN' 'OPQRSTUVWXY' 'Zabcdefghijklm' 'nopqrstuvwxyz'
EXTRA = {'/': (0, 131, 16, 23), 'û': (187, 107, 19, 23), 'é': (207, 107, 19, 23), '©': (227, 107, 23, 24)}

def sheet(dat):
    d = open(dat, 'rb').read()
    t = d.find(b'\xa1font    font    ')
    start, size = t + 17 + 40 + 12, struct.unpack_from('<I', d, t + 17 + 44)[0]
    blocks = np.frombuffer(d[start:start + size], dtype=np.uint8).reshape(64, 64, 16)
    rgba = np.zeros((256, 256, 4), np.float32)
    for by in range(64):
        for bx in range(64):
            b = blocks[by, bx]
            alpha = b[:8]; c0, c1 = struct.unpack_from('<HH', bytes(b[8:12])); bits = struct.unpack_from('<I', bytes(b[12:16]))[0]
            def rgb(c): return np.array([((c >> 11) & 31) * 255 / 31, ((c >> 5) & 63) * 255 / 63, (c & 31) * 255 / 31])
            p0, p1 = rgb(c0), rgb(c1); pal = [p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3]
            for i in range(16):
                y, x = by * 4 + i // 4, bx * 4 + i % 4
                rgba[y, x, :3] = pal[(bits >> (2 * i)) & 3]
                rgba[y, x, 3] = ((alpha[i // 2] >> (4 * (i & 1))) & 15) * 17
    return d, rgba

def cells(d):
    name = b'font    font    '
    out, p = [], 0
    while True:
        j = d.find(name, p)
        if j < 0: break
        p = j + 1
        b = d[j + 16:j + 16 + 25]
        if len(b) == 25 and b[0] == 1:
            tw, th, tx, ty = struct.unpack_from('<12h', b, 1)[8:12]
            if ty >= 128 and tw <= 20 and 0 < th <= 27 and tx + tw <= 256: out.append((tx, ty, tw, th))
    rows = {}
    for c in out: rows.setdefault(c[1] if c[1] != 231 else 227, []).append(c)
    ordered = [c for y in sorted(rows) for c in sorted(rows[y])]
    return ordered

def main():
    d, rgba = sheet(sys.argv[1])
    out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    cs = cells(d)
    assert len(cs) == len(CHARS), (len(cs), len(CHARS))
    amax = rgba[..., 3].max()
    a = rgba[..., 3] / amax                      # 0..1 coverage (FFXI: 0x88 = opaque here)
    lum = rgba[..., :3].mean(axis=2) / 255.0
    fill = (a > 0.5) & (lum > 0.6)               # the white letter
    ink = a > 0.5                                # letter + outline
    glyphs = {}
    for ch, (x, y, w, h) in zip(CHARS, cs):
        glyphs[ch] = dict(cell=[x, y, w, h], fill=fill[y:y + h, x:x + w].astype(int).tolist(), ink=ink[y:y + h, x:x + w].astype(int).tolist(),
                          alpha=(a[y:y + h, x:x + w]).round(3).tolist(), lum=lum[y:y + h, x:x + w].round(3).tolist())
    # the same font's extra glyphs: three above the nameplate rows, and '/', which only other record types reference
    for ch, (x, y, w, h) in EXTRA.items():
        glyphs[ch] = dict(cell=[x, y, w, h], fill=fill[y:y + h, x:x + w].astype(int).tolist(), ink=ink[y:y + h, x:x + w].astype(int).tolist(),
                          alpha=(a[y:y + h, x:x + w]).round(3).tolist(), lum=lum[y:y + h, x:x + w].round(3).tolist())
    json.dump(glyphs, open(os.path.join(out, 'glyphs.json'), 'w'))
    def bbox(m):
        ys, xs = np.nonzero(m)
        return (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None
    def G(ch, k='fill'): return np.array(glyphs[ch][k])
    # heights (fill)
    cap = [bbox(G(c))[3] - bbox(G(c))[1] + 1 for c in 'EHIL']
    xh = [bbox(G(c))[3] - bbox(G(c))[1] + 1 for c in 'xzuvw']
    asc = [bbox(G(c))[3] - bbox(G(c))[1] + 1 for c in 'bdhkl']
    print('fill cap height', cap, 'x-height', xh, 'ascender', asc)
    # slant: centre of the fill per row in straight stems
    slopes = []
    for c in 'Il1':
        m = G(c); rows = [(yy, np.nonzero(m[yy])[0].mean()) for yy in range(m.shape[0]) if m[yy].any()]
        ys = np.array([r[0] for r in rows]); xs = np.array([r[1] for r in rows])
        k = np.polyfit(ys, xs, 1)[0]; slopes.append(-k)
    sl = float(np.mean(slopes))
    print('slant dx/dy per stem', [round(s, 3) for s in slopes], '-> %.1f degrees' % np.degrees(np.arctan(sl)))
    # stem widths and outline thickness from horizontal runs through the stems' middle rows
    stem, outl = [], []
    for c in 'IlHT':
        f, k = G(c), G(c, 'ink')
        for yy in range(f.shape[0] // 3, 2 * f.shape[0] // 3):
            fr = np.nonzero(f[yy])[0]; kr = np.nonzero(k[yy])[0]
            if len(fr) and c in 'Il':
                stem.append(len(fr)); outl.append((len(kr) - len(fr)) / 2)
    print('stem width (fill, px) mean %.2f, outline thickness per side %.2f px' % (np.mean(stem), np.mean(outl)))
    # outline thickness from areas: (ink - fill) / fill perimeter
    th = []
    for c in CHARS:
        f, k = G(c), G(c, 'ink')
        per = (np.abs(np.diff(f, axis=0)).sum() + np.abs(np.diff(f, axis=1)).sum())
        if per: th.append((k.sum() - f.sum()) / per)
    print('outline thickness by area/perimeter %.2f px; outline colour (mean lum where ink but not fill) %.3f' %
          (np.mean(th), np.mean([np.array(glyphs[c]['lum'])[(G(c, 'ink') == 1) & (G(c) == 0)].mean() for c in CHARS])))
    # a contact sheet of fill (white) / outline (grey) masks at 8x
    W = sum(c[2] + 2 for c in cs[:14]); H = 6 * 29
    img = Image.new('RGB', (W * 8, H * 8), (40, 40, 60))
    px, py, row = 0, 0, 0
    for i, ch in enumerate(CHARS):
        f, k = G(ch), G(ch, 'ink')
        tile = np.where(f == 1, 255, np.where(k == 1, 120, 20)).astype(np.uint8)
        t = Image.fromarray(tile).resize((tile.shape[1] * 8, tile.shape[0] * 8), Image.NEAREST).convert('RGB')
        if px + tile.shape[1] + 2 > W: px, py = 0, py + 29
        img.paste(t, (px * 8, py * 8)); px += tile.shape[1] + 2
    img.save(os.path.join(out, 'measure_masks_8x.png'))

if __name__ == '__main__':
    main()
