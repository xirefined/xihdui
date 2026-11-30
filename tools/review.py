"""Every picture the last build changed, on one page: before, after and the score, with Approve and Reject beside each.
It opens in your browser and is served from this PC alone, until "Done" is pressed.

  python tools/review.py              what the replay gate and the art check found (after fonts\\build_all.ps1)
  python tools/review.py --list       the same as text, and what has been decided
  python tools/review.py --portal     the page even when nothing waits, with its Catalogue: every texture replaced
                                      (tools\\catalogue.py)

Approve records what was shown: a gate region's picture as its approved image, an art check's score in
tools\\asset_scores.json. Reject records nothing but the answer and what you typed: kept in
fonts\\out\\regress\\report\\decisions.json, and printed at the end. The answers are the project author's (or a tester's
they asked): whoever made the change shows this page, and presses nothing on it."""
import argparse, hashlib, html, json, os, re, secrets, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
out = os.path.join(root, 'fonts', 'out')
report = os.path.join(out, 'regress', 'report')
approved = os.path.join(out, 'regress', 'approved')
decisions = os.path.join(report, 'decisions.json')
scores = os.path.join(here, 'asset_scores.json')

def rd(p):
    try:
        with open(p, 'rb') as f: return f.read()
    except OSError: return None
def load(p, default):
    b = rd(p)
    return json.loads(b) if b else default
def write(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)               # (a new copy has no report folder yet)
    with open(p + '.part', 'wb') as f: f.write(b)
    os.replace(p + '.part', p)

def main_out():
    """the main folder's built files (a working copy's "before" for an art check), or None"""
    r = subprocess.run(['git', '-C', root, 'rev-parse', '--git-common-dir'], capture_output=True, text=True)
    m = os.path.dirname(os.path.abspath(os.path.join(root, r.stdout.strip()))) if r.returncode == 0 else ''
    return os.path.join(m, 'fonts', 'out') if m and os.path.normcase(os.path.abspath(m)) != os.path.normcase(root) else None

def game_pics(changes):
    """each changed region as the game draws it, xihdui off (the capture replayed without it): report\\<tag>_<region>_off.png"""
    made = os.path.getmtime(os.path.join(report, 'changes.json')) if changes else 0
    path = lambda c: os.path.join(report, f"{c['tag']}_{c['region']}_off.png")
    todo = [c for c in changes if c['kind'] != 'text' and not (os.path.exists(path(c)) and os.path.getmtime(path(c)) > made)]
    if not todo: return
    sys.path.insert(0, here)
    try:
        import glob, regress, lowprio
        from PIL import Image
        from concurrent.futures import ThreadPoolExecutor
        dlls = sorted([d for d in glob.glob(os.path.join(root, 'dll', 'xihdui-*.dll')) if not d.endswith('-windower.dll')], key=os.path.getmtime)   # (the Ashita DLL: the replayer can't load Windower's)
        cases = {c['name']: c for c in load(os.path.join(here, 'regress_cases.json'), {})['cases']}
        os.makedirs(os.path.join(regress.reg, 'run'), exist_ok=True)
        def one(key, cs):
            case, screen = key
            cap = os.path.join(regress.reg, 'captures', cases[case]['capture'], 'capture.txt')
            bmp = os.path.join(regress.reg, 'run', f'off_{case}_{screen}.bmp')
            img = regress.replay(dlls[-1], cap, ['noxihdui=1'] + [x for x in cases[case].get('settings', []) if x == 'scene=1'] + ([f'screen={screen}'] if screen else []), bmp)
            wide = int((re.search(r'back buffer (\d+)', open(cap, encoding='utf-8', errors='replace').readline()) or [0, 3840])[1])
            for c in cs: Image.fromarray(regress.region(img, cases[case]['regions'][c['region']], screen / wide if screen else 1)).save(path(c))
            for f in glob.glob(bmp[:-4] + '*'): os.remove(f)
        by = {}
        for c in todo:
            cell = c['tag'][len(c['case']) + 1:]
            by.setdefault((c['case'], regress.CELLS[cell][1] if cell in regress.CELLS else 0), []).append(c)
        print(f'review: the game\'s own, for {len(todo)} pictures ({len(by)} replays)...', flush=True)
        with ThreadPoolExecutor(min(6, lowprio.jobs())) as ex:
            for f in [ex.submit(one, k, v) for k, v in by.items()]:
                try: f.result()
                except Exception as x: print('review: not drawn with xihdui off:', str(x)[:150])
    except Exception as x: print('review: no pictures with xihdui off:', x)

