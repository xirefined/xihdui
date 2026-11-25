"""The title screen's expansion banners in HD, laid out as the game's sheets: ui\\art\\banners.png holds thirteen of 960x192 in a
column (Rise of the Zilart to Seekers of Adoulin, as the game's eleven, then Rhapsodies of Vana'diel and The Voracious Resurgence,
which the game has none of). Each is the expansion's own key art, in the crop the game's has, at half strength over white as the
game's, with its logo.
usage: banners.py <banners.png> <1|2|3|4> <out.png>   (the game's sheets ex1us, ex2us, ex5us; 4: the two more)"""
import sys
from PIL import Image

K, W, H = 4, 240, 48
CELLS = {1: (range(0, 5), 256, 48), 2: (range(5, 10), 256, 48), 3: (range(10, 11), 64, 48), 4: (range(11, 13), 128, 64)}

if __name__ == '__main__':
    art = Image.open(sys.argv[1]).convert('RGB'); cells, h, pitch = CELLS[int(sys.argv[2])]
    out = Image.new('RGBA', (256 * K, h * K))
    for j, c in enumerate(cells):
        im = art.crop((0, c * H * K, W * K, (c + 1) * H * K)).convert('RGBA')
        # (carried a little past its edges, where there is room, so the smoothing takes in no clear texels)
        out.paste(im.crop((W * K - 1, 0, W * K, H * K)).resize((2 * K, H * K)), (W * K, j * pitch * K))
        if pitch > H or j == len(cells) - 1: out.paste(im.crop((0, H * K - 1, W * K, H * K)).resize((W * K, 2 * K)), (0, (j * pitch + H) * K))
        out.paste(im, (0, j * pitch * K))
    out.save(sys.argv[3])
    print('banners', sys.argv[2])
