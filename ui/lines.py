"""The silver lines of window type 1 (the title line along a window's top and the line along its bottom, and the
corner pieces they end in) in HD. The game's are three texel rows, dim/bright/dim, fully opaque with hard edges, and
fade along their length by the vertex colours the game draws them with. Here each is a soft line: the same core
brightness, a glow that falls off smoothly across it, and an edge that fades out instead of stepping (premultiplied
colour and alpha enlarged, then softened by a Gaussian of SIGMA texels). The fade along the line stays the game's.
usage: lines.py <out folder> <name>.tex [<name>.tex ...]   (writes <name>.png per texture)"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

K = 4
SIGMA = 0.45                               # texels: the glow's spread
GAIN = 1.25                                # the core's brightness kept (the softening lowers the peak)

def soft(p):
    H, W = p.shape[:2]
    a = p[..., 3].astype(np.float32) / 255
    pm = p[..., :3].astype(np.float32) / 255 * a[..., None]
    sg = SIGMA * K; r = int(np.ceil(3 * sg)); ker = np.exp(-0.5 * (np.arange(-r, r + 1) / sg) ** 2); ker /= ker.sum()
    def blur1(x, axis):                    # separable Gaussian, edges repeated (lines run off the texture's sides)
        pad = [(0, 0)] * x.ndim; pad[axis] = (r, r)
        xp = np.pad(x, pad, mode='edge')
        return sum(ker[i] * np.take(xp, np.arange(i, i + x.shape[axis]), axis=axis) for i in range(len(ker)))
    def up(ch):
        big = np.repeat(np.repeat(ch, K, 0), K, 1)
        return blur1(blur1(big, 0), 1)
    A = np.clip(up(a) * GAIN, 0, 1)
    C = np.stack([up(pm[..., c]) for c in range(3)], -1) * GAIN
    C = np.clip(C / np.maximum(A, 1e-4)[..., None], 0, 1)
    return np.dstack([C * 255, A[..., None] * 255]).round().clip(0, 255).astype(np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for path in sys.argv[2:]:
        p, kind = load(path)
        name = os.path.splitext(os.path.basename(path))[0]
        Image.fromarray(soft(p), 'RGBA').save(os.path.join(out, name + '.png'))
        print(name, p.shape[1], 'x', p.shape[0], kind, '->', p.shape[1] * K, 'x', p.shape[0] * K)
