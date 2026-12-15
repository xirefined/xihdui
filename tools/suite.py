"""What the suite's addons share, kept the same. The files are changed in xihdui and copied to the others, beside it on this
PC (..\\ximap, ..\\xirange, ..\\xiperf, ..\\xiwide, ..\\imguiscale, ..\\xikeys; from a working copy too); the README's load
block (from "<!-- xirefined:load" to "<!-- /xirefined:load -->") is the one in suite-load-snippet.md, in the folder they
are all in.
  python tools/suite.py check      which differ (exit 1 when any does): the others' shared files as committed on each
                                   main, against xihdui's; every README's load block (xihdui's as it is here, the others'
                                   on their main) against the snippet: any that differs or lacks it is named
  python tools/suite.py sync       copies xihdui's files over the others' that differ, and writes the snippet in place of
                                   each README's load block (its own line endings kept): not over a file with changes not
                                   committed, nor into a README without the markers, nor into a folder with another branch
                                   than main checked out (compared with its main, written there: said, and left alone).
                                   Run from a working copy, it says so: its shared files may not be on main yet
  python tools/suite.py versions   every addon on the release flow (docs/RELEASING.md), as in its folder: its own
                                   tools/xiver.py check (the entries agree, the version is the changelog's newest release,
                                   no "## Unreleased", the change files as they should be), its change files waiting and
                                   the build it would make now (exit 1 when any is off the flow)
The DLLs' shared code (dll/xi_chain.c, dll/xi_find.h: docs/PROTOCOL.md) goes only to the repos that build a DLL (made in
its source folder, DLL_DIR, by sync where one lacks it). The render-thread calls (dll/render_call.h, with its test
dll/test_render_call.c: tests/test_render_call.c in the others) go to the repos whose DLL works on the game's device from
Windower's thread (RENDER). The suite's own repo (..\\xirefined) shares only the README's load block.
The release flow's files are shared too: tools/xiver.py (the version, the change files, the changelog) and its tests,
and the workflows: checks.yml (every push and pull request: the repo's own tools/ci.sh, and a pull request leaves the
version and the changelog to the release), prepare-release.yml (a release made on demand from GitHub) and release.yml
(the GitHub release for its tag). Each repo has the scripts they run: tools/ci.sh (its tests that run without the game)
and its release script (tools/release.sh, or release.sh at the top), which packs only a release as made, skips with
XIREFINED_CI set what needs the player's game, and leaves its zips in build/release.
docs/ai.md (how AI is used and tested) is the same page in every repo; each README links it, so each release script
packs it.
A repo that isn't there is said and skipped."""
import os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
SHARED = ('xireport.lua', 'xiupdate.lua', 'test_xireport.lua', 'lua51_check.lua', 'xiver.py', 'test_xiver.py', 'docscheck.py',
          'ai.md', 'checks.yml', 'prepare-release.yml', 'release.yml')
# the shared files a repo may lack, and where sync makes them (its tests: the same place in every repo)
MADE = {'test_xireport.lua': 'tests/test_xireport.lua', 'lua51_check.lua': 'tests/lua51_check.lua',
        'xiver.py': 'tools/xiver.py', 'test_xiver.py': 'tools/test_xiver.py', 'docscheck.py': 'tools/docscheck.py', 'ai.md': 'docs/ai.md',
        'checks.yml': '.github/workflows/checks.yml', 'prepare-release.yml': '.github/workflows/prepare-release.yml',
        'release.yml': '.github/workflows/release.yml', 'test_render_call.c': 'tests/test_render_call.c'}
