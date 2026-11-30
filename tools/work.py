"""Each change in its own copy of the repo, and one way onto main: so two people (or two sessions) never edit the same
files, and nothing waits on someone else's unfinished work.
  python tools/work.py new <name>     a copy on its own branch beside the repo (..\\xihdui-work\\<name>), with the built files
                                      and the gate's captures, so builds there are quick. Work, build and commit there
  python tools/work.py list           the copies, and what each holds
  python tools/work.py land           (in a copy) onto main: main's newest merged in, every check, the changes\\ files'
                                      lines added under the changelog's "## Unreleased", the next build number (0.17.20.3
                                      after 0.17.20.2: the last release and a fourth number), ASSETS.md's tables written,
                                      main moved on. A landing is not a release: players get versions only from release
        --no-notes                    nothing a player would notice (no changes\\ file, no new build number)
        --quick                       without the build and the replay gate (docs only: refused if code or art changed)
        --dry-run                     everything but moving main
        --wait 60                     up to an hour for the main folder to be free, starting again if main moves on
        --as-me                       commit as this shell's own git identity, even where main's commits have another
  python tools/work.py release       (in a copy holding nothing else, when the maintainer says) a release onto main: the
                                      changelog's "## Unreleased" becomes "## <version> (<date>)", the version is set
                                      (0.17.21 after 0.17.20.x), every check, main moved on; then tools/release.py packs it
        --minor                       0.18.0 rather than 0.17.21     --major  1.0.0     --version 0.18.0   this one
  python tools/work.py done <name>    the copy and its branch removed (only once its work is on main)
A change says what it does in a file of its own, changes\\<anything>.md: the changelog's lines, as they will read.
How a release is made, and why versions come only from releases: docs\\RELEASING.md.
The main folder is never edited: it only takes what lands, and a landing stops if someone has.
A landing (a dry run too: it merges) commits only as the author and committer main's newest commit has, unless --as-me: a
shell that forgot to set its identity (GIT_AUTHOR_* and GIT_COMMITTER_*) never commits as someone else."""
import argparse, datetime, glob, hashlib, json, os, re, shutil, stat, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
OUT = os.path.join('fonts', 'out')
REG = os.path.join(OUT, 'regress')
MANIFEST = os.path.join(OUT, 'regress', 'taken.json')      # (the gate's approved images as they were when the copy was made)
TABLES = re.compile(r'(<!-- (\w+) table: written by [^\n]*-->\n).*?(<!-- end of \2 table -->)', re.S)

def die(s): sys.exit('work: ' + s)
def run(*a, cwd=root, ok=False, quiet=True):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=quiet, text=True, encoding='utf-8', errors='replace')
    if r.returncode and not ok: die(f"{' '.join(map(str, a))}\n{(r.stdout or '')[-2500:]}{(r.stderr or '')[-1500:]}")
    return r
def git(*a, cwd=root, ok=False):
    r = run('git', *a, cwd=cwd, ok=ok)
    return r.stdout.strip() if not ok else r
def rd(p): return open(p, encoding='utf-8', newline='').read()
def wr(p, s): open(p, 'w', encoding='utf-8', newline='').write(s)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def same(a, b): return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))

def trees():
    out, cur = [], {}
    for l in git('worktree', 'list', '--porcelain').splitlines() + ['']:
        if not l:
            if cur: out.append(cur)
            cur = {}
        else:
            k, _, v = l.partition(' '); cur[k] = v
    return out
def main_folder():
    for t in trees():
        if t.get('branch') == 'refs/heads/main': return os.path.abspath(t['worktree'])
    die('no folder has main checked out')
def dirty(d): return git('status', '--porcelain', '-uno', cwd=d)

def images(d):
    r = os.path.join(d, REG)
    files = glob.glob(os.path.join(r, 'approved', '*.png')) + [p for p in [os.path.join(r, 'user.cfg')] if os.path.exists(p)]
    return {os.path.relpath(p, r): p for p in files}

