"""The replay regression gate: every case in tools\\regress_cases.json replayed through a build of the DLL
(dll\\replay_cap.exe), with the default settings and with the player's own (an xihdui.cfg), and each region compared
with the image approved for it. A region that changed stops the build (exit 3) before anything is installed; new
images are approved (--accept) only after they have been looked at. The captures and the approved images are game
content, so they live in fonts\\out\\regress (never committed); a case whose capture is missing is skipped, said so.

A region fails when more than 0.5% of its pixels differ by more than 24 levels (of 255) in any channel, or its mean
difference passes 1.5 levels. 'whole' (the whole screen) is compared at an eighth of the size. Each failure writes
the approved image, the new one and their difference (x4) side by side into fonts\\out\\regress\\report.

A case with "ximap" replays with ximap installed over xihdui, as the game loads them (--ximap: its DLL; the case is
skipped without one): the suite's interplay, what ximap hides or draws in the same chain, not xihdui alone.

Your own captures (no approved images needed: a contributor has none): every capture in a folder replayed with two
DLLs, or the same DLL with two builds' HD files, and the screens compared. Each that differs is written side by side
into fonts\\out\\regress\\own; the exit code is 3 (to be looked at, not a failure in itself).
  regress.py --dll <new.dll> --captures <folder> [--base <old.dll>] [--hd <folder of .bin files>] [--base-hd <folder>]

usage: regress.py --dll <xihdui-v.dll> [--cfg <xihdui.cfg>] [--ximap <ximap-v.dll>] [--accept] [--only <case>[,...]]"""
import argparse, glob, json, os, subprocess, sys, time
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
out = os.path.join(root, 'fonts', 'out')
reg = os.path.join(out, 'regress')
K = 3840 / 1010                                   # (menu canvas units to the 4K back buffer)
# the player's settings the replayer can take (xihdui.cfg key -> replay_cap's, and how the value is written)
CFG = {'spacing': 'spacing', 'dmgspacing': 'dmgspacing', 'menuspacing': 'menuspacing', 'labelspacing': 'labelspacing',
       'chatspacing': 'chatspacing', 'glyphs': 'glyphs', 'pills': 'pills', 'cursorstyle': 'cursorstyle',
       'helpscroll': 'helpscroll', 'netsize': 'netsize', 'nettext': 'nettext', 'netwindow': 'netwindow', 'nettitle': 'nettitle',
       'netfade': 'netfade', 'netdist': 'netdist', 'wordspace': 'wordspace', 'size': 'size', 'iconsize': 'iconsize', 'dmgsize': 'dmgsize',
       'shape': 'shape', 'netarrows': 'netarrows', 'winspeed': 'winspeed', 'namemode': 'namemode', 'top': 'top', 'stars': 'stars'}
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

def replay(dll, cap, settings, dst, hd=None):
    """the capture replayed: the last frame's picture (a capture of several frames saves each)"""
    hd = hd or out
    for f in glob.glob(dst[:-4] + '*.bmp'): os.remove(f)
    cmd = [os.path.join(root, 'dll', 'replay_cap.exe'), dll, os.path.join(hd, 'hdui_sheet.bin'), os.path.join(hd, 'hdui_glyphs.bin'),
           cap, dst, dst[:-4] + '.log', 'textures=' + os.path.join(hd, 'hdui_textures.bin'),
           'bigfont=' + os.path.join(hd, 'hdui_bigfont.bin')] + settings
    try:                                           # (a replay that hangs fails its case, never the whole build's wait)
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=os.path.join(root, 'dll'), timeout=120)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f'replay of {cap} did not finish in 120 s')
    shots = sorted(glob.glob(dst[:-4] + '*.bmp'))
    if r.returncode or not shots: raise RuntimeError(f'replay failed ({r.returncode}): {r.stdout[-400:]} {r.stderr[-400:]}')
    return np.asarray(Image.open(shots[-1]).convert('RGB'))