OTHERS = ('ximap', 'xirange', 'xiperf', 'xiwide', 'imguiscale', 'xikeys')
# the DLLs' shared code (docs/PROTOCOL.md): only for the repos that build a DLL, made in its source folder
DLL_SHARED = ('xi_chain.c', 'xi_find.h')
DLL_DIR = {'ximap': 'dll', 'xirange': 'dll', 'xiperf': 'src', 'xiwide': 'src', 'xikeys': 'dll'}
# the render-thread calls and their test (docs/PROTOCOL.md): for the DLLs that hook or use the game's device from
# Windower's thread; the header made in its source folder, the test in tests/ (built with that folder on its include path)
RENDER_SHARED = ('render_call.h', 'test_render_call.c')
RENDER = ('ximap', 'xiperf', 'xiwide')
# repos with only the README's load block shared (the suite's own repo: no Lua files, no DLL)
README_ONLY = ('.github',)                # the suite's own repository (xirefined/.github: its README and the org page's)
SNIPPET = 'suite-load-snippet.md'

def git(d, *a, raw=False):
    r = subprocess.run(['git', '-C', d] + list(a), capture_output=True)
    return (r.stdout if raw else r.stdout.decode('utf-8', 'replace').strip()) if r.returncode == 0 else (b'' if raw else '')
def home():
    """the folder the addons are in: beside the folder with main checked out (a working copy is elsewhere)"""
    for t in git(root, 'worktree', 'list', '--porcelain').split('\n\n'):
        if 'branch refs/heads/main' in t: return os.path.dirname(os.path.abspath(t.split('\n')[0][len('worktree '):]))
    return os.path.dirname(root)
def where(d, name):
    fs = [f for f in git(d, 'ls-files').split('\n') if f.rsplit('/', 1)[-1] == name]
    return fs[0] if len(fs) == 1 else None
def text(b): return b.replace(b'\r\n', b'\n')
START, END = b'<!-- xirefined:load', b'<!-- /xirefined:load -->'
def span(b):
    """where a README's load block is (its markers included), or None"""
    i = b.find(START); j = b.find(END, i + 1) if i >= 0 else -1
    return (i, j + len(END)) if i >= 0 and j >= 0 else None
def load_block(b):
    """a README's load block, its markers included (line endings as \\n), or None"""
    b = text(b); s = span(b)
    return b[s[0]:s[1]] if s else None

