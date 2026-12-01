"""One piece of art at a time: made again alone, scored against the game's, and shown beside it, in seconds.
  try.py --list                      every piece: its name here, its tier and its score
  try.py barcaps                     made again from its script (after editing it), with its score before and after
  try.py barcaps --with mine.png     your own picture in its place, for this try only (nothing is kept)
  try.py barcaps --capture <folder>  also the screen of a capture (/xh capture) with it, before and after
                                     (needs dll\\replay_cap.exe and a DLL: dll\\build.sh)
  try.py barcaps --install           also put it in the game's addon folder, and reload xihdui if the game is open
  try.py barcaps --watch             again each time its script or your picture is saved (with --install: there in the game)
Needs one whole build first (build.cmd, or fonts\\build_all.ps1), for the game's textures. Nothing here changes a recorded
score or an approved picture. How a piece is made and judged: docs\\ASSET_RULES.md."""
import argparse, glob, json, os, shutil, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, here)
import assetcheck, pieces
from asset_registry import PIECES, PASS

def defaults():
    """the work folder and the addon's: a release's (builder\\ in the addon's folder), else the repo's and local.ps1's"""
    if os.path.basename(root) == 'builder': return os.path.join(os.path.dirname(root), 'build'), os.path.dirname(root)
    import build
    game = build.find_game(None, None, os.path.join(root, 'fonts', 'out'))
    return os.path.join(root, 'fonts', 'out'), build.addon_folder(game) or os.path.join(game, 'ashita', 'addons', 'xihdui')

def label(c): return (c[3] if len(c) > 3 else c[0]) + ('@%d,%d,%d,%d' % c[1] if c[1] else '')

def score(work, c):
    ref, hd = os.path.join(work, 'ref', c[0] + '.tex'), os.path.join(work, 'ui', (c[3] if len(c) > 3 else c[0]) + '.png')
    if not (os.path.exists(ref) and os.path.exists(hd)): return None
    if c[2].startswith('place'):
        return dict(score=100 * assetcheck.place(ref, hd, c[1], int(c[2].split(':')[1]) if ':' in c[2] else 8)[0], detail='letters placed'), None, None, None
    r, g, o, amax = assetcheck.check(ref, hd, c[1])
    r['detail'] = 'shape %.1f%%, alpha %.1f, colour %.1f' % (r['shape'] * 100, r['alpha'], r['colour'])
    return r, g, o, amax

def on(bg, a):
    return (a[..., :3] * a[..., 3:] + np.array(bg, np.float32) * (1 - a[..., 3:])).clip(0, 1)

