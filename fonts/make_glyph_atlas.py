"""The glyph atlas for xihdui' relayout. Each glyph set (0: the nameplate font, 1: the damage numbers) is drawn once
per glyph, unclipped, in its font at one uniform scale (the fit's median width and height: the font's own proportions,
not Square Enix's squeezed cells), as two layers, outline and fill, each in its own slot; with the font's advance
widths and GPOS kerning in game texels. The DLL recognises each glyph quad the game draws by its texture rectangle
on the sheet, then lays the name (or number) out again.

File xh_glyphs.bin (little endian):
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
from fastimg import rank, sq_dist, BIG

out, prev = sys.argv[1:3]
SETS, SMALLS = [], []
for i, a in enumerate(sys.argv):
    if a == '--set': SETS.append(sys.argv[i + 1:i + 6])
    if a == '--small': SMALLS.append(sys.argv[i + 1:i + 5])       # <small_font.json> <51.DAT> <font> <game|natural>
    # --titles <title_font.json> <51.DAT> <font>: the window title letters, the set after the small font's
    if a == '--titles': SMALLS.append(sys.argv[i + 1:i + 4] + ['natural', True])
    if a == '--cells': SMALLS.append(['cells'] + sys.argv[i + 1:i + 3])   # <font.json> <sheet.tex>: the game's own letters (build_cells)
    if a == '--no-titles': SMALLS.append(None)                     # (a set not made: the ones after it keep their numbers)
R = 6                       # atlas pixels per game texel
SS = 4                      # supersampling for the fill
# small-font cells the game uses inside names (found in a frame log, and in a capture's text.txt): period, comma,
# apostrophe ("Fomor's Bats"), hyphen ("Young Opo-opo"), space
NAME_EXTRA = {'.': ((23, 13, 4, 11), 1), ',': ((1, 11, 6, 13), 1), "'": ((72, 0, 5, 7), 1), '-': ((11, 13, 8, 8), 1),
              ' ': ((0, 0, 4, 8), 2)}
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
    # a sign the font has none of (the race list's male and female signs in the free fonts' TeX Gyre Heros) is drawn from
    # Noto Sans Symbols 2 (shipped in fonts\free): with the font's own "no glyph" box it read "Hume \u25a1"
    sym = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'free', 'NotoSansSymbols2-Regular.ttf')
    fsym = ImageFont.truetype(sym, int(round(size))) if os.path.exists(sym) else None
    nomark = fnt.getmask('\U0010fffd')
    def lacks(ch):
        m = fnt.getmask(ch)
        return m.size == nomark.size and bytes(m) == bytes(nomark)
    other = {c: fsym for c in singles if fsym is not None and c.strip() and ord(c) > 0x7f and lacks(c)}
    if other: print('  from Noto Sans Symbols 2 (the font has none):', ' '.join('U+%04X' % ord(c) for c in other))
    T = EM / upem * XS                                                                # font units -> texels
    for word in (c for c in glyphs if len(c) > 1):                                   # a word on the sheet ("Miss!")
        adv[word] = fnt.getlength(word) / (R * SS) * XS / T
    for c, f in other.items(): adv[c] = f.getlength(c) / (R * SS) * XS / T

    def render(ch):
        """fill coverage and ink coverage at R px per texel, with the pen origin (baseline, left) position in px"""
        W, H = int((CAPS * 1.2 * len(ch) + 30) * R * SS) // SS * SS, int((CAPS * 1.8 + 12) * R * SS) // SS * SS
        ox, oy = 12 * R * SS, int((CAPS * 1.35 + 6) * R * SS)
        img = Image.new('L', (W, H), 0)
        ImageDraw.Draw(img).text((ox, oy), ch, font=other.get(ch, fnt), fill=255, anchor='ls')
        img = img.transform(img.size, Image.AFFINE, (1 / XS, 0, ox - ox / XS, 0, 1 / YS, oy - oy / YS), resample=Image.BILINEAR)
        k = int(round(WEIGHT * R * SS))
        if k > 0: img = rank(img, 2 * k + 1, 'max')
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
        # (each pixel's distance to the letter, exact as far as the outline reaches: fastimg.sq_dist)
        D = sq_dist(m, int(np.ceil(RADIUS * R)) + 2)
        dist = np.where(D[near] >= BIG, 1e9, np.sqrt(D[near].astype(np.float64)))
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
    D = sq_dist(m, int(np.ceil(radius_px)) + 2)   # (exact as far as the outline reaches: fastimg.sq_dist)
    d = np.where(D >= BIG, 1e9, np.sqrt(D.astype(np.float64))); d[m] = 0
    return np.maximum(np.clip(radius_px - d + 0.5, 0, 1), fill)

# natural punctuation in the nameplate font, for small-font glyphs drawn beside nameplate digits ("1163/1163", "21:30")
NAME_PUNCT = ':%()-+\'_\u2026\u2044'    # (_: the title screen's version, ver.30261006_0; U+2044: the slash of a count drawn as a fraction, 33/50: as bold as the digits)

# the window titles' set also has these, drawn from the font with no cell of the game's (a title of your own)
TITLE_EXTRA = '0123456789.,:;!?\'"-+&/()#%*@~_=<>[]' + 'àáâãäèéêëìíîïñòóôõöùúûü'
# (the accented letters: the software keyboard's, drawn whole in place of its letter-and-accent pairs: the DLL's composed())

# controller face buttons, for the "+" of a menu hint ("+ : Sort"): Kenney's Input Prompts (CC0, ui\prompts), drawn as
# glyphs of the menu font (the button's shape, a disc with the symbol cut out, as the fill; the font's outline round
# it), so they take the text's colour. Codepoint 0xF7A0 + button: A, B, X, Y (Xbox's; Nintendo's are the same letters,
# placed differently: the DLL places them), cross, circle, square, triangle.
PROMPTS = ['xbox_button_a', 'xbox_button_b', 'xbox_button_x', 'xbox_button_y',
           'playstation_button_cross', 'playstation_button_circle', 'playstation_button_square', 'playstation_button_triangle']
PROMPT_CP = 0xF7A0
# and the keyboard's key for it, Numpad + (Kenney's numpad plus keycap): codepoint 0xF7B0
PROMPT_KEY, PROMPT_KEY_CP = 'keyboard_numpad_plus', 0xF7B0
# the camera's ("Change View" in the character creator, as the PS2 version showed it): the right stick pressed, by
# style (Xbox's, PlayStation's R3, Switch's) from 0xF7C0, and the keyboard's key, Numpad 5 (Kenney's 5 keycap: it has no
# numpad 5 of its own), 0xF7C8
VIEW_PROMPTS, VIEW_CP = ['xbox_stick_r_press', 'playstation_button_r3', 'switch_stick_r_press'], 0xF7C0
VIEW_KEY, VIEW_KEY_CP = 'keyboard_5', 0xF7C8

KEY_SIDE = 86                  # the keycap's side on Kenney's 128 canvas (the buttons are 96 across; a square looks larger)

def square_key(im):
    """Kenney's Numpad + is the tall key (two rows): made a square one, as an ordinary key. Its rounded top and bottom
    (as tall as its corners) kept, the plain rows between them, round the +, cut to the key's width; then scaled to
    KEY_SIDE and centred on the canvas."""
    a = np.asarray(im)
    ys, xs = np.nonzero(a[..., 3] > 20)
    t, b, l, r = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    w, h = r - l, b - t
    k = a[t:b, l:r]
    edge = k[:, 0, 3] > 20                            # (the corner's height: where its left edge column starts)
    cr = int(np.argmax(edge)) if edge.any() else w // 6
    mid = (h - 2 * cr)                                # the plain middle; kept: w - 2 * cr of it, about the +
    keep = w - 2 * cr
    m0 = cr + (mid - keep) // 2
    sq = np.concatenate([k[:cr], k[m0:m0 + keep], k[h - cr:]], axis=0)
    sqi = Image.fromarray(sq, 'RGBA').resize((KEY_SIDE, KEY_SIDE), Image.LANCZOS)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.paste(sqi, ((im.size[0] - KEY_SIDE) // 2, (im.size[1] - KEY_SIDE) // 2))
    return out

def fit_key(im):
    """an ordinary (square) keycap of Kenney's at KEY_SIDE, centred on the canvas: as large as the Numpad + made square"""
    a = np.asarray(im)
    ys, xs = np.nonzero(a[..., 3] > 20)
    k = Image.fromarray(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 'RGBA').resize((KEY_SIDE, KEY_SIDE), Image.LANCZOS)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.paste(k, ((im.size[0] - KEY_SIDE) // 2, (im.size[1] - KEY_SIDE) // 2))
    return out

def prompt_glyphs(setno, cap, base, RADIUS, FILL, OUTL):
    pdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ui', 'prompts')
    items = []
    D = cap * 1.8                                              # (Kenney's canvas, with its margin: the button itself about
                                                               #  1.35 capitals tall, in line with the text)
    size = max(4, int(round(D * R)))
    for style, suffix in enumerate(('',)):
        names = [(PROMPT_CP + style * 8 + i, n) for i, n in enumerate(PROMPTS)] + [(PROMPT_KEY_CP + style, PROMPT_KEY)]
        names += [(VIEW_CP + i, n) for i, n in enumerate(VIEW_PROMPTS)] + [(VIEW_KEY_CP, VIEW_KEY)]
        for pos, (cp, name) in enumerate(names):
            path = os.path.join(pdir, name + suffix + '.png')
            if not os.path.exists(path): continue
            src = Image.open(path).convert('RGBA')
            if name == PROMPT_KEY: src = square_key(src)
            if name == VIEW_KEY: src = fit_key(src)
            a = np.asarray(src.resize((size, size), Image.LANCZOS), np.float32)[..., 3] / 255
            m = 2 * R
            fill = np.zeros((size + 2 * m, size + 2 * m), np.float32)
            fill[m:m + size, m:m + size] = a
            ox, oy = m - 0.5 * R, m + (cap * 0.5 + D * 0.5) * R   # (the pen half a texel left; centred on the capitals)
            ink = ink_of(fill, RADIUS)
            ys_, xs_ = np.nonzero(ink > 0.002)
            tt, b, l, r = ys_.min() - 1, ys_.max() + 2, xs_.min() - 1, xs_.max() + 2
            items.append(dict(ch='prompt%d_%d' % (style, pos), cp=cp, cell=(0, 0, 0, 0), kind=3, set=setno,
                              res=2, adv=D + 1.0, sq=0.0, base=base, outl=OUTL,
                              slot=dict(fill=fill[tt:b, l:r], ink=ink[tt:b, l:r], flum=np.full((b - tt, r - l), FILL), ox=ox - l, oy=oy - tt)))
    return items

def build_small(setno, sj, dat, fpath, mode, titles=False):
    """The small font (menu labels and buttons), drawn as small_render.py says: 'game' keeps Square Enix's shapes
    where they are their own (the tall +), 'natural' is the font's throughout. Cells are the glyphs' ink boxes (fill
    and outline), matched by the rectangle the game draws containing the fill."""
    from measure import sheet
    from small_render import Font, char_of, parse_spec, SYMBOLS as SYMS
    S = json.load(open(sj, encoding='utf-8'))
    _, rgba = sheet(dat)
    lum = rgba[..., :3].mean(-1) / 255
    path, o = parse_spec(fpath)                                # <font>[@key=value...] (small_render.parse_spec)
    if 'fill' in o: FILL = o['fill']                           # (given: the sheet may not be this one, nor its size)
    else: FILL = float(np.median([lum[g['fill'][1] + y, g['fill'][0] + x] for g in S.values() for y, row in enumerate(g['mask']) for x, v in enumerate(row) if v]))
    RADIUS = o.get('radius', 1.0) * R                          # the game's outline: one texel
    OUTL = o.get('outline', 0.0)
    font = Font(path, S, R, o.get('upright', 0.0), o.get('weight', 0.0), bool(o.get('fit', 1)), o.get('xs'))
    font.leanall = bool(o.get('leanall', 0))                  # the lean for every letter (one slant throughout)
    if o.get('fitfile'):                                       # each glyph fitted to the game's pixels
        font.over = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), o['fitfile']), encoding='utf-8'))['glyphs']
    items = []
    for name, g in S.items():
        ix, iy, iw, ih = g['ink']
        ch = char_of(name)
        # (the title sheet's abbreviations: not letters of a font; but a sheet's words marked as such, written in it
        # whole: the character creator's STR, DEX)
        if len(ch) != 1 and name not in SYMS and not g.get('word'): continue
        cp = ord(ch) if len(ch) == 1 and name not in SYMS and not name.startswith(('tiny', 'small')) else next(private)
        fill, ox, oy, sq, adv = font.glyph(name, mode)
        ys_, xs_ = np.nonzero(fill > 0.002)                    # trimmed first: the outline is measured per pixel
        t0, l0 = max(0, ys_.min() - 2 * R), max(0, xs_.min() - 2 * R)
        fill = fill[t0:ys_.max() + 2 * R + 1, l0:xs_.max() + 2 * R + 1]; ox -= l0; oy -= t0
        ink = ink_of(fill, RADIUS)
        ys_, xs_ = np.nonzero(ink > 0.002)
        t, b, l, r = ys_.min() - 1, ys_.max() + 2, xs_.min() - 1, xs_.max() + 2
        fill, ink = fill[t:b, l:r], ink[t:b, l:r]
        items.append(dict(ch=name, cp=cp, cell=(ix, iy, iw, ih), kind=3, set=setno, res=1, adv=adv, sq=float(sq),
                          base=float(g['baseline'] - iy) + float(o.get('drop', 0)), outl=OUTL,
                          slot=dict(fill=fill, ink=ink, flum=np.full(fill.shape, FILL), ox=ox - l, oy=oy - t)))
    if titles:                                                 # (as an 'n' of the game's, but found by codepoint only)
        have = {it['cp'] for it in items}
        for ch in TITLE_EXTRA:
            if ord(ch) in have: continue
            S[ch] = dict(S['n'])
            fill, ox, oy, sq, adv = font.glyph(ch, mode)
            ys_, xs_ = np.nonzero(fill > 0.002)
            if not len(ys_): continue
            t0, l0 = max(0, ys_.min() - 2 * R), max(0, xs_.min() - 2 * R)
            fill = fill[t0:ys_.max() + 2 * R + 1, l0:xs_.max() + 2 * R + 1]; ox -= l0; oy -= t0
            ink = ink_of(fill, RADIUS)
            ys_, xs_ = np.nonzero(ink > 0.002)
            t, b, l, r = ys_.min() - 1, ys_.max() + 2, xs_.min() - 1, xs_.max() + 2
            fill, ink = fill[t:b, l:r], ink[t:b, l:r]
            items.append(dict(ch='t' + ch, cp=ord(ch), cell=(0, 0, 0, 0), kind=3, set=setno, res=2, adv=adv, sq=0.0,
                              base=float(S['n']['baseline'] - S['n']['ink'][1]), outl=OUTL,
                              slot=dict(fill=fill, ink=ink, flum=np.full(fill.shape, FILL), ox=ox - l, oy=oy - t)))
    if not titles:                                             # the controller buttons, for menu hints
        items += prompt_glyphs(setno, float(font.cap), float(S['n']['baseline'] - S['n']['ink'][1]), RADIUS, FILL, OUTL)
    print(f'set {setno}: small font, {mode}, {os.path.basename(fpath)}, cap {font.cap} texels, width {font.xs:.2f}, fill {FILL:.2f}, {len(items)} glyphs')
    return items

