"""The textures a capture saved (tex\\*.tex, see dump_tex in dll\\hdui.c) as PNGs, plus a contact sheet labelled with
each texture's address, size and format, and how the capture's screen-space draws use them.
usage: textures.py <capture folder> <out folder>"""
import os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts'))
from ffxitex import dxt

FOURCC = {0x31545844: 'DXT1', 0x32545844: 'DXT2', 0x33545844: 'DXT3', 0x34545844: 'DXT4', 0x35545844: 'DXT5'}

def load(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'HDTX'
    w, h, fmt, pitch, rows = struct.unpack_from('<5I', b, 4)
    data = b[24:]
    if fmt in FOURCC:
        kind = FOURCC[fmt]
        bs = 8 if kind == 'DXT1' else 16
        packed = b''.join(data[r * pitch:r * pitch + ((w + 3) // 4) * bs] for r in range(rows))
        if kind in ('DXT2', 'DXT3'): return dxt(packed, w, h, 'DXT3').astype(np.uint8), kind
        if kind == 'DXT1': return dxt(packed, w, h, 'DXT1').astype(np.uint8), kind
        return None, kind
    a = np.frombuffer(data[:rows * pitch], np.uint8).reshape(rows, pitch)
    if fmt in (21, 22):                         # A8R8G8B8, X8R8G8B8
        p = a[:, :w * 4].reshape(h, w, 4)[..., [2, 1, 0, 3]].copy()
        if fmt == 22: p[..., 3] = 255
        return p, 'A8R8G8B8' if fmt == 21 else 'X8R8G8B8'
    if fmt in (26, 25, 23):                     # A4R4G4B4, A1R5G5B5, R5G6B5
        v = a[:, :w * 2].copy().view('<u2').reshape(h, w).astype(np.uint32)
        if fmt == 26: r, g, bl, al = (v >> 8) & 15, (v >> 4) & 15, v & 15, v >> 12; k = 17
        elif fmt == 25: r, g, bl, al = (v >> 10) & 31, (v >> 5) & 31, v & 31, (v >> 15) * 31; k = 255 / 31
        else: r, g, bl, al = (v >> 11) & 31, ((v >> 5) & 63) // 2, v & 31, np.full_like(v, 31); k = 255 / 31
        return (np.stack([r, g, bl, al], -1) * k).astype(np.uint8), {26: 'A4R4G4B4', 25: 'A1R5G5B5', 23: 'R5G6B5'}[fmt]
    if fmt == 28:                               # A8
        return np.dstack([np.full((h, w), 255, np.uint8)] * 3 + [a[:, :w]]), 'A8'
    return None, 'format %d' % fmt

def on_grey(p):
    """alpha shown over a checker (FFXI's opaque is 0x80: alpha scaled so 0x80 shows solid)"""
    h, w = p.shape[:2]
    al = np.clip(p[..., 3:4].astype(np.float32) * 2 / 255, 0, 1)
    yy, xx = np.mgrid[0:h, 0:w]
    bg = np.where(((yy // 8) + (xx // 8)) % 2, 70, 100)[..., None].astype(np.float32)
    return (p[..., :3] * al + bg * (1 - al)).astype(np.uint8)

if __name__ == '__main__':
    cap, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    # how the capture uses each texture: count of screen-space draws, and the first quad's size and UV rectangle
    uses, cur = {}, {}
    capf = os.path.join(cap, 'capture.txt')
    if os.path.exists(capf):
        for line in open(capf):
            if line.startswith('T 0 '):
                f = line.split(); cur[0] = f[2].lower()
            elif line.startswith('U ') and 0 in cur:
                f = line.split()
                stride, fvf = int(f[3]), int(f[4])
                if fvf & 0x00E == 0x004 and len(f) > 6 + 6:
                    w = [int(x, 16) for x in f[6:6 + stride // 4 * 4]]
                    fl = np.array(w, np.uint32).view(np.float32)
                    u = uses.setdefault(cur[0], [0, None]); u[0] += 1
                    if u[1] is None and stride == 28:
                        q = fl.reshape(-1, 7)
                        u[1] = (q[0, 0], q[0, 1], q[-1, 0] - q[0, 0], q[-1, 1] - q[0, 1], q[0, 5], q[0, 6], q[-1, 5], q[-1, 6])
    tiles = []
    for fn in sorted(os.listdir(os.path.join(cap, 'tex'))):
        if not fn.endswith('.tex'): continue
        tid = fn[:-4].lower()
        p, kind = load(os.path.join(cap, 'tex', fn))
        if p is None: print(tid, kind, 'not decoded'); continue
        Image.fromarray(p, 'RGBA').save(os.path.join(out, tid + '.png'))
        u = uses.get(tid.lstrip('0') if tid.lstrip('0') in uses else tid, uses.get(tid, [0, None]))
        tiles.append((tid, p, kind, u))
    # contact sheet: each texture fitted into 256x256, labelled
    cols, cell = 6, 300
    sheet = Image.new('RGB', (cols * cell, ((len(tiles) + cols - 1) // cols) * (cell + 40)), (30, 30, 30))
    dr = ImageDraw.Draw(sheet)
    for i, (tid, p, kind, u) in enumerate(tiles):
        im = Image.fromarray(on_grey(p))
        s = min(256 / im.width, 256 / im.height, 8)
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.NEAREST)
        x, y = (i % cols) * cell, (i // cols) * (cell + 40)
        sheet.paste(im, (x + 4, y + 4))
        dr.text((x + 4, y + 264), f'{tid} {p.shape[1]}x{p.shape[0]} {kind}', fill=(255, 255, 0))
        dr.text((x + 4, y + 278), f'{u[0]} draws' + (' first %.0f,%.0f %.0fx%.0f' % u[1][:4] if u[1] else ''), fill=(200, 200, 200))
    sheet.save(os.path.join(out, 'contact.png'))
    print(len(tiles), 'textures ->', out)
