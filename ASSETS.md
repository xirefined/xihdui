# Assets and provenance

Every graphic and font xihdui draws or replaces: how its HD version is made, what it is made from, who or what made each part, its licence, and how closely it matches the game's own at the game's size. The tier table below is the summary; the sections before it describe each piece. How new or replacement assets are made and judged is in [docs\ASSET_RULES.md](docs/ASSET_RULES.md).

## How AI was used

- **The code is AI-written.** All of xihdui's code (the DLL, the addon, every build script and tool) was written by Claude (Anthropic's Claude Code). How it's tested, and what the maintainer does: [docs/ai.md](docs/ai.md).
- **No picture was made by an image-generating model, and none was enlarged by a learned upscaler.**
- **The art is made by that code from human-made sources**: fonts from type foundries, the game's own pictures (read from your install, never shipped), pictures people made and licensed (credited in the tier table), measured and redrawn, rendered, tinted or enlarged by ordinary resampling.

## Tiers

Each piece is rated by how its HD version was made, best first. A new or replacement piece must be made at a higher tier than the one it replaces (exceptions are decided by vote and recorded here, with the reason).

| Tier | Made | Means |
|---|---|---|
| **S** | human made | a person made the HD picture itself (drawn, painted, modelled) |
| **A** | from a human-made source | a human-made source (a font, a licensed picture, a supplied photo) that AI-written code renders, cuts out, fits, tints or outlines |
| **B** | made by AI-written code | shapes, gradients and lighting computed by code, their sizes and colours measured from the game's pixels |
| **C** | enlarged | the game's own picture enlarged by ordinary resampling (bicubic, Lanczos) or repeated, sometimes smoothed or sharpened by a plain filter: nothing recreated |
| **D** | AI upscaled | enlarged by a learned (machine-learning) upscaler. None |
| **F** | AI generated | made by an image-generating model. None; any would be listed here with its model |

How a piece is rated:
- **A piece made of parts takes its lowest part's tier**, and each part that can be told apart is listed with its own (the map markers: the balls are A, the gems beside them on the same sheet C, listed apart).
- **The game's art is a source, not ours.** Much of xihdui starts from Square Enix's pictures: colours measured, shapes traced, or pictures enlarged. They are human made but never shipped; "from" names them so a tier never implies the project owns them.
- **Licence and "source in the repo"**: what the piece's source is licensed under, and whether that source is in this repository (shipped) or read from your install (fonts, the game's files: never shipped).
- **Match**: every piece that replaces one of the game's textures is reduced to the game's size and compared with it (`tools\assetcheck.py`). A piece under the pass mark is listed until it is reworked or accepted as it is (recorded, with the reason, in `tools\asset_registry.py`).

## The code

