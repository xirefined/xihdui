"""The big font's advance for each character (the Help line, the chat log, item names: the game's 2048-wide font sheet,
32-texel cells in character order, a cell's number + 32 its code), measured from captures: within a line (glyph
quads of one size on one row), the step from a glyph to the next is the first glyph's advance. Prints the
advances found (in sheet texels, so they scale with the quads) and how many times each was seen, as JSON.
usage: bigfont_advances.py <out.json> <capture.txt> [...]"""
import sys, json, struct, collections

def f32(h): return struct.unpack('<f', struct.pack('<I', int(h, 16)))[0]

seen = collections.defaultdict(collections.Counter)
for path in sys.argv[2:]:
    tex = None; quads = []
    def flush():
        # one batch of quads drawn with the font sheet: rows of glyphs
        rows = collections.defaultdict(list)
        for q in quads: rows[(round(q[1], 1), round(q[3] - q[1], 1))].append(q)
        for row in rows.values():
            row.sort()
            for a, b in zip(row, row[1:]):
                w = a[2] - a[0]
                step = (b[0] - a[0]) * 32 / w                 # in sheet texels (a quad is a 32-texel cell)
                if 0 < step < 40: seen[a[4]][round(step)] += 1
        quads.clear()
    try: lines = open(path, errors='replace')
    except FileNotFoundError: continue                # (a capture deleted meanwhile)
    for line in lines:
        p = line.split()
        if not p: continue
        if p[0] == 'T' and len(p) >= 6 and p[1] == '0':
            big = p[3] == '2048'
            if not big and quads: flush()
            tex = big
        elif p[0] == 'F': flush()
        elif p[0] == 'U' and tex and len(p) >= 34 and p[3] == '28' and p[5] == '4':
            d = [f32(h) for h in p[6:34]]
            x0, y0, x1, y1, u0, v0 = d[0], d[1], d[7], d[15], d[5], d[6]
            if not 6 <= x1 - x0 <= 64: continue
            cell = int(round(u0 * 2048)) // 32 + 64 * (int(round(v0 * 4096)) // 32)
            quads.append((x0, y0, x1, y1, cell))
    flush()
out = {}
for cell, c in sorted(seen.items()):
    step, n = c.most_common(1)[0]
    if n >= 2 or len(c) == 1: out[str(cell)] = [step, n]
json.dump(out, open(sys.argv[1], 'w'), indent=0)
print(len(out), 'characters measured')
