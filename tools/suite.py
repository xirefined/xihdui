"""What the suite's addons share, kept the same. The files are changed in xihdui and copied to the others, beside it on this
PC (..\\ximap, ..\\xirange, ..\\xiperf, ..\\xiwide, ..\\imguiscale, ..\\xikeys; from a working copy too); the README's load
block (from "<!-- xirefined:load" to "<!-- /xirefined:load -->") is the one in suite-load-snippet.md, in the folder they
are all in.
  python tools/suite.py check      which differ (exit 1 when any does): the others' shared files as committed on each
                                   main, against xihdui's; every README's load block (xihdui's as it is here, the others'
                                   on their main) against the snippet: any that differs or lacks it is named
  python tools/suite.py sync       copies xihdui's files over the others' that differ, and writes the snippet in place of
                                   each README's load block (its own line endings kept): not over a file with changes not
                                   committed, nor into a README without the markers (said)
  python tools/suite.py versions   every addon on the release flow (docs/RELEASING.md), as on each main: CHANGELOG.md starts
                                   "# Changelog"; the version is the newest released section's, with nothing under
                                   "## Unreleased", or that and one more number (a build), with lines under it; Ashita's
                                   and Windower's entries say the same (exit 1 when any differs)
The DLLs' shared code (dll/xi_chain.c, dll/xi_find.h: docs/PROTOCOL.md) goes only to the repos that build a DLL (made in
its source folder, DLL_DIR, by sync where one lacks it). The suite's own repo (..\\xirefined) shares only the README's
load block.
The release workflow (.github/workflows/release.yml: on a pushed tag, the repo's own release script packs the zips on
GitHub's runner, and the pre-release is made from them) is one of the shared files; each repo has the script it runs
(tools/release.sh, or release.sh at the top), which packs only a release, skips with XIREFINED_CI set what needs the
player's game, and leaves its zips in build/release.
A repo that isn't there is said and skipped."""
import os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
SHARED = ('xireport.lua', 'xiupdate.lua', 'test_xireport.lua', 'lua51_check.lua', 'release.yml')
# the shared files a repo may lack, and where sync makes them (its tests: the same place in every repo)
MADE = {'test_xireport.lua': 'tests/test_xireport.lua', 'lua51_check.lua': 'tests/lua51_check.lua',
        'release.yml': '.github/workflows/release.yml'}
OTHERS = ('ximap', 'xirange', 'xiperf', 'xiwide', 'imguiscale', 'xikeys')
# the DLLs' shared code (docs/PROTOCOL.md): only for the repos that build a DLL, made in its source folder
DLL_SHARED = ('xi_chain.c', 'xi_find.h')
DLL_DIR = {'ximap': 'dll', 'xirange': 'dll', 'xiperf': 'src', 'xiwide': 'src', 'xikeys': 'dll'}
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
    """each addon's version and changelog on its main, against the release flow: the number of faults"""
    import re
    top, bad = home(), 0
    for r in ('xihdui',) + OTHERS:
        d = root if r == 'xihdui' else os.path.join(top, r)
        if not os.path.isdir(os.path.join(d, '.git')) and r != 'xihdui': print(f'{r}: not here'); continue
        ref = 'HEAD' if r == 'xihdui' else 'main'          # (xihdui: this copy, as it will land; the others: their main)
        def say(s):
            nonlocal bad; bad += 1; print(f'{r}: {s}')
        cl = text(git(d, 'show', f'{ref}:CHANGELOG.md', raw=True)).decode('utf-8', 'replace')
        if not cl.startswith('# Changelog\n\n'): say('CHANGELOG.md does not start "# Changelog" and a blank line'); continue
        rel = re.search(r'^## (\d+(?:\.\d+)+)(?: \(|\n)', cl, re.M)
        un = re.search(r'^## Unreleased\n(.*?)(?=^## |\Z)', cl, re.M | re.S)
        lines = bool(un and re.search(r'^- ', un.group(1), re.M))
        if un and cl.find('## Unreleased') > (rel.start() if rel else len(cl)): say('"## Unreleased" is not the first section')
        vs = {}
        for pat, who in ((r"^\s*addon\.version\s*=\s*'([^']+)'", 'Ashita'), (r"^\s*_addon\.version\s*=\s*'([^']+)'", 'Windower')):
            out = git(d, 'grep', '-h', '-E', pat.replace(r'\s', '[[:space:]]').replace("'", "'"), ref, '--', '*.lua')
            for line in out.splitlines():
                m = re.search(pat, line.split(':', 1)[-1] if line.startswith(ref + ':') else line)
                if m: vs.setdefault(who, set()).add(m.group(1))
        allv = set().union(*vs.values()) if vs else set()
        if len(allv) != 1: say(f'its entries give {", ".join(sorted(allv)) or "no version"} ({", ".join(f"{k}: {sorted(v)}" for k, v in vs.items())})'); continue
        v = allv.pop()
        if not rel: say(f'{v}, but no released section in CHANGELOG.md'); continue
        last = rel.group(1)
        if v == last:
            if lines: say(f'{v} is the last release, but there are lines under "## Unreleased": the first change after it is {last}.1')
        elif re.fullmatch(re.escape(last) + r'\.\d+', v):
            if not lines: say(f'{v} is a build after {last}, but nothing is under "## Unreleased"')
        else: say(f'{v} is neither the last release ({last}) nor a build after it ({last}.<n>)')
        print(f'{r}: {v}' + (f' (a build after {last}; lines waiting for the next release)' if v != last else ' (a release)'))
    print('versions: every addon on the release flow' if not bad else f'versions: {bad} to fix')
    return bad

def main():
    do = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if do == 'versions': return 1 if versions() else 0
    if do not in ('check', 'sync'): print(__doc__); return 2
    top, bad = home(), 0
    for r in OTHERS:
        d = os.path.join(top, r)
        if not os.path.isdir(os.path.join(d, '.git')): print(f'{r}: not here'); continue
        for n in SHARED + (DLL_SHARED if r in DLL_DIR else ()):
            ours, theirs = where(root, n), where(d, n)
            made = MADE.get(n) or (DLL_DIR[r] + '/' + n if n in DLL_SHARED else None)
            if not theirs:
                bad += 1
                if do == 'sync' and made:                 # (made where every repo keeps it: commit it there)
                    p = os.path.join(d, made); os.makedirs(os.path.dirname(p), exist_ok=True)
                    if not os.path.exists(p): open(p, 'wb').write(open(os.path.join(root, ours), 'rb').read())
                    print(f'{r}: {made} made (' + ('include it in its DLL' if n in DLL_SHARED else 'add it to its tests' if made.startswith('tests/') else 'run its release script as the workflow does') + ' and commit it there)')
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
        # the release workflow runs the repo's own release script: tools/release.sh, or release.sh at the top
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
            old = open(p, 'rb').read(); s = span(old)
            if not s: print(f'{r}: README has no load block markers: put them where it goes, then sync'); bad += 1; continue
            nl = b'\r\n' if b'\r\n' in old else b'\n'
            open(p, 'wb').write(old[:s[0]] + want.replace(b'\n', nl) + old[s[1]:])
            print(f'{r}: README\'s load block written (commit it there)')
    print('suite: the shared files are the same' if not bad else f'suite: {bad} differ' + ('' if do == 'check' else 'ed'))
    return 1 if bad and do == 'check' else 0

if __name__ == '__main__': sys.exit(main())
