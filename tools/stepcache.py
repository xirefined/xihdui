"""Each step of the build done once, wherever it was done: its results kept with what it read, and used again when none of that
has changed. A developer's only (in a git checkout): the cache is in the repository's own .git folder (xihdui-cache), so every
working copy shares it, and both builds of the gate (your fonts, the free ones). A player's build has none.

A step is run through this file, which notes every file it opens (its own scripts included), looks for or lists, and what it
writes. The key is the script and its arguments; an entry is right when every file it read is what it was. Paths in the work
folder and in the repo are kept as such, so an entry made in one copy serves another. Fonts are opened by Pillow's own code,
which is not seen here: the chosen fonts (XIHDUI_FONTS) are part of the key, by their contents, for a step that asks for them, and
so is any file named in the arguments.
XIHDUI_CACHE=off: none. XIHDUI_CACHE=check: every hit is run all the same, and stops the build when the result differs.
usage (by build.py): stepcache.py <log> <script> [args]"""
import hashlib, json, os, re, shutil, subprocess, sys, time

LIMIT = 6 << 30                                   # (bytes kept; the least lately used go first)
NEVER = ('assetaudit.py',)                        # (it judges the whole repository)
VERSION = 4

def names(d):
    """what a folder holds, its scripts aside (Python lists a script's folder for each import: one more script there is no change,
    and one a step runs is among what it read)"""
    return sorted(n for n in os.listdir(d) if not n.endswith('.py') and n != '__pycache__')

def digest(p):
    h = hashlib.blake2b(digest_size=16)
    with open(p, 'rb') as f:
        if p.lower().endswith('.py'): h.update(f.read().replace(b'\r\n', b'\n'))   # (git gives some copies other line endings)
        else:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

# --- running a step, and noting what it touches ----------------------------------------------------------------------
def record(log, script, args):
    reads, writes, looked, listed, inplace = set(), set(), {}, {}, {}
    base = os.path.normcase(os.path.abspath(sys.prefix)); on = [True]
    def keep(p):
        if not isinstance(p, (str, bytes)): return None
        p = os.path.abspath(os.fsdecode(p))
        if os.path.normcase(p).startswith(base + os.sep): return None
        if p.endswith('.pyc'):                    # (a compiled module: its source)
            d, n = os.path.split(p)
            if os.path.basename(d) == '__pycache__': p = os.path.join(os.path.dirname(d), n.split('.')[0] + '.py')
        return p
    def before(q):
        """a file read and then written again: as it was read (it is among what the step was made from)"""
        if q in writes or q not in reads or q in inplace: return
        on[0] = False
        try: inplace[q] = digest(q)
        except OSError: pass
        finally: on[0] = True
    def hook(event, a):
        if not on[0]: return
        if event == 'open':
            p, mode, flags = a[0], a[1], a[2]
            q = keep(p)
            if not q: return
            w = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (mode is None and isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR))
            if w: before(q); writes.add(q)
            elif q not in writes: reads.add(q)
        elif event in ('os.listdir', 'os.scandir'):
            q = keep(a[0]) if a and a[0] else None
            if q and q not in listed and os.path.isdir(q):
                on[0] = False
                try: listed[q] = names(q)
                finally: on[0] = True
        elif event == 'os.rename':
            q = keep(a[1])
            if q: before(q); writes.add(q)
    sys.argv = [script] + args
    real = os.path.exists, os.path.isfile
    def ask(f):
        def g(p):
            r = f(p); q = keep(p)
            if q and q not in writes: looked.setdefault(q, bool(r))
            return r
        return g
    os.path.exists, os.path.isfile = ask(real[0]), ask(real[1])
    sys.addaudithook(hook)
    import runpy
    try: runpy.run_path(script, run_name='__main__')
    finally:
        on[0] = False
        json.dump(dict(reads=sorted(reads - writes), writes=sorted(writes), looked=looked, listed=listed, inplace=inplace), open(log, 'w', encoding='utf-8'))

