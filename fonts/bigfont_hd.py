"""The game's big font sheet (the chat log, the Help line, the title screens' bottom line) drawn again at 2x. The sheet
is two fonts: its kana, kanji and JIS symbols are FOT-Rodin Pro DB with an em of about 31.5 texels (their ink spans
the game's there), its Latin letters (ASCII, Latin-1, Windows-1252) a condensed Helvetica (an R with a straight leg,
a G with a spur), drawn here from a Latin font if one is given (Nimbus Sans L Condensed: Helvetica Condensed's
design) at the size whose H is as tall as the game's, else from Rodin at 28.5 (its Latin's height matches). See
bigfont_map.py for which cell is which character; research\\bigfont_identity.md for the fonts.
Each named cell: the letter at 2x, white anti-aliased in the colour channels, alpha 128 wherever it has ink, as the
game's (its colour carries the letter's soft edge; its alpha only says where the letter is, at the game's opaque,
which it doubles). Across, its ink is centred where the game's is. Up and down: a Latin, Greek or Cyrillic letter (or
digit, or ASCII mark) sits on its block's baseline (where the game's letters without descenders sit, row 28 of 32 for
ASCII), raised in its cell as far as its tail (p, g, y, j) needs to end inside it (xihdui draws that cell as much
lower, so it lands in its place), a tail still too long shortened; anything
else (kana, kanji, symbols) is centred on the game's ink. Cells the map does not name (the placeholders, and the few
the fonts do not have) are the game's own, enlarged.
Also writes the letters' metrics (xh_bigfont.bin): 'HDB2', u32 cells; per cell f32 origin (where the letter's pen
starts, texels from its cell's left; NAN for a cell without the font's letter), f32 advance (texels), f32 lift (how far
the letter is drawn above its place in its cell, texels: xihdui draws the cell that much lower); u32 pairs; per pair u16 cell, u16 next cell, f32 kerning (texels). Sorted by (cell, next).
usage: bigfont_hd.py <bigfont.tex> <bigfont_map.json> <Rodin DB> <out.png> <out_metrics.bin> [<Latin font>]"""
import json, os, struct, sys, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textures import load
from otkern import kerning
import numpy as np
from PIL import Image, ImageDraw, ImageFont

K, SS = 2, 4                       # 2x the game's sheet; drawn at 4x that and reduced
P = K * SS                         # drawing pixels per game texel
CJK_SIZE, RODIN_LATIN = 31.5, 28.5 # Rodin's size (texels) for the kana and kanji; for Latin, when no Latin font is given
tex, mapp, rodinp, out, mout = sys.argv[1:6]
latinp = sys.argv[6] if len(sys.argv) > 6 else None
a, _ = load(tex)
H, W = a.shape[:2]
names = {int(k): v for k, v in json.load(open(mapp, encoding='utf-8'))['cells'].items()}
lum = a[..., :3].astype(np.float32).mean(-1)
hd = np.zeros((H * K, W * K, 4), np.uint8)
C = 32 * K                         # an HD cell
NC = H // 32 * (W // 32)

def ink_box(m):
    ys, xs = np.nonzero(m)
    return (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1) if len(xs) else None
