"""GitHub issues for the art still to redo, one Markdown file each, written to out\\issues\\ (never committed; nothing is posted).
  - ASSETS.md's "What to redo next", in its order (tools\\asset_table.py's ranking): one issue a row. A row with a decision
    ("as is", "accepted") is labelled "nice to have": a higher tier is still welcome.
  - Then every tier C piece after the table (the nameplate icons not drawn anew, one piece each, among them). Never the
    rest of a sheet as a whole (BUNDLES): what is on it that matters is a piece of its own.
  - One umbrella issue each for what is not started (UMBRELLAS): its pieces are split out once a style is agreed.
  - Never: pieces drawn from fonts, plain shapes (asset_registry.SETTLED), pictures of Square Enix's provided as they are.
Each file is the issue's body, its title and labels in comments at the top, so `gh issue create --body-file` takes it as it
is. Beside it, <file>.png: xihdui's own picture today, cut from the build's HD sheets. A tier C piece has none of its own
(its HD picture is the game's, enlarged): that cut is <file>-enlarged.png, and like the game's own picture it goes in no
issue unless the maintainer decides so: the file has a marked slot for it (<!-- GAME PICTURE ... -->).
Also written: commands.txt (the labels, then one `gh issue create` a file, in order) and pinned.md (the body of the pinned
issue "Art that needs a hand", linking each by its title).
Re-run after a piece lands: issued.json remembers each piece's tier when its file was first written, so a piece now of a
higher tier has its file marked done, and commands.txt says to close it (one that has left the list since, or the
registry, too).
usage: asset_issues.py [--out out\\issues] [--work fonts\\out]   (the build's work folder: its ref\\, ui\\ and scores)"""
import argparse, json, os, re, sys, urllib.parse

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, here)
from asset_registry import PIECES, PASS, SETTLED
from asset_table import ranked, SHOWN, SEEN_WORDS

REPO = 'xirefined/xihdui'
BLOB = 'https://github.com/%s/blob/main/' % REPO
ORDER = 'SABCDF'
BUNDLES = ('icons', 'resthud')                    # the rest of a sheet as a whole: never issued

# Where each piece shows (one label each): nameplate, menu, hud, map, title. A piece not here: hud.
WHERE = {'cursor': 'menu', 'buttons': 'menu', 'badges': 'menu', 'scrollbar': 'menu', 'triangles': 'menu', 'itemslot': 'menu',
         'maparrow': 'map', 'markblue': 'map', 'mapgems': 'map', 'mapheads': 'map', 'mapballs': 'map', 'gilcoin': 'menu',
         'sackicon': 'nameplate', 'handsicon': 'nameplate', 'shieldgreen': 'nameplate', 'shieldblue': 'nameplate',
         'swordshield': 'nameplate', 'swordicon': 'nameplate', 'faceicon': 'nameplate', 'gemicon': 'nameplate', 'ringicon': 'nameplate'}
# Small and on their own: a good first issue.
GOOD = {'sackicon', 'handsicon', 'shieldgreen', 'shieldblue', 'swordshield', 'swordicon', 'faceicon', 'gemicon', 'ringicon', 'gilcoin'}
# More to say in an issue than the registry says.
NOTES = {'sackicon': 'Shown over a player with a bazaar open.',
         'gilcoin': "The coin under an amount's G is another picture."}
# Left on the HUD sheets, enlarged, where it shows not yet found (listed in the pinned issue, not issued): (sheet, box, what)
UNPLACED = [('bars', (48, 16, 64, 32), 'an orange strip'), ('scroll', (0, 0, 32, 48), 'a blue silhouette of a person'),
            ('maparrow', (0, 8, 20, 32), 'a grey arrowhead'), ('mesicon', (0, 48, 64, 64), 'four small icons: a "?" ball, an arrow, an envelope, an "m" bubble'),
            ('chattab', (0, 32, 64, 64), 'the chat sheet\'s tiles: あ, a, On, Off and two more')]