# --- the cache -------------------------------------------------------------------------------------------------------
class Cache:
    def __init__(s, root, work, fonts):
        s.root, s.work, s.hits, s.made, s.saved = os.path.abspath(root), os.path.abspath(work), 0, 0, 0.0
        s.mode = os.environ.get('XIHDUI_CACHE', 'on')
        s.dir = None
        g = os.path.join(s.root, '.git')
        if s.mode == 'off' or not os.path.exists(g): return
        r = subprocess.run(['git', '-C', s.root, 'rev-parse', '--git-common-dir'], capture_output=True, text=True)
        if r.returncode: return
        s.dir = os.path.join(os.path.abspath(os.path.join(s.root, r.stdout.strip())), 'xihdui-cache')
        os.makedirs(s.dir, exist_ok=True)
        s.memo = {}
        try: import numpy, PIL; libs = f'{sys.version_info[:3]} {numpy.__version__} {PIL.__version__}'
        except ImportError: libs = str(sys.version_info[:3])
        s.libs = libs
        s.fonts = {k: s.hash(v) if v else None for k, v in sorted(fonts.items())}

    def hash(s, p):
        try: st = os.stat(p)
        except OSError: return None
        k = (os.path.normcase(p), st.st_size, st.st_mtime_ns)
        if k not in s.memo:
            s.memo[k] = digest(p)
        return s.memo[k]
    def rel(s, p):
        p = os.path.abspath(p); n = os.path.normcase(p)
        for mark, d in (('<W>', s.work), ('<R>', s.root)):
            dn = os.path.normcase(d)
            if n == dn or n.startswith(dn + os.sep): return mark + p[len(d):].replace('\\', '/')
        return p
    def real(s, r):
        for mark, d in (('<W>', s.work), ('<R>', s.root)):
            if r.startswith(mark): return os.path.normpath(d + r[len(mark):])
        return r
    def key(s, args, cwd, env):
        parts = [str(VERSION), s.libs]
        for a in map(str, args):
            pre = re.match('(?:[a-z0-9]{2,}:)*', a).group(0); a = a[len(pre):]      # (a file with its mark: "text0:<file>")
            q = a.split('@')[0]; p = q if os.path.isabs(q) else os.path.join(cwd, q)
            isf = len(q) > 2 and os.path.exists(p)
            parts.append(pre + (s.rel(p) if isf or os.path.isabs(q) else q) + a[len(q):])
            # (a font's contents, wherever it is kept; other files are known by what the step reads)
            if isf and q.lower().endswith(('.ttf', '.otf', '.ttc')): parts[-1] = pre + 'font' + str(s.hash(p)) + a[len(q):]
        return hashlib.blake2b('\0'.join(parts).encode(), digest_size=16).hexdigest()

    def good(s, e):
        if e['fonts'] is not None and e['fonts'] != s.fonts: return False
        for r, h in e['reads'].items():
            if s.hash(s.real(r)) != h: return False
        for r, was in e['looked'].items():
            if os.path.exists(s.real(r)) != was: return False
        for r, was in e['listed'].items():
            p = s.real(r)
            if (names(p) if os.path.isdir(p) else None) != was: return False
        return True

    def find(s, k):
        d = os.path.join(s.dir, k)
        if not os.path.isdir(d): return None
        for n in sorted(os.listdir(d), key=lambda n: -os.path.getmtime(os.path.join(d, n))):
            p = os.path.join(d, n, 'entry.json')
            try: e = json.load(open(p, encoding='utf-8'))
            except (OSError, ValueError): continue
            if s.good(e):
                try: os.utime(os.path.join(d, n))
                except OSError: pass
                return os.path.join(d, n), e
        return None

    def put(s, d, e):
        """an entry's files where the step would have written them"""
        for i, r in enumerate(e['writes']):
            p = s.real(r); os.makedirs(os.path.dirname(p), exist_ok=True)
            t = p + '.part'; shutil.copyfile(os.path.join(d, str(i)), t); os.replace(t, p)

    def run(s, args, cwd, env, py):
        """(return code, stdout, stderr) of the script, run or remembered"""
        script = str(args[0]); name = os.path.basename(script)
        if s.dir is None or name in NEVER:
            r = subprocess.run([py, '-I'] + [str(x) for x in args], cwd=cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
            return r.returncode, r.stdout, r.stderr
        k = s.key(args, cwd, env); hit = s.find(k)
        if hit and s.mode != 'check':
            s.put(*hit); s.hits += 1; s.saved += hit[1]['secs']
            return 0, hit[1]['stdout'], ''
        log = os.path.join(s.dir, f'log-{os.getpid()}-{k}'); t = time.time()
        p = script if os.path.isabs(script) else os.path.abspath(os.path.join(cwd, script))
        r = subprocess.run([py, '-I', os.path.abspath(__file__), log, p] + [str(x) for x in args[1:]], cwd=cwd, env=env,
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        secs = time.time() - t; s.made += 1
        try:
            if r.returncode or not os.path.exists(log): return r.returncode, r.stdout, r.stderr
            L = json.load(open(log, encoding='utf-8'))
        finally:
            if os.path.exists(log): os.remove(log)
        if hit:
            for i, w in enumerate(hit[1]['writes']):
                if s.hash(s.real(w)) != s.hash(os.path.join(hit[0], str(i))): return 1, r.stdout, f'the cache was wrong: {name} {w} differs from what was kept ({hit[0]})'
            return r.returncode, r.stdout, r.stderr
        writes = [w for w in L['writes'] if os.path.exists(w)]
        out = os.path.normcase(s.work) + os.sep
        if not writes or any(not os.path.normcase(os.path.abspath(w)).startswith(out) for w in writes): return r.returncode, r.stdout, r.stderr   # (writes elsewhere: not kept)
        reads = {x for x in L['reads'] if os.path.isfile(x) and x not in writes}
        for a in map(str, args[1:]):                 # (a file named in the arguments and read by someone else's code)
            q = a.split('@')[0]; f = q if os.path.isabs(q) else os.path.join(cwd, q)
            if os.path.isfile(f) and f not in writes and os.path.abspath(f) not in writes: reads.add(os.path.abspath(f))
        asks = any(os.path.basename(x) == 'fontroles.py' for x in reads) or 'XIHDUI_FONTS' in open(p, encoding='utf-8', errors='replace').read()
        me = os.path.normcase(os.path.abspath(__file__))
        e = dict(script=name, secs=secs, stdout=r.stdout, fonts=s.fonts if asks else None, writes=[s.rel(w) for w in writes],
                 reads={**{s.rel(x): h for x, h in L['inplace'].items()}, **{s.rel(x): s.hash(x) for x in sorted(reads) if os.path.normcase(x) != me and not x.lower().endswith(('.ttf', '.otf', '.ttc'))}},
                 looked={s.rel(x): v for x, v in L['looked'].items() if x not in writes and os.path.exists(x) == v},
                 listed={s.rel(x): v for x, v in L['listed'].items() if not os.path.normcase(x).startswith(os.path.normcase(s.dir))})
        d = os.path.join(s.dir, k); n = hashlib.blake2b(json.dumps([e['reads'], e['fonts'], e['looked'], e['listed']], sort_keys=True).encode(), digest_size=8).hexdigest()
        t2 = os.path.join(s.dir, f'part-{os.getpid()}-{n}'); os.makedirs(t2, exist_ok=True)
        for i, w in enumerate(writes): shutil.copyfile(w, os.path.join(t2, str(i)))
        json.dump(e, open(os.path.join(t2, 'entry.json'), 'w', encoding='utf-8'))
        os.makedirs(d, exist_ok=True)
        try: os.rename(t2, os.path.join(d, n))
        except OSError: shutil.rmtree(t2, ignore_errors=True)      # (another build put it there first)
        return r.returncode, r.stdout, r.stderr

    def trim(s):
        if s.dir is None: return
        es, total = [], 0
        for k in os.listdir(s.dir):
            if k.startswith('_'): continue                        # (tools\\native.py's and the gate's)
            kd = os.path.join(s.dir, k)
            if k.startswith(('part-', 'log-')) and time.time() - os.path.getmtime(kd) > 86400:
                shutil.rmtree(kd, ignore_errors=True) if os.path.isdir(kd) else os.remove(kd); continue
            if not os.path.isdir(kd) or k.startswith('part-'): continue
            for n in os.listdir(kd):
                d = os.path.join(kd, n); sz = sum(x.stat().st_size for x in os.scandir(d)); es.append((os.path.getmtime(d), sz, d)); total += sz
        for _, sz, d in sorted(es):
            if total <= LIMIT: break
            shutil.rmtree(d, ignore_errors=True); total -= sz

if __name__ == '__main__': record(sys.argv[1], sys.argv[2], sys.argv[3:])
