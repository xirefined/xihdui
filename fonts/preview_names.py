"""Names as the game lays them out (cells side by side, from the original 256 px sheet) next to xihdui' relayout
(Helvetica advances + kerning + tracking, outlines first then fills), at several trackings. Same maths as the DLL.
usage: preview_names.py <51.DAT> <xh_glyphs.json> <xh_glyphs.bin> <out.png> [tracking ...]"""
import json, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import sheet

dat, gjs, gbin, out = sys.argv[1:5]
tracks = [t if t == 'sqex' else float(t) for t in sys.argv[5:]] or [0.0, 1.3, 2.6]
NAMES = ['Volker', 'Artisan Moogle', 'Rabid Wolf, I.M.', 'Voidwatch Officer', 'Alert Gaze', 'Tancredi', 'Shamarhaan', 'AMAN Validator']
meta = json.load(open(gjs, encoding='utf-8'))
G, R = meta['glyphs'], meta['R']
_, rgba = sheet(dat)

# atlas level 0 from the bin
b = open(gbin, 'rb').read()
AW, AH, NL, NG, NP = struct.unpack_from('<5I', b, 4)
off = 4 + 20 + 8 + NG * (20 + 28) + NP * 8
atlas = np.frombuffer(b[off:off + AW * AH * 2], np.uint8).reshape(AH, AW, 2).astype(np.float32) / 255
aL, aA = atlas[..., 0], np.clip(atlas[..., 1] * 255 / 0x80, 0, 1)

Z = 3                                  # display px per texel (the game shows ~1.5-4.5 screen px per texel)
BG = np.array([70, 80, 70], np.float32) / 255
TINT = np.array([0.75, 1.0, 0.8])      # an NPC-ish green, as the game tints with the vertex colour

def over(canvas, x, y, lum, alpha):
    h, w = alpha.shape
    x, y = int(round(x)), int(round(y))
    if x < 0 or y < 0 or y + h > canvas.shape[0] or x + w > canvas.shape[1]: return
    c = canvas[y:y + h, x:x + w]
    col = lum[..., None] * TINT
    c[:] = col * alpha[..., None] + c * (1 - alpha[..., None])

def game_layout(name):
    """the game's: each glyph's cell, side by side"""
    cells = [G[ch]['cell'] for ch in name if ch in G]
    W = sum(c[2] for c in cells) * Z + 20; H = 34 * Z
    cv = np.tile(BG, (H, W, 1)); x = 10
    for ch in name:
        if ch not in G: continue
        cx, cy, cw, chh = G[ch]['cell']
        a = rgba[cy:cy + chh, cx:cx + cw, 3] / 0x88; l = rgba[cy:cy + chh, cx:cx + cw, :3].mean(-1) / 255
        a = np.clip(a, 0, 1)
        top = 4 * Z + (0 if G[ch]['kind'] == 0 else (20.75 - (12 if ch == '.' else 13)) * Z)
        over(cv, x, top, np.kron(l, np.ones((Z, Z))), np.kron(a, np.ones((Z, Z))))
        x += cw * Z
    return cv

def hd_layout(name, tracking):
    kern = meta['kern']
    pen, prev, pens = 0.0, None, []
    if tracking == 'sqex':                      # Square Enix's cell widths, each letter where theirs sits;
        for ch in name:                         # punctuation gets its real width (as the DLL does)
            g = G.get(ch)
            if g is None: continue
            if g['kind'] == 0: pens.append((ch, pen + g['sqex'])); pen += g['cell'][2]
            elif g['kind'] == 1: pens.append((ch, pen + 2.0)); pen += g['adv'] + 4.0
            else: pens.append((ch, pen)); pen += g['cell'][2]
        return draw_pens(pens, pen)
    for ch in name:
        g = G.get(ch)
        if g is None: continue
        if g['kind'] == 2: pens.append((ch, pen)); pen += meta['space'] + tracking; prev = None; continue
        if prev is not None: pen += kern.get(prev + ch, 0.0)
        pens.append((ch, pen)); pen += g['adv'] + tracking; prev = ch
    return draw_pens(pens, pen - tracking)

def draw_pens(pens, total):
    s = Z / R                                   # atlas px -> display px
    W = int(total * Z) + 40 * Z; H = 34 * Z
    cv = np.tile(BG, (H, W, 1))
    x0, base = 10 + 6 * Z, 4 * Z + 20.75 * Z
    for layer in ('ink', 'fill'):
        for ch, p in pens:
            g = G[ch]
            if g['kind'] == 2: continue
            sx, sy, sw, sh = g[layer]
            a = aA[sy:sy + sh, sx:sx + sw]; l = aL[sy:sy + sh, sx:sx + sw]
            img_a = np.asarray(Image.fromarray(a).resize((max(1, int(sw * s)), max(1, int(sh * s))), Image.BOX))
            img_l = np.asarray(Image.fromarray(l).resize((max(1, int(sw * s)), max(1, int(sh * s))), Image.BOX))
            over(cv, x0 + p * Z - g['ox'] * s, base - g['oy'] * s, img_l, img_a)
    return cv

rows = []
labels = ['game (Square Enix cells)'] + [('xihdui, Square Enix spacing' if t == 'sqex' else f'xihdui, tracking {t:g} texels') for t in tracks]
for name in NAMES:
    row = [game_layout(name)] + [hd_layout(name, t) for t in tracks]
    rows.append(row)
colw = [max(r[i].shape[1] for r in rows) for i in range(len(labels))]
H = 34 * Z
img = Image.new('RGB', (sum(colw) + 20 * len(colw), 40 + len(rows) * (H + 6)), (30, 30, 34))
dr = ImageDraw.Draw(img)
try: lab = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 20)
except OSError: lab = ImageFont.load_default()
x = 10
for i, w in enumerate(colw):
    dr.text((x, 8), labels[i], font=lab, fill=(220, 220, 220))
    for j, r in enumerate(rows):
        img.paste(Image.fromarray((np.clip(r[i], 0, 1) * 255).astype(np.uint8)), (x, 40 + j * (H + 6)))
    x += w + 20
img.save(out)
print('saved', out, img.size)
