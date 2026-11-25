"""The compass letters in HD: the game's menu news sheet (32x32, four 16x16 cells: N E / W S, light letters with a
dark outline, tinted by the game when drawn) drawn again from a font (Monotype Corsiva), each letter fitted to the
game's: its light strokes' box (height, centre) in its cell. Outline of the game's width, dark; alpha up to the
game's own opaque value.
usage: compass.py <compass.tex> <font file> <out.png> [preview.png]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
sys.path.insert(0, os.path.join(here, '..', 'fonts'))
from textures import load
from small_render import ink_of

K = 8                                   # HD pixels per texel (16-texel cells -> 128 px)
SS = 4
EDGE = 8                                # HD pixels a letter's strokes keep from its cell's sides (their outline is 5)
CELLS = {'N': (0, 0), 'E': (16, 0), 'W': (0, 16), 'S': (16, 16)}

def glyph(font_path, ch, h_px):
    """the letter's fill, cropped to its ink, its ink height h_px"""
    f0 = ImageFont.truetype(font_path, 400)
    im = Image.new('L', (900, 900), 0); ImageDraw.Draw(im).text((200, 650), ch, font=f0, fill=255, anchor='ls')
    a = np.asarray(im); ys, xs = np.nonzero(a > 127)
    s = h_px / (ys.max() + 1 - ys.min())
    ys, xs = np.nonzero(a)                              # (all of its ink, the soft edge too: cut at half, and at whole
    crop = im.crop((xs.min() - 1, ys.min() - 1, xs.max() + 2, ys.max() + 2))   # pixels, its round ends were flat)
    crop = crop.resize((max(1, round(crop.width * s * SS)), max(1, round(crop.height * s * SS))), Image.LANCZOS)
    f = np.asarray(crop, np.float32) / 255
    H, W = -(-f.shape[0] // SS) * SS, -(-f.shape[1] // SS) * SS
    dy, dx = H - f.shape[0], W - f.shape[1]; f = np.pad(f, ((dy // 2, dy - dy // 2), (dx // 2, dx - dx // 2)))
    return f.reshape(H // SS, SS, W // SS, SS).mean(axis=(1, 3))

if __name__ == '__main__':
    p, kind = load(sys.argv[1])
    font = sys.argv[2]
    a = p[..., 3].astype(np.float32) / 255
    L = p[..., :3].astype(np.float32).mean(-1) / 255
    AMAX = float(a.max())
    light = (a > 0.3) & (L > 0.55)
    out = np.zeros((32 * K, 32 * K, 4), np.float32)
    FILL = float(np.percentile(L[light], 90))         # the strokes' bright core (their edges blend into the outline)
    for ch, (cx, cy) in CELLS.items():
        m = light[cy:cy + 16, cx:cx + 16]
        ys, xs = np.nonzero(m)
        t, b, l, r = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        f = glyph(font, ch, (b - t) * K)
        # centred on the game's letter, the same height
        gx = (cx + (l + r) / 2) * K - f.shape[1] / 2; gy = (cy + t) * K
        canvas = np.zeros((32 * K, 32 * K), np.float32)
        # (whole in its cell, its outline too, and a texel's half clear of the edge the game draws to: Monotype Corsiva's N
        # is wider than the game's, and its tail was cut at the left)
        room = 16 * K - 2 * EDGE
        if f.shape[1] > room:
            h1 = f.shape[0] * room / f.shape[1]; f = glyph(font, ch, h1); gx = (cx + (l + r) / 2) * K - f.shape[1] / 2; gy += ((b - t) * K - f.shape[0]) / 2
        gx = min(max(gx, cx * K + EDGE), (cx + 16) * K - EDGE - f.shape[1])
        x0, y0 = int(round(gx)), int(round(gy))
        hh, ww = f.shape
        ys0, xs0 = max(0, y0), max(0, x0)
        ys1, xs1 = min(32 * K, y0 + hh), min(32 * K, x0 + ww)
        canvas[ys0:ys1, xs0:xs1] = f[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
        cell = (slice(cy * K, (cy + 16) * K), slice(cx * K, (cx + 16) * K))
        fill = canvas[cell]; ink = ink_of(fill, 0.6 * K)   # a thin outline, as the game's
        out[cell + (slice(0, 3),)] = (FILL * fill + 0.18 * (1 - fill))[..., None]
        out[cell + (3,)] = ink * AMAX
    img = (out * 255).round().clip(0, 255).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(sys.argv[3])
    print('compass', 32 * K, 'x', 32 * K, '->', sys.argv[3])
    if len(sys.argv) > 4:                 # the game's (tinted red/grey as drawn) next to ours, on a dark ground
        def show(rgba, tint):
            al = np.clip(rgba[..., 3:4] / max(AMAX, 1e-3), 0, 1)
            return (rgba[..., :3] * tint * al + np.array([0.12, 0.12, 0.2]) * (1 - al))
        g = np.repeat(np.repeat(p.astype(np.float32) / 255, K, 0), K, 1)
        tint = np.array([1.0, 0.55, 0.55])
        prev = np.concatenate([show(g, tint), np.zeros((32 * K, 8, 3)), show(out, tint)], 1)
        Image.fromarray((prev.clip(0, 1) * 255).astype(np.uint8)).save(sys.argv[4])