def items():
    """what there is to decide; each picture as it is now (a build meanwhile changes nothing here)"""
    got = []
    changes = load(os.path.join(report, 'changes.json'), [])
    game_pics(changes)
    for c in changes:
        n = f"{c['tag']}_{c['region']}"
        if c['kind'] == 'text':
            got.append(dict(id='text ' + n, group=c['case'] + ' / text', title=c['tag'], why=c['why'], detail='the words read differ: the code, or the case\'s "differs", not a picture to approve', pics=[], kind='text'))
            continue
        new = rd(os.path.join(report, n + '_new.png'))
        if new is None: continue
        ap = rd(os.path.join(approved, n + '.png'))
        if ap == new: continue                        # (approved since)
        old = ap if c['kind'] == 'changed' else None
        off = rd(os.path.join(report, n + '_off.png'))
        pics = ([('the game (xihdui off)', off)] if off else []) + ([('before', old)] if old else []) + [('after', new)]
        d = rd(os.path.join(report, n + '_diff.png')) if old else None
        if d: pics.append(('difference, x4', d))
        got.append(dict(id='gate ' + n, group=f"{c['case']} / {c['region']}", title=c['tag'][len(c['case']) + 1:], why=c['why'], pics=pics, kind='gate', file=n + '.png', new=new,
                        detail=f"{c['frac'] * 100:.2f}% of pixels, mean {c['mean']:.2f}" if old else 'new: nothing approved yet'))
    mo = main_out()
    for c in load(os.path.join(out, 'assetcheck', 'changes.json'), []):
        if c['was'] is not None and load(scores, {}).get(c['check']) == c['now']: continue       # (recorded since)
        pics = art_pics(c['check'], mo) or []
        up = c['was'] is not None and c['now'] > c['was']
        same = mo and any(x['check'] == c['check'] and x['score'] == c['now'] for v in load(os.path.join(mo, 'assetcheck', 'scores.json'), {}).values() for x in v)
        c['on_purpose'] = ('This picture did not change: main already has it, and only the recorded score is from before. ' if same else '') + ('Better than the recorded score: approve to record it. ' if up else 'Worse than the recorded score. ' if c['was'] is not None else 'No score recorded yet. ') + c['on_purpose']
        got.append(dict(id='art ' + c['check'], group='art: ' + c['piece'], title=c['check'], why=c['on_purpose'], pics=pics, kind='art', check=c['check'], now=c['now'],
                        detail=(f"score {c['was']:.1f} -> {c['now']:.1f}" if c['was'] is not None else f"score {c['now']:.1f}, none recorded") + '; ' + c['detail']))
    got.sort(key=lambda x: x['kind'] != 'art')
    for x in got:
        x['sha'] = hashlib.sha256(x['detail'].encode() + b''.join(b for n, b in x['pics'] if n != 'the game (xihdui off)')).hexdigest()[:16]
    return fold(got)

