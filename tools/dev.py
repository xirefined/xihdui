"""Working on xihdui from a clone, in one command each (CONTRIBUTING.md). Changes nothing outside this folder but "install".

  python tools/dev.py setup      what this PC has and what is missing; the first build; the state of things before your change kept
                                 (to compare with). Run it again any time: it only does what is left
  python tools/dev.py check      what GitHub runs on a pull request (tools/ci.sh, through WSL on Windows; without its compiler
                                 and LuaJIT, the steps that need neither; and tools/xiver.py's checks), with one line for each;
                                 the HD files; the shared captures drawn the way they were at "setup" and the way they are now,
                                 each that differs shown side by side
  python tools/dev.py install    your build into the game's addons\\xihdui, to try it: Ashita's files, or Windower's where the
                                 folder is Windower's; named by this checkout's build (tools/xiver.py build), never the
                                 release's. Then /addon reload xihdui (Windower: //lua reload xihdui). Your settings are kept
  python tools/dev.py base       what there is now is what "check" compares with from here on (after pulling main's newest)

--game <folder>: the folder with SquareEnix in it, if it isn't found (it's remembered). --addon <folder>: another addons\\xihdui,
such as one of Ashita or Windower installed outside the game's folder (it's remembered too)."""
import argparse, glob, importlib.util, os, platform, re, shutil, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, here)
out = os.path.join(root, 'fonts', 'out')
base = os.path.join(out, 'base')
BINS = ['xh_sheet.bin', 'xh_glyphs.bin', 'xh_textures.bin', 'xh_help.bin', 'xh_bigfont.bin']
WIN = os.name == 'nt'

def run(*cmd, quiet=True, env=None):
    """(0 if it went well, what it said)"""
    try: r = subprocess.run(cmd, cwd=root, capture_output=quiet, text=True, errors='replace', encoding='utf-8' if quiet else None, env=env)
    except OSError as e: return 1, str(e)
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip() if quiet else ''

def linux(*cmd): return run(*((['wsl', '-e'] if WIN else []) + list(cmd)))
def has(cmd): return linux('bash', '-c', 'command -v ' + cmd)[0] == 0
def release(): return re.search(r"addon\.version\s*=\s*'([\d.]+)'", open(os.path.join(root, 'addon', 'xihdui.lua'), encoding='utf-8').read()).group(1)
_built = []
def version():
    """this checkout's build (tools/xiver.py build: the release and the commits since it, 0.18.1.7), as build_all names
    it: never the release's own name, which a game that loaded the release keeps running"""
    if not _built:
        c, t = run(sys.executable, '-I', os.path.join(here, 'xiver.py'), 'build')
        _built.append(t.splitlines()[-1].strip() if c == 0 and t and re.fullmatch(r'\d+(\.\d+)+', t.splitlines()[-1].strip()) else release())
    return _built[0]
def dll(suffix=''): return os.path.join(root, 'dll', f'xihdui-{version()}{suffix}.dll')
def line(ok, what, note=''): print(f'  {"ok  " if ok else "--  " if ok is None else "NO  "} {what}' + (': ' + note if note else ''), flush=True)

def game(a):
    import build
    try: g = build.find_game(a.game, None, out)
    except SystemExit: return None
    if g and a.game and build.is_game(g):
        os.makedirs(out, exist_ok=True); open(os.path.join(out, 'game.txt'), 'w', encoding='utf-8').write(g)
    return g if build.is_game(g) else None

def addon(a, g):
    """xihdui's folder: --addon (remembered in fonts/out/addon.txt, as the game's folder is), else the game's
    addons\\xihdui (Ashita's or Windower's inside the game's folder)"""
    import build
    kept = os.path.join(out, 'addon.txt')
    if a.addon:
        ad = os.path.abspath(a.addon)
        if os.path.isdir(ad): os.makedirs(out, exist_ok=True); open(kept, 'w', encoding='utf-8').write(ad)
        return ad
    if os.path.exists(kept):
        ad = open(kept, encoding='utf-8').read().strip()
        if os.path.isdir(ad): return ad
    return build.addon_folder(g) if g else None

def windower(ad):
    """whether the folder is Windower's xihdui (its host file; else Windower.exe two folders up, or windower\\addons
    in its path), not Ashita's: each loader gets its own entry and DLL"""
    if os.path.exists(os.path.join(ad, 'xh_host_windower.lua')): return True
    if os.path.exists(os.path.join(ad, 'xh_host_ashita.lua')): return False
    up = os.path.dirname(os.path.dirname(os.path.abspath(ad)))
    return os.path.exists(os.path.join(up, 'Windower.exe')) or [p.lower() for p in os.path.abspath(ad).replace('/', '\\').split('\\')[-3:-1]] == ['windower', 'addons']

def build_hd(a, g, quiet=False):
    ad = addon(a, g)
    return run(sys.executable, os.path.join('tools', 'build.py'), '--game', g, '--fonts', 'recommended' if not os.path.exists(os.path.join(out, 'fonts.json')) else 'saved',
               *(['--harvested', os.path.join(ad, 'ref'), '--flags', os.path.join(ad, 'flags')] if ad else []), quiet=quiet,
               env=dict(os.environ, XI_VERSION=version()))   # (xh_build.txt names the build, as the DLL does)

