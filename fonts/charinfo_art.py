"""The character list's information sheet (256x256: World, Race, Job and the name in a brush script, with the race
names and the female and male signs drawn as pictures at its top) made again at 4x for the texture pack: the race
names in Mistral (the font the game's script is), each fitted to the game's own box for it (the same height,
never wider: the game samples that box), grey with a dark outline as the game's are; the two signs traced from the
game's own at their true weight (ui\\gender_signs.py), outlined by the very step that outlines the race names. The rest of the sheet (the letters
xihdui draws itself from glyph set 6, the PlayStation notices, the digits) is the game's, enlarged.
usage: charinfo_art.py <charinfo.tex> <Mistral.ttf> <out.png> [preview.png]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ui'))
import gender_signs as gs

K = 4
# each picture: what it says, how it is made (0 in Mistral, 1 the game's own, smoothed), its row of the sheet
WORDS = [('Hume', 0, 0), ('Elvaan', 0, 0), ('Mithra', 0, 0), ('Tarutaru', 0, 1), ('Galka', 0, 1), ('♀', 1, 1), ('♂', 1, 1)]
BANDS = [(0, 30), (30, 64)]

def boxes(alpha):
    """the pictures' ink boxes (x0, y0, x1, y1, inclusive), row by row: columns of ink with gaps under 5 between"""
    out = []
    for y0, y1 in BANDS:
        band = alpha[y0:y1] > 40
        xs = np.nonzero(band.any(0))[0]
        runs, s, p = [], xs[0], xs[0]
        for x in xs[1:]:
            if x - p > 4: runs.append((s, p)); s = x
            p = x
        runs.append((s, p))
        for s, e in runs:
            rows = np.nonzero(band[:, s:e + 1].any(1))[0]
            out.append((int(s), y0 + int(rows.min()), int(e), y0 + int(rows.max())))
    return out

def word_mask(text, font_path, w, h):
    """the word's ink, as large as fits w x h at its own proportions, as a float mask of w x h (centred)"""
    f = ImageFont.truetype(font_path, 400)
    l, t, r, b = f.getbbox(text)
    im = Image.new('L', (r - l + 40, b - t + 40), 0)
    ImageDraw.Draw(im).text((20 - l, 20 - t), text, font=f, fill=255)
    a = np.asarray(im)
    ys, xs = np.nonzero(a > 0)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    s = min(w / a.shape[1], h / a.shape[0])
    nw, nh = max(1, round(a.shape[1] * s)), max(1, round(a.shape[0] * s))
    small = np.asarray(Image.fromarray(a).resize((nw, nh), Image.LANCZOS), np.float32) / 255
    m = np.zeros((h, w), np.float32)
    ox, oy = (w - nw) // 2, (h - nh) // 2
    m[oy:oy + nh, ox:ox + nw] = small
    return m