| Part | Written by | Notes |
|---|---|---|
| The DLL (`dll\xh.c` and its pieces in `dll\xh`, `dll\canvas.c`, `dll\uiscale.c`, `dll\crashrec.c`, and Windower's Lua module `dll\windower\lua_module.c`): Direct3D 8 hooks, the 4x menu canvas, text layout, texture replacement | Claude (AI) | C, built with MinGW; no third-party code copied in |
| The test and replay tools (`dll\test.c`, `dll\test_canvas.c`, `dll\replay_cap.c`) | Claude (AI) | |
| The addon (`addon\*.lua`, and Windower's `windower\xihdui\*.lua`): settings, the settings window, commands | Claude (AI) | uses Ashita v4's API and LuaJIT's FFI; on Windower, Windower's API and plain Lua 5.1 |
| The build (`fonts\build_all.ps1`, `fonts\*.py`, `tools\*.py`, `ui\*.py`) | Claude (AI) | Python with numpy and Pillow (libraries, not copied in; a release carries them, below) |
| The tests (`tests\*.lua`, `tests\run.ps1`) | Claude (AI) | |
| The shared captures (`captures\`): the game's own drawing calls, recorded; no texture of the game's is in them (`tools\sharecap.py`) | recorded in game | the calls' numbers are the game's; whose name or chat is not in them |
| Design decisions and visual review | people | each change was reviewed in game or in a replay |

## What a release holds

A release zip (`tools\release.sh`) holds only what xihdui may share; everything made from the game or from a font is made on the player's PC by `build.cmd` (`tools\build.py`), from their own copy of the game and the fonts they choose.

| In the release zip | Licence |
|---|---|
| The addon (`xihdui.lua`, `xh_app.lua`, `xh_host_ashita.lua`, `xh_cdef.lua`, `xh_core.lua`, `xh_ui.lua`, Windower's `windower/xihdui/*.lua`) and the DLL (`xihdui-<version>.dll`) | MIT (xihdui's own code) |
| The build: `build.cmd`, `try.cmd` and `builder\` (every script in `fonts\`, `ui\` and `tools\`) | MIT |
| Python for Windows (`python\`: python.org's embeddable package; only its path file, `python312._pth`, changed), so a player installs nothing | PSF License (`python\LICENSE.txt`) |
| numpy and Pillow (`python\Lib\site-packages`: their PyPI wheels unpacked, checked against PyPI's sha256, tests and numpy.testing left out, licence files kept) | BSD 3-Clause (numpy); MIT-CMU (Pillow) |
| Kenney's Input Prompts (`builder\ui\prompts`, with their licence) | CC0 |
| The marbled glass ball (`builder\ui\art\sphere.png`) | CC BY 3.0 (credited below) |
| The metal ball (`builder\ui\art\metal_ball.png`, a render of sannas66's model: the bar caps, the party MP bar's ends, the scroll bar's ball and its thumb's ends) | CC BY 4.0 (credited below) |
| The item badges' balls (`builder\ui\art\badge_ball.png`, `builder\ui\art\badges\`: Blender's own sphere, rendered by xihdui's scripts, the game's badge letters drawn again on them) | MIT (xihdui's own; below) |
| The HD security token, the PlayOnline logo, the title screen's logo and its expansion banners (`builder\ui\art\token.png`, `playonline.png`, `logo.png`, `banners.png`) | Square Enix's (below) |
| The free fonts (`builder\fonts\free`, unchanged): Noto Sans JP, Noto Sans Symbols 2; TeX Gyre Bonum, Chorus, Cursor, Heros, Heros Cn | SIL Open Font License 1.1; GUST Font License (each text beside it) |
| The other pictures under `builder\ui\art` (the nameplate icons xihdui draws, and its own nations' crests in `builder\ui\art\crests`) | as each piece's row in the [tier table](#tier-table) says |
| README.md, ASSETS.md, TECHNICAL.md, CONTRIBUTING.md, CHANGELOG.md, LICENSE, `docs\`, `builder\VERSION` (the version), a `fonts\` folder for the player's own font files (holding only a `README.txt` that says so) | |

| Made on the player's PC (never shipped, never committed) | From |
|---|---|
| `xh_sheet.bin`, `xh_glyphs.bin` (the letters; xihdui needs both) | the game's font sheet (ROM\119\51.DAT) and the fonts chosen |
| `xh_textures.bin` (the HD pictures) | the game's textures (below) and the fonts chosen |
| `xh_bigfont.bin` (the big font's spacing) | the big font's sheet (saved from the game's memory) and the fonts chosen |
| `xh_help.bin` (the Help line's text) | the game's help lines (ROM\165\75.DAT) |
| `build\` (the build's work: the game's textures as read, fits, previews), `ref\` (textures saved from memory) | the game |

Why no made-with font and no built file is shipped: the fonts' licences (several are commercial) allow pictures made with a font, but not a set of its letters that can be put together into any text, which is what a glyph atlas is; and the pictures are made from Square Enix's textures. The free fonts' licences allow the fonts themselves to be shared.

The game's textures are read from its DAT files by their names (`tools\game_refs.py`: menu2fon, the buttons, the cursor, the bars, the compass, the windows' pieces, the title screen's sheets, ...), byte for byte as the game gives them to the graphics card. A few exist only in the game's memory (the big font's sheet, which the game builds; the windows' pieces in a second format): the DLL saves each the first time the game binds it (`ref\<name>.tex`, the list in `xh_harvest.txt`), and the next build uses it.

Some pictures are read the same way from the player's PlayOnline, which comes with the game and keeps larger copies of several of its pictures (`ui\pol_icons.py`). Its interface pictures (`viewer\data\...\*.png`) are stored scrambled; the build unscrambles them as PlayOnline does, in memory, and never changes them. Nothing of PlayOnline's is shipped; without it, those pieces stay the game's own:

| Piece | From PlayOnline | How |
|---|---|---|
| The menus' small blue round icons (the Friend List's To List, Messages, Online Stat. and nine more) | `system\skins\icnbtn00` to `05.png`, 32 pixels | the same drawings, twice the game's size, used as they are |
| The nameplates' blue sphere (and the small icon sheet's) | its sphere on `system\wallpaper\BlueCrystal.002.png`, about 170 pixels | its lines and light, turned left to right as the game's is, on the game's blue, the game's glow at its lower right |
| The warning triangle (the game's messages) | `pmlus\img_s\general\im03s.png`, 88 by 84 pixels | used as it is, in the game's triangle's place: a different drawing from the game's (round corners, a heavy outline), chosen for its sharpness |
| The Friend List's online status (Online, Away, Invisible, the page) | `system\skins\onlinestatus0`, `1.png`, 64 pixels | not used: their proportions only (a thinner ring, a larger face), for the flat pictures drawn by `ui\flat_icons.py` |

Four pieces are shipped ready-made: the HD security token, made from Square Enix's own product pictures on its support site, and a larger copy of the PlayOnline logo, and the FINAL FANTASY XI logo from its site (its background cut out, nothing else changed), and the title screen's expansion banners (each expansion's key art and logo, put together as the game's are; the Rise of the Zilart logo is a copy from LaunchBox, probably redrawn by a fan). All are Square Enix's; xihdui is free, needs the player's own copy of the game, and claims no rights to them. Square Enix may ask for any to be taken out, and it will be. The build places them as it does the rest (a developer's build makes the token again from the pictures when they are in `fonts\out\ref`).

`tools\assetcheck.py` scores each HD asset against the game's, at the game's size (the Match column below).

## How each piece is made

Words used in the "made" column:
- **font**: letters rendered from the named font (human-made) by xihdui's code, at the game's size and place
- **drawn**: drawn again from shapes (polygons, lines, discs, gradients, lit balls and cylinders) by the script named, fitted to the game's pixels (positions measured from the game's texture, colours sampled from it)
- **enlarged**: the game's own picture, enlarged by ordinary resampling (and, where said, smoothed or sharpened); nothing drawn, nothing invented
- **exact**: the game's own pixels repeated at a higher resolution (no change)
- **provided**: from a human-made image named in the row, cut out and fitted by xihdui's code
- **game's**: the game's own art or font, drawn by xihdui in a different place or way (moved, turned, re-timed)

### Text (glyph atlas, `fonts\make_glyph_atlas.py`)

| What | Made | How |
|---|---|---|
| Names over characters, party names | font | Helvetica Condensed Oblique, each letter's width, height and place fitted to the game's cell (`fonts\fit_glyphs.py`; one stroke weight for the whole font) |
| Damage numbers | font | TeX Gyre Heros Cn Bold Italic |
| Menu labels and buttons (the small font), and the macro book's buttons ("Book01", lettered from the text-input sheet: drawn in this font for consistency) | font | Nimbus Sans L Bold Italic (URW), at the game's cap height |
| Window titles ("Help", "Network", ...), and their extra digits and punctuation | font | Bookman Old Style Bold, slanted, in its own widths but a narrower E and r (`fonts\titles_narrow.json`: "Ear" on the equipment slots), a quarter of a texel lower (where the game's sit) |
| Character list information (the name, World, Race, Job, Level, Area) | font | Mistral (the game's own lettering), `fonts\charinfo_font.py` maps the game's sheet |
| The race names drawn as pictures (Hume, Elvaan, Mithra, Tarutaru, Galka) | font | Mistral, each word fitted to the game's own box for it (its height, never wider), grey with a dark outline as the game's (`fonts\charinfo_art.py`, at 4x) |
| The female and male signs beside them | drawn | traced from the game's own as vector outlines at their true weight (its brush strokes kept: how much of each texel is fill, never thickened), the edge smoothed along it; grey with the race names' own outline round them, drawn by the same step (`ui\gender_signs.py`, `fonts\charinfo_art.py`) |
| Title screen button letters ("Select Character", "Accept") | font | TeX Gyre Heros Bold (not an exact match: the game's own font isn't known), `fonts\label_font.py` maps the game's sheet |
| The underscore in the title screen's version (ver.30261006_0) | font | the names' font |
| The ellipsis after a shortened name | drawn | three discs the size of the names' font's period, spaced |
| The fraction slash (33/50) | drawn | a stroke as thick as the names' digits' stems |
| Controller buttons and the Numpad + keycap in menu hints ("+ : Sort") | provided | Kenney's Input Prompts (CC0, www.kenney.nl), in `ui\prompts` with their licence: the Xbox A/B/X/Y (also used for Nintendo's letters), the PlayStation face buttons, the Numpad + key (made a square key by cutting its plain middle); for the character creator's Change View hint, the right stick pressed (Xbox, PlayStation R3, Switch) and the 5 key (Kenney has no Numpad 5). Drawn as glyphs of the menu font (its colour and outline) |
| The Help line and the title screens' bottom line (the big font) | game's | drawn by xihdui on its own clock (scrolling evenly, holding, fading), in the letters below; a closing quote is the opening one turned half round |
| The big font's letters (the chat log, the Help line, every big-font line; Latin, symbols, kana and kanji) | font | two fonts, as the game's sheet: its Latin from Nimbus Sans L Condensed Bold (URW, Helvetica Condensed's design: the game's Latin is a condensed Helvetica), at the game's cap height; its kana, kanji and symbols from FOT-Rodin Pro DB (Fontworks), the font they were made from, at the game's size (identified in research\bigfont_identity.md). At 2x: `fonts\bigfont_map.py` names each cell of the game's sheet by matching the font's letters against it, `fonts\bigfont_hd.py` draws each named letter: across, centred on the game's ink; Latin, Greek and Cyrillic on the game's baseline (tails and tall accents shortened to stay in the cell, as the game's), anything else centred on the game's ink. It also writes the letters' widths and Rodin's kerning (`xh_bigfont.bin`) for the font's own spacing. Cells it cannot name (placeholders) or Rodin lacks (ƒ ˆ ˜) are the game's own, enlarged. The font is the player's installed copy and is not shipped |

### Window title sheet (menu2fon, `ui\titles.py`, `ui\menu2fon_extras.py`)

| What | Made | How |
|---|---|---|
| Title letters (when xihdui does not draw them itself) | font | Bookman Old Style Bold, slanted; the accented letters too |
| Job and race abbreviations, their digits, slash, brackets ("[BRD99/DNC55]Mit") | font | Courier New Bold, on the letters' baseline; the digits a little taller (as the game's), [ and ] one size, a race starting where the game's does (clear of the "]") |
| Rank letters (J E F G D ?) | font | TeX Gyre Heros Bold and Nimbus Sans L Regular |
| The italic digits ("Window 1") | font | Nimbus Sans L Bold Italic (the menu font), narrower, further over and bolder: the game's are bold sans, and as heavy as the word beside them |
| Male and female signs | drawn | the character list's two signs made smaller, each fitted into the game's with its outline (`ui\menu2fon_extras.py`) |
| The four "Downloading data" dots | drawn | discs at the game's centres, sizes, shade and opacity |
| The title music's "random" ring of dots (title screen config) | game's | six of those dots, placed by xihdui on an even ring, a little smaller and apart |
| The PlayOnline logo | provided | a larger copy of the logo (Square Enix's, `ui\art\playonline.png`), its trademark sign left out, white with the game's dark edge |
| The title screen's copyright line | font | in the game's own face, Arial Black: one size, each letter where the game's is (`ui\copyright.py`); without the font, the game's, enlarged |
| The title screen's logo | provided | the logo from Square Enix's site, cut out (`ui\art\logo.png`), used as it is: black letters and TM where the game's are white with a registered sign; laid on the game's own by size and place (`ui\logo.py`) |
| GEO and RUN (on a second sheet) | font | Courier New Bold; the Japanese option labels around them enlarged |
| Everything else on the sheet | enlarged | |

### Windows (window type 1, `ui\window1.py`)

| What | Made | How |
|---|---|---|
| Background stripes (both formats; also the title screens' faint overlay; window type 3's, its stripes in another order) | exact | the game's stripes at 4x |
| Window type 3's frame | | the same pieces as type 1's (identical texels), so the same HD pieces |
| Silver trim along the top, through the titles, along the bottom | drawn | a bright core as wide as the game's bright row, a soft glow over its dim rows |
| Corner pieces | drawn | as the trim; a second copy without the upright edges for the corners the game fades |
| Side pieces (the faint line down the sides) | drawn | left transparent |

### Menus, HUD and title screens (`ui\hud.py`, `ui\cursor.py`, `ui\buttons.py`, `ui\compass.py`, `ui\icons128.py`, `ui\securetoken.py`)

| What | Made | How |
|---|---|---|
| Menu buttons (pills) | drawn | the game's shading rebuilt as smooth profiles |
| The chat window's tabs (`ui\tabs.py`) | drawn | the game's light across the face, fitted smooth; the rim drawn freely (one even bevel, its edge a soft grey: the game's is nearly black at the corners and down the right), its corners round as the game squeezes them; its soft edge blended by the DLL (the game draws a tab unblended) |
| Title screen buttons (one pill, in three pieces) | drawn | the menu buttons' lighting and colours at the title pill's size |
| Menu cursor (six frames) | drawn | a cut glass gem on the game's outline (its corners fitted to the six frames): the head's two faces either side of its ridge and the tail's four (a + on top), each facet a plane in the colour fitted to the game's pixels on it, frame by frame; thin sharp light along the ridge and the +, its edges lit as glass, a thin even border in the game's edge colour, and one sheen sweeping up it as the game's does, its light the game's own cream; as see-through as the game's |
| Submenu triangles | drawn | smooth triangles in one even white as the buttons' letters (no back stripe, no dark edge), corners a little round; with the shading even the DLL draws each solid over its shadow (the game adds it, so the shadow showed through) and the shadow soft and near, as the letters' are |
| Red flags beside the target window and the menus | drawn | cut as gems, as the menu cursor is (`ui\hud.py` gem_flag): two faces either side of a ridge from the back's middle to the tip, each a plane in the colour fitted to the game's texels on it; a thin sharp light along the ridge, the edges lit as glass, a thin even border in the game's dark red; every light a lighter shade of the flag's own red; solid, as the game's |
| The chat log's auto-translate brackets (a green and a red ball, half of each drawn) | drawn | each ball lit as the game's: from where its highlight is (left of centre, a little high), one small glint there in a lighter shade of the ball's own colour; the red one also lit along its right edge, as the game's, so the closing bracket is as thick as the opening one; its colour ramp from the ball's own texels, as see-through as the game's, out to its cell's edge |
| The days' balls beside the clock (eight, one for each day) | sphere | the marbled glass ball, tinted from each ball's own texels, each its own day's colour |
| The map's markers (its balls: the player's marker's red stem, the small red dot, the four coloured balls) | sphere | the marbled glass ball, tinted from each ball's own texels, each its own colour (the dot in the red ball's); xihdui draws them upright, so their light never turns; the square gems and the X are Square Enix's, enlarged by ordinary resampling |
| The map's player arrowhead (the point of the player's marker), and the Wide Scan tracking arrow's frames | drawn | each arrowhead on the sheet cut as the menu cursor's head is, turned to point down (two faces either side of a ridge, a thin light line on it, glass edges, a thin border), its corners the game's and each face lit as the game's is on it, frame by frame, the player's (the bottom left one) opaque, coloured so the game's red tint gives the player ball's red (the game's is a third opaque); the Wide Scan frames in the game's colours and opacity |
| The red triangles beside "Locked" | drawn | `ui\locktri.py`: the shape and black outline of the triangle after "Storage Options" (`ui\tabtri.py`), its red fading from the game's at the bottom to the word's at the top; drawn blended |
| Target window's side wedges | drawn | an outline from the frame's corners to a slightly round tip, shaded as the game's flag (its solid texels, a smooth surface), its colour at the frame the light the frame adds there, easing to the flag's red at the tip (`ui\wedge.py`) |
| Network arrows | drawn | a cone on a rod, fitted to the game's, lit from above as `docs\CG_ICONS.md` (`ui\net_arrow.py`), opaque, in the game's tones, a faint dark outline; the game's dark rings move along the rod, smoothly, and its head darkens when the game's does (both by the DLL) |
| HP/MP/TP bars: the fill, and the track (also the windows' title bar gradient, drawn from the same sheet) | drawn | the track the game's glass, each row its mean along the bar (its colour blotches smoothed out); the fill drawn, fitted to the game's |
| Bar end caps (gold, green) | render | the metal ball (sannas66's model, rendered in Blender: below), its shading mapped through the game cap's own colours, lit from the upper left, soft edged; then each point scaled toward the game cap's smoothed colours there (green above, brown below) |
| Party MP bar, the scroll bar's ball | drawn / render | the bar a lit cylinder, its ends the caps' metal ball, small (the scroll bar's ball the metal ball, turned on end); the party MP bar's middle the same glass tube as the HP/MP bars (the clean style: none) |
| Scroll bar track (and the thumb drawn from it) | drawn | a cylinder lit from the front; in the glass style a glass tube on end, as the HP/MP bars' (its outer texel each side the tube's wall), the thumb a texel inside it each side, where the game draws it (the tube's wall is xihdui's, for consistency with the bars) |
| Red underline (Config: the chosen setting) | drawn | a smooth red line with a soft glow, the game's red, fading at its ends |
| Target window's red corner | drawn | a glowing line, its colour along each arm the game's |
| Compass ring | enlarged | the game's picture, its noise smoothed, its detail sharpened (an unsharp mask) |
| Compass dot | drawn | a shaded ball, its colours a ramp from the game's dot |
| Compass letters (N E S W) | font | Monotype Corsiva |
| "Prev" and "Next" (the parts sheet's lettering) | font | Monotype Corsiva, light letters with a thin dark outline as the compass letters, each word fitted to the game's word's box (`ui\hud.py` prev_next) |
| The title music's note (title screen config) | font | Segoe UI Symbol's eighth note, leaning as the game's, in its grey |
| The GM sign (over a Game Master's name, and on the small icon sheet) | drawn | drawn anew (`ui\gm_sign.py`): the game's red triangle, from its edges, on its red bar; "GM" in Georgia Bold Italic, white, outlined in see-through black as the names are; the game cell's own colours and opacity |
| The green and red "!" orbs (nameplate icons, and the small icon sheet's) | drawn | a ball of clear glass, the menus' "!" in its middle as a rounded solid, modelled and rendered in Blender (`ui\blender_orb.py`); one drawn by code kept beside it (`ui\bang_orb.py`), used without it |
| The linkpearl (a nameplate icon) | drawn | a ball and a matching pair of claws modelled in Blender, in nacre made of its own noise, lit as the game's is (`ui\blender_pearl.py`); its dark edge and deeper shade by `ui\linkpearl.py`. The small one is another drawing, and stays the game's enlarged |
| The blue "i" (a nameplate icon) | drawn | a ball with a bar and a dot raised on it, modelled and rendered in Blender (`ui\blender_icons.py`); a flat one kept beside it (`ui\info_icon.py`), used without it |
| The three blue dots (a nameplate icon, and the small icon sheet's) | drawn | a white ball with a blue border and three dimples, modelled and rendered in Blender (`ui\blender_icons.py`); a flat one kept beside it (`ui\dots_icon.py`), used without it |
| The yellow star (a nameplate icon, and the small icon sheet's) | drawn | a five-pointed star with straight sides, flat, its gold shaded as the game's by a smooth gradient, a thin dark edge (`ui\star_icon.py`); the small cells' a little taller, as the game's |
| The Square Enix ball (a nameplate icon) | drawn | Square Enix's E from its logo (its outline and colours, as a plain picture) on a grey ball lit in Blender, inside the "!" orbs' glass (`ui\blender_orb.py`, piece se) |
| The chest (a nameplate icon, and the small icon sheet's) | drawn | the game's own chest model and texture rendered in Blender at the game's icon's angle (`ui\blender_chest.py`), the texture's colours as they are |
| The petal, snowflake and moon (nameplate icons: event team marks) | drawn | flat clean shapes, filled with gradients fitted to the game's and outlined in their own dark (`ui\marks_icon.py`): a real sakura petal; a six-armed snowflake, its arms' branches kept apart; a crescent of two circles |
| The red status ball (a nameplate icon) | drawn | flat, as the Friend List's status pictures: the same ring and face, in the game's red and pale ring, two pale dashes running out of the ring (`ui\offline_icon.py`) |
| The wakaba mark (a nameplate icon: the trial player) | drawn | the standard beginner's mark as shapes, flat: yellow and green halves meeting with no line, a black outline, both running out through the point; laid on the cell in perspective as the game's is, its colours fitted to the game's (`ui\wakaba_icon.py`) |
| The M globe (a nameplate icon) | drawn | the Earth as a ball lit as the "i" is, its land Natural Earth's (public domain), a white M raised on it in Monotype Corsiva, the compass letters' font (`ui\blender_icons.py` piece globe, `ui\globe_icon.py`) |
| The two arrows (a nameplate icon, and the small icon sheet's) | drawn | two arrows chasing round a circle, drawn anew (the game's are a blur at 32 texels): flat-faced solids in the "!" orbs' glass, modelled and rendered in Blender (`ui\blender_orb.py`, piece arrows), in the game's green and orange |
| The rest of the nameplate icons | enlarged | the game's, enlarged smoothly |
| Item badges (Aug, Rare, Ex, Tmp, and Alt on the second sheet) | drawn | Blender's own UV sphere (no one's art), its clear coat and lights set by `ui\blender_ball.py`, rendered by `ui\render_badges.ps1` with the game's badge letters drawn again printed under the coat; coloured from the game's badges, the game ball's dark rim round it |
| The equipment menu's slot tiles | drawn | the game's bevel rebuilt, its greys sampled from the game's tile |
| The blue map dot (players, on the map screen and ximap's map) | drawn | the bars' end-cap ball (`ui\hud.py` ball), in a party member's name's light cyan rather than the game ball's navy |
| The character creator's slanted line | drawn | an anti-aliased line with the game's dark edges and light core |
| The nations' crests (the Profile's flags, and the small crests by names) | drawn and provided | xihdui's own for five nations (`ui\art\crests`, below); fuzzyren's HD flag set in their place when the player puts it in the addon's `flags` folder (none of it ships): the picture with its background and border fitted whole to the crest's square and scaled down smoothly (`ui\crests.py`). A nation with neither keeps the game's own crest |
| The software keyboard (the text-input sheet) | font / enlarged | its letters, accented letters and symbols in TeX Gyre Heros Bold, as the title screen's buttons; its arrows and lone accents the game's, sharpened |
| The rest of the small icon sheet (the icons not redrawn above) | enlarged | |
| Security token (the title screen's "Secured") | provided | two product pictures of the token from Square Enix's support site ([its security token FAQ](https://support.na.square-enix.com/faqarticle.php?kid=82836&id=496&la=1); not committed, read from `fonts\out\ref`; the HD token made from them is `ui\art\token.png`): the front view (its LCD empty) cut from its flat background, key ring and the stub's silver end left off; a label's arrow drawn across it covered with the same place in the second picture (scaled and moved onto the first where they match best, blended in); a smooth edge; fitted to the game's box at its opacity, a touch darker |
| The rest of each HUD sheet (orbs, "Prev"/"Next", the gil coin, the kana sheet, ...) | enlarged | |

## Fonts

Every font the build renders letters from. The made-with fonts are never shipped: the build reads each from your installed fonts (or the addon's `fonts\` folder). Where one is missing it uses the free font that comes with xihdui (`fonts\free`, recorded with their makers, sources and sha256 in `tools\asset_registry.py`, BUNDLED). Scored against the game with only the free fonts (made-with in brackets): the big font 94.6 (97.2), window titles 90.3 (90.7), "Prev" and "Next" 89.2 (86.4), the music note 64.6 (79.9); the compass letters 94.3 (94.1) with Chorus. Which part gets which, and the three with no free font: [docs\fonts.md](docs/fonts.md).

<!-- font table: written by tools\asset_table.py -->

| Font | Maker | Draws | Licence | How to get it | Free alternative |
|---|---|---|---|---|---|
| TeX Gyre Heros Cn Bold Italic | GUST e-foundry, after URW's fonts | damage numbers | free (GUST Font License) | comes with xihdui | itself |
| Helvetica Condensed Oblique | Linotype (Monotype) | names over characters, party names, the version underscore | commercial | bought (Linotype, MyFonts) | TeX Gyre Heros Cn Italic (GUST Font License, free); Nimbus Sans Narrow Oblique (URW, free) |
| Nimbus Sans L Bold Italic | URW | menu labels and buttons, the macro book buttons | free (URW base 35, GPL with a font exception) | Ghostscript's fonts, Linux distributions | TeX Gyre Heros Bold Italic (GUST Font License) |
| TeX Gyre Heros Bold | GUST e-foundry, after URW's fonts | title screen button letters, the software keyboard, rank letters | free (GUST Font License) | comes with xihdui | itself |
| Nimbus Sans L Regular | URW | rank letters | free (URW base 35, GPL with a font exception) | Ghostscript's fonts, Linux distributions | TeX Gyre Heros Regular (GUST Font License) |
| Nimbus Sans L Bold Condensed | URW | the big font's Latin letters (the chat log, the Help line) | free (URW base 35, GPL with a font exception) | Ghostscript's fonts, Linux distributions | TeX Gyre Heros Cn Bold (GUST Font License) |
| FOT-Rodin Pro DB | Fontworks | the big font's kana, kanji and symbols | commercial | bought (Fontworks LETS, Monotype) | Source Han Sans JP Medium or Noto Sans JP Medium (SIL Open Font License) |
| Bookman Old Style Bold | Monotype | window titles (slanted: the game's own letters are an upright font slanted) | commercial | with Microsoft Office; bought (Monotype) | TeX Gyre Bonum Bold, slanted (GUST Font License): 0.95 alike, against 0.97 (2026-11-24) |
| Courier New Bold | Monotype | job and race abbreviations, GEO and RUN | commercial (Windows) | with Windows | TeX Gyre Cursor Bold (GUST Font License): 0.92 alike, against 0.93 (2026-11-24) |
| Mistral | after Roger Excoffon (1953; Monotype/ITC) | character list information, the race names | commercial | with Microsoft Office; MistralMN, the same script, is used where that is missing | no close free font known: without it, keep the game's lettering (enlarged) |
| Monotype Corsiva | Monotype | the compass letters (N E S W), "Prev" and "Next" | commercial | with Windows and Microsoft Office | TeX Gyre Chorus (GUST Font License): compass letters 94.3, against Z003's 93.4 (2026-11-24); not bundled: Z003 (URW base 35, AGPL) |
| Segoe UI Symbol | Microsoft | the title music's note | commercial (Windows) | with Windows | Noto Sans Symbols 2 or DejaVu Sans (free) |
| Georgia Bold Italic | Matthew Carter (Microsoft) | the GM sign's letters | commercial (Windows) | with Windows | without it, the game's GM sign (the build and xihdui say so); free, not tried: Gelasio Bold Italic (SIL Open Font License) |
| Arial Black | Monotype | the title screen's copyright line | commercial (Windows) | with Windows | without it, the game's letters, enlarged (the build and xihdui say so) |

<!-- end of font table -->

## What to redo next

Where a hand-drawn picture would change the game most: how often the piece is seen, times how far it is from tier S, a little more when it matches the game poorly. "As is" means accepted as it stands; a higher tier may always replace a lower one ([how](CONTRIBUTING.md)). Pieces drawn from fonts are not listed, nor plain shapes.

<!-- next table: written by tools\asset_table.py -->

| | Piece (its name for `try.cmd`) | Tier | Match | Seen | Why it matters, or what was decided |
|---|---|---|---|---|---|
| 1 | Compass ring (`compassring`) | C | 62 | always | as is (2026-10-27) |
| 2 | The gold coin beside Current Gil (`gilcoin`) | C | 51 | often | the Gil item's own icon in the sheet's small coin's place: more detail than the sheet's coin |
| 3 | Menu cursor (six frames) (`cursor`) | B | 71 | always | redrawn and accepted at 71.1 (2026-11-29); the only style since 2026-11-29 |
| 4 | The chat log's auto-translate brackets (a green and a red ball) (`brackets`) | B | 82 | always | redrawn and accepted (2026-11-29): both brackets as thick as the game's |
| 5 | The bazaar sack (a nameplate icon, large and small) (`sackicon`) | C | 74 | often | its small cells the large drawing made small, where the game's are a separate, rougher one |
| 6 | HP/MP/TP bars: the fill, and the track (the game's glass, each row smoothed along the bar) (`barfill`) | B | 85 | always |  |
| 7 | Party MP bar (`mpbar`) | B | 86 | always | as is (2026-10-27) |
| 8 | Menu buttons (pills) (`buttons`) | B | 95 | always |  |
| 9 | The rest of each HUD sheet (the kana sheet, ...) (`resthud`) | C | n/a | often |  |
| 10 | The map's player arrowhead (the point of the player's marker) (`maparrow`) | B | 37 | often | a picture of its own (the sheet's cell is a Wide Scan frame too; the DLL draws the point from this one where the game tints it red); cut as the menu cursor's head is (two faces either side of a ridge, a thin light line on it, glass edges, a thin border), turned to point down, its light the game's; opaque and the ball's red (the game's is a third opaque, paler than its ball): easier to see on the map |
| 11 | Submenu triangles (the red ones beside "Locked" are a picture of their own: ui/locktri.py, on screen only) (`triangles`) | B | 40 | often | one even fill with soft edges and slightly rounded corners (0.15 texels), no dark edge or back column: as the buttons' letters beside it (the game's shading dropped); with the shading even the DLL draws it solid over its shadow, and that shadow soft and as near as the letters' |
| 12 | The blue map dot (players, on the map screen and ximap's map) (`markblue`) | B | 61 | often | as is (2026-11-24) |
| 13 | Red flags beside the target window and the menus (`flags`) | B | 73 | often | redrawn and accepted (2026-11-29) |
| 14 | Item badges (Aug, Rare, Ex, Tmp; and Alt) (`badges`) | B | 79 | often | as is (2026-11-24) |
| 15 | Compass dot (`compassdot`) | B | 85 | often | as is (2026-10-27) |
| 16 | Scroll bar: thumb, its ends, and the track (the game's glass, each column smoothed along it) (`scrollbar`) | B | 88 | often | as is (2026-10-27) |
| 17 | The days' balls beside the clock (`dayballs`) | A | 59 | always | as is (2026-10-27): not exact; from a human-made picture |
| 18 | Target window's red corner (`redcorner`) | B | 96 | often |  |
| 19 | Macro palette button tile (`macrotile`) | B | 99 | often |  |
| 20 | The equipment menu's slot tiles (`itemslot`) | B | 100 | often |  |

<!-- end of next table -->

Nothing is drawn yet for the status icons and the campaign map. Everything that is still the game's, and when: the README's [Not everything is HD yet](README.md#not-everything-is-hd-yet).

## Tier table

<!-- tier table: written by tools\asset_table.py -->

Pieces by tier: S 0, A 33, B 51, C 17, D 0, F 0.

Match: the native-size check (`tools\assetcheck.py`), 100 the game's own picture; the pass mark is 85. A piece with several checks shows its lowest. "font" scores where the letters sit and how big, never their weight. Scores from 2026-12-16, xihdui 0.18.1.998.

| Tier | Piece | Made | From | Licence | Source in the repo | Match | Notes |
|---|---|---|---|---|---|---|---|
| A | Names over characters, party names | font | Helvetica Condensed Oblique (Linotype) | installed font | no | fitted: each letter's width, height and place to the game's cell (fonts\fit_glyphs.py, fit_small.py), never its weight |  |
| A | Damage numbers | font | TeX Gyre Heros Cn Bold Italic (GUST) | comes with xihdui | no | fitted: each letter's width, height and place to the game's cell (fonts\fit_glyphs.py, fit_small.py), never its weight |  |
| A | Menu labels and buttons (the small font), the macro book buttons | font | Nimbus Sans L Bold Italic (URW) | installed font | no | fitted: each letter's width, height and place to the game's cell (fonts\fit_glyphs.py, fit_small.py), never its weight |  |
| A | Window titles drawn by xihdui, their digits and punctuation | font | Bookman Old Style Bold, slanted (Monotype) | installed font | no | fitted: each letter's width, height and place to the game's cell (fonts\fit_glyphs.py, fit_small.py), never its weight |  |
| A | Controller buttons and the Numpad + keycap in menu hints | provided | Kenney's Input Prompts | CC0 | ui\prompts | on screen only, no score of its own (Kenney's shapes, sized to the menu font) |  |
| A | The underscore in the title screen's version | font | Helvetica Condensed Oblique (Linotype) | installed font | no | fitted: each letter's width, height and place to the game's cell (fonts\fit_glyphs.py, fit_small.py), never its weight |  |
| A | The Help line and the title screens' bottom line (scrolling, holding, fading) | game's | the big font's letters, below; timing by code |  | code | on screen only, no score of its own (the big font's letters are checked: bigfont) |  |
| A | The big font's letters (chat log, Help line; Latin, kana, kanji) | font | Nimbus Sans L Condensed Bold (URW) for Latin, FOT-Rodin Pro DB (Fontworks) for kana and kanji; cells it cannot name are Square Enix's (from your install, not shipped), enlarged | installed fonts | no | 97 (font) |  |
| A | Character list information (name, World, Race, Job, Level, Area), the race names as pictures | font | Mistral (Monotype/ITC) | installed font | no | 95 (font) |  |
| A | Title screen button letters ("Select Character", "Accept") | font | TeX Gyre Heros Bold (GUST), not an exact match: the game's own font isn't known | comes with xihdui | no | 100 (font) |  |
| A | Title letters, job and race abbreviations, rank letters and digits on the window title sheet | font | Bookman Old Style Bold, slanted, and Courier New Bold (Monotype); Nimbus Sans L (URW) | installed fonts | no | 93 (font) |  |
| A | The PlayOnline logo | provided | a larger copy of the logo (Square Enix's), its trademark sign left out |  | ui\art\playonline.png | 7 | decided: as is (2026-10-27) |
| A | GEO and RUN | font | Courier New Bold (Monotype); the Japanese labels around them Square Enix's (from your install, not shipped), enlarged | installed font | no | 99 (font) |  |
| A | The new adventurer's question mark (a nameplate icon) | drawn | Times New Roman's question mark (Monotype), outlined, its dot round, as rounded solids rendered in Blender (ui/blender_question.py; one lit by code and a flat one by ui/question_mark.py kept beside it) | font (a picture of it) | ui\art\question_cg.png, ui\art\question_drawn.png, ui\art\question_flat.png | 31 | decided: as is (2026-11-24): one picture everywhere the icon is used |
| A | The green "!" and red "-" of the OK, Take, Cancel and Drop buttons | drawn | Times New Roman Bold's exclamation mark (Monotype), its stem, slanted, with an oval dot (ui/exclaim.py); the bar drawn in code | font (a picture of it) | ui\art\exclaim.png | 76 | **under the pass mark: for review** |
| A | The green, red and yellow "!" in a glass ball (nameplate icons, and the small icon sheet's) | drawn | the menus' "!" (Times New Roman Bold's stem, ui/exclaim.py), a rounded solid in a ball of glass, modelled and rendered in Blender (ui/blender_orb.py; one drawn by code, ui/bang_orb.py, kept beside it), fitted to Square Enix's (from your install, not shipped); the yellow one (the Records of Eminence's, which the game makes of the green orb with its yellow day ball over it) in the same glass, tinted yellow | font (a picture of it) | ui\art\orb_green.png, ui\art\orb_red.png, ui\art\orb_yellow.png, ui\art\orb_green_drawn.png, ui\art\orb_red_drawn.png | 65 | on purpose: clear glass, darker than the game's, its light set out as the game's; the "!" rounded and in its middle; one picture everywhere the icon is used; **under the pass mark: for review** |
| A | The menus' small blue round icons (To List, Messages, Online Stat. and nine more) | provided | PlayOnline's own copies, twice the game's size, read from the player's PlayOnline (its skins, unscrambled by ui/pol_icons.py); the sheet's disk, arrow, envelope and speech bubble the game's, enlarged |  | no | 56 | on purpose: the same drawings as the game's, larger; **under the pass mark: for review** |
| A | The nameplates' blue sphere (and the small icon sheet's) | provided | PlayOnline's sphere from its wallpaper, read from the player's PlayOnline (ui/pol_icons.py): its lines and light, turned as the game's, on the game's blue |  | no | 75 | on purpose: its lines as PlayOnline draws them; the game's colours; **under the pass mark: for review** |
| A | The warning triangle (the game's messages) | provided | PlayOnline's warning triangle from its help pictures, read from the player's PlayOnline (ui/pol_icons.py), in the game's triangle's place |  | no | 74 | on purpose: a different drawing from the game's (round corners, a heavy outline), chosen for its sharpness; kept 4 texels in from the game's triangle, where the game stops drawing its texture (its corners were cut there); decided: as is, inset (2026-11-29) |
| A | The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | render | "Metal ball" by sannas66 (its shape; material and lights by xihdui), rendered in Blender (ui\blender_ball.py); in Square Enix's (from your install, not shipped) balls' colours (ui/ball_icons.py): the pale one with a granite mottle drawn by code and the game ball's own light and shade; the red triangle the GM sign's | CC BY 4.0 | code, ui\art\metal_ball.png | 53 | on purpose: one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match; **under the pass mark: for review** |
| A | The days' balls beside the clock | sphere | "Green Sphere 2 PNG" by clipartcotttage; Square Enix's (from your install, not shipped) balls' colours | CC BY 3.0 | ui\art\sphere.png | 59 | decided: as is (2026-10-27): not exact; from a human-made picture |
| A | "Prev" and "Next" | font | Monotype Corsiva (Monotype) | installed font | no | 86 (font) |  |
| A | The map's marker balls (the player's red ball, the small red dot, four coloured balls) | sphere | "Green Sphere 2 PNG" by clipartcotttage; Square Enix's (from your install, not shipped) balls' colours | CC BY 3.0 | ui\art\sphere.png | 60 | on purpose: drawn upright (their light never turns); decided: as is (2026-10-27): not exact; from a human-made picture |
| A | Bar end caps | render | "Metal ball" by sannas66 (its shape; material and lights by xihdui), rendered in Blender (ui\blender_ball.py); Square Enix's (from your install, not shipped) cap's colours | CC BY 4.0 | ui\art\metal_ball.png | 71 | decided: as is (2026-10-27) |
| A | Scroll bar ball | render | "Metal ball" by sannas66 (its shape; material and lights by xihdui), rendered in Blender (ui\blender_ball.py); Square Enix's (from your install, not shipped) ball's colours | CC BY 4.0 | ui\art\metal_ball.png | 91 | decided: as is (2026-10-27) |
| A | Compass letters (N E S W) | font | Monotype Corsiva (Monotype) | installed font | no | 92 (font) |  |
| A | The title music's note (title screen config) | font | Segoe UI Symbol (Microsoft) | installed font | no | 80 (font) | decided: as is (2026-10-27) |
| A | Security token (the title screen's "Secured") | provided | two product pictures of the token (Square Enix's, from its support site), made into the HD token by ui\securetoken.py |  | ui\art\token.png | 80 | decided: as is (2026-10-27) |
| A | The title screen's expansion banners, and two more (Rhapsodies of Vana'diel, The Voracious Resurgence) | provided | each expansion's key art and logo, Square Enix's (the Rise of the Zilart logo a redrawn copy from LaunchBox), in the crop and fade the game's have |  | ui\art\banners.png | 87 | on purpose: the logos one size, centred, their TM beside them; the three Abyssea ones one picture |
| A | The title screen's copyright line | font | Arial Black (Monotype) | installed font | no | 94 (font) |  |
| A | The title screen's logo | provided | the logo from Square Enix's site, its background cut out (Affinity); used as it is (black letters, TM) |  | ui\art\logo.png | 60 | decided: as is (2026-11-24) |
| A | The software keyboard's letters, accented letters and symbols (the text-input sheet) | font | TeX Gyre Heros Bold (GUST), as the title screen's button letters | comes with xihdui | no | with the title screen's button letters, the same letters (their check: titlelabels) |  |
| A | The conquest map's region balls (a grey and a tan one on the small icon sheet) | sphere | "Green Sphere 2 PNG" by clipartcotttage; Square Enix's (from your install, not shipped) balls' colours | CC BY 3.0 | ui\art\sphere.png | with the small icon sheet they are on (its check: icons128) |  |
| B | The ellipsis after a shortened name | drawn | three discs, the names' period's size |  | code | on screen only, no score of its own |  |
| B | The fraction slash (33/50) | drawn | a stroke as thick as the digits' stems |  | code | on screen only, no score of its own |  |
| B | The female and male signs on the character list | drawn | traced from Square Enix's (from your install, not shipped) as vector outlines, at their true weight, outlined as the Mistral race names beside them |  | code | 70 | on purpose: the game's brush strokes kept (traced from how much of each texel is fill, never thickened), the edge smoothed along it, the race names' own outline round them: ui\gender_signs.py, fonts\charinfo_art.py; **under the pass mark: for review** |
| B | Male and female signs on the window title sheet | drawn | the character list's (traced from Square Enix's (from your install, not shipped)) made smaller |  | code | 25 | on purpose: the character list's two signs made smaller (one look for both), each fitted into the game's here with its outline; the game's are rough 11-texel pixel art, so the score is low: ui\menu2fon_extras.py; **under the pass mark: for review** |
| B | The four "Downloading data" dots | drawn | discs at the game's centres, sizes and shade |  | code | on screen only, no score of its own |  |
| B | The title music's ring of dots | game's | the dots above, placed on an even ring by code |  | code | on screen only, no score of its own |  |
| B | Silver trim along the top, through the titles, along the bottom | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 0 | on purpose: a bright core with a soft glow, in place of the game's three hard rows; decided: as is (2026-10-27): a little thinner than the game's |
| B | Window corner pieces (and their faded copies) | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 0 | on purpose: drawn as the trim: a core and a glow; decided: as is (2026-10-27): intended |
| B | Window side pieces (the faint line down the sides) | drawn |  |  | code | 0 | on purpose: left transparent; decided: as is (2026-10-27): intended |
| B | Menu buttons (pills) | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 95 |  |
| B | Chat window's tabs | drawn | fitted to Square Enix's (from your install, not shipped); the rest of its sheet as it was, enlarged |  | code | 95 | on purpose: its rim drawn freely: one even bevel, a soft grey edge in place of the game's nearly black corners, right side and bottom |
| B | Title screen buttons | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 97 |  |
| B | Menu cursor (six frames) | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 71 | on purpose: a cut glass gem on the game's outline (its corners fitted to the six frames), its facets reaching a thin even border, a ridge down the head and a + on the tail, each facet the game's colour frame by frame, one sheen sweeping up it as the game's does; decided: redrawn and accepted at 71.1 (2026-11-29); the only style since 2026-11-29 |
| B | Submenu triangles (the red ones beside "Locked" are a picture of their own: ui/locktri.py, on screen only) | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 40 | on purpose: one even fill with soft edges and slightly rounded corners (0.15 texels), no dark edge or back column: as the buttons' letters beside it (the game's shading dropped); with the shading even the DLL draws it solid over its shadow, and that shadow soft and as near as the letters'; **under the pass mark: for review** |
| B | Red flags beside the target window and the menus | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 73 | on purpose: cut as gems as the menu cursor is: two faces either side of a ridge, each the game's colour, a thin sharp light along the ridge, edges lit as glass, a thin even dark red border; decided: redrawn and accepted (2026-11-29) |
| B | Target window's side wedges | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | on screen only, no score of its own | on purpose: drawn for the shape the game stretches its small flag to (its colour at the join the window frame's): judged in the replayer against the game's Target window |
| B | The triangle after "Storage Options" | drawn | its shape the one in Square Enix's (from your install, not shipped), drawn in code as a letter is |  | code | on screen only, no score of its own | on purpose: as a letter of the words it follows: their fill, outline and opacity |
| B | The chat log's auto-translate brackets (a green and a red ball) | drawn | a ball lit as Square Enix's (from your install, not shipped) (its highlight where theirs is; the red one lit along its right edge), its colours a ramp from the game ball's |  | code | 82 | decided: redrawn and accepted (2026-11-29): both brackets as thick as the game's |
| B | The blue map dot (players, on the map screen and ximap's map) | drawn | the bars' end-cap ball (as the red player ball), its light and shade Square Enix's (from your install, not shipped) ball |  | code | 61 | on purpose: a party member's name's light cyan (its tint c0618080), not the game ball's navy; decided: as is (2026-11-24) |
| B | The equipment menu's slot tiles | drawn | fitted to Square Enix's (from your install, not shipped) (its bevel's greys) |  | code | 100 |  |
| B | The GM sign (over a Game Master's name, and the small icon sheet's) | drawn | drawn anew: the game's triangle from its edges, on a red bar; Georgia Bold Italic letters outlined in dark; Square Enix's (from your install, not shipped) colours | installed font | code | 55 | decided: drawn again (2026-10-30) |
| B | The cyan arrow of the Return button (the delivery box) | drawn | a polygon in code (ui/hud.py): a stem turning into a bar with an arrowhead, of even width, in the game's cyan; fitted to Square Enix's (from your install, not shipped) |  | code | 52 | on purpose: its width even and its edges clean where the game's is lumpy; **under the pass mark: for review** |
| B | The linkpearl (a nameplate icon, tinted by the game with the linkshell's colour) | drawn | a ball and a matching pair of claws modelled in code, in nacre made of Blender's own noise (no one's art), lit and rendered by ui\blender_pearl.py; its light and colours after Square Enix's (from your install, not shipped) |  | ui\art\linkpearl.png | 66 | on purpose: a true ball where the game's is cut flat below; one matching pair of hooks, turned away, with an open gap between them; the nacre's colours in slow clouds, the game's dither left out; its shade deeper, for the game doubles the linkshell's colour; decided: accepted at 79.8 (2026-11-25) |
| B | The Linkpearl item's icon (in the item lists, and large beside the item's description; tinted by the game with the linkshell's colour) | drawn | the nameplate's linkpearl (ui\art\linkpearl.png), moved to where the item's sits in its square by ui\item_linkpearl.py; its outline fitted to Square Enix's (from your install, not shipped) |  | ui\art\linkpearl.png | 85 | on purpose: the nameplate's pearl, so the two are one thing: a true ball, one matching pair of hooks with an open gap between them where the game's item has its lower hook nearer the ball |
| B | The blue "i" (a nameplate icon) | drawn | a ball with a bar and a dot raised on it (Blender's own icosphere, sculpted, coloured and lit by ui/blender_icons.py; a flat picture by ui/info_icon.py kept beside it), their sizes fitted to Square Enix's (from your install, not shipped) |  | ui\art\info_cg.png, ui\art\info_flat.png | 87 | on purpose: made even and in the middle (the game's dot and bar are a little off it) |
| B | The three blue dots (a nameplate icon, and the small icon sheet's) | drawn | drawn flat by code (ui/flat_icons.py: Away of the Friend List's online status), its shapes and colours fitted to Square Enix's (from your install, not shipped) |  | ui\art\dots_flat.png | 80 | on purpose: one picture everywhere the icon is used; **under the pass mark: for review** |
| B | The Friend List's online status (Online, Away, Invisible) and its page | drawn | drawn flat by code (ui/flat_icons.py), their shapes and colours fitted to Square Enix's (from your install, not shipped) |  | code | 84 | on purpose: one ring and one face for the round three; made even and in the middle; **under the pass mark: for review** |
| B | The yellow star (a nameplate icon, and the small icon sheet's) | drawn | a five-pointed star with straight sides, flat, gold shaded as the game's by a smooth gradient, a thin dark edge (ui/star_icon.py), fitted to Square Enix's (from your install, not shipped) |  | ui\art\star_flat.png, ui\art\star_small.png | 66 | on purpose: every point and side made even; the shading smooth where the game's is dithered, its contrast raised; **under the pass mark: for review** |
| B | The Square Enix ball (a nameplate icon) | drawn | Square Enix's E, as its logo's SVG has it (outline and colours), a plain picture on a grey ball lit in Blender, inside a ball of glass (ui/blender_orb.py, piece se); after Square Enix's (from your install, not shipped) | Square Enix's (its logo) | ui\art\se_ball.png | 85 | on purpose: the E whole, straight and unshaded, where the game's is half lost in a reflection; **under the pass mark: for review** |
| B | The two arrows in a ball (a nameplate icon, and the small icon sheet's) | drawn | two arrows chasing round a circle, each a third of a turn with a large head, its tail cut parallel to the other's head; flat-faced solids in the green and red "!" orbs' glass, modelled and rendered in Blender (ui/blender_orb.py, piece arrows); after Square Enix's (from your install, not shipped) |  | ui\art\orb_arrows.png | 68 | on purpose: drawn anew rather than traced: the game's arrows are a blur at 32 texels; their green and orange and their layout kept, the shape made clean; **under the pass mark: for review** |
| B | The M globe (a nameplate icon) | drawn | the Earth as a ball lit as the "i" is, its land Natural Earth's (1:110m, public domain), a white M raised on it in the compass letters' font (Monotype Corsiva), outlined; modelled and rendered in Blender (ui/blender_icons.py, piece globe; ui/globe_icon.py); after Square Enix's (from your install, not shipped) | public domain (the map); the font a picture of it | ui\art\globe_cg.png, ui\art\ne_land.png | 75 | on purpose: a clear map where the game's globe is a blur; its blue and green kept; **under the pass mark: for review** |
| B | The wakaba mark (a nameplate icon: the trial player) | drawn | the standard beginner's mark (two halves, yellow and green, in a black outline, running out through its point), flat, laid on the cell in perspective as the game's is, each half's colour a gradient fitted to the game's (ui/wakaba_icon.py); after Square Enix's (from your install, not shipped) |  | ui\art\wakaba.png | 54 | on purpose: the standard mark's proportions; its halves meet with no line between them, as the game's do; **under the pass mark: for review** |
| B | The red status ball (a nameplate icon) | drawn | flat, as the Friend List's status pictures (ui/flat_icons.py): a ring, a red face, two pale dashes running out of the ring, a gap between them (ui/offline_icon.py); after Square Enix's (from your install, not shipped) |  | ui\art\offline_flat.png | 70 | on purpose: flat where the game's is a shiny ball, to match the Friend List's flat status set; made even and in the middle; **under the pass mark: for review** |
| B | The petal, snowflake and moon (nameplate icons: event team marks) | drawn | flat clean shapes, each filled with a gradient fitted to the game's and outlined in its own dark (ui/marks_icon.py): a real sakura petal as curves, placed as the game's; a snowflake of six arms fitted to the game's; a crescent of two circles; after Square Enix's (from your install, not shipped) |  | ui\art\mark_petal.png, ui\art\mark_snow.png, ui\art\mark_moon.png | 60 | on purpose: the petal a real one's shape where the game's is lopsided; the snowflake's arms' branches kept just apart, where the game's run together; **under the pass mark: for review** |
| B | The red and blue banners (nameplate icons: team marks, and the small icon sheet's) | drawn | flat as the game's: a pale emblem on the banner's colour, its right half one outline of points placed by hand and mirrored, an eye cut out of each (ui/banner_marks.py); the game's colours; after Square Enix's (from your install, not shipped) |  | ui\art\banner_red.png, ui\art\banner_blue.png | 93 | on purpose: smooth curves where the game's are stepped; the corners rounded a little, the eyes almonds |
| B | The tan, silver and gold flags (nameplate icons) | drawn | cloth in the wind, each an outline of points placed by hand with curves through them, placed on the game's cell by the check's fit; an even gap from a round-ended pole lit across; the game's colours, lightly shaded along the folds (ui/flag_icons.py); after Square Enix's (from your install, not shipped) |  | ui\art\flag_tan.png, ui\art\flag_silver.png, ui\art\flag_gold.png | 63 | on purpose: flags waving as cloth does (the silver's top and bottom one wave, both its ends straight; the gold's end furled under), where the game's are stiff; **under the pass mark: for review** |
| B | The chest (a nameplate icon, and the small icon sheet's) | drawn | the game's own chest model and texture (ROM/8/113.DAT), rendered in Blender at the game's icon's angle, lit as the other icons (ui/blender_chest.py); the texture as it is | Square Enix's (the model and texture) | ui\art\chest_cg.png | 74 | on purpose: the game's model rendered large where its icon is a blurred render; the texture's colours left as they are, greyer than the icon's brown: warming them would score higher, but the icon is meant to be the chest as the game draws it; decided: accepted at 77.2 (2026-11-28): the texture never tinted |
| B | Item badges (Aug, Rare, Ex, Tmp; and Alt) | drawn | Blender's own UV sphere (no one's art), its coat and lights set by ui\blender_ball.py, rendered by ui\render_badges.ps1; the game's letters drawn again; Square Enix's (from your install, not shipped) colours |  | ui\art\badges, ui\art\badge_ball.png | 79 | on purpose: the word printed on the ball under a soft clear coat, lit for a label (a band of light along the top, a glow low down, its middle even for the word), a faint marbling; the game ball's dark rim; decided: as is (2026-11-24) |
| B | The character creator's slanted line (the name's box to the guide's name) | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 90 | on purpose: anti-aliased, the game's dark edges and light core; its unused level piece hard edged, so it never bleeds in |
| B | The map's player arrowhead (the point of the player's marker) | drawn | the menu cursor's head, on the game's corners and light, Square Enix's (from your install, not shipped) |  | code | 37 | on purpose: a picture of its own (the sheet's cell is a Wide Scan frame too; the DLL draws the point from this one where the game tints it red); cut as the menu cursor's head is (two faces either side of a ridge, a thin light line on it, glass edges, a thin border), turned to point down, its light the game's; opaque and the ball's red (the game's is a third opaque, paler than its ball): easier to see on the map; **under the pass mark: for review** |
| B | The Wide Scan tracking arrow's six frames (the map's arrowheads sheet) | drawn | the menu cursor's head, on the game's corners and light, Square Enix's (from your install, not shipped) |  | code | 55 | on purpose: all six (the bottom left one too, which the player's point was drawn in and showed dark in the animation): the menu cursor's head itself, frame by frame, turned to point down, in the game's arrow colours and opacity: it animates as the cursor does (the game's frames and the cursor's paired by where their bright band sits; the darkest, the band gone past); **under the pass mark: for review** |
| B | Network arrows | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | on screen only, no score of its own | on purpose: a cone on a rod, made even where the game's are not (a straight back, one corner radius, one faint dark outline), by docs/CG_ICONS.md: ui/net_arrow.py; one whole arrow, drawn in a free corner of the sheet where the game draws a head and a shaft: nothing of the game's at that place to compare it with |
| B | HP/MP/TP bars: the fill, and the track (the game's glass, each row smoothed along the bar) | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 85 |  |
| B | Party MP bar | drawn | fitted to Square Enix's (from your install, not shipped); its ends the bar caps' metal ball ("Metal ball" by sannas66 (its shape; material and lights by xihdui), rendered in Blender (ui\blender_ball.py)) | CC BY 4.0 (its ends) | code, ui\art\metal_ball.png | 86 | decided: as is (2026-10-27) |
| B | Red underline (Config: the chosen setting) | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 33 | decided: as is (2026-10-27) |
| B | Target window's red corner | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 96 |  |
| B | Macro palette button tile | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 99 |  |
| B | Scroll bar: thumb, its ends, and the track (the game's glass, each column smoothed along it) | drawn | fitted to Square Enix's (from your install, not shipped); the thumb's ends the bar caps' metal ball ("Metal ball" by sannas66 (its shape; material and lights by xihdui), rendered in Blender (ui\blender_ball.py)) | CC BY 4.0 (the thumb's ends) | code, ui\art\metal_ball.png | 88 | decided: as is (2026-10-27) |
| B | Compass dot | drawn | fitted to Square Enix's (from your install, not shipped) |  | code | 85 | decided: as is (2026-10-27) |
| B | The nations' crests (the Profile's flags): the player's flag pictures, else xihdui's own (Bastok, Windurst, Jeuno, San d'Oria, Aht Urhgan) | drawn | the player's own copy of fuzzyren's "FFXI - Vana'diel nations/factions flag & emblems HD" (vgen.co/fuzzyren) when there, fitted by ui\crests.py; else Bastok's and Windurst's drawn in code after the game manual (ui\crest_bastok.py, ui\crest_windurst.py), Jeuno's and San d'Oria's from the printed game manual (Square Enix's), Aht Urhgan's from a scan of a print (Square Enix's); the other nations the game's own crest | MIT (xihdui's own; the designs Square Enix's); the manual's Square Enix's | ui\art\crests | 85 | on purpose: the official flags as printed: their borders and colours, where the game's are simplified |
| B | The nations' crests on the nameplate and small icon sheets (San d'Oria, Bastok, Windurst) | drawn | the same pictures as the crests (the player's flags, else xihdui's own), fitted by ui\crests.py | as the crests | ui\art\crests | 89 | on purpose: the official flags as printed, as the crests |
| C | The Change View hint's words without Mistral (with it, in that font) | enlarged | Square Enix's (from your install, not shipped) letters on the character list's sheet, enlarged |  | no | enlarged only: nothing drawn to judge |  |
| C | Window background stripes (types 1 and 3; the title screens' overlay) | exact | Square Enix's (from your install, not shipped), repeated at 4x |  | no | 100 |  |
| C | The bazaar sack (a nameplate icon, large and small) | enlarged | Square Enix's (from your install, not shipped): its large cell enlarged smoothly; its small cells that large cell made small (twice the game's small cell's detail) |  | no | 74 | on purpose: its small cells the large drawing made small, where the game's are a separate, rougher one; **under the pass mark: for review** |
| C | The two hands (a nameplate icon, large and small) | enlarged | Square Enix's (from your install, not shipped): its large cell enlarged smoothly; its small cells that large cell made small (twice the game's small cell's detail) |  | no | 76 | on purpose: its small cells the large drawing made small, where the game's are a separate, rougher one; **under the pass mark: for review** |
| C | The green shield with a lion (a nameplate icon, large and small) | enlarged | Square Enix's (from your install, not shipped): its large cell enlarged smoothly; its small cells that large cell made small (twice the game's small cell's detail) |  | no | 74 | on purpose: its small cells the large drawing made small, where the game's are a separate, rougher one; **under the pass mark: for review** |
| C | The blue shield with a dragon (a nameplate icon, large and small) | enlarged | Square Enix's (from your install, not shipped): its large cell enlarged smoothly; its small cells that large cell made small (twice the game's small cell's detail) |  | no | 73 | on purpose: its small cells the large drawing made small, where the game's are a separate, rougher one; **under the pass mark: for review** |
| C | The sword and shield (a nameplate icon, large and small) | enlarged | Square Enix's (from your install, not shipped): its large cell enlarged smoothly; its small cells that large cell made small (twice the game's small cell's detail) |  | no | 78 | on purpose: its small cells the large drawing made small, where the game's are a separate, rougher one; **under the pass mark: for review** |
| C | The sword (a nameplate icon, large and small) | enlarged | Square Enix's (from your install, not shipped): its large cell enlarged smoothly; its small cells that large cell made small (twice the game's small cell's detail) |  | no | 64 | on purpose: its small cells the large drawing made small, where the game's are a separate, rougher one; **under the pass mark: for review** |
| C | The horned face (a nameplate icon, large and small) | enlarged | Square Enix's (from your install, not shipped): its large cell enlarged smoothly; its small cells that large cell made small (twice the game's small cell's detail) |  | no | 88 | on purpose: its small cells the large drawing made small, where the game's are a separate, rougher one |
| C | The orange gem (a small nameplate icon: the game has no large one) | enlarged | Square Enix's (from your install, not shipped) |  | no | 95 |  |
| C | The grey ring (a small nameplate icon: the game has no large one) | enlarged | Square Enix's (from your install, not shipped) |  | no | 93 |  |
| C | The map's square gems and red X | enlarged | Square Enix's (from your install, not shipped) |  | no | 98 |  |
| C | Compass ring | enlarged | Square Enix's (from your install, not shipped), smoothed and sharpened by ordinary filters |  | no | 62 | decided: as is (2026-10-27) |
| C | The software keyboard's arrows and lone accents | enlarged | Square Enix's (from your install, not shipped), sharpened |  | no | enlarged only: nothing drawn to judge |  |
| C | The rest of the icon sheets, as a whole (each icon on them is a piece of its own; left: the music note's copy on the nameplate sheet, the text-input sheet's plain shapes) | enlarged | Square Enix's (from your install, not shipped) |  | no | 77 | **under the pass mark: for review** |
| C | The gold coin beside Current Gil | enlarged | Square Enix's (from your install, not shipped): the Gil item's icon (from the game's item file), enlarged |  | no | 51 | on purpose: the Gil item's own icon in the sheet's small coin's place: more detail than the sheet's coin; **under the pass mark: for review** |
| C | The rest of each HUD sheet (the kana sheet, ...) | enlarged | Square Enix's (from your install, not shipped) |  | no | enlarged only: nothing drawn to judge |  |

A piece with no score says how it is judged instead. "code": made by xihdui's code alone, nothing else needed.

### Under the pass mark

Each awaits a decision (rework, or keep as is), recorded in `tools\asset_registry.py`.

| Piece | Check | Match | Detail | On purpose |
|---|---|---|---|---|
| The green "!" and red "-" of the OK, Take, Cancel and Drop buttons | bars@1,18,9,30 | 75.8 | shape 85.9%, alpha 36.6, colour 4.0 |  |
| The green, red and yellow "!" in a glass ball (nameplate icons, and the small icon sheet's) | ustatshd@224,64,256,96 | 78.6 | shape 93.8%, alpha 28.9, colour 32.0 | clear glass, darker than the game's, its light set out as the game's; the "!" rounded and in its middle; one picture everywhere the icon is used |
| The green, red and yellow "!" in a glass ball (nameplate icons, and the small icon sheet's) | ustatshd@48,0,64,16 | 71.0 | shape 85.4%, alpha 32.2, colour 25.5 | clear glass, darker than the game's, its light set out as the game's; the "!" rounded and in its middle; one picture everywhere the icon is used |
| The green, red and yellow "!" in a glass ball (nameplate icons, and the small icon sheet's) | icons128@48,0,64,16 | 65.7 | shape 82.3%, alpha 39.8, colour 26.4 | clear glass, darker than the game's, its light set out as the game's; the "!" rounded and in its middle; one picture everywhere the icon is used |
| The green, red and yellow "!" in a glass ball (nameplate icons, and the small icon sheet's) | ustatshd@48,48,64,64 | 69.3 | shape 85.4%, alpha 34.9, colour 29.7 | clear glass, darker than the game's, its light set out as the game's; the "!" rounded and in its middle; one picture everywhere the icon is used |
| The green, red and yellow "!" in a glass ball (nameplate icons, and the small icon sheet's) | icons128@48,48,64,64 | 64.9 | shape 82.3%, alpha 39.8, colour 29.8 | clear glass, darker than the game's, its light set out as the game's; the "!" rounded and in its middle; one picture everywhere the icon is used |
| The menus' small blue round icons (To List, Messages, Online Stat. and nine more) | mesicon@0,0,64,48 | 55.9 | shape 74.8%, alpha 58.5, colour 17.0 | the same drawings as the game's, larger |
| The nameplates' blue sphere (and the small icon sheet's) | ustatshd@0,0,16,16 | 81.5 | shape 90.9%, alpha 20.2, colour 17.4 | its lines as PlayOnline draws them; the game's colours |
| The nameplates' blue sphere (and the small icon sheet's) | icons128@0,0,16,16 | 75.4 | shape 86.5%, alpha 26.1, colour 18.5 | its lines as PlayOnline draws them; the game's colours |
| The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | ustatshd@128,64,160,96 | 77.5 | shape 89.4%, alpha 35.5, colour 12.3 | one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match |
| The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | ustatshd@64,32,80,48 | 67.5 | shape 83.1%, alpha 44.4, colour 17.9 | one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match |
| The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | ustatshd@0,32,16,48 | 83.9 | shape 96.5%, alpha 18.4, colour 32.1 | one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match |
| The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | ustatshd@64,48,80,64 | 59.5 | shape 82.0%, alpha 45.9, colour 44.2 | one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match |
| The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | ustatshd@32,48,48,64 | 66.0 | shape 88.2%, alpha 34.6, colour 54.2 | one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match |
| The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | icons128@64,48,80,64 | 52.9 | shape 75.6%, alpha 50.9, colour 39.8 | one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match |
| The plain balls (nameplate icons, and the small icon sheet's): the pale stone ball, the white ball and bead, the white ball with a red triangle | icons128@32,48,48,64 | 67.2 | shape 89.1%, alpha 33.5, colour 54.1 | one soft ball where the game's are rough and dithered; the triangle the GM sign's, so the two reds match |
| The female and male signs on the character list | charinfo@183,29,209,61 | 70.5 | shape 84.3%, alpha 38.3, colour 16.5 | the game's brush strokes kept (traced from how much of each texel is fill, never thickened), the edge smoothed along it, the race names' own outline round them: ui\gender_signs.py, fonts\charinfo_art.py |
| The female and male signs on the character list | charinfo@214,30,249,60 | 74.8 | shape 87.1%, alpha 34.2, colour 15.0 | the game's brush strokes kept (traced from how much of each texel is fill, never thickened), the edge smoothed along it, the race names' own outline round them: ui\gender_signs.py, fonts\charinfo_art.py |
| Male and female signs on the window title sheet | menu2fon@114,0,162,18 | 25.1 | shape 63.6%, alpha 77.5, colour 76.5 | the character list's two signs made smaller (one look for both), each fitted into the game's here with its outline; the game's are rough 11-texel pixel art, so the score is low: ui\menu2fon_extras.py |
| Submenu triangles (the red ones beside "Locked" are a picture of their own: ui/locktri.py, on screen only) | wordtool@240,80,256,108 | 40.4 | shape 79.9%, alpha 54.4, colour 103.3 | one even fill with soft edges and slightly rounded corners (0.15 texels), no dark edge or back column: as the buttons' letters beside it (the game's shading dropped); with the shading even the DLL draws it solid over its shadow, and that shadow soft and as near as the letters' |
| The cyan arrow of the Return button (the delivery box) | bars@19,18,32,29 | 52.1 | shape 75.8%, alpha 55.5, colour 39.4 | its width even and its edges clean where the game's is lumpy |
| The three blue dots (a nameplate icon, and the small icon sheet's) | icons128@32,0,48,16 | 80.0 | shape 89.4%, alpha 20.2, colour 17.7 | one picture everywhere the icon is used |
| The Friend List's online status (Online, Away, Invisible) and its page | msgicon@0,0,32,32 | 84.5 | shape 93.9%, alpha 18.4, colour 19.2 | one ring and one face for the round three; made even and in the middle |
| The Friend List's online status (Online, Away, Invisible) and its page | msgicon@0,32,32,64 | 84.8 | shape 93.9%, alpha 18.4, colour 18.0 | one ring and one face for the round three; made even and in the middle |
| The yellow star (a nameplate icon, and the small icon sheet's) | ustatshd@192,64,224,96 | 84.9 | shape 93.8%, alpha 25.5, colour 10.2 | every point and side made even; the shading smooth where the game's is dithered, its contrast raised |
| The yellow star (a nameplate icon, and the small icon sheet's) | ustatshd@112,16,128,32 | 66.2 | shape 82.0%, alpha 48.6, colour 14.5 | every point and side made even; the shading smooth where the game's is dithered, its contrast raised |
| The yellow star (a nameplate icon, and the small icon sheet's) | icons128@112,16,128,32 | 81.4 | shape 92.2%, alpha 29.4, colour 13.7 | every point and side made even; the shading smooth where the game's is dithered, its contrast raised |
| The Square Enix ball (a nameplate icon) | ustatshd@192,96,224,128 | 84.6 | shape 98.0%, alpha 20.3, colour 33.0 | the E whole, straight and unshaded, where the game's is half lost in a reflection |
| The two arrows in a ball (a nameplate icon, and the small icon sheet's) | ustatshd@224,96,256,128 | 73.1 | shape 93.3%, alpha 29.1, colour 51.7 | drawn anew rather than traced: the game's arrows are a blur at 32 texels; their green and orange and their layout kept, the shape made clean |
| The two arrows in a ball (a nameplate icon, and the small icon sheet's) | ustatshd@96,32,112,48 | 71.5 | shape 88.5%, alpha 27.1, colour 41.2 | drawn anew rather than traced: the game's arrows are a blur at 32 texels; their green and orange and their layout kept, the shape made clean |
| The two arrows in a ball (a nameplate icon, and the small icon sheet's) | icons128@96,32,112,48 | 67.9 | shape 85.4%, alpha 30.1, colour 39.8 | drawn anew rather than traced: the game's arrows are a blur at 32 texels; their green and orange and their layout kept, the shape made clean |
| The M globe (a nameplate icon) | ustatshd@64,96,96,128 | 76.7 | shape 94.3%, alpha 27.6, colour 42.8 | a clear map where the game's globe is a blur; its blue and green kept |
| The M globe (a nameplate icon) | ustatshd@80,32,96,48 | 75.4 | shape 92.3%, alpha 27.1, colour 40.6 | a clear map where the game's globe is a blur; its blue and green kept |
| The wakaba mark (a nameplate icon: the trial player) | ustatshd@160,64,192,96 | 76.5 | shape 88.1%, alpha 30.9, colour 15.4 | the standard mark's proportions; its halves meet with no line between them, as the game's do |
| The wakaba mark (a nameplate icon: the trial player) | ustatshd@16,48,32,64 | 54.8 | shape 78.6%, alpha 52.1, colour 43.2 | the standard mark's proportions; its halves meet with no line between them, as the game's do |
| The wakaba mark (a nameplate icon: the trial player) | icons128@16,48,32,64 | 54.1 | shape 78.3%, alpha 50.8, colour 46.3 | the standard mark's proportions; its halves meet with no line between them, as the game's do |
| The red status ball (a nameplate icon) | ustatshd@0,96,32,128 | 84.1 | shape 96.7%, alpha 20.5, colour 30.0 | flat where the game's is a shiny ball, to match the Friend List's flat status set; made even and in the middle |
| The red status ball (a nameplate icon) | ustatshd@16,0,32,16 | 70.1 | shape 87.0%, alpha 18.9, colour 48.8 | flat where the game's is a shiny ball, to match the Friend List's flat status set; made even and in the middle |
| The red status ball (a nameplate icon) | icons128@16,0,32,16 | 69.6 | shape 87.5%, alpha 24.1, colour 47.4 | flat where the game's is a shiny ball, to match the Friend List's flat status set; made even and in the middle |
| The petal, snowflake and moon (nameplate icons: event team marks) | ustatshd@96,128,128,160 | 79.5 | shape 90.8%, alpha 34.0, colour 11.1 | the petal a real one's shape where the game's is lopsided; the snowflake's arms' branches kept just apart, where the game's run together |
| The petal, snowflake and moon (nameplate icons: event team marks) | ustatshd@128,128,160,160 | 60.1 | shape 80.2%, alpha 48.9, colour 31.7 | the petal a real one's shape where the game's is lopsided; the snowflake's arms' branches kept just apart, where the game's run together |
| The tan, silver and gold flags (nameplate icons) | ustatshd@192,128,224,160 | 77.6 | shape 88.4%, alpha 29.6, colour 13.4 | flags waving as cloth does (the silver's top and bottom one wave, both its ends straight; the gold's end furled under), where the game's are stiff |
| The tan, silver and gold flags (nameplate icons) | ustatshd@224,128,256,160 | 62.9 | shape 80.9%, alpha 54.1, colour 17.9 | flags waving as cloth does (the silver's top and bottom one wave, both its ends straight; the gold's end furled under), where the game's are stiff |
| The tan, silver and gold flags (nameplate icons) | ustatshd@0,160,32,192 | 75.4 | shape 88.1%, alpha 32.4, colour 18.6 | flags waving as cloth does (the silver's top and bottom one wave, both its ends straight; the gold's end furled under), where the game's are stiff |
| The map's player arrowhead (the point of the player's marker) | maparrow_player@0,40,22,64 | 37.3 | shape 71.8%, alpha 68.8, colour 69.3 | a picture of its own (the sheet's cell is a Wide Scan frame too; the DLL draws the point from this one where the game tints it red); cut as the menu cursor's head is (two faces either side of a ridge, a thin light line on it, glass edges, a thin border), turned to point down, its light the game's; opaque and the ball's red (the game's is a third opaque, paler than its ball): easier to see on the map |
| The Wide Scan tracking arrow's six frames (the map's arrowheads sheet) | maparrow@0,0,64,64 | 55.1 | shape 79.9%, alpha 56.3, colour 43.1 | all six (the bottom left one too, which the player's point was drawn in and showed dark in the animation): the menu cursor's head itself, frame by frame, turned to point down, in the game's arrow colours and opacity: it animates as the cursor does (the game's frames and the cursor's paired by where their bright band sits; the darkest, the band gone past) |
| The bazaar sack (a nameplate icon, large and small) | ustatshd@48,16,64,32 | 73.8 | shape 86.0%, alpha 35.9, colour 13.1 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The bazaar sack (a nameplate icon, large and small) | icons128@48,16,64,32 | 73.8 | shape 85.7%, alpha 34.0, colour 13.6 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The two hands (a nameplate icon, large and small) | ustatshd@32,64,64,96 | 84.7 | shape 88.3%, alpha 9.3, colour 5.3 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The two hands (a nameplate icon, large and small) | ustatshd@32,16,48,32 | 75.5 | shape 87.8%, alpha 29.6, colour 19.7 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The two hands (a nameplate icon, large and small) | icons128@32,16,48,32 | 76.2 | shape 86.9%, alpha 25.0, colour 17.5 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The green shield with a lion (a nameplate icon, large and small) | ustatshd@64,16,80,32 | 74.3 | shape 86.4%, alpha 32.3, colour 16.1 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The green shield with a lion (a nameplate icon, large and small) | icons128@64,16,80,32 | 76.1 | shape 87.3%, alpha 28.2, colour 16.3 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The blue shield with a dragon (a nameplate icon, large and small) | ustatshd@80,16,96,32 | 72.8 | shape 87.3%, alpha 30.0, colour 27.9 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The blue shield with a dragon (a nameplate icon, large and small) | icons128@80,16,96,32 | 74.1 | shape 87.6%, alpha 27.0, colour 27.0 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The sword and shield (a nameplate icon, large and small) | ustatshd@32,32,48,48 | 78.1 | shape 92.1%, alpha 36.3, colour 19.4 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The sword and shield (a nameplate icon, large and small) | icons128@32,32,48,48 | 82.5 | shape 93.9%, alpha 28.0, colour 17.5 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The sword (a nameplate icon, large and small) | ustatshd@112,0,128,16 | 64.1 | shape 82.5%, alpha 42.4, colour 31.1 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The sword (a nameplate icon, large and small) | icons128@112,0,128,16 | 63.9 | shape 82.3%, alpha 43.1, colour 30.5 | its small cells the large drawing made small, where the game's are a separate, rougher one |
| The rest of the icon sheets, as a whole (each icon on them is a piece of its own; left: the music note's copy on the nameplate sheet, the text-input sheet's plain shapes) | ustatshd | 83.4 | shape 94.5%, alpha 23.5, colour 20.7 |  |
| The rest of the icon sheets, as a whole (each icon on them is a piece of its own; left: the music note's copy on the nameplate sheet, the text-input sheet's plain shapes) | icons128 | 76.8 | shape 90.1%, alpha 28.3, colour 24.9 |  |
| The gold coin beside Current Gil | bars_track@32,16,48,32 | 51.4 | shape 78.2%, alpha 55.1, colour 52.1 | the Gil item's own icon in the sheet's small coin's place: more detail than the sheet's coin |

<!-- end of tier table -->

## The marbled glass ball (`ui\art\sphere.png`)

"Green Sphere 2 PNG" by clipartcotttage (https://www.deviantart.com/clipartcotttage/art/Green-Sphere-2-PNG-438615461), published on DeviantArt on 6 March 2014, licensed under the Creative Commons Attribution 3.0 License (https://creativecommons.org/licenses/by/3.0/). An 800x800 picture of a green marbled glass ball, lit from the upper left. Made by a person in 2014: not generated by AI.

Changes made to it (as CC BY asks): xihdui tints it each game ball's colour (its light and shade kept, its glint toward white), resizes it (ordinary Lanczos resampling), and adds a thin outline in the game ball's own outline colour. It, the metal ball below and Kenney's Input Prompts are the only pictures in the release made by someone other than xihdui's code or Square Enix.

"Metal ball" by sannas66 (https://sketchfab.com/3d-models/metal-ball-b7bb027030134d90b2279f1153d121db), a 3D model licensed under Creative Commons Attribution 4.0 (https://creativecommons.org/licenses/by/4.0/). Made by a person: not generated by AI. The model is in the repo (`ui\models\metal_ball.blend`, as downloaded), so the ball can be changed and rendered again: `ui\render_metal_ball.ps1` ([ui/models/README.md](https://github.com/xirefined/xihdui/blob/main/ui/models/README.md), in the repo only).

Changes made to it (as CC BY asks): rendered in Blender (`ui\blender_ball.py`: a white satin metal material, roughness 0.8, and lights of xihdui's own; the model's own textures and lighting not used) to `ui\art\metal_ball.png`; xihdui then maps that picture's shading through each game ball's own colours (the HP/MP/TP bars' end caps, the party MP bar's ends, the scroll bar's ball and its thumb's ends), resizes it and keeps its glints toward white. What the model gives is its shape; the material and the lights are xihdui's own, so these pieces are tier A on the strength of a fairly plain human-made model.

## The item badges' balls (`ui\art\badge_ball.png`, `ui\art\badges\`)

Rendered by xihdui's own scripts (`ui\blender_ball.py`, `ui\render_badges.ps1`) from Blender's built-in UV sphere: no one's model or picture, so nothing to credit, and tier B (made by code). The coat, the lights and the marbling are the script's; the letters printed on them are drawn again from the game's own badge letters, so their shapes are Square Enix's. MIT, as xihdui's code.

## The nations' crests

xihdui carries its own crests for five nations (`ui\art\crests`): Bastok's and Windurst's drawn in code after the game manual (`ui\crest_bastok.py`, `ui\crest_windurst.py`; MIT, the designs Square Enix's), Jeuno's and San d'Oria's from the printed PS2 game manual, Aht Urhgan's from a scan of a print (both Square Enix's). Adoulin and the Shadow Lord keep the game's own.

The player can use fuzzyren's "FFXI - Vana'diel nations/factions flag & emblems HD" (https://vgen.co/fuzzyren, pay what you want) in their place, for all seven: get it from the artist, on the artist's terms, and put it in the addon's `flags` folder ([docs/flags.md](docs/flags.md)). None of it ships or is committed; credit fuzzyren wherever you show those pictures. `ui\crests.py` finds each nation's picture, fits it to the crest's square and scales it down.
