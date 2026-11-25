"""The replay regression gate: every case in tools\\regress_cases.json replayed through a build of the DLL
(dll\\replay_cap.exe), with the default settings and with the player's own (an xihdui.cfg), and each region compared
with the image approved for it. A region that changed stops the build (exit 3) before anything is installed; new
images are approved (--accept) only after they have been looked at. The captures and the approved images are game
content, so they live in fonts\\out\\regress (never committed); a case whose capture is missing is skipped, said so.

A region fails when more than 0.5% of its pixels differ by more than 24 levels (of 255) in any channel, or its mean
difference passes 1.5 levels. 'whole' (the whole screen) is compared at an eighth of the size. Each failure writes
the approved image, the new one and their difference (x4) side by side into fonts\\out\\regress\\report.

Every case is also replayed as other players have it (CELLS): with only the free fonts' HD files (fonts\\out\\free), and
on 1440p and 1080p screens. Each has its own approved images, and the text xihdui reads must be the same in all of them
(a glyph set missing, or HD off at a scale, shows there at once). (It was only ever the author's fonts at 4K: the software
keyboard was blocky without Mistral, and no menu was HD under a scale of 2.5, unseen for weeks.)

A case with "ximap" replays with ximap installed over xihdui, as the game loads them (--ximap: its DLL; the case is
skipped without one): the suite's interplay, what ximap hides or draws in the same chain, not xihdui alone.

Your own captures (no approved images needed: a contributor has none): every capture in a folder replayed with two
DLLs, or the same DLL with two builds' HD files, and the screens compared. Each that differs is written side by side
into fonts\\out\\regress\\own; the exit code is 3 (to be looked at, not a failure in itself).
  regress.py --dll <new.dll> --captures <folder> [--base <old.dll>] [--hd <folder of .bin files>] [--base-hd <folder>]

usage: regress.py --dll <xihdui-v.dll> [--cfg <xihdui.cfg>] [--ximap <ximap-v.dll>] [--accept] [--only <case>[,...]]"""
import argparse, glob, json, os, re, subprocess, sys, time
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
out = os.path.join(root, 'fonts', 'out')
reg = os.path.join(out, 'regress')
CELLS = {'free': (os.path.join(out, 'free'), 0), '1440': (None, 2560), '1080': (None, 1920)}     # name: the HD files, the screen's width
K = 3840 / 1010                                   # (menu canvas units to the 4K back buffer)
# the player's settings the replayer can take (xihdui.cfg key -> replay_cap's, and how the value is written)
CFG = {'spacing': 'spacing', 'dmgspacing': 'dmgspacing', 'menuspacing': 'menuspacing', 'labelspacing': 'labelspacing',
       'chatspacing': 'chatspacing', 'glyphs': 'glyphs', 'pills': 'pills', 'cursorstyle': 'cursorstyle',
       'helpscroll': 'helpscroll', 'netsize': 'netsize', 'nettext': 'nettext', 'netwindow': 'netwindow', 'nettitle': 'nettitle',
       'netfade': 'netfade', 'netdist': 'netdist', 'wordspace': 'wordspace', 'size': 'size', 'iconsize': 'iconsize', 'dmgsize': 'dmgsize',
       'shape': 'shape', 'netarrows': 'netarrows', 'winspeed': 'winspeed', 'namemode': 'namemode', 'top': 'top', 'stars': 'stars', 'banners': 'banners'}
HINTS = ('prompts', 'promptstyle', 'promptbutton', 'promptkey', 'viewhint')   # (passed together: prompt= and viewhint=)
# the settings a replay cannot take, and why (each case sets what it needs itself)
NOT_REPLAYED = {'active': 'xihdui on or off: the gate replays it on',
                'targetrow': "xirange's distance row: the cases that test it give their own text",
                'macronames': "needs the player's macro files"}

