"""Window type 1 recreated for HD: drawn again from what each piece is, not enlarged.
  background  the game's 128x128 stripes (2 texels light, 2 dark), drawn 1:1 on the menu canvas: repeated exactly at
              KB texels per texel, so the stripes stay hard and even at 4K
  line        the silver lines (the title line along a window's top, the line along its bottom, and the corner pieces
              they end in). The game's are three opaque texel rows, dim/bright/dim; here each is a bright core as
              wide as the game's bright row, with a soft glow over its dim rows that fades into the window behind.
              The fade along the line stays the game's (it draws them with vertex colours that taper the ends).
  faded       a corner piece's copy for the draws the game fades (a window's corners, where its upright edges
              would run part way down the window's sides): the horizontal lines only. The DLL binds it when the
              quad's vertex alpha varies; drawn evenly (the box around a selected status icon) the piece keeps all
              four sides
  clear       the side pieces (a faint line the game draws down a window's sides between the corners, at about 5%,
              uneven where it meets them): left transparent
usage: window1.py <out folder> background:<bg.tex> line:<piece.tex> faded:<piece.tex> ... clear:<piece.tex>
(writes <name>.png, or <name>_faded.png)"""
import os, sys
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
from textures import load

KB = 4               # background: texels per game texel (it is drawn at about 3.8 4K pixels per texel)
KL = 8               # lines: enough to anti-alias the core's edges at 4K
CORE = 0.5           # game texels: half width of the bright core (the game's bright row, about 3.8 4K pixels)
GLOW = 0.75          # game texels: the glow's Gaussian sigma (over the game's dim rows)
REACH = 1.5          # game texels: nothing past the game's own three-row band
CORE_L, GLOW_L = 0.95, 0.66   # brightness of the core and of the glow (the game's rows are 0.80 and 0.40)
GLOW_A = 0.85        # the glow's opacity at the centre line
SILVER = np.array([0.97, 0.97, 1.0])

def centre_lines(p):
    """[(y, x0, x1)]: a row whose bright middle runs along a third of the piece or more, from where its band starts
    to where it ends; a band that reaches the texture's edge carries on past it (the game tiles and joins pieces).
    Columns: centre_lines(p.transpose(1, 0, 2))"""
    a = p[..., 3] > 127; L = p[..., :3].astype(np.float32).mean(-1)
    bright = a & (L > 0.8 * L[a].max())
    H, W = bright.shape
    out = []
    for y in range(H):
        if np.count_nonzero(bright[y]) < W // 3: continue
        xs = np.nonzero(a[y])[0]
        x0, x1 = xs.min(), xs.max() + 1
        out.append((y + 0.5, -2.0 if x0 == 0 else float(x0), W + 2.0 if x1 == W else float(x1)))
    return out

def line(p, upright=True):
    H, W = p.shape[:2]
    yy, xx = np.mgrid[0:H * KL, 0:W * KL]
    X, Y = (xx + 0.5) / KL, (yy + 0.5) / KL
    d = np.full(X.shape, 1e9, np.float32)
    sets = [(Y, X, centre_lines(p))] + ([(X, Y, centre_lines(p.transpose(1, 0, 2)))] if upright else [])
    for across, along, lines in sets:
        for c, a0, a1 in lines:
            da = np.maximum(np.maximum(a0 + 0.25 - along, along - (a1 - 0.25)), 0)   # ends: a short round cap
            d = np.minimum(d, np.hypot(da, across - c))
    core = np.clip((CORE - d) * KL + 0.5, 0, 1)                              # anti-aliased over one texel of this
    glow = np.exp(-0.5 * (d / GLOW) ** 2) * np.clip((REACH - d) * KL, 0, 1)
    A = np.maximum(core, glow * GLOW_A)
    lum = np.where(A > 0, (core * CORE_L + (1 - core) * glow * GLOW_A * GLOW_L) / np.maximum(A, 1e-6), GLOW_L)
    rgb = lum[..., None] * SILVER                                            # colour carries on under alpha 0 too,
    return np.dstack([rgb * 255, A[..., None] * 255]).round().clip(0, 255).astype(np.uint8)   # so filtering stays silver

def background(p):
    return np.repeat(np.repeat(p, KB, 0), KB, 1)

def clear(p):
    H, W = p.shape[:2]
    return np.zeros((H * KB, W * KB, 4), np.uint8)

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for arg in sys.argv[2:]:
        kind, path = arg.split(':', 1)
        p, fmt = load(path)
        name = os.path.splitext(os.path.basename(path))[0]
        hd = {'background': background, 'line': line, 'clear': clear, 'faded': lambda p: line(p, upright=False)}[kind](p)
        Image.fromarray(hd, 'RGBA').save(os.path.join(out, name + ('_faded' if kind == 'faded' else '') + '.png'))
        print(name, kind, p.shape[1], 'x', p.shape[0], fmt, '->', hd.shape[1], 'x', hd.shape[0])
