"""What is drawn at a spot of a capture: each textured screen-space quad there, the game texture it draws from (named
when it is one of fonts\\out\\ref's), the cell of it, the HD picture xihdui binds in its place (fonts\\out\\hdui_textures.txt,
written by the build), the registry's pieces checked on that cell and their recorded scores; and the spot as the game
draws it, with xihdui's text on the game's art (hdart 0) and with xihdui, side by side.

  python tools/probe.py <capture folder | stamp | latest> (--at X,Y | --label TEXT | --box x0,y0,x1,y1) [--pad N]
                        [--out DIR] [--dll DLL] [--no-replay] [--set key=value ...]

Points and boxes are in the replayed picture's pixels (the back buffer's: 2560 across at 1440p), as tools\\newcase.py's --box.
--label finds a run of text by what it says (text.txt), and looks around it (--pad pixels, 24 by default).
The replays use the player's settings (xihdui.cfg in the game's addon folder) and this copy's build (its newest DLL and
fonts\\out, or the main folder's where this copy has none)."""
import argparse, glob, json, os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
root = os.path.dirname(here)
import regress, newcase, textures
from build_textures import FOURCC, BPP

def stop(s): sys.exit('probe: ' + s)

def main_root():
    """the main folder (this one, or the one a work copy was made from)"""
    try:
        import work
        return work.main_folder()
    except Exception:
        return root

def capture_dir(a):
    caps = os.path.join(newcase.game(), 'ashita', 'addons', 'xihdui', 'captures')
    if a == 'latest':
        got = sorted(glob.glob(os.path.join(caps, '*', 'capture.txt')), key=os.path.getmtime)
        if not got: stop('no captures in ' + caps)
        return os.path.dirname(got[-1])
    for d in (a, os.path.join(caps, a)):
        if os.path.exists(os.path.join(d, 'capture.txt')): return d
    stop('no capture.txt in %s (give a capture folder, its stamp, or latest)' % a)

def level0(path):
    """a saved texture's (width, height, format) and level 0's bytes without the pitch's padding"""
    b = open(path, 'rb').read()
    if b[:4] != b'HDTX': return None, None
    w, h, fmt, pitch, rows = struct.unpack_from('<5I', b, 4)
    rb = ((w + 3) // 4) * FOURCC[fmt] if fmt in FOURCC else w * BPP.get(fmt, 0)
    if not rb: return (w, h, fmt), None
    a = np.frombuffer(b, np.uint8, rows * pitch, 24).reshape(rows, pitch)[:, :rb]
    return (w, h, fmt), a.tobytes()

def ref_names(refdir):
    """the refs by size and format: (w, h, fmt) -> [(name, path)]; their bytes read only when a capture's texture is that size"""
    by = {}
    for p in sorted(glob.glob(os.path.join(refdir, '*.tex'))):
        with open(p, 'rb') as f: hdr = f.read(24)
        if hdr[:4] != b'HDTX': continue
        w, h, fmt = struct.unpack_from('<3I', hdr, 4)
        by.setdefault((w, h, fmt), []).append((os.path.basename(p)[:-4], p))
    return by

def name_of(texpath, by, memo={}):
    if texpath in memo: return memo[texpath]
    key, data = level0(texpath)
    hit = None
    if data is not None:
        for n, p in by.get(key, []):
            if level0(p)[1] == data: hit = n; break
    memo[texpath] = hit
    return hit

def draws(cap):
    """every textured screen-space quad (XYZRHW, 28-byte vertices) in the capture: its box in back-buffer pixels, the
    texture, its size, the UV box in texels, the render target, the line"""
    bbw, rt, tex, out = None, None, None, []
    for n, line in enumerate(open(os.path.join(cap, 'capture.txt'))):
        f = line.split()
        if not f: continue
        if f[0] == '#':
            m = re.match(r'# hdui capture, back buffer (\d+) wide', line)
            if m: bbw = int(m.group(1))
        elif f[0] == 'G': rt = (int(f[1]), int(f[2]))
        elif f[0] == 'T' and f[1] == '0': tex = (f[2].lower(), int(f[3]), int(f[4]), int(f[5]))
        elif f[0] == 'U' and tex and tex[0] != '00000000' and len(f) > 6 and int(f[3]) == 28 and int(f[4]) & 0xE == 4:
            nv = int(f[5])
            if len(f) < 6 + nv * 7: continue
            v = np.array([int(x, 16) for x in f[6:6 + nv * 7]], np.uint32).view(np.float32).reshape(nv, 7)
            s = (bbw or rt[0]) / rt[0] if rt else 1.0
            x, y = v[:, 0] * s, v[:, 1] * s
            u, w = v[:, 5] * tex[1], v[:, 6] * tex[2]
            out.append(dict(box=(x.min(), y.min(), x.max(), y.max()), tex=tex, uv=(u.min(), w.min(), u.max(), w.max()),
                            rt=rt, line=n + 1, colour=int(f[6 + 4], 16)))
    return out, bbw or 2560

def runs(cap, label, bbw, canvas):
    """text.txt's runs saying `label`: their boxes in back-buffer pixels (menu runs are on the menu canvas)"""
    got = []
    p = os.path.join(cap, 'text.txt')
    if not os.path.exists(p): return got
    for line in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'\S+\s+(\w+)\s+x\s+(\S+)\s+y\s+(\S+)\s+baseline\s+(\S+)\s+set\s+(\d+)\s+"(.*)"\s*$', line)
        if not m or label.lower() not in m.group(6).lower(): continue
        s = bbw / canvas[0] if m.group(1) == 'menu' and canvas else 1.0
        x, y = float(m.group(2)), float(m.group(3))
        b = float(m.group(4)) if m.group(4) != 'na' else y + 10
        got.append((m.group(6), m.group(1), (x * s, y * s, (x + 6.5 * len(m.group(6))) * s, (b + 3) * s)))
    return got

