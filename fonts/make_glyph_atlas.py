"""The glyph atlas for hdui' relayout. Each glyph set (0: the nameplate font, 1: the damage numbers) is drawn once
per glyph, unclipped, in its font at one uniform scale (the fit's median width and height: the font's own proportions,
not Square Enix's squeezed cells), as two layers, outline and fill, each in its own slot; with the font's advance
widths and GPOS kerning in game texels. The DLL recognises each glyph quad the game draws by its texture rectangle
on the sheet, then lays the name (or number) out again.

File hdui_glyphs.bin (little endian):
  'HDG4', u32 width, height, levels, glyphs, pairs, f32 px_per_texel, f32 space_advance (texels, set 0)
  glyphs x: i16 cell x, y, w, h; u16 codepoint; u16 kind (0 sheet cell, 1 small-font punctuation, 2 space)
            f32 baseline_in_cell (texels from the cell top), f32 advance (texels)
            u16 fill slot x, y, w, h; u16 ink slot x, y, w, h (px); f32 origin x, y in the slot (px, pen at baseline);
            f32 sqex_pen: where the pen goes in the cell (texels from its left) to put the glyph where Square Enix's is
            u16 set, u16 reserved
  pairs x:  u16 left codepoint, u16 right codepoint, f32 adjustment (texels)
  then each level's A8L8 rows (alpha 0x80 = opaque, as in the game's own sheet)
Glyphs that are words on the sheet ("Miss!") get private-use codepoints from U+E000.
usage: make_glyph_atlas.py <out.bin> <preview.png> --set <glyphs.json> <glyph_fit.json> <font> <cap px> <names|none> ..."""
import json, struct, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from otkern import kerning

out, prev = sys.argv[1:3]
SETS, SMALLS = [], []
for i, a in enumerate(sys.argv):
    if a == '--set': SETS.append(sys.argv[i + 1:i + 6])
    if a == '--small': SMALLS.append(sys.argv[i + 1:i + 5])       # <small_font.json> <51.DAT> <font> <game|natural>
R = 6                       # atlas pixels per game texel
SS = 4                      # supersampling for the fill
# small-font cells the game uses inside names (found in a frame log): period, comma, space
NAME_EXTRA = {'.': ((23, 13, 4, 11), 1), ',': ((1, 11, 6, 13), 1), ' ': ((0, 0, 4, 8), 2)}
NAME_DESC = set('gjpqy/,')
private = iter(range(0xE000, 0xF8FF))

