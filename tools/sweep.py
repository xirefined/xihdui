"""A tuning sheet: the DLL built with other values for one or more of its constants, a capture replayed with each, and
the same part of the screen from every replay side by side, labelled, so a value is picked by eye in one look.

  python tools/sweep.py <capture folder | stamp | latest> --vary NAME=a,b,c [--vary NAME2=x,y] (--box x0,y0,x1,y1 | --label TEXT)
                        [--zoom N] [--pad N] [--set key=value ...] [--game] [--out DIR] [--keep]

NAME is a constant of the DLL's source (dll\\*.c, dll\\hdui\\*.c): a "#define NAME value" or a "const <type> NAME = value;",
found once; or one of the look constants in dll\\hdui\\tune.c, which need no build (each replay is given tune=NAME:value).
Each value (or each combination, with several --vary; 24 at most) is compiled in a copy of the source
(WSL's i686-w64-mingw32-gcc, as dll\\build.sh does, all at once), replayed with the player's settings (xihdui.cfg in the
game's addon folder), and cut to the box (in the replayed picture's pixels, as tools\\newcase.py's --box; or around a run
of text, as tools\\probe.py's --label). The source as it is comes first ("as is"); --game adds the game's own drawing.
The sheet and the variants' DLLs are in fonts\\out\\sweep\\<capture>; --keep keeps the copies of the source."""
import argparse, concurrent.futures, glob, itertools, os, re, shutil, subprocess, sys
from PIL import Image, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
root = os.path.dirname(here)
import regress, newcase, probe

GCC = ('i686-w64-mingw32-gcc -O2 -Wall -msse2 -mfpmath=sse -shared -static-libgcc -s -Wl,--no-insert-timestamp '
       '-o {out} hdui.c canvas.c uiscale.c crashrec.c')
MOST = 24

def stop(s): sys.exit('sweep: ' + s)

def wsl_path(p):
    p = os.path.abspath(p)
    return '/mnt/%s%s' % (p[0].lower(), p[2:].replace('\\', '/'))

def sources(d):
    return sorted(glob.glob(os.path.join(d, '*.c')) + glob.glob(os.path.join(d, '*.h')) + glob.glob(os.path.join(d, 'hdui', '*.c'))
                  + glob.glob(os.path.join(d, 'hdui', '*.h')))

def finder(name):
    n = re.escape(name)
    return re.compile(r'(^[ \t]*#define[ \t]+%s[ \t]+)([^\s/]+|\([^)\n]*\))' % n + '|' +
                      r'(\bconst\b[^;=\n]*\b%s\s*=\s*)([^;]+)(?=;)' % n, re.M)

def where(name, files):
    """the one file and place a constant is defined; its value as it is"""
    got = []
    for f in files:
        s = open(f, encoding='utf-8', errors='replace').read()
        for m in finder(name).finditer(s): got.append((f, m))
    if not got: stop('no "#define %s" or "const ... %s =" in dll\\' % (name, name))
    if len(got) > 1: stop('%s is defined %d times (%s): give one of them another name' % (name, len(got), ', '.join(os.path.relpath(f, root) for f, _ in got)))
    f, m = got[0]
    return f, (m.group(2) or m.group(4)).strip()

def tunables(dlldir):
    """the look constants hdui_tune sets (dll\\hdui\\tune.c): name -> value as made"""
    p = os.path.join(dlldir, 'hdui', 'tune.c')
    if not os.path.exists(p): return {}
    return {m.group(1): m.group(2).strip() for m in re.finditer(r'^\s*X\((\w+),\s*([^,]+),', open(p, encoding='utf-8').read(), re.M)}

