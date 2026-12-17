"""Every piece of art xihdui draws or replaces: its tier, how it is made, what it is made from, and how it is checked
against the game's (tools\\assetcheck.py). ASSETS.md's tier table is written from this (tools\\asset_table.py);
change a piece here, not there.

Tiers (ASSETS.md, "Tiers"):
  S  human made              a person made the HD picture itself
  A  human-made source     a human-made source (a font, a picture) that AI-written code renders, fits or tints
  B  made by AI-written code shapes, gradients and lighting computed by code, fitted to the game's pixels
  C  enlarged                the game's own picture enlarged by ordinary resampling (or repeated): nothing recreated
  D  AI upscaled             enlarged by a learned upscaler (none)
  F  AI generated            made by an image-generating model (none)

check: a list of (sheet, region, metric[, hd file]) checked at the game's size; region (x0, y0, x1, y1) in the
game's texels or None for the whole sheet; metric 'art' (shape, alpha and colour) or 'place[:cell]' (fonts: where
the letters' ink is and how big, cell by cell; never their weight). None: not a texture of the game's (see how).
design: a difference from the game's made on purpose (shown beside its score).
decision: what was decided on a piece that does not pass ('as is' or 'rework', with the date)."""

PASS = 85          # a check scoring under this is flagged for a decision

GAME = "Square Enix's (from your install, not shipped)"
METAL = '"Metal ball" by sannas66 (its shape; material and lights by xihdui), rendered in Blender (ui\\blender_ball.py)'
CRESTS = [('bcre', 'bastok'), ('scre', 'sandoria'), ('wcre', 'windurst'), ('jcre', 'jeuno'), ('acre', 'ahturhgan'),
          ('adcre', 'adoulin'), ('mcre', 'shadowlord')]   # (the nations' crest textures: tools\build.py, ui\crests.py)

def P(id, piece, tier, made, sources, licence, repo, check=None, design='', decision='', same=False):
    return dict(id=id, piece=piece, tier=tier, made=made, sources=sources, licence=licence, repo=repo, check=check,
                design=design, decision=decision, same=same)

# A nameplate icon not drawn anew: its large cell (32 texels) on the nameplate sheet, and its small cell (16) on that sheet and
# on the small icon sheet, made from the large one (ui\icons128.py, FROM_LARGE). same: one drawn picture serves all three
# (tools\pieces.py), the small ones as see-through as the game's small cell.
SMALL_FROM_LARGE = "its small cells that large cell made small (twice the game's small cell's detail)"
def NP(id, piece, large, small):
    (x, y), (a, b) = large, small
    return P(id, piece + ' (a nameplate icon, large and small)', 'C', 'enlarged', GAME + ': its large cell enlarged smoothly; ' + SMALL_FROM_LARGE, '', 'no',
             [('ustatshd', (x, y, x + 32, y + 32), 'art'), ('ustatshd', (a, b, a + 16, b + 16), 'art'), ('icons128', (a, b, a + 16, b + 16), 'art')],
             design="its small cells the large drawing made small, where the game's are a separate, rougher one", same=True)
def SM(id, piece, small):
    a, b = small
    return P(id, piece + ' (a small nameplate icon: the game has no large one)', 'C', 'enlarged', GAME, '', 'no',
             [('ustatshd', (a, b, a + 16, b + 16), 'art'), ('icons128', (a, b, a + 16, b + 16), 'art')], same=True)

