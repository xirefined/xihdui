# Assets

Every game graphic hdui replaces or draws itself, and how its HD version is made. Nothing here is AI-generated art:
each is drawn by a script from shapes, gradients and fonts, fitted to the game's own pixels, or is the game's own
picture enlarged. hdui ships none of the game's files: the build reads them from your own install (`fonts\out\ref`,
taken from a capture of your game) and writes the HD versions next to them (`fonts\out\ui`), and none of those are
committed. The fonts are yours too (installed on your PC); none is distributed.

How to read the "made" column:
- **drawn**: drawn again from shapes (polygons, lines, discs, gradients) by the script named; fitted to the game's
  pixels (positions measured from the game's texture, colours sampled from it)
- **font**: rendered from the named font, at the game's size and place
- **enlarged**: the game's own picture, enlarged smoothly (and, where said, sharpened); nothing drawn
- **exact**: the game's own pixels repeated at a higher resolution (no change)
- **provided**: from an image the project's author supplied, or a free (CC0) set named in the row

`tools\assetcheck.py` scores each HD asset against the game's, at the game's size.

## Text (glyph atlas, `fonts\make_glyph_atlas.py`)

| What | Made | How |
|---|---|---|
| Names over characters, party names | font | Helvetica Condensed Oblique, fitted to the game's cells |
| Damage numbers | font | Helvetica Condensed Bold Oblique |
| Menu labels and buttons (the small font) | font | Nimbus Sans L Bold Italic (URW), at the game's cap height |
| Window titles ("Help", "Network", ...), and their extra digits and punctuation | font | Rockwell Bold Italic |
| Character list information (World, Race, Job, the name) | font | MistralMN (the game's own lettering's font); its sheet (with the race names and the signs) only enlarged for the rest |
| Title screen button letters ("Select Character", "Accept") | font | Nimbus Sans L Bold (URW), upright; the game's letter sheet (the one with the kana) is only enlarged for the rest |
| The ellipsis after a shortened name | font | three periods of the names' font, a little smaller, spaced |
| The fraction slash (33/50) | drawn | a stroke as thick as the names' digits' stems, in `make_glyph_atlas.py` |

## Window title sheet (menu2fon)

| What | Made | How |
|---|---|---|
| Title letters (when hdui does not draw them itself) | font | Rockwell Bold Italic, `ui\titles.py` |
| Job and race abbreviations, their digits, slash, brackets ("[BRD99/DNC55]Mit") | font | Rockwell Bold, `ui\menu2fon_extras.py` |
| Rank letters (J E F G D ?) and the italic digits | font | Nimbus Sans L Bold, Regular and Bold Italic, `ui\menu2fon_extras.py` |
| Male and female signs | font | Segoe UI Symbol, `ui\menu2fon_extras.py` |
| The four "Downloading data" dots | drawn | discs at the game's centres, sizes, shade and opacity, `ui\menu2fon_extras.py` |
| The PlayOnline logo | provided | a larger copy of the logo, its trademark sign left out, white with the game's dark edge |
| Everything else on the sheet | enlarged | |
| GEO and RUN (on a second sheet), with the Japanese option labels around them | font / enlarged | Rockwell Bold for GEO and RUN; the rest enlarged |

## Windows (window type 1, `ui\window1.py`)

| What | Made | How |
|---|---|---|
| Background stripes (both formats) | exact | the game's stripes at 4x |
| Silver trim along the top, through the titles, along the bottom | drawn | a bright core as wide as the game's bright row, a soft glow over its dim rows |
| Corner pieces | drawn | as the trim; a second copy without the upright edges for the corners the game fades |
| Side pieces (the faint line down the sides) | drawn | left transparent |

## Menus and HUD (`ui\hud.py`, `ui\cursor.py`, `ui\buttons.py`, `ui\compass.py`)

| What | Made | How |
|---|---|---|
| Menu buttons (pills) | drawn | the game's shading rebuilt as smooth profiles, `ui\buttons.py` |
| Title screen buttons (one pill, drawn in three pieces) | drawn | the menu buttons' lighting and colours at the title pill's size, `ui\buttons.py --title` |
| Security token (the title screen's "Secured") | provided | the token's product pictures, supplied by the user and not shipped (`fonts\outef`): the front view, its LCD empty, cut out, key ring left off, a label's arrow covered from the second picture, fitted to the game's box, `ui\securetoken.py` |
| Small icon sheet (nation crests, GM sign, mentor leaf, the title music note) | enlarged / font | the sheet enlarged; the music note from Segoe UI Symbol's eighth note, leaning as the game's, in its grey, `ui\icons128.py` |
| Menu cursor (six frames) | drawn | its head and tail as polygons; each facet filled with the colour gradient that best fits the game's pixels on it; glass: a rim inside the edge, soft folds, a glint |
| Submenu triangles (and the red ones beside "Locked") | drawn | triangles with the game's fill, darker toward the back in a smooth gradient, a dark edge |
| Red flags beside the target window | drawn | triangles, the shaded one a cone with a crease; glass |
| Network arrows (glass style) | drawn | one piece, drawn by hdui in place of the game's head and shaft: one outline (a rod blended into the head), lit with a smooth top-to-bottom gradient as the menu buttons are, see-through, a rim and a glint; a small glint sprite runs along it in step with the game's animation. The game's own pieces on the sheet are only enlarged |
| Network arrows (cursor style) | drawn | the menu cursor's glass frames (above) in greys, tinted by the game's green |
| HP/MP/TP bar fill | drawn | a cylinder lit as the caps' balls are (from the upper left), in the texture's hue; drawn as tall as the caps |
| Bar end caps (gold) | drawn | a shaded ball lit from the upper left, its colours a ramp from the game's cap, soft edged |
| Party MP bar, scroll bars' thumb and balls | drawn | the same ball and lit cylinder, small (the scroll bar's turned on end) |
| Scroll bar track (and the thumb drawn from it) | drawn | a cylinder lit from the front, centred on the track |
| Red underline (Config: the chosen setting) | drawn | a smooth red line with a soft glow, the game's red, fading at its ends |
| Target window's red corner | drawn | a glowing line, its colour along each arm the game's |
| Compass ring | enlarged | the game's picture, its noise smoothed, its detail sharpened |
| Compass dot | drawn | a shaded ball, its colours a ramp from the game's dot |
| Compass letters (N E S W) | font | Monotype Corsiva, `ui\compass.py` |
| Controller buttons in menu hints ("+ : Sort") | provided | Kenney's Input Prompts (CC0, www.kenney.nl): the Xbox A/B/X/Y (also used for Nintendo's letters) and PlayStation face buttons and the Numpad + keycap (filled; the tall key made square, its plain middle cut), in `ui\prompts` with their licence; drawn as glyphs of the menu font (its colour and outline), `fonts\make_glyph_atlas.py` |
| The rest of each HUD sheet (orbs, "Prev"/"Next", the gil coin, the kana sheet, ...) | enlarged | |
