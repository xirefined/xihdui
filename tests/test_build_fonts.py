"""tools/build.py's font choice: /xh build's window (--from-game, behind the game) never stops to ask; build.cmd does.
usage: python tests/test_build_fonts.py"""
import builtins, io, os, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, '..', 'tools'))
import build, fontroles
build.fontroles = fontroles                     # (build.py imports it once its libraries are checked)
fails = 0
def check(ok, what):
    global fails
    print(('ok    ' if ok else 'FAIL  ') + what)
    if not ok: fails += 1
class Tty(io.StringIO):
    def isatty(self): return True
asked = []
def answer(prompt=''):
    asked.append(prompt); return ''
real_input, real_stdin, real_say = builtins.input, sys.stdin, build.say
builtins.input, sys.stdin = answer, Tty()
said = []
build.say = lambda *a: said.append(' '.join(str(x) for x in a))
try:
    with tempfile.TemporaryDirectory() as d:
        saved = os.path.join(d, 'fonts.json')
        fonts, kinds = build.choose_fonts(saved, 'saved', [], ask=False)
        check(not asked, 'from the game, nothing saved: no question (%d asked)' % len(asked))
        check(all(fonts.get(r.key) for r in fontroles.ROLES if r.required), 'every required part has a font')
        check(any('started from the game' in s for s in said), 'the window says it builds with these')
        check(os.path.exists(saved), 'the choice is saved')
        os.remove(saved); said.clear()
        build.choose_fonts(saved, 'saved', [], ask=True)
        check(len(asked) == 1 and 'Enter to build with these' in asked[0], 'build.cmd, nothing saved: asks once (%r)' % asked)
        asked.clear()
        build.choose_fonts(saved, 'saved', [], ask=False)
        build.choose_fonts(saved, 'saved', [], ask=True)
        check(not asked, 'with the choice saved: no question either way')
        # a part that took none for want of its font (the GM sign, Georgia Bold Italic) takes it once it is installed,
        # as the in-game message says ("Install it, then /xh build"); one the player declined stays as chosen
        real_scan = fontroles.scan
        try:
            here_ = real_scan([])
            gpath = here_.get('georgiabolditalic') or os.path.join(d, 'georgiaz.ttf')
            if not os.path.exists(gpath): open(gpath, 'wb').close()
            without = {k: v for k, v in here_.items() if k != 'georgiabolditalic'}
            os.remove(saved)
            fontroles.scan = lambda extra=(): dict(without)
            fonts, kinds = build.choose_fonts(saved, 'saved', [], ask=False)
            check(kinds['gmsign'] == 'none', 'the GM sign\'s font missing: none (%s)' % kinds['gmsign'])
            fontroles.scan = lambda extra=(): dict(without, georgiabolditalic=gpath)
            asked.clear()
            fonts, kinds = build.choose_fonts(saved, 'saved', [], ask=False)
            check(kinds['gmsign'] == 'made-with' and fonts['gmsign'] == gpath and not asked, 'installed since: taken at the next /xh build (%s)' % kinds['gmsign'])
            import json
            j = json.load(open(saved, encoding='utf-8')); j['gmsign'] = {'kind': 'none', 'path': None, 'declined': True}
            open(saved, 'w', encoding='utf-8').write(json.dumps(j))
            fonts, kinds = build.choose_fonts(saved, 'saved', [], ask=False)
            check(kinds['gmsign'] == 'none', 'declined by the player: kept (%s)' % kinds['gmsign'])
        finally:
            fontroles.scan = real_scan
        # /xh build's window never asks where the game is: it stops, and says how (its message reaches the chat)
        real_root, real_reg = build.root, build.registry_games
        build.root, build.registry_games = d, (lambda: [])
        asked.clear()
        try:
            try: build.find_game(None, None, os.path.join(d, 'work'), ask=False); stopped = False
            except SystemExit as e: stopped = '--game' in str(e.code)
            check(stopped and not asked, 'from the game, the game not found: stopped with the --game hint, nothing asked')
        finally:
            build.root, build.registry_games = real_root, real_reg
finally:
    builtins.input, sys.stdin, build.say = real_input, real_stdin, real_say
print('test_build_fonts.py: %s' % ('all passed' if not fails else '%d FAILED' % fails))
sys.exit(1 if fails else 0)
