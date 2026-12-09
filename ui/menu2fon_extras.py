"""Everything on the window title sheet (menu2fon) besides the title letters, drawn again for HD: the PlayOnline logo
(from a larger copy of it, ui\\art\\playonline.png), the four dots of
"Downloading data" (and other waits), the male and female signs (the character list's, traced in fonts\\charinfo_art.py, made smaller), the two sets of rank letters
(J E F G D ?) and the italic digits beside them, and the job and race abbreviations with their digits, slash and
brackets ("[BRD99/DNC55]Mit" in the search list). The game's are pixel art: white with a dark outline, at the game's
alpha scale (0x88 is opaque). Each is drawn from a font (the dots from geometry) at the
size and place of the game's, white with a dark outline. Run after ui\\titles.py, on its HD sheet (changed in place).
The italic digits are bold sans, slanted (the menus' font, narrower and further over), as the game's.
usage: menu2fon_extras.py <menu2fon.tex> <HD menu2fon.png> [preview.png] [--title <title_font.json> <font spec>]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load
sys.path.insert(0, here)
import gender_signs as gs

K = 4                # HD sheet texels per game texel
SS = 4               # drawn at K*SS, then reduced
AMAX = 136           # the game's opaque (its alpha is doubled when drawn)
FILL, EDGE = 0.93, 0.06
# the fonts chosen for the build (tools\fontroles.py), each None when there is none (that piece stays the game's)
from fontroles import path as font_for
ABBF = font_for('abbrev')
NIMB = font_for('labels')
NIMR = font_for('regular')
NIMBI = font_for('menu')

S = K * SS

def outlined(m, outline):
    """fill mask (0..1, at S per texel) -> RGBA float: white, with a dark outline of `outline` texels"""
    if outline > 0:
        rad = outline * S
        r = int(np.ceil(rad))
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
        disc = np.clip(rad + 0.5 - np.hypot(yy, xx), 0, 1)
        pad = np.pad(m, r)
        edge = np.zeros_like(m)
        for dy in range(2 * r + 1):
            for dx in range(2 * r + 1):
                if disc[dy, dx] > 0: edge = np.maximum(edge, pad[dy:dy + m.shape[0], dx:dx + m.shape[1]] * disc[dy, dx])
    else:
        edge = m
    A = np.maximum(m, edge * 0.9)
    L = np.where(A > 0, (m * FILL + (A - m) * EDGE) / np.maximum(A, 1e-6), EDGE)
    return np.dstack([L, L, L * 1.02, A]).clip(0, 1)

def text_mask(font_path, text, px, stroke=0):
    font = ImageFont.truetype(font_path, max(4, int(round(px))))
    l, t, r, b = font.getbbox(text)
    img = Image.new('L', (r - l + 8, b - t + 8), 0)
    ImageDraw.Draw(img).text((4 - l, 4 - t), text, font=font, fill=255)
    if stroke:                                               # (bolder by that many pixels all round)
        img = Image.new('L', (img.width + 2 * stroke, img.height + 2 * stroke), 0)
        ImageDraw.Draw(img).text((4 + stroke - l, 4 + stroke - t), text, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
    m = np.asarray(img, np.float32) / 255
    ys, xs = np.nonzero(m > 0.05)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def fit_text(font_path, text, box, outline=0.9, squeeze=True, stretch=False, xscale=1.0):
    """the text's ink (outline included) fitted to box = (x0, y0, x1, y1) in texels: its height, centred, widened
    xscale times, narrowed if wider. Returns (RGBA float at S per texel, x0, y0) in texels"""
    x0, y0, x1, y1 = box
    hh = (y1 - y0 - 2 * outline) * S
    m = text_mask(font_path, text, 200)
    px = 200 * hh / m.shape[0]
    m = text_mask(font_path, text, px)
    if m.shape[0] != round(hh):
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, m.shape[1]), max(1, int(round(hh)))), Image.LANCZOS), np.float32) / 255
    if xscale != 1.0:
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, round(m.shape[1] * xscale)), m.shape[0]), Image.LANCZOS), np.float32) / 255
    room = (x1 - x0 - 2 * outline) * S
    if (squeeze and m.shape[1] > room) or (stretch and m.shape[1] < room):   # to the box's width
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, int(room)), m.shape[0]), Image.LANCZOS), np.float32) / 255
    o = int(np.ceil(outline * S)) + 1
    m = np.pad(m, o)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return outlined(m, outline), cx - m.shape[1] / 2 / S, cy - m.shape[0] / 2 / S

def components(A, y0, y1, x0, x1, gap=1, thr=0):
    """column-separated pieces of the band: [(x0, x1)] (ink: alpha > thr)"""
    cols = (A[y0:y1, x0:x1] > thr).any(0)
    segs, s = [], None
    for i, on in enumerate(list(cols) + [False]):
        if on and s is None: s = i
        if not on and s is not None: segs.append([x0 + s, x0 + i]); s = None
    out = []
    for sg in segs:
        if out and sg[0] - out[-1][1] < gap: out[-1][1] = sg[1]
        else: out.append(sg)
    return out

def ink_box(A, y0, y1, x0, x1, thr=30):
    a = A[y0:y1, x0:x1] > thr
    ys, xs = np.nonzero(a)
    return x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1

class Sheet:
    def __init__(self, path=None, rgba=None):
        self.a = np.array(Image.open(path).convert('RGBA')).astype(np.float32) / 255 if path else rgba
    def clear(self, x0, y0, x1, y1):
        self.a[int(y0 * K):int(np.ceil(y1 * K)), int(x0 * K):int(np.ceil(x1 * K))] = 0
    def put(self, rgba, x, y):
        """rgba at S per texel, its top left at (x, y) texels: reduced to K and laid over (alpha at the game's scale)"""
        ox, oy = int(np.floor(x * K)), int(np.floor(y * K))
        fx, fy = x * K - ox, y * K - oy                       # the remainder, shifted in at the fine scale
        sh = np.zeros((rgba.shape[0] + SS, rgba.shape[1] + SS, 4), np.float32)
        ix, iy = int(round(fx * SS)), int(round(fy * SS))
        sh[iy:iy + rgba.shape[0], ix:ix + rgba.shape[1]] = rgba
        hh, ww = sh.shape[0] // SS, sh.shape[1] // SS
        sh = sh[:hh * SS, :ww * SS]
        pm = np.dstack([sh[..., :3] * sh[..., 3:4], sh[..., 3:4]])
        red = pm.reshape(hh, SS, ww, SS, 4).mean((1, 3))
        a = red[..., 3:4] * AMAX / 255
        col = np.where(red[..., 3:4] > 0, red[..., :3] / np.maximum(red[..., 3:4], 1e-6), 0)
        y0, x0 = max(0, oy), max(0, ox)
        y1, x1 = min(self.a.shape[0], oy + hh), min(self.a.shape[1], ox + ww)
        if y1 <= y0 or x1 <= x0: return
        src_a, src_c = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox], col[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        dst = self.a[y0:y1, x0:x1]
        oa = src_a + dst[..., 3:4] * (1 - src_a)
        oc = (src_c * src_a + dst[..., :3] * dst[..., 3:4] * (1 - src_a)) / np.maximum(oa, 1e-6)
        self.a[y0:y1, x0:x1] = np.dstack([oc, oa])
    def save(self, path):
        Image.fromarray((self.a * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(path)

ACCENTED = '\u00e4\u00ea\u00fc\u00df'         # (after SCH, in the titles' slanted letters)
BRACKET = 5.4                                # [ and ], texels, outline included
# --- the abbreviations: in the rectangles the game draws them from, Courier New Bold, on the caps' baseline ---
def grid(names, xs, y, w=24, h=10):
    return [(t, x, y, w, h) for t, x in zip(names, xs)]
ABBREVS = (grid(['WAR', 'MNK', 'WHM', 'BLM', 'RDM', 'THF', 'PLD', 'DRK', 'BST', 'BRD'], [0, 25, 50, 76, 101, 126, 152, 177, 202, 228], 184) +
           grid(['RNG', 'SAM', 'NIN', 'DRG', 'SMN'], [0, 26, 51, 76, 101], 194) +
           grid(list('0123456789'), [128, 139, 150, 161, 172, 183, 195, 205, 216, 227], 194, 8) +
           grid(['Hum', 'Elv', 'Tar', 'Gal', 'Mit'], [0, 26, 51, 76, 101], 204) +
           grid(['San', 'Bas', 'Win'], [139, 164, 190], 204) +
           [('/', 128, 203, 7, 11), ('[', 217, 203, 5, 12), (']', 230, 204, 6, 10)] +
           grid(['BLU', 'COR', 'PUP', 'DNC', 'SCH'], [0, 26, 51, 76, 102], 214) +
           [('GEO', 196, 214, 26, 10), ('RUN', 225, 214, 24, 10)])
CAP, BASE = 7.0, 8.0
# the abbreviations' digits (the search list's DRK99): as tall as the letters and level with them. The game draws a digit's
# cell a texel lower than the letters' beside it (50 of 53 times in the captures, measured), so they stand a texel higher in
# theirs; set on the letters' baseline, a little taller, they hung low beside DRK
DIGIT_CAP, DIGIT_LIFT = CAP, 1.0
SANS_H, SANS_W, SANS_BOLD = 7.6, 0.85, 5      # (bolder: beside a title's word its strokes are as thick)

def abbrev(text, w, h, outline=0.9, xscale=1.0, cap=None, inset=0.0, lift=0.0):
    """text on the letters' baseline (lift texels above it), cap tall (texels), centred in the cell (inset texels kept clear
    at its left)"""
    CAPH = CAP if cap is None else cap
    probe = ImageFont.truetype(ABBF, 200)
    capp = probe.getbbox('H')[3] - probe.getbbox('H')[1]
    font = ImageFont.truetype(ABBF, max(4, round(200 * CAPH * S / capp)))
    asc = font.getbbox('H')[1]
    l, t, r, b = font.getbbox(text)
    big = Image.new('L', (r - l + 4 * S, h * S), 0)
    ImageDraw.Draw(big).text((2 * S - l, (BASE - lift - CAPH) * S - asc), text, font=font, fill=255)
    m = np.asarray(big, np.float32) / 255
    room, ink = (w - 2 * outline - 0.4 - inset) * S, r - l
    if xscale != 1.0:                                      # (digits: widened to the game's)
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, round(big.width * xscale)), h * S), Image.LANCZOS), np.float32) / 255
        ink *= xscale
    if ink > room:
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, round(big.width * room / ink)), h * S), Image.LANCZOS), np.float32) / 255
    out = np.zeros((h * S, w * S), np.float32)
    x0 = round(inset * S) + (w * S - round(inset * S) - m.shape[1]) // 2
    sx0, dx0 = max(0, -x0), max(0, x0)
    n = min(m.shape[1] - sx0, w * S - dx0)
    out[:, dx0:dx0 + n] = m[:, sx0:sx0 + n]
    return outlined(out, outline)