def user_settings(cfg):
    """the player's settings as replay arguments, and the ones the replayer cannot take (not covered)"""
    args, skipped, hint = [], [], {}
    for line in open(cfg, encoding='utf-8', errors='replace'):
        if '=' not in line: continue
        k, v = (x.strip() for x in line.split('=', 1))
        if k in CFG: args.append(f'{CFG[k]}={v}')
        elif k in HINTS: hint[k] = v
        elif k not in ('active', 'targetrow'): skipped.append(k)
    # the button hints, as the addon sends them (hdui_core.lua apply_prompt): in a replay no input has come, so "auto"
    # is the keyboard's; a controller's button by its place ("auto": as bound, taken as the bottom one)
    if hint:
        pad = hint.get('prompts', 'auto') == 'controller'
        place = -1 if not pad else {'bottom': 0, 'right': 1, 'left': 2, 'top': 3}.get(hint.get('promptbutton', 'auto'), 0)
        style = {'xbox': 0, 'playstation': 1, 'switch': 2}.get(hint.get('promptstyle', 'xbox'), 0)
        args.append(f'prompt={place},{style},{0 if hint.get("promptkey") == "plain" else 1}')
        args.append(f'viewhint={0 if hint.get("viewhint") == "off" else 1},{1 if pad else 0}')
    return args, skipped

def command(dll, cap, settings, dst, hd=None):
    hd = hd or out
    return [os.path.join(root, 'dll', 'replay_cap.exe'), dll, os.path.join(hd, 'hdui_sheet.bin'), os.path.join(hd, 'hdui_glyphs.bin'),
            cap, dst, dst[:-4] + '.log', 'textures=' + os.path.join(hd, 'hdui_textures.bin'),
            'bigfont=' + os.path.join(hd, 'hdui_bigfont.bin')] + settings

def replay(dll, cap, settings, dst, hd=None, read=True):
    """the capture replayed: the last frame's picture (a capture of several frames saves each)"""
    hd = hd or out
    for f in glob.glob(dst[:-4] + '*.bmp'): os.remove(f)
    cmd = command(dll, cap, settings, dst, hd)
    try:                                           # (a replay that hangs fails its case, never the whole build's wait)
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=os.path.join(root, 'dll'), timeout=120)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f'replay of {cap} did not finish in 120 s')
    shots = sorted(glob.glob(dst[:-4] + '*.bmp'))
    if r.returncode or not shots: raise RuntimeError(f'replay failed ({r.returncode}): {r.stdout[-400:]} {r.stderr[-400:]}')
    if read: return np.asarray(Image.open(shots[-1]).convert('RGB'))

def bmp(path):
    """a replay's picture (24 bits, its rows from the bottom), only the parts asked for read"""
    with open(path, 'rb') as f: hdr = f.read(54)
    w, h = int.from_bytes(hdr[18:22], 'little'), int.from_bytes(hdr[22:26], 'little')
    assert hdr[:2] == b'BM' and hdr[28] == 24 and w % 4 == 0, path
    return np.fromfile(path, np.uint8, offset=54).reshape(h, w, 3)[::-1, :, ::-1]

