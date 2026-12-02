"""Checks that tools\\asset_registry.py accounts for everything, so no picture is used or shipped unrecorded
(docs\\ASSET_RULES.md, "Recording a piece"):
  art       every file in ui\\art and ui\\prompts is in ART (who made it, its licence, the pieces it is in), and every
            picture a piece names as its repo source is there too
  textures  every texture the build replaces is checked by some piece, or listed in UNCHECKED with the reason
  fonts     every font in fonts\\free (a release's free fonts) is in BUNDLED with its sha256, its licence's text beside it
  docs      ASSETS.md's tier table and font table list the registry's pieces (with their tiers) and fonts, no more and
            no fewer (tools\\asset_table.py writes them); every piece with no check says in JUDGED how it is judged
  shared    nothing committed that must not be shared: no game file, DLL, program or log, no font outside fonts\\free,
            and no picture, scan or archive outside ui\\art, ui\\prompts and fonts\\free but those ELSEWHERE names
            (tools\\ci.sh runs it)
Prints each problem and exits 4 when there is one. tools\\release.sh runs art, fonts and docs; tools\\build.py --check runs
textures with the names it packed.
usage: assetaudit.py [art] [fonts] [docs] [shared] [textures name ...]   (no argument: art, fonts and docs)"""
import fnmatch, glob, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.normpath(os.path.join(here, '..'))
sys.path.insert(0, here)
from asset_registry import PIECES, FONTS, ART, UNCHECKED, JUDGED, BUNDLED

IDS = {p['id'] for p in PIECES}

def fonts():
    import hashlib
    d, bad = os.path.join(root, 'fonts', 'free'), []
    want = {b['file']: b for b in BUNDLED}
    for f in sorted(os.listdir(d)):
        if not f.lower().endswith(('.ttf', '.otf', '.ttc')): continue
        if f not in want: bad.append(f'fonts/free/{f}: not in BUNDLED (asset_registry.py)'); continue
        if hashlib.sha256(open(os.path.join(d, f), 'rb').read()).hexdigest() != want[f]['sha256']: bad.append(f'fonts/free/{f}: not the file recorded')
        if not os.path.exists(os.path.join(d, want[f]['text'])): bad.append(f'fonts/free/{f}: its licence ({want[f]["text"]}) is missing')
    bad += [f'fonts/free/{f}: recorded but missing' for f in want if not os.path.exists(os.path.join(d, f))]
    return bad

def art():
    bad = []
    # (a path whose backslash was eaten: ui\art written as a bell)
    for f in glob.glob(os.path.join(root, '**', '*.md'), recursive=True):
        if os.sep + 'out' + os.sep in f: continue
        with open(f, encoding='utf-8', newline='') as h: t = h.read()
        if any(ord(c) < 32 and c not in '\r\n\t' for c in t): bad.append('art: %s holds a control character' % os.path.relpath(f, root))
    files = [os.path.relpath(f, root).replace(os.sep, '/') for d in ('ui/art', 'ui/prompts')
             for f in glob.glob(os.path.join(root, d, '**', '*'), recursive=True) if os.path.isfile(f)]
    for f in sorted(files):
        if not any(fnmatch.fnmatch(f, a['path']) for a in ART):
            bad.append('art: %s is in the repo but not in asset_registry.ART (who made it, its licence, its pieces)' % f)
    for a in ART:
        if not any(fnmatch.fnmatch(f, a['path']) for f in files):
            bad.append('art: ART lists %s, but no such file' % a['path'])
        for i in a['pieces']:
            if i not in IDS: bad.append('art: ART %s names a piece %r that is not in PIECES' % (a['path'], i))
    for p in PIECES:
        for src in re.findall(r'ui\\art\\[\w.\\]+|ui\\prompts', p['repo']):
            s = src.replace('\\', '/')
            hits = [a for a in ART if fnmatch.fnmatch(s, a['path']) or a['path'].startswith(s + '/')]
            if not hits: bad.append('art: piece %r names %s, which ART does not list' % (p['id'], src))
            elif not any(p['id'] in a['pieces'] for a in hits):
                bad.append('art: piece %r uses %s, but ART does not name it among that file\'s pieces' % (p['id'], src))
    return bad

