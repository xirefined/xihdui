"""Decode the "font    font" sheet from any 51.DAT (any size), print its header and write it composited on grey.
usage: check_dat.py <51.DAT> <out.png>"""
import struct, sys
import numpy as np
from PIL import Image

d = open(sys.argv[1], 'rb').read()
t = d.find(b'\xa1font    font    ')
w, h = struct.unpack_from('<ii', d, t + 21)
size, pitch = struct.unpack_from('<II', d, t + 17 + 44)
print('sheet', w, h, d[t + 57:t + 61][::-1].decode(), hex(size), hex(pitch))
b = np.frombuffer(d[t + 69:t + 69 + size], np.uint8).reshape(h // 4, w // 4, 16)
al = np.stack([(b[..., i // 2] >> (4 * (i & 1))) & 15 for i in range(16)], -1) * 17
c0 = b[..., 8].astype(np.int32) | (b[..., 9].astype(np.int32) << 8); c1 = b[..., 10].astype(np.int32) | (b[..., 11].astype(np.int32) << 8)
bits = sum(b[..., 12 + k].astype(np.uint32) << (8 * k) for k in range(4))
def rgb(c): return np.stack([((c >> 11) & 31) * 255 / 31, ((c >> 5) & 63) * 255 / 63, (c & 31) * 255 / 31], -1)
p0, p1 = rgb(c0), rgb(c1)
pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3], 2)
idx = np.stack([(bits >> (2 * i)) & 3 for i in range(16)], -1).astype(np.int64)
px = np.take_along_axis(pal, idx[..., None].repeat(3, -1), 2)
img = px.reshape(h // 4, w // 4, 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, 3)
a = al.reshape(h // 4, w // 4, 4, 4).transpose(0, 2, 1, 3).reshape(h, w) / 0x88
print('alpha levels', sorted(set(np.unique(al).tolist())))
out = img * np.clip(a, 0, 1)[..., None] + 110 * (1 - np.clip(a, 0, 1)[..., None])
Image.fromarray(out.astype(np.uint8)).save(sys.argv[2])