class Replays:
    """replays for the gate, remembered by everything they are made from: the DLL, the replayer, the HD files, the capture, the
    settings and the regions. In the repository's own .git (xihdui-made), so any working copy's serve the others"""
    LIMIT = 1 << 30
    def __init__(s, dll):
        sys.path.insert(0, here)
        import native
        s.dll, s.dir, s.memo, s.digest = dll, native.cache_dir('replays'), {}, native.digest
        s.base = s.digest(dll, os.path.join(root, 'dll', 'replay_cap.exe'), os.path.join(here, 'regress.py'))
    def of(s, p):
        if p not in s.memo: s.memo[p] = s.digest(p) if os.path.exists(p) else '-'
        return s.memo[p]
    def key(s, j):
        c, tag, cap, args, hd, sc = j
        if cap not in s.memo:                      # (a capture's textures: by name, size and time; they are never edited)
            t = os.path.join(os.path.dirname(cap), 'tex')
            s.memo[cap] = s.digest(cap, text=repr(sorted((e.name, e.stat().st_size, e.stat().st_mtime_ns) for e in os.scandir(t)) if os.path.isdir(t) else ''))
        files = [os.path.join(hd or out, 'hdui_%s.bin' % n) for n in ('sheet', 'glyphs', 'textures', 'bigfont')]
        named = []                                 # (a setting that names a file: that file, wherever the copy is)
        for x in args:
            k, _, v = x.partition('='); p = v.split(':replace')[0].split(':zoning')[0]
            q = p if os.path.isabs(p) else os.path.join(root, 'dll', p)
            named.append(k + '=' + (s.of(q) + v[len(p):] if v and os.path.isfile(q) else v))
        return s.digest(text='|'.join([s.base, s.memo[cap]] + [s.of(f) for f in files] + named + [json.dumps(c['regions'], sort_keys=True), str(sc)]))
    def find(s, j):
        if not s.dir: return None
        p = os.path.join(s.dir, s.key(j) + '.npz')
        try:
            with np.load(p) as z: got = dict(pics={k[2:]: z[k] for k in z.files if k.startswith('p_')}, words=set(json.loads(str(z['words']))))
            os.utime(p); return got
        except (OSError, ValueError, KeyError, EOFError): return None
    def result(s, j, shot):
        c, tag, cap, args, hd, sc = j
        img = bmp(shot); black = not img.any()            # (nothing drawn at all: a graphics fault, never remembered)
        got = dict(pics={r: region(img, b, sc).copy() for r, b in c['regions'].items()}, words=read_text(os.path.join(reg, 'run', tag + '.txt')))
        for f in glob.glob(os.path.join(reg, 'run', tag + '*.bmp')) + [os.path.join(reg, 'run', tag + '.log')]:
            if os.path.exists(f) and re.fullmatch(re.escape(tag) + r'(_\d+)?\.(bmp|log)', os.path.basename(f)): os.remove(f)
        got['black'] = black
        if s.dir and not black:
            t = os.path.join(s.dir, f'{os.getpid()}-{tag}.part.npz')
            np.savez_compressed(t, words=json.dumps(sorted(got['words'])), **{'p_' + k: v for k, v in got['pics'].items()})
            os.replace(t, os.path.join(s.dir, s.key(j) + '.npz'))
        return got
    def together(s, js):
        """{tag: its pictures and words}; one a batch did not get to (or that failed in it) is replayed by itself"""
        got = {}
        shots = lambda tag: sorted(f for f in glob.glob(os.path.join(reg, 'run', tag + '*.bmp')) if re.fullmatch(re.escape(tag) + r'(_\d+)?\.bmp', os.path.basename(f)))
        for j in js:
            for f in shots(j[1]) + [os.path.join(reg, 'run', j[1] + '.txt')]:
                if os.path.exists(f): os.remove(f)
        if len(js) > 1:
            lst = os.path.join(reg, 'run', f'batch-{js[0][1]}.lst')
            with open(lst, 'w', encoding='utf-8', newline='\n') as f:
                for j in js: f.write('\t'.join(command(s.dll, j[2], j[3] + ['last=1', 'text=' + os.path.join(reg, 'run', j[1] + '.txt')], os.path.join(reg, 'run', j[1] + '.bmp'), j[4])[1:]) + '\n')
            try: r = subprocess.run([os.path.join(root, 'dll', 'replay_cap.exe'), 'batch', lst], capture_output=True, text=True, errors='replace', cwd=os.path.join(root, 'dll'), timeout=60 + 30 * len(js)).stdout
            except subprocess.TimeoutExpired: r = ''
            os.remove(lst)
            for n in re.findall(r'^done (\d+) 0$', r, re.M):
                j = js[int(n)]; sh = shots(j[1])
                if sh:
                    r1 = s.result(j, sh[-1])
                    if not r1['black']: got[j[1]] = r1
        for j in js:
            if j[1] in got: continue
            replay(s.dll, j[2], j[3] + ['last=1', 'text=' + os.path.join(reg, 'run', j[1] + '.txt')], os.path.join(reg, 'run', j[1] + '.bmp'), j[4], read=False)
            got[j[1]] = s.result(j, shots(j[1])[-1])
        return got
    def trim(s):
        if not s.dir: return
        es = sorted(((e.stat().st_mtime, e.stat().st_size, e.path) for e in os.scandir(s.dir)), reverse=True); n = 0
        for _, sz, p in es:
            n += sz
            if n > s.LIMIT:
                try: os.remove(p)
                except OSError: pass

