"""A comparison of the small font (menu labels, buttons, punctuation) against candidate HD fonts, at 4K size.
Each candidate is drawn two ways: 'game' fits each glyph into the game's own glyph box (Square Enix's shapes, in
HD), 'natural' uses the font's own proportions and advances at the game's cap height.
usage: preview_small.py <51.DAT> <small_font.json> <out.png> <font.otf> [<font.otf> ...]"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import sheet

K = 4                                   # screen px per texel (the 4x canvas at 4K is about 3.8)
SS = 4
STRINGS = ['Profile', 'Job Levels', 'STR  51 +3', 'HP 1163/1163', '(D-11) 21:30', 'Current Gil', '100%', '+ :Sort']

def outline(fill, r):
    """black outline r px around a fill mask (as the game's: fill white, a hard dark ring)"""
    m = Image.fromarray((fill * 255).astype(np.uint8))
    ink = np.asarray(m.filter(ImageFilter.MaxFilter(2 * r + 1)), np.float32) / 255
    return ink

def glyph_game(fnt, ch, box_w, box_h):
    """the font's glyph, its ink stretched to box_w x box_h px"""
    im = Image.new('L', (400, 400), 0); ImageDraw.Draw(im).text((100, 300), ch, font=fnt, fill=255, anchor='ls')
    a = np.asarray(im)
    ys, xs = np.nonzero(a > 40)
    if not len(ys): return np.zeros((box_h, box_w), np.float32)
    crop = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)).resize((box_w * SS, box_h * SS), Image.LANCZOS)
    f = np.asarray(crop, np.float32) / 255
    return f.reshape(box_h, SS, box_w, SS).mean(axis=(1, 3))

def compose(canvas, x, y, fill, ink):
    h, w = fill.shape
    reg = canvas[y:y + h, x:x + w]
    if reg.shape != fill.shape: return
    lum = 255 * fill + 30 * (1 - fill)
    a = ink
    reg[:] = reg * (1 - a) + lum * a

def run(fnt, rows, S, mode, pixel):
    W, H = 1500, 60
    out = np.full((H * len(rows), W), 95, np.float32)
    for ri, s in enumerate(rows):
        x = 10; base = ri * H + 46
        for ch in s:
            if ch == ' ': x += 4 * K; continue
            g = S.get(ch)
            if g is None: continue
            fx, fy, fw, fh = g['fill']
            top = base - (g['baseline'] - fy) * K
            if pixel:                                   # the game's own pixels, enlarged
                m = np.repeat(np.repeat(np.array(g['mask'], np.float32), K, 0), K, 1)
                ink = outline(m, K)
                pad = np.zeros((m.shape[0] + 2 * K, m.shape[1] + 2 * K), np.float32); pad[K:-K, K:-K] = m
                ink = outline(pad, K)
                compose(out, x, top - K, pad, ink)
                x += (fw + 2) * K
            elif mode == 'game':
                f = glyph_game(fnt, ch, fw * K, fh * K)
                pad = np.zeros((f.shape[0] + 2 * K, f.shape[1] + 2 * K), np.float32); pad[K:-K, K:-K] = f
                compose(out, x, top - K, pad, outline((pad > 0.5).astype(np.float32), K) * 0.97 + 0.03 * pad)
                x += (fw + 2) * K
            else:                                       # natural: the font at the game's cap height
                pass
        if mode == 'natural' and not pixel:
            cap = (S['H']['baseline'] - S['H']['fill'][1]) * K
            im = Image.new('L', (W * SS, H * SS), 0)
            size = 200
            probe = ImageFont.truetype(fnt.path, size)
            pi = Image.new('L', (400, 400), 0); ImageDraw.Draw(pi).text((50, 300), 'H', font=probe, fill=255, anchor='ls')
            ys = np.nonzero(np.asarray(pi).max(axis=1) > 127)[0]
            f2 = ImageFont.truetype(fnt.path, int(size * cap * SS / (ys.max() - ys.min() + 1)))
            ImageDraw.Draw(im).text((10 * SS, 46 * SS), s, font=f2, fill=255, anchor='ls')
            f = np.asarray(im, np.float32).reshape(H, SS, W, SS).mean(axis=(1, 3)) / 255
            compose(out, 0, ri * H, f, outline((f > 0.5).astype(np.float32), K) * 0.97 + 0.03 * f)
    return out

if __name__ == '__main__':
    d, rgba = sheet(sys.argv[1])
    S = json.load(open(sys.argv[2], encoding='utf-8'))
    fonts = sys.argv[4:]
    panels = [('game pixels (x4)', run(None, STRINGS, S, 'game', True))]
    for fp in fonts:
        fnt = ImageFont.truetype(fp, 200)
        for mode in ('game', 'natural'):
            panels.append((f'{os.path.splitext(os.path.basename(fp))[0]}: {mode}', run(fnt, STRINGS, S, mode, False)))
    cols = 2
    ph, pw = panels[0][1].shape
    rows = (len(panels) + cols - 1) // cols
    sheet_img = Image.new('L', (pw * cols, (ph + 30) * rows), 60)
    dr = ImageDraw.Draw(sheet_img)
    lab = ImageFont.truetype('arial.ttf', 22)
    for i, (title, p) in enumerate(panels):
        cx, cy = (i % cols) * pw, (i // cols) * (ph + 30)
        dr.text((cx + 10, cy + 3), title, font=lab, fill=255)
        sheet_img.paste(Image.fromarray(np.clip(p, 0, 255).astype(np.uint8)), (cx, cy + 30))
    sheet_img.save(sys.argv[3])
    print(sys.argv[3])
