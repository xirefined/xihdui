"""The linkpearl's picture from its rendering (ui/blender_pearl.py): its thin dark edge, as the game's has, and its
shade made deeper: the game doubles the linkshell's colour, and a paler pearl is cut flat by it.
usage: linkpearl.py <rendering.png> <out.png>"""
import sys
import numpy as np
from PIL import Image, ImageFilter

RIM, WIDE = .50, .48                                       # how dark the edge is, how wide (texels of the 32-texel icon)
DEEP, MIDDLE, LOWER = 1.3, 140, 14                         # how much more contrast, about which brightness, how much darker (the highlights kept)

def finish(im):
    a = im.getchannel('A'); k = im.width / 32; inner = a
    for _ in range(3): inner = inner.filter(ImageFilter.BoxBlur(k * WIDE * .62))
    c = np.asarray(im.convert('RGBA'), np.float32).copy(); deep = np.asarray(inner, np.float32) / 255
    t = np.clip((deep - .46) / .46, 0, 1); c[..., :3] *= (1 - RIM * (1 - t * t * (3 - 2 * t)))[..., None]
    v = c[..., :3].mean(-1, keepdims=True); d = MIDDLE + (v - MIDDLE) * DEEP - LOWER; d = np.where(v > 190, np.maximum(d, v * .98), d).clip(22, 255)
    c[..., :3] *= d / np.maximum(v, 1)
    return Image.fromarray(c.round().clip(0, 255).astype(np.uint8), 'RGBA')

if __name__ == '__main__': finish(Image.open(sys.argv[1])).save(sys.argv[2])
