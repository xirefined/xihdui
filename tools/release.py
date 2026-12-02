"""Before a release: whether main is ready for one, and a rehearsal of it on this PC. It publishes nothing: the release
itself is made on GitHub (Actions, "prepare release", Run workflow: docs/RELEASING.md).
  python tools/release.py            run in the main folder
     1. main is clean, and this is it; the version is the last release's, with change files waiting for the next
        (tools/xiver.py), and the replay gate's stamp is main's code (tools/gatestamp.py): GitHub refuses it otherwise
     2. nothing private: every commit's and tag's e-mail is one that may be public, git's own setting too; no word of
        private.txt (beside the README, never committed: names, one to a line) in any file, and how often in the history
     3. every picture and font recorded; the build, the tests and the replay gate, with only the free fonts too
     4. the rehearsal: the release GitHub would make (tools/xiver.py release) in a throwaway copy of main
        (build/rehearsal), its zips packed there (tools/release.sh, with the bundled Python) and tested as a new player
        gets them (tools/release_test.ps1, Ashita's and Windower's); the copy removed after
  --check           steps 1 and 2 only, and say what would stop it
  --bump B          the release to rehearse, as it will be chosen on GitHub: patch (the default), minor, major or a version
It records nothing: "prepare release" needs the stamp python tools/work.py stamp lands (the same gate and rehearsal,
recorded). Then, on GitHub: push main, and run "prepare release" with the same choice."""
import argparse, os, re, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
REH = os.path.join(root, 'build', 'rehearsal')
OK_MAIL = re.compile(r'@users\.noreply\.github\.com$|^noreply@(anthropic|github)\.com$', re.I)

def run(*a, ok=False, show=False, cwd=root, env=None):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=not show, text=True, encoding='utf-8', errors='replace', env=env)
    if r.returncode and not ok: sys.exit(f"release: {' '.join(map(str, a))} stopped\n{(r.stdout or '')[-2500:]}{(r.stderr or '')[-1500:]}")
    return r
def git(*a): return run('git', *a).stdout.strip()
def xiver(*a, cwd=root, ok=False): return run(sys.executable, '-I', os.path.join(cwd, 'tools', 'xiver.py'), *a, cwd=cwd, ok=ok)

def state():
    bad = []
    if git('rev-parse', '--abbrev-ref', 'HEAD') != 'main': bad.append('not on main: run it in the main folder')
    d = git('status', '--porcelain', '-uno')
    if d: bad.append('changes not committed:\n' + d)
    c = xiver('check', ok=True)
    if c.returncode: bad.append((c.stdout + c.stderr).strip().replace('xiver: ', ''))
    if xiver('pending').stdout.strip() == 'nothing waiting for the next release': bad.append('no change files waiting: nothing to release')
    g = run(sys.executable, '-I', os.path.join(here, 'gatestamp.py'), 'check', ok=True)
    if g.returncode: bad.append(g.stdout.strip().replace('gatestamp: ', ''))
    return xiver('current').stdout.strip(), bad

def private():
    bad, warn = [], []
    mails = {}
    for l in git('log', '--branches', '--tags', '--format=%ae%n%ce').splitlines(): mails[l] = mails.get(l, 0) + 1
    for l in git('for-each-ref', 'refs/tags', '--format=%(taggeremail)').splitlines():
        if l: mails[l.strip('<>')] = mails.get(l.strip('<>'), 0) + 1
    n = sum(c for m, c in mails.items() if not OK_MAIL.search(m))
    if n: bad.append(f'{n} author, committer or tagger entries hold an e-mail that is not a noreply one (not shown here): they would be public')
    mine = run('git', 'config', 'user.email', ok=True).stdout.strip()
    if mine and not OK_MAIL.search(mine): warn.append('git here is set to an e-mail that is not a noreply one: your next commit would hold it (GitHub Desktop: Options, Git)')
    p = os.path.join(root, 'private.txt')
    if not os.path.exists(p): warn.append('no private.txt: your names were not looked for (one to a line; never committed)')
    else:
        for w in [x.strip() for x in open(p, encoding='utf-8') if x.strip()]:
            r = run('git', 'grep', '-lIiF', w, ok=True).stdout.split()
            if r: bad.append(f'a word of private.txt is in {len(r)} file(s): {", ".join(r[:5])}')
            h = run('git', 'log', '--branches', '--tags', '-i', '--oneline', '-G' + re.escape(w), ok=True).stdout.splitlines()
            m = run('git', 'log', '--branches', '--tags', '-i', '--oneline', '-F', '--grep=' + w, ok=True).stdout.splitlines()
            if h or m: warn.append(f'a word of private.txt is in the history: {len(h)} commit(s) changed it, {len(m)} message(s) say it (a word no longer in the files can still be read there)')
    return bad, warn