# never committed: the game's files and what is made from them, programs, logs, fonts but the free ones
NEVER = re.compile(r'\.(tex|bin|dat|dll|exe|npz|bmp|log|ttc)$', re.I)
# pictures, scans and archives: only in the art folders (each recorded: art), or here with why
PICTURE = re.compile(r'\.(png|jpe?g|gif|webp|bmp|tga|dds|tiff?|ico|svg|psd|xcf|kra|afphoto|pdf|zip|7z|rar|gz|tgz|xz|bz2|tar)$', re.I)
ART_DIRS = ('ui/art/', 'ui/prompts/', 'fonts/free/')
ELSEWHERE = {
    'captures/*.txt.gz': "the replay gate's shared screens: recorded draws and text runs, no picture of the game (tools/sharecap.py)",
    'research/nameplate_hyphen_atlas.png': "the nameplate font's letters as xihdui's build draws them",
    'research/nameplate_hyphen.png': "a replay's cut: xihdui's nameplate letters over the Target window's background",
}

def shared():
    r = subprocess.run(['git', '-C', root, 'ls-files'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:             # (a working copy made by Windows' git, read from WSL: its .git names a Windows path)
        if os.environ.get('GITHUB_ACTIONS'): return ['shared: not a git checkout: what is committed could not be read']
        print('shared: skipped: git cannot read this checkout here (run it with Windows\' Python, or in the main folder)'); return []
    bad = []
    for f in r.stdout.splitlines():
        if NEVER.search(f): bad.append('shared: %s must not be committed (a game file, program or log)' % f)
        elif re.search(r'\.(ttf|otf)$', f, re.I) and not f.startswith('fonts/free/'): bad.append('shared: %s: a font outside fonts/free' % f)
        elif PICTURE.search(f) and not f.startswith(ART_DIRS) and not any(fnmatch.fnmatch(f, p) for p in ELSEWHERE):
            bad.append('shared: %s: a picture, scan or archive outside ui/art, ui/prompts and fonts/free (one that may be '
                       'shared goes in ELSEWHERE, tools/assetaudit.py, with why)' % f)
    for p in ELSEWHERE:
        if not any(fnmatch.fnmatch(f, p) for f in r.stdout.splitlines()): bad.append('shared: ELSEWHERE names %s, but no such file' % p)
    return bad

def judged():
    return ['judged: piece %r has no check and JUDGED does not say how it is judged' % p['id']
            for p in PIECES if not p['check'] and p['id'] not in JUDGED]

def textures(names):
    checked = {c[0] for p in PIECES for c in (p['check'] or [])}
    bad = []
    for n in sorted(set(names)):
        base = n[:-2] if n.endswith('_u') else n          # (a texture's uncompressed copy gets the same picture)
        if base not in checked and base not in UNCHECKED:
            bad.append('textures: the build replaces %s, but no piece checks it and UNCHECKED does not say why' % base)
    return bad

def docs():
    text = open(os.path.join(root, 'ASSETS.md'), encoding='utf-8').read()
    bad = []
    tier = text.split('<!-- tier table: written by tools\\asset_table.py -->')[1].split('<!-- end of tier table -->')[0]
    rows = set(re.findall(r'^\| ([SABCDF]) \| (.+?) \|', tier, re.M))
    want = {(p['tier'], p['piece'].replace('|', '/')) for p in PIECES}
    for t, piece in sorted(want - rows): bad.append('docs: ASSETS.md\'s tier table lacks %s (tier %s)' % (piece, t))
    for t, piece in sorted(rows - want): bad.append('docs: ASSETS.md\'s tier table has %s (tier %s), which the registry does not' % (piece, t))
    font = text.split('<!-- font table: written by tools\\asset_table.py -->')[1].split('<!-- end of font table -->')[0]
    have = set(re.findall(r'^\| (?!Font \|)(?!---)(.+?) \|', font, re.M))
    for f in sorted({f['font'] for f in FONTS} ^ have):
        bad.append('docs: the font %s is in %s but not in %s' % ((f,) + (('the registry', 'ASSETS.md') if f not in have else ('ASSETS.md', 'the registry'))))
    if bad: bad.append('docs: run tools\\asset_table.py ASSETS.md <scores.json> to write the tables again')
    return bad

if __name__ == '__main__':
    args = sys.argv[1:] or ['art', 'fonts', 'docs']
    bad = []
    if 'art' in args: bad += art()
    if 'fonts' in args: bad += fonts()
    if 'docs' in args: bad += judged() + docs()
    if 'shared' in args: bad += shared()
    if 'textures' in args: bad += textures(args[args.index('textures') + 1:])
    for b in bad: print(b)
    print('assetaudit: %s' % ('%d problem%s' % (len(bad), '' if len(bad) == 1 else 's') if bad else 'everything recorded'))
    sys.exit(4 if bad else 0)
