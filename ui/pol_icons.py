"""The small blue round icons of the menus (the sheet "mesicon": To List, Messages, Online Stat. in the Friend List, and nine more) from
PlayOnline's own copies, twice the game's size: PlayOnline keeps the same drawings at 32 pixels in its skins
(viewer\\data\\system\\skins\\icnbtn*.png, each stored scrambled: unscrambled here as PlayOnline does). Read from the player's own
PlayOnline, as the game's textures are; the sheet's other four pictures (a disk, an arrow, an envelope, a speech bubble) are not there,
and are the game's, enlarged.
usage: pol_icons.py <mesicon.tex> <game folder> <out.png>    (exit 2: no PlayOnline skins found)
       pol_icons.py --sphere <game folder> <out.png>         the nameplates' blue sphere (PlayOnline's sphere, from its wallpaper)
       pol_icons.py --warning <warning.tex> <game folder> <out.png>   the warning triangle (PlayOnline's, from its help pictures)"""
import io, os, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# the game's 16-pixel cell (x, y) -> PlayOnline's skin and its 32-pixel cell (the button's normal state)
CELLS = {(0, 0): ('icnbtn03', 0, 0), (16, 0): ('icnbtn03', 0, 128), (32, 0): ('icnbtn01', 0, 0), (48, 0): ('icnbtn00', 224, 0),
         (0, 16): ('icnbtn00', 64, 0), (16, 16): ('icnbtn03', 192, 128), (32, 16): ('icnbtn03', 224, 128), (48, 16): ('icnbtn03', 160, 128),
         (0, 32): ('icnbtn01', 32, 128), (16, 32): ('icnbtn00', 128, 0), (32, 32): ('icnbtn01', 64, 128), (48, 32): ('icnbtn03', 32, 128)}
K = 2

def unscramble(d):
    """a PlayOnline skin's PNG as it was: its first four bytes less the PNG signature's give where the key starts; each pair of bytes
    after them is XORed with the key's third and fourth bytes, the key then multiplied"""
    sig = struct.pack('<I', 0x474e5089)
    if d[:4] == b'\x89PNG': return d
    s, = struct.unpack('<I', bytes((d[j] - sig[j]) & 0xff for j in range(4)))
    k = np.empty((len(d) - 4 + 1) // 2, np.uint32); m = 1
    # (the key for each pair: s times the multiplier to the pair's number, done in blocks)
    v = np.uint64(s)
    for i in range(len(k)):
        k[i] = v; v = (v * np.uint64(0x19660d)) & np.uint64(0xffffffff)
    b = np.frombuffer(d[4:], np.uint8).copy()
    b[0::2] ^= ((k[:len(b[0::2])] >> 16) & 0xff).astype(np.uint8); b[1::2] ^= ((k[:len(b[1::2])] >> 24) & 0xff).astype(np.uint8)
    return sig + b.tobytes()

def viewer(game):
    """PlayOnline's viewer\\data folder"""
    for d in (os.path.join(game, 'SquareEnix', 'PlayOnlineViewer', 'viewer', 'data'),
              os.path.join(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), 'PlayOnline', 'SquareEnix', 'PlayOnlineViewer', 'viewer', 'data')):
        if os.path.isdir(d): return d

def picture(path):
    return Image.open(io.BytesIO(unscramble(open(path, 'rb').read())))

# the sphere on PlayOnline's wallpaper: its middle and radius (pixels), its radius from its rim, its middle where its lines are evenly about it
SPHERE = (328.25, 240.25, 84.25)
BLUE, RIM, LINE, GLOW = (52, 52, 152), (84, 84, 176), (178, 178, 242), (190, 196, 250)