def art_pics(check, main):
    """an art check's pictures: the game's and ours at the game's size, the difference, ours at full size (tools\\try.py's);
    a sheet of letters is judged by where they sit, so the two sheets one above the other"""
    import io
    try:
        sys.path.insert(0, here)
        import numpy as np
        from PIL import Image
        import assetcheck
        import importlib.util
        from asset_registry import PIECES
        spec = importlib.util.spec_from_file_location('xihdui_try', os.path.join(here, 'try.py')); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
        c = next(c for pc in PIECES for c in pc['check'] or [] if t.label(c) == check)
        def png(im): b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()
        sheet = []
        if not c[2].startswith('place'):
            before = t.score(main, c) if main else None
            if before and before[0]['score'] == t.score(out, c)[0]['score']: before = None
            f = os.path.join(report, 'art_' + check.replace('@', '_').replace(',', '-') + '.png'); os.makedirs(report, exist_ok=True)
            sheet = [('the game\'s, ours, the difference x4; then ours at full size on three backgrounds', rd(t.sheet(out, c, before, f)))]
        from textures import load
        g = np.asarray(load(os.path.join(out, 'ref', c[0] + '.tex'))[0], np.float32)
        if g.max() > 2: g = g / 255
        hd = Image.open(os.path.join(out, 'ui', (c[3] if len(c) > 3 else c[0]) + '.png')).convert('RGBA')
        x0, y0, x1, y1 = c[1] or (0, 0, g.shape[1], g.shape[0]); k = hd.width // g.shape[1]
        o = np.asarray(hd.crop((x0 * k, y0 * k, x1 * k, y1 * k)), np.float32) / 255; g = g[y0:y1, x0:x1]
        g = np.repeat(np.repeat(g, k, 0), k, 1)
        def on(a): return Image.fromarray((((a[..., :3] * a[..., 3:] / max(a[..., 3].max(), 1e-3)) + .15 * (1 - a[..., 3:] / max(a[..., 3].max(), 1e-3))).clip(0, 1) * 255).astype(np.uint8))
        pics = [('the game\'s', png(on(g)))]
        mp = os.path.join(main, 'ui', (c[3] if len(c) > 3 else c[0]) + '.png') if main else ''
        if os.path.exists(mp):
            b = np.asarray(Image.open(mp).convert('RGBA').crop((x0 * k, y0 * k, x1 * k, y1 * k)), np.float32) / 255
            if b.shape == o.shape and np.abs(b - o).max() > .05: pics.append(('ours before', png(on(b))))
        return pics + [('ours now', png(on(o)))] + sheet
    except Exception as x:                        # (a picture that can't be made never hides the score)
        print(f'review: no picture of {check}: {x}'); return None

SAME = 0.09        # (of the two changes together, how much is not in both)
def fold(xs):
    """one place's pictures (4K, your settings, 1440p, 1080p) made one, answered together, where the same thing changed in
    the same spot; one where something else changed stays on its own"""
    import io
    import numpy as np
    from PIL import Image, ImageFilter
    def change(x):
        """what changed, where, as small as 1080p's and blurred a little (a letter falls on other pixels at each size)"""
        f = lambda b: Image.open(io.BytesIO(b)).convert('RGB')
        old = next((b for n, b in x['pics'] if n == 'before'), None)
        new = f(x['new']); a = np.asarray(new, np.float32)
        d = np.abs(a - np.asarray(f(old), np.float32)).max(-1) if old and f(old).size == new.size else a.mean(-1)
        w = 160; h = max(1, round(w * new.height / new.width))
        im = Image.fromarray(np.clip(d, 0, 255).astype(np.uint8)).resize((w, h), Image.BOX).filter(ImageFilter.GaussianBlur(1.5))
        return np.asarray(im, np.float32), bool(old)
    def far(x, y):
        (a, p), (b, q) = change(x), change(y)
        if p != q or abs(a.shape[0] - b.shape[0]) > 2: return 1.0
        h = min(a.shape[0], b.shape[0]); a, b = a[:h], b[:h]
        return float(np.abs(a - b).sum() / max(1e-6, (a + b).sum()))
    got, reps = [], {}
    for x in xs:
        x['also'] = []
        if x['kind'] != 'gate': got.append(x); continue
        for rep in reps.setdefault(x['group'], []):
            x['far'] = far(rep, x)
            if x['far'] < SAME: rep['also'].append(x); break
        else: reps[x['group']].append(x); got.append(x)
    return got

def decided():
    return load(decisions, {})
def answer_of(x, ds):
    d = ds.get(x['id'])
    if not d or d['sha'] != x['sha']: return None                # (an answer is for the pictures it was given on)
    return d if all((answer_of(y, ds) or {}).get('answer') == d['answer'] for y in x.get('also', [])) else None

def decide(x, answer, note):
    for y in [x] + x.get('also', []): decide_one(y, answer, note)

def decide_one(x, answer, note):
    if answer not in ('approve', 'reject') or x['kind'] == 'text' and answer == 'approve': raise ValueError(answer)
    if answer == 'approve':
        if x['kind'] == 'gate': write(os.path.join(approved, x['file']), x['new'])
        else:
            s = load(scores, {}); x.setdefault('was', s.get(x['check'])); s[x['check']] = x['now']
            write(scores, json.dumps(dict(sorted(s.items())), indent=1).encode())
    elif x['kind'] == 'art' and 'was' in x:                       # (a change of mind: the score recorded before, back)
        s = load(scores, {}); s[x['check']] = x.pop('was')
        write(scores, json.dumps({k: v for k, v in sorted(s.items()) if v is not None}, indent=1).encode())
    elif x['kind'] == 'gate' and answer_of(x, decided()) and answer_of(x, decided())['answer'] == 'approve':    # (a change of mind)
        old = [b for n, b in x['pics'] if n == 'before']
        if old: write(os.path.join(approved, x['file']), old[0])
        elif os.path.exists(os.path.join(approved, x['file'])): os.remove(os.path.join(approved, x['file']))
    ds = decided(); ds[x['id']] = dict(answer=answer, note=note, sha=x['sha'], when=time.strftime('%Y-%m-%d %H:%M'))
    write(decisions, json.dumps(ds, indent=1).encode())