def digit_xscale(A):
    """one width for all the digits: the font's are not as wide as the game's (whose cells sit close)"""
    font = ImageFont.truetype(ABBF, 200)
    cap = font.getbbox('H')[3] - font.getbbox('H')[1]
    ours, theirs = [], []
    for t, x, y, w, h in ABBREVS:
        if not t.isdigit(): continue
        b = font.getbbox(t); ours.append((b[2] - b[0]) * CAP / cap)
        bx = ink_box(A, y, y + h, x, x + w, thr=60); theirs.append(bx[2] - bx[0] - 1.8)
    return float(np.clip(np.mean(theirs) / np.mean(ours), 0.8, 1.6))

def enlarged(p):
    """a whole sheet enlarged K times, smoothly (premultiplied), at its own alpha scale: RGBA float"""
    a = p.astype(np.float32) / 255
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    up = np.stack([np.asarray(Image.fromarray(pm[..., i], 'F').resize((p.shape[1] * K, p.shape[0] * K), Image.BICUBIC)) for i in range(4)], -1).clip(0, 1)
    col = np.where(up[..., 3:4] > 1e-4, up[..., :3] / np.maximum(up[..., 3:4], 1e-4), 0)
    return np.dstack([col.clip(0, 1), up[..., 3:4]]).astype(np.float32)

