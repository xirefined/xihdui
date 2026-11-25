"""hdui_textures.bin: HD replacements for game textures. Each is a pair: the game's texture as a capture saved it
(tex\\<address>.tex, see dump_tex in dll\\hdui.c), which names it by size, format and a hash of its level 0, and an
HD image (RGBA PNG, colours and alpha meaning what the original's do once the graphics card has read it), packed with
a full mip chain. The DLL binds the HD image wherever the game binds the original on a full-size target or the menu
canvas.
A ref given as text<N>:<ref.tex> marks a sheet of letters that hdui reads and draws itself from glyph set N of its
atlas (the window titles); the HD image still serves whatever on the sheet is not a letter.
A ref given as faded:<ref.tex> (after that ref's own entry) is a second HD image the DLL binds instead for draws whose
vertex colours fade across the quad (a window's corner pieces).
A ref given as extra:<ref.tex> (after that ref's own entry) is another picture the DLL draws with in that texture's place
(the network arrows in the menu cursor's style). A ref given as cursor:<ref.tex> is the menu cursor's sheet (an extra: after it is its other style). A ref given as markers:<ref.tex> is the map markers' sheet (hdui draws its balls upright). A ref given as bars:<ref.tex> is the bars' sheet (hdui draws their
fill as tall as their caps). A ref given as dxt5:<ref.tex> packs its HD image as one level of DXT5 blocks instead of
a mip chain (a picture too large to keep uncompressed: the big font's sheet at 2x, which the game draws at its size).
usage: build_textures.py <out.bin> [dup:][text<N>:|faded:|extra:|dxt5:|keep:]<ref.tex> <hd.png> [...]
File: 'HDR2', u32 count; each: u32 width, height, format, u64 hash, i32 text set (-1 none), u32 HD width, height,
levels, then each level's BGRA rows (levels with 0x100 set: one level of DXT5 blocks)."""
import os, re, struct, sys
import numpy as np
from PIL import Image

FOURCC = {0x31545844: 8, 0x32545844: 16, 0x33545844: 16, 0x34545844: 16, 0x35545844: 16}
BPP = {21: 4, 22: 4, 25: 2, 24: 2, 23: 2, 26: 2, 28: 1, 41: 1, 50: 1}

def ref_hash(path):
    return hash_of(open(path, 'rb').read())

