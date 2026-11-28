"""What the replay gate covers: for each piece the registry checks (tools\\asset_registry.py: a sheet and a cell of it),
whether a gate case's capture draws that cell on screen inside one of the regions the case compares
(tools\\regress_cases.json); then, for the pieces none does, which other captures show them, with the command that
makes a case of each (tools\\newcase.py; its picture then waits for approval on tools\\review.py's page, as any).

  python tools/coverage.py                      what the gate covers, and what it does not
  python tools/coverage.py --captures <dir|stamp> ...   where the uncovered pieces are seen (a capture tour's, say)

Writes fonts\\out\\coverage.json too (for the review page). A draw counts when something of it is on screen (vertex
alpha above 0); a region "whole" (None) is the whole screen."""
import argparse, glob, json, os, sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
root = os.path.dirname(here)
import capfile, probe

CANVAS_W = 1010                                   # (the regions' units: the menu canvas, 1010 across)

def pieces():
    """every registry check: (piece id, what, check label, sheet, cell or None)"""
    from asset_registry import PIECES
    got = []
    for pc in PIECES:
        for ck in pc['check'] or []:
            label = (ck[3] if len(ck) > 3 else ck[0]) + ('@%d,%d,%d,%d' % ck[1] if ck[1] else '')
            got.append((pc['id'], pc['piece'], label, ck[0], ck[1]))
    return got

def meets(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

_names = {}
def seen(cap, regions=None):
    """what a capture draws on screen: [(sheet, cell in texels, box in back-buffer pixels)], only within the regions
    given (canvas units; None in it: the whole screen)"""
    by = _names.setdefault('by', probe.ref_names(os.path.join(capfile.main_root(), 'fonts', 'out', 'ref')))
    ds, bbw = capfile.draws(cap)
    k = CANVAS_W / bbw
    got = []
    for d in ds:
        if d['box'] is None or not (d['colour'] >> 24) or d['tex'][0] == '00000000': continue
        b = d['box']
        if b[2] - b[0] < 1 or b[3] - b[1] < 1: continue
        if regions is not None:
            cb = tuple(v * k for v in b)
            if not any(r is None or meets(cb, r) for r in regions): continue
        tp = os.path.join(cap, 'tex', d['tex'][0] + '.tex')
        if not os.path.exists(tp): continue
        n = probe.name_of(tp, by)
        if n is None: continue
        if n.endswith('_u'): n = n[:-2]
        got.append((n, d['uv'], b))
    return got

def covers(drawn, sheet, cell):
    """the draws showing that sheet's cell (any of it: None, the whole sheet)"""
    return [x for x in drawn if x[0] == sheet and (cell is None or meets(x[1], cell))]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--captures', nargs='*', default=[], help='captures to look in for the pieces the gate does not cover')
    a = ap.parse_args()
    cases = json.load(open(os.path.join(here, 'regress_cases.json')))['cases']
    capdir = os.path.join(root, 'fonts', 'out', 'regress', 'captures')
    if not os.path.isdir(capdir): capdir = os.path.join(capfile.main_root(), 'fonts', 'out', 'regress', 'captures')
    gate = {}                                       # case name -> its draws inside its regions
    for c in cases:
        d = os.path.join(capdir, c['capture'])
        if not os.path.exists(os.path.join(d, 'capture.txt')): print('  (no capture for case %s)' % c['name']); continue
        gate[c['name']] = seen(d, list(c['regions'].values()))
    ps = pieces()
    covered, missing = {}, []
    for pid, piece, label, sheet, cell in ps:
        by = [n for n, dr in gate.items() if covers(dr, sheet, cell)]
        if by: covered[label] = by
        else: missing.append((pid, piece, label, sheet, cell))
    print('the gate: %d cases; %d of %d checked pieces are drawn in a region it compares' % (len(gate), len(covered), len(ps)))
    # (a case whose regions show no replaced texture but letters: its region may have drifted off what it was made for)
    LETTERS = {'bigfont', 'menu2fon', 'titlelabels', 'wordtool', 'charinfo'}
    empty = [n for n, dr in gate.items() if not {x[0] for x in dr} - LETTERS]
    for n in empty: print('  case %s: its regions show no replaced picture but letters (has the layout moved off it?)' % n)
    for pid, piece, label, sheet, cell in missing: print('  not covered: %-28s %s' % (label, piece))
    found = {}
    if a.captures:
        caps = [capfile.capture_dir(x) for x in a.captures]
        print('\nwhere the uncovered pieces are seen:')
        drawn = {c: seen(c) for c in caps}
        for pid, piece, label, sheet, cell in missing:
            for c in caps:
                hit = covers(drawn[c], sheet, cell)
                if not hit: continue
                x0 = min(h[2][0] for h in hit); y0 = min(h[2][1] for h in hit); x1 = max(h[2][2] for h in hit); y1 = max(h[2][3] for h in hit)
                m = 12
                box = (max(0, int(x0 - m)), max(0, int(y0 - m)), int(x1 + m), int(y1 + m))
                found.setdefault(c, []).append((label, piece, box))
        for c, got in found.items():
            # (one case a capture: its box round all the pieces it adds)
            box = (min(g[2][0] for g in got), min(g[2][1] for g in got), max(g[2][2] for g in got), max(g[2][3] for g in got))
            name = 'tour_' + os.path.basename(c.rstrip('\\/'))
            print('  %s: %s' % (os.path.basename(c.rstrip('\\/')), ', '.join(g[0] for g in got)))
            print('    python tools/newcase.py "%s" --name %s --why "%s" --box %d,%d,%d,%d' % (
                c, name, 'covers ' + ', '.join(sorted({g[1] for g in got}))[:180].replace('"', "'"), *box))
        left = [m for m in missing if not any(m[2] == g[0] for got in found.values() for g in got)]
        if left: print('  seen in none of them: ' + ', '.join(m[2] for m in left))
    out = os.path.join(root, 'fonts', 'out', 'coverage.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(dict(covered=covered, missing=[m[2] for m in missing],
                   found={os.path.basename(c.rstrip('\\/')): [g[0] for g in got] for c, got in found.items()}), open(out, 'w'), indent=1)

if __name__ == '__main__':
    main()
