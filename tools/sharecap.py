"""Captures that can be shared: the replay gate's, without the game's art and without what is not being tested.
A shared capture (captures\\<case>.txt.gz) is the game's calls only: the 2D draws that touch the case's regions and the states
around them, and for each texture those draws use, its size and its bytes' hash. No texture, none of the chat or the names
elsewhere on the screen, none of the game's code addresses. The textures come from the player's own game: its DAT files, and
those xihdui saved there (tools\\game_refs.py). One in neither (a map, an item's icon) is a plain grey tile.

  sharecap.py fill            every shared capture made whole again, in fonts\\out\\shared (after a build: it uses fonts\\out\\ref)
                              then: python tools/regress.py --dll <new.dll> --captures fonts/out/shared --base <old.dll>
  sharecap.py make [<case> ...]    (the author's: from fonts\\out\\regress\\captures) made, filled again, replayed and compared
                              with the whole capture in its regions, and the words left in it listed: READ THEM, and
                              LOOK AT every picture (fonts\\out\\shared\\<case>\now.png: the chat's font is not in the words), before committing"""
import argparse, glob, gzip, hashlib, io, json, os, re, shutil, struct, sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
root = os.path.dirname(here)
out = os.path.join(root, 'fonts', 'out')
shared = os.path.join(root, 'captures')
FMT = {0x31545844: 8, 0x33545844: 16}                     # (DXT1, DXT3: a 4x4 block's bytes)
WHOLE = 0.6                                               # (a quad this part of the target, each way: the screen, not something on it)
NOT_SHARED = ('storage_options',                          # (its region is over the chat)
              'zoning_label', 'number_over_name',         # (they need the name that is left out)
              'widescan_crosshair',                       # (nothing but its map, which is not shared)
              'damage_number')                            # (another player's name; damage_number_two is the same)
MX, MY = 25, 6                                            # (around a region, in its units: the rest of its words)

def level0(b):
    """(width, height, format, the hash of its rows without padding) of a .tex"""
    w, h, fmt, pitch, rows = struct.unpack_from('<5I', b, 4)
    n = (w + 3) // 4 * FMT[fmt] if fmt in FMT else pitch
    return w, h, fmt, hashlib.sha1(b''.join(b[24 + y * pitch:24 + y * pitch + n] for y in range(rows))).hexdigest()

def own_textures():
    """{what level0 gives: the .tex's bytes}: the textures of this PC's game, from the DATs xihdui reads and fonts\\out\\ref"""
    import game_refs, build
    got = {}
    for p in glob.glob(os.path.join(out, 'ref', '**', '*.tex'), recursive=True):
        b = open(p, 'rb').read()
        if b[:4] == b'HDTX': got[level0(b)] = b
    rom = os.path.join(build.find_game(None, None, out), 'SquareEnix', 'FINAL FANTASY XI', 'ROM')
    for dat in sorted({v[0] for v in game_refs.DAT_REFS.values()}):
        p = os.path.join(rom, *dat.split('/')) + '.DAT'
        if not os.path.exists(p): continue
        d = open(p, 'rb').read()
        for m in re.finditer(b'\xa1(?=.{16}[(]\0\0\0)', d, re.S):
            o = m.start()
            if o + 69 > len(d): break
            w, h = struct.unpack_from('<ii', d, o + 21)
            cc = d[o + 57:o + 61]; cc = cc if cc in game_refs.FOURCC else cc[::-1]
            if cc not in game_refs.FOURCC or not (0 < w <= 4096 and 0 < abs(h) <= 4096): continue
            fmt, bs = game_refs.FOURCC[cc]; pitch, rows = (w + 3) // 4 * bs, (abs(h) + 3) // 4
            b = b'HDTX' + struct.pack('<5I', w, abs(h), fmt, pitch, rows) + d[o + 69:o + 69 + pitch * rows]
            if len(b) == 24 + pitch * rows: got.setdefault(level0(b), b)
    return got

def floats(x): return struct.unpack('<%df' % len(x), struct.pack('<%dI' % len(x), *(int(v, 16) for v in x)))

