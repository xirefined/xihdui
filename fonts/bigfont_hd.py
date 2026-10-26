"""The game's big font sheet (the chat log, the Help line, the title screens' bottom line) drawn again at 2x from
Rodin DB, the font the game's sheet was made from (FOT-Rodin Pro DB: its letters' height and weight match the game's
at 28.5 px; see bigfont_map.py for which cell is which character).
Each named cell: the letter at 57 px (2x), white anti-aliased in the colour channels, alpha 128 wherever it has ink,
as the game's (its colour carries the letter's soft edge; its alpha only says where the letter is, at the game's
opaque, which it doubles). Across, its ink is centred where the game's is. Up and down: a Latin, Greek or Cyrillic
letter (or digit, or ASCII mark) sits on its block's baseline (where the game's letters without descenders sit, row
28 of 32 for ASCII), and a tail below the baseline (p, g, y, j) is shortened to end inside the cell, as the game's
are; anything else (kana, kanji, symbols) is centred on the game's ink. Cells the map does not name (the
placeholders, and the few the font does not have) are the game's own, enlarged.
Also writes the letters' metrics, for the font's own spacing (hdui_bigfont.bin): 'HDBF', u32 cells; per cell f32
origin (where the letter's pen starts, texels from its cell's left; NAN for a cell without the font's letter), f32
advance (texels); u32 pairs; per pair u16 cell, u16 next cell, f32 kerning (texels). Sorted by (cell, next).
usage: bigfont_hd.py <bigfont.tex> <bigfont_map.json> <font> <out.png> <out_metrics.bin>"""
import json, os, struct, sys, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures import load
from otkern import kerning
import numpy as np
from PIL import Image, ImageDraw, ImageFont

K, SS, SIZE = 2, 4, 28.5          # 2x the game's sheet; drawn at 4x that and reduced; the game's size in its texels
P = K * SS                         # drawing pixels per game texel
tex, mapp, fontp, out, mout = sys.argv[1:6]
a, _ = load(tex)
H, W = a.shape[:2]
names = {int(k): v for k, v in json.load(open(mapp, encoding='utf-8'))['cells'].items()}
font = ImageFont.truetype(fontp, int(round(SIZE * P)))
lum = a[..., :3].astype(np.float32).mean(-1)
hd = np.zeros((H * K, W * K, 4), np.uint8)
C = 32 * K                         # an HD cell
NC = H // 32 * (W // 32)

def ink_box(m):
    ys, xs = np.nonzero(m)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else None
def on_baseline(ch):
    """a letter set on a baseline (Latin, Greek, Cyrillic, digits, ASCII marks), not centred (kana, kanji, symbols)"""
    if ord(ch) < 0x80: return ch != ' '
    if 0xff01 <= ord(ch) <= 0xff5e: return on_baseline(chr(ord(ch) - 0xfee0))   # (full-width ASCII)
    n = unicodedata.name(ch, '')
    return any(n.startswith(s) for s in ('LATIN', 'GREEK', 'CYRILLIC'))
def block(cell): return 0 if cell < 96 else 1 if cell < 622 else 2 if cell < 1024 else 3
def render(ch):
    """the letter drawn with its pen at the middle of a 2-cell canvas (its baseline there too), as coverage"""
    big = Image.new('L', (C * SS * 2, C * SS * 2), 0)
    ImageDraw.Draw(big).text((C * SS, C * SS), ch, font=font, fill=255, anchor='ls')
    return np.asarray(big, np.float32) / 255

# the font's "missing letter" box: a cell whose character the font does not have is left the game's
NOTDEF = render('󰀀') > 0.5
def has(ch): return not np.array_equal(render(ch) > 0.5, NOTDEF)

