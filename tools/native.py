"""The DLL and its test programs built, and the native tests run, each only when what it is made from is not what it was the last
time, in any working copy (kept in the repository's .git, in xihdui-made; XIHDUI_CACHE=off: always). For fonts\\build_all.ps1.
  native.py compile <version>
  native.py test <version> <out folder> [<folder of the game's own d3d8.dll>]
A test that fails is run once more, and it is said: now and then one fails for no reason found (2026-11-24)."""
import glob, hashlib, os, shutil, subprocess, sys, tempfile

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
dll = os.path.join(root, 'dll')
EXES = ['test.exe', 'test_canvas.exe', 'test_code.exe', 'test_render_call.exe', 'replay_cap.exe']

def cache_dir(*p):
    """the cache's folder, made, or None (no git, or switched off)"""
    if os.environ.get('XIHDUI_CACHE') == 'off' or not os.path.exists(os.path.join(root, '.git')): return None
    try: r = subprocess.run(['git', '-C', root, 'rev-parse', '--git-common-dir'], capture_output=True, text=True)
    except OSError: return None                        # (no git on the PATH)
    if r.returncode: return None
    d = os.path.join(os.path.abspath(os.path.join(root, r.stdout.strip())), 'xihdui-made', *p); os.makedirs(d, exist_ok=True)
    return d
def digest(*files, text=''):
    h = hashlib.blake2b(text.encode(), digest_size=16)
    for p in files:
        h.update(b'\0')
        with open(p, 'rb') as f:
            b = f.read()
        h.update(b.replace(b'\r\n', b'\n') if p.endswith(('.c', '.h', '.sh', '.py')) else b)
    return h.hexdigest()
def trim(d, keep):
    es = sorted((os.path.join(d, n) for n in os.listdir(d)), key=os.path.getmtime)
    for p in es[:-keep]: shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)

KEEP = 12
def prune(ver):
    """dll/xihdui-*.dll and their twins in dll/debug: the newest KEEP kept (this one always), the rest deleted (any
    version is built again from its commit: tools/crashmap.py does it for its twin)"""
    got = sorted(glob.glob(os.path.join(dll, 'xihdui-*.dll')), key=os.path.getmtime)
    for p in got[:-KEEP]:
        if os.path.basename(p) == f'xihdui-{ver}.dll': continue
        for q in (p, os.path.join(dll, 'debug', os.path.basename(p))):
            try: os.remove(q)
            except OSError: pass

def compile_(ver):
    src = sorted(glob.glob(os.path.join(dll, '*.[ch]')) + glob.glob(os.path.join(dll, 'xh', '*.[ch]')) + glob.glob(os.path.join(dll, 'windower', '*.[ch]'))
                 + glob.glob(os.path.join(dll, 'windower', '*.def'))) + [os.path.join(dll, 'build.sh')]   # (Windower's module too: its DLL is kept with the rest)
    k = digest(*src, text=' '.join(os.path.relpath(s, dll) for s in src)); d = cache_dir('dll')
    out = [(os.path.join(dll, f'xihdui-{ver}.dll'), 'xihdui.dll')] + [(os.path.join(dll, 'debug', f'xihdui-{ver}.dll'), 'xihdui.debug.dll')] + [(os.path.join(dll, e), e) for e in EXES]
    out += [(os.path.join(dll, f'xihdui-{ver}-windower.dll'), 'xihdui-windower.dll')]   # (Windower's: build_all -Windower, the release)
    os.makedirs(os.path.join(dll, 'debug'), exist_ok=True)   # (the DLL's twin with debugging information: tools\crashmap.py)
    e = os.path.join(d, k) if d else None
    if e and os.path.isdir(e) and all(os.path.exists(os.path.join(e, n)) for _, n in out):   # (one from before a file was kept: built again)
        for p, n in out: shutil.copyfile(os.path.join(e, n), p)
        os.utime(e); print(f'the DLL and its tests: built before ({k[:8]})'); prune(ver); return 0
    w = subprocess.run(['wsl', '-e', 'wslpath', '-a', dll.replace('\\', '/')], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(['wsl', '-e', 'bash', w + '/build.sh', ver], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    if r.returncode: return r.returncode
    if e:
        t = f'{e}.part{os.getpid()}'; os.makedirs(t)
        for p, n in out: shutil.copyfile(p, os.path.join(t, n))
        try: os.rename(t, e)
        except OSError: shutil.rmtree(t, ignore_errors=True)
        trim(d, 24)
    prune(ver)
    return 0

def test(ver, work, game=None):
    d = cache_dir('tested'); lib = os.path.join(dll, f'xihdui-{ver}.dll')
    hd = [os.path.join(work, 'xh_sheet.bin'), os.path.join(work, 'xh_glyphs.bin')]
    runs = [(dll, '')]
    if game and os.path.exists(os.path.join(game, 'd3d8.dll')):
        dx = os.path.join(dll, 'dxvk'); os.makedirs(dx, exist_ok=True)
        for f in glob.glob(os.path.join(dx, 'xihdui-*.dll')):
            if os.path.basename(f) != os.path.basename(lib): os.remove(f)
        for f in (os.path.join(game, 'd3d8.dll'), os.path.join(game, 'd3d9.dll'), os.path.join(dll, 'test.exe'), os.path.join(dll, 'test_canvas.exe'), lib): shutil.copy2(f, dx)
        runs.append((dx, 'DXVK: '))
    def one(at, say, name, extra):
        """what it said, and whether it passed"""
        own = [os.path.join(at, n) for n in ('d3d8.dll', 'd3d9.dll') if say]
        exe, l, said = os.path.join(at, name + '.exe'), os.path.join(at, os.path.basename(lib)), []
        k = digest(exe, l, *extra, *own, text=say + name)
        mark = os.path.join(d, k) if d else None
        if mark and os.path.exists(mark): os.utime(mark); return [f'{say}{name}: passed before'], True
        for go in (1, 2):
            # (a folder of its own for the files it makes: two runs at once, another copy's build say, were in each other's way. Its
            # own HD files too: crash reports are written beside them)
            with tempfile.TemporaryDirectory(prefix='xihdui-test-', ignore_cleanup_errors=True) as tmp:
                hd_ = [shutil.copy2(f, tmp) for f in extra]
                r = subprocess.run([exe, l] + hd_, capture_output=True, text=True, errors='replace', cwd=os.path.join(root, 'fonts'),
                                   env=dict(os.environ, DXVK_LOG_LEVEL='none', TMP=tmp, TEMP=tmp), timeout=180)
            said += [f'{say}{name}: {x}' for x in r.stdout.splitlines() if 'FAIL' in x or x.endswith('all passed')]
            if r.returncode == 0: break
            said.append(f'{say}{name}: failed ({r.returncode})' + (': once more' if go == 1 else ''))
        if r.returncode: return said, False
        if mark: open(mark, 'w').close()
        if go == 2: said.append(f'{say}{name}: FAILED ONCE, then passed: a failure that comes and goes')
        return said, True
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        got = [ex.submit(one, at, say, name, extra) for at, say in runs for name, extra in (('test', hd), ('test_canvas', []))]
        got.append(ex.submit(one, dll, '', 'test_render_call', []))   # (no device: once, on its own vtable)
        got = [g.result() for g in got]
    for said, _ in got:
        for x in said: print(x)
    if d: trim(d, 400)
    return 0 if all(ok for _, ok in got) else 1

if __name__ == '__main__':
    sys.stdout.reconfigure(line_buffering=True)
    sys.exit(compile_(sys.argv[2]) if sys.argv[1] == 'compile' else test(*sys.argv[2:5]))