def build_cells(setno, sj, tex):
    """A sheet's letters as the game's own pixels, enlarged smoothly (premultiplied, bicubic): where there is no font to
    draw them in, for the few words xihdui writes with them (the Change View hint)"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    from textures import load
    rgba = load(tex)[0].astype(np.float32)
    amax = max(rgba[..., 3].max(), 1)
    al = np.clip(rgba[..., 3] / amax, 0, 1); lit = al * rgba[..., :3].mean(-1) / 255
    items = []
    for ch, g in json.load(open(sj, encoding='utf-8')).items():
        if len(ch) != 1 or g.get('word'): continue
        x, y, w, h = g['ink']
        def big(v):
            c = np.zeros((h + 2, w + 2), np.float32); c[1:-1, 1:-1] = v[y:y + h, x:x + w]
            return np.clip(np.asarray(Image.fromarray(c).resize(((w + 2) * R, (h + 2) * R), Image.BICUBIC)), 0, 1)
        ink, l = big(al), big(lit)
        fill = np.clip(l / max(float(lit[y:y + h, x:x + w].max()), 0.05), 0, 1)
        items.append(dict(ch=ch, cp=ord(ch), cell=(x, y, w, h), kind=3, set=setno, res=1, adv=float(w - 1), sq=0.0, base=float(g['baseline'] - y), outl=0.0,
                          slot=dict(fill=fill, ink=np.maximum(ink, fill), flum=np.full(fill.shape, 0.9, np.float32), ox=float(R), oy=float((g['baseline'] - y + 1) * R))))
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
        im = Image.new('L', (W, H), 0)
        xs = XS
        if ch == '\u2044':
            # a stroke as thick as the digits' stems (the 1's), leaning like the font's slash, three quarters of a cap high
            f1 = Image.new('L', (W, H), 0); ImageDraw.Draw(f1).text((px0, py0), '1', font=fnt, fill=255, anchor='ls')
            row = np.asarray(f1)[int(py0 - float(caps) * R * SS * 0.5)]
            stem = max(1, (row > 127).sum()) * XS * 1.15
            hgt = float(caps) * R * SS * 0.78; lean = hgt * 0.95       # (a fraction's slash: about 45 degrees)
            y0s, y1s = py0 - float(caps) * R * SS * 0.04, py0 - float(caps) * R * SS * 0.04 - hgt
            ImageDraw.Draw(im).polygon([(px0, y0s), (px0 + stem, y0s), (px0 + stem + lean, y1s), (px0 + lean, y1s)], fill=255)
            ell_adv = (stem + lean + 0.5 * R * SS) / (R * SS)
        elif ch == '\u2026':
            # three round dots, each as tall as the font's period (a little smaller), drawn as discs at the
            # supersampled size (smooth edges; not the period narrowed to the names' width, which made blocky
            # ovals), close enough that their outlines just overlap
            fdot = ImageFont.truetype(fpath, int(round(size * 0.88)))
            l0, t0, r0, b0 = fdot.getbbox('.', anchor='ls')
            dia = (b0 - t0); cy = py0 + (t0 + b0) * 0.5
            pitch = dia + 1.0 * ol['radius_px'] * R * SS
            dr = ImageDraw.Draw(im)
            for i in range(3):
                x = px0 + i * pitch
                dr.ellipse([x, cy - dia * 0.5, x + dia, cy + dia * 0.5], fill=255)
            ell_adv = (2 * pitch + dia + 0.3 * R * SS) / (R * SS)
        else:
            ImageDraw.Draw(im).text((px0, py0), ch, font=fnt, fill=255, anchor='ls')
            im = im.transform(im.size, Image.AFFINE, (1 / xs, 0, px0 - px0 / xs, 0, 1, 0), resample=Image.BILINEAR)
        k = int(round(fit['weight_px'] * R * SS))
        if k > 0: im = rank(im, 2 * k + 1, 'max')
        f = np.asarray(im, np.float32).reshape(H // SS, SS, W // SS, SS).mean(axis=(1, 3)) / 255
        ink = ink_of(f, ol['radius_px'] * R)
        ys_, xs_ = np.nonzero(ink > 0.002)
        t, b, l, r = ys_.min() - 1, ys_.max() + 2, xs_.min() - 1, xs_.max() + 2
        items.append(dict(ch='p' + ch, cp=ord(ch), cell=(0, 0, 0, 0), kind=1, set=setno, res=2, adv=ell_adv if ch in '\u2026\u2044' else fnt.getlength(ch) / (R * SS) * xs,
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
        if s: items += build_cells(len(SETS) + n, *s[1:]) if s[0] == 'cells' else build_small(len(SETS) + n, *s)

# (glyphs added since a release packed last, so every other glyph keeps its slot: a slot moved samples its neighbours
# a little differently, and the replay gate sees the whole set change)
LATE = set(range(VIEW_CP, VIEW_CP + len(VIEW_PROMPTS))) | {VIEW_KEY_CP}
def late(it): return it['cp'] in LATE or (it.get('set') == 0 and it.get('kind') == 1 and it.get('ch') == '-')   # (the names' hyphen: 0.14.32)
items = [it for it in items if not late(it)] + [it for it in items if late(it)]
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
