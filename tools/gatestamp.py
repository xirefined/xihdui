"""The replay gate's stamp: the code the gate last passed on, committed, so that a release made on GitHub (where the gate
can't run: it needs Windows, Direct3D and the game's files) is refused for code the gate never saw.
  python tools/gatestamp.py write --result "<the gate's summary>" [--free] [--rehearsed "<what was rehearsed>"]
                                       tools/gate-stamp.txt written for HEAD's code (tools/work.py land does it, after
                                       a passing gate; the tree must be as committed). --free: the gate ran with only the
                                       free fonts too; --rehearsed: the release was rehearsed on this code (its zips
                                       built and tested as a new player gets them: tools/release.py). tools/work.py
                                       stamp records both
  python tools/gatestamp.py check [REV] [--release]
                                       exit 0 when REV's code (HEAD's) is the stamp's, else 1 and why: release.yml runs
                                       it on every tag. --release: and the stamp records the free fonts' gate and a
                                       rehearsal, the configuration a new player runs: the "prepare release" workflow
                                       runs that first
  python tools/gatestamp.py digest [REV]
The code: every committed file but the docs (*.md), changes/, .github/, LICENSE and the stamp itself; in the addon's
entries the version line counts without its number (a release changes only that, and needs no gate again). Runs on
Python 3 with git, on Windows or Linux: the digest is of what git holds, so it is the same on both."""
import datetime, hashlib, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAMP = 'tools/gate-stamp.txt'
VLINE = re.compile(rb"^([ \t]*_?addon\.version[ \t]*=[ \t]*')([^']*)(')", re.M)

def git(*a, raw=False):
    r = subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True)
    if r.returncode: sys.exit(f"gatestamp: git {' '.join(a)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout if raw else r.stdout.decode('utf-8', 'replace')

def gated(path):
    return not (path.lower().endswith('.md') or path.startswith(('changes/', '.github/')) or path in ('LICENSE', STAMP))

def digest(rev='HEAD'):
    h = hashlib.sha256(); entries = []
    for l in git('ls-tree', '-r', '-z', rev, raw=True).split(b'\0'):
        if not l: continue
        meta, path = l.split(b'\t', 1); mode, kind, sha = meta.split(b' '); p = path.decode('utf-8', 'replace')
        if kind != b'blob' or not gated(p): continue
        if p.startswith(('addon/', 'windower/')) and p.endswith('.lua'): entries.append((p, sha))
        else: h.update(b'%s %s %s\n' % (mode, sha, path))
    for p, sha in entries:                    # (the Lua whose version line is blanked: an entry's version is a release's)
        body = VLINE.sub(rb'\1\3', git('cat-file', 'blob', sha.decode(), raw=True))
        h.update(b'lua %s %s\n' % (hashlib.sha256(body).hexdigest().encode(), p.encode('utf-8')))
    return h.hexdigest()

def read_stamp(rev):
    r = subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:{STAMP}'], capture_output=True)
    if r.returncode: return None
    return dict(l.split(' ', 1) for l in r.stdout.decode('utf-8', 'replace').replace('\r\n', '\n').split('\n') if l and not l.startswith('#') and ' ' in l)

def write(result, free=False, rehearsed=None):
    if git('status', '--porcelain', '-uno').strip(): sys.exit('gatestamp: the tree has changes not committed: the gate ran on code not committed')
    head = git('rev-parse', '--short', 'HEAD').strip()
    open(os.path.join(ROOT, STAMP), 'w', encoding='utf-8', newline='\n').write(
        '# The replay gate passed on this code (tools/gatestamp.py). A release made on GitHub needs its code to be this.\n'
        f'digest {digest()}\ncommit {head}\ndate {datetime.date.today().isoformat()}\nresult {result.strip()}\n'
        + ('free yes\n' if free else '') + (f'rehearsed {rehearsed.strip()}\n' if rehearsed else ''))

def check(rev, release=False):
    s = read_stamp(rev)
    if not s or 'digest' not in s:
        return f'no {STAMP} at {rev}: the replay gate has never been recorded as passed'
    d = digest(rev)
    if s['digest'].strip() != d:
        what = ''
        if s.get('commit') and subprocess.run(['git', '-C', ROOT, 'cat-file', '-e', s['commit'].strip() + '^{commit}'], capture_output=True).returncode == 0:
            def body(r, f):
                b = subprocess.run(['git', '-C', ROOT, 'show', f'{r}:{f}'], capture_output=True)
                return VLINE.sub(rb'\1\3', b.stdout) if b.returncode == 0 else None
            ch = [f for f in git('diff', '--name-only', s['commit'].strip(), rev).splitlines()   # (not an entry whose version alone changed)
                  if gated(f) and body(s['commit'].strip(), f) != body(rev, f)]
            what = f' ({len(ch)} file(s) changed since {s["commit"].strip()}: {", ".join(ch[:6])})' if ch else ''
        return (f'the code at {rev} is not what the replay gate last passed on{what}: the maintainer runs the gate on it'
                ' (python tools/work.py new gate, then there: python tools/work.py stamp) and pushes main')
    if release and (s.get('free', '').strip() != 'yes' or not s.get('rehearsed', '').strip()):
        # (a landing's stamp is the gate with the maintainer's fonts: a release needs a new player's too)
        return (f'the stamp at {rev} has no ' + ' and no '.join(w for w, ok in (('gate with only the free fonts', s.get('free', '').strip() == 'yes'),
                                                                                ('rehearsal of the release', s.get('rehearsed', '').strip())) if not ok)
                + ': the maintainer runs them on this code (python tools/work.py new gate, then there: python tools/work.py stamp) and pushes main')
    return None

def main(a):
    if not a or a[0] not in ('write', 'check', 'digest'): print(__doc__); return 2
    if a[0] == 'digest': print(digest(a[1] if len(a) > 1 else 'HEAD')); return 0
    if a[0] == 'write':
        if '--result' not in a: sys.exit('gatestamp: write --result "<the gate\'s summary line>" [--free] [--rehearsed "<what>"]')
        write(a[a.index('--result') + 1], '--free' in a, a[a.index('--rehearsed') + 1] if '--rehearsed' in a else None)
        print(f'{STAMP}: {digest()[:12]}'); return 0
    pos = [x for x in a[1:] if not x.startswith('--')]
    rev = pos[0] if pos else 'HEAD'; why = check(rev, '--release' in a)
    if why: print(('::error::' if os.environ.get('GITHUB_ACTIONS') else 'gatestamp: ') + why); return 1
    s = read_stamp(rev); print(f'the replay gate passed on this code ({s.get("date", "?").strip()}, at {s.get("commit", "?").strip()}): {s.get("result", "").strip()}'
                               + (f'; with only the free fonts too; rehearsed: {s["rehearsed"].strip()}' if '--release' in a else ''))
    return 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