def versions():
    """each addon's version and change files, against the release flow (its own tools/xiver.py): the number of faults"""
    top, bad = home(), 0
    for r in ('xihdui',) + OTHERS:
        d = root if r == 'xihdui' else os.path.join(top, r)
        if not os.path.isdir(os.path.join(d, '.git')) and r != 'xihdui': print(f'{r}: not here'); continue
        x = os.path.join(d, 'tools', 'xiver.py')
        if not os.path.exists(x): bad += 1; print(f'{r}: no tools/xiver.py (python tools/suite.py sync)'); continue
        def xv(*a): return subprocess.run([sys.executable, '-I', x] + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace')
        c = xv('check')
        if c.returncode:
            bad += 1
            for l in (c.stdout + c.stderr).strip().splitlines(): print(f'{r}: ' + l.replace('xiver: ', ''))
            continue
        print(f'{r}: ' + c.stdout.strip())
    print('versions: every addon on the release flow' if not bad else f'versions: {bad} to fix')
    return bad

def main():
    do = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if do == 'versions': return 1 if versions() else 0
    if do not in ('check', 'sync'): print(__doc__); return 2
    top, bad = home(), 0
    mine_b = git(root, 'rev-parse', '--abbrev-ref', 'HEAD')
    if do == 'sync' and mine_b != 'main':
        print(f'(copied from a working copy, branch {mine_b}: its shared files as they are here, which may not be on main yet)')
    def away(r, d):
        """sync, into a folder that has another branch than main checked out: compared with its main, but written onto
        that branch, so left alone (said)"""
        b = git(d, 'rev-parse', '--abbrev-ref', 'HEAD')
        if do != 'sync' or b == 'main': return False
        print(f'{r}: {b} is checked out there, not main: left alone (sync when main is)'); return True
    for r in OTHERS:
        d = os.path.join(top, r)
        if not os.path.isdir(os.path.join(d, '.git')): print(f'{r}: not here'); continue
        if away(r, d): continue
        for n in SHARED + (DLL_SHARED if r in DLL_DIR else ()) + (RENDER_SHARED if r in RENDER else ()):
            ours, theirs = where(root, n), where(d, n)
            made = MADE.get(n) or (DLL_DIR[r] + '/' + n if n in DLL_SHARED + RENDER_SHARED else None)
            if not theirs:
                bad += 1
                if do == 'sync' and made:                 # (made where every repo keeps it: commit it there)
                    p = os.path.join(d, made); os.makedirs(os.path.dirname(p), exist_ok=True)
                    if not os.path.exists(p): open(p, 'wb').write(open(os.path.join(root, ours), 'rb').read())
                    print(f'{r}: {made} made (' + ('include it in its DLL' if n in DLL_SHARED + RENDER_SHARED[:1] else 'add it to its tests' if made.startswith('tests/') else 'run its release script as the workflow does') + ' and commit it there)')
                else: print(f'{r}: no {n}')
                continue
            mine = text(open(os.path.join(root, ours), 'rb').read())
            if text(git(d, 'show', 'main:' + theirs, raw=True)) == mine: continue
            bad += 1
            if do == 'check': print(f'{r}: {theirs} is not xihdui\'s'); continue
            if git(d, 'status', '--porcelain', '--', theirs): print(f'{r}: {theirs} has changes not committed: left alone'); continue
            p = os.path.join(d, theirs); old = open(p, 'rb').read()
            if text(old) != mine: open(p, 'wb').write(mine.replace(b'\n', b'\r\n') if b'\r\n' in old else mine)
            print(f'{r}: {theirs} copied (test and commit it there)')
        # the workflows run the repo's own scripts: tools/ci.sh, and tools/release.sh (or release.sh at the top)
        if subprocess.run(['git', '-C', d, 'cat-file', '-e', 'main:tools/ci.sh'], capture_output=True).returncode:
            bad += 1; print(f'{r}: no tools/ci.sh on main, which .github/workflows/checks.yml and prepare-release.yml run')
        if not any(subprocess.run(['git', '-C', d, 'cat-file', '-e', f'main:{s}'], capture_output=True).returncode == 0
                   for s in ('tools/release.sh', 'release.sh')):
            bad += 1; print(f'{r}: no tools/release.sh (nor release.sh) on main, which .github/workflows/release.yml runs')
    # the READMEs' load block: the snippet's
    sp = os.path.join(top, SNIPPET)
    if not os.path.exists(sp): print(f'no {SNIPPET} in {top}: the READMEs\' load block not looked at'); bad += 1
    else:
        want = load_block(open(sp, 'rb').read())
        if want is None: print(f'{SNIPPET} has no load block (its markers)'); return 1
        for r in ('xihdui',) + OTHERS + README_ONLY:
            d = root if r == 'xihdui' else os.path.join(top, r)
            if not os.path.isdir(os.path.join(d, '.git')) and r != 'xihdui': continue
            p = os.path.join(d, 'README.md')
            have = open(p, 'rb').read() if r == 'xihdui' else git(d, 'show', 'main:README.md', raw=True)
            got = load_block(have)
            if got == want: continue
            if do == 'check':
                print(f'{r}: README has no xirefined load block' if got is None else f'{r}: README\'s load block is not the snippet\'s'); bad += 1; continue
            if r != 'xihdui' and git(d, 'status', '--porcelain', '--', 'README.md'): print(f'{r}: README.md has changes not committed: left alone'); bad += 1; continue
            if r != 'xihdui' and away(r, d): bad += 1; continue
            old = open(p, 'rb').read(); s = span(old)
            if not s: print(f'{r}: README has no load block markers: put them where it goes, then sync'); bad += 1; continue
            nl = b'\r\n' if b'\r\n' in old else b'\n'
            open(p, 'wb').write(old[:s[0]] + want.replace(b'\n', nl) + old[s[1]:])
            print(f'{r}: README\'s load block written (commit it there)')
    print('suite: the shared files are the same' if not bad else f'suite: {bad} differ' + ('' if do == 'check' else 'ed'))
    return 1 if bad and do == 'check' else 0

if __name__ == '__main__': sys.exit(main())