def lines(xs):
    ds = decided(); r = []
    for x in xs:
        a = answer_of(x, ds)
        same = f" (and {', '.join(y['title'] for y in x['also'])})" if x['also'] else ''
        r.append(f"  {(a['answer'] if a else 'waiting').upper():8} {x['id']}{same}: {x['detail']}" + (f" -- \"{a['note']}\"" if a and a['note'] else ''))
    return r

CSS = """:root{--bg:#f4f3ef;--card:#fff;--ink:#22211e;--dim:#6b6860;--line:#d9d6cd;--yes:#2c6e49;--no:#a63a2b}
@media(prefers-color-scheme:dark){:root{--bg:#1a1b1e;--card:#24262a;--ink:#e9e7e1;--dim:#9a978e;--line:#3a3c41;--yes:#4c9a6f;--no:#d0604f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 Segoe UI,system-ui,sans-serif}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 20px;display:flex;gap:16px;align-items:center;z-index:2}
h1{font-size:18px;margin:0;flex:1}main{padding:16px 20px;max-width:1800px;margin:auto}
section{background:var(--card);border:1px solid var(--line);border-radius:6px;margin:0 0 18px;padding:14px 16px}
h2{font-size:16px;margin:0}.top{display:flex;gap:12px;align-items:center}.top h2{flex:1}.why,.d{color:var(--dim);margin:2px 0 8px}
.item{border-top:1px solid var(--line);padding:12px 0 4px;margin-top:8px}.pics{display:flex;gap:12px;flex-wrap:wrap;align-items:flex-start}
figure{margin:0;flex:1 1 300px;min-width:0}figcaption{color:var(--dim);font-size:13px}img{max-width:100%;min-height:24px;background:#555;cursor:zoom-in;image-rendering:pixelated;display:block}
button{font:inherit;border:1px solid var(--line);background:var(--card);color:inherit;border-radius:4px;padding:5px 14px;cursor:pointer}
button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.approve button.y{background:var(--yes);color:#fff}.reject button.n{background:var(--no);color:#fff}
.msg{min-height:1.4em;font-size:13px;color:var(--dim)}main .pics img{max-height:70vh;object-fit:contain;object-position:left}
.act{display:flex;gap:8px;margin-top:8px;flex-wrap:wrap}input{font:inherit;flex:1;min-width:160px;background:var(--bg);color:inherit;border:1px solid var(--line);border-radius:4px;padding:5px 8px}
dialog{max-width:98vw;max-height:98vh;padding:10px;border:1px solid #555;border-radius:6px;background:#202125;color:#eee}dialog::backdrop{background:rgba(0,0,0,.7)}
.tools,.pairs,.mix{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.pairs{flex:1}dialog button{background:#33353b;color:#eee;border-color:#555}.pair.on{background:#e8e6df;color:#222}
.mix{margin:8px 0;flex-wrap:nowrap}.mix input{flex:1;min-width:80px;padding:0}.mix span{width:6.5em}.mix .l{text-align:right}.single .mix,.single .flip,.single .mode,.single .over,.single .bar{display:none}
.view{overflow:auto;max-height:calc(98vh - 120px)}.stage{position:relative;cursor:pointer;touch-action:none;margin:auto}.stage img{position:absolute;inset:0;width:100%;height:100%;max-height:none;cursor:inherit;object-fit:fill}
.bar{position:absolute;top:0;bottom:0;width:2px;margin-left:-1px;background:#fff;box-shadow:0 0 3px #000;pointer-events:none}"""
DIALOG = """<dialog id=z><div class=tools><div class=pairs></div><button class=flip>Flip (space)</button><button class=mode>Slide instead</button><button class=fit>Actual size</button><button class=close>Close (Esc)</button></div>
<div class=mix><span class=l></span><input type=range min=0 max=100 value=100 aria-label="from one picture to the other"><span class=r></span></div>
<div class=view><div class=stage><img class=base alt=""><img class=over alt=""><i class=bar></i></div></div></dialog>"""
JS = """const T=document.body.dataset.t;
async function send(p,b){const r=await fetch('/'+T+p,{method:'POST',body:JSON.stringify(b)});if(!r.ok)throw await r.text();return r.json()}
function count(){const a=[...document.querySelectorAll('.item[data-k]')],w=a.filter(e=>!e.classList.contains('approve')&&!e.classList.contains('reject'));
document.getElementById('n').textContent=w.length?w.length+' of '+a.length+' waiting':'all '+a.length+' answered'}
async function go(els,ans){for(const e of els){const m=e.querySelector('.msg');try{await send('/decide',{i:+e.dataset.i,answer:ans,note:e.querySelector('input').value});
e.classList.remove('approve','reject');e.classList.add(ans);m.textContent=(ans=='approve'?'Approved':'Rejected')+', saved'}catch(x){m.textContent='Not saved: '+(x.message||x);}}count()}
document.addEventListener('change',ev=>{const e=ev.target.closest('.item');if(e&&ev.target.tagName=='INPUT')for(const a of ['approve','reject'])if(e.classList.contains(a))go([e],a)});
document.addEventListener('keydown',ev=>{if(ev.key=='Enter'&&ev.target.tagName=='INPUT')ev.target.blur()});
document.addEventListener('click',async ev=>{const b=ev.target.closest('button');if(b){
if(b.id=='done'){const w=[...document.querySelectorAll('.item[data-k]')].filter(e=>!e.classList.contains('approve')&&!e.classList.contains('reject')).length;if(w&&!confirm(w+' still waiting. Close anyway?'))return;await send('/done',{});document.body.textContent='Done. You can close this page.';return}
if(b.id=='all'){const w=[...document.querySelectorAll('.item[data-k]')].filter(e=>!e.classList.contains('approve')&&!e.classList.contains('reject'));if(w.length&&confirm('Approve '+w.length+'?'))go(w,'approve');return}
if(b.dataset.all){go([...b.closest('section').querySelectorAll('.item')].filter(e=>e.querySelector('.'+b.dataset.all[0].replace('a','y').replace('r','n'))),b.dataset.all);return}
go([b.closest('.item')],b.classList.contains('y')?'approve':'reject');return}
const im=ev.target;if(im.tagName=='IMG'&&!im.closest('dialog'))compare(im)});
const Z=document.getElementById('z'),base=Z.querySelector('.base'),over=Z.querySelector('.over'),rng=Z.querySelector('[type=range]'),stage=Z.querySelector('.stage');
let cur={},pairs=[],wipe=false,fit=true;
function kind(n){return n.startsWith('the game')&&!n.includes('difference')?'game':n.includes('difference')?'':n.includes('before')?'current':n.includes('after')||n.includes('now')?'new':''}
function draw(){const v=+rng.value;over.style.opacity=wipe?1:v/100;over.style.clipPath=wipe?`inset(0 0 0 ${v}%)`:'none';Z.querySelector('.bar').style.left=v+'%';Z.querySelector('.bar').hidden=!wipe;
Z.querySelector('.l').style.fontWeight=wipe||v<50?700:400;Z.querySelector('.r').style.fontWeight=wipe||v>=50?700:400}
function size(){const i=base,w=innerWidth*.95-20,h=innerHeight*.95-130;if(!i.naturalWidth)return;const k=fit?Math.min(w/i.naturalWidth,h/i.naturalHeight,8):1;stage.style.width=i.naturalWidth*k+'px';stage.style.height=i.naturalHeight*k+'px'}
function pick(k){if(!pairs[k])return;const[a,b]=pairs[k];base.src=cur[a];over.src=cur[b];Z.querySelector('.l').textContent=NAME[a];Z.querySelector('.r').textContent=NAME[b];
[...Z.querySelectorAll('.pair')].forEach((x,i)=>x.classList.toggle('on',i==k));draw()}
const NAME={game:'Base game',current:'Current',new:'New'};
function compare(im){cur={};for(const x of im.closest('.pics').querySelectorAll('img')){const k=kind(x.alt);if(k&&!cur[k])cur[k]=x.src}
pairs=[['game','current'],['game','new'],['current','new']].filter(([a,b])=>cur[a]&&cur[b]);
const k=kind(im.alt);if(!pairs.length||!k){cur={one:im.src};pairs=[]}
Z.querySelector('.pairs').innerHTML=pairs.map(([a,b],i)=>`<button class=pair data-p=${i}>${i+1}. ${NAME[a]} / ${NAME[b]}</button>`).join('');
Z.classList.toggle('single',!pairs.length);rng.value=100;base.onload=size;
if(pairs.length){const w=k=='current'?'current':'new',n=pairs.findIndex(([a,b])=>a=='game'&&b==w);pick(n<0?0:n)}else{base.src=over.src=im.src}
Z.showModal();size();rng.focus()}
rng.addEventListener('input',draw);addEventListener('resize',()=>{if(Z.open)size()});
Z.addEventListener('click',ev=>{const t=ev.target;if(t.dataset.p!=null)return pick(+t.dataset.p);
if(t.classList.contains('mode')){wipe=!wipe;t.textContent=wipe?'Fade instead':'Slide instead';rng.value=wipe?50:100;return draw()}
if(t.classList.contains('fit')){fit=!fit;t.textContent=fit?'Actual size':'Fit to window';return size()}
if(t.classList.contains('flip')){rng.value=+rng.value<50?100:0;return draw()}
if(t==Z||t.classList.contains('close'))Z.close()});
let drag=false;stage.addEventListener('pointerdown',ev=>{if(!pairs.length)return;ev.preventDefault();drag=true;stage.setPointerCapture(ev.pointerId);if(wipe)move(ev)});
function move(ev){const b=stage.getBoundingClientRect();rng.value=Math.max(0,Math.min(100,(ev.clientX-b.left)/b.width*100));draw()}
stage.addEventListener('pointermove',ev=>{if(drag&&wipe){move(ev)}});
stage.addEventListener('pointerup',()=>{if(drag&&!wipe){rng.value=+rng.value<50?100:0;draw()}drag=false});
Z.addEventListener('keydown',ev=>{if(ev.key==' '){ev.preventDefault();rng.value=+rng.value<50?100:0;draw()}else if('123'.includes(ev.key))pick(+ev.key-1)});
count();"""