def game_ink(cell):
    r, c = divmod(cell, W // 32)
    return ink_box(lum[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32] > 64)

class Font:
    def __init__(self, path, size):
        self.path, self.size = path, size
        self.font = ImageFont.truetype(path, int(round(size * P)))
        self.notdef = self.render('\U000F0000') > 0.5         # its "missing letter" box
        self.known = {}                                        # (has: each letter asked once)
    def render(self, ch):
        """the letter drawn with its pen at the middle of a 2-cell canvas (its baseline there too), as coverage"""
        big = Image.new('L', (C * SS * 2, C * SS * 2), 0)
        ImageDraw.Draw(big).text((C * SS, C * SS), ch, font=self.font, fill=255, anchor='ls')
        return np.asarray(big, np.float32) / 255
    def has(self, ch):
        if ch not in self.known: self.known[ch] = not np.array_equal(self.render(ch) > 0.5, self.notdef)
        return self.known[ch]
    def name(self): return '%s at %.1f' % (os.path.basename(self.path), self.size)

def latin_block(cell): return cell < 96 or 622 <= cell < 766
cjk = Font(rodinp, CJK_SIZE)
if latinp:
    # the size whose H is as tall as the game's
    probe = ImageFont.truetype(latinp, 1000); hb = probe.getbbox('H', anchor='ls'); gh = game_ink(ord('H') - 32)
    latin = Font(latinp, (gh[3] - gh[1]) * 1000 / (hb[3] - hb[1]))
else: latin = Font(rodinp, RODIN_LATIN)
rodin_latin = latin if not latinp else Font(rodinp, RODIN_LATIN)   # (a Latin letter the Latin font lacks)
def font_for(cell, ch):
    if latin_block(cell):
        return latin if latin.has(ch) else rodin_latin if rodin_latin.has(ch) else None
    return cjk if cjk.has(ch) else None

def on_baseline(ch):
    """a letter set on a baseline (Latin, Greek, Cyrillic, digits, ASCII marks), not centred (kana, kanji, symbols). The
    square brackets are centred on the game's: its are as high above the capitals as below the baseline, where a font's
    hang below it (the chat log's "[Eschan Warrior]": they sat low beside the name)"""
    if ord(ch) < 0x80: return ch not in ' []'
    if 0xff01 <= ord(ch) <= 0xff5e: return on_baseline(chr(ord(ch) - 0xfee0))   # (full-width ASCII)
    n = unicodedata.name(ch, '')
    return any(n.startswith(s) for s in ('LATIN', 'GREEK', 'CYRILLIC'))
def block(cell): return 0 if cell < 96 else 1 if cell < 622 else 2 if cell < 1024 else 3

# each block's baseline: where its baseline letters without tails sit in the game's cells (median, texels from the
# cell's top), from the game's ink bottom and the font's
bases = {}
for cell, ch in names.items():
    f = font_for(cell, ch)
    if not on_baseline(ch) or f is None: continue
    gb = game_ink(cell); fb = f.font.getbbox(ch, anchor='ls')
    if gb is None or fb[3] <= fb[1] or fb[3] / P > 1.0: continue   # (letters with tails left out)
    bases.setdefault(block(cell), []).append(gb[3] - fb[3] / P)
base = {b: float(np.median(v)) for b, v in bases.items()}
print('baselines (texels from a cell\'s top):', {b: round(v, 2) for b, v in base.items()})

origin = np.full(NC, np.nan, np.float32); adv = np.zeros(NC, np.float32); lift = np.zeros(NC, np.float32)
done = {}
for cell in range(NC):
    r, c = divmod(cell, W // 32)
    g = a[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32]
    if not (g[..., 3] > 0).any(): continue
    y0, x0 = r * C, c * C
    ch = names.get(cell)
    gb = game_ink(cell)
    f = font_for(cell, ch) if ch is not None else None
    if f is not None and gb is not None:
        m = f.render(ch)
        hb = ink_box(m > 0.25)
        if hb is not None:
            # across: the ink's centre where the game's is; the pen then starts dx from the canvas's middle
            dx = int(round((gb[0] + gb[2]) / 2 * P - (hb[0] + hb[2]) / 2))
            bl = base.get(block(cell)) if on_baseline(ch) else None
            if bl is not None:
                # the baseline on the block's, the letter raised in its cell as far as its tail (p, g) needs to end
                # inside it, while its top stays in (xihdui draws the cell that much lower: it lands where it would);
                # what still does not fit drawn shorter: a tail below the baseline, an accent above it (É)
                Cs = C * SS
                ink = ink_box(m > 0.02)
                need = (ink[3] - Cs) / P + bl - (32 - 0.5); room = bl - (Cs - ink[1]) / P - 0.5
                lift[cell] = max(0.0, min(need, room))
                b0 = (bl - lift[cell]) * P                          # (the baseline: in the cell, in the drawing)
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
            origin[cell] = (C * SS + dx) / P; adv[cell] = f.font.getlength(ch) / P
            if cell < 96 and ch in '“’‘' and adv[cell] > 0.7 * f.size:
                # (the game's quotes, in a Japanese font full-width, an em wide: given the straight quote's side
                # bearings)
                xs = np.nonzero((cov > 0.25).any(0))[0]; sb = f.font.getbbox("'", anchor='ls')
                lsb, rsb = sb[0] / P, (f.font.getlength("'") - sb[2]) / P
                origin[cell] = xs.min() / K - lsb; adv[cell] = (xs.max() + 1 - xs.min()) / K + lsb + rsb
            done[f.name()] = done.get(f.name(), 0) + 1
            continue
    # the game's own, enlarged: its colour smoothly, where it has ink as it does
    rgb = np.asarray(Image.fromarray(g[..., :3]).resize((C, C), Image.BICUBIC))
    al = np.asarray(Image.fromarray(g[..., 3]).resize((C, C), Image.NEAREST))
    hd[y0:y0 + C, x0:x0 + C] = np.dstack([rgb, al])
# the space (drawn by the game, empty): its origin at the cell's left, the Latin font's advance
origin[0] = 0; adv[0] = latin.font.getlength(' ') / P
Image.fromarray(hd, 'RGBA').save(out)

# kerning between the letters on baselines, each font's among its own (kana and kanji have none in Rodin's pair
# kerning); a font without pair kerning (Nimbus Sans L's files) has none
pairs = []
for f in {id(latin): latin, id(cjk): cjk}.values():
    kc = {ch: cell for cell, ch in sorted(names.items(), reverse=True) if on_baseline(ch) and block(cell) != 3 and font_for(cell, ch) is f}
    try: upm, _, kern = kerning(f.path, list(kc))
    except (KeyError, TypeError, struct.error): continue
    pairs += [(kc[x], kc[y], v * f.size / upm) for (x, y), v in kern.items() if v]
pairs.sort()
with open(mout, 'wb') as fo:
    fo.write(b'HDB2' + struct.pack('<I', NC))
    fo.write(np.stack([origin, adv, lift], 1).astype('<f4').tobytes())
    fo.write(struct.pack('<I', len(pairs)))
    for x, y, v in pairs: fo.write(struct.pack('<HHf', x, y, v))
print('cells drawn:', ', '.join(f'{n} from {k}' for k, n in done.items()) + f'; the rest the game\'s, enlarged -> {out} '
      f'{W * K}x{H * K}; {len(pairs)} kerning pairs -> {mout}')
