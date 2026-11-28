"""The catalogue: every game texture xihdui replaces, with its HD picture beside it, what it is, its mark and the
registry's pieces checked on it with their recorded scores (tools\\texture_table.py, tools\\asset_registry.py,
tools\\asset_scores.json), on one page of tools\\review.py ("python tools/review.py --portal" opens it).
A row the build did not make on this PC (its game texture, font or source missing) is shown greyed.

  python tools/catalogue.py --list      the same as text"""
import html, io, json, os, sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
root = os.path.dirname(here)
out = os.path.join(root, 'fonts', 'out')
THUMB = 192                                       # (each picture on the page at most this tall or wide; a click shows it whole)

def made():
    """(mark, texture) -> HD picture path, as the last build packed them (fonts\\out\\hdui_textures.txt)"""
    p = os.path.join(out, 'hdui_textures.txt')
    got = {}
    if not os.path.exists(p): return got
    for l in open(p, encoding='utf-8'):
        f = l.rstrip('\n').split('\t')
        if len(f) == 3: got.setdefault((f[0], os.path.basename(f[1])[:-4]), f[2])
    return got

def checks(sheet):
    """the registry's pieces checked on this sheet: (piece id, what, tier, check label, recorded score)"""
    from asset_registry import PIECES
    sp = os.path.join(here, 'asset_scores.json')
    sc = json.load(open(sp)) if os.path.exists(sp) else {}
    got = []
    for pc in PIECES:
        for ck in pc['check'] or []:
            if ck[0] != sheet: continue
            label = (ck[3] if len(ck) > 3 else ck[0]) + ('@%d,%d,%d,%d' % ck[1] if ck[1] else '')
            got.append((pc['id'], pc['piece'], pc['tier'], label, sc.get(label)))
    return got

def rows():
    import texture_table
    m = made()
    got = []
    for i, (mark, tex, pic, what) in enumerate(texture_table.TEXTURES):
        got.append(dict(i=i, mark=mark, tex=tex, pic=m.get((mark, tex)) or os.path.join(out, 'ui', pic + '.png'), stem=pic,
                        what=what, made=(mark, tex) in m, checks=checks(tex)))
    return got

_cache = {}
def png(kind, r, full=False):
    """a row's game texture (kind "game", decoded from fonts\\out\\ref) or HD picture ("hd"), as PNG bytes"""
    key = (kind, r['i'], full)
    if key in _cache: return _cache[key]
    from PIL import Image
    im = None
    if kind == 'game':
        p = os.path.join(out, 'ref', r['tex'] + '.tex')
        if os.path.exists(p):
            import textures
            a, _ = textures.load(p)
            if a is not None: im = Image.fromarray(a, 'RGBA')
    elif os.path.exists(r['pic']):
        im = Image.open(r['pic']).convert('RGBA')
    if im is None: return None
    size = '%dx%d' % im.size
    if not full:
        s = min(THUMB / im.width, THUMB / im.height)
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.NEAREST if s >= 1 else Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'PNG')
    _cache[key] = (b.getvalue(), size)
    return _cache[key]

CSS = """.cat{display:grid;grid-template-columns:repeat(auto-fill,minmax(460px,1fr));gap:14px}
.row{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 12px}.row.off{opacity:.45}
.row h3{font-size:15px;margin:0 0 2px}.row .d{margin:0 0 6px}.two{display:flex;gap:10px}.two figure{flex:1 1 0}
.two img{max-width:100%;cursor:zoom-in;background:repeating-conic-gradient(#2b2c30 0 25%,#3a3b40 0 50%) 0 0/16px 16px;image-rendering:pixelated}
.sc{font-size:13px;margin:6px 0 0;padding:0;list-style:none}.sc li{display:flex;gap:8px}.sc b{margin-left:auto}.low{color:var(--no)}
.filter{flex:1;max-width:340px}nav a{color:inherit;margin-right:14px}nav a.on{font-weight:600;text-decoration:none}"""

JS = """const q=document.getElementById('q');q.addEventListener('input',()=>{const t=q.value.toLowerCase();
for(const r of document.querySelectorAll('.row'))r.hidden=t&&!r.dataset.s.includes(t)});
for(const i of document.querySelectorAll('.two img'))i.addEventListener('click',()=>window.open(i.dataset.full,'_blank'));"""

def page(token, nav):
    from asset_registry import PASS as P
    e = html.escape
    rs = rows()
    n = sum(r['made'] for r in rs)
    h = [f'<header><h1>Replaced textures</h1>{nav}<input id=q class=filter placeholder="Filter: a name, a word" aria-label="filter the rows">'
         f'<span>{n} of {len(rs)} made on this PC</span></header><main><div class=cat>']
    for r in rs:
        search = ' '.join([r['tex'], r['stem'], r['mark'], r['what']] + [c[1] for c in r['checks']]).lower()
        h.append(f'<div class="row{"" if r["made"] else " off"}" data-s="{e(search, quote=True)}">')
        h.append(f'<h3>{e(r["tex"])} &rarr; {e(r["stem"])}{" <span class=d>(" + e(r["mark"]) + ")</span>" if r["mark"] else ""}</h3>')
        h.append(f'<p class=d>{e(r["what"] or "")}{"" if r["made"] else " Not made on this PC."}</p><div class=two>')
        for kind, cap in (('game', 'the game\'s'), ('hd', 'xihdui\'s')):
            got = png(kind, r)
            if got: h.append(f'<figure><img loading=lazy src="/{token}/cat/{kind}/{r["i"]}" data-full="/{token}/cat/{kind}/{r["i"]}/full" alt="{cap} {e(r["tex"])}"><figcaption>{cap}, {got[1]}</figcaption></figure>')
            else: h.append(f'<figure><figcaption>{cap}: not here</figcaption></figure>')
        h.append('</div>')
        if r['checks']:
            h.append('<ul class=sc>')
            for pid, piece, tier, label, s in r['checks']:
                low = s is not None and s < P
                h.append(f'<li><span>{e(piece)} (tier {e(tier)})</span><span class=d>{e(label)}</span><b class="{"low" if low else ""}">{"&ndash;" if s is None else "%.1f" % s}</b></li>')
            h.append('</ul>')
        h.append('</div>')
    h.append(f'</div></main><script>{JS}</script>')
    return ''.join(h)

if __name__ == '__main__':
    for r in rows():
        print('%-3s %-12s %-12s -> %-16s %s%s' % ('' if r['made'] else 'off', r['mark'], r['tex'], r['stem'], r['what'],
              ''.join('\n      %s: %s %s' % (c[1], c[3], c[4]) for c in r['checks'])))