def private():
    """the names in private.txt (beside the README or in the main folder; never committed), as tools\release.py reads them"""
    import work
    for d in (root, work.main_folder()):
        p = os.path.join(d, 'private.txt')
        if os.path.exists(p): return [x.strip().lower() for x in open(p, encoding='utf-8') if len(x.strip()) >= 3]
    sys.exit('sharecap: no private.txt (the names to keep out, one to a line): nothing is made without it')

def named(word, names):
    """a word with a private name in it, or three letters in a row of one that was cut"""
    w = re.sub(r'[^a-z]', '', word.lower())
    return any(n[i:i + 3] in w for n in names for i in range(len(n) - 2) if len(w) < len(n) + 8)

def runs(txt, names):
    """the boxes of the runs of a replay's text.txt that say a private name: (screen or menu, x0, y0, x1, y1)"""
    for m in re.finditer(r'(screen|menu)\s+x\s+([-\d.]+) y\s+([-\d.]+) baseline\s+([-\d.]+) set\s+-?\d+\s+"(.*)"', open(txt, encoding='utf-8', errors='replace').read()):
        if named(m.group(5), names):
            x, y, b = (float(v) for v in m.group(2, 3, 4)); h = b - y
            yield m.group(1), x - 0.1 * h, y - 0.1 * h, x + len(m.group(5).replace('[icon] ', 'xx')) * 0.75 * h, b + 0.1 * h

def reduced(text, boxes, k, hide=()):
    """the lines kept, and the ids of the textures their draws use"""
    m = re.search(r'back buffer (\d+)', text[:200]); back = int(m.group(1)) if m else 3840
    keep, used, tex, size, fvf, w, h = [], set(), {}, {}, 0, back, back * 9 // 16
    for l in text.splitlines():
        x = l.split()
        if not x: continue
        if x[0] == '#':
            if 'back buffer' in l: keep.append(l)
            continue
        if x[0] == 'T': tex[x[1]] = x[2]; size[x[1]] = x[3:5]
        elif x[0] == 'V': fvf = int(x[1])
        elif x[0] == 'G': w, h = int(x[1]), int(x[2])
        elif x[0] == 'U':
            if not fvf & 4: continue                      # (3D: not what xihdui draws)
            st = int(x[3]) // 4; v = floats(x[6:]); xs, ys = v[0::st], v[1::st]
            b = min(xs), min(ys), max(xs), max(ys)
            s = k * w / back                              # (a region's units to this target's pixels)
            if not (b[2] - b[0] > WHOLE * w and b[3] - b[1] > WHOLE * h) and \
               not any(b[0] < (r[2] + MX) * s and b[2] > (r[0] - MX) * s and b[1] < (r[3] + MY) * s and b[3] > (r[1] - MY) * s for r in boxes): continue
            if any(b[0] < q[3] and b[2] > q[1] and b[1] < q[4] and b[3] > q[2] and b[2] - b[0] < 2 * (q[4] - q[2])
                   for q in hide if (q[0] == 'screen') == (w == back)): continue      # (a letter of a private name)
            # (the chat's font: only what is wholly inside a region. The words below do not list it: look at the pictures)
            if size.get('0') == ['2048', '4096'] and not any(b[0] >= r[0] * s and b[2] <= r[2] * s and b[1] >= r[1] * s and b[3] <= r[3] * s for r in boxes): continue
            used |= set(tex.values())
        keep.append(l)
    return keep, used

