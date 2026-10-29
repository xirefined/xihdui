"""The item badges (Aug, Rare, Ex, Tmp: the small balls in an item's description; 119/51.DAT "itemgenr", four 16x16
cells) at 4x, drawn as xihdui's other coloured balls are: the marbled glass ball (ui\\hud.py's sphere_ball,
ui\\art\\sphere.png) in each badge's own colours, and its word lettered as xihdui's other small letters are
(ui\\menu2fon_extras.py's outlined: a fill and a round outline), in the big font's Latin letters (the biglatin font
role, Nimbus Sans L Bold Condensed), the fill and the outline the game's letters' own colours.
usage: badges.py <itemgenr.tex> <font> <out.png>"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools')); sys.path.insert(0, here)
from textures import load
from hud import sphere_ball
import menu2fon_extras as mx

K, SS = mx.K, mx.SS; S = mx.S                 # (drawn at S per texel, reduced to K)
CELLS = [((0, 0), 'Aug'), ((16, 0), 'Rare'), ((0, 16), 'Ex'), ((16, 16), 'Tmp')]
E = lambda k, d: float(os.environ.get('BADGE_' + k, d))
CAP = E('CAP', 5.3)                           # the letters' cap height, texels
ROOM = E('ROOM', 11.5)                        # the widest a word may be, outline and all, texels (clear of the rim)
OUTLINE = E('OUTLINE', 0.6)                   # their outline, texels (thinner, they fade at the game's size)
INK = E('INK', 1.0)                           # how opaque their fill is (the ball shows a little through)
RIM = E('RIM', 0.85)                          # and their outline
SHADE = E('SHADE', 0.4)                      # how much of the ball's light and shade falls on them
GLINT = E('GLINT', 0.5)                       # and of its glint (all of it hides the letters at the game's size)
INSET = 0.0                                   # the ball to its cell's edge, as the game's (by score: 72.1, 61.8 at 0.2)
PIXEL = E('PIXEL', 0.625)                     # the pixel letters' pixel, texels (10 of the drawing's: square)
# the ball: Blender's own sphere, lit for a label (ui\blender_ball.py lights=bands: a band of light along its top, a
# glow low down, its middle even for the word), tinted each badge's colours as the colour balls' picture is
_b = Image.open(os.path.join(here, 'art', 'badge_ball.png')).convert('RGBA')
BALL = np.asarray(_b.crop(_b.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()), np.float32) / 255   # (to its edge)

# the game's badge letters, drawn again (the game's are cut off by the ball's edge): caps 7 pixels tall, strokes one
# pixel, a tail of two below the line; '#' is a pixel
GLYPHS = {
    'A': ['.###.', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    'R': ['####.', '#...#', '#...#', '####.', '#.#..', '#..#.', '#...#'],
    'E': ['#####', '#....', '#....', '####.', '#....', '#....', '#####'],
    'T': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..'],
    'u': ['....', '....', '#..#', '#..#', '#..#', '#..#', '.###'],
    'g': ['....', '....', '.###', '#..#', '#..#', '#..#', '.###', '...#', '.##.'],
    'a': ['....', '....', '.##.', '...#', '.###', '#..#', '.###'],
    'r': ['...', '...', '#.#', '##.', '#..', '#..', '#..'],
    'e': ['....', '....', '.##.', '#..#', '####', '#...', '.###'],
    'x': ['.....', '.....', '#...#', '.#.#.', '..#..', '.#.#.', '#...#'],
    'm': ['.....', '.....', '##.#.', '#.#.#', '#.#.#', '#.#.#', '#.#.#'],
    'p': ['....', '....', '###.', '#..#', '#..#', '#..#', '###.', '#...', '#...'],
}

def pixel_word(text):
    """the word in those letters at S per texel (each pixel PIXEL texels, square), one pixel apart; returns (mask,
    the caps' height in the drawing's pixels)"""
    rows = 9
    cols = sum(len(GLYPHS[ch][0]) for ch in text) + len(text) - 1
    m = np.zeros((rows, cols), np.float32); x = 0
    for ch in text:
        g = GLYPHS[ch]
        for y, line in enumerate(g):
            for i, c in enumerate(line):
                if c == '#': m[y, x + i] = 1
        x += len(g[0]) + 1
    p = max(1, round(PIXEL * S))
    return np.kron(m, np.ones((p, p), np.float32)), 7 * p

def split(cell):
    """the game badge's ball without its word (each letter texel filled from round it) and its letters' two colours:
    their fill (the most coloured) and their outline (the darkest)"""
    a = cell.astype(np.float32) / 255
    op = a[..., 3] > 0.5
    rgb, lum = a[..., :3], a[..., :3].mean(-1)
    yy, xx = np.mgrid[0:16, 0:16] + 0.5 - 8
    deep = 8 - np.hypot(xx, yy) > 1.6             # (well inside: not the ball's own outline)
    med = np.array([[np.median(lum[max(0, y - 2):y + 3, max(0, x - 2):x + 3][op[max(0, y - 2):y + 3, max(0, x - 2):x + 3]])
                     for x in range(16)] for y in range(16)])
    sat = rgb.max(-1) - rgb.min(-1)
    word = op & deep & ((lum < med - 0.12) | (sat > 0.32))
    wp = rgb[word]
    fill = wp[np.argsort(wp.max(1) - wp.min(1))[-max(1, len(wp) // 6):]].mean(0)
    edge = wp[np.argsort(wp.mean(1))[:max(1, len(wp) // 5)]].mean(0)
    clean = a.copy(); known = op & ~word
    for _ in range(64):
        s = np.zeros_like(rgb); n = np.zeros(lum.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.roll(np.roll(known, dy, 0), dx, 1)
            s += np.roll(np.roll(clean[..., :3], dy, 0), dx, 1) * k[..., None]; n += k
        new = word & ~known & (n > 0)
        clean[..., :3][new] = s[new] / n[new][:, None]; known = known | new
    return clean, fill, edge

def lettered(text, font_path, fill, edge):
    """the word at S per texel on a 16-texel square: its caps CAP tall and centred on the ball (a tail below the
    line, g and p's, hangs below the middle as the game's do), narrowed to fit; fill and outline as given"""
    n = 16 * S
    if font_path == 'pixel':                      # (the game's letters, drawn again: no font)
        pm, caph = pixel_word(text)
        m = np.zeros((3 * n, pm.shape[1]), np.float32); m[n:n + pm.shape[0]] = pm
        ct, base = 0, caph
    else:
        f = ImageFont.truetype(font_path, 400)
        cl, ct, cr, cb = f.getbbox('H')
        f = ImageFont.truetype(font_path, max(8, round(400 * CAP * S / (cb - ct))))
        ct, base = f.getbbox('H')[1], f.getbbox('H')[3]
        l, t, r, b = f.getbbox(text)
        im = Image.new('L', (r - l + 2 * n, 3 * n), 0)
        ImageDraw.Draw(im).text((n - l, n - ct), text, font=f, fill=255)   # (the caps' top at row n)
        m = np.asarray(im, np.float32) / 255
        cols = np.nonzero(m.max(0) > 0.02)[0]; m = m[:, cols.min():cols.max() + 1]
    room = (ROOM - 2 * OUTLINE) * S
    if m.shape[1] > room:                         # (a long word smaller, not squeezed: its letters keep their shape)
        k = room / m.shape[1]
        sm = Image.fromarray((m * 255).astype(np.uint8)).resize((int(room), max(1, round(m.shape[0] * k))), Image.LANCZOS)
        m = np.zeros_like(m[:, :int(room)]); top = round(n + (base - ct) / 2 - (base - ct) * k / 2 - n * k)   # (its caps' middle kept)
        m[max(0, top):max(0, top) + sm.height] = (np.asarray(sm, np.float32) / 255)[:m.shape[0] - max(0, top)]
    out = np.zeros((n, n), np.float32)
    y0 = n // 2 - round((base - ct) / 2) - n      # (where the picture's row 0 goes: the caps' middle on the ball's)
    x0 = (n - m.shape[1]) // 2
    sy = max(0, -y0); dy = max(0, y0); h = min(m.shape[0] - sy, n - dy)
    out[dy:dy + h, x0:x0 + m.shape[1]] = m[sy:sy + h]
    if fill is None: return out                   # (the bare word: masks())
    g = mx.outlined(out, OUTLINE)                 # (white fill, dark outline: their brightness says which)
    t = ((g[..., 0] - mx.EDGE) / (mx.FILL - mx.EDGE)).clip(0, 1)[..., None]
    a = g[..., 3:4] * (RIM + (INK - RIM) * t)     # (the outline the more see-through)
    return np.dstack([edge + (fill - edge) * t, a[..., 0]])

PASSES = os.path.join(here, 'art', 'badges')     # (the rendered badges: ui\blender_ball.py albedo=, README there)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)

def rendered(cell, text):
    """the badge from its renders, the word printed on the ball under its coat: the colour passes added up in this
    badge's colours (the ball's, its letters' fill and outline), then the game ball's dark rim round it, as the
    colour balls have. None when the renders are not there"""
    def rd(n):
        p = os.path.join(PASSES, n + '.png')
        return np.asarray(Image.open(p), np.float32) / 65535 if os.path.exists(p) else None
    z, b, f, e = rd('zero'), rd(text + '_ball'), rd(text + '_fill'), rd(text + '_edge')
    if any(v is None for v in (z, b, f, e)): return None
    clean, fill, edge = split(cell)
    op = clean[..., 3] > 0.5
    body = np.median(clean[op][:, :3], 0)
    lit = b + f + e - 3 * z                       # (the light a white ball would take)
    gain = 1 / max(float(np.median(lit[lit > 0.02])), 1e-3)   # (its middle the badge's own colour, as sphere_ball's)
    out = z[..., None] + gain * (lin(body) * (b - z)[..., None] + lin(fill) * (f - z)[..., None] + lin(edge) * (e - z)[..., None])
    rgb = srgb(out).clip(0, 1)
    A = np.asarray(Image.open(os.path.join(PASSES, 'alpha.png')).convert('RGBA'), np.float32)[..., 3] / 255
    bb = Image.fromarray((A * 255).astype(np.uint8)).point(lambda v: 255 if v > 8 else 0).getbbox()   # (to the ball's edge)
    n = 16 * S
    big = lambda m: np.asarray(Image.fromarray(m.astype(np.float32), 'F').crop(bb).resize((n, n), Image.LANCZOS))
    rgb = np.stack([big(rgb[..., i]) for i in range(3)], -1); A = big(A).clip(0, 1)
    # the rim: the game ball's darker edge texels, a touch darker, about half a texel (sphere_ball's)
    pad = np.pad(op, 1)
    ring = op & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    ev = clean[ring][:, :3]; ev = ev[np.argsort(ev.mean(1))][:max(1, len(ev) // 3)]
    rcol = ev.mean(0) * 0.75
    X, Y = np.meshgrid((np.arange(n) + 0.5) / S, (np.arange(n) + 0.5) / S)
    inside = 8 - np.hypot(X - 8, Y - 8); w = 0.5
    t = np.clip(1 - (inside - 0.25 * w) / (0.75 * w), 0, 1); t = t * t * (3 - 2 * t)
    rgb = rgb * (1 - t[..., None]) + rcol * t[..., None]
    return np.dstack([rgb, A])

def badge(cell, text, font_path):
    """the ball, and the word in it: from its renders (the pixel letters, rendered()), or else lit as the ball is (its
    light and shade over the letters, its glint over them)"""
    out = rendered(cell, text) if font_path == 'pixel' else None
    if out is not None:
        pm = out.copy(); pm[..., :3] *= pm[..., 3:]
        small = np.stack([np.asarray(Image.fromarray(pm[..., i].astype(np.float32), 'F').resize((16 * K, 16 * K), Image.BOX)) for i in range(4)], -1)
        small[..., :3] = np.where(small[..., 3:] > 1e-4, small[..., :3] / np.maximum(small[..., 3:], 1e-4), 0)
        return small.clip(0, 1)
    clean, fill, edge = split(cell)
    ball = sphere_ball(clean, S, 16, INSET, picture=BALL)
    w = lettered(text, font_path, fill, edge)
    A = w[..., 3:4]
    lum = ball[..., :3].mean(-1)
    inside = ball[..., 3] > 0.5
    mid = float(np.median(lum[inside]))
    k = (lum / max(mid, 1e-3))[..., None]         # (the ball's light and shade, about its middle)
    hi = np.clip((lum - np.percentile(lum[inside], 97)) / 0.15, 0, 1)[..., None]   # (its glint)
    word = (w[..., :3] * (1 + SHADE * (k - 1))).clip(0, 1)
    word = word + (1 - word) * hi * GLINT
    out = np.dstack([ball[..., :3] * (1 - A) + word * A, ball[..., 3]])
    pm = out.copy(); pm[..., :3] *= pm[..., 3:]  # (reduced premultiplied, so no dark fringe)
    small = np.stack([np.asarray(Image.fromarray(pm[..., i].astype(np.float32), 'F').resize((16 * K, 16 * K), Image.BOX)) for i in range(4)], -1)
    small[..., :3] = np.where(small[..., 3:] > 1e-4, small[..., :3] / np.maximum(small[..., 3:], 1e-4), 0)
    return small.clip(0, 1)

def masks(text, font_path, out_dir):
    """the word's two masks for its render (ui\\blender_ball.py masks=): <word>_fill.png, its letters, and
    <word>_edge.png, their outline round them, each a 16-texel square at S per texel, the ball filling it"""
    m = lettered(text, font_path, None, None)
    g = mx.outlined(m, OUTLINE)
    t = ((g[..., 0] - mx.EDGE) / (mx.FILL - mx.EDGE)).clip(0, 1)
    A = (g[..., 3] / 0.9).clip(0, 1)              # (outlined's outline is 0.9 opaque: here the print is solid)
    fill, edge = A * t, A * (1 - t)
    for name, a in (('fill', fill), ('edge', edge)):
        Image.fromarray((a * 255).round().astype(np.uint8)).save(os.path.join(out_dir, f'{text}_{name}.png'))

if __name__ == '__main__':
    if sys.argv[1] == '--masks':
        os.makedirs(sys.argv[3], exist_ok=True)
        for _, text in CELLS: masks(text, sys.argv[2], sys.argv[3])
        sys.exit()
    ref, font_path, out = sys.argv[1:4]
    rgba, _ = load(ref)
    sheet = np.zeros((rgba.shape[0] * K, rgba.shape[1] * K, 4), np.float32)
    for (x, y), text in CELLS:
        sheet[y * K:(y + 16) * K, x * K:(x + 16) * K] = badge(rgba[y:y + 16, x:x + 16], text, font_path)
    Image.fromarray((sheet * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(out)
    print('badges ->', out)
