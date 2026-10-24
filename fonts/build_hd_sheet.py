"""Build a copy of 51.DAT whose "font    font" sheet is 4x (1024x1024 DXT3): the fitted glyphs (hd4_cells.npz from
fit_glyphs.py) are drawn fresh, everything else on the sheet is upscaled with its hard alpha mask kept, and every
reference's texture rectangle is multiplied by 4 so the game samples the same places. Quads (on-screen sizes) stay.
The game's own file is only read.  usage: build_hd_sheet.py <51.DAT> <hd4_cells.npz> <glyphs.json> <out 51.DAT> <preview.png>"""
import json, os, struct, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import sheet
from sheetrefs import NAME, find_refs, fits

K = 4; N = 256 * K
src, cellsf, gj, dst, prev = sys.argv[1:6]
PLAIN = '--plain' in sys.argv   # A/B test: the original sheet repeated 4x pixel for pixel, no new glyphs
d, rgba = sheet(src)
glyphs = json.load(open(gj, encoding='utf-8'))
AMAX = 0x88

# --- the sheet at 4x ------------------------------------------------------------------------------------------------
a = rgba[..., 3] / AMAX
def up(ch, mode): return np.asarray(Image.fromarray(ch.astype(np.float32), 'F').resize((N, N), mode), np.float32)
ATLAS = sys.argv[sys.argv.index('--atlas') + 1] if '--atlas' in sys.argv else None
alpha = (up(a, Image.BICUBIC) >= 0.5).astype(np.float32)                 # keep the hard mask, with smooth contours
if ATLAS: alpha = np.clip((up(a, Image.BICUBIC) - 0.5) * 2 + 0.5, 0, 1)  # 8-bit alpha: an edge ~2 HD px soft
if PLAIN: alpha = np.repeat(np.repeat(a, K, 0), K, 1)
# colour: upscale premultiplied, so colours of transparent pixels don't bleed into edges
pm = [up(rgba[..., c] / 255 * a, Image.LANCZOS) for c in range(3)]
ab = np.maximum(up(a, Image.BILINEAR), 1e-3)
col = np.clip(np.stack([p / ab for p in pm], axis=-1), 0, 1)
if PLAIN: col = np.repeat(np.repeat(rgba[..., :3] / 255, K, 0), K, 1)
# fitted glyph sets drawn fresh: the nameplate font, plus any --extra <hd4_cells.npz> <glyphs.json> (damage numbers)
sets = [(cellsf, glyphs)]
for i, a in enumerate(sys.argv):
    if a == '--extra': sets.append((sys.argv[i + 1], json.load(open(sys.argv[i + 2], encoding='utf-8'))))
for npz, gl in ([] if PLAIN else sets):
    cz = np.load(npz)
    for i, ch in enumerate(cz['chars']):
        x, y, w, h = gl[str(ch)]['cell']
        a4, l4 = cz[f'a{i}'], cz[f'l{i}']
        alpha[y * K:(y + h) * K, x * K:(x + w) * K] = a4
        col[y * K:(y + h) * K, x * K:(x + w) * K] = l4[..., None]

if ATLAS:
    # The texture for the hdui addon, which binds it in place of the game's sheet at draw time (UVs are 0..1, so
    # the same layout at 4x lines up). A8R8G8B8 with a full mip chain; opaque = 0x80 as in the game's own texture.
    # File: 'HDN1', width, height, levels (uint32), then each level's BGRA rows; then the original sheet's 65536 DXT3
    # block bytes, which the DLL compares with candidate textures to recognise the game's sheet.
    tex = d.find(b'\xa1' + NAME)
    orig = d[tex + 69:tex + 69 + 0x10000]
    assert len(orig) == 0x10000
    levels = []
    pa, pc = alpha.copy(), col * alpha[..., None]                         # premultiplied for the mip filter
    while True:
        c = np.where(pa[..., None] > 1e-6, pc / np.maximum(pa, 1e-6)[..., None], 0)
        bgra = np.dstack([c[..., 2], c[..., 1], c[..., 0], pa * (0x80 / 255)])
        levels.append((np.clip(bgra, 0, 1) * 255 + 0.5).astype(np.uint8))
        if pa.shape[0] == 1: break
        h2, w2 = pa.shape[0] // 2, pa.shape[1] // 2
        pa = pa.reshape(h2, 2, w2, 2).mean(axis=(1, 3)); pc = pc.reshape(h2, 2, w2, 2, 3).mean(axis=(1, 3))
    with open(ATLAS, 'wb') as f:
        f.write(b'HDN1' + struct.pack('<III', N, N, len(levels)))
        for l in levels: f.write(l.tobytes())
        f.write(orig)
    Image.fromarray(levels[0][..., [2, 1, 0]]).save(prev)
    print(f'atlas {N}x{N}, {len(levels)} levels -> {ATLAS}')
    sys.exit(0)