def make(names):
    import regress
    os.makedirs(shared, exist_ok=True)
    have, dll = own_textures(), max([d for d in glob.glob(os.path.join(root, 'dll', 'xihdui-*.dll')) if not d.endswith('-windower.dll')], key=os.path.getmtime)
    tmp = os.path.join(out, 'shared'); os.makedirs(tmp, exist_ok=True); names_out = private()
    for c in json.load(open(os.path.join(here, 'regress_cases.json'), encoding='utf-8'))['cases']:
        if names and c['name'] not in names: continue
        if any(b is None for b in c['regions'].values()) or 'ximap' in c or c['name'] in NOT_SHARED or any('=../' in s for s in c.get('settings', [])):
            print(f'  left out  {c["name"]}: the whole screen, ximap, not worth sharing, or a file of the player\'s'); continue
        src = os.path.join(out, 'regress', 'captures', c['capture'])
        text = open(os.path.join(src, 'capture.txt'), encoding='latin1').read()
        settings = c.get('settings', []) + ['last=1']; all_ = os.path.join(tmp, 'all.txt')
        whole = regress.replay(dll, os.path.join(src, 'capture.txt'), settings + ['text=' + all_], os.path.join(tmp, 'a.bmp'))
        lines, used = reduced(text, list(c['regions'].values()), regress.K, list(runs(all_, names_out)))
        textures = {}
        for t in sorted(used):
            p = os.path.join(src, 'tex', t + '.tex')
            if os.path.exists(p): textures[t] = level0(open(p, 'rb').read())
        head = dict(case=c['name'], why=c['why'], settings=c.get('settings', []), regions=c['regions'], textures=textures)
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode='wb', mtime=0, filename='') as g: g.write((json.dumps(head) + '\n' + '\n'.join(lines) + '\n').encode('latin1'))
        f = os.path.join(tmp, c['name'] + '.txt.gz')               # (into captures\ only once the words are checked)
        with open(f, 'wb') as o: o.write(buf.getvalue())
        missing = fill_one(f, have)
        txt = os.path.join(tmp, c['name'], 'words.txt')
        shots = whole, regress.replay(dll, os.path.join(tmp, c['name'], 'capture.txt'), settings + ['text=' + txt], os.path.join(tmp, 'a.bmp'))
        from PIL import Image; Image.fromarray(shots[1]).resize((1600, 900)).save(os.path.join(tmp, c['name'], 'now.png'))
        ws = sorted({w.split('|')[-1] for w in regress.read_text(txt)})
        if any(named(w, names_out) for w in ws): print(f'  REFUSED  {c["name"]}: a private name is still in it: {" ".join(ws)}'); continue
        shutil.copyfile(f, os.path.join(shared, c['name'] + '.txt.gz')); r = []
        for n, b in c['regions'].items():
            q = regress.compare(*(regress.region(s, b) for s in shots)); r.append(f'{n} {100 * q[0]:.2f}%/{q[1]:.1f}')
        print(f'  {c["name"]}: {len(buf.getvalue()) // 1024} KB, {len(textures)} textures ({missing} grey), differs {" ".join(r)}\n      words: {" ".join(ws)}', flush=True)
    for p in glob.glob(os.path.join(tmp, 'a*.bmp')) + glob.glob(os.path.join(tmp, 'a*.log')): os.remove(p)

def fill_one(f, have):
    with gzip.open(f) as g: head, body = g.read().split(b'\n', 1)
    head = json.loads(head); missing = 0
    if not re.fullmatch(r'\w+', head['case']): sys.exit('sharecap: not a case\'s name: ' + head['case'])
    d = os.path.join(out, 'shared', head['case'])
    shutil.rmtree(d, ignore_errors=True); os.makedirs(os.path.join(d, 'tex'))
    with open(os.path.join(d, 'capture.txt'), 'wb') as o: o.write(body)
    with open(os.path.join(d, 'case.json'), 'w', encoding='utf-8') as o: json.dump({k: head[k] for k in ('case', 'why', 'settings', 'regions')}, o)
    for t, k in head['textures'].items():
        if not re.fullmatch(r'[0-9a-fA-F]{1,16}', t): sys.exit('sharecap: not a texture\'s name: ' + t)
        b = have.get(tuple(k))
        if b is None:
            w, h = k[:2]; missing += 1
            if not (0 < w <= 4096 and 0 < h <= 4096): continue
            b = b'HDTX' + struct.pack('<5I', w, h, 21, w * 4, h) + b'\x60\x60\x60\xff' * (w * h)
        with open(os.path.join(d, 'tex', t + '.tex'), 'wb') as o: o.write(b)
    return missing

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('what', choices=('fill', 'make')); ap.add_argument('cases', nargs='*'); a = ap.parse_args()
    if a.what == 'make': return make(a.cases)
    fill()

def fill(say=True):
    shutil.rmtree(os.path.join(out, 'shared'), ignore_errors=True)
    have, fs = own_textures(), sorted(glob.glob(os.path.join(shared, '*.txt.gz')))
    n = sum(fill_one(f, have) for f in fs)
    if say: print(f'{len(fs)} captures in {os.path.join(out, "shared")}; {n} of their textures not in this game\'s files (grey tiles)')

if __name__ == '__main__': main()