def build(setno, gj, fitj, fpath, caps, extra):
    glyphs = json.load(open(gj, encoding='utf-8'))
    fit = json.load(open(fitj, encoding='utf-8'))
    CAPS = float(caps)
    ol = fit['outline']
    FILL, OUTL, RADIUS, WEIGHT = ol['fill'], ol['colour'], ol['radius_px'], fit['weight_px']
    GRAD = ol.get('gradient', [FILL, FILL])
    fx = [g['xscale'] for c, g in fit['glyphs'].items() if len(c) == 1 and c not in 'MWmw/©']
    fy = [g['yscale'] for c, g in fit['glyphs'].items() if len(c) == 1]
    XS, YS = float(np.median(fx)), float(np.median(fy))
    print(f'set {setno}: {os.path.basename(fpath)}, uniform scale x {XS:.3f} y {YS:.3f}, outline {RADIUS} texels, weight {WEIGHT}, fill {GRAD}')
    EXTRA = NAME_EXTRA if extra == 'names' else {}
    DESC = NAME_DESC if extra == 'names' else set()

    f0 = ImageFont.truetype(fpath, 200)
    im = Image.new('L', (400, 400), 0); ImageDraw.Draw(im).text((50, 50), 'H', font=f0, fill=255)
    ys = np.nonzero(np.asarray(im).max(axis=1) > 127)[0]
    size = 200 * CAPS * R * SS / (ys.max() - ys.min() + 1)
    fnt, EM = ImageFont.truetype(fpath, int(round(size))), size / (R * SS)          # font, em size in texels
    singles = ''.join(c for c in list(glyphs) + list(EXTRA) if len(c) == 1)
    upem, adv, kern = kerning(fpath, singles)
    T = EM / upem * XS                                                                # font units -> texels
    for word in (c for c in glyphs if len(c) > 1):                                   # a word on the sheet ("Miss!")
        adv[word] = fnt.getlength(word) / (R * SS) * XS / T

    def render(ch):
        """fill coverage and ink coverage at R px per texel, with the pen origin (baseline, left) position in px"""
        W, H = int((CAPS * 1.2 * len(ch) + 30) * R * SS) // SS * SS, int((CAPS * 1.8 + 12) * R * SS) // SS * SS
        ox, oy = 12 * R * SS, int((CAPS * 1.35 + 6) * R * SS)
        img = Image.new('L', (W, H), 0)
        ImageDraw.Draw(img).text((ox, oy), ch, font=fnt, fill=255, anchor='ls')
        img = img.transform(img.size, Image.AFFINE, (1 / XS, 0, ox - ox / XS, 0, 1 / YS, oy - oy / YS), resample=Image.BILINEAR)
        k = int(round(WEIGHT * R * SS))
        if k > 0: img = img.filter(ImageFilter.MaxFilter(2 * k + 1))
        a = np.asarray(img, np.float32) / 255
        fill = a.reshape(H // SS, SS, W // SS, SS).mean(axis=(1, 3))
        m = fill > 0.5
        edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        ey, ex = np.nonzero(edge)
        yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        near = np.zeros(m.shape, bool)                         # only pixels within reach of the outline
        if len(ey):
            y0, y1 = max(0, ey.min() - int(RADIUS * R) - 3), ey.max() + int(RADIUS * R) + 4
            x0, x1 = max(0, ex.min() - int(RADIUS * R) - 3), ex.max() + int(RADIUS * R) + 4
            near[y0:y1, x0:x1] = True
        py, px = yy[near].astype(np.float32), xx[near].astype(np.float32)
        dist = np.full(py.shape, 1e9, np.float32)
        for i in range(0, len(ey), 512):
            dy = py[:, None] - ey[None, i:i + 512]; dx = px[:, None] - ex[None, i:i + 512]
            dist = np.minimum(dist, np.sqrt(dy * dy + dx * dx).min(axis=1))
        d = np.full(m.shape, 1e9, np.float32); d[near] = dist; d[m] = 0
        ink = np.clip(RADIUS * R - d + 0.5, 0, 1)              # crisp edge, anti-aliased at the atlas pixel
        return fill, np.maximum(ink, fill), ox / SS, oy / SS

    # baseline in each sheet cell: the fill's bottom for glyphs sitting on it; descenders use their row's value
    base = {}
    for ch, g in glyphs.items():
        if ch in DESC: continue
        f = np.array(g['fill']); rows = np.nonzero(f.any(axis=1))[0]
        base[ch] = rows.max() + 1 - WEIGHT if len(rows) else None
    tall = [v for c, v in base.items() if v and glyphs[c]['cell'][3] >= (23 if extra == 'names' else 0)]
    std = float(np.median(tall))
    # one baseline for every single glyph: the game's pixel art puts some a texel higher (6, 8, 9, B...), but our
    # glyphs come from the font, which has its own overshoot; cells shorter than the row (u, w, x) sit on its bottom
    H0 = float(np.median([g['cell'][3] for c, g in glyphs.items() if len(c) == 1]))
    for ch, g in glyphs.items():
        if len(ch) == 1 or base.get(ch) is None: base[ch] = std - max(0.0, H0 - g['cell'][3]) if g['cell'][3] < H0 else std
    print(f'  baseline {std:.2f} texels below the cell top')

    items = []
    for ch, g in list(glyphs.items()) + [(c, None) for c in EXTRA]:
        cell, kind = (tuple(g['cell']), 0) if g is not None else EXTRA[ch]
        cp = ord(ch) if len(ch) == 1 else next(private)
        if kind == 2: items.append(dict(ch=ch, cp=cp, cell=cell, kind=kind, slot=None)); continue
        fill, ink, ox, oy = render(ch)
        ys_, xs_ = np.nonzero(ink > 0.002)
        t, b, l, r = ys_.min() - 1, ys_.max() + 2, xs_.min() - 1, xs_.max() + 2
        fill, ink = fill[t:b, l:r], ink[t:b, l:r]
        fc = np.nonzero((fill > 0.5).any(axis=0))[0]; fr = np.nonzero((fill > 0.5).any(axis=1))[0]
        fcx = ((fc.min() + fc.max() + 1) / 2 - (ox - l)) / R
        if GRAD[0] != GRAD[1]:                                 # the fill's brightness, top of the fill to its bottom
            tt = np.clip((np.arange(fill.shape[0]) - fr.min()) / max(1, fr.max() - fr.min()), 0, 1)
            flum = (GRAD[0] + (GRAD[1] - GRAD[0]) * tt)[:, None] * np.ones((1, fill.shape[1]))
        else:
            flum = np.full(fill.shape, FILL)
        if kind == 0:   # Square Enix's glyph: the centre of its fill in the cell; ours: the centre of our fill from the pen
            gf = np.array(glyphs[ch]['fill']); gc = np.nonzero(gf.any(axis=0))[0]
            sq = (gc.min() + gc.max() + 1) / 2 - fcx
        else:
            sq = (cell[2] - adv[ch] * T) / 2
        items.append(dict(ch=ch, cp=cp, cell=cell, kind=kind, slot=dict(fill=fill, ink=ink, flum=flum, ox=ox - l, oy=oy - t),
                          sq=float(sq), base=base.get(ch, 0.0) if kind == 0 else 0.0))
    for it in items: it.update(set=setno, adv=adv[it['ch']] * T, outl=OUTL)
    chars = {it['ch']: it['cp'] for it in items}
    pairs = [(chars[a], chars[b], v * T) for (a, b), v in kern.items() if a in chars and b in chars and v]
    space = adv[' '] * T if ' ' in adv else 0.0
    return items, pairs, space, dict(R=R, XS=XS, YS=YS, baseline=std)

def ink_of(fill, radius_px):
    """the outline layer: everything within radius_px of the fill's edge, anti-aliased at the atlas pixel"""
    m = fill > 0.5
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    ey, ex = np.nonzero(edge)
    if not len(ey): return fill.copy()
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    py, px = yy.ravel().astype(np.float32), xx.ravel().astype(np.float32)
    dist = np.full(py.shape, 1e9, np.float32)
    for i in range(0, len(ey), 512):
        dy = py[:, None] - ey[None, i:i + 512]; dx = px[:, None] - ex[None, i:i + 512]
        dist = np.minimum(dist, np.sqrt(dy * dy + dx * dx).min(axis=1))
    d = dist.reshape(m.shape); d[m] = 0
    return np.maximum(np.clip(radius_px - d + 0.5, 0, 1), fill)

# the small font's glyphs that are not letters of a font: drawn from the game's own pixels, smoothed
SYMBOLS = {'cursor', 'circle', 'triangle', 'square', 'cross', '©'}
SMALL_CHAR = {'…': '…', '©': '©'}
# natural punctuation in the nameplate font, for small-font glyphs drawn beside nameplate digits ("1163/1163", "21:30")
NAME_PUNCT = ':%()-+\''

def build_small(setno, sj, dat, fpath, mode):
    """The small font (menu labels and buttons): 'game' fits the font's glyph into each of the game's fill boxes
    (Square Enix's shapes, in HD), 'natural' draws the font's own glyph at the game's cap height. Cells are the
    glyphs' ink boxes (fill and outline), matched by the rectangle the game draws containing the fill."""
    from measure import sheet
    S = json.load(open(sj, encoding='utf-8'))
    _, rgba = sheet(dat)
    lum = rgba[..., :3].mean(-1) / 255
    fills = [lum[g['fill'][1] + y, g['fill'][0] + x] for g in S.values() for y, row in enumerate(g['mask']) for x, v in enumerate(row) if v]
    FILL = float(np.median(fills))
    RADIUS = 1.0 * R                                           # the game's outline: one texel
    cap = S['H']['baseline'] - S['H']['fill'][1]               # texels
    f0 = ImageFont.truetype(fpath, 200)
    probe = Image.new('L', (400, 400), 0); ImageDraw.Draw(probe).text((50, 300), 'H', font=f0, fill=255, anchor='ls')
    ys = np.nonzero(np.asarray(probe).max(axis=1) > 127)[0]
    fnt = ImageFont.truetype(fpath, int(round(200 * cap * R * SS / (ys.max() - ys.min() + 1))))
    items = []
    for name, g in S.items():
        ix, iy, iw, ih = g['ink']; fx, fy, fw, fh = g['fill']
        ch = SMALL_CHAR.get(name, name[-1] if name.startswith(('tiny', 'small')) else name)
        cp = ord(ch) if len(ch) == 1 and name not in SYMBOLS and not name.startswith(('tiny', 'small')) else next(private)
        if name in SYMBOLS or mode == 'game':
            if name in SYMBOLS:                                # the game's pixels, smoothed at R px per texel
                m = Image.fromarray((np.array(g['mask'], np.float32) * 255).astype(np.uint8))
                f = np.asarray(m.resize((fw * R, fh * R), Image.BICUBIC), np.float32) / 255
                f = np.clip((f - 0.5) * 3 + 0.5, 0, 1)
            else:                                              # the font's glyph stretched into the game's fill box
                im = Image.new('L', (int(cap * 3 * R * SS) + 40, int(cap * 3 * R * SS) + 40), 0)
                ImageDraw.Draw(im).text((20, int(cap * 2.2 * R * SS)), ch, font=fnt, fill=255, anchor='ls')
                a = np.asarray(im)
                yy, xx = np.nonzero(a > 127)
                crop = im.crop((xx.min(), yy.min(), xx.max() + 1, yy.max() + 1)).resize((fw * R * SS, fh * R * SS), Image.LANCZOS)
                f = np.asarray(crop, np.float32).reshape(fh * R, SS, fw * R, SS).mean(axis=(1, 3)) / 255
            pad = int(RADIUS) + 2
            fill = np.zeros((fh * R + 2 * pad, fw * R + 2 * pad), np.float32); fill[pad:-pad, pad:-pad] = f
            ox, oy = pad - R, pad + (g['baseline'] - fy) * R     # pen: the ink box's left edge, on the baseline
            adv, sq = float(iw), 0.0
        else:
            W, H = int((cap * 2 + 10) * R) * SS, int((cap * 2.4 + 8) * R) * SS
            px0, py0 = 6 * R * SS, int((cap * 1.5 + 4) * R * SS)
            im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).text((px0, py0), ch, font=fnt, fill=255, anchor='ls')
            f = np.asarray(im, np.float32).reshape(H // SS, SS, W // SS, SS).mean(axis=(1, 3)) / 255
            fill, ox, oy = f, px0 / SS, py0 / SS
            adv = fnt.getlength(ch) / (R * SS) + 2.0             # its advance, plus the outline on both sides
            sq = (iw - adv) / 2                                  # centred where the game's glyph is
            ox -= R                                              # pen one outline width before the glyph
        ink = ink_of(fill, RADIUS)
        ys_, xs_ = np.nonzero(ink > 0.002)
        t, b, l, r = ys_.min() - 1, ys_.max() + 2, xs_.min() - 1, xs_.max() + 2
        fill, ink = fill[t:b, l:r], ink[t:b, l:r]
        items.append(dict(ch=name, cp=cp, cell=(ix, iy, iw, ih), kind=3, set=setno, res=1, adv=adv, sq=float(sq),
                          base=float(g['baseline'] - iy), outl=0.0,
                          slot=dict(fill=fill, ink=ink, flum=np.full(fill.shape, FILL), ox=ox - l, oy=oy - t)))
    print(f'set {setno}: small font, {mode}, {os.path.basename(fpath)}, cap {cap} texels, fill {FILL:.2f}, {len(items)} glyphs')
    return items

def build_punct(setno, fpath, caps, fitj):
    """NAME_PUNCT in the nameplate font at the names' scale (no cell of their own: the DLL finds them by codepoint)"""
    fit = json.load(open(fitj, encoding='utf-8'))
    ol = fit['outline']
    XS = float(np.median([g['xscale'] for c, g in fit['glyphs'].items() if len(c) == 1 and c not in 'MWmw/©']))
    f0 = ImageFont.truetype(fpath, 200)
    probe = Image.new('L', (400, 400), 0); ImageDraw.Draw(probe).text((50, 300), 'H', font=f0, fill=255, anchor='ls')
    ys = np.nonzero(np.asarray(probe).max(axis=1) > 127)[0]
    size = 200 * float(caps) * R * SS / (ys.max() - ys.min() + 1)
    fnt = ImageFont.truetype(fpath, int(round(size)))
    items = []
    for ch in NAME_PUNCT:
        W, H = int(float(caps) * 2 * R) * SS, int(float(caps) * 2.2 * R) * SS
        px0, py0 = 6 * R * SS, int(float(caps) * 1.6 * R * SS)
        im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).text((px0, py0), ch, font=fnt, fill=255, anchor='ls')
        im = im.transform(im.size, Image.AFFINE, (1 / XS, 0, px0 - px0 / XS, 0, 1, 0), resample=Image.BILINEAR)
        k = int(round(fit['weight_px'] * R * SS))
        if k > 0: im = im.filter(ImageFilter.MaxFilter(2 * k + 1))
        f = np.asarray(im, np.float32).reshape(H // SS, SS, W // SS, SS).mean(axis=(1, 3)) / 255
        ink = ink_of(f, ol['radius_px'] * R)
        ys_, xs_ = np.nonzero(ink > 0.002)
        t, b, l, r = ys_.min() - 1, ys_.max() + 2, xs_.min() - 1, xs_.max() + 2
        items.append(dict(ch='p' + ch, cp=ord(ch), cell=(0, 0, 0, 0), kind=1, set=setno, res=2, adv=fnt.getlength(ch) / (R * SS) * XS,
                          sq=0.0, base=0.0, outl=ol['colour'],
                          slot=dict(fill=f[t:b, l:r], ink=ink[t:b, l:r], flum=np.full((b - t, r - l), ol['fill']), ox=px0 / SS - l, oy=py0 / SS - t)))
    return items

items, pairs, space, metas = [], [], None, []
for n, s in enumerate(SETS):
    it, pr, sp, meta = build(n, *s)
    items += it; pairs += pr; metas.append(meta)
    if space is None: space = sp
if SMALLS:
    items += build_punct(0, SETS[0][2], SETS[0][3], SETS[0][1])
    for n, s in enumerate(SMALLS):
        items += build_small(len(SETS) + n, *s)

AW = 2048
x = y = rowh = 0
for it in items:
    s = it['slot']
    if s is None: continue
    h, w = s['ink'].shape
    for layer in ('ink', 'fill'):
        if x + w + 2 > AW: x, y, rowh = 0, y + rowh + 2, 0
        s['at_' + layer] = (x, y, w, h); x += w + 2; rowh = max(rowh, h)
AH = 1
while AH < y + rowh + 2: AH *= 2
print(f'atlas {AW}x{AH}')
L = np.zeros((AH, AW), np.float32); A = np.zeros((AH, AW), np.float32)
for it in items:
    s = it['slot']
    if s is None: continue
    xi, yi, w, h = s['at_ink']; xf, yf, _, _ = s['at_fill']
    A[yi:yi + h, xi:xi + w] = s['ink']; L[yi:yi + h, xi:xi + w] = it['outl']
    A[yf:yf + h, xf:xf + w] = s['fill']; L[yf:yf + h, xf:xf + w] = s['flum']

levels = []
pa, pl = A.copy(), L * A
while True:
    l = np.where(pa > 1e-6, pl / np.maximum(pa, 1e-6), 0)
    levels.append(np.dstack([np.clip(l, 0, 1) * 255 + 0.5, np.clip(pa * 0x80 / 255, 0, 1) * 255 + 0.5]).astype(np.uint8))
    if pa.shape[0] == 1 and pa.shape[1] == 1: break
    h2, w2 = max(1, pa.shape[0] // 2), max(1, pa.shape[1] // 2)
    pa = pa[:h2 * 2, :w2 * 2].reshape(h2, pa.shape[0] // h2, w2, pa.shape[1] // w2).mean(axis=(1, 3))
    pl = pl[:h2 * 2, :w2 * 2].reshape(h2, pl.shape[0] // h2, w2, pl.shape[1] // w2).mean(axis=(1, 3))

with open(out, 'wb') as f:
    f.write(b'HDG4' + struct.pack('<IIIII', AW, AH, len(levels), len(items), len(pairs)) + struct.pack('<ff', R, space or 0.0))
    for it in items:
        s = it['slot']
        f.write(struct.pack('<4h2H2f', *it['cell'], it['cp'], it['kind'], it.get('base', 0.0), it['adv']))
        f.write(struct.pack('<4H4H3f', *(s['at_fill'] if s else (0, 0, 0, 0)), *(s['at_ink'] if s else (0, 0, 0, 0)),
                            s['ox'] if s else 0, s['oy'] if s else 0, it.get('sq', 0.0)))
        f.write(struct.pack('<2H', it['set'], it.get('res', 0)))
    for a, b, v in pairs: f.write(struct.pack('<2Hf', a, b, v))
    for lv in levels: f.write(lv.tobytes())
print(f'{len(items)} glyphs, {len(pairs)} kerning pairs, {len(levels)} levels -> {out} ({os.path.getsize(out) / 1e6:.1f} MB)')

# preview: the atlas on grey; and a JSON of the glyph table (set 0's fields at the top level, as before)
g = levels[0].astype(np.float32) / 255
a = np.clip(g[..., 1] * 255 / 0x80, 0, 1)
Image.fromarray((g[..., 0] * a * 255 + 110 * (1 - a)).astype(np.uint8)).save(prev)
def rec(it):
    s = it['slot']
    return dict(cell=[int(v) for v in it['cell']], kind=it['kind'], set=it['set'], cp=it['cp'], fill=s['at_fill'] if s else None, ink=s['at_ink'] if s else None,
                ox=float(s['ox']) if s else 0, oy=float(s['oy']) if s else 0, adv=float(it['adv']), base=float(it.get('base', 0.0)), sqex=it.get('sq', 0.0))
inv = {it['cp']: it['ch'] for it in items if not it.get('res')}
json.dump(dict(R=R, XS=metas[0]['XS'], YS=metas[0]['YS'], baseline=metas[0]['baseline'], space=space, sets=metas,
               glyphs={it['ch']: rec(it) for it in items if it['set'] == 0 and not it.get('res')},
               glyphs_by_set=[{it['ch']: rec(it) for it in items if it['set'] == n} for n in range(len(SETS) + len(SMALLS))],
               kern={inv[a] + inv[b]: v for a, b, v in pairs}),
          open(os.path.splitext(out)[0] + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