def build_dll():
    c, t = linux('bash', 'dll/build.sh', version())
    return c == 0, t.splitlines()[-1] if t else ''

def keep_base():
    shutil.rmtree(base, ignore_errors=True); os.makedirs(base)
    for f in [os.path.join(out, n) for n in BINS] + [dll()]:
        if os.path.exists(f): shutil.copy2(f, base)

def setup(a):
    print('This PC:')
    py = sys.version_info >= (3, 10); line(py, f'Python {platform.python_version()}', '' if py else '3.10 or later is needed')
    libs = [m for m in ('numpy', 'PIL') if not importlib.util.find_spec(m)]
    line(not libs, 'numpy and Pillow', 'python -m pip install numpy pillow' if libs else '')
    if not py or libs: return 1
    g = game(a); line(bool(g), 'the game', g or 'not found: python tools/dev.py setup --game "<the folder with SquareEnix in it>"')
    ad = addon(a, g)
    line(True if ad else None, 'xihdui in the game', (ad + (' (Windower\'s)' if windower(ad) else '')) if ad else
         'not found: fine for the code; for art, install a release first (README.md). Ashita or Windower installed outside '
         'the game\'s folder? python tools/dev.py setup --addon "<its addons\\xihdui folder>" (it\'s remembered)')
    missing = [n for n in ('bigfont', 'background', 'hframe') if not (ad and os.path.exists(os.path.join(ad, 'ref', n + '.tex')))]
    if ad: line(None if missing else True, 'what xihdui saved from the game\'s memory', 'play for a minute with it loaded, for the chat font and window pieces' if missing else '')
    gcc = has('i686-w64-mingw32-gcc'); lua = has('luajit')
    how = ('in WSL ' if WIN else '') + 'sudo apt install gcc-mingw-w64-i686 luajit'
    line(gcc or None, 'the C compiler (for dll/)', '' if gcc else ('needs WSL (wsl --install), then ' if WIN and linux('true')[0] else '') + how)
    line(lua or None, 'LuaJIT (for the tests)', '' if lua else how)
    if not g:
        print('\nWithout the game: the code can be edited and compiled, and GitHub checks it. Nothing can be drawn.'); return 1
    if not all(os.path.exists(os.path.join(out, n)) for n in BINS[:3]):
        print('\nThe first build (2 to 10 minutes; later ones take seconds):', flush=True)
        if build_hd(a, g)[0]: return 1
    if gcc and not os.path.exists(dll()): ok, t = build_dll(); line(ok, 'the DLL', t)
    if not os.path.isdir(base): keep_base()
    elif not glob.glob(os.path.join(base, '*.dll')) and os.path.exists(dll()): shutil.copy2(dll(), base)   # (no compiler the first time)
    if WIN: import sharecap; sharecap.fill()
    print('\nReady. Change something, then: python tools/dev.py check')
    return 0