def new(a):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', a.name or ''): die('a name of small letters, digits and dashes')
    if a.name in ('main', 'list', 'land'): die('not that name')
    base = main_folder(); dst = os.path.join(os.path.dirname(base), 'xihdui-work', a.name)
    if os.path.exists(dst): die(f'{dst} is there already')
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    git('worktree', 'add', dst, '-b', a.name, 'main', cwd=base)
    # (a file as it is in the main folder keeps its date there, or every build step would look out of date)
    for f in git('ls-files', cwd=dst).splitlines():
        s, t = os.path.join(base, f), os.path.join(dst, f)
        if os.path.exists(s) and os.path.getsize(s) == os.path.getsize(t) and sha(s) == sha(t): shutil.copystat(s, t)
    for f in ('local.ps1',):
        if os.path.exists(os.path.join(base, f)): shutil.copy2(os.path.join(base, f), dst)
    src = os.path.join(base, OUT)
    if os.path.isdir(src):
        shutil.copytree(src, os.path.join(dst, OUT), dirs_exist_ok=True,
                        ignore=lambda d, n: [x for x in n if (same(d, src) and x in ('regress', 'crashes', 'try'))])
        r = os.path.join(base, REG)
        if os.path.isdir(r):
            t = os.path.join(dst, REG); os.makedirs(t, exist_ok=True)
            if os.path.isdir(os.path.join(r, 'approved')): shutil.copytree(os.path.join(r, 'approved'), os.path.join(t, 'approved'))
            if os.path.exists(os.path.join(r, 'user.cfg')): shutil.copy2(os.path.join(r, 'user.cfg'), t)
            # (the captures are only read, and large: shared, not copied)
            if os.path.isdir(os.path.join(r, 'captures')) and os.name == 'nt':
                run('cmd', '/c', 'mklink', '/J', os.path.join(t, 'captures'), os.path.join(r, 'captures'))
            json.dump({k: sha(p) for k, p in images(dst).items()}, open(os.path.join(dst, MANIFEST), 'w'), indent=0)
    for d in ('build/python',):
        if os.path.isdir(os.path.join(base, d)): shutil.copytree(os.path.join(base, d), os.path.join(dst, d), dirs_exist_ok=True)
    print(f'{dst}\n  on branch {a.name}, from main {git("rev-parse", "--short", "main")}. Say what changes in changes\\{a.name}.md; commit; then, there: python tools/work.py land')

def list_(a):
    for t in trees():
        d, b = t['worktree'], t.get('branch', '').replace('refs/heads/', '') or '(none)'
        if not os.path.isdir(d): print(f'{b:20} {d}: gone (git worktree prune)'); continue
        n = git('rev-list', '--count', f'main..{b}') if b not in ('main', '(none)') else '0'
        m = len(dirty(d).splitlines())
        print(f'{b:20} {d}' + (f'  {n} commit(s) not on main' if n != '0' else '') + (f'  {m} file(s) not committed' if m else ''))

def unlink(d):
    """a folder removed, never through a link: the captures' is let go of first"""
    j = os.path.join(d, REG, 'captures')
    if os.path.lexists(j):
        try: os.rmdir(j)                                # (a junction; a real folder with files in it refuses)
        except OSError: die(f'{j} is not a link: look at it, nothing removed')
    def ro(f, p, e): os.chmod(p, stat.S_IWRITE); f(p)
    shutil.rmtree(d, onerror=ro)

def done(a):
    t = next((t for t in trees() if t.get('branch') == 'refs/heads/' + (a.name or '')), None)
    if not t or a.name == 'main': die(f'no copy named {a.name}')
    d = t['worktree']; base = main_folder()
    if same(d, base): die('that is the main folder')
    if os.path.isdir(d):
        if same(d, root): die('not from inside it: run this from the main folder')
        if dirty(d): die(f'{d} has changes not committed')
        stray = [f for f in git('ls-files', '--others', '--exclude-standard', cwd=d).splitlines()]
        if stray and not a.force: die(f'{d} has files never added ({", ".join(stray[:5])}): add them, or --force to lose them')
    if git('rev-list', '--count', f'main..{a.name}') != '0' and not a.force: die(f'{a.name} has commits not on main (--force to lose them)')
    if os.path.isdir(d): unlink(d)
    git('worktree', 'prune', cwd=base); git('branch', '-D', a.name, cwd=base)
    print(f'{a.name} removed')

