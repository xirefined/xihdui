"""A crash report's xihdui addresses as functions and source lines: each "xihdui-<version>.dll+0x<offset>" (or
Windower's "xihdui-<version>-windower.dll+0x<offset>") in it (the
exception's place and the stack's) looked up in that version's twin with debugging information (dll\\debug\\xihdui-<version>.dll,
made with every build by dll\\build.sh: the same code at the same offsets). A version built before the twins were made is
built again from its commit (the one whose subject starts "<version>:"), and its code checked against the released DLL's.

  python tools/crashmap.py [<report.txt> | latest]     (latest: the newest in the game's addons\\xihdui\\crashes, Ashita's
                                                       or Windower's)
Windower's DLL has its twin from 0.18.0's build on (dll\\debug\\xihdui-<version>-windower.dll); one from before is not
built again here.

Needs WSL's mingw (i686-w64-mingw32-gcc and -addr2line), as the build does."""
import glob, os, re, shutil, struct, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
root = os.path.dirname(here)
from capfile import game, main_root

FLAGS = '-O2 -Wall -msse2 -mfpmath=sse -shared -static-libgcc -g -Wl,--no-insert-timestamp'
SRC = ('xh.c', 'canvas.c', 'uiscale.c', 'crashrec.c')

def stop(s): sys.exit('crashmap: ' + s)

def wsl_path(p):
    p = os.path.abspath(p)
    return '/mnt/%s%s' % (p[0].lower(), p[2:].replace('\\', '/'))

def win_path(p):
    m = re.match(r'^/mnt/([a-z])/(.*)$', p)
    return (m.group(1).upper() + ':\\' + m.group(2).replace('/', '\\')) if m else p

def pe(path):
    """a DLL's image base and its sections: name -> (address, size)"""
    b = open(path, 'rb').read(4096)
    o = struct.unpack_from('<I', b, 0x3c)[0]
    nsec, optsize = struct.unpack_from('<H', b, o + 6)[0], struct.unpack_from('<H', b, o + 20)[0]
    base = struct.unpack_from('<I', b, o + 24 + 28)[0]
    secs, t = {}, o + 24 + optsize
    for i in range(nsec):
        name = b[t + i * 40:t + i * 40 + 8].rstrip(b'\0').decode('latin1')
        size, addr = struct.unpack_from('<II', b, t + i * 40 + 8)
        secs[name] = (addr, size)
    return base, secs

def commit_of(v):
    r = subprocess.run(['git', '-C', main_root(), 'log', '--format=%H %s', 'main'], capture_output=True, text=True)
    for line in r.stdout.splitlines():
        h, _, s = line.partition(' ')
        if s.startswith(v + ':'): return h
    return None

def twin(v, sfx=''):
    """the version's DLL with debugging information (built again from its commit when there is none), and that commit
    (sfx '-windower': Windower's twin, never built again here)"""
    c = commit_of(v)
    for r in (root, main_root()):
        p = os.path.join(r, 'dll', 'debug', 'xihdui-%s%s.dll' % (v, sfx))
        if os.path.exists(p): return p, c
    if sfx: stop('no dll\\debug\\xihdui-%s%s.dll: dll\\build.sh makes Windower\'s twins from 0.18.0 on (build that version again)' % (v, sfx))
    if not c: stop('no dll\\debug\\xihdui-%s.dll, and no commit "%s: ..." on main to build it from' % (v, v))
    print('building %s again from %s, with debugging information...' % (v, c[:7]))
    src = os.path.join(main_root(), 'fonts', 'out', 'crashmap', v)
    if os.path.exists(src): shutil.rmtree(src)
    os.makedirs(src)
    tar = os.path.join(src, 'dll.tar')
    subprocess.run(['git', '-C', main_root(), 'archive', '-o', tar, c, 'dll'], check=True)
    subprocess.run(['tar', '-xf', tar, '-C', src], check=True); os.remove(tar)
    d = os.path.join(src, 'dll'); os.makedirs(os.path.join(d, 'out'), exist_ok=True)
    cmd = 'cd %s && i686-w64-mingw32-gcc %s -o out/xihdui.dll %s' % (wsl_path(d), FLAGS, ' '.join(wsl_path(os.path.join(d, s)) for s in SRC))
    r = subprocess.run(['wsl', '-e', 'bash', '-c', cmd], capture_output=True, text=True)
    built = os.path.join(d, 'out', 'xihdui.dll')
    if r.returncode or not os.path.exists(built): stop('it did not compile:\n' + (r.stdout + r.stderr)[-2000:])
    dst = os.path.join(main_root(), 'dll', 'debug', 'xihdui-%s.dll' % v)
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(built, dst)
    shutil.rmtree(src, ignore_errors=True)
    return dst, c