def unlink(d):
    def ro(f, p, e): os.chmod(p, 0o700); f(p)
    if os.path.isdir(d): shutil.rmtree(d, onerror=ro)
    run('git', 'worktree', 'prune', ok=True)

def rehearse(ver):
    """the release in a throwaway copy of main, packed and tested there"""
    unlink(REH)
    run('git', 'worktree', 'add', '--detach', REH, 'HEAD')      # (no -q: git before 2.24 refuses it)
    try:
        print(xiver('release', ver, cwd=REH).stdout.strip())
        for f in ('local.ps1',):
            if os.path.exists(os.path.join(root, f)): shutil.copy2(os.path.join(root, f), REH)
        py = os.path.join(root, 'build', 'python')
        if not os.path.exists(os.path.join(py, 'python.exe')): run(sys.executable, '-I', os.path.join(here, 'pybundle.py'))
        shutil.copytree(py, os.path.join(REH, 'build', 'python'))
        print('the zips, packed as on GitHub (tools/release.sh)')
        run('wsl', '-e', 'bash', 'tools/release.sh', cwd=REH)
        env = {k: v for k, v in os.environ.items() if k != 'XI_VERSION'}
        for w in ([], ['-Windower']):
            print('the zip' + (" (Windower's)" if w else '') + ', unpacked and built as a new player would')
            t = run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(REH, 'tools', 'release_test.ps1'), *w,
                    '-Compare', os.path.join(root, 'fonts', 'out', 'free', 'xh_textures.txt'), ok=True, cwd=REH, env=env)   # (held to the free-fonts build just made)
            if t.returncode or 'release test passed' not in t.stdout: sys.exit('release: the release test failed\n' + t.stdout[-2500:] + t.stderr[-800:])
        out = os.path.join(REH, 'build', 'release')
        return [(f, os.path.getsize(os.path.join(out, f))) for f in sorted(os.listdir(out)) if f.endswith('.zip')], xiver('notes', ver, cwd=REH).stdout
    finally:
        run('git', 'worktree', 'remove', '--force', REH, ok=True); unlink(REH)

def main():
    ap = argparse.ArgumentParser(description='Whether main is ready for a release, and a rehearsal of it (publishes nothing).')
    ap.add_argument('--check', action='store_true'); ap.add_argument('--bump', default='patch')
    a = ap.parse_args()
    cur, bad = state()
    b, warn = private(); bad += b
    for w in warn: print('NOTE ', w)
    for x in bad: print('STOP ', x)
    if bad: return 1
    ver = xiver('next', a.bump).stdout.strip()
    print(f'xihdui {cur} -> {ver}: nothing in the way')
    if a.check: return 0
    commit = git('rev-parse', 'HEAD')
    print('the build, the tests and the replay gate, with only the free fonts too (some minutes)')
    g = run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(root, 'fonts', 'build_all.ps1'), '-Free', ok=True)
    if g.returncode or 'no region changed' not in g.stdout: sys.exit('release: the gate stopped\n' + g.stdout[-2500:] + g.stderr[-800:])
    print('  ' + [l for l in g.stdout.splitlines() if l.startswith('regress:') and 'replays' in l][-1])
    zips, notes = rehearse(ver)
    if git('rev-parse', 'HEAD') != commit: sys.exit('release: main moved on during the rehearsal: run it again')
    print('\nthe rehearsal passed: ' + ', '.join(f'{z} ({n / 1e6:.1f} MB)' for z, n in zips))
    print(f'\n{ver}\'s notes will read:\n\n{notes}')
    print(f'\nTo release: the stamp "prepare release" needs (python tools/work.py new gate, then there: python tools/work.py stamp), '
          f'push main, then on GitHub: Actions, "prepare release", Run workflow on main, "{a.bump}".')
    return 0

if __name__ == '__main__': sys.exit(main())