def sheet(work, c, before, path):
    """the game's, ours before and ours now at the game's size, the difference (x4); then ours at full size on three
    backgrounds (docs\\ASSET_RULES.md: never tuned for one)"""
    r, g, o, amax = score(work, c)
    if g is None: return None
    k = max(1, 360 // max(g.shape[:2]))
    def lv(x): return on((.25, .25, .25), np.dstack([x[..., :3] / np.maximum(x[..., 3:], 1e-6), (x[..., 3:] / amax).clip(0, 1)]))
    cols = [('game', lv(g))] + ([('ours before', lv(before[2]))] if before and before[2] is not None else []) + [('ours now', lv(o)),
            ('difference x4', (np.abs(lv(g) - lv(o)) * 4).clip(0, 1))]
    tiles = [(n, Image.fromarray((np.repeat(np.repeat(v, k, 0), k, 1) * 255).astype(np.uint8))) for n, v in cols]
    hd = Image.open(os.path.join(work, 'ui', (c[3] if len(c) > 3 else c[0]) + '.png')).convert('RGBA')
    from textures import load
    K = hd.width // load(os.path.join(work, 'ref', c[0] + '.tex'))[0].shape[1]
    if c[1]: hd = hd.crop(tuple(v * K for v in c[1]))
    a = np.asarray(hd, np.float32) / 255
    a = np.dstack([a[..., :3], (a[..., 3:] / amax).clip(0, 1)])
    for n, bg in (('full size, dark', (.08, .07, .2)), ('grey', (.5, .5, .5)), ('light', (.9, .9, .85))):
        t = Image.fromarray((on(bg, a) * 255).astype(np.uint8)); z = max(1, 240 // max(t.size))
        t = t.resize((t.width * z, t.height * z), Image.NEAREST); t.thumbnail((480, 480)); tiles.append((n, t))
    w, h = sum(t.width + 12 for _, t in tiles), max(t.height for _, t in tiles) + 22
    im = Image.new('RGB', (w, h), (30, 30, 30)); d = ImageDraw.Draw(im); x = 0
    for n, t in tiles: d.text((x + 2, 4), n, fill='white'); im.paste(t, (x, 22)); x += t.width + 12
    im.save(path)
    return path

def replay(work, cap, tex, dst):
    exe = os.path.join(root, 'dll', 'replay_cap.exe')
    dlls = sorted([d for d in glob.glob(os.path.join(root, 'dll', 'xihdui-*.dll')) if not d.endswith('-windower.dll')], key=os.path.getmtime)   # (the Ashita DLL: the replayer can't load Windower's)
    if not os.path.exists(exe) or not dlls: sys.exit('--capture needs dll\\replay_cap.exe and a DLL: run dll/build.sh (TECHNICAL.md)')
    if os.path.isdir(cap): cap = os.path.join(cap, 'capture.txt')
    if not os.path.exists(cap): sys.exit(f'no capture in {cap}')
    for f in glob.glob(dst[:-4] + '*.bmp'): os.remove(f)
    big = os.path.join(work, 'xh_bigfont.bin')
    subprocess.run([exe, dlls[-1], os.path.join(work, 'xh_sheet.bin'), os.path.join(work, 'xh_glyphs.bin'), os.path.abspath(cap), dst,
                    dst[:-4] + '.log', 'textures=' + tex] + (['bigfont=' + big] if os.path.exists(big) else []), cwd=os.path.join(root, 'dll'),
                   capture_output=True, timeout=180)
    shots = sorted(glob.glob(dst[:-4] + '*.bmp'))
    if not shots: sys.exit('the replay made no picture')
    return np.asarray(Image.open(shots[-1]).convert('RGB'))

def open_games(addon):
    """the process ids of the games with xihdui loaded (each says so in remote\\<pid>.txt; one closed since is passed over)"""
    import ctypes
    k, got = ctypes.windll.kernel32, []
    for p in glob.glob(os.path.join(addon, 'remote', '*.txt')):
        n = os.path.basename(p)[:-4]
        if not n.isdigit(): continue
        h = k.OpenProcess(0x1000, False, int(n))   # (PROCESS_QUERY_LIMITED_INFORMATION)
        if not h: continue
        code = ctypes.c_ulong()
        alive = k.GetExitCodeProcess(h, ctypes.byref(code)) and code.value == 259   # (STILL_ACTIVE)
        k.CloseHandle(h)
        if alive: got.append(int(n))
    return got

def reload_game(addon):
    """xihdui reloaded in every open game (the try is installed for all of them), by each one's own remote file; False
    when none read it"""
    read = False
    for pid in open_games(addon):
        f = os.path.join(addon, 'remote', '%d.in' % pid)
        if os.path.exists(f): continue
        with open(f, 'w') as o: print('reload', file=o)
        for _ in range(12):
            time.sleep(.25)
            if not os.path.exists(f): read = True; break
        else:
            try: os.remove(f)                      # (not left for a game started later)
            except FileNotFoundError: read = True
    return read

def watch(a):
    """the same try again whenever a script in ui, a picture in ui/art or yours is saved; Ctrl+C ends it"""
    def now():
        fs = glob.glob(os.path.join(root, 'ui', '*.py')) + glob.glob(os.path.join(root, 'ui', 'art', '**', '*.*'), recursive=True) + ([a.mine] if a.mine else [])
        return {f: os.path.getmtime(f) for f in fs if os.path.isfile(f)}
    cmd = [sys.executable, os.path.abspath(__file__)] + [x for x in sys.argv[1:] if x != '--watch']
    try:
        while True:
            was = now(); t = time.time()
            subprocess.run(cmd)
            print(f'  ({time.time() - t:.0f} s; waiting for the next save, Ctrl+C ends)', flush=True)
            if '--no-open' not in cmd: cmd.append('--no-open')     # (the pictures opened once; the next are written over them)
            while now() == was: time.sleep(.5)
            time.sleep(.3)                          # (a save still being written)
    except KeyboardInterrupt: return 0

def main():
    ap = argparse.ArgumentParser(description='One piece of art made again, scored and shown.')
    ap.add_argument('piece', nargs='?'); ap.add_argument('--list', action='store_true'); ap.add_argument('--with', dest='mine')
    ap.add_argument('--capture'); ap.add_argument('--install', action='store_true'); ap.add_argument('--no-open', action='store_true')
    ap.add_argument('--watch', action='store_true')
    ap.add_argument('--work'); ap.add_argument('--addon'); ap.add_argument('--game')
    a = ap.parse_args()
    if a.list or not a.piece:
        sj = os.path.join(here, 'asset_scores.json'); base = json.load(open(sj)) if os.path.exists(sj) else {}
        for p in sorted(PIECES, key=lambda p: ('SABCDF'.index(p['tier']), p['id'])):
            s = [base[label(c)] for c in p['check'] or [] if label(c) in base]
            print(f"{p['tier']}  {p['id']:15} {'%5.1f' % min(s) if s else '    -'}  {'' if pieces.places(p) else '(letters or not checked) '}{p['piece']}")
        return 0
    dw, da = (a.work, a.addon) if a.work and a.addon else defaults()
    work, addon = os.path.abspath(a.work or dw), os.path.abspath(a.addon or da)
    if a.watch: return watch(a)
    name, _, nth = a.piece.partition('.')
    p = next((p for p in PIECES if p['id'] == name), None)
    if not p:
        near = [q['id'] for q in PIECES if name.lower() in q['id'].lower() or name.lower() in q['piece'].lower()]
        sys.exit(f'no piece "{name}"' + (f'; did you mean: {", ".join(near)}' if near else '; try.py --list names them'))
    if not p['check']: sys.exit(f"{p['piece']}: {p['made']} ({p['sources']}); it has no picture of the game's to compare, so it can't be tried here")
    need = [c for c in p['check'] if score(work, c) is None]
    if len(need) == len(p['check']): sys.exit(f'nothing built yet in {work}: run build.cmd first (or the game\'s texture is not saved: /xh build says which)')
    if a.mine:
        if not os.path.exists(a.mine): sys.exit(f'{a.mine} not found')
        pl = pieces.places(p)
        if not pl: sys.exit(f"{p['piece']} is made of letters: it takes a font, not a picture (build.cmd --fonts ask)")
        if p.get('same') and nth: sys.exit(f"{name} is one picture in all its {len(pl)} places: try.py {name} --with it")
        if len(pl) > 1 and not nth and not p.get('same'): sys.exit(f"{name} has {len(pl)} pictures: say which, " + ', '.join(f'{name}.{i} ({t} {r or "whole"})' for i, (t, h, r) in enumerate(pl, 1)))
    hds = sorted({c[3] if len(c) > 3 else c[0] for c in p['check']})
    before = {label(c): score(work, c) for c in p['check']}
    tex, keep = os.path.join(work, 'xh_textures.bin'), os.path.join(work, 'try')
    os.makedirs(keep, exist_ok=True)
    saved = [(f, os.path.join(keep, os.path.basename(f) + '.before')) for f in [tex] + [os.path.join(work, 'ui', h + '.png') for h in hds + (['wordtool'] if 'icons256' in hds else [])] if os.path.exists(f)]
    for f, b in saved: shutil.copy2(f, b)
    env = dict(os.environ)
    if a.mine: env['XIHDUI_WITH'] = f'{a.piece}={os.path.abspath(a.mine)}'
    cmd = [sys.executable, '-I', os.path.join(here, 'build.py'), '--work', work, '--only', ','.join(hds), '--flags', os.path.join(addon, 'flags'),
           '--harvested', os.path.join(addon, 'ref')]
    cmd += ['--game', a.game] if a.game else ['--game', os.path.abspath(os.path.join(addon, '..', '..', '..'))] if os.path.isdir(os.path.join(addon, '..', '..', '..', 'SquareEnix')) else []
    r = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit('it could not be made')
        sj = os.path.join(here, 'asset_scores.json'); base = json.load(open(sj)) if os.path.exists(sj) else {}
        print(f"{p['piece']}: tier {p['tier']}, {p['made']}, from {p['sources']}")
        for c in p['check']:
            s = score(work, c)
            if s is None: print(f'  {label(c)}: not built here'); continue
            l, b, rec = label(c), before[label(c)], base.get(label(c))
            now, was = round(s[0]['score'], 1), round(b[0]['score'], 1) if b else None
            print(f"  {l}: {now:.1f}" + (f' (was {was:.1f})' if was is not None else '') + (f', recorded {rec:.1f}' if rec is not None else '') +
                  f", {'passes' if now >= PASS else 'under'} {PASS}; {s[0]['detail']}" +
                  ('   <- lower than recorded: the project\'s build would stop' if rec is not None and now < rec - 0.5 else ''))
            f = sheet(work, c, b, os.path.join(keep, l.replace('@', '_').replace(',', '-') + '.png'))
            if f:
                print('    ' + f)
                if not a.no_open and hasattr(os, 'startfile'): os.startfile(f)
        if a.capture:
            x = replay(work, a.capture, os.path.join(keep, 'xh_textures.bin.before'), os.path.join(keep, 'before.bmp'))
            y = replay(work, a.capture, tex, os.path.join(keep, 'now.bmp'))
            ys, xs = np.nonzero(np.abs(x.astype(int) - y.astype(int)).max(-1) > 8)
            if not len(xs): print('  the capture looks the same before and now (the piece is not on it, or nothing changed)')
            else:
                m = 60; bx = slice(max(0, ys.min() - m), ys.max() + m), slice(max(0, xs.min() - m), xs.max() + m)
                f = os.path.join(keep, name + '_screen.png'); gap = np.zeros((x[bx].shape[0], 12, 3), np.uint8)
                Image.fromarray(np.concatenate([x[bx], gap, y[bx]], 1)).save(f); print('  on the screen, before | now:', f)
                if not a.no_open and hasattr(os, 'startfile'): os.startfile(f)
        if a.install:
            shutil.copyfile(tex, os.path.join(addon, 'xh_textures.bin'))
            print('  installed' + (', and xihdui reloaded in the game' if reload_game(addon) else ': /addon reload xihdui') + " (build.cmd --force puts the project's own back)")
    finally:
        if a.mine:                                  # (a try with your picture leaves the build as it was)
            for f, b in saved: shutil.copy2(b, f)
            if r.returncode == 0: print(f'  (a try: nothing kept. To add it: ui\\art\\pieces\\{a.piece}.png; CONTRIBUTING.md)')
        for _, b in saved: os.remove(b)
        for f in glob.glob(os.path.join(keep, '*.bmp')): os.remove(f)
    return 0

if __name__ == '__main__':
    sys.exit(main())
