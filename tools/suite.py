"""The files the six addons share, kept the same: each is changed in xihdui and copied to the others, beside it on this PC
(..\\ximap, ..\\xirange, ..\\xiperf, ..\\imguiscale, ..\\xikeys; from a working copy too).
  python tools/suite.py check      which differ from xihdui's (exit 1 when any does), as committed on each main; and the
                                   README's load block (from "<!-- xirefined:load" to "<!-- /xirefined:load -->"), the
                                   same in all six: any README that differs or lacks it is named
  python tools/suite.py sync       copies xihdui's over the others' that differ: not over one with changes not committed
A repo that isn't there is said and skipped."""
import os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
SHARED = ('xireport.lua', 'xiupdate.lua', 'test_xireport.lua')
OTHERS = ('ximap', 'xirange', 'xiperf', 'imguiscale', 'xikeys')

def git(d, *a, raw=False):
    r = subprocess.run(['git', '-C', d] + list(a), capture_output=True)
    return (r.stdout if raw else r.stdout.decode('utf-8', 'replace').strip()) if r.returncode == 0 else (b'' if raw else '')
def home():
    """the folder the six are in: beside the folder with main checked out (a working copy is elsewhere)"""
    for t in git(root, 'worktree', 'list', '--porcelain').split('\n\n'):
        if 'branch refs/heads/main' in t: return os.path.dirname(os.path.abspath(t.split('\n')[0][len('worktree '):]))
    return os.path.dirname(root)
def where(d, name):
    fs = [f for f in git(d, 'ls-files').split('\n') if f.rsplit('/', 1)[-1] == name]
    return fs[0] if len(fs) == 1 else None
def text(b): return b.replace(b'\r\n', b'\n')
START, END = b'<!-- xirefined:load', b'<!-- /xirefined:load -->'
def load_block(b):
    """a README's load block, its markers included (line endings as \\n), or None"""
    b = text(b); i = b.find(START); j = b.find(END, i + 1) if i >= 0 else -1
    return b[i:j + len(END)] if i >= 0 and j >= 0 else None

def main():
    do = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if do not in ('check', 'sync'): print(__doc__); return 2
    top, bad = home(), 0
    for r in OTHERS:
        d = os.path.join(top, r)
        if not os.path.isdir(os.path.join(d, '.git')): print(f'{r}: not here'); continue
        for n in SHARED:
            ours, theirs = where(root, n), where(d, n)
            if not theirs: print(f'{r}: no {n}'); bad += 1; continue
            mine = text(open(os.path.join(root, ours), 'rb').read())
            if text(git(d, 'show', 'main:' + theirs, raw=True)) == mine: continue
            bad += 1
            if do == 'check': print(f'{r}: {theirs} is not xihdui\'s'); continue
            if git(d, 'status', '--porcelain', '--', theirs): print(f'{r}: {theirs} has changes not committed: left alone'); continue
            p = os.path.join(d, theirs); old = open(p, 'rb').read()
            if text(old) != mine: open(p, 'wb').write(mine.replace(b'\n', b'\r\n') if b'\r\n' in old else mine)
            print(f'{r}: {theirs} copied (test and commit it there)')
    if do == 'check':                        # (the READMEs' load block: xihdui's as it is here, the others' on their main)
        mine = load_block(open(os.path.join(root, 'README.md'), 'rb').read())
        if mine is None: print('xihdui: README has no xirefined load block'); bad += 1
        for r in OTHERS:
            d = os.path.join(top, r)
            if not os.path.isdir(os.path.join(d, '.git')): continue
            theirs = load_block(git(d, 'show', 'main:README.md', raw=True))
            if theirs is None: print(f'{r}: README has no xirefined load block'); bad += 1
            elif mine is not None and theirs != mine: print(f'{r}: README\'s load block is not xihdui\'s'); bad += 1
    print('suite: the shared files are the same' if not bad else f'suite: {bad} differ' + ('' if do == 'check' else 'ed'))
    return 1 if bad and do == 'check' else 0

if __name__ == '__main__': sys.exit(main())
