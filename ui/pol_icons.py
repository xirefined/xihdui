"""The small blue round icons of the menus (the sheet "mesicon": To List, Messages, Online Stat. in the Friend List, and nine more) from
PlayOnline's own copies, twice the game's size: PlayOnline keeps the same drawings at 32 pixels in its skins
(viewer\\data\\system\\skins\\icnbtn*.png, each stored scrambled: unscrambled here as PlayOnline does). Read from the player's own
PlayOnline, as the game's textures are; the sheet's other four pictures (a disk, an arrow, an envelope, a speech bubble) are not there,
and are the game's, enlarged.
usage: pol_icons.py <mesicon.tex> <game folder> <out.png>    (exit 2: no PlayOnline skins found)"""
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

def skins(game):
    for d in (os.path.join(game, 'SquareEnix', 'PlayOnlineViewer', 'viewer', 'data', 'system', 'skins'),
              os.path.join(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), 'PlayOnline', 'SquareEnix', 'PlayOnlineViewer', 'viewer', 'data', 'system', 'skins')):
        if os.path.exists(os.path.join(d, 'icnbtn00.png')): return d

if __name__ == '__main__':
    from hud import load
    p, _ = load(sys.argv[1])
    where = skins(sys.argv[2])
    if not where: print('pol_icons: no PlayOnline skins found'); sys.exit(2)
    out = np.asarray(Image.fromarray(p, 'RGBA').resize((64 * K, 64 * K), Image.BICUBIC)).copy()
    got = {}
    for (x, y), (f, sx, sy) in CELLS.items():
        if f not in got: got[f] = Image.open(io.BytesIO(unscramble(open(os.path.join(where, f + '.png'), 'rb').read()))).convert('RGBA')
        out[y * K:(y + 16) * K, x * K:(x + 16) * K] = np.asarray(got[f].crop((sx, sy, sx + 32, sy + 32)).resize((16 * K, 16 * K), Image.LANCZOS))
    Image.fromarray(out, 'RGBA').save(sys.argv[3]); print(f'mesicon: {len(CELLS)} icons from PlayOnline ({where})')
