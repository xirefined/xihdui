"""A bug report made a case of the replay gate, in one command: its capture (the zip or the folder, or "latest": your own last
/xh capture) kept with the gate's, the case written into tools\\regress_cases.json, and the capture replayed as it is now, to look at.

  python tools/newcase.py <zip | folder | latest> --name <case> --why "<what was wrong>" [--box x0,y0,x1,y1 [--region <name>]]
                          [--set key=value ...] [--replace]

--box: the part of the screen to compare, in the pixels of the replayed picture (its path is printed: look at it, then run this
again with the box and --replace). Without one the whole screen is compared, an eighth of the size: broad changes only.
--set: a setting the bug needs, as the replayer takes it (tools\\regress.py CFG; "/xh report" says what the reporter had).
Make the case before the fix: the picture shows the bug. The fixed build's picture then waits for approval (tools\\review.py).
The capture is game content and may show someone's chat: it stays in fonts\\out, never committed. Name and why are committed."""
import argparse, glob, json, os, re, shutil, sys, tempfile, zipfile

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
root = os.path.dirname(here)
import regress

MOST = 2 << 30                                    # (a zip from someone else: what it may unpack to, and how many files)
FILES = 20000

def stop(s): sys.exit('newcase: ' + s)

def wanted(n):
    """the file's place in the case's folder, or None (only what a capture holds is taken)"""
    n = n.replace('\\', '/')
    m = re.search(r'(?:^|/)(capture\.txt|text\.txt|mcr[\w]*\.dat|tex/[\w.-]+\.tex)$', n, re.I)
    return m.group(1) if m and '..' not in n.split('/') else None

def unpack(p, dst):
    try: z = zipfile.ZipFile(p)
    except zipfile.BadZipFile: stop(f'{p} is not a zip')
    with z:
        fs = [(i, wanted(i.filename)) for i in z.infolist() if not i.is_dir()]
        fs = [(i, w) for i, w in fs if w]
        if sum(i.file_size for i, _ in fs) > MOST or len(fs) > FILES: stop('that zip is far larger than a capture')
        if len([1 for _, w in fs if w.lower() == 'capture.txt']) != 1: stop('a zip of one capture is needed (one capture.txt in it)')
        left = MOST
        for i, w in fs:
            t = os.path.join(dst, *w.split('/')); os.makedirs(os.path.dirname(t), exist_ok=True)
            with z.open(i) as f, open(t, 'wb') as o:
                for b in iter(lambda: f.read(1 << 20), b''):        # (counted as it comes: a zip can lie about sizes)
                    left -= len(b)
                    if left < 0: stop('that zip is far larger than a capture')
                    o.write(b)

def folder(p, dst):
    for d, _, fs in os.walk(p):
        for f in fs:
            w = wanted(os.path.relpath(os.path.join(d, f), p))
            if w:
                t = os.path.join(dst, *w.split('/')); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(os.path.join(d, f), t)

def game():
    g, p = r'C:\Games\FFXI', os.path.join(root, 'local.ps1')
    if os.path.exists(p):
        m = re.search(r"\$game\s*=\s*['\"]([^'\"]+)", open(p, encoding='utf-8-sig').read())
        if m: g = m.group(1)
    return g