def region(img, box, scale=1):
    if box is None:                                # (the whole screen, an eighth the size: broad changes, not detail)
        h, w = img.shape[0] // 8 * 8, img.shape[1] // 8 * 8
        a = sum(img[i:h:8, :w].astype(np.uint16) for i in range(8))       # (an 8x8 mean, the fast way)
        return (sum(a[:, i::8].astype(np.uint32) for i in range(8)) // 64).astype(np.uint8)
    x0, y0, x1, y1 = (int(round(v * K * scale)) for v in box)
    return img[y0:y1, x0:x1]

def compare(a, b):
    if a.shape != b.shape: return 1.0, 255.0
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(-1)
    return float((d > 24).mean()), float(d.mean())

def read_text(p):
    """the words a replay's text.txt says xihdui read, each with whether it was whole"""
    if not os.path.exists(p): return set()
    return {m.group(1) + '|' + m.group(2) for m in re.finditer(r'set\s+(-?\d+)\s+(".*")', open(p, encoding='utf-8', errors='replace').read())}

def own(a):
    """a contributor's captures: each replayed the old way and the new, and the difference shown"""
    import lowprio
    lowprio.lower()
    caps = sorted(glob.glob(os.path.join(a.captures, '**', 'capture.txt'), recursive=True))
    if not caps: print(f'regress: no capture.txt under {a.captures} (make some in game: /xh capture)'); return 4
    if not a.base and not a.base_hd: print('regress: compare with what? --base <old.dll>, or --base-hd <folder of the old HD files>'); return 5
    dst = os.path.join(out, 'regress', 'own'); os.makedirs(dst, exist_ok=True)
    base = os.path.abspath(a.base) if a.base else a.dll
    hd, base_hd = (os.path.abspath(x) if x else out for x in (a.hd, a.base_hd))
    changed = 0
    import concurrent.futures
    names = [os.path.basename(os.path.dirname(c)) for c in caps]
    def both(i):
        c, st = caps[i], ['last=1']
        j = os.path.join(os.path.dirname(c), 'case.json')      # (a shared one, tools/sharecap.py: the settings it is for)
        if os.path.exists(j): st += [s for s in json.load(open(j, encoding='utf-8'))['settings'] if '/' not in s and os.sep not in s]
        return [replay(l, os.path.abspath(c), st, os.path.join(dst, f'{n}{i}-.bmp'), h) for l, h, n in ((base, base_hd, 'old'), (a.dll, hd, 'new'))]
    with concurrent.futures.ThreadPoolExecutor(4) as ex: got = ex.map(both, range(len(caps)))
    for name, (x, y) in zip(names, got):
        d = np.abs(x.astype(np.int16) - y.astype(np.int16)).max(-1) if x.shape == y.shape else np.full(y.shape[:2], 255)
        n = int((d > 8).sum())
        if not n: print(f'  same     {name}'); continue
        changed += 1
        ys, xs = np.nonzero(d > 8); m = 40
        b = slice(max(0, ys.min() - m), ys.max() + m), slice(max(0, xs.min() - m), xs.max() + m)
        f = os.path.join(dst, name + '.png')
        if x.shape == y.shape: Image.fromarray(np.concatenate([x[b], y[b], np.repeat((d[b] * 4).clip(0, 255)[..., None], 3, -1).astype(np.uint8)], 1)).save(f)
        print(f'  CHANGED  {name}: {n} pixels, at {xs.min()},{ys.min()} to {xs.max()},{ys.max()} (old | new | difference: {f})')
    for f in glob.glob(os.path.join(dst, '*.bmp')) + glob.glob(os.path.join(dst, '*.log')): os.remove(f)
    print(f'regress: {len(caps)} capture(s), {changed} changed' + (': look at each. The Help line and the network arrows move with the clock' if changed else ''))
    return 3 if changed else 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dll', required=True); ap.add_argument('--cfg'); ap.add_argument('--accept', action='store_true')
    ap.add_argument('--accept-new', action='store_true', help='record the images of regions that have none yet; every other is still checked')
    ap.add_argument('--only'); ap.add_argument('--ximap')
    ap.add_argument('--cells', default=','.join(CELLS), help='free,1440,1080 or none')
    ap.add_argument('--captures'); ap.add_argument('--base'); ap.add_argument('--hd'); ap.add_argument('--base-hd')
    a = ap.parse_args()
    sys.path.insert(0, here)
    # every setting the addon has is replayed, or listed here as one that cannot be (a setting the gate could not
    # replay hid a bug: "Split run-together words"). A new setting stops the build until it is one or the other.
    keys = re.findall(r"key = '([a-z0-9]+)'", open(os.path.join(root, 'addon', 'hdui_core.lua'), encoding='utf-8').read())
    unmapped = [k for k in keys if k not in CFG and k not in HINTS and k not in NOT_REPLAYED]
    if unmapped:
        print(f'regress: settings the replayer is not given and not listed as unreplayable: {", ".join(unmapped)}. '
              f'Add each to tools\\regress.py CFG (and replay_cap.c), or to NOT_REPLAYED with the reason')
        return 5
    a.dll = os.path.abspath(a.dll)                # (the replayer runs from dll\)
    if a.captures: return own(a)
    cells = [x for x in a.cells.split(',') if x and x != 'none']
    if 'free' in cells and not os.path.exists(os.path.join(out, 'free', 'hdui_textures.bin')):
        print('regress: no free-font HD files in fonts\\out\\free (fonts\\build_all.ps1 makes them)'); return 4
    cases = json.load(open(os.path.join(here, 'regress_cases.json'), encoding='utf-8'))['cases']
    if a.only: cases = [c for c in cases if c['name'] in a.only.split(',')]
    variants = [('default', [])]
    # the player's settings as they were when the images were approved (the live file changes as they play): taken
    # again on --accept; told of when the live ones differ
    snap = os.path.join(reg, 'user.cfg')
    if a.cfg and os.path.exists(a.cfg):
        live = open(a.cfg, encoding='utf-8', errors='replace').read()
        # (taken again only by a whole --accept: one limited to some cases would leave the others' images approved
        # under settings no longer the snapshot)
        if (a.accept and not a.only) or not os.path.exists(snap): open(snap, 'w', encoding='utf-8').write(live)
        elif open(snap, encoding='utf-8', errors='replace').read() != live:
            print('regress: your settings changed since the images were approved; checked with those (regress\\user.cfg)')
    if os.path.exists(snap):
        uargs, skipped = user_settings(snap)
        variants.append(('user', uargs))
        if skipped: print('regress: your settings the replayer cannot take (not covered):', ', '.join(skipped))
    os.makedirs(os.path.join(reg, 'run'), exist_ok=True); os.makedirs(os.path.join(reg, 'approved'), exist_ok=True)
    os.makedirs(os.path.join(reg, 'report'), exist_ok=True)
    fails, new, ran, missing, t0, jobs, told = [], [], 0, [], time.time(), [], []      # (told: for tools\review.py)
    for c in cases:
        cap = os.path.join(reg, 'captures', c['capture'], 'capture.txt')
        if not os.path.exists(cap): missing.append(c['name']); continue
        extra = []
        if 'ximap' in c:                             # (ximap over xihdui: its DLL copied, as a loaded one stays in use)
            if not a.ximap or not os.path.exists(a.ximap): missing.append(c['name'] + ' (no ximap)'); continue
            xm = os.path.join(reg, 'run', 'ximap-suite.dll')
            import filecmp, shutil
            if not os.path.exists(xm) or not filecmp.cmp(xm, a.ximap, False): shutil.copyfile(a.ximap, xm)
            extra = ['ximap=' + xm + (':' + c['ximap'] if c['ximap'] else '')]
        for vname, vargs in variants:
            if vname == 'user' and c.get('user') is False: continue
            tag = f"{c['name']}_{vname}"
            jobs.append((c, tag, cap, vargs + c.get('settings', []) + extra, None, 1))
        wide = int((re.search(r'back buffer (\d+)', open(cap, encoding='utf-8', errors='replace').readline()) or [0, 3840])[1])
        for cell in cells:
            hd, screen = CELLS[cell]
            if screen and screen >= wide: continue       # (captured on a screen no larger: nothing to learn)
            if c.get('cells') is not None and cell not in c['cells']: continue
            sets = c.get('settings', [])
            if hd: sets = [x.replace('out/hdui_', 'out/free/hdui_') for x in sets]
            jobs.append((c, f"{c['name']}_{cell}", cap, sets + extra + ([f'screen={screen}'] if screen else []), hd, screen / wide if screen else 1))
    texts, took, twice = {}, [], {}
    # the replays, several at once, many to a process (starting one costs more than a replay), each with a fresh DLL and device;
    # none done before: a replay's pictures and words are kept by what it is made from
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, here)
    import lowprio
    lowprio.lower()                                # (the replays too: the game may be open)
    made = Replays(a.dll)
    before = {j[1]: made.find(j) for j in jobs}
    todo = [j for j in jobs if before[j[1]] is None]
    size = lambda j: os.path.getsize(j[2])          # (the longest first, and each batch with its share of them)
    todo.sort(key=size, reverse=True)
    alone = [j for j in todo if any(x.startswith(('ximap=', 'targetrow=', 'macros=', 'help=')) for x in j[3])]      # (what they set up outlives a replay)
    rest = [j for j in todo if j not in alone]
    workers = min(8, lowprio.jobs()); per = max(1, min(10, -(-len(rest) // workers)))
    chunks = [rest[k::max(1, -(-len(rest) // per))] for k in range(max(1, -(-len(rest) // per)))] if rest else []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {}
        for ch in chunks:
            f = pool.submit(made.together, ch)
            for j in ch: futs[j[1]] = f
        for j in alone: futs[j[1]] = pool.submit(made.together, [j])
        for c, tag, cap, args, hd, sc in jobs:
            got = before[tag] or futs[tag].result()[tag]
            ran += 1
            if not tag.endswith('_user'): texts.setdefault(c['name'], {})[tag[len(c['name']) + 1:]] = got['words']
            for rname, box in c['regions'].items():
                cur = got['pics'][rname]; seen = os.path.join(reg, 'approved', f'{tag}_{rname}.png')
                # (a region that changed is replayed once more, by itself and not from what is remembered, before it is said to)
                if tag not in twice and not a.accept and os.path.exists(seen):
                    q = compare(cur, np.asarray(Image.open(seen).convert('RGB')))
                    if q[0] > 0.005 or q[1] > 1.5:
                        twice[tag] = made.together([next(j for j in jobs if j[1] == tag)])[tag]
                        if compare(twice[tag]['pics'][rname], cur) != (0.0, 0.0): print(f'  {tag}/{rname}: replayed again, not the same as the first time (a graphics fault?): the second is used')
                        got = twice[tag]; cur = got['pics'][rname]
                        if not tag.endswith('_user'): texts[c['name']][tag[len(c['name']) + 1:]] = got['words']
                ap_path = os.path.join(reg, 'approved', f'{tag}_{rname}.png')
                if a.accept: Image.fromarray(cur).save(ap_path); continue
                if not os.path.exists(ap_path) and a.accept_new: Image.fromarray(cur).save(ap_path); took.append(ap_path); continue
                if not os.path.exists(ap_path):            # (never approved by itself: whatever DLL ran first would set
                    new.append(f'{tag}/{rname}')          # the standard, a bug included; it waits to be looked at)
                    Image.fromarray(cur).save(os.path.join(reg, 'report', f'{tag}_{rname}_new.png'))
                    told.append(dict(kind='new', case=c['name'], tag=tag, region=rname, frac=0, mean=0, why=c.get('why', ''))); continue
                ok_img = np.asarray(Image.open(ap_path).convert('RGB'))
                frac, mean = compare(cur, ok_img)
                if frac > 0.005 or mean > 1.5:
                    fails.append((tag, rname, frac, mean, c.get('why', '')))
                    told.append(dict(kind='changed', case=c['name'], tag=tag, region=rname, frac=frac, mean=mean, why=c.get('why', '')))
                    Image.fromarray(cur).save(os.path.join(reg, 'report', f'{tag}_{rname}_new.png'))
                    dp = os.path.join(reg, 'report', f'{tag}_{rname}_diff.png')
                    if os.path.exists(dp): os.remove(dp)
                    if cur.shape == ok_img.shape:
                        diff = np.clip(np.abs(cur.astype(np.int16) - ok_img.astype(np.int16)) * 4, 0, 255).astype(np.uint8)
                        Image.fromarray(diff).save(dp)
                        Image.fromarray(np.concatenate([ok_img, cur, diff], 1)).save(os.path.join(reg, 'report', f'{tag}_{rname}.png'))
    made.trim()
    print(f'regress: {ran} replays ({ran - len(todo)} done before) of {len(cases) - len(missing)} cases in {time.time() - t0:.0f} s' +
          (f'; skipped (no capture): {", ".join(missing)}' if missing else ''))
    # the text read in each cell against the author's: the same words, wherever they are
    case = {c['name']: c for c in cases}
    for name, cs in texts.items():
        for cell, t in cs.items():
            if cell == 'default' or 'default' not in cs or t == cs['default'] or cell in case[name].get('differs', {}): continue
            lost, more = sorted(cs['default'] - t), sorted(t - cs['default'])
            fails.append((f'{name}_{cell}', 'text', 0, 0, 'the text read differs: ' + '; '.join(
                ([f'not read here: {lost[:3]}'] if lost else []) + ([f'only here: {more[:3]}'] if more else []))))
    told += [dict(kind='text', case=t.rsplit('_', 1)[0], tag=t, region='text', frac=0, mean=0, why=why) for t, r, _, _, why in fails if r == 'text']
    json.dump(told, open(os.path.join(reg, 'report', 'changes.json'), 'w', encoding='utf-8'), indent=1)
    if took: print(f'  {len(took)} region(s) that had no image: recorded')
    if a.accept: print('  approved images recorded in', os.path.join(reg, 'approved')); return 0
    for n in new: print(f'  NEW  {n}: no approved image (this build\'s is in the report, *_new.png)')
    for tag, rname, frac, mean, why in fails:
        print(f'  TEXT    {tag}: {why}' if rname == 'text' else f'  CHANGED {tag}/{rname}: {frac * 100:.2f}% of pixels, mean {mean:.2f} ({why})')
    if new and not fails:
        print(f'regress: {len(new)} region(s) have no approved image: the build stops until they are looked at and '
              f'approved (python tools\\review.py)')
        return 3
    if fails:
        print(f'regress: {len(fails)} region(s) changed' + (f' and {len(new)} new' if new else '') + ': the build stops. Look at fonts\\out\\regress\\report (approved | new | '
              f'difference); if the change is wanted, it is approved on one page: python tools\\review.py')
        return 3
    # (a case that could not run is not a pass: the suite cases went unrun in every build for a day, unnoticed, when
    # the build stopped finding ximap; a run of chosen cases (--only) may leave the others out)
    if missing and not a.only:
        print(f'regress: no region changed, but {len(missing)} case(s) did not run ({", ".join(missing)}): the build '
              f'stops. Give it what they need (--ximap <ximap dll>, the capture in fonts\\out\\regress\\captures)')
        return 4
    for f in glob.glob(os.path.join(reg, 'run', '*.bmp')) + glob.glob(os.path.join(reg, 'run', '*.log')) + glob.glob(os.path.join(reg, 'run', '*.txt')): os.remove(f)   # (several GB)
    print('regress: no region changed')
    return 0

if __name__ == '__main__':
    sys.exit(main())