PIECES = [
    # --- text: the glyph atlas (xihdui draws these letters itself; checked by fonts\fit_glyphs.py and fit_small.py)
    P('names', 'Names over characters, party names', 'A', 'font', 'Helvetica Condensed Oblique (Linotype)', 'installed font', 'no'),
    P('damage', 'Damage numbers', 'A', 'font', 'TeX Gyre Heros Cn Bold Italic (GUST)', 'comes with xihdui', 'no'),
    P('labels', 'Menu labels and buttons (the small font), the macro book buttons', 'A', 'font', 'Nimbus Sans L Bold Italic (URW)', 'installed font', 'no'),
    P('wintitles', 'Window titles drawn by xihdui, their digits and punctuation', 'A', 'font', 'Bookman Old Style Bold, slanted (Monotype)', 'installed font', 'no'),
    P('ellipsis', 'The ellipsis after a shortened name', 'B', 'drawn', 'three discs, the names\' period\'s size', '', 'code'),
    P('slash', 'The fraction slash (33/50)', 'B', 'drawn', 'a stroke as thick as the digits\' stems', '', 'code'),
    P('prompts', 'Controller buttons and the Numpad + keycap in menu hints', 'A', 'provided', "Kenney's Input Prompts", 'CC0', 'ui\\prompts'),
    P('underscore', 'The underscore in the title screen\'s version', 'A', 'font', 'Helvetica Condensed Oblique (Linotype)', 'installed font', 'no'),
    P('helpline', 'The Help line and the title screens\' bottom line (scrolling, holding, fading)', 'A', "game's", 'the big font\'s letters, below; timing by code', '', 'code'),
    # --- the big font (the chat log and every big-font line)
    P('bigfont', 'The big font\'s letters (chat log, Help line; Latin, kana, kanji)', 'A', 'font',
      'Nimbus Sans L Condensed Bold (URW) for Latin, FOT-Rodin Pro DB (Fontworks) for kana and kanji; cells it cannot name are ' + GAME + ', enlarged',
      'installed fonts', 'no', [('bigfont', None, 'place:32')]),
    # --- the character list
    P('charinfo', 'Character list information (name, World, Race, Job, Level, Area), the race names as pictures', 'A', 'font',
      'Mistral (Monotype/ITC)', 'installed font', 'no', [('charinfo', None, 'place')]),
    P('viewwords', 'The Change View hint\'s words without Mistral (with it, in that font)', 'C', 'enlarged', GAME + ' letters on the character list\'s sheet, enlarged', '', 'no'),
    P('signs_ci', 'The female and male signs on the character list', 'B', 'drawn',
      'traced from ' + GAME + ' as vector outlines, at their true weight, outlined as the Mistral race names beside them', '', 'code',
      [('charinfo', (183, 29, 209, 61), 'art'), ('charinfo', (214, 30, 249, 60), 'art')],
      design='the game\'s brush strokes kept (traced from how much of each texel is fill, never thickened), the edge smoothed along it, the race names\' own outline round them: ui\\gender_signs.py, fonts\\charinfo_art.py'),
    P('titlelabels', 'Title screen button letters ("Select Character", "Accept")', 'A', 'font', 'TeX Gyre Heros Bold (GUST), not an exact match: the game\'s own font isn\'t known', 'comes with xihdui', 'no',
      [('titlelabels', None, 'place')]),
    # --- the window title sheet (menu2fon)
    P('menu2fon', 'Title letters, job and race abbreviations, rank letters and digits on the window title sheet', 'A', 'font',
      'Bookman Old Style Bold, slanted, and Courier New Bold (Monotype); Nimbus Sans L (URW)', 'installed fonts', 'no', [('menu2fon', (0, 19, 256, 256), 'place')]),
    P('signs_m2', 'Male and female signs on the window title sheet', 'B', 'drawn', 'the character list\'s (traced from ' + GAME + ') made smaller', '', 'code',
      [('menu2fon', (114, 0, 162, 18), 'art')],
      design='the character list\'s two signs made smaller (one look for both), each fitted into the game\'s here with its outline; the game\'s are rough 11-texel pixel art, so the score is low: ui\\menu2fon_extras.py'),
    P('dots', 'The four "Downloading data" dots', 'B', 'drawn', 'discs at the game\'s centres, sizes and shade', '', 'code'),
    P('ringdots', 'The title music\'s ring of dots', 'B', "game's", 'the dots above, placed on an even ring by code', '', 'code'),
    P('playonline', 'The PlayOnline logo', 'A', 'provided', 'a larger copy of the logo (Square Enix\'s), its trademark sign left out', '', 'ui\\art\\playonline.png',
      [('menu2fon', (0, 0, 72, 19), 'art')], decision='as is (2026-10-27)'),
    P('georun', 'GEO and RUN', 'A', 'font', 'Courier New Bold (Monotype); the Japanese labels around them ' + GAME + ', enlarged', 'installed font', 'no',
      [('georun', None, 'place')]),
    # --- windows (window type 1)
    P('stripes', 'Window background stripes (types 1 and 3; the title screens\' overlay)', 'C', 'exact', GAME + ', repeated at 4x', '', 'no',
      [('win1bg', None, 'art'), ('background', None, 'art'), ('win3bg', None, 'art')]),
    P('trim', 'Silver trim along the top, through the titles, along the bottom', 'B', 'drawn', 'fitted to ' + GAME, '', 'code',
      [('hline', None, 'art'), ('hframe', None, 'art')], design='a bright core with a soft glow, in place of the game\'s three hard rows', decision='as is (2026-10-27): a little thinner than the game\'s'),
    P('corners', 'Window corner pieces (and their faded copies)', 'B', 'drawn', 'fitted to ' + GAME, '', 'code',
      [('corner', None, 'art'), ('hcorner', None, 'art')], design='drawn as the trim: a core and a glow', decision='as is (2026-10-27): intended'),
    P('sides', 'Window side pieces (the faint line down the sides)', 'B', 'drawn', '', '', 'code',
      [('vframe', None, 'art'), ('win1side', None, 'art')], design='left transparent', decision='as is (2026-10-27): intended'),
    # --- menus, HUD, title screens
    P('buttons', 'Menu buttons (pills)', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', [('buttons', None, 'art')]),
    P('chattabs', "Chat window's tabs", 'B', 'drawn', 'fitted to ' + GAME + '; the rest of its sheet as it was, enlarged', '', 'code',
      [('chattab', (0, 0, 64, 20), 'art'), ('chattab', (0, 20, 22, 40), 'art')], design="its rim drawn freely: one even bevel, a soft grey edge in place of the game's nearly black corners, right side and bottom"),
    P('titlebutton', 'Title screen buttons', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', [('titlebutton', None, 'art')]),
    P('cursor', 'Menu cursor (six frames)', 'B', 'drawn', 'fitted to ' + GAME + "", '', 'code',
      [('cursor', None, 'art')], design="a cut glass gem on the game's outline (its corners fitted to the six frames), its facets reaching a thin even border, a ridge down the head and a + on the tail, each facet the game's colour frame by frame, one sheen sweeping up it as the game's does", decision='redrawn and accepted at 71.1 (2026-11-29); the only style since 2026-11-29'),
    P('triangles', 'Submenu triangles (the red ones beside "Locked" are a picture of their own: ui/locktri.py, on screen only)', 'B', 'drawn', 'fitted to ' + GAME, '', 'code',
      [('icons256', (240, 80, 256, 108), 'art', 'wordtool')],   # (the picture the game gets: tools\build.py, wordtool)
      design='one even fill with soft edges and slightly rounded corners (0.15 texels), no dark edge or back column: as the buttons\' letters beside it (the game\'s shading dropped); with the shading even the DLL draws it solid over its shadow, and that shadow soft and as near as the letters\''),
    P('flags', 'Red flags beside the target window and the menus', 'B', 'drawn', 'fitted to ' + GAME, '', 'code',
      [('parts', (39, 35, 60, 47), 'art'), ('parts', (35, 49, 62, 62), 'art')], design="cut as gems as the menu cursor is: two faces either side of a ridge, each the game's colour, a thin sharp light along the ridge, edges lit as glass, a thin even dark red border", decision='redrawn and accepted (2026-11-29)'),
    P('wedges', 'Target window\'s side wedges', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', None,
      design='drawn for the shape the game stretches its small flag to (its colour at the join the window frame\'s): judged in the replayer against the game\'s Target window'),
    P('tabtri', 'The triangle after "Storage Options"', 'B', 'drawn', 'its shape the one in ' + GAME + ', drawn in code as a letter is', '', 'code', None,
      design='as a letter of the words it follows: their fill, outline and opacity'),
    P('brackets', 'The chat log\'s auto-translate brackets (a green and a red ball)', 'B', 'drawn',
      'a ball lit as ' + GAME + ' (its highlight where theirs is; the red one lit along its right edge), its colours a ramp from the game ball\'s', '', 'code', [('at_open', None, 'art'), ('at_close', None, 'art')],
      decision='redrawn and accepted (2026-11-29): both brackets as thick as the game\'s'),
    P('markblue', "The blue map dot (players, on the map screen and ximap's map)", 'B', 'drawn',
      "the bars' end-cap ball (as the red player ball), its light and shade " + GAME + ' ball', '', 'code', [('markblue', None, 'art')],
      design="a party member's name's light cyan (its tint c0618080), not the game ball's navy", decision='as is (2026-11-24)'),
    P('itemslot', "The equipment menu's slot tiles", 'B', 'drawn', 'fitted to ' + GAME + " (its bevel's greys)", '', 'code',
      [('itemslot', None, 'art')]),
    P('gmsign', "The GM sign (over a Game Master's name, and the small icon sheet's)", 'B', 'drawn',
      "drawn anew: the game's triangle from its edges, on a red bar; Georgia Bold Italic letters outlined in dark; " + GAME + ' colours', 'installed font', 'code',
      [('ustatshd', (96, 96, 128, 128), 'art'), ('ustatshd', (16, 32, 32, 48), 'art'), ('icons128', (16, 32, 32, 48), 'art')],
      decision='drawn again (2026-10-30)'),
    P('question', "The new adventurer's question mark (a nameplate icon)", 'A', 'drawn',
      "Times New Roman's question mark (Monotype), outlined, its dot round, as rounded solids rendered in Blender (ui/blender_question.py; one lit by code and a flat one by ui/question_mark.py kept beside it)", 'font (a picture of it)', 'ui\\art\\question_cg.png, ui\\art\\question_drawn.png, ui\\art\\question_flat.png',
      [('ustatshd', (224, 0, 256, 32), 'art'), ('ustatshd', (16, 16, 32, 32), 'art'), ('icons128', (16, 16, 32, 32), 'art')], decision='as is (2026-11-24): one picture everywhere the icon is used'),
    P('exclaim', 'The green "!" and red "-" of the OK, Take, Cancel and Drop buttons', 'A', 'drawn',
      "Times New Roman Bold's exclamation mark (Monotype), its stem, slanted, with an oval dot (ui/exclaim.py); the bar drawn in code", 'font (a picture of it)', 'ui\\art\\exclaim.png',
      [('bars', (1, 18, 9, 30), 'art')]),
    P('returnarrow', 'The cyan arrow of the Return button (the delivery box)', 'B', 'drawn',
      "a polygon in code (ui/hud.py): a stem turning into a bar with an arrowhead, of even width, in the game's cyan; fitted to " + GAME, '', 'code',
      [('bars', (19, 18, 32, 29), 'art')], design="its width even and its edges clean where the game's is lumpy"),
    P('bangorbs', 'The green, red and yellow "!" in a glass ball (nameplate icons, and the small icon sheet\'s)', 'A', 'drawn',
      "the menus' \"!\" (Times New Roman Bold's stem, ui/exclaim.py), a rounded solid in a ball of glass, modelled and rendered in Blender (ui/blender_orb.py; one drawn by code, ui/bang_orb.py, kept beside it), fitted to " + GAME + "; the yellow one (the Records of Eminence's, which the game makes of the green orb with its yellow day ball over it) in the same glass, tinted yellow",
      'font (a picture of it)', 'ui\\art\\orb_green.png, ui\\art\\orb_red.png, ui\\art\\orb_yellow.png, ui\\art\\orb_green_drawn.png, ui\\art\\orb_red_drawn.png',
      [('ustatshd', (64, 64, 96, 96), 'art'), ('ustatshd', (224, 64, 256, 96), 'art'), ('ustatshd', (48, 0, 64, 16), 'art'), ('icons128', (48, 0, 64, 16), 'art'),
       ('ustatshd', (48, 48, 64, 64), 'art'), ('icons128', (48, 48, 64, 64), 'art')],
      design="clear glass, darker than the game's, its light set out as the game's; the \"!\" rounded and in its middle; one picture everywhere the icon is used"),
    P('linkpearl', "The linkpearl (a nameplate icon, tinted by the game with the linkshell's colour)", 'B', 'drawn',
      "a ball and a matching pair of claws modelled in code, in nacre made of Blender's own noise (no one's art), lit and rendered by ui\\blender_pearl.py; its light and colours after " + GAME, '',
      'ui\\art\\linkpearl.png', [('ustatshd', (0, 64, 32, 96), 'art'), ('ustatshd', (0, 16, 16, 32), 'art'), ('icons128', (0, 16, 16, 32), 'art')],
      design="a true ball where the game's is cut flat below; one matching pair of hooks, turned away, with an open gap between them; the nacre's colours in slow clouds, the game's dither left out; its shade deeper, for the game doubles the linkshell's colour", decision='accepted at 79.8 (2026-11-25)'),
    P('itempearl', "The Linkpearl item's icon (in the item lists, and large beside the item's description; tinted by the game with the linkshell's colour)", 'B', 'drawn',
      "the nameplate's linkpearl (ui\\art\\linkpearl.png), moved to where the item's sits in its square by ui\\item_linkpearl.py; its outline fitted to " + GAME, '',
      'ui\\art\\linkpearl.png', [('itempearl', None, 'art')],
      design="the nameplate's pearl, so the two are one thing: a true ball, one matching pair of hooks with an open gap between them where the game's item has its lower hook nearer the ball"),
    P('infoicon', 'The blue "i" (a nameplate icon)', 'B', 'drawn',
      "a ball with a bar and a dot raised on it (Blender's own icosphere, sculpted, coloured and lit by ui/blender_icons.py; a flat picture by ui/info_icon.py kept beside it), their sizes fitted to " + GAME, '', 'ui\\art\\info_cg.png, ui\\art\\info_flat.png',
      [('ustatshd', (32, 160, 64, 192), 'art')], design='made even and in the middle (the game\'s dot and bar are a little off it)'),
    P('dotsicon', 'The three blue dots (a nameplate icon, and the small icon sheet\'s)', 'B', 'drawn',
      "drawn flat by code (ui/flat_icons.py: Away of the Friend List's online status), its shapes and colours fitted to " + GAME, '', 'ui\\art\\dots_flat.png',
      [('ustatshd', (96, 64, 128, 96), 'art'), ('ustatshd', (32, 0, 48, 16), 'art'), ('icons128', (32, 0, 48, 16), 'art')],
      design='one picture everywhere the icon is used'),
    P('mesicon', "The menus' small blue round icons (To List, Messages, Online Stat. and nine more)", 'A', 'provided',
      "PlayOnline's own copies, twice the game's size, read from the player's PlayOnline (its skins, unscrambled by ui/pol_icons.py); the sheet's disk, arrow, envelope and speech bubble the game's, enlarged", '', 'no',
      [('mesicon', (0, 0, 64, 48), 'art')], design='the same drawings as the game\'s, larger'),
    P('polsphere', "The nameplates' blue sphere (and the small icon sheet's)", 'A', 'provided',
      "PlayOnline's sphere from its wallpaper, read from the player's PlayOnline (ui/pol_icons.py): its lines and light, turned as the game's, on the game's blue", '', 'no',
      [('ustatshd', (224, 32, 256, 64), 'art'), ('ustatshd', (0, 0, 16, 16), 'art'), ('icons128', (0, 0, 16, 16), 'art')], design='its lines as PlayOnline draws them; the game\'s colours'),
    P('warning', 'The warning triangle (the game\'s messages)', 'A', 'provided',
      "PlayOnline's warning triangle from its help pictures, read from the player's PlayOnline (ui/pol_icons.py), in the game's triangle's place", '', 'no',
      [('warning', None, 'art')], design='a different drawing from the game\'s (round corners, a heavy outline), chosen for its sharpness; '
      'kept 4 texels in from the game\'s triangle, where the game stops drawing its texture (its corners were cut there)',
      decision='as is, inset (2026-11-29)'),
    P('statusicons', "The Friend List's online status (Online, Away, Invisible) and its page", 'B', 'drawn',
      "drawn flat by code (ui/flat_icons.py), their shapes and colours fitted to " + GAME, '', 'code',
      [('msgicon', (0, 0, 32, 32), 'art'), ('msgicon', (32, 0, 64, 32), 'art'), ('msgicon', (0, 32, 32, 64), 'art'), ('msgicon', (32, 32, 64, 64), 'art')],
      design='one ring and one face for the round three; made even and in the middle'),
    P('staricon', 'The yellow star (a nameplate icon, and the small icon sheet\'s)', 'B', 'drawn',
      "a five-pointed star with straight sides, flat, gold shaded as the game's by a smooth gradient, a thin dark edge (ui/star_icon.py), fitted to " + GAME, '', 'ui\\art\\star_flat.png, ui\\art\\star_small.png',
      [('ustatshd', (192, 64, 224, 96), 'art'), ('ustatshd', (112, 16, 128, 32), 'art'), ('icons128', (112, 16, 128, 32), 'art')],
      design='every point and side made even; the shading smooth where the game\'s is dithered, its contrast raised'),
    P('seball', 'The Square Enix ball (a nameplate icon)', 'B', 'drawn',
      "Square Enix's E, as its logo's SVG has it (outline and colours), a plain picture on a grey ball lit in Blender, inside a ball of glass (ui/blender_orb.py, piece se); after " + GAME,
      "Square Enix's (its logo)", 'ui\\art\\se_ball.png',
      [('ustatshd', (192, 96, 224, 128), 'art')],
      design="the E whole, straight and unshaded, where the game's is half lost in a reflection"),
    P('arrowsorb', 'The two arrows in a ball (a nameplate icon, and the small icon sheet\'s)', 'B', 'drawn',
      "two arrows chasing round a circle, each a third of a turn with a large head, its tail cut parallel to the other's head; flat-faced solids in the green and red \"!\" orbs' glass, modelled and rendered in Blender (ui/blender_orb.py, piece arrows); after " + GAME, '', 'ui\\art\\orb_arrows.png',
      [('ustatshd', (224, 96, 256, 128), 'art'), ('ustatshd', (96, 32, 112, 48), 'art'), ('icons128', (96, 32, 112, 48), 'art')],
      design="drawn anew rather than traced: the game's arrows are a blur at 32 texels; their green and orange and their layout kept, the shape made clean"),
    P('globem', 'The M globe (a nameplate icon)', 'B', 'drawn',
      "the Earth as a ball lit as the \"i\" is, its land Natural Earth's (1:110m, public domain), a white M raised on it in the compass letters' font (Monotype Corsiva), outlined; modelled and rendered in Blender (ui/blender_icons.py, piece globe; ui/globe_icon.py); after " + GAME,
      'public domain (the map); the font a picture of it', 'ui\\art\\globe_cg.png, ui\\art\\ne_land.png',
      [('ustatshd', (64, 96, 96, 128), 'art'), ('ustatshd', (80, 32, 96, 48), 'art'), ('icons128', (80, 32, 96, 48), 'art')], design="a clear map where the game's globe is a blur; its blue and green kept"),
    P('wakaba', 'The wakaba mark (a nameplate icon: the trial player)', 'B', 'drawn',
      "the standard beginner's mark (two halves, yellow and green, in a black outline, running out through its point), flat, laid on the cell in perspective as the game's is, each half's colour a gradient fitted to the game's (ui/wakaba_icon.py); after " + GAME, '', 'ui\\art\\wakaba.png',
      [('ustatshd', (160, 64, 192, 96), 'art'), ('ustatshd', (16, 48, 32, 64), 'art'), ('icons128', (16, 48, 32, 64), 'art')], design="the standard mark's proportions; its halves meet with no line between them, as the game's do"),
    P('offlineball', 'The red status ball (a nameplate icon)', 'B', 'drawn',
      "flat, as the Friend List's status pictures (ui/flat_icons.py): a ring, a red face, two pale dashes running out of the ring, a gap between them (ui/offline_icon.py); after " + GAME, '', 'ui\\art\\offline_flat.png',
      [('ustatshd', (0, 96, 32, 128), 'art'), ('ustatshd', (16, 0, 32, 16), 'art'), ('icons128', (16, 0, 32, 16), 'art')], design="flat where the game's is a shiny ball, to match the Friend List's flat status set; made even and in the middle"),
    P('teammarks', 'The petal, snowflake and moon (nameplate icons: event team marks)', 'B', 'drawn',
      "flat clean shapes, each filled with a gradient fitted to the game's and outlined in its own dark (ui/marks_icon.py): a real sakura petal as curves, placed as the game's; a snowflake of six arms fitted to the game's; a crescent of two circles; after " + GAME, '',
      'ui\\art\\mark_petal.png, ui\\art\\mark_snow.png, ui\\art\\mark_moon.png',
      [('ustatshd', (96, 128, 128, 160), 'art'), ('ustatshd', (128, 128, 160, 160), 'art'), ('ustatshd', (160, 128, 192, 160), 'art')],
      design="the petal a real one's shape where the game's is lopsided; the snowflake's arms' branches kept just apart, where the game's run together"),
    P('teambanners', 'The red and blue banners (nameplate icons: team marks, and the small icon sheet\'s)', 'B', 'drawn',
      "flat as the game's: a pale emblem on the banner's colour, its right half one outline of points placed by hand and mirrored, an eye cut out of each (ui/banner_marks.py); the game's colours; after " + GAME, '',
      'ui\\art\\banner_red.png, ui\\art\\banner_blue.png',
      [('ustatshd', (0, 128, 32, 160), 'art'), ('ustatshd', (32, 128, 64, 160), 'art'), ('ustatshd', (96, 48, 112, 64), 'art'), ('ustatshd', (112, 48, 128, 64), 'art'),
       ('icons128', (96, 48, 112, 64), 'art'), ('icons128', (112, 48, 128, 64), 'art')],
      design="smooth curves where the game's are stepped; the corners rounded a little, the eyes almonds"),
    P('flagicons', 'The tan, silver and gold flags (nameplate icons)', 'B', 'drawn',
      "cloth in the wind, each an outline of points placed by hand with curves through them, placed on the game's cell by the check's fit; an even gap from a round-ended pole lit across; the game's colours, lightly shaded along the folds (ui/flag_icons.py); after " + GAME, '',
      'ui\\art\\flag_tan.png, ui\\art\\flag_silver.png, ui\\art\\flag_gold.png',
      [('ustatshd', (192, 128, 224, 160), 'art'), ('ustatshd', (224, 128, 256, 160), 'art'), ('ustatshd', (0, 160, 32, 192), 'art')],
      design="flags waving as cloth does (the silver's top and bottom one wave, both its ends straight; the gold's end furled under), where the game's are stiff"),
    P('chesticon', 'The chest (a nameplate icon, and the small icon sheet\'s)', 'B', 'drawn',
      "the game's own chest model and texture (ROM/8/113.DAT), rendered in Blender at the game's icon's angle, lit as the other icons (ui/blender_chest.py); the texture as it is",
      "Square Enix's (the model and texture)", 'ui\\art\\chest_cg.png',
      [('ustatshd', (128, 32, 160, 64), 'art'), ('ustatshd', (0, 48, 16, 64), 'art'), ('icons128', (0, 48, 16, 64), 'art')],
      design="the game's model rendered large where its icon is a blurred render; the texture's colours left as they are, greyer than the icon's brown: warming them would score higher, but the icon is meant to be the chest as the game draws it", decision='accepted at 77.2 (2026-11-28): the texture never tinted'),
    P('ballicons', 'The plain balls (nameplate icons, and the small icon sheet\'s): the pale stone ball, the white ball and bead, the white ball with a red triangle', 'A', 'render',
      METAL + '; in ' + GAME + ' balls\' colours (ui/ball_icons.py): the pale one with a granite mottle drawn by code and the game ball\'s own light and shade; the red triangle the GM sign\'s', 'CC BY 4.0',
      'code, ui\\art\\metal_ball.png',
      [('ustatshd', (128, 64, 160, 96), 'art'), ('ustatshd', (64, 32, 80, 48), 'art'), ('ustatshd', (0, 32, 16, 48), 'art'), ('ustatshd', (64, 48, 80, 64), 'art'), ('ustatshd', (32, 48, 48, 64), 'art'),
       ('icons128', (64, 48, 80, 64), 'art'), ('icons128', (32, 48, 48, 64), 'art')],
      design="one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match"),
    # the nameplate icons not drawn anew, one piece each (named by their look where what they mean is not confirmed)
    NP('sackicon', 'The bazaar sack', (32, 96), (48, 16)),
    NP('handsicon', 'The two hands', (32, 64), (32, 16)),
    NP('shieldgreen', 'The green shield with a lion', (160, 32), (64, 16)),
    NP('shieldblue', 'The blue shield with a dragon', (192, 32), (80, 16)),
    NP('swordshield', 'The sword and shield', (128, 96), (32, 32)),
    NP('swordicon', 'The sword', (64, 128), (112, 0)),
    NP('faceicon', 'The horned face', (160, 96), (48, 32)),
    SM('gemicon', 'The orange gem', (96, 16)),
    SM('ringicon', 'The grey ring', (112, 32)),
    P('dayballs', 'The days\' balls beside the clock', 'A', 'sphere', '"Green Sphere 2 PNG" by clipartcotttage; ' + GAME + ' balls\' colours',
      'CC BY 3.0', 'ui\\art\\sphere.png', [('parts', (0, 0, 64, 31), 'art')], decision='as is (2026-10-27): not exact; from a human-made picture'),
    P('prevnext', '"Prev" and "Next"', 'A', 'font', 'Monotype Corsiva (Monotype)', 'installed font', 'no', [('parts', (0, 34, 40, 64), 'place')]),
    P('mapballs', 'The map\'s marker balls (the player\'s red ball, the small red dot, four coloured balls)', 'A', 'sphere',
      '"Green Sphere 2 PNG" by clipartcotttage; ' + GAME + ' balls\' colours', 'CC BY 3.0', 'ui\\art\\sphere.png',
      [('markers', (0, 0, 64, 16), 'art'), ('markers', (32, 16, 48, 32), 'art'), ('markers', (48, 21, 54, 27), 'art')], design='drawn upright (their light never turns)', decision='as is (2026-10-27): not exact; from a human-made picture'),
    P('mapgems', 'The map\'s square gems and red X', 'C', 'enlarged', GAME, '', 'no', [('markers', (0, 16, 32, 48), 'art')]),
    P('badges', 'Item badges (Aug, Rare, Ex, Tmp; and Alt)', 'B', 'drawn',
      'Blender\'s own UV sphere (no one\'s art), its coat and lights set by ui\\blender_ball.py, rendered by ui\\render_badges.ps1; the game\'s letters drawn again; ' + GAME + ' colours',
      '', 'ui\\art\\badges, ui\\art\\badge_ball.png', [('itemgenr', None, 'art'), ('itm2genr', None, 'art')],
      design='the word printed on the ball under a soft clear coat, lit for a label (a band of light along the top, a glow low down, its middle even for the word), a faint marbling; the game ball\'s dark rim', decision='as is (2026-11-24)'),
    P('slant', "The character creator's slanted line (the name's box to the guide's name)", 'B', 'drawn', 'fitted to ' + GAME, '', 'code',
      [('slant', (0, 0, 32, 30), 'art')], design="anti-aliased, the game's dark edges and light core; its unused level piece hard edged, so it never bleeds in"),
    P('maparrow', 'The map\'s player arrowhead (the point of the player\'s marker)', 'B', 'drawn', 'the menu cursor\'s head, on the game\'s corners and light, ' + GAME, '', 'code',
      [('maparrow', (0, 40, 22, 64), 'art', 'maparrow_player')], design='a picture of its own (the sheet\'s cell is a Wide Scan frame too; the DLL draws the point from this one where the game tints it red); cut as the menu cursor\'s head is (two faces either side of a ridge, a thin light line on it, glass edges, a thin border), turned to point down, its light the game\'s; opaque and the ball\'s red (the game\'s is a third opaque, paler than its ball): easier to see on the map'),
    P('mapheads', 'The Wide Scan tracking arrow\'s six frames (the map\'s arrowheads sheet)', 'B', 'drawn', 'the menu cursor\'s head, on the game\'s corners and light, ' + GAME, '', 'code',
      [('maparrow', (0, 0, 64, 64), 'art')], design='all six (the bottom left one too, which the player\'s point was drawn in and showed dark in the animation): the menu cursor\'s head itself, frame by frame, turned to point down, in the game\'s arrow colours and opacity: it animates as the cursor does (the game\'s frames and the cursor\'s paired by where their bright band sits; the darkest, the band gone past)'),
    P('netarrow', 'Network arrows', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', None,
      design='a cone on a rod, made even where the game\'s are not (a straight back, one corner radius, one faint dark outline), by docs/CG_ICONS.md: ui/net_arrow.py; one whole arrow, drawn in a free corner of the sheet where the game draws a head and a shaft: nothing of the game\'s at that place to compare it with'),
    P('barfill', 'HP/MP/TP bars: the fill, and the track (the game\'s glass, each row smoothed along the bar)', 'B', 'drawn', 'fitted to ' + GAME, '', 'code',
      [('bars', (0, 0, 64, 8), 'art'), ('bars', (0, 0, 64, 8), 'art', 'bars_track')]),
    P('barcaps', 'Bar end caps', 'A', 'render', METAL + '; ' + GAME + ' cap\'s colours', 'CC BY 4.0', 'ui\\art\\metal_ball.png',
      [('bars', (0, 8, 8, 16), 'art')], decision='as is (2026-10-27)'),
    P('mpbar', 'Party MP bar', 'B', 'drawn', 'fitted to ' + GAME + '; its ends the bar caps\' metal ball (' + METAL + ')', 'CC BY 4.0 (its ends)',
      'code, ui\\art\\metal_ball.png', [('bars', (8, 8, 64, 16), 'art')], decision='as is (2026-10-27)'),
    P('underline', 'Red underline (Config: the chosen setting)', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', [('bars', (9, 21, 19, 26), 'art')], decision='as is (2026-10-27)'),
    P('redcorner', 'Target window\'s red corner', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', [('bars', (0, 31, 34, 56), 'art')]),
    P('macrotile', 'Macro palette button tile', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', [('bars', (32, 32, 64, 64), 'art')]),
    P('scrollball', 'Scroll bar ball', 'A', 'render', METAL + '; ' + GAME + ' ball\'s colours', 'CC BY 4.0', 'ui\\art\\metal_ball.png',
      [('scroll', (48, 0, 56, 8), 'art')], decision='as is (2026-10-27)'),
    P('scrollbar', 'Scroll bar: thumb, its ends, and the track (the game\'s glass, each column smoothed along it)', 'B', 'drawn',
      'fitted to ' + GAME + '; the thumb\'s ends the bar caps\' metal ball (' + METAL + ')', 'CC BY 4.0 (the thumb\'s ends)', 'code, ui\\art\\metal_ball.png',
      [('scroll', (48, 8, 56, 64), 'art'), ('scroll', (56, 0, 64, 64), 'art', 'scroll_track')], decision='as is (2026-10-27)'),
    P('compassring', 'Compass ring', 'C', 'enlarged', GAME + ', smoothed and sharpened by ordinary filters', '', 'no', [('compassring', None, 'art')], decision='as is (2026-10-27)'),
    P('compassdot', 'Compass dot', 'B', 'drawn', 'fitted to ' + GAME, '', 'code', [('compassdot', None, 'art')], decision='as is (2026-10-27)'),
    P('compassletters', 'Compass letters (N E S W)', 'A', 'font', 'Monotype Corsiva (Monotype)', 'installed font', 'no', [('compass', None, 'place:16')]),
    P('musicnote', 'The title music\'s note (title screen config)', 'A', 'font', 'Segoe UI Symbol (Microsoft)', 'installed font', 'no',
      [('icons128', (80, 48, 96, 64), 'place')], decision='as is (2026-10-27)'),
    P('token', 'Security token (the title screen\'s "Secured")', 'A', 'provided', 'two product pictures of the token (Square Enix\'s, from its support site), made into the HD token by ui\\securetoken.py', '', 'ui\\art\\token.png',
      [('token', (0, 1, 64, 29), 'art')], decision='as is (2026-10-27)'),
    P('banners', "The title screen's expansion banners, and two more (Rhapsodies of Vana'diel, The Voracious Resurgence)", 'A', 'provided', "each expansion's key art and logo, Square Enix's (the Rise of the Zilart logo a redrawn copy from LaunchBox), in the crop and fade the game's have", '', 'ui\\art\\banners.png',
      [('banners1', (0, 0, 240, 240), 'art'), ('banners2', (0, 0, 240, 240), 'art'), ('banners3', (0, 0, 240, 48), 'art')], design='the logos one size, centred, their TM beside them; the three Abyssea ones one picture'),
    P('copyright', "The title screen's copyright line", 'A', 'font', 'Arial Black (Monotype)', 'installed font', 'no', [('titlwin', (0, 10, 490, 198), 'place')]),
    P('logo', "The title screen's logo", 'A', 'provided', "the logo from Square Enix's site, its background cut out (Affinity); used as it is (black letters, TM)", '', 'ui\\art\\logo.png',
      [('titlwin', (0, 304, 1024, 866), 'art')], decision='as is (2026-11-24)'),
    P('crests', 'The nations\' crests (the Profile\'s flags): the player\'s flag pictures, else xihdui\'s own (Bastok, Windurst, Jeuno, San d\'Oria, Aht Urhgan)', 'B', 'drawn',
      'the player\'s own copy of fuzzyren\'s "FFXI - Vana\'diel nations/factions flag & emblems HD" (vgen.co/fuzzyren) when there, fitted by ui\\crests.py; '
      'else Bastok\'s and Windurst\'s drawn in code after the game manual (ui\\crest_bastok.py, ui\\crest_windurst.py), Jeuno\'s and San d\'Oria\'s '
      'from the printed game manual (Square Enix\'s), Aht Urhgan\'s from a scan of a print (Square Enix\'s); the other nations the game\'s own crest', 'MIT (xihdui\'s own; the designs Square Enix\'s); the manual\'s Square Enix\'s',
      'ui\\art\\crests', [(n, None, 'art') for n, _ in CRESTS],
      design='the official flags as printed: their borders and colours, where the game\'s are simplified'),
    P('nationcrests', 'The nations\' crests on the nameplate and small icon sheets (San d\'Oria, Bastok, Windurst)', 'B', 'drawn',
      'the same pictures as the crests (the player\'s flags, else xihdui\'s own), fitted by ui\\crests.py', 'as the crests', 'ui\\art\\crests',
      [('ustatshd', (128, 0, 160, 32), 'art'), ('ustatshd', (160, 0, 192, 32), 'art'), ('ustatshd', (192, 0, 224, 32), 'art'),
       ('ustatshd', (64, 0, 80, 16), 'art'), ('ustatshd', (80, 0, 96, 16), 'art'), ('ustatshd', (96, 0, 112, 16), 'art'),
       ('icons128', (64, 0, 80, 16), 'art'), ('icons128', (80, 0, 96, 16), 'art'), ('icons128', (96, 0, 112, 16), 'art')],
      design='the official flags as printed, as the crests'),
    P('keyboard', 'The software keyboard\'s letters, accented letters and symbols (the text-input sheet)', 'A', 'font',
      'TeX Gyre Heros Bold (GUST), as the title screen\'s button letters', 'comes with xihdui', 'no'),
    P('keyicons', 'The software keyboard\'s key icons (Backspace, Enter, Tab, the list key)', 'B', 'drawn',
      'plain shapes in code (ui/keymarks.py), their proportions from ' + GAME + '; what the shapes are, from the same keyboard in PlayOnline, drawn larger', '', 'code',
      [('wordtool', (213, 247, 225, 253), 'art'), ('wordtool', (226, 247, 239, 253), 'art'), ('wordtool', (234, 221, 249, 228), 'art'),
       ('wordtool', (206, 130, 216, 140), 'art'), ('wordtool', (232, 88, 239, 96), 'art')],
      design='one even white, as the letters beside them, without the game\'s dark edge texels and grey bevel; with the shading even the DLL draws them solid over a soft shadow, as the letters\', and the list key\'s sides and lines on whole pixels, all as thick and evenly spaced'),
    P('keyboardmarks', 'The software keyboard\'s lone accents', 'C', 'enlarged', GAME + ', sharpened', '', 'no'),
    P('conquestballs', 'The conquest map\'s region balls (a grey and a tan one on the small icon sheet)', 'A', 'sphere',
      '"Green Sphere 2 PNG" by clipartcotttage; ' + GAME + ' balls\' colours', 'CC BY 3.0', 'ui\\art\\sphere.png'),
    P('icons', 'The rest of the icon sheets, as a whole (each icon on them is a piece of its own; left: the music note\'s copy on the nameplate sheet, the text-input sheet\'s plain shapes)', 'C', 'enlarged', GAME, '', 'no',
      [('ustatshd', None, 'art'), ('icons128', None, 'art'), ('icons256', None, 'art')]),
    P('gilcoin', 'The gold coin beside Current Gil', 'C', 'enlarged', GAME + ": the Gil item's icon (from the game's item file), enlarged", '', 'no',
      [('bars', (32, 16, 48, 32), 'art', 'bars_track')], design="the Gil item's own icon in the sheet's small coin's place: more detail than the sheet's coin"),
    P('resthud', 'The rest of each HUD sheet (the kana sheet, ...)', 'C', 'enlarged', GAME, '', 'no'),
]

# Every font the build renders from: who made it, what it draws, its licence, how to get it, and a free alternative
# for anyone building xihdui without it (the alternatives are suggestions, not yet built with or checked against the
# game: build with one by pointing its path in fonts\build_all.ps1 at it, then run the native-size check). None is
# shipped: the build reads each from your installed fonts.
# The free fonts a release carries (fonts\free, unchanged): who made each, its licence (its text beside it), where it is
# from and its sha256. tools\assetaudit.py stops a release when a file there is not here, or differs.
def BUNDLED_(file, maker, licence, text, source, sha256):
    return dict(file=file, maker=maker, licence=licence, text=text, source=source, sha256=sha256)

BUNDLED = [
    BUNDLED_('NotoSansJP-Medium.otf', 'Adobe, for Google', 'SIL Open Font License 1.1', 'NotoSansJP-OFL.txt', 'github.com/notofonts/noto-cjk Sans/SubsetOTF/JP',
             'f396a3b57256e4515be9cb41f7aac54766d654890082a9f1b5c2451b5c093d8a'),
    BUNDLED_('NotoSansSymbols2-Regular.ttf', 'The Noto Project Authors', 'SIL Open Font License 1.1', 'NotoSansSymbols2-OFL.txt', 'github.com/google/fonts ofl/notosanssymbols2',
             '7d5fb73b7ca67a6798101741f5d280a3d016a56a197afcd4199dbb57b4b82a21'),
    BUNDLED_('texgyrebonum-bold.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             '173710158270252ec1ddd5e69a07fc71853680c7188d67a84d794a465a4dff81'),
    BUNDLED_('texgyrecursor-bold.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             '95e9755bfa05759e8d1f8fba21a919ba46091e1275aeb5bf831dffd9c93b041e'),
    BUNDLED_('texgyrechorus-mediumitalic.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             'b26e0f8edc4c56d881be73c871fb3fbeed045873f9a3202ccad967256d192e65'),
    BUNDLED_('texgyreheros-bold.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             'b170162835f4efc288886dd4231406dc47e19b614cf4416836635599d44a7d60'),
    BUNDLED_('texgyreheros-bolditalic.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             '166fc6d068d9c9974281555cb3d730365537a9b676ab269bb5163f5a75496505'),
    BUNDLED_('texgyreheros-regular.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             '6ae1a09d5a940367b7aaaa91ee8bd8a2c333bfe193e7096e23f931357d62081f'),
    BUNDLED_('texgyreheroscn-bold.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             'ba3b1a5915994b4186d0debe81ed0a45f482fde1750a7bc59b4649f505e4c627'),
    BUNDLED_('texgyreheroscn-bolditalic.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             'af68d9d2e51c756a7b3ea05bbfc8501d561cbab7efd1c57da4202daf92b693e9'),
    BUNDLED_('texgyreheroscn-italic.otf', "GUST e-foundry (B. Jackowski, J. M. Nowacki), after URW's fonts", 'GUST Font License (LPPL 1.3c or later)', 'GUST-FONT-LICENSE.txt', 'CTAN fonts/tex-gyre (opentype)',
             'bbafd5028dd4631d5320ee8c3caafccf34548dff79496f5373596ef164ada288'),
]

def F(font, maker, used, licence, get, alternative):
    return dict(font=font, maker=maker, used=used, licence=licence, get=get, alternative=alternative)

FONTS = [
    F('TeX Gyre Heros Cn Bold Italic', "GUST e-foundry, after URW's fonts", 'damage numbers', 'free (GUST Font License)', 'comes with xihdui', 'itself'),
    F('Helvetica Condensed Oblique', 'Linotype (Monotype)', 'names over characters, party names, the version underscore',
      'commercial', 'bought (Linotype, MyFonts)',
      'TeX Gyre Heros Cn Italic (GUST Font License, free); Nimbus Sans Narrow Oblique (URW, free)'),
    F('Nimbus Sans L Bold Italic', 'URW', 'menu labels and buttons, the macro book buttons', 'free (URW base 35, GPL with a font exception)',
      'Ghostscript\'s fonts, Linux distributions', 'TeX Gyre Heros Bold Italic (GUST Font License)'),
    F('TeX Gyre Heros Bold', "GUST e-foundry, after URW's fonts", 'title screen button letters, the software keyboard, rank letters',
      'free (GUST Font License)', 'comes with xihdui', 'itself'),
    F('Nimbus Sans L Regular', 'URW', 'rank letters', 'free (URW base 35, GPL with a font exception)',
      'Ghostscript\'s fonts, Linux distributions', 'TeX Gyre Heros Regular (GUST Font License)'),
    F('Nimbus Sans L Bold Condensed', 'URW', "the big font's Latin letters (the chat log, the Help line)",
      'free (URW base 35, GPL with a font exception)', 'Ghostscript\'s fonts, Linux distributions', 'TeX Gyre Heros Cn Bold (GUST Font License)'),
    F('FOT-Rodin Pro DB', 'Fontworks', "the big font's kana, kanji and symbols", 'commercial', 'bought (Fontworks LETS, Monotype)',
      'Source Han Sans JP Medium or Noto Sans JP Medium (SIL Open Font License)'),
    F('Bookman Old Style Bold', 'Monotype', 'window titles (slanted: the game\'s own letters are an upright font slanted)', 'commercial', 'with Microsoft Office; bought (Monotype)',
      'TeX Gyre Bonum Bold, slanted (GUST Font License): 0.95 alike, against 0.97 (2026-11-24)'),
    F('Courier New Bold', 'Monotype', 'job and race abbreviations, GEO and RUN', 'commercial (Windows)', 'with Windows',
      'TeX Gyre Cursor Bold (GUST Font License): 0.92 alike, against 0.93 (2026-11-24)'),
    F('Mistral', 'after Roger Excoffon (1953; Monotype/ITC)', 'character list information, the race names', 'commercial',
      'with Microsoft Office; MistralMN, the same script, is used where that is missing', 'no close free font known: without it, keep the game\'s lettering (enlarged)'),
    F('Monotype Corsiva', 'Monotype', 'the compass letters (N E S W), "Prev" and "Next"', 'commercial',
      'with Windows and Microsoft Office', 'TeX Gyre Chorus (GUST Font License): compass letters 94.3, against Z003\'s 93.4 (2026-11-24); not bundled: Z003 (URW base 35, AGPL)'),
    F('Segoe UI Symbol', 'Microsoft', 'the title music\'s note', 'commercial (Windows)', 'with Windows',
      'Noto Sans Symbols 2 or DejaVu Sans (free)'),
    F('Georgia Bold Italic', 'Matthew Carter (Microsoft)', 'the GM sign\'s letters', 'commercial (Windows)',
      'with Windows',
      'without it, the game\'s GM sign (the build and xihdui say so); free, not tried: Gelasio Bold Italic (SIL Open Font License)'),
    F('Arial Black', 'Monotype', 'the title screen\'s copyright line', 'commercial (Windows)', 'with Windows',
      'without it, the game\'s letters, enlarged (the build and xihdui say so)'),
]

# Every picture in the repo that the build or a release uses, by path (globs): who made it, its licence, and the
# pieces above it is used in. tools\assetaudit.py stops a release when a file in ui\art or ui\prompts is not here.
def ART_(path, made, licence, pieces):
    return dict(path=path, made=made, licence=licence, pieces=pieces)

ART = [
    ART_('ui/art/sphere.png', '"Green Sphere 2 PNG" by clipartcotttage (DeviantArt, 2014)', 'CC BY 3.0', ['dayballs', 'mapballs', 'conquestballs']),
    ART_('ui/art/metal_ball.png', '"Metal ball" by sannas66 (Sketchfab), rendered in Blender by ui\\blender_ball.py', 'CC BY 4.0',
         ['barcaps', 'mpbar', 'scrollball', 'scrollbar', 'ballicons']),
    ART_('ui/art/badge_ball.png', 'Blender\'s own UV sphere (no one\'s art) rendered by ui\\blender_ball.py', 'MIT (xihdui\'s own)', ['badges']),
    ART_('ui/art/badges/*.png', 'Blender\'s own UV sphere with the game\'s badge letters drawn again, rendered by ui\\render_badges.ps1',
         'MIT (xihdui\'s own; the letters\' shapes after Square Enix\'s)', ['badges']),
    ART_('ui/art/token.png', 'made by ui\\securetoken.py from two product pictures on Square Enix\'s support site', 'Square Enix\'s', ['token']),
    ART_('ui/art/playonline.png', 'a larger copy of Square Enix\'s PlayOnline logo, its trademark sign left out', 'Square Enix\'s', ['playonline']),
    ART_('ui/art/exclaim.png', "made by ui\\exclaim.py from Times New Roman Bold's exclamation mark", "MIT (xihdui's own; the letter's shape is Monotype's)", ['exclaim']),
    ART_('ui/art/question_*', "Times New Roman's question mark as rounded solids, rendered by ui\\blender_question.py; the ones used without it by ui\\question_mark.py", "MIT (xihdui's own; the letter's shape is Monotype's)", ['question']),
    ART_('ui/art/chest_cg.png', "the game's chest model (ROM/8/113.DAT, exported by xi-tools) rendered by ui\\blender_chest.py", "Square Enix's", ['chesticon']),
    ART_('ui/art/mark_*.png', "drawn by ui\\marks_icon.py as shapes", "MIT (xihdui's own)", ['teammarks']),
    ART_('ui/art/offline_flat.png', "drawn by ui\\offline_icon.py, with ui\\flat_icons.py's ring and face", "MIT (xihdui's own)", ['offlineball']),
    ART_('ui/art/flag_*.png', "drawn by ui\\flag_icons.py: each flag's outline placed by hand, as curves", "MIT (xihdui's own)", ['flagicons']),
    ART_('ui/art/banner_*.png', "drawn by ui\\banner_marks.py: the emblem as one outline placed by hand, mirrored", "MIT (xihdui's own; the design Square Enix's)", ['teambanners']),
    ART_('ui/art/wakaba.png', "drawn by ui\\wakaba_icon.py: the beginner's mark as shapes", "MIT (xihdui's own)", ['wakaba']),
    ART_('ui/art/globe_cg.png', "rendered in Blender by ui\\blender_icons.py (piece globe) from ui\\art\\ne_land.png and Monotype Corsiva's M", "MIT (xihdui's own; the M's shape is Monotype's)", ['globem']),
    ART_('ui/art/ne_land.png', "Natural Earth's 1:110m land (naturalearthdata.com), as a mask, by ui\\globe_icon.py --land", 'public domain', ['globem']),
    ART_('ui/art/orb_arrows.png', "two arrows in a glass ball, modelled and rendered in Blender by ui\\blender_orb.py (piece arrows)", "MIT (xihdui's own)", ['arrowsorb']),
    ART_('ui/art/orb_*.png', "a glass ball with the menus' \"!\" (ui/art/exclaim.png) in it: modelled and rendered in Blender by ui\\blender_orb.py; the drawn ones, used without those, by ui\\bang_orb.py", "MIT (xihdui's own; the letter's shape is Monotype's)", ['bangorbs']),
    ART_('ui/art/linkpearl.png', "a ball and claws modelled, coated and rendered in Blender by ui\\blender_pearl.py (nothing of anyone else's), its edge by ui\\linkpearl.py",
         "MIT (xihdui's own)", ['linkpearl', 'itempearl']),
    ART_('ui/art/info_*.png', "Blender's own icosphere, sculpted and rendered by ui\\blender_icons.py; the flat one, used without it, by ui\\info_icon.py", "MIT (xihdui's own)", ['infoicon']),
    ART_('ui/art/banners.png', "each expansion's key art and logo; the Rise of the Zilart logo a redrawn copy from LaunchBox", "Square Enix's", ['banners']),
    ART_('ui/art/dots_flat.png', "drawn flat by ui\\flat_icons.py", "MIT (xihdui's own)", ['dotsicon']),
    ART_('ui/art/star_*.png', "drawn by ui\\star_icon.py: a five-pointed star, its gold a gradient fitted to the game's shading", "MIT (xihdui's own)", ['staricon']),
    ART_('ui/art/crests/bastok.png', "drawn by ui\\crest_bastok.py after Bastok's flag in the game manual", "MIT (xihdui's own; the design Square Enix's)", ['crests', 'nationcrests']),
    ART_('ui/art/crests/windurst.png', "drawn by ui\\crest_windurst.py after Windurst's flag in the game manual", "MIT (xihdui's own; the design Square Enix's)", ['crests', 'nationcrests']),
    ART_('ui/art/crests/jeuno.png', "Jeuno's flag from the printed PS2 game manual (USA), straightened and cropped", "Square Enix's", ['crests']),
    ART_('ui/art/crests/ahturhgan.png', "Aht Urhgan's flag, a scan of a print (from the Final Fantasy wiki; first source unknown), resized", "Square Enix's", ['crests']),
    ART_('ui/art/crests/sandoria.png', "San d'Oria's flag from the printed PS2 game manual (USA), straightened and cropped", "Square Enix's", ['crests', 'nationcrests']),
    ART_('ui/art/se_ball.png', "rendered in Blender by ui\\blender_orb.py (piece se): a glass ball, a grey ball in it, and Square Enix's E from its logo laid on it", "Square Enix's (its logo); the rest xihdui's own (MIT)", ['seball']),
    ART_('ui/art/logo.png', "the FINAL FANTASY XI logo from Square Enix's site, its background cut out (Affinity)", "Square Enix's", ['logo']),
    ART_('ui/prompts/*', 'Kenney\'s Input Prompts (www.kenney.nl), with their licence', 'CC0', ['prompts']),
]

# How each piece with no native-size check is judged instead (ASSETS.md's Match column; tools\assetaudit.py stops on
# a piece with neither)
FIT = 'fitted: each letter\'s width, height and place to the game\'s cell (fonts\\fit_glyphs.py, fit_small.py), never its weight'
SCREEN = 'on screen only, no score of its own'
JUDGED = {'names': FIT, 'damage': FIT, 'labels': FIT, 'wintitles': FIT, 'underscore': FIT,
          'keyboard': 'with the title screen\'s button letters, the same letters (their check: titlelabels)',
          'prompts': SCREEN + ' (Kenney\'s shapes, sized to the menu font)', 'ellipsis': SCREEN, 'slash': SCREEN,
          'helpline': SCREEN + ' (the big font\'s letters are checked: bigfont)', 'signs_ci': SCREEN, 'signs_m2': SCREEN,
          'dots': SCREEN, 'conquestballs': 'with the small icon sheet they are on (its check: icons128)', 'ringdots': SCREEN, 'netarrow': SCREEN, 'wedges': SCREEN, 'tabtri': SCREEN, 'resthud': 'enlarged only: nothing drawn to judge',
          'keyboardmarks': 'enlarged only: nothing drawn to judge', 'viewwords': 'enlarged only: nothing drawn to judge'}

# How much a player sees of it: 3 always or nearly (the HUD, every menu), 2 often, 1 now and then. Claude's judgement
# (2026-11-24), for the list of what to redo next (ASSETS.md); argue with it in an issue.
SEEN = {3: ['trim', 'corners', 'stripes', 'buttons', 'cursor', 'barfill', 'barcaps', 'mpbar', 'dayballs', 'compassring', 'brackets'],
        2: ['triangles', 'flags', 'wedges', 'redcorner', 'itemslot', 'badges', 'scrollball', 'scrollbar', 'netarrow', 'maparrow', 'mapballs', 'markblue',
            'compassdot', 'macrotile', 'banners', 'resthud', 'tabtri', 'exclaim', 'sackicon', 'gilcoin']}
# Pieces no one is asked to redo: plain shapes with nothing to draw better, or deliberately as they are.
SETTLED = {'stripes': 'exact', 'sides': 'deliberately empty', 'ellipsis': 'plain', 'slash': 'plain', 'dots': 'plain', 'ringdots': 'plain',
           'helpline': 'timing', 'slant': 'plain', 'underline': 'plain', 'signs_ci': 'letters', 'viewwords': 'letters', 'keyboardmarks': 'letters',
           'trim': 'deliberate', 'corners': 'deliberate'}

# Textures the build replaces that no check above names, and why (tools\assetaudit.py stops on any other).
UNCHECKED = {
    'wordtool': 'the title screen\'s label sheet at half size (checked as titlelabels), with the triangles (checked on icons256)',
    'netarrow': 'one whole arrow drawn in a free corner of the sheet: nothing of the game\'s at that place to compare it with',
}
