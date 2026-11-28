"""The Linkpearl item's icon (in the item lists, and large beside an item's description), from the nameplate's linkpearl
(ui/art/linkpearl.png, rendered by ui/blender_pearl.py): the item's is the same pearl, as large, set lower in its square
(fitted to the game's outline: 95% of it shared). Grey, as the game's: the game tints it with the linkshell's colour.
usage: item_linkpearl.py <the game's icon .tex> <out.png>"""
import os, struct, sys
import numpy as np
from PIL import Image

PX = 256                                                 # the picture's size (8 times the game's 32: drawn twice as large beside a description)
SHIFT = (0.25, 1.25)                                     # where it sits against the nameplate's, in the game's texels (right, down)
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art', 'linkpearl.png')

def game_alpha(path):
    """the game icon's whole opacity (its alpha where it is solid: the game's 128 is whole)"""
    b = open(path, 'rb').read(); w, h, fmt, pitch, rows = struct.unpack_from('<5I', b, 4)
    a = np.frombuffer(b[24:24 + pitch * rows], np.uint8).reshape(rows, pitch)[:, 3:w * 4:4].astype(np.float32)
    return float(a[a > 100].mean())

def make(game, art=ART, px=PX):
    src = np.asarray(Image.open(art).convert('RGBA'), np.float32); n = src.shape[0]
    pm = np.dstack([src[..., :3] * src[..., 3:] / 255, src[..., 3]])     # (moved and scaled premultiplied: no dark fringe)
    k = n / 32; big = np.zeros((n, n, 4), np.float32)
    dx, dy = round(SHIFT[0] * k), round(SHIFT[1] * k)
    big[max(dy, 0):n + min(dy, 0), max(dx, 0):n + min(dx, 0)] = pm[max(-dy, 0):n - max(dy, 0), max(-dx, 0):n - max(dx, 0)]
    s = np.stack([np.asarray(Image.fromarray(big[..., j]).resize((px, px), Image.BOX if n % px == 0 else Image.LANCZOS)) for j in range(4)], -1)
    s[..., :3] = np.where(s[..., 3:] > .3, s[..., :3] * 255 / np.maximum(s[..., 3:], 1e-3), 0)
    s[..., 3] *= game_alpha(game) / 255
    return Image.fromarray(s.clip(0, 255).round().astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    make(sys.argv[1]).save(sys.argv[2])
    print('the Linkpearl item\'s icon ->', sys.argv[2])
