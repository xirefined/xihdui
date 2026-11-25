"""The fonts xihdui draws its letters from, one per role, and where each is on this PC.
Each role has the font xihdui is made with (several are commercial) and, where there is one, a free alternative; the
user picks one of those, another font of their own (untested), or none (that piece stays the game's own). The free
alternatives come with xihdui (fonts\\free, each with its licence); the made-with fonts are never shipped: each is read
from the PC's installed fonts, or from a fonts folder beside the build (build.cmd's).
tools\\build.py asks and saves the choice (fonts.json in its work folder) and hands it to the scripts in the
environment (XIHDUI_FONTS: {role: path}); a script run by hand finds the made-with font where Windows keeps it.
usage: fontroles.py  (lists every role and what is found)"""
import glob, json, os, re

here = os.path.dirname(os.path.abspath(__file__))
FREE = os.path.normpath(os.path.join(here, '..', 'fonts', 'free'))

class Role:
    def __init__(self, key, draws, font, keys, alt=None, alt_keys=(), alt_from='', required=False, alt_free=True, tell=''):
        self.key, self.draws, self.font, self.keys = key, draws, font, keys
        self.alt, self.alt_keys, self.alt_from, self.required = alt, alt_keys, alt_from, required
        self.alt_free = alt_free     # (the alternative a free font: the release test, --fonts free, takes only those)
        self.tell = tell             # said in game when neither font was found (the piece stays the game's)

GYRE = 'CTAN: ctan.org/pkg/tex-gyre (GUST Font License)'
ROLES = [
    Role('names', 'names over characters, party names', 'Helvetica Condensed Oblique', ['helveticacondensedoblique'],
         'TeX Gyre Heros Cn Italic', ['texgyreheroscnitalic'], GYRE, required=True),
    Role('damage', 'damage numbers', 'Helvetica Condensed Bold Oblique', ['helveticacondensedboldoblique'],
         'TeX Gyre Heros Cn Bold Italic', ['texgyreheroscnbolditalic'], GYRE, required=True),
    Role('menu', 'menu labels and buttons (the small font), the number on a chat tab', 'Nimbus Sans L Bold Italic',
         ['nimbussanlbolditalic', 'nimbussanslbolditalic', 'nimbussansbolditalic'], 'TeX Gyre Heros Bold Italic', ['texgyreherosbolditalic'], GYRE,
         required=True),
    Role('labels', 'title screen button letters, rank letters', 'Nimbus Sans L Bold', ['nimbussanlbold', 'nimbussanslbold', 'nimbussansbold'],
         'TeX Gyre Heros Bold', ['texgyreherosbold'], GYRE),
    Role('regular', 'rank letters', 'Nimbus Sans L Regular', ['nimbussanlregular', 'nimbussanslregular', 'nimbussansregular'],
         'TeX Gyre Heros Regular', ['texgyreherosregular'], GYRE),
    Role('biglatin', 'the big font\'s Latin letters (the chat log, the Help line)', 'Nimbus Sans L Bold Condensed',
         ['nimbussanlconbold', 'nimbussanslboldcond', 'nimbussanslboldcondensed', 'nimbussansnarrowbold'], 'TeX Gyre Heros Cn Bold',
         ['texgyreheroscnbold'], GYRE),
    Role('kana', 'the big font\'s kana, kanji and symbols (the chat log, the Help line)', 'FOT-Rodin Pro DB',
         ['fotrodinprodb'], 'Noto Sans JP Medium', ['notosansjpmedium', 'sourcehansansjpmedium'],
         'github.com/notofonts/noto-cjk (SIL Open Font License)'),
    Role('titles', 'window titles ("Help", "Network", ...)', 'Bookman Old Style Bold', ['bookmanoldstylebold'],
         'Arvo Bold Italic', ['arvobolditalic'], 'Google Fonts: fonts.google.com/specimen/Arvo (SIL Open Font License)'),
    Role('abbrev', 'job and race abbreviations, GEO and RUN', 'Courier New Bold', ['couriernewbold'],
         'Arvo Bold', ['arvobold'], 'Google Fonts: fonts.google.com/specimen/Arvo (SIL Open Font License)'),
    Role('charinfo', 'the character list\'s information and race names', 'MistralMN', ['mistralmn']),
    Role('chancery', 'the compass letters (N E S W), "Prev" and "Next"', 'Monotype Corsiva',
         ['monotypecorsivaregular', 'monotypecorsiva'], 'TeX Gyre Chorus', ['texgyrechorusregular', 'texgyrechorusmediumitalic', 'z003mediumitalic', 'urwchancerylmediumitalic'],
         GYRE),
    Role('symbols', 'the male and female signs, the title music\'s note', 'Segoe UI Symbol', ['segoeuisymbolregular'],
         'Noto Sans Symbols 2', ['notosanssymbols2regular'], 'Google Fonts (SIL Open Font License)'),
    Role('gmsign', 'the GM sign\'s letters (over a Game Master\'s name)', 'Georgia Bold Italic', ['georgiabolditalic'],
         'Rockwell Bold Italic', ['rockwellbolditalic'], 'with Microsoft Office', alt_free=False,
         tell='Neither Georgia Bold Italic (it comes with Windows) nor Rockwell Bold Italic (with Microsoft Office) was '
              'found when the HD files were built: the GM sign keeps the game\'s own. Install one, then /xh build.'),
]
BY_KEY = {r.key: r for r in ROLES}

def norm(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())

def font_dirs(extra=()):
    """where fonts are looked for: the folders given (build.cmd's fonts folder), the user's and Windows' own, then
    the free ones that come with xihdui"""
    return [d for d in list(extra) + [os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts'),
                                       os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'), FREE] if os.path.isdir(d)]

def scan(extra=()):
    """{normalised family + style: path} of every font file in those folders (the first found wins)"""
    from PIL import ImageFont
    found = {}
    for d in font_dirs(extra):
        for f in sorted(glob.glob(os.path.join(d, '*'))):
            if not f.lower().endswith(('.ttf', '.otf')): continue
            try: fam, sty = ImageFont.truetype(f, 10).getname()
            except Exception: continue
            found.setdefault(norm((fam or '') + (sty or '')), f)
    return found

def name_of(p):
    from PIL import ImageFont
    try: return norm(''.join(x or '' for x in ImageFont.truetype(p, 10).getname()))
    except OSError: return ''

def find(keys, found):
    for k in keys:
        if k in found: return found[k]
    return None

def path(key):
    """the font chosen for a role (XIHDUI_FONTS), or, run by hand, the made-with font where Windows keeps it; None
    when there is none (the piece stays the game's)"""
    env = os.environ.get('XIHDUI_FONTS')
    if env:
        p = json.loads(env).get(key)
        return p if p and os.path.exists(p) else None
    return find(BY_KEY[key].keys, scan([os.path.join(here, '..', 'fonts', 'out', 'extfonts')]))

if __name__ == '__main__':
    found = scan([os.path.join(here, '..', 'fonts', 'out', 'extfonts')])
    for r in ROLES:
        print(f'{r.key:9} {r.font}: {find(r.keys, found) or "-"}')
        if r.alt: print(f'{"":9} {r.alt} (free): {find(r.alt_keys, found) or "-"}')