UMBRELLAS = [
    ('statusicons', 'Draw: the status icons (style first)', 'hud',
     "The status icons (Protect, Haste, Poison...): the game's own pictures, at the game's size.",
     "Hundreds of icons that must look like one set, so this starts with a style, not drawings: a proposal with a few icons drawn in "
     "it (a buff, a debuff, an elemental one), each beside the game's. Once a style is agreed here, each group of "
     "icons gets its own issue. The code that puts HD status icons on screen is paused (ROADMAP.md); a style can be agreed before "
     "it is back."),
    ('campaignmap', 'Draw: the campaign map (not started)', 'map',
     "The Campaign map (Wings of the Goddess' war map): the game's own picture.",
     "Not started: nothing of xihdui's is on it yet. A first step is to say which of its pictures matter most and how they are "
     "built (one picture, or a background and markers), here, before anyone draws."),
]

def title_of(p, whole=False):
    """a piece's name for a title: no explanation in brackets (whole: with it), lower case unless it starts with capitals (HP/MP/TP)"""
    t = p['piece'] if whole else re.sub(r'\s*\(.*\)$', '', p['piece'])
    return t[0].lower() + t[1:] if t[1:2].islower() else t

def box(sheet, r, size):
    return '`%s` %d,%d-%d,%d' % ((sheet,) + tuple(r)) if r else 'the whole `%s` sheet (%dx%d)' % (sheet, size[0], size[1])

class Build:
    """the build's work folder: the game's sheets (ref\\), the HD ones (ui\\) and the native-size scores"""
    def __init__(self, work):
        self.work = work
        sj = os.path.join(work, 'assetcheck', 'scores.json')
        self.scores = json.load(open(sj)) if os.path.exists(sj) else {}
        self.cache = {}
    def sheets(self, sheet, hd=None):
        """(the game's sheet, the HD one) as arrays, or None where it is not built here"""
        key = (sheet, hd or sheet)
        if key not in self.cache:
            from textures import load
            from PIL import Image
            import numpy as np
            r, h = os.path.join(self.work, 'ref', sheet + '.tex'), os.path.join(self.work, 'ui', (hd or sheet) + '.png')
            self.cache[key] = (load(r)[0], np.asarray(Image.open(h).convert('RGBA'))) if os.path.exists(r) and os.path.exists(h) else None
        return self.cache[key]
    def k(self, sheet, hd=None):
        s = self.sheets(sheet, hd)
        return s[1].shape[1] // s[0].shape[1] if s else None
    def score(self, sheet, r, hd=None):
        import assetcheck
        rp, hp = os.path.join(self.work, 'ref', sheet + '.tex'), os.path.join(self.work, 'ui', (hd or sheet) + '.png')
        return assetcheck.check(rp, hp, r)[0]['score'] if os.path.exists(rp) and os.path.exists(hp) else None
    def crop(self, sheet, r, hd=None):
        s = self.sheets(sheet, hd)
        if not s: return None
        k = self.k(sheet, hd)
        x0, y0, x1, y1 = r or (0, 0, s[0].shape[1], s[0].shape[0])
        return s[1][y0 * k:y1 * k, x0 * k:x1 * k]