def manifest(hd):
    """ref name -> [(mark, HD picture)] from the build's list"""
    p = os.path.join(hd, 'hdui_textures.txt')
    if not os.path.exists(p): return None
    by = {}
    for line in open(p, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')            # (mark, game texture, HD picture)
        if len(f) != 3: continue
        mark, ref, pic = f
        name = os.path.basename(ref)[:-4]
        by.setdefault(name, []).append((mark, pic if os.path.isabs(pic) else os.path.join(root, 'fonts', pic)))
    return by

def checks_on(sheet, cell):
    """the registry's checks on this sheet whose region meets the cell, with their recorded scores"""
    from asset_registry import PIECES
    sp = os.path.join(here, 'asset_scores.json')
    scores = json.load(open(sp)) if os.path.exists(sp) else {}
    got = []
    base = sheet[:-2] if sheet.endswith('_u') else sheet
    for pc in PIECES:
        for ck in pc['check'] or []:
            if ck[0] not in (sheet, base): continue
            reg = ck[1]
            if reg and (reg[2] <= cell[0] or reg[0] >= cell[2] or reg[3] <= cell[1] or reg[1] >= cell[3]): continue
            label = (ck[3] if len(ck) > 3 else ck[0]) + ('@%d,%d,%d,%d' % reg if reg else '')
            got.append((pc['id'], pc['piece'], label, scores.get(label)))
    return got

def crop_tex(png_or_rgba, uv, tw, th, size=160):
    im = png_or_rgba if isinstance(png_or_rgba, Image.Image) else Image.fromarray(png_or_rgba, 'RGBA')
    kx, ky = im.width / tw, im.height / th
    x0, y0, x1, y1 = (int(np.floor(uv[0] * kx)), int(np.floor(uv[1] * ky)), int(np.ceil(uv[2] * kx)), int(np.ceil(uv[3] * ky)))
    c = im.crop((max(0, x0), max(0, y0), max(x0 + 1, x1), max(y0 + 1, y1)))
    s = max(1, min(size // max(c.width, 1), size // max(c.height, 1)))
    c = c.resize((c.width * s, c.height * s), Image.NEAREST)
    bg = Image.new('RGBA', c.size, (60, 60, 60, 255))
    for yy in range(0, c.height, 8):
        for xx in range(0, c.width, 8):
            if (xx // 8 + yy // 8) % 2: bg.paste((90, 90, 90, 255), (xx, yy, xx + 8, yy + 8))
    return Image.alpha_composite(bg, c.convert('RGBA'))

def newest_dll():
    for r in (root, main_root()):
        got = sorted(glob.glob(os.path.join(r, 'dll', 'xihdui-*.dll')), key=os.path.getmtime)
        if got: return got[-1]
    stop('no built DLL (dll\\xihdui-*.dll): build first')

def hd_dir():
    for r in (root, main_root()):
        d = os.path.join(r, 'fonts', 'out')
        if os.path.exists(os.path.join(d, 'hdui_textures.bin')): return d
    stop('no fonts\\out\\hdui_textures.bin: build first')

def use_replayer():
    """this copy's dll\\replay_cap.exe, or the main folder's where this copy has not built one"""
    if not os.path.exists(os.path.join(regress.root, 'dll', 'replay_cap.exe')):
        m = main_root()
        if not os.path.exists(os.path.join(m, 'dll', 'replay_cap.exe')): stop('no dll\\replay_cap.exe: build first')
        regress.root = m

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('capture')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--at'); g.add_argument('--label'); g.add_argument('--box')
    ap.add_argument('--pad', type=float, default=24)
    ap.add_argument('--out'); ap.add_argument('--dll'); ap.add_argument('--no-replay', action='store_true')
    ap.add_argument('--set', action='append', default=[])
    ap.add_argument('--max', type=int, default=12, help='draws listed at most (nearest first)')
    ap.add_argument('--all', action='store_true', help='also the draws that leave nothing on screen (vertex alpha 0) and the '
                    'whole-screen ones from a render target (the 3D scene, the menu canvas)')
    ap.add_argument('--nth', type=int, default=1, help='with --label: which of the runs saying it (1: the first)')
    a = ap.parse_args()
    cap = capture_dir(a.capture)
    ds, bbw = draws(cap)
    canvas = next((d['rt'] for d in ds if d['rt'] and d['rt'][0] != bbw), None)
    if a.at:
        x, y = map(float, a.at.split(',')); area = (x, y, x, y); title = 'at %g,%g' % (x, y)
    elif a.box:
        area = tuple(map(float, a.box.split(','))); title = 'box %g,%g,%g,%g' % area
    else:
        rs = runs(cap, a.label, bbw, canvas)
        if not rs: stop('no run of text says %r in %s' % (a.label, os.path.join(cap, 'text.txt')))
        for t, kind, b in rs: print('run %r (%s) at %.0f,%.0f-%.0f,%.0f' % (t, kind, *b))
        if not 1 <= a.nth <= len(rs): stop('--nth %d: %d runs say it' % (a.nth, len(rs)))
        area = rs[a.nth - 1][2]; title = 'label %r' % rs[a.nth - 1][0]
    p = 0 if a.at or a.box else a.pad
    zone = (area[0] - p, area[1] - p, area[2] + p, area[3] + p)
    hit = [d for d in ds if d['box'][0] <= zone[2] and d['box'][2] >= zone[0] and d['box'][1] <= zone[3] and d['box'][3] >= zone[1]]
    # (the same quad drawn every frame of a capture: once, the last; then the nearest first)
    seen = {}
    for d in hit: seen[(d['tex'][0], tuple(round(v) for v in d['box']), tuple(round(v, 1) for v in d['uv']))] = d
    cx, cy = (area[0] + area[2]) / 2, (area[1] + area[3]) / 2
    def dist(d):
        b = d['box']; return max(b[0] - cx, 0, cx - b[2]) + max(b[1] - cy, 0, cy - b[3]) + 0.001 * (b[2] - b[0]) * (b[3] - b[1])
    hit = sorted(seen.values(), key=dist)
    targets = {d['rt'] for d in ds if d['rt']}
    def unseen(d):                                   # (nothing on screen, or a whole render target drawn on another)
        return not d['colour'] >> 24 or (d['tex'][1], d['tex'][2]) in targets
    hidden = sum(1 for d in hit if unseen(d))
    if not a.all: hit = [d for d in hit if not unseen(d)]
    hit = hit[:a.max]
    if not hit: print('nothing textured drawn there (%s)%s' % (title, ', but %d left out: --all' % hidden if hidden else '')); return
    hd = hd_dir()
    by = ref_names(os.path.join(main_root(), 'fonts', 'out', 'ref'))
    if os.path.isdir(os.path.join(root, 'fonts', 'out', 'ref')) and root != main_root():
        for k, v in ref_names(os.path.join(root, 'fonts', 'out', 'ref')).items(): by.setdefault(k, []).extend(v)
    man = manifest(hd)
    out = a.out or os.path.join(root, 'fonts', 'out', 'probe', os.path.basename(cap.rstrip('\\/')))
    os.makedirs(out, exist_ok=True)
    print('%s, %s: %d draw%s' % (os.path.basename(cap.rstrip('\\/')), title, len(hit), '' if len(hit) == 1 else 's')
          + (' (%d more left out: invisible, or a whole render target; --all lists them)' % hidden if hidden and not a.all else ''))
    tiles = []
    for i, d in enumerate(hit):
        tid, tw, th, fmt = d['tex']
        tp = os.path.join(cap, 'tex', tid + '.tex')
        name = name_of(tp, by) if os.path.exists(tp) else None
        b, uv = d['box'], d['uv']
        cell = tuple(int(round(v)) for v in uv)
        where = 'canvas' if d['rt'] and d['rt'][0] != bbw else 'screen'
        kind = textures.FOURCC.get(fmt) or {21: 'A8R8G8B8', 22: 'X8R8G8B8', 25: 'A1R5G5B5', 26: 'A4R4G4B4', 23: 'R5G6B5', 28: 'A8'}.get(fmt, 'format %d' % fmt)
        print('\n%d. %s %dx%d %s%s  (capture line %d, %s)' % (i + 1, tid, tw, th, kind, ' = ref ' + name if name else '', d['line'], where))
        print('   drawn at %.0f,%.0f-%.0f,%.0f (%.0fx%.0f px) from cell %d,%d,%d,%d (%dx%d texels), colour %08x'
              % (*b, b[2] - b[0], b[3] - b[1], *cell, cell[2] - cell[0], cell[3] - cell[1], d['colour']))
        pics = []
        if name and man is not None:
            pics = man.get(name, [])
            for mark, pic in pics: print('   HD: %s%s' % (mark + ': ' if mark else '', os.path.relpath(pic, root)))
            if not pics: print('   HD: none (xihdui leaves this texture as it is)')
        elif name: print('   HD: unknown (no fonts\\out\\hdui_textures.txt: build once)')
        elif not os.path.exists(tp): print('   (texture not saved in the capture)')
        else: print('   not one of the refs (a texture the build does not know)')
        for pid, piece, label, sc in checks_on(name, cell) if name else []:
            print('   piece %s (%s): check %s, score %s' % (pid, piece, label, sc if sc is not None else 'not recorded'))
        # (the cell, the game's and the HD picture's)
        row = []
        if os.path.exists(tp):
            rgba, _ = textures.load(tp)
            if rgba is not None: row.append(('game cell', crop_tex(rgba, uv, tw, th)))
        for mark, pic in pics[:2]:
            if os.path.exists(pic): row.append(('HD' + (' ' + mark if mark else ''), crop_tex(Image.open(pic).convert('RGBA'), uv, tw, th)))
        tiles.append(('%d. %s%s' % (i + 1, name or tid, ' %d,%d,%d,%d' % cell), row))
    # the spot replayed three ways
    shots = []
    if not a.no_replay:
        args, _ = regress.user_settings(os.path.join(newcase.game(), 'ashita', 'addons', 'xihdui', 'xihdui.cfg'))
        args += a.set
        dll = os.path.abspath(a.dll) if a.dll else newest_dll()
        use_replayer()
        m = 48
        box = (int(max(0, zone[0] - m)), int(max(0, zone[1] - m)), int(zone[2] + m), int(zone[3] + m))
        for tag, extra in (('game', ['active=0']), ('hdart 0', ['hdart=0']), ('xihdui', [])):
            bmp = os.path.join(os.path.abspath(out), 'replay_%s.bmp' % tag.replace(' ', ''))
            img = Image.fromarray(regress.replay(dll, os.path.join(cap, 'capture.txt'), args + extra, bmp, hd))
            c = img.crop((box[0], box[1], min(box[2], img.width), min(box[3], img.height)))
            dr = ImageDraw.Draw(c)
            for j, d in enumerate(hit[:9]):
                bb = d['box']; dr.rectangle((bb[0] - box[0], bb[1] - box[1], bb[2] - box[0], bb[3] - box[1]), outline=(255, 220, 0) if j == 0 else (0, 200, 255))
            s = max(1, min(4, 480 // max(c.width, c.height)))
            shots.append((tag, c.resize((c.width * s, c.height * s), Image.NEAREST)))
            for f in glob.glob(bmp[:-4] + '*'): os.remove(f)
    # one sheet: the replays across the top, then each draw's cells
    W = max([sum(t.width + 8 for _, t in shots)] + [sum(t.width + 8 for _, t in r) + 240 for _, r in tiles] + [400])
    H = (max([t.height for _, t in shots], default=0) + 24 if shots else 0) + sum(max([t.height for _, t in r], default=20) + 24 for _, r in tiles)
    sheet = Image.new('RGB', (W, H + 8), (24, 24, 24)); dr = ImageDraw.Draw(sheet)
    x = y = 4
    for tag, t in shots:
        dr.text((x, y), tag, fill=(255, 255, 0)); sheet.paste(t, (x, y + 16)); x += t.width + 8
    if shots: y += max(t.height for _, t in shots) + 24
    for label, r in tiles:
        dr.text((4, y + 2), label, fill=(255, 255, 255)); x = 240
        for tag, t in r:
            dr.text((x, y), tag, fill=(200, 200, 200)); sheet.paste(t.convert('RGB'), (x, y + 14)); x += t.width + 8
        y += max([t.height for _, t in r], default=20) + 24
    dst = os.path.join(out, 'probe.png'); sheet.save(dst)
    print('\nsheet:', os.path.abspath(dst))

if __name__ == '__main__':
    main()
