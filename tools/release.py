"""A release, from main as it stands to a zip ready to publish (it publishes nothing):
  python tools/release.py            run in the main folder
     1. main is clean, and this is it; its version is a release's (made by tools/work.py release: three numbers, not a
        build's four), the changelog's newest, nothing under "## Unreleased", and not yet tagged
     2. nothing private: every commit's and tag's e-mail is one that may be public, git's own setting too; no word of
        private.txt (beside the README, never committed: names, one to a line) in any file, and how often in the history
     3. every picture and font recorded; the build, the tests and the replay gate, with only the free fonts too
     4. the zip (tools/release.sh, with the bundled Python) and tools/release_test.ps1 on it, as a new player gets it
     5. build/release: the zip, its sha256, and the notes (the changelog since the last release, the known issues)
  --check       steps 1 and 2 only, and say what would stop it
  --since X     the notes from after version X (default: the newest v tag on main)
  --first       the notes of a first release: what xihdui is, rather than every change
Then you tag and publish: it prints the commands."""
import argparse, datetime, glob, hashlib, os, re, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
OUT = os.path.join(root, 'build', 'release')
OK_MAIL = re.compile(r'@users\.noreply\.github\.com$|^noreply@(anthropic|github)\.com$', re.I)

def run(*a, ok=False, show=False):
    r = subprocess.run([str(x) for x in a], cwd=root, capture_output=not show, text=True, encoding='utf-8', errors='replace')
    if r.returncode and not ok: sys.exit(f"release: {' '.join(map(str, a))} stopped\n{(r.stdout or '')[-2500:]}{(r.stderr or '')[-1500:]}")
    return r
def git(*a): return run('git', *a).stdout.strip()
def rd(p): return open(os.path.join(root, p), encoding='utf-8', newline='').read().replace('\r\n', '\n')
def key(v): return tuple(int(x) for x in v.split('.'))

def sections():
    """[(version, date, text)] of the changelog, newest first"""
    out = []
    for m in re.finditer(r'^## (\d+(?:\.\d+)+)(?: \(([\d-]+)\))?\n(.*?)(?=^## |\Z)', rd('CHANGELOG.md'), re.M | re.S):
        out.append((m.group(1), m.group(2), m.group(3).strip()))
    return out

def state():
    bad = []
    if git('rev-parse', '--abbrev-ref', 'HEAD') != 'main': bad.append('not on main: run it in the main folder')
    d = git('status', '--porcelain', '-uno')
    if d: bad.append('changes not committed:\n' + d)
    ver = re.search(r"addon\.version\s*=\s*'([\d.]+)'", rd('addon/xihdui.lua')).group(1)
    if not re.fullmatch(r'\d+\.\d+\.\d+', ver): bad.append(f'{ver} is a build, not a release: make one first (python tools/work.py release, in a copy)')
    if re.search(r'^## Unreleased\n\s*- ', rd('CHANGELOG.md'), re.M): bad.append('lines under "## Unreleased" in CHANGELOG.md: make the release first (python tools/work.py release)')
    s = sections()
    if not s or s[0][0] != ver: bad.append(f'the changelog\'s newest is {s[0][0] if s else "none"}, the addon\'s {ver}')
    if git('tag', '-l', 'v' + ver): bad.append(f'v{ver} is tagged already: make the next release first (python tools/work.py release)')
    if glob.glob(os.path.join(root, 'changes', '*.md')) and [f for f in os.listdir(os.path.join(root, 'changes')) if f.lower() != 'readme.md' and f.endswith('.md')]:
        bad.append('changes\\ holds lines that never landed')
    return ver, bad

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

def notes(ver, since, first):
    s = sections(); known = re.search(r'^## Known issues\n(.*?)(?=^## |\Z)', rd('ROADMAP.md'), re.M | re.S)
    new = [x for x in s if not since or key(x[0]) > key(since)]
    t = []
    if first:
        what = re.search(r'^## What you get\n(.*?)(?=^## )', rd('README.md'), re.M | re.S)
        t += [f'A first preview of xihdui ({ver}), for testing. It is not finished, and reports are what it is for.', '', '### What you get', '', what.group(1).strip() if what else '', '']
    else:
        t += [f'### {v}' + (f' ({d})' if d else '') + f'\n\n{x}\n' for v, d, x in new if not all(l.startswith('- For contributors') for l in x.splitlines() if l.startswith('- '))]
    t += ['### Installing', '', 'Download `xihdui-%s.zip` below (not "Source code"), extract it into your Ashita folder, run `addons\\xihdui\\build.cmd`, then' % ver,
          '`/addon load xihdui` in game. It brings its own Python and free fonts. Updating: extract over the old folder, and run `build.cmd` again.', '',
          'On Windower 4: `xihdui-%s-windower.zip`, extracted into your Windower folder, then `build.cmd` the same way and `//lua load xihdui`.' % ver, '']
    if known: t += ['### Known issues', '', known.group(1).strip(), '']
    t += ['### Reporting', '', 'Type `/xh report` and paste it into a [new issue](https://github.com/xirefined/xihdui/issues/new/choose).', '']
    return '\n'.join(t), len(new)

