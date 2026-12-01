"""Writes ASSETS.md's tier table, its list of pieces under the pass mark and its font table from tools\\asset_registry.py and the
latest native-size check (tools\\assetcheck.py's scores.json), between the markers in ASSETS.md.
usage: asset_table.py <ASSETS.md> <scores.json> [version]"""
import json, os, sys, datetime
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from asset_registry import PIECES, PASS, FONTS, JUDGED, SEEN, SETTLED

ORDER = 'SABCDF'
START, END = '<!-- tier table: written by tools\\asset_table.py -->', '<!-- end of tier table -->'
FSTART, FEND = '<!-- font table: written by tools\\asset_table.py -->', '<!-- end of font table -->'

def cell(t): return t.replace('|', '/').replace('\n', ' ')

def table(scores, version):
    out = []
    counts = {t: sum(1 for p in PIECES if p['tier'] == t) for t in ORDER}
    out.append('Pieces by tier: ' + ', '.join('%s %d' % (t, counts[t]) for t in ORDER) + '.')
    out.append('')
    out.append('Match: the native-size check (`tools\\assetcheck.py`), 100 the game\'s own picture; the pass mark is %d. '
               'A piece with several checks shows its lowest. "font" scores where the letters sit and how big, never their '
               'weight. Scores from %s%s.' % (PASS, datetime.date.today().isoformat(), ', xihdui ' + version if version else ''))
    out.append('')
    out.append('| Tier | Piece | Made | From | Licence | Source in the repo | Match | Notes |')
    out.append('|---|---|---|---|---|---|---|---|')
    flagged = []
    for t in ORDER:
        for p in PIECES:
            if p['tier'] != t: continue
            sc = scores.get(p['id'], [])
            if sc:
                low = min(sc, key=lambda s: s['score'])
                match = '%.0f%s' % (low['score'], ' (font)' if low['metric'] == 'place' else '')
                for s in sc:
                    if s['score'] < PASS: flagged.append((p, s))
            else:
                match = JUDGED.get(p['id'], 'not checked') if not p['check'] else 'not checked'
            notes = []
            if p['design']: notes.append('on purpose: ' + p['design'])
            if p['decision']: notes.append('decided: ' + p['decision'])
            elif sc and min(s['score'] for s in sc) < PASS: notes.append('**under the pass mark: for review**')
            out.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (t, cell(p['piece']), p['made'], cell(p['sources']), p['licence'] or '',
                                                                p['repo'], match, cell('; '.join(notes))))
    out.append('')
    out.append('A piece with no score says how it is judged instead. "code": made by xihdui\'s code alone, nothing else needed.')
    out.append('')
    out.append('### Under the pass mark')
    out.append('')
    open_ = [(p, s) for p, s in flagged if not p['decision']]
    if not open_:
        out.append('None waiting for a decision.')
    else:
        out.append('Each awaits a decision (rework, or keep as is), recorded in `tools\\asset_registry.py`.')
        out.append('')
        out.append('| Piece | Check | Match | Detail | On purpose |')
        out.append('|---|---|---|---|---|')
        for p, s in open_:
            out.append('| %s | %s | %.1f | %s | %s |' % (cell(p['piece']), s['check'], s['score'], s['detail'], cell(p['design'])))
    return '\n'.join(out)

NSTART, NEND = '<!-- next table: written by tools\\asset_table.py -->', '<!-- end of next table -->'

SHOWN = 20                                   # rows in the table (tools\asset_issues.py makes an issue of each)
SEEN_WORDS = {3: 'always', 2: 'often', 1: 'now and then'}

def ranked(scores):
    """what to redo next, most first: [(value, piece, seen 1-3, lowest match or None)]. The value: how much it is seen
    (1-3) times how far it is from a person's own picture (A 1, B 2, C 3), more when it matches the game poorly (up to 1)"""
    seen = {i: n for n, l in SEEN.items() for i in l}
    rows = []
    for p in PIECES:
        if p['tier'] not in 'ABC' or p['made'] in ('font', 'provided') or p['id'] in SETTLED: continue
        sc = [c['score'] for c in scores.get(p['id'], [])]
        m = min(sc) if sc else None
        far = {'A': 1, 'B': 2, 'C': 3}[p['tier']] + (0 if m is None else (100 - m) / 100)
        rows.append((seen.get(p['id'], 1) * far, p, seen.get(p['id'], 1), m))
    rows.sort(key=lambda r: -r[0])
    return rows

def next_up(scores):
    """ASSETS.md's "What to redo next": the first SHOWN of ranked()"""
    out = ['| | Piece (its name for `try.cmd`) | Tier | Match | Seen | Why it matters, or what was decided |', '|---|---|---|---|---|---|']
    for i, (v, p, s, m) in enumerate(ranked(scores)[:SHOWN], 1):
        out.append('| %d | %s (`%s`) | %s | %s | %s | %s |' % (i, cell(p['piece']), p['id'], p['tier'], 'n/a' if m is None else '%.0f' % m,
                   SEEN_WORDS[s], cell(p['decision'] or p['design'] or '')))
    return '\n'.join(out)

def fonts():
    out = ['| Font | Maker | Draws | Licence | How to get it | Free alternative |', '|---|---|---|---|---|---|']
    for f in FONTS:
        out.append('| %s | %s | %s | %s | %s | %s |' % tuple(cell(f[k]) for k in ('font', 'maker', 'used', 'licence', 'get', 'alternative')))
    return '\n'.join(out)

def put(s, a_mark, b_mark, body):
    a, b = s.index(a_mark), s.index(b_mark)
    return s[:a + len(a_mark)] + '\n\n' + body + '\n\n' + s[b:]

if __name__ == '__main__':
    path, sj = sys.argv[1:3]
    version = sys.argv[3] if len(sys.argv) > 3 else ''
    scores = json.load(open(sj))
    s = open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in s
    s = s.replace('\r\n', '\n')
    s = put(s, START, END, table(scores, version))
    s = put(s, FSTART, FEND, fonts())
    s = put(s, NSTART, NEND, next_up(scores))
    open(path, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n') if crlf else s)
    print('tier table written:', len(PIECES), 'pieces,', len(FONTS), 'fonts')