def check(a):
    bad = 0
    def say(c, what, t):
        nonlocal bad
        last = t.splitlines()[-1] if t else ''
        line(c == 0, what, last if len(last) < 160 else last[:157] + '...'); bad += c != 0
        if c and len(t.splitlines()) > 1: print('       ' + '\n       '.join(t.splitlines()[-12:]))
    # what GitHub runs on a pull request (.github/workflows/checks.yml): tools/ci.sh, then the version and the changelog
    gcc, lua = has('i686-w64-mingw32-gcc'), has('luajit')
    if gcc and lua:
        say(*(lambda r: (r[0], 'tools/ci.sh, as GitHub runs it (the DLL, the Lua tests, the records, the docs, what may be shared)', r[1]))(linux('bash', 'tools/ci.sh')))
    else:          # (tools/ci.sh's steps that need no WSL: the same list as there)
        for what, cmd in (('every picture and font recorded, nothing that must not be shared', (sys.executable, '-I', 'tools/assetaudit.py', 'art', 'fonts', 'shared')),
                          ('Python parses', (sys.executable, '-m', 'compileall', '-q', 'tools', 'ui', 'fonts')),
                          ("the gate's cases and the recorded scores are valid", (sys.executable, '-c', "import json; json.load(open('tools/regress_cases.json')); json.load(open('tools/asset_scores.json'))")),
                          ('the docs agree with the repo', (sys.executable, '-I', 'tools/docscheck.py')),
                          ("the gate's stamp: its tests", (sys.executable, '-I', 'tools/test_gatestamp.py'))):
            say(*(lambda r: (r[0], what, r[1]))(run(*cmd)))
        line(None, 'the DLL and the Lua tests', 'no ' + ' and no '.join(n for n, h in (('compiler', gcc), ('LuaJIT', lua)) if not h) + ' here (setup says how): GitHub runs them')
    say(*(lambda r: (r[0], 'the version and the change files', r[1]))(run(sys.executable, '-I', 'tools/xiver.py', 'check')))
    say(*(lambda r: (r[0], 'xiver\'s tests', r[1]))(run(sys.executable, '-I', 'tools/test_xiver.py')))
    up = next((b for b in ('origin/main', 'main') if run('git', 'rev-parse', '-q', '--verify', b)[0] == 0), None)
    fork = up and run('git', 'merge-base', 'HEAD', up)
    if fork and fork[0] == 0: say(*(lambda r: (r[0], 'a pull request leaves the version and the changelog to the release', r[1]))(run(sys.executable, '-I', 'tools/xiver.py', 'pr', fork[1])))
    else: line(None, 'the pull request\'s rules', 'no main here to compare with: GitHub checks them')
    built = False
    if gcc: built, t = build_dll(); say(not built, f'the DLL, as xihdui-{version()}.dll', t)
    g = game(a)
    if not g: line(None, 'the HD files and the captures', 'no game here')
    else:
        t0 = time.time(); c, t = build_hd(a, g, True); say(c, 'the HD files', t if c else f'made in {time.time() - t0:.0f} s')
        if not c and WIN and built and glob.glob(os.path.join(base, '*.dll')):
            import sharecap; sharecap.fill(False)
            r = run(sys.executable, 'tools/regress.py', '--dll', dll(), '--base', glob.glob(os.path.join(base, '*.dll'))[0], '--base-hd', base, '--captures', os.path.join('fonts', 'out', 'shared'))
            ch = [l for l in r[1].splitlines() if 'CHANGED' in l]
            if r[0] in (0, 3):
                line(True if not ch else None, 'the shared captures', r[1].splitlines()[-1].replace('regress: ', ''))
                for l in ch: print('    ' + l)
                if ch: print('       Meant? Attach those pictures to your pull request. Not meant? That is what this is for.')
            else: say(r[0], 'the shared captures', r[1])
        else: line(None, 'the shared captures', 'need Windows, a DLL built here and one kept at "setup"')
    notes = [f for f in glob.glob(os.path.join(root, 'changes', '*.md')) if os.path.basename(f) != 'README.md']
    line(True if notes else None, 'what changes, in changes/', '' if notes else 'none yet (changes/README.md); a change nobody will notice needs none')
    print('\n' + ('Something is wrong above.' if bad else 'All good. What only the game shows: tests/IN_GAME.md (python tools/dev.py install).'))
    return 1 if bad else 0

def install(a):
    g = game(a); ad = addon(a, g)
    if not ad: print('xihdui is not in the game: install a release first (README.md), or give --addon <its addons\\xihdui folder>'); return 1
    os.makedirs(ad, exist_ok=True)
    win = windower(ad)
    # each loader its own files (as build_all installs them): Ashita's addon/*.lua and xihdui-<v>.dll, or the files
    # windower/MANIFEST lists, with xihdui-<v>-windower.dll; the DLL by this build's version, never the release's
    if win:
        code = [os.path.join(root, *l.strip().replace('{ver}', version()).split('/')) for l in open(os.path.join(root, 'windower', 'MANIFEST'), encoding='utf-8') if l.strip()]
        lib = dll('-windower'); code = [f for f in code if f != lib]
    else: code, lib = glob.glob(os.path.join(root, 'addon', '*.lua')), dll()
    files = code + [f for f in (os.path.join(out, n) for n in BINS + ['xh_harvest.txt', 'xh_build.txt']) if os.path.exists(f)]
    name = os.path.basename(lib); there = os.path.join(ad, name)
    if not os.path.exists(lib): print(f'no {name}: build it first (python tools/dev.py check)'); return 1
    held = False
    if os.path.exists(there):                              # (the game has it open: it can be moved aside, not written over)
        for f in glob.glob(there + '.old*'):
            try: os.remove(f)
            except OSError: pass
        try:
            with open(there, 'r+b'): pass
        except OSError:
            try: held = open(there, 'rb').read() != open(lib, 'rb').read()
            except OSError: held = True
            os.rename(there, f'{there}.old{time.strftime("%H%M%S")}')
    for f in files + [lib]: shutil.copy2(f, ad)
    c, t = run(sys.executable, '-I', os.path.join(here, 'xiver.py'), 'stamp', version(), os.path.join(ad, 'xihdui.lua'))   # (the copy's version: this build's)
    if c: print(t); return 1
    print(f'installed xihdui {version()}{" (Windower)" if win else ""}: {len(files) + 1} files into {ad}\n'
          f'In game: {"//lua reload xihdui" if win else "/addon reload xihdui"}. To go back: extract the release over it and run build.cmd.')
    if held:                     # (a game keeps a DLL of one name loaded: a second install of the same commit is that)
        print(f'The game has an older {name} loaded, and a reload keeps running it: commit your change (its build gets a new '
              'number) and install again, or restart the game.')
    return 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('setup', 'check', 'install', 'base')); ap.add_argument('--game'); ap.add_argument('--addon'); a = ap.parse_args()
    if a.what == 'base': keep_base(); print('kept: what "check" compares with'); return 0
    return dict(setup=setup, check=check, install=install)[a.what](a)

if __name__ == '__main__': sys.exit(main())