def main():
    ap = argparse.ArgumentParser(description='A zip ready to publish, from main (publishes nothing).')
    ap.add_argument('--check', action='store_true'); ap.add_argument('--since'); ap.add_argument('--first', action='store_true')
    a = ap.parse_args()
    ver, bad = state(); commit = git('rev-parse', 'HEAD')
    b, warn = private(); bad += b
    for w in warn: print('NOTE ', w)
    for x in bad: print('STOP ', x)
    if bad: return 1
    print(f'xihdui {ver}: nothing in the way')
    if a.check: return 0
    tags = [t[1:] for t in git('tag', '--merged', 'main', '-l', 'v*').split() if re.fullmatch(r'v\d+(\.\d+)+', t)]
    since = a.since or (max(tags, key=key) if tags else None)
    text, n = notes(ver, since, a.first)
    print('notes: ' + ('a first release' if a.first else f'{n} version(s) since {since or "the start"}'))
    print('the build, the tests and the replay gate (some minutes)')
    g = run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(root, 'fonts', 'build_all.ps1'), '-Free', ok=True)
    if g.returncode or 'no region changed' not in g.stdout: sys.exit('release: the gate stopped\n' + g.stdout[-2500:] + g.stderr[-800:])
    print('  ' + [l for l in g.stdout.splitlines() if l.startswith('regress:') and 'replays' in l][-1])
    if not os.path.exists(os.path.join(root, 'build', 'python', 'python.exe')): run(sys.executable, '-I', os.path.join(here, 'pybundle.py'))
    run('wsl', '-e', 'bash', 'tools/release.sh')
    z = os.path.join(OUT, f'xihdui-{ver}.zip')
    print('the zip, unpacked and built as a new player would')
    if git('rev-parse', 'HEAD') != commit: sys.exit('release: main moved on before the zip was packed: run it again')
    t = run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(here, 'release_test.ps1'), ok=True)
    if t.returncode or 'release test passed' not in t.stdout: sys.exit('release: the release test failed\n' + t.stdout[-2500:] + t.stderr[-800:])
    print('Windower\'s zip, the same way')
    t = run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(here, 'release_test.ps1'), '-Windower', ok=True)
    if t.returncode or 'release test passed' not in t.stdout: sys.exit('release: the release test of Windower\'s zip failed\n' + t.stdout[-2500:] + t.stderr[-800:])
    if git('status', '--porcelain', '-uno'): sys.exit('release: the build changed files that are committed:\n' + git('status', '--porcelain', '-uno'))
    h = hashlib.sha256(open(z, 'rb').read()).hexdigest()
    open(z + '.sha256', 'w', newline='\n').write(f'{h}  xihdui-{ver}.zip\n')
    zw = os.path.join(OUT, f'xihdui-{ver}-windower.zip')
    hw = hashlib.sha256(open(zw, 'rb').read()).hexdigest()
    open(zw + '.sha256', 'w', newline='\n').write(f'{hw}  xihdui-{ver}-windower.zip\n')
    np = os.path.join(OUT, f'notes-{ver}.md')
    open(np, 'w', encoding='utf-8', newline='\n').write(text + f'\nsha256 of the zip: `{h}`\nsha256 of Windower\'s zip: `{hw}`\n')
    print(f'\nready: {z} ({os.path.getsize(z) / 1e6:.1f} MB)\n       {zw} ({os.path.getsize(zw) / 1e6:.1f} MB)\n       {z}.sha256, {zw}.sha256\n       {np}')
    # (the tag on its own: GitHub starts no workflow for a push of more than three tags, and GitHub Desktop pushes
    # every annotated tag on main along with it)
    print(f'\nTo publish:\n  git tag -a v{ver} -m "xihdui {ver}" {commit[:10]}\n  git push origin main\n  git push origin v{ver}\n'
          '  pushing the tag makes the GitHub release (.github/workflows/release.yml packs the zips there, with these notes);\n'
          '  the files above are this PC\'s copies, to compare with')
    return 0

if __name__ == '__main__': sys.exit(main())