def sans_digit(ch, bx):
    """a digit as the game's: bold sans, slanted further than the menus' italic, narrow (its closest of the fonts tried,
    2026-11-24), standing at the foot of the game's fill, centred on the game's box"""
    m = text_mask(NIMBI, ch, 240, stroke=SANS_BOLD); k = 0.12
    im = Image.fromarray((np.pad(m, ((0, 0), (0, int(k * m.shape[0]) + 2))) * 255).astype(np.uint8))
    m = np.asarray(im.transform(im.size, Image.AFFINE, (1, k, -k * im.height, 0, 1, 0), Image.BILINEAR), np.float32) / 255
    xs = np.nonzero((m > 0.05).any(0))[0]; m = m[:, xs.min():xs.max() + 1]
    h = round(SANS_H * S); w = round(m.shape[1] * h / m.shape[0] * SANS_W)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255
    pad = int(np.ceil(0.9 * S)) + 1
    return outlined(np.pad(m, pad), 0.9), (bx[0] + bx[2]) / 2 - w / 2 / S - pad / S, 109 - SANS_H - pad / S

if __name__ == '__main__' and sys.argv[1] == '--georun':
    # the second sheet GEO and RUN were added to (under Japanese option labels): enlarged, GEO and RUN drawn again
    ref, _ = load(sys.argv[2])
    sh = Sheet(rgba=enlarged(ref))
    for t, x in (('GEO', 0), ('RUN', 29)):
        sh.clear(x, 118, x + 25, 128)
        sh.put(abbrev(t, 24, 10), x, 118)
    sh.save(sys.argv[3])
    print('GEO and RUN drawn; the rest enlarged')