class Lock:
    """one landing at a time; a landing that died leaves its number, taken over"""
    def __enter__(s):
        s.p = os.path.join(os.path.abspath(os.path.join(root, git('rev-parse', '--git-common-dir'))), 'land.lock')
        for _ in range(720):
            try: fd = os.open(s.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd); return s
            except FileExistsError:
                try: pid = int(open(s.p).read() or 0)
                except (OSError, ValueError): pid = 0
                if pid and not alive(pid): os.remove(s.p); continue
                print(f'another landing is under way (process {pid}); waiting'); time.sleep(5)
        die('another landing never finished')
    def __exit__(s, *e): os.remove(s.p)
def alive(pid):
    if os.name != 'nt':
        try: os.kill(pid, 0); return True
        except OSError: return False
    import ctypes
    k = ctypes.windll.kernel32; h = k.OpenProcess(0x1000, False, pid)
    if not h: return False
    c = ctypes.c_ulong(); k.GetExitCodeProcess(h, ctypes.byref(c)); k.CloseHandle(h); return c.value == 259

def version(d):
    """the addon's version, as numbers: a release's three (0.17.20), or a build's four (0.17.20.3: the 3rd after 0.17.20)"""
    v = re.search(r"addon\.version\s*=\s*'(\d+(?:\.\d+){2,3})'", rd(os.path.join(d, 'addon', 'xihdui.lua')))
    if not v: die("addon.version is not a release's three numbers or a build's four")
    return tuple(int(x) for x in v.group(1).split('.'))
def vstr(v): return '.'.join(map(str, v))
def set_version(ver):
    """the version in both loaders' entries"""
    p = os.path.join(root, 'addon', 'xihdui.lua'); wr(p, re.sub(r"(addon\.version\s*=\s*')[\d.]+'", rf"\g<1>{ver}'", rd(p)))
    p = os.path.join(root, 'windower', 'xihdui', 'xihdui.lua')   # (Windower's entry: the same version)
    if os.path.exists(p): wr(p, re.sub(r"(_addon\.version\s*=\s*')[\d.]+'", rf"\g<1>{ver}'", rd(p)))

def merge_main():
    """main's newest into this branch; the tables in ASSETS.md are written again, so theirs never conflict"""
    if not git('merge', '--no-edit', '-q', 'main', ok=True).returncode: return
    bad = git('diff', '--name-only', '--diff-filter=U').splitlines()
    if bad == ['ASSETS.md']:
        s = rd(os.path.join(root, 'ASSETS.md')); parts = re.split(r'(?ms)^<<<<<<< .*?\n(.*?)^=======\r?\n(.*?)^>>>>>>> [^\n]*\n', s)
        rest = ''.join(p for i, p in enumerate(parts) if i % 3 != 1)          # (main's side of each)
        marks = [m.span() for m in re.finditer(r'(?ms)^<<<<<<< .*?^>>>>>>> [^\n]*\n', s)]
        inside = [m.span() for m in re.finditer(r'(?s)<!-- \w+ table: written by.*?<!-- end of \w+ table -->', s)]
        if all(any(a < x and y < b for a, b in inside) for x, y in marks):
            wr(os.path.join(root, 'ASSETS.md'), rest); git('add', 'ASSETS.md'); git('commit', '-q', '--no-edit'); return
    git('merge', '--abort', ok=True)
    die('main changed the same lines: ' + ', '.join(bad) + '. In this copy: git merge main, settle them, commit, then land again')