def picture(crops, path):
    """xihdui's pictures today side by side (transparent; each at its HD size, at most 256 high)"""
    from PIL import Image
    ims = []
    for c in crops:
        if c is None: continue
        im = Image.fromarray(c, 'RGBA')
        if im.height > 256: im = im.resize((max(1, im.width * 256 // im.height), 256), Image.LANCZOS)
        ims.append(im)
    if not ims: return False
    gap = 16
    out = Image.new('RGBA', (sum(i.width for i in ims) + gap * (len(ims) - 1), max(i.height for i in ims)), (0, 0, 0, 0))
    x = 0
    for i in ims: out.paste(i, (x, 0)); x += i.width + gap
    out.save(path)
    return True

def game_slot(enlarged):
    return ("<!-- GAME PICTURE: the maintainer's call. Either a small crop of the game's own picture here (Square Enix's: never "
            "shipped)%s, or nothing, and the words after this stay. -->" % (", or %s (xihdui's enlargement of it)" % enlarged if enlarged else ''))

def body(t, labels, what, seen, tier, match, pic, cells, try_line, notes, b, same=False):
    """an issue's Markdown in the agreed format (title and labels as comments: GitHub shows neither)"""
    sizes = []
    for (sheet, hd), r in cells:
        k = b.k(sheet, hd)
        g = b.sheets(sheet, hd)
        w, h = (r[2] - r[0], r[3] - r[1]) if r else ((g[0].shape[1], g[0].shape[0]) if g else (0, 0))
        sizes.append('%s: at least %dx%d px (%dx the game\'s %dx%d)' % (box(hd or sheet, r, (w, h)), w * k, h * k, k, w, h) if k
                     else '%s: the game\'s %dx%d (build xihdui to see the HD size)' % (box(sheet, r, (w, h)), w, h))
    L = ['<!-- title: %s -->' % t, '<!-- labels: %s -->' % ', '.join(labels), '',
         '### What it is', '', '%s. Seen %s.' % (what[0].upper() + what[1:], seen), '',
         '### Now', '',
         '- Tier: %s (%s), match %s (the game\'s own picture compared at its size; the pass mark is %d)' % (
             tier, {'A': 'from a human-made source', 'B': 'made by code', 'C': 'enlarged'}.get(tier, tier),
             'n/a' if match is None else '%.0f' % match, PASS),
         ("- Today's HD version: the game's own picture, enlarged: nothing of xihdui's drawn yet" if tier == 'C' else
          "- Today's HD version: <!-- PICTURE: drag %s here -->**(picture: %s)**" % (pic, pic) if pic else "- Today's HD version: not built here"),
         "- The game's picture: " + game_slot(pic if tier == 'C' else None) + ' see it with `try.cmd` (below): it reads it from your own install.', '',
         '### Done means', '',
         '- Made at a higher tier than now (S: drawn by a person; A: from a human-made source). No AI-generated or AI-upscaled pictures.',
         '- A transparent PNG, the subject inside the same cell as the game\'s, so it lines up with the game\'s layout:']
    L += ['  - ' + s for s in sizes]
    if same and len(sizes) > 1:
        L.append('  - One drawing serves %s: it is put in each cell, resized%s.' % (
            'them all' if len(sizes) > 2 else 'both', " (draw it at the large cell's size; the small ones as see-through as the game's)"
            if cells[0][1] and cells[0][1][2] - cells[0][1][0] > cells[-1][1][2] - cells[-1][1][0] else ''))
    L += ['- Matches the game\'s colours and shading at the game\'s size: `tools\\assetcheck.py` scores it at or above %s, and it looks '
          'right on screen.' % ('today\'s %.0f' % match if match is not None else 'the pass mark (%d)' % PASS),
          '- Licensed CC0 or CC BY 4.0 (your own work), with the name to credit.', '',
          '### How to try it', '', try_line, '',
          'Send it here (the PNG, your source file if you have one, the name to credit and the licence), or in a pull request: '
          '[CONTRIBUTING.md](%sCONTRIBUTING.md#art). Say here first that you are on it, so two people don\'t draw the same one.' % BLOB]
    if notes:
        L += ['', '### Notes', '', '- ' + notes]
    return '\n'.join(L) + '\n'

def main():
    ap = argparse.ArgumentParser(description='GitHub issues for the art still to redo (written, never posted).')
    ap.add_argument('--out', default=os.path.join(root, 'out', 'issues'))
    ap.add_argument('--work')
    a = ap.parse_args()
    work = a.work
    if not work:
        import capfile
        work = next((d for d in (os.path.join(r, 'fonts', 'out') for r in (root, capfile.main_root())) if os.path.isdir(os.path.join(d, 'ref'))), None)
        if not work: sys.exit('no build here (fonts\\out\\ref): run build.cmd or fonts\\build_all.ps1 first, or give --work')
    b = Build(work)
    os.makedirs(a.out, exist_ok=True)
    for f in os.listdir(a.out):                       # (written again whole: no file left from a piece that has gone)
        if f != 'issued.json': os.remove(os.path.join(a.out, f))
    ij = os.path.join(a.out, 'issued.json')
    issued = json.load(open(ij, encoding='utf-8')) if os.path.exists(ij) else {}
    issues = []                                       # (file, title, labels, done note or '')

    def add(slug, t, labels, text, done):
        n = '%02d-%s' % (len(issues) + 1, slug)
        if done: t = '[done] ' + t
        open(os.path.join(a.out, n + '.md'), 'w', encoding='utf-8', newline='\n').write(
            ('<!-- DONE: %s. Close the issue with that commit. -->\n' % done if done else '') + text.replace('<!-- title: ', '<!-- title: ' + ('[done] ' if done else ''), 1))
        issues.append((n, t, labels, done))

    rows = ranked(b.scores)
    order = [r for r in rows[:SHOWN]] + [r for r in rows[SHOWN:] if r[1]['tier'] == 'C' and r[1]['id'] not in BUNDLES]
    for v, p, s, m in order:
        if p['id'] in BUNDLES: continue
        cells = [((c[0], c[3] if len(c) > 3 else None), c[1]) for c in p['check'] or [] if c[2] == 'art']
        n0 = '%02d-%s' % (len(issues) + 1, p['id'])
        f = n0 + ('-enlarged' if p['tier'] == 'C' else '') + '.png'
        pic = f if cells and picture([b.crop(sh, r, hd) for (sh, hd), r in cells[:6]], os.path.join(a.out, f)) else None
        import pieces
        pl = pieces.places(p)
        one = len(pl) <= 1 or p.get('same')
        tl = ('`try.cmd %s --with your.png` shows yours in place%s, next to the game\'s and today\'s, with its score%s; `--install` puts '
              'it in your game to see on screen.' % (p['id'] if one else p['id'] + '.1', (' (in both its cells)' if len(pl) == 2 else ' (in all %d of its cells)' % len(pl)) if len(pl) > 1 and one else '',
                                                     '' if one else ' (it has %d pictures: `try.cmd %s` names them)' % (len(pl), p['id'])))
        nice = bool(p['decision'])
        labels = ['asset', 'help wanted'] + (['good first issue'] if p['id'] in GOOD else []) + (['nice to have'] if nice else []) + [WHERE.get(p['id'], 'hud')]
        was = issued.setdefault('piece:' + p['id'], p['tier'])
        done = 'now tier %s (was %s)' % (p['tier'], was) if ORDER.index(p['tier']) < ORDER.index(was) else ''
        notes = [NOTES[p['id']]] if p['id'] in NOTES else []
        if p['decision']: notes.append('Decided: %s. A higher tier is still welcome.' % p['decision'])
        if p['design']: notes.append('On purpose today: %s.' % p['design'])
        t = 'Redraw: %s (%s)' % (title_of(p), p['id'])
        add(p['id'], t, labels, body(t, labels, title_of(p, True), SEEN_WORDS[s], p['tier'], m, pic, cells, tl, ' '.join(notes), b, p.get('same')), done)
    # a piece issued before that has left the list (redrawn to a higher tier and ranked past what is shown, or gone from
    # the registry): its issue is closed too, not left open for good
    listed, byid = {p['id'] for _, p, _, _ in order}, {p['id']: p for p in PIECES}
    for k, was in sorted(issued.items()):
        pid = k[len('piece:'):] if k.startswith('piece:') else None
        if not pid or pid in listed or pid in BUNDLES: continue
        p = byid.get(pid)
        done = 'no longer a piece of the registry' if not p else 'now tier %s (was %s)' % (p['tier'], was) if ORDER.index(p['tier']) < ORDER.index(was) else ''
        if not done: continue
        t = 'Redraw: %s (%s)' % (title_of(p) if p else pid, pid)
        add(pid, t, ['asset'], '<!-- title: %s -->\n<!-- labels: asset -->\n\n%s.\n' % (t, done[0].upper() + done[1:]), done)
    for slug, t, where, what, text in UMBRELLAS:
        labels = ['asset', 'help wanted', where]
        add(slug, t, labels, '\n'.join(['<!-- title: %s -->' % t, '<!-- labels: %s -->' % ', '.join(labels), '', '### What it is', '', what, '',
                                        '### How it starts', '', text, '', '### Rules', '',
                                        '- Drawn by a person, or from a human-made source. No AI-generated or AI-upscaled pictures.',
                                        '- Licensed CC0 or CC BY 4.0, with the name to credit. [CONTRIBUTING.md](%sCONTRIBUTING.md#art)' % BLOB]) + '\n', '')
    json.dump(issued, open(ij, 'w', encoding='utf-8'), indent=1, sort_keys=True)

    def q(x): return "'" + x.replace('"', '”').replace("'", "''") + "'"      # (PowerShell: single quotes, no double ones)
    L = ['# The labels (once), then one issue a file, in priority order. Run in PowerShell from the repo; nothing here runs by itself.',
         '# Pictures are not uploaded by gh: open each issue, drag its .png onto the "(picture: ...)" words, then remove them.',
         "# The -enlarged.png files are the game's pictures enlarged: post them only if that is decided (the GAME PICTURE slot)."]
    used = {l for i in issues for l in i[2]}
    for lab, col in (('asset', '5319e7'), ('nice to have', 'c5def5'), ('nameplate', 'fbca04'), ('menu', 'fbca04'), ('hud', 'fbca04'), ('map', 'fbca04'), ('title', 'fbca04')):
        if lab in used: L.append('gh label create %s --repo %s --color %s --force' % (q(lab), REPO, col))
    L.append('')
    for n, t, labels, done in issues:
        if done: L.append('# %s: %s (close its issue)' % (n, done)); continue
        L.append('gh issue create --repo %s --title %s --label %s --body-file %s' % (REPO, q(t), q(','.join(labels)), q(os.path.join('out', 'issues', n + '.md'))))
    open(os.path.join(a.out, 'commands.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')

    def link(t): return 'https://github.com/%s/issues?q=%s' % (REPO, urllib.parse.quote('is:issue in:title "%s"' % t.replace('"', '')))
    P = ['<!-- title: Art that needs a hand -->', '<!-- labels: asset, help wanted -->', '',
         'xihdui is a preview: many pictures are still the game\'s own, enlarged. These are the ones that would change the game most, '
         'most first ([how they are ranked](%sASSETS.md#what-to-redo-next)). Each issue says what "done" means: the size, the cell, '
         'the score to beat and how to try yours in place.' % BLOB, '',
         'Pick one, say so in its issue, and draw. How: [CONTRIBUTING.md](%sCONTRIBUTING.md#art). No AI-generated or AI-upscaled '
         'pictures; your own work under CC0 or CC BY 4.0.' % BLOB, '']
    for n, t, labels, done in issues:
        P.append('- [%s] [%s](%s)%s' % ('x' if done else ' ', t.replace('[done] ', ''), link(t.replace('[done] ', '')),
                                         ' (good first issue)' if 'good first issue' in labels else ''))
    P += ['', 'Also left enlarged, where they show not yet found (finding one is a help too):', '']
    P += ['- %s: `%s` %d,%d-%d,%d' % ((w, s) + tuple(r)) for s, r, w in UNPLACED]
    open(os.path.join(a.out, 'pinned.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(P) + '\n')
    print('%d issue files in %s (%d done), commands.txt and pinned.md; nothing posted' % (len(issues), a.out, sum(1 for i in issues if i[3])))
    return 0

if __name__ == '__main__':
    sys.exit(main())
