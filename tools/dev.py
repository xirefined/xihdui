"""Working on xihdui from a clone, in one command each (CONTRIBUTING.md). Changes nothing outside this folder but "install".

  python tools/dev.py setup      what this PC has and what is missing; the first build; the state of things before your change kept
                                 (to compare with). Run it again any time: it only does what is left
  python tools/dev.py check      everything that can be checked without the author's PC, with one line for each; the shared captures drawn
                                 the way they were at "setup" and the way they are now, each that differs shown side by side
  python tools/dev.py install    your build into the game's addons\\xihdui, to try it (then /addon reload xihdui). Your settings are kept
  python tools/dev.py base       what there is now is what "check" compares with from here on (after pulling main's newest)

--game <folder>: the folder with SquareEnix in it, if it isn't found (it's remembered). --addon <folder>: another addons\\xihdui."""
import argparse, glob, importlib.util, os, platform, re, shutil, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, here)
out = os.path.join(root, 'fonts', 'out')
base = os.path.join(out, 'base')
BINS = ['hdui_sheet.bin', 'hdui_glyphs.bin', 'hdui_textures.bin', 'hdui_help.bin', 'hdui_bigfont.bin']
WIN = os.name == 'nt'

def run(*cmd, quiet=True):
    """(0 if it went well, what it said)"""
    try: r = subprocess.run(cmd, cwd=root, capture_output=quiet, text=True, errors='replace', encoding='utf-8' if quiet else None)
    except OSError as e: return 1, str(e)
    return r.returncode, ((r.stdout or '') + (r.stderr or '')).strip() if quiet else ''

def linux(*cmd): return run(*((['wsl', '-e'] if WIN else []) + list(cmd)))
def has(cmd): return linux('bash', '-c', 'command -v ' + cmd)[0] == 0
def version(): return re.search(r"addon\.version\s*=\s*'([\d.]+)'", open(os.path.join(root, 'addon', 'xihdui.lua'), encoding='utf-8').read()).group(1)
def dll(): return os.path.join(root, 'dll', f'xihdui-{version()}.dll')
def line(ok, what, note=''): print(f'  {"ok  " if ok else "--  " if ok is None else "NO  "} {what}' + (': ' + note if note else ''), flush=True)

def game(a):
    import build
    try: g = build.find_game(a.game, None, out)
    except SystemExit: return None
    if g and a.game and build.is_game(g):
        os.makedirs(out, exist_ok=True); open(os.path.join(out, 'game.txt'), 'w', encoding='utf-8').write(g)
    return g if build.is_game(g) else None

def addon(a, g):
    import build
    return os.path.abspath(a.addon) if a.addon else build.addon_folder(g)

def build_hd(a, g, quiet=False):
    ad = addon(a, g)
    return run(sys.executable, os.path.join('tools', 'build.py'), '--game', g, '--fonts', 'recommended' if not os.path.exists(os.path.join(out, 'fonts.json')) else 'saved',
               *(['--harvested', os.path.join(ad, 'ref'), '--flags', os.path.join(ad, 'flags')] if ad else []), quiet=quiet)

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
    ad = addon(a, g) if g else None
    line(True if ad else None, 'xihdui in the game', ad or 'not there: fine for the code; for art, install a release first (README.md)')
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
    say(*(lambda r: (r[0], 'every picture and font recorded', r[1]))(run(sys.executable, '-I', 'tools/assetaudit.py', 'art', 'fonts')))
    say(*(lambda r: (r[0], 'Python parses', r[1]))(run(sys.executable, '-m', 'compileall', '-q', 'tools', 'ui', 'fonts')))
    if has('luajit'): say(*(lambda r: (r[0], 'Lua tests', r[1]))(linux('bash', 'tests/run.sh')))
    else: line(None, 'Lua tests', 'no LuaJIT here: GitHub runs them')
    built = False
    if has('i686-w64-mingw32-gcc'): built, t = build_dll(); say(not built, 'the DLL compiles', t)
    else: line(None, 'the DLL', 'no compiler here: GitHub compiles it')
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
    g = game(a); ad = addon(a, g) if g else (os.path.abspath(a.addon) if a.addon else None)
    if not ad: print('xihdui is not in the game: install a release first (README.md), or give --addon <folder>'); return 1
    os.makedirs(ad, exist_ok=True)
    files = [f for f in glob.glob(os.path.join(root, 'addon', '*.lua')) + [os.path.join(out, n) for n in BINS + ['hdui_harvest.txt', 'hdui_build.txt']] if os.path.exists(f)]
    name = os.path.basename(dll()); there = os.path.join(ad, name)
    if os.path.exists(dll()):
        if os.path.exists(there):                          # (the game has it open: it can be moved aside, not written over)
            for f in glob.glob(there + '.old*'):
                try: os.remove(f)
                except OSError: pass
            try:
                with open(there, 'r+b'): pass
            except OSError: os.rename(there, f'{there}.old{time.strftime("%H%M%S")}')
        files.append(dll())
    elif not os.path.exists(there): print(f'no {name}, here or there: build it (python tools/dev.py check), or install the release of that version'); return 1
    for f in files: shutil.copy2(f, ad)
    print(f'installed {len(files)} files into {ad}\nIn game: /addon reload xihdui. To go back: extract the release over it and run build.cmd.'); return 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('setup', 'check', 'install', 'base')); ap.add_argument('--game'); ap.add_argument('--addon'); a = ap.parse_args()
    if a.what == 'base': keep_base(); print('kept: what "check" compares with'); return 0
    return dict(setup=setup, check=check, install=install)[a.what](a)

if __name__ == '__main__': sys.exit(main())