def images_in(base):
    """the gate's approved images others have landed since; one approved here and there too has to be looked at again"""
    m = os.path.join(root, MANIFEST)
    if not os.path.exists(m): return
    taken, ours, theirs = json.load(open(m)), images(root), images(base)
    clash = []
    for k in sorted(set(ours) | set(theirs)):
        o, t, w = sha(ours[k]) if k in ours else None, sha(theirs[k]) if k in theirs else None, taken.get(k)
        if o == t: taken[k] = o; continue
        if o == w:                                       # (untouched here: main's)
            p = os.path.join(root, REG, k)
            if t is None: os.remove(p); taken.pop(k, None)
            else: os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copy2(theirs[k], p); taken[k] = t
        elif t != w: clash.append(k)
    if clash: die('the gate\'s image was approved anew here and on main: ' + ', '.join(clash) + f'. Delete {os.path.join(REG, "approved")}\\ those, take main\'s, and look at the gate\'s report again')
    json.dump(taken, open(m, 'w'), indent=0)

def images_out(base):
    m = os.path.join(root, MANIFEST)
    if not os.path.exists(m): return
    taken = json.load(open(m)); n = 0
    for k, p in images(root).items():
        if sha(p) != taken.get(k):
            t = os.path.join(base, REG, k); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(p, t); taken[k] = sha(p); n += 1
    json.dump(taken, open(m, 'w'), indent=0)
    if n: print(f'  {n} approved image(s) of the gate taken to the main folder')