# --- DXT3 encode ----------------------------------------------------------------------------------------------------
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5
def encode(alpha, col):
    nb = N // 4
    A = alpha.reshape(nb, 4, nb, 4).transpose(0, 2, 1, 3).reshape(nb, nb, 16)
    C = col.reshape(nb, 4, nb, 4, 3).transpose(0, 2, 1, 3, 4).reshape(nb, nb, 16, 3)
    # alpha: FFXI's opaque is 0x80 = 7.53 in 4 bits; ordered dither between 7 and 8, as the original sheet has
    aq = np.clip(np.floor(A * (0x80 / 17) + 0.5 + np.tile(BAYER.ravel(), (nb, nb, 1))), 0, 15).astype(np.uint8)
    abytes = (aq[..., 0::2] | (aq[..., 1::2] << 4)).astype(np.uint8)    # 8 bytes, low nibble = first pixel
    # colour: endpoints = brightest / darkest visible pixel along luminance, 4-colour mode (c0 > c1)
    lum = C.mean(axis=-1) - (A < 0.02) * 10                               # ignore invisible pixels for the max
    lum2 = C.mean(axis=-1) + (A < 0.02) * 10                              # ... and for the min
    hi = np.take_along_axis(C, lum.argmax(axis=-1)[..., None, None].repeat(3, -1), axis=2)[:, :, 0]
    lo = np.take_along_axis(C, lum2.argmin(axis=-1)[..., None, None].repeat(3, -1), axis=2)[:, :, 0]
    def q565(c):
        r = np.round(c[..., 0] * 31).astype(np.int32); g = np.round(c[..., 1] * 63).astype(np.int32); b = np.round(c[..., 2] * 31).astype(np.int32)
        return (r << 11) | (g << 5) | b
    def dq(v): return np.stack([((v >> 11) & 31) / 31, ((v >> 5) & 63) / 63, (v & 31) / 31], axis=-1)
    c0, c1 = q565(hi), q565(lo)
    swap = c0 < c1; c0, c1 = np.where(swap, c1, c0), np.where(swap, c0, c1)
    same = c0 == c1
    c0 = np.where(same & (c0 < 0xffff), c0 + 1, c0); c1 = np.where(same & (c0 == 0xffff) & (c1 > 0), c1 - 1, c1)
    p0, p1 = dq(c0), dq(c1)
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3], axis=2)            # nb,nb,4,3
    dist = ((C[:, :, :, None, :] - pal[:, :, None, :, :]) ** 2).sum(-1)                 # nb,nb,16,4
    idx = dist.argmin(-1).astype(np.uint32)
    bits = (idx << (2 * np.arange(16, dtype=np.uint32))).sum(-1).astype(np.uint32)
    out = np.zeros((nb, nb, 16), np.uint8)
    out[..., :8] = abytes
    out[..., 8:10] = np.stack([c0 & 255, c0 >> 8], -1).astype(np.uint8)
    out[..., 10:12] = np.stack([c1 & 255, c1 >> 8], -1).astype(np.uint8)
    out[..., 12:16] = np.stack([(bits >> s) & 255 for s in (0, 8, 16, 24)], -1).astype(np.uint8)
    return out.tobytes()

blocks = encode(alpha, col)
assert len(blocks) == N * N

# --- the new texture chunk ------------------------------------------------------------------------------------------
tex, refs, bad = find_refs(d)
chunk = tex - 16
v = struct.unpack_from('<I', d, chunk + 4)[0]
old_len = ((v >> 7) & 0x7ffff) * 16
hdr = bytearray(d[tex:tex + 17 + 40 + 12])                   # flag + name + BITMAPINFOHEADER + fourcc, size, pitch
assert struct.unpack_from('<I', hdr, 17)[0] == 40 and struct.unpack_from('<ii', hdr, 21) == (256, 256)
assert hdr[17 + 40:17 + 44] == b'3TXD' and struct.unpack_from('<II', hdr, 17 + 44) == (0x10000, 0x400)
struct.pack_into('<ii', hdr, 21, N, N)
struct.pack_into('<II', hdr, 17 + 44, N * N, N * 4)
body = bytes(hdr) + blocks
new_len = (16 + len(body) + 15) // 16 * 16
body += b'\0' * (new_len - 16 - len(body))
chead = bytearray(d[chunk:chunk + 16])
struct.pack_into('<I', chead, 4, (v & 0x7f) | ((new_len // 16) << 7))
out = bytearray(d[:chunk] + bytes(chead) + body + d[chunk + old_len:])
delta = new_len - old_len

# --- scale every reference's texture rectangle ----------------------------------------------------------------------
def moved(o): return o + delta if o >= chunk + old_len else o
n = 0
for o, vals in refs:
    o2 = moved(o)
    assert struct.unpack_from('<12h', out, o2) == vals
    struct.pack_into('<4h', out, o2 + 16, *(k * K for k in vals[8:12])); n += 1
# the rest: slanted or empty quads; scale when one layout gives a texture rectangle inside the sheet
loose = 0
for j in bad:
    for skip in (0, 1):
        o = j + 16 + skip
        vals = struct.unpack_from('<12h', d, o)
        tw, th, tx, ty = vals[8:12]
        if tw == th == tx == ty == 0: break                                   # untextured quad: nothing to scale
        if all(abs(c) < 1024 for c in vals[:8]) and 0 < tw and 0 < th and 0 <= tx and 0 <= ty and tx + tw <= 256 and ty + th <= 256:
            struct.pack_into('<4h', out, moved(o) + 16, *(k * K for k in vals[8:12])); loose += 1; break
    else:
        print('left unchanged: %#x' % j, d[j + 16:j + 42].hex(' '))
# chunk walk must still cover the file exactly
p = 0
while p < len(out):
    w_ = struct.unpack_from('<I', out, p + 4)[0]; sz = ((w_ >> 7) & 0x7ffff) * 16
    assert sz > 0; p += sz
assert p == len(out)
os.makedirs(os.path.dirname(dst), exist_ok=True)
open(dst, 'wb').write(out)
print(f'sheet {N}x{N}, chunk {old_len:#x} -> {new_len:#x}; {n} references scaled, {loose} loose ones scaled; {len(out)} bytes -> {dst}')

# preview: decode what was written, composited on grey
dd, rg = sheet(dst) if False else (None, None)
img = (np.clip(col, 0, 1) * 255).astype(np.uint8)
bg = np.full_like(img, 110)
previmg = (img * alpha[..., None] + bg * (1 - alpha[..., None])).astype(np.uint8)
Image.fromarray(previmg).save(prev)
