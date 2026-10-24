"""Pair kerning from an OpenType font's GPOS table (lookup type 2, pair adjustment, formats 1 and 2, also inside
extension lookups), with the cmap (format 4) to map characters to glyphs and hmtx/hhea for advances.
kerning(path, chars) -> (units_per_em, {char: advance}, {(a, b): x adjustment}) in font units."""
import struct

def tables(d):
    n = struct.unpack_from('>H', d, 4)[0]
    return {d[12 + 16 * i:16 + 16 * i].decode('latin-1'): struct.unpack_from('>II', d, 12 + 16 * i + 8) for i in range(n)}

def cmap4(d, off):
    n = struct.unpack_from('>H', d, off + 2)[0]
    best = None
    for i in range(n):
        pid, eid, o = struct.unpack_from('>HHI', d, off + 4 + 8 * i)
        if struct.unpack_from('>H', d, off + o)[0] == 4 and (pid, eid) in ((3, 1), (0, 3), (0, 4), (3, 0)): best = off + o
    m = {}
    segx2 = struct.unpack_from('>H', d, best + 6)[0]; seg = segx2 // 2
    ends = struct.unpack_from(f'>{seg}H', d, best + 14)
    starts = struct.unpack_from(f'>{seg}H', d, best + 16 + segx2)
    deltas = struct.unpack_from(f'>{seg}h', d, best + 16 + 2 * segx2)
    roff_at = best + 16 + 3 * segx2
    roffs = struct.unpack_from(f'>{seg}H', d, roff_at)
    for s in range(seg):
        for c in range(starts[s], ends[s] + 1):
            if c == 0xffff: continue
            if roffs[s] == 0: g = (c + deltas[s]) & 0xffff
            else:
                g = struct.unpack_from('>H', d, roff_at + 2 * s + roffs[s] + 2 * (c - starts[s]))[0]
                if g: g = (g + deltas[s]) & 0xffff
            m[c] = g
    return m

def coverage(d, off):
    fmt = struct.unpack_from('>H', d, off)[0]
    if fmt == 1:
        n = struct.unpack_from('>H', d, off + 2)[0]
        return {g: i for i, g in enumerate(struct.unpack_from(f'>{n}H', d, off + 4))}
    n = struct.unpack_from('>H', d, off + 2)[0]; out = {}
    for i in range(n):
        s, e, idx = struct.unpack_from('>HHH', d, off + 4 + 6 * i)
        for g in range(s, e + 1): out[g] = idx + g - s
    return out

def classdef(d, off):
    fmt = struct.unpack_from('>H', d, off)[0]; out = {}
    if fmt == 1:
        start, n = struct.unpack_from('>HH', d, off + 2)
        for i, c in enumerate(struct.unpack_from(f'>{n}H', d, off + 6)): out[start + i] = c
    else:
        n = struct.unpack_from('>H', d, off + 2)[0]
        for i in range(n):
            s, e, c = struct.unpack_from('>HHH', d, off + 4 + 6 * i)
            for g in range(s, e + 1): out[g] = c
    return out

VSIZE = lambda vf: bin(vf & 0xff).count('1') * 2

def xadv(d, off, vf):
    """the x placement + x advance adjustment of a ValueRecord (kerning lives in XAdvance, bit 2)"""
    v, o = 0, off
    for bit in range(8):
        if vf & (1 << bit):
            val = struct.unpack_from('>h', d, o)[0]
            if bit == 2: v += val
            o += 2
    return v

def pairpos(d, off, kern, glyphs):
    fmt, cov_o, vf1, vf2 = struct.unpack_from('>HHHH', d, off)
    cov = coverage(d, off + cov_o)
    s1, s2 = VSIZE(vf1), VSIZE(vf2)
    if fmt == 1:
        n = struct.unpack_from('>H', d, off + 8)[0]
        sets = struct.unpack_from(f'>{n}H', d, off + 10)
        for g1, ci in cov.items():
            if g1 not in glyphs: continue
            so = off + sets[ci]
            cnt = struct.unpack_from('>H', d, so)[0]
            for k in range(cnt):
                ro = so + 2 + k * (2 + s1 + s2)
                g2 = struct.unpack_from('>H', d, ro)[0]
                if g2 in glyphs: kern.setdefault((g1, g2), xadv(d, ro + 2, vf1))
    else:
        cd1_o, cd2_o, n1, n2 = struct.unpack_from('>HHHH', d, off + 8)
        c1, c2 = classdef(d, off + cd1_o), classdef(d, off + cd2_o)
        for g1 in cov:
            if g1 not in glyphs: continue
            for g2 in glyphs:
                a, b = c1.get(g1, 0), c2.get(g2, 0)
                ro = off + 16 + (a * n2 + b) * (s1 + s2)
                v = xadv(d, ro, vf1)
                if v: kern.setdefault((g1, g2), v)

def kerning(path, chars):
    d = open(path, 'rb').read()
    t = tables(d)
    upem = struct.unpack_from('>H', d, t['head'][0] + 18)[0]
    cm = cmap4(d, t['cmap'][0])
    gid = {c: cm.get(ord(c), 0) for c in chars}
    nh = struct.unpack_from('>H', d, t['hhea'][0] + 34)[0]
    def adv(g): return struct.unpack_from('>H', d, t['hmtx'][0] + 4 * min(g, nh - 1))[0]
    glyphs = set(gid.values())
    kern = {}
    g = t['GPOS'][0]
    ll = g + struct.unpack_from('>H', d, g + 8)[0]
    for i in range(struct.unpack_from('>H', d, ll)[0]):
        lo = ll + struct.unpack_from('>H', d, ll + 2 + 2 * i)[0]
        ty, _, n = struct.unpack_from('>HHH', d, lo)
        for k in range(n):
            so = lo + struct.unpack_from('>H', d, lo + 6 + 2 * k)[0]
            sty = ty
            if ty == 9:   # extension
                sty, eo = struct.unpack_from('>HI', d, so + 2); so += eo
            if sty == 2: pairpos(d, so, kern, glyphs)
    inv = {v: c for c, v in gid.items()}
    return upem, {c: adv(gid[c]) for c in chars}, {(inv[a], inv[b]): v for (a, b), v in kern.items() if a in inv and b in inv}

if __name__ == '__main__':
    import sys
    upem, adv, k = kerning(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'AVTovWaLTyafr')
    print('units/em', upem, 'pairs', len(k))
    for p in ('AV', 'To', 'Ty', 'Wa', 'LT', 'Av', 'Yo', 'rt', 'fi'): print(p, k.get((p[0], p[1]), 0))
