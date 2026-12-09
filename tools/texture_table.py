"""Which HD picture xihdui binds in place of which game texture: every pair the build can make, in the order they are
packed into xh_textures.bin (tools\\build_textures.py: a texture's "faded:" and "extra:" pictures come after its own).

Each row: (mark, game texture, HD picture, what it is). The game texture is fonts\\out\\ref\\<name>.tex (tools\\game_refs.py
reads it from the player's game); the HD picture is fonts\\out\\ui\\<name>.png, made by the build's step for it
(tools\\build.py; the art scripts in ui\\). A pair is packed when its step made the picture this build: the step says so
(build.py's use()); one whose game texture, font or source is missing on this PC is left out, and the game's is drawn.
Each texture the game also makes uncompressed (fonts\\out\\ref\\<name>_u.tex) gets the same picture, after all of these.

Marks (build_textures.py says what each does): textN: a sheet of letters xihdui draws itself from glyph set N; faded:
the picture for draws whose colours fade; extra: another picture for that texture; keep: packed as it is, no mip
levels made from it; dup: a texture with another's picture; dxt5: packed as DXT5 blocks; cursor, markers, bars,
scroll, banner, token, logo, titlebtn, info, tabs: the pieces xihdui draws its own way. Several marks: "keep:tabs"."""

TEXTURES = [
    # the window titles, the title screen, the character list
    ('text4',      'menu2fon',    'menu2fon',        "window titles' letters (glyph set 4), and the sheet's other signs"),
    ('',           'georun',      'georun',          'the same sheet with GEO and RUN added'),
    ('',           'buttons',     'buttons',         'the menu buttons'),
    ('titlebtn',   'titlebutton', 'titlebutton',     "the title screen's buttons"),
    ('token',      'token',       'token',           'the security token'),
    ('logo',       'titlwin',     'titlwin',         "the title screen's logo"),
    ('banner',     'banners1',    'banners1',        "the title screen's expansion banners"),
    ('banner',     'banners2',    'banners2',        ''),
    ('banner',     'banners3',    'banners3',        ''),
    ('extra',      'banners3',    'banners4',        'the banners the game has none for'),
    ('keep:tabs',  'chattab',     'chattab',         "the chat window's tabs"),
    # icons
    ('',           'warning',     'warning',         "the warning triangle (PlayOnline's)"),
    ('',           'icons128',    'icons128',        'the small icon sheet'),
    ('extra',      'icons128',    'orb_yellow',      'the yellow "!" orb (Records of Eminence), for the green one tinted with the day ball over it (dll/xh/draw.c)'),
    ('',           'mesicon',     'mesicon',         "the menus' small blue round icons (PlayOnline's)"),
    ('',           'msgicon',     'msgicon',         "the Friend List's online status"),
    ('',           'itempearl',   'itempearl',       "the Linkpearl item's icon"),
    ('',           'ustatshd',    'ustatshd',        'the nameplate icons'),
    # letters xihdui draws itself
    ('text5',      'titlelabels', 'titlelabels',     "the title screen's letters (glyph set 5)"),
    ('keep:text7', 'wordtool',    'wordtool',        "the macro buttons' and keyboard's letters (set 7), with the sheet's own symbols and triangles"),
    ('text7',      'wordtool',    'titlelabels',     '(the same, where the icon sheet is not there to make the one above)'),
    ('extra',      'wordtool',    'tabtri',          'the triangle after "Storage Options"'),
    ('text6',      'charinfo',    'charinfo',        "the character list's information (glyph set 6)"),
    ('info',       'charinfo',    'charinfo',        '(its sheet as it is, where there is no font for it: xihdui reads "Face" on it)'),
    ('dxt5',       'bigfont',     'bigfont',         "the big font's sheet (the chat log, the Help line), Japanese too"),
    ('',           'compass',     'compass',         'the compass letters'),
    # windows (types 1 and 3; their pieces in two formats)
    ('',           'win1bg',      'win1bg',          "window type 1's stripes"),
    ('',           'hline',       'hline',           ''),
    ('',           'hcorner',     'hcorner',         ''),
    ('',           'win1side',    'win1side',        ''),
    ('',           'background',  'background',      ''),
    ('',           'hframe',      'hframe',          ''),
    ('',           'corner',      'corner',          ''),
    ('',           'vframe',      'vframe',          ''),
    ('',           'win3bg',      'win3bg',          "window type 3's stripes"),
    ('faded',      'corner',      'corner_faded',    "the corners' copies for the game's faded draws"),
    ('faded',      'hcorner',     'hcorner_faded',   ''),
    # the HUD pieces (ui\hud.py)
    ('keep',       'icons256',    'icons256',        '(the icons, where the macro letters\' sheet above does not take this texture)'),
    ('',           'parts',       'parts',           "the Target window's parts"),
    ('',           'netarrow',    'netarrow',        'the network arrows'),
    ('bars',       'bars',        'bars',            'the bars (HP, MP, TP): their caps and fill'),
    ('',           'compassring', 'compassring',     ''),
    ('',           'compassdot',  'compassdot',      ''),
    ('scroll',     'scroll',      'scroll',          'the scroll bars'),
    ('markers',    'markers',     'markers',         "the map's markers"),
    ('',           'maparrow',    'maparrow',        "the map's arrow"),
    ('extra',      'maparrow',    'maparrow_player', "the player's map point (the sheet's bottom left cell tinted red: dll/xh/draw.c)"),
    ('dup',        'at_open',     'at_open',         "the chat's bracket ball (the compass dot's texture)"),
    ('',           'at_close',    'at_close',        ''),
    ('',           'markblue',    'markblue',        ''),
    ('',           'itemslot',    'itemslot',        "the equipment menu's slot tiles"),
    ('',           'slant',       'slant',           ''),
    # the item badges, the nations' crests
    ('',           'itemgenr',    'itemgenr',        'the item badges (Aug, Rare, Ex, Tmp)'),
    ('',           'itm2genr',    'itm2genr',        '(Alt, Rare, Ex, Tmp)'),
    ('',           'bcre',        'bcre',            "Bastok's crest"),
    ('',           'scre',        'scre',            "San d'Oria's"),
    ('',           'wcre',        'wcre',            "Windurst's"),
    ('',           'jcre',        'jcre',            "Jeuno's"),
    ('',           'acre',        'acre',            "Aht Urhgan's"),
    ('',           'adcre',       'adcre',           "Adoulin's"),
    ('',           'mcre',        'mcre',            "the Shadow Lord's"),
    # second pictures for textures above
    ('extra',      'parts',       'wedge',           "the Target window's side wedges"),
    ('extra',      'bars',        'bars_track',      "the bars' track"),
    ('extra',      'scroll',      'scroll_track',    "the scroll bars' track"),
    ('cursor',     'cursor',      'cursor',          'the menu cursor'),
]

def check():
    """each (mark, texture) once; each "extra" and "faded" after its texture's own"""
    seen, own = set(), set()
    for mark, tex, pic, what in TEXTURES:
        assert (mark, tex) not in seen, (mark, tex)
        seen.add((mark, tex))
        if mark in ('extra', 'faded'): assert tex in own, ('%s:%s before its own' % (mark, tex))
        else: own.add(tex)

check()
