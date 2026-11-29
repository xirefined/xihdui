"""xh_help.bin: the game's menu help lines and the big font's advances, for xihdui to draw a Help line whole from its
first frame (the network window hidden: the line drawn across the widened window). Built from your own install, never
committed: the help lines are in ROM\\165\\75.DAT, each byte inverted (XOR 0xFF), each line a null-terminated string;
the advances from bigfont_advances.py (measured from captures), with the font sheet's ink for any not measured (its
right edge plus 5 texels, as the measured ones are).
File: 'HDHL', u32 96, then 96 advances (u8, sheet texels, for codes 32-127; 0 none), u32 count, then each line as u16
length and its bytes.
usage: help_index.py <out.bin> <75.DAT> <bigfont_adv.json> [bigfont.tex]"""
import os, sys, json, struct
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)

out, dat, advj = sys.argv[1:4]
tex = sys.argv[4] if len(sys.argv) > 4 else None
d = bytes(b ^ 0xFF for b in open(dat, 'rb').read())
lines, cur = [], bytearray()
for b in d:
    if 32 <= b < 127: cur.append(b); continue
    if b == 0 and len(cur) >= 8 and b' ' in cur: lines.append(bytes(cur))
    cur = bytearray()
lines = list(dict.fromkeys(lines))                       # (once each, in the file's order)
adv = [0] * 96
for k, (step, n) in (json.load(open(advj)) if os.path.exists(advj) else {}).items():
    if 0 <= int(k) < 96: adv[int(k)] = min(255, step)
if tex and os.path.exists(tex):
    from textures import load
    import numpy as np
    p, _ = load(tex)
    for k in range(96):
        if adv[k]: continue
        cell = p[(k // 64) * 32:(k // 64) * 32 + 32, (k % 64) * 32:(k % 64) * 32 + 32, 3]
        cols = np.nonzero((cell > 40).any(0))[0]
        if len(cols): adv[k] = int(cols.max()) + 5
with open(out, 'wb') as f:
    f.write(b'HDHL' + struct.pack('<I', 96) + bytes(adv) + struct.pack('<I', len(lines)))
    for s in lines: f.write(struct.pack('<H', len(s)) + s)
print('%d help lines, %d advances' % (len(lines), sum(1 for a in adv if a)))