def region(img, box):
    if box is None:                                # (the whole screen, an eighth the size: broad changes, not detail)
        h, w = img.shape[0] // 8 * 8, img.shape[1] // 8 * 8
        return img[:h, :w].reshape(h // 8, 8, w // 8, 8, 3).mean((1, 3)).astype(np.uint8)
    x0, y0, x1, y1 = (int(round(v * K)) for v in box)
    return img[y0:y1, x0:x1]

def compare(a, b):
    if a.shape != b.shape: return 1.0, 255.0
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(-1)
    return float((d > 24).mean()), float(d.mean())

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
    for c in caps:
        name = os.path.basename(os.path.dirname(c))
        x = replay(base, os.path.abspath(c), [], os.path.join(dst, 'old.bmp'), base_hd)
        y = replay(a.dll, os.path.abspath(c), [], os.path.join(dst, 'new.bmp'), hd)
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
    ap.add_argument('--only'); ap.add_argument('--ximap')
    ap.add_argument('--captures'); ap.add_argument('--base'); ap.add_argument('--hd'); ap.add_argument('--base-hd')
    a = ap.parse_args()
    sys.path.insert(0, here)
    # every setting the addon has is replayed, or listed here as one that cannot be (a setting the gate could not
    # replay hid a bug: "Split run-together words"). A new setting stops the build until it is one or the other.
    import re
    keys = re.findall(r"key = '([a-z0-9]+)'", open(os.path.join(root, 'addon', 'hdui_core.lua'), encoding='utf-8').read())
    unmapped = [k for k in keys if k not in CFG and k not in HINTS and k not in NOT_REPLAYED]
    if unmapped:
        print(f'regress: settings the replayer is not given and not listed as unreplayable: {", ".join(unmapped)}. '
              f'Add each to tools\\regress.py CFG (and replay_cap.c), or to NOT_REPLAYED with the reason')
        return 5
    a.dll = os.path.abspath(a.dll)                # (the replayer runs from dll\)
    if a.captures: return own(a)
    cases = json.load(open(os.path.join(here, 'regress_cases.json')))['cases']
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
    fails, new, ran, missing, t0, jobs = [], [], 0, [], time.time(), []
    for c in cases:
        cap = os.path.join(reg, 'captures', c['capture'], 'capture.txt')
        if not os.path.exists(cap): missing.append(c['name']); continue
        extra = []
        if 'ximap' in c:                             # (ximap over xihdui: its DLL copied, as a loaded one stays in use)
            if not a.ximap or not os.path.exists(a.ximap): missing.append(c['name'] + ' (no ximap)'); continue
            xm = os.path.join(reg, 'run', 'ximap-suite.dll')
            if not os.path.exists(xm) or os.path.getmtime(xm) < os.path.getmtime(a.ximap):
                import shutil; shutil.copyfile(a.ximap, xm)
            extra = ['ximap=' + xm + (':' + c['ximap'] if c['ximap'] else '')]
        for vname, vargs in variants:
            if vname == 'user' and c.get('user') is False: continue
            tag = f"{c['name']}_{vname}"
            jobs.append((c, tag, cap, vargs + c.get('settings', []) + extra))
    # the replays, several at once (each its own process and files; they share nothing), then compared in order
    from concurrent.futures import ThreadPoolExecutor
    sys.path.insert(0, here)
    import lowprio
    lowprio.lower()                                # (the replays too: the game may be open)
    with ThreadPoolExecutor(max_workers=min(8, lowprio.jobs())) as pool:
        futs = [pool.submit(replay, a.dll, cap, args, os.path.join(reg, 'run', tag + '.bmp')) for c, tag, cap, args in jobs]
        for (c, tag, cap, args), fut in zip(jobs, futs):
            img = fut.result()
            ran += 1
            for rname, box in c['regions'].items():
                cur = region(img, box)
                ap_path = os.path.join(reg, 'approved', f'{tag}_{rname}.png')
                if a.accept: Image.fromarray(cur).save(ap_path); continue
                if not os.path.exists(ap_path):            # (never approved by itself: whatever DLL ran first would set
                    new.append(f'{tag}/{rname}')          # the standard, a bug included; it waits to be looked at)
                    Image.fromarray(cur).save(os.path.join(reg, 'report', f'{tag}_{rname}_new.png')); continue
                ok_img = np.asarray(Image.open(ap_path).convert('RGB'))
                frac, mean = compare(cur, ok_img)
                if frac > 0.005 or mean > 1.5:
                    fails.append((tag, rname, frac, mean, c.get('why', '')))
                    if cur.shape == ok_img.shape:
                        diff = np.clip(np.abs(cur.astype(np.int16) - ok_img.astype(np.int16)) * 4, 0, 255).astype(np.uint8)
                        Image.fromarray(np.concatenate([ok_img, cur, diff], 1)).save(os.path.join(reg, 'report', f'{tag}_{rname}.png'))
    print(f'regress: {ran} replays of {len(cases) - len(missing)} cases in {time.time() - t0:.0f} s' +
          (f'; skipped (no capture): {", ".join(missing)}' if missing else ''))
    if a.accept: print('  approved images recorded in', os.path.join(reg, 'approved')); return 0
    for n in new: print(f'  NEW  {n}: no approved image (this build\'s is in the report, *_new.png)')
    for tag, rname, frac, mean, why in fails:
        print(f'  CHANGED {tag}/{rname}: {frac * 100:.2f}% of pixels, mean {mean:.2f} ({why})')
    if new and not fails:
        print(f'regress: {len(new)} region(s) have no approved image: the build stops until they are looked at and '
              f'approved (regress.py --dll <dll> --cfg <cfg> --accept)')
        return 3
    if fails:
        print(f'regress: {len(fails)} region(s) changed' + (f' and {len(new)} new' if new else '') + ': the build stops. Look at fonts\\out\\regress\\report (approved | new | '
              f'difference); if the change is wanted and approved, run regress.py --dll <dll> --cfg <cfg> --accept')
        return 3
    # (a case that could not run is not a pass: the suite cases went unrun in every build for a day, unnoticed, when
    # the build stopped finding ximap; a run of chosen cases (--only) may leave the others out)
    if missing and not a.only:
        print(f'regress: no region changed, but {len(missing)} case(s) did not run ({", ".join(missing)}): the build '
              f'stops. Give it what they need (--ximap <ximap dll>, the capture in fonts\\out\\regress\\captures)')
        return 4
    for f in glob.glob(os.path.join(reg, 'run', '*.bmp')) + glob.glob(os.path.join(reg, 'run', '*.log')): os.remove(f)   # (about 6 GB)
    print('regress: no region changed')
    return 0

if __name__ == '__main__':
    sys.exit(main())