def checks(a, changed):
    print('checks:')
    def step(name, *cmd, cwd=root):
        t = time.time(); run(*cmd, cwd=cwd); print(f'  {name} ({time.time() - t:.0f} s)')
    step('every picture and font recorded', sys.executable, '-I', os.path.join(here, 'assetaudit.py'), 'art', 'fonts')
    step('Python parses', sys.executable, '-m', 'compileall', '-q', 'tools', 'ui', 'fonts')
    if a.quick:
        sh = ['wsl', '-e', 'bash'] if os.name == 'nt' else ['bash']
        step('Lua tests', *sh, 'tests/run.sh'); return
    ps = os.path.join(root, 'fonts', 'build_all.ps1')
    if os.name != 'nt': die('the build and the gate run on Windows')
    t = time.time()
    r = run('powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ps, ok=True)
    log = os.path.join(root, OUT, 'land.log'); wr(log, (r.stdout or '') + (r.stderr or ''))
    if r.returncode: die(f'the build or the gate stopped (all of it: {log})\n' + (r.stdout or '')[-1800:] + (r.stderr or '')[-600:])
    last = [l for l in r.stdout.splitlines() if l.startswith('regress:')]
    if not any('no region changed' in l for l in last): die(f'the replay gate did not run (no captures here?): {log}')
    print(f'  build, tests and replay gate ({time.time() - t:.0f} s): ' + '; '.join(last[-2:]))

UNRELEASED = '## Unreleased'
def changelog():
    p = os.path.join(root, 'CHANGELOG.md'); s = rd(p); nl = '\r\n' if '\r\n' in s else '\n'
    s = s.replace('\r\n', '\n')
    if not s.startswith('# Changelog\n\n'): die('CHANGELOG.md does not start as it should')
    return p, s, nl
def unreleased(s):
    """where "## Unreleased"'s lines are in the changelog (start, end), or None"""
    m = re.search(r'^## Unreleased\n\n?(.*?)(?=^## |\Z)', s, re.M | re.S)
    return (m.start(1), m.end(1)) if m else None
def notes():
    """changes\\*.md into the changelog, at the end of "## Unreleased" (made at the top where there is none)"""
    fs = sorted(f for f in glob.glob(os.path.join(root, 'changes', '*.md')) if os.path.basename(f).lower() != 'readme.md')
    text = '\n'.join(rd(f).replace('\r\n', '\n').strip() for f in fs)
    p, s, nl = changelog(); u = unreleased(s)
    if u:
        a_, b_ = u; kept = s[a_:b_].strip('\n')
        s = s[:a_] + (kept + '\n' if kept else '') + text + '\n\n' + s[b_:]
    else: s = '# Changelog\n\n' + UNRELEASED + '\n\n' + text + '\n\n' + s[len('# Changelog\n\n'):]
    wr(p, s.replace('\n', nl))
    for f in fs: os.remove(f)
def release_notes(ver):
    """"## Unreleased" named for the release"""
    p, s, nl = changelog(); u = unreleased(s)
    if not u or not s[u[0]:u[1]].strip(): die('nothing under "## Unreleased" in CHANGELOG.md: nothing to release')
    s = s.replace(UNRELEASED + '\n', f'## {ver} ({datetime.date.today()})\n', 1)
    wr(p, s.replace('\n', nl))

def change_files():
    fs = [f for f in glob.glob(os.path.join(root, 'changes', '*.md')) if os.path.basename(f).lower() != 'readme.md']
    for f in fs:
        s = rd(f)
        if not s.lstrip().startswith('- '): die(f'changes\\{os.path.basename(f)}: the changelog\'s lines, each starting "- "')
        ctl = [c for c in s.replace('\r\n', '\n') if ord(c) < 32 and c not in '\n\t']   # (a lone carriage return too)
        if ctl: die(f'changes\\{os.path.basename(f)} holds a control character (a path whose backslash was eaten?)')
        if any(l.startswith(('<<<<<<<', '>>>>>>>', '## ')) for l in s.splitlines()): die(f'changes\\{os.path.basename(f)}: only the lines, no heading')
    return fs

TEXT = ('.py', '.lua', '.c', '.h', '.ps1', '.sh', '.cmd', '.md', '.json', '.txt', '.cfg', '.html', '.css', '.js')

def blob(rev, f):
    """a file's bytes at a commit (None where it is not there)"""
    r = subprocess.run(['git', '-C', root, 'show', f'{rev}:{f}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None

def c_string_cut(line):
    r"""a C line whose string does not end on it ("...%s" then a line break: a \n written out by a shell)"""
    t = re.sub(r"'(\\.|[^'\\])'", "''", line)            # (character literals: '"', '\'')
    t = re.sub(r'\\.', '', t)                             # (escapes in strings: \", \\)
    t = re.sub(r'/\*.*?\*/', '', t)                       # (a comment on the line)
    t = t.split('//', 1)[0] if t.count('"') % 2 == 0 or '//' not in t.split('"', 1)[0] else t
    return t.count('"') % 2 == 1 and not line.rstrip().endswith('\\')

def hygiene(changed):
    r"""what an edit by a shell can leave in a file without anyone seeing it: a carriage return or another control
    character inside a line (a backslash eaten: tools\remote.ps1 became "tools" + CR + "emote.ps1"), a tab in a file
    that had none (a \t written out), the file's line endings turned to CRLF in the repository, a C string cut at a
    line's end (a \n written out). Only what this change adds is looked at."""
    bad = []
    # (a file this change renamed or moved: compared with what it was on main, so only its own new lines are looked at)
    was = {}
    for l in git('diff', '-M', '--name-status', 'main...HEAD').splitlines():
        p = l.split('\t')
        if len(p) == 3 and p[0].startswith('R'): was[p[2]] = p[1]
    base = git('merge-base', 'main', 'HEAD')
    for f in changed:
        if not f.lower().endswith(TEXT): continue
        o = was.get(f, f)
        new, old = blob('HEAD', f), blob('main', o)
        if new is None: continue
        if b'\r\n' in new and (old is None or b'\r\n' not in old): bad.append(f'{f}: its line endings are CRLF in the repository now')
        old_tabs = old is not None and b'\t' in old
        what = [f'{base}:{o}', f'HEAD:{f}'] if o != f else ['main...HEAD', '--', f]
        d = subprocess.run(['git', '-C', root, 'diff', '--unified=0', '--no-color'] + what, capture_output=True).stdout.decode('utf-8', 'replace')
        cont = False
        for l in d.split('\n'):
            if not l.startswith('+') or l.startswith('+++'): continue
            l = l[1:]
            if l.endswith('\r'): l = l[:-1]
            ctl = sorted({'%02x' % ord(c) for c in l if ord(c) < 32 and c != '\t'})
            if ctl: bad.append(f'{f}: a control character ({", ".join(ctl)}) in "{l[:60]}"'); continue
            if '\t' in l and not old_tabs and not f.endswith(('.json', '.txt')): bad.append(f'{f}: a tab in "{l.strip()[:60]}" (the file has none)')
            if f.endswith(('.c', '.h')):
                cut = c_string_cut(l)
                if cut and not cont: bad.append(f'{f}: a string cut at the line\'s end: "{l.strip()[:60]}"')
                cont = cut and not cont
    if bad: die('this change holds what a shell edit leaves behind:\n  ' + '\n  '.join(bad[:20]))

def settle(base, a):
    """until the main folder has no changes not committed, for half a minute"""
    global until
    while time.time() < until:
        if not dirty(base):
            time.sleep(a.still)
            if not dirty(base): return
        time.sleep(5)

until = 0
def ident(kind):
    """'name <email>' git would commit with now (AUTHOR or COMMITTER)"""
    return re.sub(r'>.*$', '>', git('var', f'GIT_{kind}_IDENT'))

def same_as_main(a):
    """stops unless this shell commits as main's newest commit does (author and committer), or --as-me"""
    if a.as_me: return
    want = git('log', '-1', '--format=%an <%ae>|%cn <%ce>', 'main').split('|')
    have = [ident('AUTHOR'), ident('COMMITTER')]
    for k, w, h in zip(('author', 'committer'), want, have):
        if w != h: die(f"this shell would commit as {k} {h}, and main's commits are {w}: "
                       'set GIT_AUTHOR_NAME, GIT_AUTHOR_EMAIL, '
                       'GIT_COMMITTER_NAME and GIT_COMMITTER_EMAIL to it first (or land with --as-me to commit as yourself)')

def land(a):
    global until
    same_as_main(a)
    until = time.time() + 60 * a.wait
    b = git('rev-parse', '--abbrev-ref', 'HEAD'); base = main_folder()
    if b in ('main', 'HEAD') or same(root, base): die('land from a copy (python tools/work.py new <name>), not the main folder')
    if dirty(root): die('commit first:\n' + dirty(root))
    stray = [f for f in git('ls-files', '--others', '--exclude-standard').splitlines()]
    if stray: die('files never added: ' + ', '.join(stray[:8]) + ' (git add them, or delete them)')
    while True:
        if landing(a, b, base): return
        if time.time() > until: die('main never stayed still')

def landing(a, b, base):
    """one try; None when main moved on meanwhile and there is time left to try again"""
    with Lock():
        if dirty(base) and a.wait:
            print('the main folder has changes not committed: waiting for them'); settle(base, a)
        if dirty(base): die(f'the main folder has changes not committed, which is never edited: {base}\n{dirty(base)}')
        start = git('rev-parse', 'HEAD')
        merge_main()
        M = git('rev-parse', 'main')
        changed = git('diff', '--name-only', 'main...HEAD').splitlines()
        if a.do == 'release':
            if changed: die('a release is made from a copy that holds nothing else: this one changes ' + ', '.join(changed[:6]))
        elif not changed: images_out(base); die('nothing here that is not on main')   # (images: those a landing cut short left here)
        if any(f in ('CHANGELOG.md',) for f in changed) and not a.changelog: die('CHANGELOG.md is written as it lands: put the lines in changes\\<name>.md')
        if git('diff', 'main...HEAD', '--', 'addon/xihdui.lua') and re.search(r'^[+-]addon\.version', git('diff', 'main...HEAD', '--', 'addon/xihdui.lua'), re.M):
            die('addon.version is set as it lands: put main\'s back')
        fs = change_files()
        hygiene(changed)
        if a.do == 'land' and not fs and not a.no_notes: die('no changes\\*.md: say what changes for a player (or --no-notes)')
        if fs and (a.no_notes or a.do == 'release'): die(('--no-notes' if a.no_notes else 'a release') + ', but there is a changes\\ file')
        code = [f for f in changed if f.startswith(('addon/', 'dll/', 'fonts/', 'ui/', 'tools/')) and not f.endswith('.md') and f not in ('tools/work.py',)]
        if a.quick and code: die('--quick is for docs: this changes ' + ', '.join(code[:6]))
        images_in(base)
        checks(a, changed)
        ready = git('rev-parse', 'HEAD')
        cur = version(root); rel = cur[:3]; title = a.title or b.replace('-', ' ')
        if a.do == 'release':                        # a release: the version is the maintainer's choice, after the last one
            mj, mi, pt = rel
            ver = a.version or (f'{mj + 1}.0.0' if a.major else f'{mj}.{mi + 1}.0' if a.minor else f'{mj}.{mi}.{pt + 1}')
            if not re.fullmatch(r'\d+\.\d+\.\d+', ver): die(f'{ver}: a release is three numbers')
            if tuple(map(int, ver.split('.'))) <= rel: die(f'{ver} is not after {vstr(rel)}')
            title = 'release'
        else:                                        # a landing: the last release and the next build number
            ver = vstr(rel + ((cur[3] if len(cur) > 3 else 0) + 1,))
        new_ver = a.do == 'release' or not a.no_notes
        try:
            if a.do == 'release': release_notes(ver); set_version(ver)
            elif new_ver: notes(); set_version(ver)
            sj = os.path.join(root, OUT, 'assetcheck', 'scores.json')
            if os.path.exists(sj): run(sys.executable, '-I', os.path.join(here, 'asset_table.py'), os.path.join(root, 'ASSETS.md'), sj, vstr(version(root)))
            run(sys.executable, '-I', os.path.join(here, 'assetaudit.py'))
            if dirty(root): git('add', '-u'); git('commit', '-q', '-m', (f'{ver}: {title}' if new_ver else title) + (f'\n\n{a.trailer}' if a.trailer else ''))
        except SystemExit:                                # (what was being written taken back: the copy as it was committed)
            git('reset', '-q', '--hard', ready); raise
        if a.dry_run:
            print(f'a dry run: {ver if new_ver else "no new build number"} is ready on {b}; main is not moved'); git('reset', '-q', '--hard', start); return True
        if dirty(base) and a.wait and git('rev-parse', 'main') == M:
            print('the main folder was edited meanwhile: waiting for it'); settle(base, a)
        if git('rev-parse', 'main') != M or dirty(base):
            git('reset', '-q', '--hard', ready)           # (the version and the changelog are another's now: taken back)
            if a.wait: print('main moved on while this was checked: again'); return None
            die('main moved on, or its folder was edited, while this was checked: land again (--wait <minutes> does)')
        if git('merge', '--ff-only', '-q', b, cwd=base, ok=True).returncode:
            git('reset', '-q', '--hard', ready); die(f'main would not move on: a file in its folder is in the way ({base})')
        images_out(base)
    print(f'landed on main: {git("log", "-1", "--format=%h %s", "main")}\n  install it from the main folder: {os.path.join(base, "fonts", "build_all.ps1")} -Install'
          + ('\n  then, in the main folder: python tools/release.py (the zip, its notes and the tag commands)' if a.do == 'release' else ''))
    return True

def main():
    ap = argparse.ArgumentParser(description='A copy for each change, and one way onto main (the file says more).')
    ap.add_argument('do', choices=['new', 'list', 'land', 'release', 'done']); ap.add_argument('name', nargs='?')
    ap.add_argument('--minor', action='store_true'); ap.add_argument('--major', action='store_true'); ap.add_argument('--version')
    ap.add_argument('--no-notes', action='store_true')
    ap.add_argument('--quick', action='store_true'); ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--title')
    ap.add_argument('--wait', type=int, default=0, help='minutes to wait for the main folder, and try again if main moves on'); ap.add_argument('--still', type=int, default=30, help=argparse.SUPPRESS)
    ap.add_argument('--changelog', action='store_true', help='this change rewrites CHANGELOG.md itself')
    ap.add_argument('--trailer', help='a last line for the landing commit'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--as-me', action='store_true', help="commit as this shell's own git identity, whoever main's commits are by")
    a = ap.parse_args()
    if a.do == 'land' and (a.minor or a.major or a.version): die('a landing gets a build number; versions come from a release (work.py release --minor)')
    if a.do == 'release' and (a.no_notes or a.quick): die('a release runs every check, and is all notes')
    {'new': new, 'list': list_, 'land': land, 'release': land, 'done': done}[a.do](a)

if __name__ == '__main__': main()
