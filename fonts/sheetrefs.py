"""Every reference to the "font    font" sheet in 51.DAT. A reference is the 16-byte texture name followed by
12 int16: quad corners (x0,y0)(x1,y0)(x0,y1)(x1,y1), then the texture rectangle w, h, x, y in sheet pixels.
One kind carries a flag byte (01) between the name and the numbers. find_refs() returns (offset of the numbers,
values) for each reference and the ones that fit neither layout.  usage: sheetrefs.py <51.DAT>"""
import struct, sys

NAME = b'font    font    '

def fits(v, size=256):
    x0, y0, x1, y0b, x0b, y1, x1b, y1b, tw, th, tx, ty = v
    return (x0 == x0b and x1 == x1b and y0 == y0b and y1 == y1b and 0 < tw <= size and 0 < th <= size
            and 0 <= tx and 0 <= ty and tx + tw <= size and ty + th <= size)

def find_refs(d, size=256):
    tex = d.find(b'\xa1' + NAME)
    refs, bad, p = [], [], 0
    while True:
        j = d.find(NAME, p)
        if j < 0: break
        p = j + 1
        if j == tex + 1: continue
        for skip in (0, 1):
            o = j + 16 + skip
            v = struct.unpack_from('<12h', d, o)
            if fits(v, size): refs.append((o, v)); break
        else:
            bad.append(j)
    return tex, refs, bad

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    tex, refs, bad = find_refs(d)
    flagged = sum(1 for o, v in refs if d[o - 1] == 1 and d[o - 17:o - 1] == NAME)
    print(f'{len(refs)} references fit ({flagged} with the flag byte), {len(bad)} do not')
    for j in bad[:20]: print('  %#x' % j, d[j + 16:j + 16 + 26].hex(' '))
