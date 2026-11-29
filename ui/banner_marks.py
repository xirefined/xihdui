"""Two of the nameplates' team marks, the red and the blue banner (the nameplate icon sheet's texels 0-64, 128-160, its small cells
96-128, 48-64, and the small icon sheet's same small cells), drawn anew, flat as the game's: the emblem a pale shape on the banner's
colour, its right half one outline of points placed by hand and its left half the same mirrored, an eye cut out of each. The mouth
runs out at the bottom, as the game's does. Every corner is rounded a little; the colours are the game's.
Kept in the repository (ui/art/banner_red.png, banner_blue.png): this is run again only to change them.
usage: banner_marks.py <ui/art folder>"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 512; SS = 4                                                       # (drawn four times larger, then reduced)
# the right half, in the 512 picture: across from the middle, down from the top (placed by hand, then the whole fitted to the game's
# 32 texels by the asset check's score: its size as drawn, its middle 10 pixels up, then a quarter of a texel down)
HALF = [(12, 46), (40, 55), (68, 70), (90, 92), (110, 112), (132, 125), (160, 128), (188, 121), (206, 113), (217, 109),
        (216, 140), (207, 188), (197, 224), (190, 246), (193, 257), (206, 262), (213, 268), (206, 298), (195, 330),
        (181, 360), (173, 382), (172, 417), (140, 434), (110, 452), (99, 456), (100, 430), (106, 410), (130, 406),
        (147, 400), (145, 372), (131, 346), (160, 338), (158, 320), (142, 295), (131, 283), (127, 302), (126, 325),
        (100, 325), (95, 333), (106, 352), (120, 374), (125, 386), (100, 378), (65, 374), (57, 388), (45, 422),
        (30, 468), (19, 486), (12, 470), (9, 420), (11, 350), (17, 290), (25, 256), (38, 224), (52, 196), (62, 172),
        (55, 152), (49, 138), (47, 110), (43, 88), (30, 68)]
EYE = [(64, 272), (66, 245), (76, 228), (92, 218), (108, 215), (111, 232), (101, 254), (82, 270)]
DOWN = -10 + 4                                                        # (in the picture's pixels)
ROUND = .35                                                           # the corners' rounding (texels)
PALE = (244, 238, 222)
BANNERS = dict(red=(164, 5, 24), blue=(30, 24, 142))                  # (the game's colours)

def shape():
    """the emblem's cover, 0 to 1"""
    m = Image.new('L', (N * SS, N * SS), 0); d = ImageDraw.Draw(m)
    for side in (1, -1):
        d.polygon([((256 + x * side) * SS, (y + DOWN) * SS) for x, y in HALF], fill=255)
        d.polygon([((256 + x * side) * SS, (y + DOWN) * SS) for x, y in EYE], fill=0)
    # (rounded: blurred, then cut at half)
    m = m.filter(ImageFilter.GaussianBlur(ROUND * N / 32 * SS)).point(lambda v: 255 if v >= 128 else 0)
    return np.asarray(m.resize((N, N), Image.LANCZOS)).astype(float)[..., None] / 255

if __name__ == '__main__':
    a = shape()
    for name, bg in BANNERS.items():
        rgb = np.array(bg, float) * (1 - a) + np.array(PALE, float) * a
        Image.fromarray(np.dstack([rgb, np.full((N, N), 255.)]).round().astype(np.uint8)).save(os.path.join(sys.argv[1], f'banner_{name}.png'))
    print('banner_red.png and banner_blue.png written')
