"""A comparison of the small menu font (labels, buttons, punctuation) against candidate HD fonts, at 4K size, laid
out where the game puts each glyph. The first panel is the game's own pixels; then one panel per candidate, drawn the
way the atlas draws it (small_render.py), in Square Enix's shapes.
usage: preview_small.py <small_font.json> <out.png> <font.otf>[@<degrees upright>[@<texels bolder>]] ..."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from small_render import Font

K = 4                                   # screen px per texel (the 4x canvas at 4K is about 3.8)
R = 8                                   # render px per texel, scaled to K for the preview
STRINGS = ['Lv61 Blue Mage', 'Lv30 Ninja', 'Profile', 'Job Levels', 'Master Levels', 'STR DEX AGI +3', 'Current Gil',
           'Storage Options', '(D-11) 21:30 100%']

def ring(fill, px):
    m = Image.fromarray((np.clip(fill, 0, 1) * 255).astype(np.uint8))
    return np.maximum(np.asarray(m.filter(ImageFilter.MaxFilter(2 * px + 1)), np.float32) / 255, fill)

def put(canvas, x, y, fill):
    """fill (K px per texel) composited white with a black ring at (x, y) top-left"""
    ink = ring(fill, K)
    h, w = fill.shape
    if x < 0 or y < 0 or y + h > canvas.shape[0] or x + w > canvas.shape[1]: return
    reg = canvas[y:y + h, x:x + w]
    reg[:] = reg * (1 - ink) + (255 * fill + 20 * (1 - fill)) * ink

def panel(S, font):
    W, LH = 1100, 64
    out = np.full((LH * len(STRINGS) + 10, W), 70, np.float32)
    for li, s in enumerate(STRINGS):
        x, base = 12.0, li * LH + 48
        for c in s:
            if c == ' ': x += 3 * K; continue
            g = S.get(c)
            if g is None: continue
            ix, iy, iw, ih = g['ink']; fx, fy, fw, fh = g['fill']
            if font is None:                                 # the game's pixels
                m = np.repeat(np.repeat(np.array(g['mask'], np.float32), K, 0), K, 1)
                pad = np.zeros((m.shape[0] + 2 * K, m.shape[1] + 2 * K), np.float32); pad[K:-K, K:-K] = m
                put(out, int(x), int(base - (g['baseline'] - fy + 1) * K), pad)
            else:
                fill, ox, oy, sq, adv = font.glyph(c, 'game')
                ys_, xs_ = np.nonzero(fill > 0.002)                 # trim to the glyph, as the atlas does
                t, l = max(0, ys_.min() - R), max(0, xs_.min() - R)
                fill = fill[t:ys_.max() + R + 1, l:xs_.max() + R + 1]; ox -= l; oy -= t
                f = Image.fromarray((fill * 255).astype(np.uint8))
                f = np.asarray(f.resize((max(1, fill.shape[1] * K // R), max(1, fill.shape[0] * K // R)), Image.LANCZOS), np.float32) / 255
                pad = np.zeros((f.shape[0] + 2 * K, f.shape[1] + 2 * K), np.float32); pad[K:-K, K:-K] = f
                put(out, int(x + sq * K - ox * K / R - K), int(base - oy * K / R - K), pad)
            x += iw * K
    return out

if __name__ == '__main__':
    S = json.load(open(sys.argv[1], encoding='utf-8'))
    panels = [('the game\'s pixels (x4)', panel(S, None))]
    for spec in sys.argv[3:]:
        path, up, wt = (spec.split('@') + ['', ''])[:3]
        font = Font(path, S, R, float(up or 0), float(wt or 0))
        name = os.path.splitext(os.path.basename(path))[0] + (f', {up} degrees more upright' if up and float(up) else '') + (f', {wt} texels bolder' if wt else '')
        panels.append((name, panel(S, font)))
    cols = 2
    ph, pw = panels[0][1].shape
    rows = (len(panels) + cols - 1) // cols
    img = Image.new('L', (pw * cols, (ph + 34) * rows), 40)
    dr = ImageDraw.Draw(img)
    lab = ImageFont.truetype('arial.ttf', 24)
    for i, (title, p) in enumerate(panels):
        cx, cy = (i % cols) * pw, (i // cols) * (ph + 34)
        dr.text((cx + 12, cy + 4), title, font=lab, fill=255)
        img.paste(Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)), (cx, cy + 34))
    img.save(sys.argv[2])
    print(sys.argv[2])