elif __name__ == '__main__':
    tfont = None
    if '--title' in sys.argv:
        import json
        sys.path.insert(0, os.path.join(here, '..', 'fonts'))
        from small_render import Font, parse_spec
        i = sys.argv.index('--title'); gj, spec = sys.argv[i + 1:i + 3]; del sys.argv[i:i + 3]
        fp, o = parse_spec(spec)
        tfont = Font(fp, json.load(open(gj, encoding='utf-8')), S, upright=0.0, weight=0.0, fit=bool(o.get('fit', 1)), xs=o.get('xs'))
    ref, _ = load(sys.argv[1])
    A = ref[..., 3].astype(int)
    sh = Sheet(sys.argv[2])
    done = []
    # the title letters with accents (and the German ss), in the titles' own font: where the game's stand, on their foot
    if tfont:
        comps = components(A, 214, 224, 138, 182, gap=2, thr=60)
        if len(comps) == len(ACCENTED):
            boxes = [ink_box(A, 214, 224, a, b, thr=60) for a, b in comps]
            sh.clear(138, 214, 182, 224)
            for ch, (x0, y0, x1, y1) in zip(ACCENTED, boxes):
                f, px0, py0 = tfont._draw(ch, tfont.xs, 0.0)
                ys, xs = np.nonzero(f > 0.05); m = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                foot = (ys.max() + 1 - py0) / S              # (how far it reaches under the baseline)
                top = 222 + foot - m.shape[0] / S
                if top < 214.6:                              # (the sheet's row above holds other letters)
                    h = int((222 + foot - 214.6) * S); m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((m.shape[1], h), Image.LANCZOS), np.float32) / 255; top = 214.6
                pad = int(np.ceil(0.9 * S)) + 1
                sh.put(outlined(np.pad(m, pad), 0.9), (x0 + x1) / 2 - m.shape[1] / 2 / S - pad / S, top - pad / S)
            done.append('%s (%s)' % ('a e u ss with their marks', os.path.basename(tfont.path)))
        else: print('skipped the accented letters: %d pieces' % len(comps))
    # the abbreviations
    if ABBF:
        dx = digit_xscale(A)
        for t, x, y, w, h in ABBREVS: sh.clear(max(0, x - 1), y, min(256, x + w + 1), y + h)
        for t, x, y, w, h in ABBREVS:
            gx0, gy0, gx1, gy1 = ink_box(A, y, y + h, x, x + w, thr=60)
            if t in '[]':                                  # (the pair one size: the game cuts the [ at its cell's edge)
                if t == '[': gx1 = gx0 + BRACKET
                else: gx0 = gx1 - BRACKET
            if t in '/[]':                                 # marks: as tall as the game's, where its ink is
                rgba, px, py = fit_text(ABBF, t, (gx0, gy0, gx1, gy1), 0.9, squeeze=True)
                sh.put(rgba, px, py)
                continue
            # words and digits on the letters' baseline. The game's digits are a texel taller than its letters (it
            # draws their cells a texel lower, tops level with the letters'): ours too. A race, drawn straight after
            # the "]", starts no further left than the game's does, which clears it.
            rgba = abbrev(t, w, h, xscale=dx if t.isdigit() else 1.0, cap=DIGIT_CAP if t.isdigit() else CAP, lift=DIGIT_LIFT if t.isdigit() else 0.0)
            if y == 204:
                cols = np.nonzero(rgba[..., 3].max(0) > 0.1)[0]
                if len(cols) and cols[0] < (gx0 - x - 0.25) * S:
                    rgba = abbrev(t, w, h, inset=gx0 - x - 0.9)   # (the outline's width: the game's box holds it)
            sh.put(rgba, x, y)
        done.append('%d abbreviations, digits and marks (%s)' % (len(ABBREVS), os.path.basename(ABBF)))
    # the rank letters (J E F G D ?) bold and thin, and the italic digits
    for (y0, y1, x0, x1), chars, font, outline in (((91, 100, 145, 196), 'JEFGD?', NIMB, 0.9), ((91, 100, 196, 243), 'JEFGD?', NIMR, 0.75),
                                                    ((100, 111, 145, 241), '0123456789', NIMBI, 0.9)):
        comps = components(A, y0, y1, x0, x1)
        if len(comps) != len(chars): comps = components(A, y0, y1, x0, x1, thr=60)   # italic: edges touch
        if not font or len(comps) != len(chars):
            print('skipped', chars, 'at', (x0, y0), ': %d pieces' % len(comps)); continue
        boxes = [ink_box(A, y0, y1, a, b) for a, b in comps]
        sh.clear(x0, y0, x1, y1 + (chars[0] == '0'))
        for ch, bx in zip(chars, boxes):
            rgba, px, py = sans_digit(ch, bx) if chars[0] == '0' else fit_text(font, ch, bx, outline, squeeze=False)
            sh.put(rgba, px, py)
        done.append('%s (%s)' % (chars, os.path.basename(font)))
    # the male and female signs: the character list's (traced there: fonts\charinfo_art.py) made smaller, each
    # fitted into the game's sign here with its outline round it
    comps = components(A, 0, 18, 114, 162)
    ci = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'charinfo.tex')
    if len(comps) == 2 and os.path.exists(ci):
        sys.path.insert(0, os.path.join(here, '..', 'fonts'))
        import charinfo_art
        big = {t: m for t, _, _, _, m in charinfo_art.signs(load(ci)[0], S)}
        sh.clear(114, 0, 162, 18)
        o = 0.55
        m = np.zeros((18 * S, 162 * S), np.float32)
        for t, (a, b) in zip('\u2642\u2640', comps):                   # (male first here)
            x0, y0, x1, y1 = ink_box(A, 0, 18, a, b)
            m = np.maximum(m, gs.fit_into(big[t], (x0, y0, x1 - 1, y1 - 1), 162, 18, o, S))
        m = m[:, 114 * S:]
        p = int(np.ceil(o * S)) + 1
        sh.put(outlined(np.pad(m, p), o), 114 - p / S, -p / S)
        done.append('the male and female signs (the character list\'s, smaller)')
    # the four dots: discs at the game's centres and sizes, with a soft edge
    comps = components(A, 0, 18, 72, 114, thr=60)       # (the two big ones touch at their faint edges)
    if len(comps) == 4:
        sh.clear(72, 0, 114, 18)
        for a, b in comps:
            sub = A[0:18, a:b].astype(np.float32)
            w8 = sub / max(1, sub.max())
            ys, xs = np.mgrid[0:18, a:b]
            cx, cy = (w8 * (xs + 0.5)).sum() / w8.sum(), (w8 * (ys + 0.5)).sum() / w8.sum()
            r = np.sqrt((sub > 60).sum() / np.pi)
            yy0, xx0 = np.mgrid[0:18, a:b]
            inner = np.hypot(xx0 + 0.5 - cx, yy0 + 0.5 - cy) < r - 1.5
            op = min(1.0, sub[inner].mean() / AMAX) if inner.any() else 1.0
            shade = ref[0:18, a:b, :3].astype(np.float32).mean(-1)[inner].mean() / 255 if inner.any() else FILL   # (dithered grey)
            n = int(np.ceil(r + 2)) * 2
            yy, xx = np.mgrid[0:n * S, 0:n * S]
            d = np.hypot((xx + 0.5) / S - n / 2, (yy + 0.5) / S - n / 2)
            m = np.clip((r - 0.6 - d) * 2.0 + 0.5, 0, 1)          # the white, then the dark edge around it
            disc = outlined(m, 0.6)
            disc[..., 3] *= np.where(m > 0.5, op, 1.0)
            disc[..., :3] *= np.where(m[..., None] > 0.5, min(1.0, shade / FILL), 1.0)
            sh.put(disc, cx - n / 2, cy - n / 2)
        done.append('the four dots')
    # the PlayOnline logo: the larger copy's shape (ui\art\playonline.png: its trademark sign left out, cropped),
    # fitted to the game's, white with the game's dark edge
    logo = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art', 'playonline.png')
    if os.path.exists(logo):
        la = np.asarray(Image.open(logo).convert('RGBA')).astype(np.float32)[..., 3] / 255
        ys, xs = np.nonzero(la > 0.05)
        la = la[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        x0, y0, x1, y1 = ink_box(A, 0, 19, 0, 72)
        o = 0.6
        w, h = (x1 - x0 - 2 * o) * S, (y1 - y0 - 2 * o) * S
        m = np.asarray(Image.fromarray((la * 255).astype(np.uint8)).resize((int(round(w)), int(round(h))), Image.LANCZOS), np.float32) / 255
        pad = int(np.ceil(o * S)) + 1
        m = np.pad(m, pad)
        sh.clear(0, 0, 72, 19)
        sh.put(outlined(m, o), (x0 + x1) / 2 - m.shape[1] / 2 / S, (y0 + y1) / 2 - m.shape[0] / 2 / S)
        done.append('the PlayOnline logo (from %s)' % os.path.basename(logo))
    sh.save(sys.argv[2])
    print('; '.join(done))
    if len(sys.argv) > 3:                                   # the game's (4x, nearest) beside ours, on the window blue
        def comp(rgba):
            a = np.clip(rgba[..., 3:4] * 255 / AMAX, 0, 1)
            return (rgba[..., :3] * a + np.array([0.22, 0.20, 0.42]) * (1 - a) * (1 - a * 0)).clip(0, 1)
        g = np.repeat(np.repeat(ref.astype(np.float32) / 255, K, 0), K, 1)
        rows = []
        for y0, y1, x0, x1 in ((0, 19, 0, 160), (90, 112, 140, 245), (183, 225, 0, 256)):
            rows += [comp(g[y0 * K:y1 * K, x0 * K:x1 * K]), comp(sh.a[y0 * K:y1 * K, x0 * K:x1 * K])]
        W = max(r.shape[1] for r in rows)
        rows = [np.pad(r, ((0, 6), (0, W - r.shape[1]), (0, 0)), constant_values=1) for r in rows]
        Image.fromarray((np.concatenate(rows, 0) * 255).astype(np.uint8)).save(sys.argv[3])