def nav(token, on):
    """the page's two views"""
    return (f'<nav><a{" class=on" if on == "changes" else ""} href="/{token}/">Changes</a>'
            f'<a{" class=on" if on == "catalogue" else ""} href="/{token}/catalogue">Catalogue</a></nav>')

def catalogue_page(token):
    import catalogue
    js = ("const T=document.body.dataset.t;document.getElementById('done').addEventListener('click',async()=>{"
          "await fetch('/'+T+'/done',{method:'POST',body:'{}'});document.body.textContent='Done. You can close this page.'});")
    body = catalogue.page(token, nav(token, 'catalogue')).replace('</header>', '<button id=done>Done</button></header>', 1)
    return (f'<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>xihdui: replaced textures</title>'
            f'<style>{CSS}{catalogue.CSS}</style><body data-t="{token}">{body}<script>{js}</script>').encode()

def page(xs, token):
    ds, e = decided(), html.escape
    groups = {}
    for i, x in enumerate(xs): groups.setdefault(x['group'], []).append((i, x))
    import catalogue
    h = [f'<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>xihdui: changed pictures</title><style>{CSS}{catalogue.CSS}</style>'
         f'<body data-t="{token}"><header><h1>Changed pictures</h1>{nav(token, "changes")}<span id=n></span><button id=all>Approve everything waiting</button><button id=done>Done</button></header><main>']
    if not xs: h.append('<p>Nothing to decide: the last build changed no picture and no score.</p>')
    for g, its in groups.items():
        can = [x for _, x in its if x['kind'] != 'text']
        al = '<button data-all=approve>Approve all</button><button data-all=reject>Reject all</button>' if len(can) > 1 else ''
        h.append(f'<section><div class=top><h2>{e(g)}</h2>{al}</div><div class=why>{e(its[0][1]["why"] or "")}</div>')
        for i, x in its:
            a = answer_of(x, ds)
            h.append(f'<div class="item {a["answer"] if a else ""}" data-i={i}{" data-k=1" if x["kind"] != "text" else ""}><b>{e(x["title"])}</b> <span class=d>{e(x["detail"])}{e("; the same in " + ", ".join(y["title"] for y in x["also"]) + ", answered together") if x["also"] else ""}</span><div class=pics>')
            for k, (n, _) in enumerate(x['pics']): h.append(f'<figure><img loading=lazy src="/{token}/pic/{i}/{k}" alt="{e(n)}"><figcaption>{e(n)}</figcaption></figure>')
            yes = '<button class=y>Approve</button>' if x['kind'] != 'text' else ''
            if not x['pics'] and x['kind'] != 'text': h.append('<p class=d>No picture could be made: only the score.</p>')
            h.append(f'</div><div class=act>{yes}<button class=n>Reject</button><input placeholder="What is wrong, or a note (optional)" value="{e(a["note"] if a else "", quote=True)}"></div><div class=msg role=status>{("Approved" if a["answer"] == "approve" else "Rejected") if a else ""}</div></div>')
        h.append('</section>')
    h.append(f'</main>{DIALOG}<script>{JS}</script>')
    return ''.join(h).encode()