def sphere(game, n=512):
    """the nameplates' blue sphere, n across: PlayOnline's sphere, its lines and light from the wallpaper (turned as the game's is:
    its light at the top left), on the game's blue, the game's glow at its lower right"""
    from PIL import ImageFilter
    p = os.path.join(viewer(game) or '', 'system', 'wallpaper', 'BlueCrystal.002.png')
    if not os.path.exists(p): return None
    w = picture(p).convert('L'); x, y, r = SPHERE
    c = w.transform((n, n), Image.EXTENT, (x - r, y - r, x + r, y + r), Image.BICUBIC).transpose(Image.FLIP_LEFT_RIGHT)
    L = np.asarray(c, float); bg = np.asarray(c.filter(ImageFilter.GaussianBlur(n / 42)), float)
    lines = np.clip((L - bg) / 22, 0, 1)
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1; d = np.hypot(xx, yy)
    rgb = np.array(BLUE, float) + (np.array(RIM, float) - BLUE) * np.clip((d - 0.55) / 0.4, 0, 1)[..., None]
    glow = np.exp(-((xx - 0.45) ** 2 + (yy - 0.62) ** 2) / 0.05) * 0.55
    rgb = rgb + (np.array(GLOW, float) - rgb) * glow[..., None]
    rgb = rgb + (np.array(LINE, float) - rgb) * (lines * (d < 0.985))[..., None]
    a = np.clip((1 - d) * n / 2, 0, 1)
    return Image.fromarray(np.dstack([rgb.clip(0, 255), a * 255]).round().astype(np.uint8), 'RGBA')

def warning(game, game_p, k):
    """the warning triangle: PlayOnline's (its help pictures' im03s), laid where the game's triangle is, k times the game's"""
    p = os.path.join(viewer(game) or '', 'pmlus', 'img_s', 'general', 'im03s.png')
    if not os.path.exists(p): return None
    t = np.asarray(picture(p).convert('RGBA')).copy(); a = t[..., 3]
    # its soft shadow left out: the game draws this picture without blending, every texel not quite clear as solid, so the shadow
    # came out as a black block round it (0.16.59). Only the triangle and its outline: opaque, their edge a single step
    keep = a >= 200; t[..., 3] = np.where(keep, 255, 0); t[~keep, :3] = 0
    ys, xs = np.nonzero(keep); t = Image.fromarray(t[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 'RGBA')
    ga = game_p[..., 3]; gy, gx = np.nonzero(ga > 64)
    x0, y0, x1, y1 = gx.min(), gy.min(), gx.max() + 1, gy.max() + 1
    out = Image.new('RGBA', (game_p.shape[1] * k, game_p.shape[0] * k), (0, 0, 0, 0))
    out.paste(t.resize(((x1 - x0) * k, (y1 - y0) * k), Image.LANCZOS), (x0 * k, y0 * k))
    return out

def skins(game):
    for d in (os.path.join(game, 'SquareEnix', 'PlayOnlineViewer', 'viewer', 'data', 'system', 'skins'),
              os.path.join(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), 'PlayOnline', 'SquareEnix', 'PlayOnlineViewer', 'viewer', 'data', 'system', 'skins')):
        if os.path.exists(os.path.join(d, 'icnbtn00.png')): return d

if __name__ == '__main__':
    from hud import load
    if sys.argv[1] == '--sphere':
        s = sphere(sys.argv[2])
        if s is None: print('pol_icons: no PlayOnline wallpaper found'); sys.exit(2)
        s.save(sys.argv[3]); print('the blue sphere from PlayOnline'); sys.exit()
    if sys.argv[1] == '--warning':
        p, _ = load(sys.argv[2]); s = warning(sys.argv[3], p, 4)
        if s is None: print('pol_icons: no PlayOnline help pictures found'); sys.exit(2)
        s.save(sys.argv[4]); print('the warning triangle from PlayOnline'); sys.exit()
    p, _ = load(sys.argv[1])
    where = skins(sys.argv[2])
    if not where: print('pol_icons: no PlayOnline skins found'); sys.exit(2)
    out = np.asarray(Image.fromarray(p, 'RGBA').resize((64 * K, 64 * K), Image.BICUBIC)).copy()
    got = {}
    for (x, y), (f, sx, sy) in CELLS.items():
        if f not in got: got[f] = Image.open(io.BytesIO(unscramble(open(os.path.join(where, f + '.png'), 'rb').read()))).convert('RGBA')
        out[y * K:(y + 16) * K, x * K:(x + 16) * K] = np.asarray(got[f].crop((sx, sy, sx + 32, sy + 32)).resize((16 * K, 16 * K), Image.LANCZOS))
    Image.fromarray(out, 'RGBA').save(sys.argv[3]); print(f'mesicon: {len(CELLS)} icons from PlayOnline ({where})')
