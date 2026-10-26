"""The game's big font sheet (the chat log, the Help line, the title screens' bottom line) drawn again at 2x from
Rodin DB, the font the game's sheet was made from (FOT-Rodin Pro DB: its letters' height and weight match the game's
at 28.5 px; see bigfont_map.py for which cell is which character).
Each named cell: the letter at 57 px (2x), placed so its ink is centred where the game's is, white anti-aliased in
the colour channels, alpha 128 wherever it has ink, as the game's (its colour carries the letter's soft edge; its
alpha only says where the letter is, at the game's opaque, which it doubles). Cells the map does not name (the
placeholders, and the few the font draws too differently to be sure of) are the game's own, enlarged.
usage: bigfont_hd.py <bigfont.tex> <bigfont_map.json> <font> <out.png>"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load
import numpy as np
from PIL import Image, ImageDraw, ImageFont

K, SS, SIZE = 2, 4, 28.5          # 2x the game's sheet; drawn at 4x that and reduced; the game's size in its texels
tex, mapp, fontp, out = sys.argv[1:5]
a, _ = load(tex)
H, W = a.shape[:2]
names = {int(k): v for k, v in json.load(open(mapp, encoding='utf-8'))['cells'].items()}
font = ImageFont.truetype(fontp, int(round(SIZE * K * SS)))
lum = a[..., :3].astype(np.float32).mean(-1)
hd = np.zeros((H * K, W * K, 4), np.uint8)

def ink_centre(m):
    ys, xs = np.nonzero(m)
    return ((xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2) if len(xs) else None

C = 32 * K                         # an HD cell
done = 0
for cell in range(H // 32 * (W // 32)):
    r, c = divmod(cell, W // 32)
    g = a[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32]
    if not (g[..., 3] > 0).any(): continue
    y0, x0 = r * C, c * C
    ch = names.get(cell)
    gc = ink_centre(lum[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32] > 64)
    if ch is not None and gc is not None:
        big = Image.new('L', (C * SS * 2, C * SS * 2), 0)
        ImageDraw.Draw(big).text((C * SS, C * SS), ch, font=font, fill=255, anchor='mm')
        m = np.asarray(big, np.float32) / 255
        hc = ink_centre(m > 0.25)
        if hc is not None:
            # shift so the ink's centre lands where the game's is (in 4x-of-HD pixels), then reduce to HD
            dx = int(round(gc[0] * K * SS - hc[0])); dy = int(round(gc[1] * K * SS - hc[1]))
            m = np.roll(np.roll(m, dy, 0), dx, 1)[:C * SS, :C * SS]
            cov = m.reshape(C, SS, C, SS).mean((1, 3))
            v = (cov * 255).round().astype(np.uint8)
            hd[y0:y0 + C, x0:x0 + C] = np.dstack([v, v, v, np.where(cov > 0.02, 128, 0).astype(np.uint8)])
            done += 1
            continue
    # the game's own, enlarged: its colour smoothly, where it has ink as it does
    rgb = np.asarray(Image.fromarray(g[..., :3]).resize((C, C), Image.BICUBIC))
    al = np.asarray(Image.fromarray(g[..., 3]).resize((C, C), Image.NEAREST))
    hd[y0:y0 + C, x0:x0 + C] = np.dstack([rgb, al])
Image.fromarray(hd, 'RGBA').save(out)
print(f'{done} cells drawn from {os.path.basename(fontp)}; the rest the game\'s, enlarged -> {out} {W * K}x{H * K}')
