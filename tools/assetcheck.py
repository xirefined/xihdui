"""How closely each HD asset matches the game's own, at the game's size: the HD image is reduced to the original's
size (premultiplied, box-averaged) and compared with it, texel by texel.
  shape   how much of the game's opaque area and ours overlap (intersection over union, alpha above half)
  alpha   the mean alpha difference where either is drawn, in levels (0-255)
  colour  the mean colour difference where both are opaque, in levels (premultiplied)
  score   one number for the lot (100 is the same picture): shape, less the alpha and colour differences
  place   (fonts) where the letters' ink is and how big, never their weight: the rows and columns that have ink in
          the game's and in ours, as intersection over union, cell by cell (place:N, N-texel cells; 8 where none is named)
A region (x0,y0,x1,y1 in game texels) checks just that part (a piece drawn again; the rest of a sheet is only
enlarged). Writes <name>.png per check beside the report: the game's, ours reduced, and their difference (x4).
With no names, every check in tools\asset_registry.py is run: report.md and scores.json in the out folder (the scores
go into ASSETS.md's tier table, tools\asset_table.py), and each check under the pass mark is listed for the project
author to decide on. Each score is held to the one recorded in tools\asset_scores.json (committed): one that falls by
more than half a point stops the build, so a piece made worse is never installed unnoticed; --accept records this
run's scores there instead (after the change was shown to the project author and approved).
usage: assetcheck.py <ref folder> <hd folder> <out folder> [--accept | name[:x0,y0,x1,y1] ...]"""
import os, sys, glob
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from textures import load

def reduce(hd, w, h):
    K = hd.shape[1] // w
    a = hd.astype(np.float32) / 255
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])[:h * K, :w * K]
    return pm.reshape(h, K, w, K, 4).mean((1, 3))

def check(ref_path, hd_path, region=None):
    p, fmt = load(ref_path)
    g = p.astype(np.float32) / 255
    amax = max(g[..., 3].max(), 1e-6)
    g = np.dstack([g[..., :3] * g[..., 3:4], g[..., 3:4]])
    hd = np.asarray(Image.open(hd_path).convert('RGBA'))
    o = reduce(hd, p.shape[1], p.shape[0])
    if region:
        x0, y0, x1, y1 = region
        g, o = g[y0:y1, x0:x1], o[y0:y1, x0:x1]
    ga, oa = g[..., 3] / amax, np.minimum(o[..., 3] / amax, 1)               # (at the game's alpha scale: 0x88 or 0xff is opaque)
    gs, os_ = ga > 0.5, oa > 0.5
    union = gs | os_
    shape = (gs & os_).sum() / max(union.sum(), 1)
    drawn = (ga > 0.02) | (oa > 0.02)
    alpha = np.abs(ga - oa)[drawn].mean() * 255 if drawn.any() else 0
    both = gs & os_
    gc = g[..., :3] / np.maximum(g[..., 3:4], 1e-6); oc = o[..., :3] / np.maximum(o[..., 3:4], 1e-6)
    colour = np.abs(gc - oc)[both].mean() * 255 if both.any() else 0
    score = min(100, max(0, 100 * shape - alpha * 0.25 - colour * 0.25))
    return dict(shape=shape, alpha=alpha, colour=colour, score=score), g, o, amax

def place(ref_path, hd_path, region=None, cell=None):
    """the placement score (0-1) of a font piece: ink rows and columns, ours against the game's, cell by cell"""
    p, fmt = load(ref_path)
    g = p.astype(np.float32) / 255
    amax = max(g[..., 3].max(), 1e-6)
    hd = np.asarray(Image.open(hd_path).convert('RGBA'))
    o = reduce(hd, p.shape[1], p.shape[0])
    gi, oi = g[..., 3] / amax > 0.35, o[..., 3] / amax > 0.35
    if region:
        x0, y0, x1, y1 = region
        gi, oi = gi[y0:y1, x0:x1], oi[y0:y1, x0:x1]
    cells = []
    H, W = gi.shape
    step = cell or max(H, W)
    for y in range(0, H, step if cell else H):
        for x in range(0, W, step if cell else W):
            a, b = gi[y:y + (step if cell else H), x:x + (step if cell else W)], oi[y:y + (step if cell else H), x:x + (step if cell else W)]
            if not (a.any() or b.any()): continue
            sc = []
            for ax in (0, 1):
                ga, ob = a.any(ax), b.any(ax)
                sc.append((ga & ob).sum() / max((ga | ob).sum(), 1))
            cells.append(sum(sc) / 2)
    return float(np.mean(cells)) if cells else 1.0, len(cells)

def picture(g, o, amax, path, scale):
    def comp(x):
        a = np.clip(x[..., 3:4] / amax, 0, 1)
        c = x[..., :3] / np.maximum(x[..., 3:4], 1e-6)
        yy, xx = np.mgrid[0:x.shape[0], 0:x.shape[1]]
        bg = np.where((((yy + xx) % 2) == 0)[..., None], 0.22, 0.30)
        return c * a + bg * (1 - a)
    d = np.clip(np.abs(comp(g) - comp(o)) * 4, 0, 1)
    im = np.concatenate([comp(g), np.ones((g.shape[0], 1, 3)), comp(o), np.ones((g.shape[0], 1, 3)), d], 1)
    im = np.repeat(np.repeat(im, scale, 0), scale, 1)
    Image.fromarray((im * 255).clip(0, 255).astype(np.uint8)).save(path)

