"""The security token on the title screen (the "Secured" mark: a 64x64 sheet, the token in its top half, texels
0-63 by 1-29, drawn at about half opacity and doubled) in HD, from two pictures of the token (Square Enix's
product pictures, from its support site's security token FAQ: not committed, read from fonts\\out\\ref like the
game's own files). Its result is committed and shipped as ui\\art\\token.png, which a build without the pictures
uses. The first, a
front view with its LCD empty, is the token; a red arrow drawn across it (a label's pointer) is covered with the
same place in the second (a larger view with a number on its LCD and a phone behind it), scaled and moved onto
the first where they match best. The flat background is taken away, and the silver end of its stub and the key
ring (the game's has neither: its stub ends dark); the token is fitted to the game's box, at the game's opacity.
usage: securetoken.py <token.tex> <token_photo.jpg> <token_photo2.jpg> <out.png> [preview.png]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

K = 8                                              # HD texels per game texel
BG = np.array([185, 209, 243], np.float32)          # the photograph's background
CROP = (179, 391, 46, 515)                           # the front view in it: top, bottom, left, right (pixels)
GAMMA = 1.15                                         # its tones against the picture's (above 1: darker)
LOGO = (219, 330)                                    # where the SQUARE ENIX logo starts (left, top): its red kept
LCD = (222, 255, 402, 305)                           # the LCD's box (left, top, right, bottom): not compared
REF1 = (50, 387)                                     # the token's left end and bottom in the first picture
REF2 = (443, 962)                                    # and in the second (the guess its fit starts from)

def main():
    tex, photo, photo2, out = sys.argv[1:5]
    p, kind = load(tex)
    rgb = np.asarray(Image.open(photo).convert('RGB'), np.float32)
    H, W = rgb.shape[:2]
    # 1. the front view, measured on the picture: the token from its left end to where its stub's rubber ends (x 515:
    # the silver end and the key ring right of it are left out), its top and bottom (y 183-387); a few pixels of
    # background round it, none of the labels or dimension arrows
    t, b, l, r = CROP
    crop = rgb[t:b, l:r].copy()
    # 3. the red arrow across its face (not the red button: a disc at the left): its reddish pixels, a little
    # wider, painted over from round them, a ring at a time
    red = (crop[..., 0] - np.maximum(crop[..., 1], crop[..., 2])) > 45
    hh, ww = red.shape
    yy, xx = np.mgrid[0:hh, 0:ww]
    # (the button: the red disc's middle and size, from the reddest part of the token's left third)
    rb = red & (xx < ww * 0.35)
    bys, bxs = np.nonzero(rb)
    if len(bys):
        # the disc: the largest round blob; its centre the median of the left-third red, its radius from its area
        cy, cx = np.median(bys), np.median(bxs)
        rad = np.sqrt(rb.sum() / np.pi) * 1.08
        button = (yy - cy) ** 2 + (xx - cx) ** 2 <= rad ** 2
    else:
        button = np.zeros_like(red)
    # (and not the logo's red, the bars of its E's: the arrow ends left of and above it)
    logo = (xx >= LOGO[0] - l) & (yy >= LOGO[1] - t)
    pink = (crop[..., 0] - np.maximum(crop[..., 1], crop[..., 2])) > 22   # (the arrow's soft edge too)
    arrow = (red | pink) & ~button & ~logo
    # (its white outline too: the straight line through its red, and everything near it, more round its head)
    ays, axs = np.nonzero(arrow)
    if len(ays) > 20:
        c0 = np.array([axs.mean(), ays.mean()])
        u, s, vt = np.linalg.svd(np.stack([axs - c0[0], ays - c0[1]], 1), full_matrices=False)
        dvec = vt[0]
        proj = (xx - c0[0]) * dvec[0] + (yy - c0[1]) * dvec[1]
        dist = np.abs((xx - c0[0]) * dvec[1] - (yy - c0[1]) * dvec[0])
        pr = (axs - c0[0]) * dvec[0] + (ays - c0[1]) * dvec[1]
        tipp = pr.max() if np.mean(axs[pr > np.median(pr)]) > np.mean(axs) else pr.min()   # (its head: the upper right end)
        near_tip = np.abs(proj - tipp) < 18
        lo, hi = (pr.min() - 4, pr.max() + 9) if tipp == pr.max() else (pr.min() - 9, pr.max() + 4)   # (past its tip)
        arrow = ((dist < 5) | (near_tip & (dist < 13))) & (proj >= lo) & (proj <= hi)
    arrow = np.asarray(Image.fromarray((arrow * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    arrow &= ~button & ~logo
    # (under it: the same token from the second picture, which has no arrow (but a number on its LCD, and a phone
    # behind its stub): scaled and moved onto this one where they match best, on the token less the arrow, the LCD
    # and the background, and its colours evened to this one's round the arrow)
    if photo2 is not None:
        p2 = np.asarray(Image.open(photo2).convert('RGB'), np.float32)
        g1 = crop.mean(-1)
        d0 = np.sqrt(((crop - BG) ** 2).sum(-1))
        lcd = (xx >= LCD[0] - l) & (xx < LCD[2] - l) & (yy >= LCD[1] - t) & (yy < LCD[3] - t)
        cmp_m = (d0 > 40) & ~arrow & ~lcd
        cy_, cx_ = np.nonzero(cmp_m)
        sel = np.arange(0, len(cy_), 7)                 # (a sample of the pixels compared: quick, and enough)
        cy_, cx_ = cy_[sel], cx_[sel]
        p2g = p2.mean(-1)
        def warp_err(s, ox, oy):
            sx_ = (cx_ + l - ox) / s; sy_ = (cy_ + t - oy) / s
            xi, yi = np.clip(sx_.astype(int), 0, p2.shape[1] - 1), np.clip(sy_.astype(int), 0, p2.shape[0] - 1)
            return np.abs(p2g[yi, xi] - g1[cy_, cx_]).mean()
        # (a first guess from the two pictures' left ends and bottoms, then searched about it)
        best = None
        for s in np.arange(0.68, 0.765, 0.005):
            ox0, oy0 = REF1[0] - REF2[0] * s, REF1[1] - REF2[1] * s
            for dox in range(-12, 13, 2):
                for doy in range(-12, 13, 2):
                    e = warp_err(s, ox0 + dox, oy0 + doy)
                    if best is None or e < best[0]: best = (e, s, ox0 + dox, oy0 + doy)
        e, s, ox, oy = best
        for dox in np.arange(-1.5, 1.6, 0.5):            # (finer, about the best)
            for doy in np.arange(-1.5, 1.6, 0.5):
                e2 = warp_err(s, ox + dox, oy + doy)
                if e2 < best[0]: best = (e2, s, ox + dox, oy + doy)
        e, s, ox, oy = best
        src2 = Image.fromarray(p2.astype(np.uint8))
        def warped(s, ox, oy):
            return np.asarray(src2.transform((ww, hh), Image.AFFINE, (1 / s, 0, (l - ox) / s, 0, 1 / s, (t - oy) / s), Image.BICUBIC), np.float32)
        ring = (np.asarray(Image.fromarray((arrow * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 0) & ~arrow & (d0 > 40)
        # (then fitted again on the band round the arrow alone, to a quarter pixel: where it is pasted, it meets the
        # first picture's edges, the panel's and the rim's, without a step)
        if ring.any():
            lb = None
            for ds in (-0.004, -0.002, 0, 0.002, 0.004):
                for dox in np.arange(-2, 2.01, 0.25):
                    for doy in np.arange(-2, 2.01, 0.25):
                        w = warped(s + ds, ox + dox, oy + doy)
                        er = np.abs(w[ring] - crop[ring]).mean()
                        if lb is None or er < lb[0]: lb = (er, s + ds, ox + dox, oy + doy)
            e, s, ox, oy = lb
        w2 = warped(s, ox, oy)
        if ring.any(): w2 = w2 + (crop[ring] - w2[ring]).mean(0)
        # (where the second picture shows its own background under the arrow, below the token: this one's, so it
        # goes with the rest of it)
        blue = (w2[..., 2] - w2[..., 0]) > 45
        w2 = np.where(blue[..., None], BG, w2)
        # (blended in over a few pixels, not cut: no seam where the two pictures meet)
        soft = np.asarray(Image.fromarray((arrow * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
        soft = np.maximum(soft, arrow)[..., None]
        crop = w2 * soft + crop * (1 - soft)
        print(f'second picture fitted: scale {s:.3f}, offset {ox:.1f},{oy:.1f}, difference {e:.1f} levels')
    # 4. the background taken away: what of it reaches the crop's border, with a soft edge from how far a colour is
    # from the background's
    d = np.sqrt(((crop - BG) ** 2).sum(-1))
    bgm = Image.fromarray(((d < 40) * 255).astype(np.uint8)).copy()   # (its own pixels: the array's are read-only)
    for c in ((0, 0), (bgm.width - 1, 0), (0, bgm.height - 1), (bgm.width - 1, bgm.height - 1)):
        ImageDraw.floodfill(bgm, c, 128)
    reach = np.asarray(bgm) == 128
    # (soft where it meets the background, a few pixels into the token too: the picture's edge pixels are partly
    # background, and taken for token they were a pale rim; the background's own JPEG noise left out)
    near_bg = np.asarray(Image.fromarray((reach * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0
    alpha = np.where(near_bg, np.clip((d - 22) / 90, 0, 1), 1.0)
    # (a background pixel's colour is the background's: un-mixed from it where the edge is soft)
    a3 = np.maximum(alpha, 1e-3)[..., None]
    col = np.clip((crop - BG * (1 - a3)) / a3, 0, 255)
    # (the edge: un-mixed from the light background, its few pixels came out speckled and light, a white outline.
    # Its colour is the token's just inside it instead, spread outward a pixel at a time, and its opacity eased)
    inner = alpha >= 0.98
    known = inner.copy()
    for _ in range(8):
        if known.all(): break
        acc = np.zeros_like(col); cnt = np.zeros(known.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k = np.roll(known, (dy, dx), (0, 1)); f = np.roll(col, (dy, dx), (0, 1))
            acc += f * k[..., None]; cnt += k
        new = ~known & (cnt > 0)
        col[new] = acc[new] / cnt[new][..., None]
        known |= new
    alpha = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)), np.float32) / 255
    alpha = np.where(inner, 1.0, np.minimum(alpha, 0.98))
    col = np.where(alpha[..., None] > 0.02, col, 0)
    # 5. fitted to the game's box (its ink: texels 0-63 by 1-29, measured), at the game's opacity
    ga = p[..., 3]
    gys, gxs = np.nonzero(ga > 20)
    gt, gb, gl, gr = gys.min(), gys.max() + 1, gxs.min(), gxs.max() + 1
    amax = float(ga.max()) / 255
    oys, oxs = np.nonzero(alpha > 0.5)
    tok = np.dstack([col, alpha * 255])[oys.min():oys.max() + 1, oxs.min():oxs.max() + 1]
    im = Image.fromarray(np.clip(tok, 0, 255).astype(np.uint8), 'RGBA')
    bw, bh = (gr - gl) * K, (gb - gt) * K
    # (premultiplied while resized: no fringe of the background's colour)
    pm = np.asarray(im, np.float32); pm[..., :3] *= pm[..., 3:4] / 255
    # (bilinear: Lanczos rings at the edge, faint opacity outside it with stray colours: a speckled light rim)
    pmi = np.dstack([np.asarray(Image.fromarray(pm[..., c]).resize((bw, bh), Image.BILINEAR), np.float32) for c in range(4)])
    a = np.clip(pmi[..., 3], 0, 255)
    rgbo = np.clip(pmi[..., :3] / np.maximum(a[..., None] / 255, 1e-3), 0, 255)
    # (its edge, where it is partly see-through: the colour of the solid token next to it, not what was mixed in
    # from the picture's light background, a pale rim)
    solid = a >= 0.95 * 255
    known = solid.copy()
    for _ in range(12):
        if known.all(): break
        acc = np.zeros_like(rgbo); cnt = np.zeros(known.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k = np.roll(known, (dy, dx), (0, 1)); f = np.roll(rgbo, (dy, dx), (0, 1))
            acc += f * k[..., None]; cnt += k
        new = ~known & (cnt > 0)
        rgbo[new] = acc[new] / cnt[new][..., None]
        known |= new
    outa = np.zeros((p.shape[0] * K, p.shape[1] * K, 4), np.float32)
    # (a touch darker, as the game's is: its darks most, the studio picture's rubber rim lighter than the game's)
    rgbo = 255 * (rgbo / 255) ** GAMMA
    outa[gt * K:gb * K, gl * K:gr * K, :3] = rgbo
    outa[gt * K:gb * K, gl * K:gr * K, 3] = a * amax
    Image.fromarray(outa.astype(np.uint8), 'RGBA').save(out)
    print(f'token: photo {r - l}x{b - t} px -> the game\'s {gr - gl}x{gb - gt} texels at {K}x, opacity {amax:.2f}; arrow {int(arrow.sum())} px painted over')
    if len(sys.argv) > 5:
        g = Image.fromarray(p, 'RGBA').resize((p.shape[1] * K, p.shape[0] * K), Image.NEAREST)
        h = Image.fromarray(outa.astype(np.uint8), 'RGBA')
        prev = Image.new('RGBA', (p.shape[1] * K, p.shape[0] * K), (40, 60, 40, 255))
        top = prev.copy(); top.alpha_composite(g); bot = prev.copy(); bot.alpha_composite(h)
        both = Image.new('RGB', (p.shape[1] * K, 2 * 32 * K))
        both.paste(top.crop((0, 0, p.shape[1] * K, 32 * K)), (0, 0)); both.paste(bot.crop((0, 0, p.shape[1] * K, 32 * K)), (0, 32 * K))
        both.save(sys.argv[5])

if __name__ == '__main__':
    main()