# each block's baseline: where its baseline letters without tails sit in the game's cells (median, texels from the
# cell's top), from the game's ink bottom and the font's
bases = {}
for cell, ch in names.items():
    if not on_baseline(ch): continue
    r, c = divmod(cell, W // 32)
    gb = ink_box(lum[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32] > 64)
    fb = font.getbbox(ch, anchor='ls')
    if gb is None or fb[3] <= fb[1] or fb[3] / P > 1.0: continue   # (letters with tails left out)
    bases.setdefault(block(cell), []).append(gb[3] - fb[3] / P)
base = {b: float(np.median(v)) for b, v in bases.items()}
print('baselines (texels from a cell\'s top):', {b: round(v, 2) for b, v in base.items()})

origin = np.full(NC, np.nan, np.float32); adv = np.zeros(NC, np.float32)
done = 0
for cell in range(NC):
    r, c = divmod(cell, W // 32)
    g = a[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32]
    if not (g[..., 3] > 0).any(): continue
    y0, x0 = r * C, c * C
    ch = names.get(cell)
    gb = ink_box(lum[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32] > 64)
    if ch is not None and gb is not None and has(ch):
        m = render(ch)
        hb = ink_box(m > 0.25)
        if hb is not None:
            # across: the ink's centre where the game's is; the pen then starts dx from the canvas's middle
            dx = int(round((gb[0] + gb[2]) / 2 * P - (hb[0] + hb[2]) / 2))
            bl = base.get(block(cell)) if on_baseline(ch) else None
            if bl is not None:
                # the baseline on the block's; a tail past the cell's last half texel (p, g) drawn shorter below the
                # baseline to end there, an accent past its first (É) shorter above it, as the game's are
                b0, Cs = bl * P, C * SS                             # (the baseline: in the cell, in the drawing)
                ink = ink_box(m > 0.02)
                fb = max(1.0, (ink[3] - Cs) / (Cs - P / 2 - b0)); ft = max(1.0, (Cs - ink[1]) / (b0 - P / 2))
                y = np.arange(Cs) + 0.5
                src = np.where(y >= b0, Cs + (y - b0) * fb, Cs - (b0 - y) * ft) - 0.5
                lo = np.clip(np.floor(src).astype(int), 0, m.shape[0] - 2); t = (src - np.floor(src))[:, None]
                m = np.roll(m[lo] * (1 - t) + m[lo + 1] * t, dx, 1)[:, :Cs]
            else:
                dy = int(round((gb[1] + gb[3]) / 2 * P - (hb[1] + hb[3]) / 2))
                m = np.roll(np.roll(m, dy, 0), dx, 1)[:C * SS, :C * SS]
            cov = m.reshape(C, SS, C, SS).mean((1, 3))
            v = (cov * 255).round().astype(np.uint8)
            hd[y0:y0 + C, x0:x0 + C] = np.dstack([v, v, v, np.where(cov > 0.02, 128, 0).astype(np.uint8)])
            origin[cell] = (C * SS + dx) / P; adv[cell] = font.getlength(ch) / P
            if cell < 96 and ch in '“’‘':
                # (the game's quotes, in Rodin full-width, an em wide: given the straight quote's side bearings)
                xs = np.nonzero((cov > 0.25).any(0))[0]; sb = font.getbbox("'", anchor='ls')
                lsb, rsb = sb[0] / P, (font.getlength("'") - sb[2]) / P
                origin[cell] = xs.min() / K - lsb; adv[cell] = (xs.max() + 1 - xs.min()) / K + lsb + rsb
            done += 1
            continue
    # the game's own, enlarged: its colour smoothly, where it has ink as it does
    rgb = np.asarray(Image.fromarray(g[..., :3]).resize((C, C), Image.BICUBIC))
    al = np.asarray(Image.fromarray(g[..., 3]).resize((C, C), Image.NEAREST))
    hd[y0:y0 + C, x0:x0 + C] = np.dstack([rgb, al])
# the space (drawn by the game, empty): its origin at the cell's left, the font's advance
origin[0] = 0; adv[0] = font.getlength(' ') / P
Image.fromarray(hd, 'RGBA').save(out)

# kerning, between the letters on baselines (kana and kanji have none in Rodin's pair kerning)
kc = {ch: cell for cell, ch in sorted(names.items(), reverse=True) if on_baseline(ch) and block(cell) != 3}
upm, _, kern = kerning(fontp, list(kc))
pairs = sorted((kc[x], kc[y], v * SIZE / upm) for (x, y), v in kern.items() if v)
with open(mout, 'wb') as f:
    f.write(b'HDBF' + struct.pack('<I', NC))
    f.write(np.stack([origin, adv], 1).astype('<f4').tobytes())
    f.write(struct.pack('<I', len(pairs)))
    for x, y, v in pairs: f.write(struct.pack('<HHf', x, y, v))
print(f'{done} cells drawn from {os.path.basename(fontp)}; the rest the game\'s, enlarged -> {out} {W * K}x{H * K}; '
      f'{len(pairs)} kerning pairs -> {mout}')
