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

def soft(p):
    """crisp at K times: the line keeps its exact width (edges anti-aliased over about one HD pixel), and its shade
    across it becomes a smooth curve through the game's rows (dim, bright, dim) instead of three flat steps"""
    H, W = p.shape[:2]
    a = (p[..., 3] > 127).astype(np.float32)
    col = p[..., :3].astype(np.float32) / 255
    known = a > 0.5                              # transparent texels take a neighbour's shade (for the curve only)
    c = col.copy()
    while not known.all():
        acc = np.zeros_like(c); cnt = np.zeros(c.shape[:2], np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sk = np.roll(np.roll(known, dy, 0), dx, 1); acc += np.where(sk[..., None], np.roll(np.roll(c, dy, 0), dx, 1), 0); cnt += sk
        new = (~known) & (cnt > 0)
        if not new.any(): break
        c[new] = acc[new] / cnt[new][:, None]; known |= new
    C = np.stack([np.asarray(Image.fromarray(c[..., i], 'F').resize((W * K, H * K), Image.BICUBIC), np.float32) for i in range(3)], -1)
    A = np.repeat(np.repeat(a, K, 0), K, 1)
    A = (A + np.roll(A, 1, 0) + np.roll(A, -1, 0) + np.roll(A, 1, 1) + np.roll(A, -1, 1) + 3 * A) / 8   # a 1-px soft edge
    return np.dstack([C.clip(0, 1) * 255, A[..., None] * 255]).round().clip(0, 255).astype(np.uint8)
if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for path in sys.argv[2:]:
        p, kind = load(path)
        name = os.path.splitext(os.path.basename(path))[0]
        Image.fromarray(soft(p), 'RGBA').save(os.path.join(out, name + '.png'))
        print(name, p.shape[1], 'x', p.shape[0], kind, '->', p.shape[1] * K, 'x', p.shape[0] * K)