def main():
    ap = argparse.ArgumentParser(usage=__doc__.split('\n\n')[1])
    ap.add_argument('capture'); ap.add_argument('--name', required=True); ap.add_argument('--why', required=True)
    ap.add_argument('--box'); ap.add_argument('--region', default='bug'); ap.add_argument('--set', nargs='*', default=[]); ap.add_argument('--replace', action='store_true')
    a = ap.parse_args()
    if not re.fullmatch(r'[a-z0-9]+(_[a-z0-9]+)*', a.name) or a.name.rsplit('_', 1)[-1] in ('default', 'user', *regress.CELLS): stop('a name of small letters, digits and _ (not ending as a cell does)')
    if not re.fullmatch('[a-z0-9]+', a.region): stop('a region name of small letters and digits')
    known = set(regress.CFG.values()) | {'prompt', 'viewhint', 'macros', 'targetrow', 'help', 'scene'}
    for s in a.set:
        if s.split('=')[0] not in known: stop(f'the replayer takes no setting "{s}" (tools\\regress.py CFG lists them)')
    cases = os.path.join(here, 'regress_cases.json')
    text = open(cases, encoding='utf-8', newline='').read()
    was = [c for c in json.loads(text)['cases'] if c['name'] == a.name]
    if was and not a.replace: stop(f'there is a case {a.name} (--replace: make it again)')
    if not was and a.replace: a.replace = False
    if was and not re.search(r'\r?\n  \{"name": "%s"' % a.name, text): stop(f'{a.name} is not written as this writes them: edit tools\\regress_cases.json')

    cap = os.path.join(regress.reg, 'captures', a.name)
    src = a.capture
    if src == 'latest':
        got = glob.glob(os.path.join(game(), 'ashita', 'addons', 'xihdui', 'captures', '*', 'capture.txt'))
        if not got: stop('no capture in addons\\xihdui\\captures (/xh capture in game)')
        src = os.path.dirname(max(got, key=os.path.getmtime)); print('newcase:', src)
    same = os.path.isdir(cap) and os.path.isdir(src) and os.path.samefile(src, cap)
    if not same:
        if os.path.exists(cap) and not was: stop(f'{cap} is there already, for another case')
        if not os.path.exists(src): stop(f'no {src}')
        os.makedirs(os.path.dirname(cap), exist_ok=True)
        with tempfile.TemporaryDirectory(dir=os.path.dirname(cap), prefix='.new-') as t:
            d = os.path.join(t, 'c'); os.makedirs(d)
            folder(src, d) if os.path.isdir(src) else unpack(src, d)
            if not os.path.exists(os.path.join(d, 'capture.txt')): stop('no capture.txt there (give the folder /xh capture named, or its zip)')
            if os.path.exists(cap): os.rename(cap, os.path.join(t, 'old'))
            os.rename(d, cap)

    dlls = sorted(glob.glob(os.path.join(root, 'dll', 'xihdui-*.dll')), key=os.path.getmtime)
    if not dlls or not os.path.exists(os.path.join(root, 'dll', 'replay_cap.exe')): stop('build first: fonts\\build_all.ps1')
    pic = os.path.join(regress.out, 'regress', 'report', f'{a.name}_now.png')
    os.makedirs(os.path.dirname(pic), exist_ok=True); run = os.path.join(regress.reg, 'run'); os.makedirs(run, exist_ok=True)
    bmp = os.path.join(run, a.name + '_newcase.bmp')
    img = regress.replay(dlls[-1], os.path.join(cap, 'capture.txt'), a.set, bmp)
    for f in glob.glob(bmp[:-4] + '*'): os.remove(f)
    h, w = img.shape[:2]
    box = None
    if a.box:
        try: px = [int(v) for v in a.box.split(',')]; x0, y0, x1, y1 = px
        except ValueError: stop('--box x0,y0,x1,y1')
        if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h): stop(f'the box is not on the {w}x{h} screen')
        box = [round(v / regress.K, 1) for v in px]
        from PIL import Image
        Image.fromarray(img[y0:y1, x0:x1]).save(pic[:-4] + '_box.png')
    from PIL import Image
    Image.fromarray(img).save(pic)

    nl = '\r\n' if '\r\n' in text else '\n'
    q = lambda v: json.dumps(v, ensure_ascii=False)
    line = f'  {{"name": {q(a.name)}, "capture": {q(a.name)}, ' + (f'"settings": {q(a.set)}, ' if a.set else '') + f'"why": {q(a.why)}, "regions": {q({a.region: box} if box else {"whole": None})}}}'
    if was: new = re.sub(r'(\r?\n)  \{"name": "%s".*?\}\}(?=,|\r?\n \])' % a.name, lambda m: m.group(1) + line, text, count=1, flags=re.S)
    else:
        i = text.rindex(']'); body = text[:i].rstrip()
        new = body + ',' + nl + line + nl + ' ' + text[i:]
    got = [c for c in json.loads(new)['cases'] if c['name'] == a.name]
    if len(got) != 1 or len(json.loads(new)['cases']) != len(json.loads(text)['cases']) + (not was): stop('could not write the case: edit tools\\regress_cases.json')
    with open(cases, 'w', encoding='utf-8', newline='') as f: f.write(new)
    print(f'newcase: {a.name} {"made again" if was else "added"}; as it is now, {w}x{h}: {pic}' + (f'\n  its box: {pic[:-4]}_box.png' if box else '\n  (no --box: look at it, then run this again with --box x0,y0,x1,y1 --replace)'))
    print('  fix it, build, and approve the fixed picture: python tools/review.py')

if __name__ == '__main__': main()