def hash_of(b):
    """of a saved texture's bytes: (width, height, format, FNV-1a of level 0's rows without the pitch's padding): as tex_hash in hdui.c"""
    assert b[:4] == b'HDTX'
    w, h, fmt, pitch, rows = struct.unpack_from('<5I', b, 4)
    rb = ((w + 3) // 4) * FOURCC[fmt] if fmt in FOURCC else w * BPP[fmt]
    hsh = 1469598103934665603
    data = b[24:]
    for y in range(rows):
        for c in data[y * pitch:y * pitch + rb]:
            hsh = ((hsh ^ c) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return w, h, fmt, hsh

def mips(rgba, keep=False):
    """BGRA levels down to 1x1, averaged with alpha weighting (colour does not bleed from transparent texels). keep: a
    transparent texel keeps the picture's own colour, not black (an edge drawn unblended and alpha tested, as the red
    triangles beside "Locked", needs its own colour under its clear texels, or filtering darkens it)"""
    a = rgba[..., 3:4].astype(np.float32) / 255
    pc = rgba[..., :3].astype(np.float32) * a
    rgb = rgba[..., :3].astype(np.float32) if keep else np.zeros_like(pc)
    out = []
    while True:
        c = np.where(a > 1e-6, pc / np.maximum(a, 1e-6), rgb)
        out.append(np.dstack([c[..., 2], c[..., 1], c[..., 0], a[..., 0] * 255]).clip(0, 255).round().astype(np.uint8))
        if a.shape[0] == 1 and a.shape[1] == 1: break
        H, W = a.shape[:2]
        fy, fx = (2 if H > 1 else 1), (2 if W > 1 else 1)
        h2, w2 = H // fy, W // fx
        a = a[:h2 * fy, :w2 * fx].reshape(h2, fy, w2, fx, 1).mean(axis=(1, 3))
        pc = pc[:h2 * fy, :w2 * fx].reshape(h2, fy, w2, fx, 3).mean(axis=(1, 3))
        rgb = rgb[:h2 * fy, :w2 * fx].reshape(h2, fy, w2, fx, 3).mean(axis=(1, 3))
    return out

def dxt5(rgba):
    """one level of DXT5 blocks, rows of 16-byte blocks: alpha between its block's highest and lowest (8 steps), colour
    between its block's brightest and darkest (4 steps; made for grey pictures, as the big font's)"""
    H, W = rgba.shape[:2]
    assert H % 4 == 0 and W % 4 == 0
    b = rgba.reshape(H // 4, 4, W // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(H // 4, W // 4, 16, 4).astype(np.int32)
    # alpha: a0 the highest, a1 the lowest, index k steps down from a0 (0 is a0, 1 is a1, 2-7 between)
    a = b[..., 3]; a0 = a.max(-1); a1 = a.min(-1)
    k = np.where(a0[..., None] > a1[..., None], np.rint((a0[..., None] - a) * 7 / np.maximum(a0 - a1, 1)[..., None]), 0).astype(np.uint64)
    ai = np.where(k == 0, 0, np.where(k == 7, 1, k + 1))
    abits = (ai << (3 * np.arange(16, dtype=np.uint64))).sum(-1)
    # colour: grey by its mean; c0 the brightest, c1 the darkest, as 5:6:5
    v = b[..., :3].mean(-1); hi = v.max(-1); lo = v.min(-1)
    def q(x):
        r5 = np.rint(x * 31 / 255).astype(np.uint32); g6 = np.rint(x * 63 / 255).astype(np.uint32)
        return r5 << 11 | g6 << 5 | r5
    c0, c1 = q(hi), q(lo)
    t = np.where(hi[..., None] > lo[..., None], (v - lo[..., None]) / np.maximum(hi - lo, 1e-6)[..., None], 1)
    j = np.rint((1 - t) * 3).astype(np.uint32)                       # 0 is c0, 3 is c1
    ci = np.choose(j, [0, 2, 3, 1]).astype(np.uint32)                # (index 2 is 2/3 c0, index 3 is 1/3 c0)
    cbits = (ci << (2 * np.arange(16, dtype=np.uint32))).sum(-1, dtype=np.uint64).astype(np.uint32)
    out = np.zeros((H // 4, W // 4, 16), np.uint8)
    out[..., 0] = a0; out[..., 1] = a1
    for i in range(6): out[..., 2 + i] = (abits >> np.uint64(8 * i)) & np.uint64(0xff)
    out[..., 8:10] = c0.astype('<u2')[..., None].view(np.uint8); out[..., 10:12] = c1.astype('<u2')[..., None].view(np.uint8)
    out[..., 12:16] = cbits.astype('<u4')[..., None].view(np.uint8)
    return out

def pack(png, dxt, keep):
    im = np.asarray(Image.open(png).convert('RGBA'))
    return im, [dxt5(im)] if dxt else mips(im, keep)

if __name__ == '__main__':
    out, pairs = sys.argv[1], sys.argv[2:]
    assert len(pairs) % 2 == 0
    # the game's textures named (a hash made a byte at a time: in processes of their own) and the pictures read, several at once.
    # (The files are opened here, not there: the step cache sees what this process opens)
    from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
    jobs = max(1, min(8, int(os.environ.get('XIHDUI_JOBS') or 0) or (os.cpu_count() or 2) - 2))
    bare = lambda r: r[[m.end() for m in re.finditer(r'(?:[a-z0-9]{2,}:)*', r)][0]:]
    refs = list(dict.fromkeys(bare(r) for r in pairs[0::2])); data = [open(r, 'rb').read() for r in refs]
    order = sorted(range(len(refs)), key=lambda i: -len(data[i]))      # (the largest first)
    with ThreadPoolExecutor(jobs) as th, ProcessPoolExecutor(min(6, jobs)) as pr:
        hashes = dict(zip([refs[i] for i in order], pr.map(hash_of, [data[i] for i in order])))
        packed_ = {(r, p): th.submit(pack, p, 'dxt5:' in r[:len(r) - len(bare(r))], r.startswith(('keep:', 'dup:keep:'))) for r, p in zip(pairs[0::2], pairs[1::2])}
        packed_ = {k: v.result() for k, v in packed_.items()}
    if len(pairs) // 2 > 256: sys.exit(f'build_textures: {len(pairs) // 2} pictures, and the DLL takes 256 (MAXREPL in textures.c): raise both')
    with open(out, 'wb') as f:
        f.write(b'HDR2' + struct.pack('<I', len(pairs) // 2))
        primary = {}                                      # (texture -> its main picture: the DLL uses the first)
        for ref, png in zip(pairs[0::2], pairs[1::2]):
            whole = ref
            dup = ref.startswith('dup:')                  # (a known second picture for a texture: see below)
            if dup: ref = ref[4:]
            text = -1; packed = ref.startswith('dxt5:')
            if packed: ref = ref[5:]
            keep = ref.startswith('keep:')                # (its colour kept under its clear texels: see mips)
            if keep: ref = ref[5:]
            if ref.startswith('text') and ':' in ref[4:8]:
                n, ref = ref[4:].split(':', 1); text = int(n)
            elif ref.startswith('faded:'):
                ref = ref[6:]; text = 101                 # TEXT_FADED in hdui.c
            elif ref.startswith('extra:'):
                ref = ref[6:]; text = 102                 # TEXT_EXTRA in hdui.c
            elif ref.startswith('bars:'):
                ref = ref[5:]; text = 103                 # TEXT_BARS in hdui.c: the HP/MP/TP bars' sheet
            elif ref.startswith('scroll:'):
                ref = ref[7:]; text = 104                 # TEXT_SCROLL in hdui.c: the scroll bars' sheet
            elif ref.startswith('cursor:'):
                ref = ref[7:]; text = 105                 # TEXT_CURSOR in hdui.c: the menu cursor's sheet
            elif ref.startswith('markers:'):
                ref = ref[8:]; text = 106                 # TEXT_MARKERS in hdui.c: the map markers' sheet
            elif ref.startswith('logo:'):
                ref = ref[5:]; text = 109                 # TEXT_LOGO in hdui.c: the title screen's logo
            elif ref.startswith('titlebtn:'):
                ref = ref[9:]; text = 110                 # TEXT_TITLEBTN in hdui.c: the title screen's buttons
            elif ref.startswith('token:'):
                ref = ref[6:]; text = 111                 # TEXT_TOKEN in hdui.c: the security token
            elif ref.startswith('banner:'):
                ref = ref[7:]; text = 112                 # TEXT_BANNER in hdui.c: the title screen's expansion banners
            elif ref.startswith('tabs:'):
                ref = ref[5:]; text = 108                 # TEXT_TABS in hdui.c: the chat window's tabs
            elif ref.startswith('info:'):
                ref = ref[5:]; text = 107                 # TEXT_INFO in hdui.c: the character information's sheet, its letters the game's
            w, h, fmt, hsh = hashes[ref]
            # two main pictures for one of the game's textures (two of its names, one texture): the DLL only ever uses
            # the first, so the second never shows, unnoticed (the red triangles, 2026-10-28). Stop, unless it is marked
            # dup: (known, and waiting on the project author's decision). Other styles (faded:, extra:) are not main.
            if text not in (101, 102):
                k = (w, h, fmt, hsh)
                if k in primary and not dup:
                    sys.exit(f'build_textures: {ref} is the same texture as {primary[k][0]}: {png} would never be used '
                             f'({primary[k][1]} is). Make one picture for both, or mark the pair dup: in tools\\build.py.')
                if k in primary: print(f'  (dup: {png} is never used: {primary[k][1]} is, for the same texture)')
                primary.setdefault(k, (ref, png))
            im, levels = packed_[whole, png]
            f.write(struct.pack('<3IQi3I', w, h, fmt, hsh, text, im.shape[1], im.shape[0], len(levels) | (0x100 if packed else 0)))
            for l in levels: f.write(l.tobytes())
            print(f'{ref}: {w}x{h} format {fmt} hash {hsh:016x} -> {png} {im.shape[1]}x{im.shape[0]}, ' + ('DXT5' if packed else f'{len(levels)} levels'))
