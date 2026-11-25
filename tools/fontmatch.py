"""How close a font is to the game's own letters, part by part, beside the fonts xihdui uses: for anyone who knows a closer one.
  fontmatch.py mine.ttf [more.otf ...]      each, for every part (about a minute a font)
  fontmatch.py mine.ttf --part titles       one part (--list names them)
  fontmatch.py --all --part titles          every font on this PC, the closest first (some minutes)
Each part's letters are compared with the game's pixels (1: the same), with one size, width and slant for the whole font, each letter
placed to a quarter of a texel. A guide, not a verdict: the game's letters are small and hand-touched, the dark outline round the names
favours a bolder font, and a font that fits here still has to look right in game (tools\\\\try.cmd, /xh). Needs one whole build first."""
import argparse, functools, glob, json, os, string, sys
from concurrent.futures import ProcessPoolExecutor

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, here); sys.path.insert(0, os.path.join(root, 'fonts'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

O = os.path.join(root, 'fonts', 'out')
Q, CAPPX = 4, 160
PARTS = {'names': 'names over characters, party names', 'damage': 'damage numbers', 'menu': 'menu labels and buttons', 'labels': 'title screen buttons, software keyboard',
         'biglatin': 'chat log and Help line', 'kana': 'Japanese', 'titles': 'window titles, chat tabs', 'abbrev': 'job and race abbreviations', 'charinfo': "the character list's script"}
SLANTS = {'names': (0, .12, .2, .26), 'damage': (0, .12, .2), 'menu': (0, .14, .2), 'titles': (0, .14, .18, .22)}      # (an upright font may have been slanted)

def targets():
    from textures import load
    import ffxitex, build
    lum = lambda n, a=136: (lambda p: p[..., :3].mean(-1) / 255 * np.minimum(p[..., 3] / a, 1))(np.asarray(load(os.path.join(O, 'ref', n + '.tex'))[0], np.float32))
    rd = lambda f: json.load(open(os.path.join(O, *f.split('/')), encoding='utf-8'))
    letters, T = string.ascii_letters + string.digits, {}
    game = build.find_game(None, None, O)
    dat = open(os.path.join(game, 'SquareEnix', 'FINAL FANTASY XI', 'ROM', '119', '51.DAT'), 'rb').read()
    img = ffxitex.decode(dat, dat.find(b'\xa1font    font    '))[1]; L = img[..., :3].mean(-1) / 255 * np.minimum(img[..., 3] / 0x88, 1)
    for k, f, cs in (('names', 'glyphs.json', letters), ('damage', 'dmg/glyphs.json', string.digits)):
        d = rd(f); T[k] = [(c, np.pad(L[y:y + h, x:x + w], 1)) for c in cs if c in d for x, y, w, h in [d[c]['cell']]]
    d = rd('small_font.json'); T['menu'] = [(c, np.pad(np.asarray(d[c]['mask'], np.float32), 1)) for c in letters if c in d]
    for k, f, t in (('labels', 'label_font.json', 'titlelabels'), ('charinfo', 'charinfo_font.json', 'charinfo')):
        if not os.path.exists(os.path.join(O, 'ref', t + '.tex')) or not os.path.exists(os.path.join(O, f)): continue
        p = np.asarray(load(os.path.join(O, 'ref', t + '.tex'))[0], np.float32); a = p[..., 3]; M = p[..., :3].mean(-1) / 255 * np.minimum(a / max(1, np.percentile(a[a > 0], 90)), 1)
        d = rd(f); T[k] = [(c, M[y - 1:y + h + 1, x - 1:x + w + 1]) for c in letters if c in d for x, y, w, h in [d[c]['ink']]]
    if os.path.exists(os.path.join(O, 'ref', 'menu2fon.tex')):
        M = lum('menu2fon'); d = rd('title_font.json'); T['titles'] = [(c, M[y:y + h, x:x + w]) for c in string.ascii_letters if c in d for x, y, w, h in [d[c]['ink']]]
        sys.path.insert(0, os.path.join(root, 'ui'))
        from menu2fon_extras import ABBREVS
        T['abbrev'] = [(t, M[y:y + h, x:x + w]) for t, x, y, w, h in ABBREVS if len(t) == 3]
    if os.path.exists(os.path.join(O, 'ref', 'bigfont.tex')) and os.path.exists(os.path.join(O, 'bigfont_map.json')):
        cells = rd('bigfont_map.json')['cells']; B = lum('bigfont', 255).reshape(128, 32, 64, 32).transpose(0, 2, 1, 3).reshape(-1, 32, 32); inv = {}
        for c, ch in cells.items(): inv.setdefault(ch, int(c))
        def box(c):
            ys, xs = np.nonzero(c > .15); return np.pad(c[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 1) if len(xs) else None
        KANA = ''.join(map(chr, list(range(0x3042, 0x3060, 2)) + [0x306a, 0x306b, 0x306c, 0x306d, 0x306e, 0x306f] + list(range(0x30a2, 0x30bf, 2)))) + ''.join(map(chr, (0x65e5, 0x672c, 0x8a9e, 0x5e74, 0x6708, 0x706b, 0x6c34, 0x6728, 0x91d1, 0x571f, 0x5927, 0x5c0f, 0x4e2d, 0x4e0a, 0x4e0b, 0x5de6, 0x53f3, 0x6771, 0x897f, 0x5357, 0x5317, 0x4eba, 0x529b)))
        for k, cs in (('biglatin', letters), ('kana', KANA)): T[k] = [(c, b) for c in cs if c in inv for b in [box(B[inv[c]])] if b is not None]
    return T

def ncc(a, b):
    a = a - a.mean(); b = b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum()); return float((a * b).sum() / d) if d > 1e-6 else 0
def best(img, tgt):
    th, tw = tgt.shape; H, W = img.shape
    big = np.zeros(((th + 4) * Q + H, (tw + 4) * Q + W), np.float32); cx, cy = ((tw + 4) * Q) // 2, ((th + 4) * Q) // 2
    big[cy:cy + H, cx:cx + W] = img; ic = np.cumsum(np.cumsum(np.pad(big, ((1, 0), (1, 0))), 0), 1); m = -1
    oy0, ox0 = cy + H // 2 - th * Q // 2, cx + W // 2 - tw * Q // 2
    for dy in range(-5, 6):
        for dx in range(-5, 6):
            y, x = oy0 + dy, ox0 + dx
            if y < 0 or x < 0 or y + th * Q >= ic.shape[0] or x + tw * Q >= ic.shape[1]: continue
            g = ic[y:y + th * Q + 1:Q, x:x + tw * Q + 1:Q]; m = max(m, ncc((g[1:, 1:] - g[:-1, 1:] - g[1:, :-1] + g[:-1, :-1]) / (Q * Q), tgt))
    return m
@functools.lru_cache(maxsize=8)
def font(path, idx, cjk):
    f = ImageFont.truetype(path, 200, index=idx); h = f.getbbox(chr(0x56fd) if cjk else 'H'); ch = h[3] - h[1]
    return ImageFont.truetype(path, round(200 * CAPPX / ch), index=idx) if ch >= 20 else None
def draw(f, t, cap, sx, shear):
    l, tt, r, b = f.getbbox(t)
    if r - l < 1 or b - tt < 1: return None
    im = Image.new('L', (r - l + 4, b - tt + 4), 0); ImageDraw.Draw(im).text((2 - l, 2 - tt), t, font=f, fill=255)
    if shear: im = im.transform((im.width + int(shear * im.height), im.height), Image.AFFINE, (1, shear, -shear * im.height, 0, 1, 0), Image.BILINEAR)
    k = cap * Q / CAPPX
    return np.asarray(im.resize((max(1, round(im.width * k * sx)), max(1, round(im.height * k))), Image.BOX), np.float32) / 255
def score(fi, items, cap, sx, sh, every=1, cjk=False):
    f = font(fi[0], fi[1], cjk)
    if f is None: return -1
    o = []
    for t, tgt in items[::every]:
        im = draw(f, t, cap, sx, sh); o.append(best(im, tgt) if im is not None else 0)
    return float(np.mean(o))
def capof(k, items):
    d = dict(items)
    if k in ('names', 'abbrev', 'damage'): return {'names': 19.0, 'abbrev': 7.0, 'damage': 33.0}[k]
    if k == 'kana': return float(np.median([t.shape[0] - 2 for _, t in items])) * 1.02
    return d[next((x for x in 'HEI1' if x in d), items[0][0])].shape[0] - 2
TT = None
def job(a):
    """the font's score for the part: searched roughly on some letters, then finely on them all (rough: only the first)"""
    global TT
    k, fi, rough = a
    if TT is None: TT = targets()
    items, cjk = TT.get(k), k == 'kana'
    if not items: return None
    cap, n = capof(k, items), max(1, len(items) // 14)
    try:
        b = max((score(fi, items, cap * c, x, s, n, cjk), cap * c, x, s) for c in (.95, 1.0, 1.05) for x in (.78, .88, 1.0, 1.12) for s in SLANTS.get(k, (0,)))
        if not rough: b = max((score(fi, items, b[1] * c, b[2] + w, max(0, b[3] + q), 1, cjk), b[1] * c, b[2] + w, max(0, b[3] + q)) for c in (.97, 1, 1.03) for w in (-.05, 0, .05) for q in ((-.04, 0, .04) if b[3] else (0,)))
        return k, fi, b
    except Exception: return None

def name(fi): return ' '.join(x for x in ImageFont.truetype(fi[0], 10, index=fi[1]).getname() if x)
def say(b): return f'{b[0]:.2f}' + (f'  (slanted {b[3]:.2f})' if b[3] else '')

def main():
    import fontroles
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(usage=__doc__.split('\n  ', 1)[1].split('\nEach')[0], description=__doc__.split('\n')[0])
    ap.add_argument('fonts', nargs='*'); ap.add_argument('--part', choices=list(PARTS)); ap.add_argument('--all', action='store_true'); ap.add_argument('--list', action='store_true'); ap.add_argument('--jobs', type=int, default=0)
    a = ap.parse_args()
    if a.list or not (a.fonts or a.all):
        for k, v in PARTS.items(): print(f'  {k:9} {v}')
        return 0
    if not os.path.exists(os.path.join(O, 'glyphs.json')): sys.exit('nothing built yet: run build.cmd (or fonts\\build_all.ps1) first')
    for f in a.fonts:
        if not os.path.exists(f): sys.exit(f'{f} not found')
    import lowprio
    lowprio.lower(); jobs = a.jobs or lowprio.jobs()
    parts = [a.part] if a.part else list(PARTS)
    used = {}                                                 # what xihdui uses for each part, and the free one it comes with
    found = fontroles.scan(); chosen = {}
    try: chosen = json.load(open(os.path.join(O, 'fonts.json'), encoding='utf-8'))
    except OSError: pass
    for k in parts:
        r = fontroles.BY_KEY['titles' if k == 'titles' else k]
        used[k] = [(p, w) for p, w in (((chosen.get(k) or {}).get('path') or fontroles.find(r.keys, found), 'used now'), (fontroles.find(r.alt_keys, found) if r.alt else None, 'the free one')) if p and os.path.exists(p)]
        if len(used[k]) == 2 and os.path.samefile(used[k][0][0], used[k][1][0]): used[k] = [(used[k][0][0], 'used now, free')]
    mine = [(os.path.abspath(f), 0) for f in a.fonts]
    if a.all:
        for d in fontroles.font_dirs():
            for x in sorted(glob.glob(os.path.join(d, '*'))):
                if x.lower().endswith(('.ttf', '.otf')): mine.append((x, 0))
                elif x.lower().endswith('.ttc'):
                    for i in range(12):
                        try: ImageFont.truetype(x, 10, index=i); mine.append((x, i))
                        except Exception: break
    with ProcessPoolExecutor(jobs) as ex:
        for k in parts:
            ours = [(p, 0) for p, _ in used[k]]; todo = [f for f in mine if f not in ours]
            if a.all and len(todo) > 24:
                r = [x for x in ex.map(job, [(k, f, True) for f in todo], chunksize=4) if x]
                todo = [x[1] for x in sorted(r, key=lambda x: x[2][0], reverse=True)[:14]]
            r = [x for x in ex.map(job, [(k, f, False) for f in ours + todo]) if x]
            print(f'\n{PARTS[k]} ({k})' + ('' if r else ': not built here, nothing to compare'))
            seen = set()
            for _, fi, b in sorted(r, key=lambda x: x[2][0], reverse=True):
                w = next((w for p, w in used[k] if p == fi[0]), ''); n = name(fi)
                if n in seen: continue
                seen.add(n); print(f'  {say(b):22} {n}' + (f'   <- {w}' if w else ''), flush=True)
    return 0

if __name__ == '__main__': sys.exit(main())
