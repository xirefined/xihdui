"""How a glyph of the small menu font is drawn in HD (shared by make_glyph_atlas.py and preview_small.py).

Letters and digits: the font at one scale for the whole font (the game's cap height; a width scale taken from the
game's own glyphs), optionally leaned back toward upright, each centred where the game's glyph is. Punctuation and
symbols in 'game' mode: the font's glyph stretched into the game's own fill box (the tall + and the like); in
'natural' mode, the font's own shape. Symbols that are no letter of a font (the cursor, the button shapes): the
game's pixels, smoothed. Sizes are in texels of the small font; R atlas pixels per texel."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fastimg import rank

SS = 4
SLANT = 0.2126                  # tan of the obliques' 12 degrees (Helvetica Condensed Oblique and its weights)
# upright fonts the game slanted by software: the slant (tan) that fits its own letters best
SLANTED = {('Bookman Old Style', 'Bold'): 0.18, ('TeX Gyre Bonum', 'Bold'): 0.18}
SYMBOLS = {'cursor', 'circle', 'triangle', 'square', 'cross', '©'}
SMALL_CHAR = {'…': '…', '©': '©'}

def char_of(name):
    if name.startswith(('tiny', 'small', 'grid')): return name[-1]   # (grid<char>: the text-input sheet's grid, wordtool_font.py)
    return SMALL_CHAR.get(name, name)

# in Square Enix's shapes, these are fitted into the game's own box (the tall +, the flat /, the long dash); every
# other glyph is the font's own, at its one scale
GAME_SHAPES = set('+-/')

def uniform(name):
    """drawn at the font's one scale, rather than fitted into the game's box"""
    return name not in GAME_SHAPES and name not in SYMBOLS

def parse_spec(spec):
    """'<font file>[@key=value...]': upright (degrees), weight (texels bolder), fit (1: letters' widths brought
    toward the game's, 0: the font's own), xs (a width scale instead of one taken from the game's glyphs), radius
    (outline, texels), outline (its brightness), fill (the letters' brightness), fitfile (fit_small.py's per-glyph fit,
    a path relative to this folder). Returns (path, options)."""
    path, *rest = spec.split('@')
    opts = {}
    for kv in rest:
        k, _, v = kv.partition('=')
        try: opts[k] = float(v)
        except ValueError: opts[k] = v
    return path, opts

def embolden(f, px):
    """f grown by px pixels all round (a fraction blends the two nearest whole widths; negative thins)"""
    if abs(px) < 1e-3: return f
    kind = 'max' if px > 0 else 'min'
    a = abs(px); k0 = int(np.floor(a)); t = a - k0
    def grow(k): return f if k == 0 else np.asarray(rank(Image.fromarray(f, 'F'), 2 * k + 1, kind), np.float32)
    return grow(k0) * (1 - t) + grow(k0 + 1) * t if t > 1e-3 else grow(k0)

class Font:
    def __init__(self, path, S, R, upright=0.0, weight=0.0, fit=True, xs=None):
        """S: small_font.json; upright: degrees to lean the font back (capitals and digits only: the game's pixel
        artist drew their stems straight); fit: bring each letter's width toward the game's (a little)"""
        self.path, self.S, self.R, self.upright, self.weight = path, S, R, upright, weight
        self.base = SLANTED.get(ImageFont.truetype(path, 10).getname(), 0.0)
        if self.base: self.upright = 0.0          # (its slant is the game's already)
        self.fit = (0.8, 1.15) if fit else (1.0, 1.0)
        self.over = {}                  # per-glyph adjustments (fit_small.py): dx (texels), xscale, weight
        self.cap = S['H']['baseline'] - S['H']['fill'][1]
        f0 = ImageFont.truetype(path, 200)
        probe = Image.new('L', (400, 400), 0); ImageDraw.Draw(probe).text((50, 300), 'H', font=f0, fill=255, anchor='ls')
        ys = np.nonzero(np.asarray(probe).max(axis=1) > 127)[0]
        self.size = 200 * self.cap * R * SS / (ys.max() - ys.min() + 1)
        self.fnt = ImageFont.truetype(path, int(round(self.size)))
        self.xs = 1.0
        widths = []
        for name, g in S.items():
            if not (len(char_of(name)) == 1 and char_of(name).isalnum()) or char_of(name) in 'Iil1jJ': continue
            f, ox, oy = self._draw(char_of(name), 1.0, 0.0)
            cols = np.nonzero((f > 0.5).any(axis=0))[0]
            if len(cols): widths.append(g['fill'][2] * R / (cols.max() - cols.min() + 1))
        self.xs = float(xs) if xs else float(np.median(widths))

    def _draw(self, ch, xs, lean, weight=None, kextra=0.0):
        R = self.R
        W, H = int((self.cap * 2.5 + 12) * R) * SS, int((self.cap * 2.4 + 8) * R) * SS
        px0, py0 = 6 * R * SS, int((self.cap * 1.5 + 4) * R * SS)
        im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).text((px0, py0), ch, font=self.fnt, fill=255, anchor='ls')
        k = np.tan(np.radians(lean)) - self.base + kextra        # x' = x0 + (x - x0) * xs - k * (y0 - y): lean back about the baseline
        im = im.transform(im.size, Image.AFFINE, (1 / xs, -k, px0 - px0 / xs + k * py0, 0, 1, 0), resample=Image.BILINEAR)
        f = np.asarray(im, np.float32).reshape(H // SS, SS, W // SS, SS).mean(axis=(1, 3)) / 255
        wt = self.weight if weight is None else weight
        f = embolden(f, wt * R)                       # bolder: the game's pixel strokes are whole texels
        return f, px0 / SS, py0 / SS

    def glyph(self, name, mode):
        """fill coverage at R px per texel; (ox, oy): the pen in it (px), at the ink box's left edge on the baseline;
        sq: where that pen goes, in texels from the game's ink box's left edge; adv: the glyph's own advance"""
        R, g = self.R, self.S[name]
        ix, iy, iw, ih = g['ink']; fx, fy, fw, fh = g['fill']
        ch = char_of(name)
        if name in SYMBOLS or (mode == 'game' and not uniform(name)):
            if name in SYMBOLS:
                m = Image.fromarray((np.array(g['mask'], np.float32) * 255).astype(np.uint8))
                f = np.asarray(m.resize((fw * R, fh * R), Image.BICUBIC), np.float32) / 255
                f = np.clip((f - 0.5) * 3 + 0.5, 0, 1)
            else:
                im = Image.new('L', (int(self.cap * 3 * R * SS) + 40, int(self.cap * 3 * R * SS) + 40), 0)
                ImageDraw.Draw(im).text((20, int(self.cap * 2.2 * R * SS)), ch, font=self.fnt, fill=255, anchor='ls')
                a = np.asarray(im)
                yy, xx = np.nonzero(a > 127)
                crop = im.crop((xx.min(), yy.min(), xx.max() + 1, yy.max() + 1)).resize((fw * R * SS, fh * R * SS), Image.LANCZOS)
                f = np.asarray(crop, np.float32).reshape(fh * R, SS, fw * R, SS).mean(axis=(1, 3)) / 255
            pad = R + 2
            fill = np.zeros((fh * R + 2 * pad, fw * R + 2 * pad), np.float32); fill[pad:-pad, pad:-pad] = f
            return fill, pad - R, pad + (g['baseline'] - fy) * R, 0.0, float(iw)
        lean = self.upright if (ch.isupper() or ch.isdigit() or getattr(self, 'leanall', False)) else 0.0
        ov = self.over.get(name)
        if ov is not None:                               # fitted to the game's pixels: its own width, weight, offset
            xs = self.xs * ov.get('xscale', 1.0)
            fill, ox, oy = self._draw(ch, xs, lean, ov.get('weight'))
            cols = np.nonzero((fill > 0.5).any(axis=0))[0]
            fcx = ((cols.min() + cols.max() + 1) / 2 - ox) / R if len(cols) else 0.0
            ox -= R
            adv = self.fnt.getlength(ch) * xs / (R * SS) + 2.0
            return fill, ox, oy, float(fw / 2 - fcx + ov.get('dx', 0.0)), float(adv)
        fill, ox, oy = self._draw(ch, self.xs, lean)
        cols = np.nonzero((fill > 0.5).any(axis=0))[0]
        want = 1.0
        if len(cols) and ch.isalnum():   # each letter's width brought toward the game's, a little (an M as wide)
            want = min(max(fw * R / (cols.max() - cols.min() + 1), self.fit[0]), self.fit[1])
            # widening a slanted letter would slant it more: the shear is corrected so its slant stays the font's
            if abs(want - 1) > 0.02: fill, ox, oy = self._draw(ch, self.xs * want, lean, kextra=(self.base or SLANT) * (1 - 1 / want))
            else: want = 1.0
        cols = np.nonzero((fill > 0.5).any(axis=0))[0]
        fcx = ((cols.min() + cols.max() + 1) / 2 - ox) / R if len(cols) else 0.0   # our fill's centre from the pen
        ox -= R                                                                   # the pen one outline before
        adv = self.fnt.getlength(ch) * self.xs * want / (R * SS) + 2.0           # narrowed with the letter
        sq = 1 + fw / 2 - (fcx + 1)        # our fill centred on the game's (both measured from the ink box's left)
        return fill, ox, oy, float(sq), float(adv)

def ink_of(fill, radius_px):
    """the outline layer: everything within radius_px of the fill's edge, anti-aliased at the pixel"""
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