def run_registry(ref_dir, hd_dir, out, accept=False):
    """every check in the registry: report.md, scores.json and a picture per check"""
    import json
    from asset_registry import PIECES, PASS
    scores, lines, flagged = {}, [], []
    for pc in PIECES:
        for ck in pc['check'] or []:
            sheet, reg, metric = ck[:3]
            hdname = ck[3] if len(ck) > 3 else sheet
            ref, hd = os.path.join(ref_dir, sheet + '.tex'), os.path.join(hd_dir, hdname + '.png')
            label = hdname + ('@%d,%d,%d,%d' % reg if reg else '')
            if not (os.path.exists(ref) and os.path.exists(hd)):
                lines.append('| %s | %s | missing | | | | |' % (pc['piece'], label)); continue
            if metric.startswith('place'):
                cell = int(metric.split(':')[1]) if ':' in metric else 8   # (8-texel cells where none is named)
                sc, n = place(ref, hd, reg, cell)
                score = 100 * sc
                detail = 'placement %.1f%% over %d cell%s' % (score, n, '' if n == 1 else 's')
            else:
                r, g, o, amax = check(ref, hd, reg)
                score = r['score']
                detail = 'shape %.1f%%, alpha %.1f, colour %.1f' % (r['shape'] * 100, r['alpha'], r['colour'])
                picture(g, o, amax, os.path.join(out, label.replace('@', '_').replace(',', '-') + '.png'), max(1, 256 // max(g.shape[:2])))
            scores.setdefault(pc['id'], []).append(dict(check=label, metric=metric.split(':')[0], score=round(score, 1), detail=detail))
            ok = score >= PASS
            if not ok: flagged.append((pc, label, score, detail))
            lines.append('| %s | %s | %.1f | %s | %s | %s |' % (pc['piece'], label, score, 'pass' if ok else 'FLAG', detail, pc['design']))
    json.dump(scores, open(os.path.join(out, 'scores.json'), 'w'), indent=1)
    base_path = os.path.join(here, 'asset_scores.json')
    base = json.load(open(base_path)) if os.path.exists(base_path) else {}
    flat = {c['check']: c['score'] for v in scores.values() for c in v}
    drops = [(k, base[k], v) for k, v in flat.items() if k in base and v < base[k] - 0.5]
    ups = [(k, base[k], v) for k, v in flat.items() if k in base and v > base[k] + 0.5]
    new = [k for k in flat if k not in base]
    info = {lab['check']: (pc, lab['detail']) for pc in PIECES for lab in scores.get(pc['id'], [])}
    json.dump([dict(check=k, piece=info[k][0]['piece'], was=base.get(k), now=flat[k], detail=info[k][1], on_purpose=info[k][0]['design'] or '')
               for k in [d[0] for d in drops] + new + [u[0] for u in ups]], open(os.path.join(out, 'changes.json'), 'w', encoding='utf-8'), indent=1)   # (for tools\review.py)
    with open(os.path.join(out, 'report.md'), 'w', encoding='utf-8') as f:
        f.write('# Native-size check (pass mark %d)\n\n| Piece | Check | Score | | Detail | On purpose |\n|---|---|---|---|---|---|\n' % PASS)
        f.write('\n'.join(lines) + '\n')
    print('assetcheck: %d checks, %d under the pass mark (%d)' % (sum(len(v) for v in scores.values()), len(flagged), PASS))
    for k, b, v in ups: print('  UP   %-34s %5.1f -> %5.1f' % (k, b, v))
    for k in new: print('  NEW  %-34s %5.1f (no recorded score)' % (k, flat[k]))
    for pc, label, score, detail in flagged:
        print('  FLAG %-34s %5.1f  %s%s%s' % (label, score, detail, '; on purpose: ' + pc['design'] if pc['design'] else '',
                                           '; decided: ' + pc['decision'] if pc['decision'] else ''))
    if accept:
        json.dump(dict(sorted(flat.items())), open(base_path, 'w'), indent=1)
        print('  scores recorded in', base_path)
    elif drops:
        for k, b, v in drops: print('  DROP %-34s %5.1f -> %5.1f' % (k, b, v))
        print('assetcheck: %d score%s fell (above): the build stops. Fix the piece, or show the change to the project '
              'author and, approved there, build again: python tools\\review.py' % (len(drops), '' if len(drops) == 1 else 's'))
        sys.exit(3)

if __name__ == '__main__':
    if len(sys.argv) == 4 or sys.argv[4:] == ['--accept']:
        os.makedirs(sys.argv[3], exist_ok=True)
        run_registry(*sys.argv[1:4], accept=sys.argv[4:] == ['--accept']); sys.exit(0)
    ref_dir, hd_dir, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    want = sys.argv[4:]
    jobs = []
    if want:
        for w in want:
            name, _, reg = w.partition(':')
            jobs.append((name, tuple(int(v) for v in reg.split(',')) if reg else None))
    else:
        jobs = [(os.path.splitext(os.path.basename(f))[0], None) for f in sorted(glob.glob(os.path.join(ref_dir, '*.tex')))
                if os.path.exists(os.path.join(hd_dir, os.path.splitext(os.path.basename(f))[0] + '.png'))]
    print('%-28s %6s %7s %7s %6s' % ('asset', 'shape', 'alpha', 'colour', 'score'))
    for name, reg in jobs:
        ref, hd = os.path.join(ref_dir, name + '.tex'), os.path.join(hd_dir, name + '.png')
        if not (os.path.exists(ref) and os.path.exists(hd)): print('%-28s missing' % name); continue
        r, g, o, amax = check(ref, hd, reg)
        label = name + ('@%d,%d,%d,%d' % reg if reg else '')
        print('%-28s %5.1f%% %7.1f %7.1f %6.1f' % (label, r['shape'] * 100, r['alpha'], r['colour'], r['score']))
        picture(g, o, amax, os.path.join(out, label.replace('@', '_').replace(',', '-') + '.png'), max(1, 256 // max(g.shape[:2])))