def smooth(mask, k):
    """a 1-bit mask enlarged k times with smooth edges: enlarged smoothly, softened, and cut at half (its shape, without
    the stair steps), with a pixel of soft edge"""
    up = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((mask.shape[1] * k, mask.shape[0] * k), Image.BICUBIC), np.float32) / 255
    up = np.asarray(Image.fromarray((up.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(k * 0.45)), np.float32) / 255
    return ((up - 0.5) / 0.12 + 0.5).clip(0, 1)

def traced(rgba, box, k):
    """the game's own picture in a box, its edges smoothed: its outline (all its ink) and its fill (the bright ink)
    each enlarged with smooth edges; returns rgb and alpha"""
    x0, y0, x1, y1 = box
    a = rgba[y0 - 1:y1 + 2, x0 - 1:x1 + 2].astype(np.float32)
    ink = a[..., 3] > 127
    fill = ink & (a[..., :3].mean(-1) > 100)
    return smooth(ink.astype(np.float32), k), smooth(fill.astype(np.float32), k)

def dress(fm, fill, edge):
    """a fill mask (0-1, K per texel) as the race names are drawn: the game's fill colour, and its dark outline about a
    texel wide round it, soft-edged (one step for the names and the signs, so their outlines are the same); rgb, alpha"""
    ow = K * 0.9
    outer = np.asarray(Image.fromarray((fm * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * int(ow) + 1)), np.float32) / 255
    outer = np.asarray(Image.fromarray((outer * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255
    return edge / 255 * (1 - fm[..., None]) + fill / 255 * fm[..., None], np.maximum(outer, fm)

def signs(rgba, S):
    """the two signs traced (ui\\gender_signs.py): [(sign, its box, its fill colour, its outline colour, its fill
    mask at S per texel over the texels from (x0 - 2, y0 - 2))], female then male"""
    out = []
    for (text, fi, _), box in zip(WORDS, boxes(rgba[..., 3])):
        if fi != 1: continue
        x0, y0, x1, y1 = box
        fill, edge = colours(rgba, box)
        out.append((text, box, fill, edge, gs.brush_sign(rgba[y0 - 2:y1 + 3, x0 - 2:x1 + 3], fill, edge, S)))
    return out

def colours(rgba, box):
    """the game's fill and outline colours in a box: its brighter and darker opaque texels"""
    x0, y0, x1, y1 = box
    a = rgba[y0:y1 + 1, x0:x1 + 1]
    c = a[..., :3][a[..., 3] > 127].astype(np.float32)
    lum = c.mean(1)
    return c[lum > np.median(lum)].mean(0), c[lum <= np.percentile(lum, 20)].mean(0)

if __name__ == '__main__':
    tex, mn, out = sys.argv[1:4]
    rgba, kind = load(tex)
    H, W = rgba.shape[:2]
    big = np.asarray(Image.fromarray(rgba, 'RGBA').resize((W * K, H * K), Image.BICUBIC), np.float32) / 255
    found = boxes(rgba[..., 3])
    if len(found) != len(WORDS): sys.exit(f'{len(found)} pictures found at the sheet\'s top, not {len(WORDS)}: not this sheet?')
    TS = 16
    traced = {t: m for t, _, _, _, m in signs(rgba, TS)}
    for (text, fi, _), box in zip(WORDS, found):
        x0, y0, x1, y1 = box
        fill, edge = colours(rgba, box)
        big[(y0 - 1) * K:(y1 + 2) * K, max(0, x0 - 1) * K:(x1 + 2) * K, 3] = 0   # (the game's, enlarged, spills past its box)
        if fi == 1:                                      # a sign: traced from the game's at its true weight (ui\gender_signs.py)
            cov = traced[text]
            h, w = cov.shape[0] // TS, cov.shape[1] // TS
            fm = cov[:h * TS, :w * TS].reshape(h * K, TS // K, w * K, TS // K).mean((1, 3))
            rgb, al = dress(fm, fill, edge)              # (outlined by the race names' own step)
            X0, Y0 = (x0 - 2) * K, (y0 - 2) * K
            big[Y0:Y0 + fm.shape[0], X0:X0 + fm.shape[1], :3] = rgb
            big[Y0:Y0 + fm.shape[0], X0:X0 + fm.shape[1], 3] = al
            print(f'{ascii(text)}: box {box}, traced at its true weight')
            continue
        bw, bh = (x1 - x0 + 1) * K, (y1 - y0 + 1) * K
        ow = K * 0.9                                     # the outline, about a texel wide as the game's
        inner = word_mask(text, mn, int(bw - 2 * ow), int(bh - 2 * ow))
        pad = np.zeros((bh, bw), np.float32); o = int(round(ow)); pad[o:o + inner.shape[0], o:o + inner.shape[1]] = inner
        rgb, al = dress(pad, fill, edge)
        X0, Y0 = x0 * K, y0 * K
        big[Y0:Y0 + bh, X0:X0 + bw, :3] = rgb
        big[Y0:Y0 + bh, X0:X0 + bw, 3] = al
        print(f'{ascii(text)}: box {box}, fill {fill.round()}, outline {edge.round()}')
    Image.fromarray((big.clip(0, 1) * 255).astype(np.uint8), 'RGBA').save(out)
    if len(sys.argv) > 4:                                 # the game's (enlarged) over xihdui's, on the game's dark blue
        top = 64 * K
        g = Image.fromarray(rgba, 'RGBA').resize((W * K, H * K), Image.NEAREST).crop((0, 0, W * K, top))
        h = Image.open(out).crop((0, 0, W * K, top))
        sheet = Image.new('RGBA', (W * K, top * 2 + 8), (20, 30, 70, 255))
        sheet.alpha_composite(g, (0, 0)); sheet.alpha_composite(h, (0, top + 8))
        sheet.convert('RGB').save(sys.argv[4])
