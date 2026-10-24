"""Decode an FFXI texture (flag + 16-byte name + BITMAPINFOHEADER ...) at a given offset to RGBA numpy.
Handles DXT1/DXT3 (flag 0xA1/0xB1) and uncompressed 8-bit paletted / 32-bit (flag 0x91/0x01/...).
usage as script: ffxitex.py <dat> <hexoffset> <out.png> [scale]   (alpha rescaled so 0x80 -> 255)"""
import struct, sys
import numpy as np
from PIL import Image

def _565(c):
    return np.stack([((c >> 11) & 31) * 255 / 31, ((c >> 5) & 63) * 255 / 63, (c & 31) * 255 / 31], -1)

def dxt(data, w, h, kind):
    bw, bh = max(1, w // 4), max(1, h // 4)
    bs = 8 if kind == 'DXT1' else 16
    b = np.frombuffer(data[:bw * bh * bs], np.uint8).reshape(bh, bw, bs)
    cb = b[..., bs - 8:]
    c0 = cb[..., 0].astype(np.uint32) | (cb[..., 1].astype(np.uint32) << 8)
    c1 = cb[..., 2].astype(np.uint32) | (cb[..., 3].astype(np.uint32) << 8)
    bits = cb[..., 4].astype(np.uint32) | (cb[..., 5].astype(np.uint32) << 8) | (cb[..., 6].astype(np.uint32) << 16) | (cb[..., 7].astype(np.uint32) << 24)
    p0, p1 = _565(c0), _565(c1)
    four = (c0 > c1)[..., None]
    p2 = np.where(four, (2 * p0 + p1) / 3, (p0 + p1) / 2)
    p3 = np.where(four, (p0 + 2 * p1) / 3, 0)
    pal = np.stack([p0, p1, p2, p3], 2)  # bh,bw,4,3
    out = np.zeros((bh * 4, bw * 4, 4), np.float32)
    for i in range(16):
        idx = (bits >> (2 * i)) & 3
        col = np.take_along_axis(pal, idx[..., None, None].astype(np.int64).repeat(3, -1), 2)[:, :, 0]
        y, x = i // 4, i % 4
        out[y::4, x::4, :3] = col
        if kind == 'DXT3':
            a = (b[..., i // 2] >> (4 * (i & 1))) & 15
            out[y::4, x::4, 3] = a * 17
        else:
            out[y::4, x::4, 3] = np.where((~four[..., 0]) & (idx == 3), 0, 255)
    return out[:h, :w]

def decode(d, o):
    flag = d[o]
    name = d[o + 1:o + 17]
    w, h, planes, bpp = struct.unpack_from('<iiHH', d, o + 21)
    p = o + 17 + 40
    if flag == 0xB1:
        p += 4  # 0xB1: one extra dword before the palette / pixels (uncompressed)
    elif flag in (0xA1, 0x81):
        kind = bytes(d[p:p + 4])[::-1].decode('latin1')  # stored 'DXT3' reversed? handle both
        k2 = bytes(d[p:p + 4]).decode('latin1')
        kind = k2 if k2.startswith('DXT') else kind
        if not kind.startswith('DXT'):
            kind = 'DXT' + chr(d[p])
        size = struct.unpack_from('<I', d, p + 4)[0]
        start = p + 12
        return name, dxt(d[start:start + size], w, abs(h), kind), kind
    # uncompressed (0x91, 0xB1, 0x01, ...)
    if bpp == 8:
        pal = np.frombuffer(d[p:p + 1024], np.uint8).reshape(256, 4)[:, [2, 1, 0, 3]].astype(np.float32)
        px = np.frombuffer(d[p + 1024:p + 1024 + w * abs(h)], np.uint8).reshape(abs(h), w)
        img = pal[px]
    elif bpp == 32:
        img = np.frombuffer(d[p:p + w * abs(h) * 4], np.uint8).reshape(abs(h), w, 4)[..., [2, 1, 0, 3]].astype(np.float32)
    elif bpp == 4:
        pal = np.frombuffer(d[p:p + 64], np.uint8).reshape(16, 4)[:, [2, 1, 0, 3]].astype(np.float32)
        raw = np.frombuffer(d[p + 64:p + 64 + w * abs(h) // 2], np.uint8)
        px = np.stack([raw >> 4, raw & 15], -1).reshape(abs(h), w)
        img = pal[px]
    else:
        raise ValueError('bpp %d' % bpp)
    if h > 0: img = img[::-1]
    return name, img, 'bpp%d' % bpp

def to_png(img, path, scale=1, bg=(40, 40, 60)):
    a = np.clip(img[..., 3:4] * 2, 0, 255) / 255  # FFXI 0x80 = opaque
    rgb = img[..., :3] * a + np.array(bg) * (1 - a)
    im = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    if scale != 1: im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(path)

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    name, img, kind = decode(d, int(sys.argv[2], 16))
    print(name, img.shape, kind, 'alpha max', img[..., 3].max())
    to_png(img, sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1)