def variant(src, dst, values):
    """a copy of the DLL's source with these values"""
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=lambda d, fs: [x for x in fs if not (x.endswith(('.c', '.h')) or os.path.isdir(os.path.join(d, x)))
                                                       or x in ('dxvk',)])
    for name, v in values:
        for f in sources(dst):
            s = open(f, encoding='utf-8', errors='replace', newline='').read()
            t, k = finder(name).subn(lambda m: (m.group(1) + v) if m.group(1) else (m.group(3) + v), s)
            if k: open(f, 'w', encoding='utf-8', newline='').write(t)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('capture')
    ap.add_argument('--vary', action='append', required=True, metavar='NAME=a,b,c')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--box'); g.add_argument('--label')
    ap.add_argument('--nth', type=int, default=1); ap.add_argument('--pad', type=float, default=24)
    ap.add_argument('--zoom', type=int, default=0, help='each cut enlarged this many times (0: to about 360 pixels high)')
    ap.add_argument('--set', action='append', default=[]); ap.add_argument('--game', action='store_true')
    ap.add_argument('--out'); ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    cap = probe.capture_dir(a.capture)
    if a.box: box = tuple(int(float(v)) for v in a.box.split(','))
    else:
        ds, bbw = probe.draws(cap)
        canvas = next((d['rt'] for d in ds if d['rt'] and d['rt'][0] != bbw), None)
        rs = probe.runs(cap, a.label, bbw, canvas)
        if not rs: stop('no run of text says %r' % a.label)
        if not 1 <= a.nth <= len(rs): stop('--nth %d: %d runs say it' % (a.nth, len(rs)))
        b = rs[a.nth - 1][2]; box = (int(b[0] - a.pad), int(b[1] - a.pad), int(b[2] + a.pad), int(b[3] + a.pad))
    dlldir = os.path.join(root, 'dll')
    files = sources(dlldir)
    axes, tun = [], tunables(dlldir)
    for v in a.vary:
        if '=' not in v: stop('--vary NAME=a,b,c')
        name, vals = v.split('=', 1)
        name = name.strip()
        if name in tun: print('%s = %s now (dll\\hdui\\tune.c: no build, tune=)' % (name, tun[name]))
        else:
            f, now = where(name, files)
            print('%s = %s now (%s)' % (name, now, os.path.relpath(f, root)))
        axes.append((name, [x.strip() for x in vals.split(',') if x.strip()]))
    combos = list(itertools.product(*[[(n, x) for x in vs] for n, vs in axes]))
    if len(combos) > MOST: stop('%d combinations: %d at most' % (len(combos), MOST))
    out = os.path.abspath(a.out or os.path.join(root, 'fonts', 'out', 'sweep', os.path.basename(cap.rstrip('\\/'))))
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, 'v*.dll')) + glob.glob(os.path.join(out, 'v*.log')): os.remove(f)
    # the source as it is, then each combination's source (its look constants are the replayer's settings instead):
    # copies, compiled together in one WSL shell
    def src_of(combo): return tuple(c for c in combo if c[0] not in tun)
    jobs = [('as is', ())]
    for combo in combos:
        if src_of(combo) not in [j[1] for j in jobs]: jobs.append((' '.join('%s=%s' % c for c in src_of(combo)), src_of(combo)))
    script = ['set -u']
    for i, (tag, combo) in enumerate(jobs):
        src = os.path.join(out, 'src%d' % i)
        variant(dlldir, src, combo)
        dll = os.path.join(out, 'v%d.dll' % i)
        script.append('(cd %s && %s > %s 2>&1) &' % (wsl_path(src), GCC.format(out=wsl_path(dll)), wsl_path(dll[:-4] + '.log')))
    script.append('wait')
    sh = os.path.join(out, 'build.sh')
    open(sh, 'w', newline='\n').write('\n'.join(script) + '\n')
    print('compiling %d DLLs...' % len(jobs))
    subprocess.run(['wsl', 'bash', wsl_path(sh)], check=False)
    bad = [(tag, i) for i, (tag, _) in enumerate(jobs) if not os.path.exists(os.path.join(out, 'v%d.dll' % i))]
    for tag, i in bad:
        print('  %s did not compile:\n%s' % (tag, open(os.path.join(out, 'v%d.log' % i), errors='replace').read()[-1500:]))
    if bad: stop('%d did not compile' % len(bad))
    if not a.keep:
        for i in range(len(jobs)): shutil.rmtree(os.path.join(out, 'src%d' % i), ignore_errors=True)
        os.remove(sh)
    # each replayed, cut to the box
    args, _ = regress.user_settings(os.path.join(newcase.game(), 'ashita', 'addons', 'xihdui', 'xihdui.cfg'))
    args += a.set
    hd = probe.hd_dir()
    probe.use_replayer()
    capf = os.path.join(cap, 'capture.txt')
    built = {j[1]: os.path.join(out, 'v%d.dll' % i) for i, j in enumerate(jobs)}
    runs = [('as is', built[()], [])] + [(' '.join('%s=%s' % c for c in combo), built[src_of(combo)],
                                          ['tune=%s:%s' % c for c in combo if c[0] in tun]) for combo in combos]
    if a.game: runs.insert(0, ('game', runs[0][1], ['active=0']))
    def one(k):
        tag, dll, extra = runs[k]
        bmp = os.path.join(out, 'r%d.bmp' % k)
        img = Image.fromarray(regress.replay(dll, capf, args + extra, bmp, hd))
        for f in glob.glob(bmp[:-4] + '*'): os.remove(f)
        return img.crop((max(0, box[0]), max(0, box[1]), min(box[2], img.width), min(box[3], img.height)))
    print('replaying %d...' % len(runs))
    with concurrent.futures.ThreadPoolExecutor(4) as ex: cuts = list(ex.map(one, range(len(runs))))
    z = a.zoom or max(1, min(8, 360 // max(1, cuts[0].height)))
    cw, ch = cuts[0].width * z, cuts[0].height * z
    cols = max(1, min(len(cuts), 1800 // (cw + 8) or 1))
    rows = (len(cuts) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (cw + 8) + 8, rows * (ch + 26) + 8), (24, 24, 24))
    dr = ImageDraw.Draw(sheet)
    for k, c in enumerate(cuts):
        x, y = 8 + (k % cols) * (cw + 8), 8 + (k // cols) * (ch + 26)
        dr.text((x, y), runs[k][0], fill=(255, 255, 0) if runs[k][0] in ('as is', 'game') else (255, 255, 255))
        sheet.paste(c.resize((cw, ch), Image.NEAREST), (x, y + 16))
    dst = os.path.join(out, 'sweep.png'); sheet.save(dst)
    print('sheet: %s (%d cuts of %d,%d-%d,%d, x%d)' % (dst, len(cuts), *box, z))
    print('DLLs: %s\\v<n>.dll (v0 as is, then in the order shown)' % out)

if __name__ == '__main__':
    main()
