"""tools/gatestamp.py's tests, on a throwaway git repo in a temporary folder. python3 tools/test_gatestamp.py:
"gatestamp tests pass", or what failed (exit 1)."""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0
def check(ok, what):
    global fails
    if not ok: fails += 1; print('FAIL ', what)

ENV = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.com', GIT_COMMITTER_NAME='t',
           GIT_COMMITTER_EMAIL='t@example.com', GIT_CONFIG_NOSYSTEM='1', HOME=tempfile.gettempdir())
ENV.pop('GITHUB_ACTIONS', None)
def sh(d, *a):
    return subprocess.run(list(a), cwd=d, capture_output=True, text=True, env=ENV)
def git(d, *a):
    r = sh(d, 'git', '-c', 'core.autocrlf=false', '-c', 'init.defaultBranch=main', *a)
    if r.returncode: raise RuntimeError(f'{a}: {r.stdout}{r.stderr}')
def gs(d, *a): return sh(d, sys.executable, os.path.join(d, 'tools', 'gatestamp.py'), *a)
def put(d, p, s):
    p = os.path.join(d, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='').write(s)
def commit(d, m): git(d, 'add', '-A'); git(d, 'commit', '-q', '-m', m)

def main():
    top = tempfile.mkdtemp(prefix='gatestamp-test-')
    try:
        d = os.path.join(top, 'r'); os.makedirs(os.path.join(d, 'tools'))
        shutil.copy(os.path.join(HERE, 'gatestamp.py'), os.path.join(d, 'tools'))
        git(d, 'init', '-q')
        put(d, 'addon/x.lua', "addon.version   = '1.0.0';\n"); put(d, 'ui/a.py', 'a = 1\n'); commit(d, 'code')
        check(gs(d, 'check').returncode == 1, 'no stamp: refused')
        check(gs(d, 'write', '--result', 'gate passed').returncode == 0, 'write'); commit(d, 'stamp')
        check(gs(d, 'check').returncode == 0, 'a landing\'s stamp: the code is the gate\'s')
        r = gs(d, 'check', 'HEAD', '--release')
        check(r.returncode == 1 and 'free fonts' in r.stdout and 'rehearsal' in r.stdout, 'a landing\'s stamp is no release\'s: ' + r.stdout)
        gs(d, 'write', '--result', 'gate passed', '--free'); commit(d, 'stamp, free')
        r = gs(d, 'check', '--release')
        check(r.returncode == 1 and 'rehearsal' in r.stdout and 'free fonts' not in r.stdout, 'the free fonts without a rehearsal: ' + r.stdout)
        gs(d, 'write', '--result', 'gate passed', '--free', '--rehearsed', '1.0.1: both zips'); commit(d, 'stamp, rehearsed')
        r = gs(d, 'check', 'HEAD', '--release'); check(r.returncode == 0 and 'both zips' in r.stdout, 'a release\'s stamp: ' + r.stdout + r.stderr)
        # (a release changes only the version line and the docs: the stamp still holds)
        put(d, 'addon/x.lua', "addon.version   = '1.0.1';\n"); put(d, 'CHANGELOG.md', '# Changelog\n'); commit(d, 'release')
        check(gs(d, 'check', '--release').returncode == 0, 'the release commit keeps the stamp')
        put(d, 'ui/a.py', 'a = 2\n'); commit(d, 'more code')
        r = gs(d, 'check', '--release'); check(r.returncode == 1 and 'ui/a.py' in r.stdout, 'code changed since: refused, named: ' + r.stdout)
    finally:
        shutil.rmtree(top, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    print('gatestamp tests pass' if not fails else f'\ngatestamp tests: {fails} failed')
    return 1 if fails else 0

if __name__ == '__main__': sys.exit(main())