def serve(xs, port=0, browser=True, start=''):
    token = secrets.token_urlsafe(12); lock = threading.Lock()
    class H(BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def reply(s, b, t='application/json', code=200):
            s.send_response(code); s.send_header('Content-Type', t); s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'no-store'); s.end_headers(); s.wfile.write(b)
        def mine(s):                              # (another page in the browser knows neither the token nor this name)
            return s.headers.get('Host', '').split(':')[0] == '127.0.0.1' and s.path.startswith('/' + token)
        def do_GET(s):
            if not s.mine(): return s.reply(b'', 'text/plain', 404)
            p = s.path[len(token) + 1:]
            m = re.fullmatch(r'/pic/(\d+)/(\d+)', p)
            if m and int(m[1]) < len(xs) and int(m[2]) < len(xs[int(m[1])]['pics']): return s.reply(xs[int(m[1])]['pics'][int(m[2])][1], 'image/png')
            if p in ('', '/'): return s.reply(page(xs, token), 'text/html; charset=utf-8')
            if p == '/catalogue': return s.reply(catalogue_page(token), 'text/html; charset=utf-8')
            m = re.fullmatch(r'/cat/(game|hd)/(\d+)(/full)?', p)
            if m:
                import catalogue
                rs = catalogue.rows()
                got = catalogue.png(m[1], rs[int(m[2])], bool(m[3])) if int(m[2]) < len(rs) else None
                return s.reply(got[0], 'image/png') if got else s.reply(b'', 'text/plain', 404)
            s.reply(b'', 'text/plain', 404)
        def do_POST(s):
            if not s.mine(): return s.reply(b'', 'text/plain', 404)
            try:
                b = json.loads(s.rfile.read(int(s.headers.get('Content-Length', 0))) or b'{}'); p = s.path[len(token) + 1:]
                if p == '/decide':
                    with lock: decide(xs[b['i']], b['answer'], str(b.get('note', ''))[:2000])
                elif p == '/done': threading.Thread(target=srv.shutdown).start()
                else: return s.reply(b'', 'text/plain', 404)
                s.reply(b'{}')
            except Exception as x: s.reply(str(x).encode(), 'text/plain', 400)
    srv = ThreadingHTTPServer(('127.0.0.1', port), H)
    url = f'http://127.0.0.1:{srv.server_address[1]}/{token}/{start}'
    print(f'review: {len(xs)} to look at: {url}', flush=True)
    if browser:
        import webbrowser
        webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--list', action='store_true'); ap.add_argument('--no-browser', action='store_true'); ap.add_argument('--port', type=int, default=0)
    ap.add_argument('--portal', action='store_true', help='the page even when nothing waits (its Catalogue first, then)')
    a = ap.parse_args()
    xs = items()
    if not a.list and (xs or a.portal): serve(xs, a.port, not a.no_browser, '' if xs else 'catalogue')
    print(*(lines(xs) or ['review: nothing to decide']), sep='\n')
    ds = decided()
    no = [x for x in xs if (answer_of(x, ds) or {}).get('answer') == 'reject']; wait = [x for x in xs if not answer_of(x, ds) and x['kind'] != 'text']
    if xs: print(f'review: {len(no)} rejected, {len(wait)} waiting' + ('' if no or wait else ': build again, and the gate passes on what was approved'))
    return 3 if no or wait else 0

if __name__ == '__main__': sys.exit(main())