def released(v, sfx=''):
    for d in (os.path.join(main_root(), 'dll'), os.path.join(game(), 'windower' if sfx else 'ashita', 'addons', 'xihdui')):
        p = os.path.join(d, 'xihdui-%s%s.dll' % (v, sfx))
        if os.path.exists(p): return p

def same_code(dbg, rel):
    """the twin's code where the released DLL's is: the same sections at the same offsets, of the same sizes"""
    _, a = pe(dbg); _, b = pe(rel)
    return all(a.get(s) == b.get(s) for s in ('.text', '.rdata', '.data', '.bss') if s in b)

def source_line(path, line, commit, memo={}):
    m = re.search(r'[\\/]dll[\\/](.+)$', path)
    rel = m.group(1).replace('\\', '/') if m else None
    key = (rel or path, commit)
    if key not in memo:
        text = None
        if commit and rel:
            r = subprocess.run(['git', '-C', main_root(), 'show', '%s:dll/%s' % (commit, rel)], capture_output=True, text=True, errors='replace')
            if not r.returncode: text = r.stdout
        if text is None and os.path.exists(win_path(path)): text = open(win_path(path), encoding='utf-8', errors='replace').read()
        memo[key] = text.splitlines() if text else []
    ls = memo[key]
    return ls[line - 1].strip() if 0 < line <= len(ls) else ''

def report(a):
    if a in (None, 'latest'):
        got = sorted(glob.glob(os.path.join(game(), 'ashita', 'addons', 'xihdui', 'crashes', '*.txt')) +
                     glob.glob(os.path.join(game(), 'windower', 'addons', 'xihdui', 'crashes', '*.txt')), key=os.path.getmtime)
        if not got: stop('no crash reports in the game\'s addons\\xihdui\\crashes')
        return got[-1]
    if not os.path.exists(a): stop('no such file: ' + a)
    return a

def main():
    rep = report(sys.argv[1] if len(sys.argv) > 1 else None)
    text = open(rep, encoding='utf-8', errors='replace').read()
    print(rep); print(text.splitlines()[0] if text else '')
    found = re.findall(r'xihdui-([0-9.]+?)(-windower)?\.dll\+0x([0-9a-fA-F]+)', text)
    if not found: print('no xihdui addresses in it'); return
    by = {}
    for v, sfx, off in found: by.setdefault((v, sfx), []).append(int(off, 16))
    for (v, sfx), offs in by.items():
        dbg, c = twin(v, sfx)
        rel = released(v, sfx)
        if rel and not same_code(dbg, rel): print('WARNING: %s\'s twin is not laid out as the released DLL: the lines below may be wrong' % v)
        base, _ = pe(dbg)
        seen = list(dict.fromkeys(offs))
        # (addr2line -i: per address, the function and place, then each function it was inlined into: one call each, so
        # they are told apart)
        r = subprocess.run(['wsl', '-e', 'bash', '-c', 'for a in %s; do i686-w64-mingw32-addr2line -f -i -C -e %s $a; echo @@; done'
                            % (' '.join('0x%x' % (base + o) for o in seen), wsl_path(dbg))], capture_output=True, text=True)
        if r.returncode: stop('addr2line failed: ' + r.stderr[-500:])
        chunks = r.stdout.split('@@\n')
        print('\nxihdui %s%s (%s, commit %s):' % (v, sfx, os.path.relpath(dbg, main_root()), c[:7] if c else '?'))
        for o, ch in zip(seen, chunks):
            ls = [x for x in ch.splitlines() if x.strip()]
            pairs = [(ls[k], ls[k + 1]) for k in range(0, len(ls) - 1, 2)]
            first = True
            for fn, place in pairs:
                m = re.match(r'^(.*):(\d+)(?: \(discriminator \d+\))?$', place)
                path, line = (m.group(1), int(m.group(2))) if m else (place, 0)
                short = re.sub(r'^.*[\\/]dll[\\/]', '', path).replace('\\', '/')
                code = source_line(path, line, c) if line else ''
                print('  %s %-28s %s:%d%s' % ('+0x%-6x' % o if first else ' ' * 9, fn + ('' if first else ' (inlined)'), short, line,
                                              '\n' + ' ' * 40 + code if code else ''))
                first = False

if __name__ == '__main__':
    main()
