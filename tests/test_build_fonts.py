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
finally:
    builtins.input, sys.stdin, build.say = real_input, real_stdin, real_say
print('test_build_fonts.py: %s' % ('all passed' if not fails else '%d FAILED' % fails))
sys.exit(1 if fails else 0)
