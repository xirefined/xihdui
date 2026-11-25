# Changelog

## 0.16.38 (2026-11-25)

- The green and red "!" icons beside names drawn again: a clear glass ball, the "!" a lit solid in its middle.

## 0.16.37 (2026-11-25)

- docs/features.md: everything xihdui does, by where you see it.
- For contributors: `python tools/dev.py setup`, `check` and `install`: from a clone to a checked change in your own game. A clone's build
  takes what the installed xihdui saved from the game's memory (its chat font and window pieces were missing).

## 0.16.36 (2026-11-25)

- For contributors: 33 of the screens the project checks itself on, shared without the game art, chat or names (`tools\sharecap.py fill`
  takes the art from your game), to compare two builds on.

## 0.16.35 (2026-11-25)

- A greyed-out OK (or another square button's label) was blurred, taken for a label's shadow: sharp.

## 0.16.34 (2026-11-25)

- Damage numbers are over the names whenever they meet; a hit's flash or a death let the names cover them before.

## 0.16.33 (2026-11-25)

- A square button's label (OK, Cancel, Take, Drop...) fits inside its button, all of them at one size: "Cancel" ran out of its own.
- The green "!" and the red "-" on those buttons in HD, their shapes the game's.
- The orange outline round a chosen square button (OK, Cancel...) is centred on it.

## 0.16.32 (2026-11-25)

- Damage numbers: digits drawn by xihdui could be grey or olive beside bright ones ("37" with a dim 7): they keep the game's own
  colour now. The 1, 3, 4, 6, 8 and 9 take the damage numbers' size and spacing settings, as the other digits did.

## 0.16.31 (2026-11-25)

- The Network window's arrows drawn again: a lit cone and rod, opaque and in the game's own tones, with a faint dark outline. The game's dark rings now move along the rod, smoothly, and the light of the heads moves with them in place of the game's flicker.

## 0.16.30 (2026-11-25)

- Damage numbers are in TeX Gyre Heros Cn Bold Italic, which comes with xihdui: closer to the game's than Helvetica Condensed Bold Oblique.
- The title screen's buttons and the software keyboard are in Segoe UI Semibold (it comes with Windows), and the character list's and
  creator's script in Mistral (with Microsoft Office): closer to the game's than Nimbus Sans L Bold and MistralMN, and easier to have.

## 0.16.29 (2026-11-25)

- The slash in a count drawn as a fraction (the bag's 6/30) stands evenly between its two numbers, whatever they are.
- The triangle after "Storage Options": its outline as wide as the words' (its left edge was wider).

## 0.16.28 (2026-11-25)

- The Help window's line could stay too far left, its first letters cut off ("elect an item."), after a long line had scrolled.
- The bag's count in the Help window ("6/30") ran over its window's edge: inside it, at its right.

## 0.16.27 (2026-11-25)

- The user agreement's Accept and Decline buttons had a bright line at each end (since 0.16.20).

## 0.16.26 (2026-11-24)

- A list's selected item: its box is lit as the row is, under the item's icon and count.
- An item's use line ("<1/1 0:00/[10:00, 0:08]>") ends at its window's right in any chat spacing, and is the game's blue (it came out
  paler).

## 0.16.25 (2026-11-24)

- The coin beside "Current Gil" is the Gil item's icon (the one in the delivery box), read from your own game.

## 0.16.24 (2026-11-24)

- Without Microsoft's fonts, the window titles are in TeX Gyre Bonum Bold and the job and race abbreviations in TeX Gyre Cursor Bold, which
  come with xihdui: nearly as close to the game's letters as the fonts it is made with (Arvo, which came before, was not).
- Rockwell is no longer used anywhere: without Georgia Bold Italic the GM sign stays the game's.

## 0.16.23 (2026-11-24)

- The equipment screen's "Storage Options": the words and their triangle stay together, centred, at any label spacing; the triangle
  has the words' fill and outline; they and their bar are level with the box beside them, and the bar ends at the window's edge
  (the game's was a pixel low and ran out of the window, over a scroll bar).
- A list's selected row is lit as far as the window goes, or its scroll bar (the game always stops short), and no longer over
  the item's icon. The orange outline is round the item's box (the game's is two pixels to its right).
- An item's count in a list is centred on its box (it stood out of its right edge).

## 0.16.22 (2026-11-24)

- Window titles are in Bookman Old Style Bold, slanted, and the job and race abbreviations in Courier New Bold: far closer to the
  game's letters than Rockwell (0.97 and 0.93 alike, were 0.91 and 0.69). The letters of the title sheet are one size, its [ and ] a
  pair, and its ä ê ü ß drawn again (they were the game's, enlarged). Its slanted
  digits are bold sans, as the game's, as heavy as the words beside them.
- For contributors: the build's step cache no longer reuses a step that changes a file in place when that file is another.
- The red triangles beside "Locked" are a picture of their own, with a hairline outline and smooth edges (they were zigzag,
  with a dark red back). The menus' triangles are as they were.
- Window titles and the chat tabs' words sit where the game's do (a quarter of a texel lower).

## 0.16.21 (2026-11-24)

- Spell and trust icons had light specks along their edges (spots of the scene showing through): gone.

## 0.16.20 (2026-11-24)

- The UI scale you set is remembered for each screen size (`uiscale.cfg`), so whatever switches screens can bring it back.

## 0.16.19 (2026-11-24)

- The title screen's pictures have their own proportions: the game lays that screen out for 4:3 and stretches it across a wide
  one. The logo, the copyright line, the expansions' banners and the small icons are no longer stretched, and the buttons' ends are
  round; on a 4:3 screen nothing changes.

## 0.16.18 (2026-11-24)

- The title screens' bottom line is known at any UI scale: on very small and very large menus (at 4K a scale under 2.2, at 1440p
  under 1.5 or over 3.4) it was not centred by the chat spacing in use, and a long one did not scroll smoothly.

## 0.16.17 (2026-11-24)

- The character creator's Change View hint keeps its place in the bottom right corner at any UI scale (it was placed for one).
- A chat tab's number no longer jumps for a frame when its tab appears or its word changes.
- The UI scale's lowest is no lower than the game's menus can be drawn (on screens over 4300 wide), and dragging it at a low scale
  keeps less in memory.

## 0.16.16 (2026-11-24)

- `/xh build` can't hold up the game: it was started by a command the game waits for, and the game froze when that one hung.
  A build whose window is closed early is noticed, and can be started again.
- On load, xihdui says when the game's pictures have been saved since the last build (`/xh build` adds them): it was said once,
  as they were saved, often while logging in.

## 0.16.15 (2026-11-24)

- The Change View hint is not shown for the keyboard on the character creator's name screen, where the game does not change the
  view. (Its keys, and the menus' +, are the numeric keypad's: xikeys, a new addon of the suite, makes the top row's count.)

## 0.16.14 (2026-11-24)

- For contributors: a build reuses every step whose inputs haven't changed, whichever copy did it (tools\stepcache.py); the free
  fonts are built and gated for a release only (`build_all.ps1 -Free`).

## 0.16.13 (2026-11-24)

- For contributors: `tools\suite.py` keeps the files the five addons share the same.

## 0.16.12 (2026-11-24)

- Two copies of xihdui loaded at once (a trial and the real one): the message names the one that was switched off and says
  what to type (it always spoke of the old hdui addon).
- For contributors: `tools\release.py` makes a release from main to a zip ready to publish, with its notes, and stops on a
  private e-mail or name.

## 0.16.11 (2026-11-24)

- The new adventurer's question mark over names is drawn in HD: Times New Roman's (the letter the game's is made from),
  lit as a computer rendering of its time; a flat version is kept beside it (ui\question_mark.py; docs/CG_ICONS.md).
- Icons beside names are HD in the world too, the GM sign among them (they were only in menus).
- Menu, chat and party text is sharp at any UI scale: at one like 2.3 the menus were drawn at twice their size and enlarged to
  the screen; they are drawn larger than the screen and reduced now (at most scales under 4K they were soft).
- The compass's N (ximap's too): its tail was cut at the left, and its round ends were flat.
- The chat window's tabs are HD, with a soft even edge; their words follow the label spacing (they kept the game's width
  whatever it was), without the titles' outline, which was a haze round them.
- The new adventurer's question mark is the same picture everywhere the game uses it (the small icon sheets too).
- The italic digits after a window title's word ("Window 1") are in the title's own font (they were in the menus', another slant).

## 0.16.10 (2026-11-24)

- Menus on screens under 4K: drawn on the canvas 4K has (4x) where the menus' layout fits it, so letters and edges are
  cleaner. "Locked" had specks round it at 1080p, and its triangles a ragged outline at 1440p. Nothing changes at 4K.
- The character creator's Change View hint without MistralMN: its words from the game's own letters, enlarged (it was not
  shown at all).
- The replay gate replays every case as other players have it too: with only the free fonts xihdui carries, and on 1440p
  and 1080p screens (`replay_cap.exe screen=<width>`); the text read must be the same in all of them. `--accept-new`
  records only what has no image yet.
- For contributors: AGENTS.md, a guide to everything for their AI assistants (CLAUDE.md reads it too).

## 0.16.9 (2026-11-24)

- For contributors: each change in a copy of its own (`tools\work.py new`), its changelog lines in a file of its own
  (`changes\`), and one way onto main (`tools\work.py land`): it merges main's newest, runs every check and the replay
  gate, sets the version, and writes the changelog and ASSETS.md's tables.
- The replay gate removes its pictures once it has passed (about 6 GB after a full run).

## 0.16.8 (2026-11-24)

- Loaded after ximap (0.27.0 on), xihdui goes in under it in the game's graphics hooks: ximap sees the game's own letters
  first (the time and place under the compass) whatever the load order, and after any number of reloads
  (`xi_chain_first`, hdui.c).

## 0.16.7 (2026-11-24)

- For contributors: `try.cmd <piece>` makes one piece again, scores it and shows it beside the game's in seconds, or tries
  your own picture in its place (`--with mine.png`). A picture a person drew goes in `ui\art\pieces`.
- `tools\regress.py --captures`: your own captures compared between two builds (the project's captures hold game content
  and can't be shared).
- CONTRIBUTING.md, issue forms for art and ideas, automatic checks on GitHub, and a list of what to redo next (ASSETS.md).
- The research notes the code cites are in `research\`.

## 0.16.6 (2026-11-24)

- `/xh report` lists the addons loaded (it said "?"), and a Windows name or a folder with a space in it is taken out
  whole (the part after the space was left).
- The resolution changed (or alt-tab) right after the UI scale: the game's device could refuse to come back.
- The "Next start" slider has the same range as the live one; a boot file without an [ffxi.registry] section gets one.

## 0.16.5 (2026-11-24)

- General, Ashita windows: it said imguiscale was not loaded when it was. `/xh status` says which.
- The UI scale slider goes from 1.05 to 5 (menus of 640x360 at the least: 4 on a 2560x1440 screen, 5 on 4K);
  a scale typed outside it is saved as its nearest end.


## 0.16.0 (2026-11-24)

- The UI scale changes as the game runs: drag the slider on the General page and the menus follow, HD and all; let go
  and it is saved in your Ashita boot file, as before (and in the settings Ashita keeps in memory). `/xh uiscale <n>`
  the same; Undo goes back to the scale the game started with. The menus, the chat log (its width and wrapping), the
  Help line, the party list and the windows open at the time all take the new size; menus opened after it lay
  themselves out. (A new menu canvas made with the game's own functions, its layout rectangle set, the open windows put
  back by their anchors: dll\uiscale.c, TECHNICAL.md. Found by the game's code; where an update changes that code, the
  slider saves for the next start, as it did.)
- The Network window's numbers and arrows at a menu width under 800 (a UI scale over 4.8 on a 4K screen): they were
  looked for by a share of the width, where the window is always 128 from the right.
- HD at every UI scale: the menus were the game's own at any scale under 2.5 (1.8 on a 2560x1440 screen: nothing HD).
- The UI scale is saved in the boot file the game started with, as Ashita's log for this start names it: with several
  alike (the same sizes and script) it could go to another one.
- Names: the icons beside them follow Name size (they kept the game's own size), and Icon size sets them apart.
- General, Ashita windows: the imguiscale addon's size from here, when it is loaded (its slider, set when let go).
- The title screen's logo in HD, from Square Enix's own larger picture (ui\art\logo.png, as it is).
- A crash when the menus' canvas is freed between being drawn and the end of its frame (never by the game itself;
  0.14.35 and before): the targets a frame draws are held until it ends.

## 0.15.0 (2026-11-24)

- Free fonts come with xihdui (Arvo, Noto Sans JP and Symbols 2, TeX Gyre Heros and Chorus, unchanged, their licences
  beside them): a new player needs none. The fonts it was made with are still used when they are on the PC.
- `build.cmd` shows first what each part gets, what it was made with and where that comes from, and which parts have no
  free font (the character list's information, MistralMN; the GM sign, Georgia Bold Italic). Enter builds with that;
  `c` chooses part by part. A later build says when a made-with font has turned up.
- The compass letters, "Prev" and "Next" without Monotype Corsiva: TeX Gyre Chorus (94.3) in place of Z003 (93.4).

## 0.14.38 (2026-11-24)

- The Target window's side wedges have their own picture, made for their shape (the game stretches a small flag four
  times taller): a clean outline from the frame's corners to a slightly round tip, the flag's shading without its dark
  edge texels, and at the frame the frame's own colour. They are where the game draws them, beside the frame: since
  0.14.6 they were a pixel in, over it.
- The Target window's red frame (and Wide Scan's crosshair, the same picture) as wide and as strong as the game's: it
  was thinner and 85% of it.

## 0.14.37 (2026-11-23)

- The software keyboard, the macro book's and the macro palette's letters in HD without MistralMN (the character
  list's font, which few have): their glyph set was left out along with that font's, and the game's letters showed,
  blocky. Found by a build with only the free fonts; the release test checks for it.

## 0.14.36 (2026-11-23)

- Asset records completed: the metal ball (sannas66, CC BY 4.0) credited in every piece it is in (the bar caps and
  the scroll bar's ball, now tier A; the party MP bar's and the scroll thumb's ends), and the green sphere
  (clipartcotttage, CC BY 3.0) in the conquest map's balls; the item badges' balls (Blender's own sphere) recorded
  and rated B, not A; the nameplate icons that are only enlarged rated C; the nations' crests (from the player's own
  copy of fuzzyren's flags), the software keyboard and Georgia Bold Italic (the GM sign) recorded; the Alt badge sheet
  and the crests checked against the game's (94.2; 85.3-97.1).
- ASSETS.md: every piece shipped in the release listed with its licence; a "how it is made" row for each newer
  piece; a piece with no score says how it is judged; tier A renamed "from a human-made source"; "hdui" now xihdui.
- tools\assetaudit.py: a release (tools\release.sh) and `build.py --check` stop when a picture in the repo, a texture
  replaced or a font is not recorded, or ASSETS.md's tables are out of step with the registry.
- `build.cmd` finds the game where PlayOnline says it is, and beside the addon in HorizonXI's layout; a folder it had
  to ask for is remembered.
- Building the HD files (`build.cmd`, `/xh build`) runs below normal priority and leaves two CPU threads free: it took
  every thread twice over for the letter fits and could hold the game up for seconds.
- The bundled Python, numpy and Pillow are checked against their sha256 when a release is made. What the docs said of
  the bundle, of the free fonts and of Wine corrected to what was tested.

## 0.14.35 (2026-11-23)

- The bars' end caps, the party MP bar's ends and the scroll bars' ball and thumb ends in the game's own colours, green
  and brown, with a thinner dark rim: they were green all over, and since the metal caps the bars' right ends were
  darker than the game's. The bullets beside list entries, drawn from the caps' ball, too.
- The menu canvas made again by the game (without a Reset): now and then another target was taken for it for a few
  frames (0.14.33's history of the targets drawn kept a freed one's address, which a new texture can get).

## 0.14.34 (2026-11-12)

- The bars' glass tube is the game's everywhere: the HP/MP/TP bars' track (the Target window's, the party list's,
  the menus'), the party's MP bar, a selected slider's highlight, the scroll bars' track and thumb, and the
  character list's bars (drawn from the same picture at twice its height, where the HD tube's walls showed as bands
  across them). Each row is the game's, in its colour, the same all along the bar: the game's picture has colour
  blotches in it, which at 4K showed as a red or blue haze and wavy edges. The fills and the caps stay HD. The
  `barstyle` setting (glass or clean) is gone: there is one look.

## 0.14.33 (2026-11-01)

- The menus in HD again after `/addon reload xihdui`: the menu canvas could be lost for good, the menus stretched
  (`/xh status`: "The menu canvas has not been seen yet", the UI scale read from another target, 1920x1080). The
  canvas is the target the game draws over the whole screen last; loaded into a running game, xihdui took the first
  frame's last for it, which could be another target drawn over the screen only now and then, and the canvas was
  only taken back if it came last three frames running, which with the other one now and then it never did. The
  canvas is now the last drawn of the targets drawn over the screen in each of the last three frames.
- "Downloading data…" (zoning) in Square Enix's spacing: the ellipsis no longer runs into the big circle after
  it. Its gap closed, the line was moved right by the gap, though in that spacing the letters already fill the
  game's width; the line is now centred between the circles.
- Names with a hyphen, period, comma or apostrophe ("Yurugu-Homurugu", "Fomor's Bats") in Square Enix's spacing
  (`spacing sqex`): every letter in the game's place. The punctuation took the font's width and room either side,
  wider than the game's cell for it, so the name came out wider than the game's and, centred, its letters before
  the hyphen sat left of their places and those after it right ("Y u r u g u -Homurugu"); it now takes the game's
  cell, and a hyphen sits in the middle of the room between its letters, as the game's long dash fills it.
- The title screens' bottom line ("Select a character to log on with.") in the font's spacing (`chatspacing` a
  number): its first letter was placed by the line as it was the frame before ("S elect a character..." where the
  line had just changed, and in every replay). The line is made before its first letter is placed.
- The Help line follows the chat spacing (`chatspacing`) when xihdui draws it whole (the revamped scroll): it kept
  Square Enix's spacing, laid out once when the line first showed and not again until another line came (a spacing
  changed while it was up was not seen), and laid out with the spacing in use there and then, which was sometimes
  Square Enix's (on the K.O. screen with the font's spacing chosen). It is laid out again whenever the spacing
  changes. Square Enix's spacing is drawn as before.
- `replay_cap.exe clock=<ms>`: each frame that many milliseconds after the last (the Help line's scroll at the game's
  frame rate in a replay, for a video).

## 0.14.32 (2026-11-01)

- The hyphen in names over characters ("Young Opo-opo") is the names' font's: the game draws it from the small font's
  sheet, as it does the period, comma and apostrophe, and it was not recognised (found by a capture's text.txt).

## 0.14.31 (2026-10-31)

- The distance in the Target window: under a three-line name (a door's: "Door: Cornelia's Room"), whose third line the
  game draws where a monster's HP bar is. It went between the second and third lines; that line now goes up a row
  with the rest of the name.
- `/xh capture` records the game's own window pieces, not the ones xihdui moved (a capture with the Target window grown
  replayed without the bug).

## 0.14.30 (2026-10-30)

- `/xh report`: what a bug report needs, copied to the clipboard and saved to report.txt: the versions (xihdui,
  Ashita, the game's build, Windows or Wine), the CPU, which Direct3D 8 the game runs on, the suite's DLLs loaded,
  `/xh status`, the settings and the fonts the HD files were built with, xihdui's last warnings and Ashita's last
  logged errors. No paths and no names: they are taken out (xireport.lua, the same in every addon of the suite).
- `/xh capture` says the capture's size once it is written, how to share it (a zip, or a link over GitHub's 25 MB),
  and that it holds everything on screen, chat and names too.
- GitHub issues open on a form asking for the report, what happened, what was expected and how to make it happen.
- The software keyboard: its symbols (the guillemets, Enter's arrow, the accents) are its own sheet's, enlarged;
  they were other symbols from the title screen's label sheet.
- Config's keyboard size tooltip: the minus, [ and ] keys drawn in HD (they were garbled).
- The equipment menu: its slot tiles redrawn (a clean bevel, also the selected slot's orange fill), and their faint
  labels ("Head", "Neck") drawn sharp (they were taken for a button label's shadow and blurred).
- Wide Scan's crosshair: in HD down to the ends of its arms.
- The conquest map's region balls: a shaded ball in their own grey (and the tan one beside it on its sheet).
- The blue map dot (party members on the game's map and in ximap): the red player ball's ball, in the light cyan of
  a party member's name.
- Window animation speed keeps two decimals (1.25 was taken as 1.3); letter shape also takes on and off.
- Full macro names stay inside their buttons with the font's own label spacing (they spilled into the next one).
- The equipment menu's selection box sits evenly round its slot.
- The GM sign drawn again: the game's red triangle, "GM" in Georgia Bold Italic with a see-through outline, nothing
  cut at its edges; on nameplates and in the icon sheet. The nameplate icons enlarged smoothly. Its font is a choice
  of the build's (asked once): Georgia Bold Italic, else Rockwell Bold Italic; with neither on the PC the sign stays
  the game's, and the build and xihdui (on load) say so.
- The software keyboard's punctuation, brackets, guillemets, c-cedilla, oe and sharp s in HD; its accented keys the
  font's own accented letters; its arrows sharper. Every key's letter on the middle of its key (the game's sit left
  or right of it, each where its cell puts it).
- Wide Scan's crosshair (and the Target window's red corner, the same texture) fades smoothly along its arms (the
  game's colour steps every four texels), as thick as the game's, without the dark band beside it.
- "Downloading data"'s blinking marks at the game's own pace (they ran twice as fast at 120 frames a second).

## 0.14.29 (2026-10-30)

- The Job Mastery stars over names can be hidden (Names tab, or `/xh stars off`). They stay shown by default, as in
  the game.

## 0.14.28 (2026-10-30)

- Says in the chat when a newer xihdui is out on GitHub (`/xh update [on | off | now]`): checked at most once a
  day, before you are in game or behind a zone's loading screen (the secure connection takes about 0.2 s to set up),
  with GitHub's certificate checked against Windows' trusted roots. It only reads the version number. The same
  check (xiupdate.lua) is in every addon of the suite.

## 0.14.27 (2026-10-30)

- Metal end caps: the HP/MP/TP bars' caps, the party MP bar's ends, and the scroll bars' knob and thumb ends are
  drawn from a rendered metal ball (sannas66's "Metal ball", CC BY 4.0: ASSETS.md), lit from the left so the light
  stays on a bar's left end, in the game's own colours, with the game ball's dark rim. Closer to the game's: the caps
  69.0 (were 64.6), the MP bar 85.2 (82.2), the scroll knob 89.2 (85.1), its thumb 87.3 (84.3).
- The replay gate covers a scroll bar (scroll_list) and a fight (combat_locked).
- The first build is about 96 s from a clean folder (was about 10 minutes): the letter fits on all cores, an exact
  fast distance transform, numpy max/min filters (fonts\fastimg.py); every output byte for byte as before.

## 0.14.26 (2026-10-30)

- A UI scale slider on the General page (and `/xh uiscale <n>`): saved in the Ashita boot file the game started
  with (its menu resolution, `0037` and `0038`, only those two lines changed, a copy of the file kept as
  `<file>.xihdui-bak`), for the next start. The game cannot change it while it runs.

## 0.14.25 (2026-10-30)

- The item badges' letters: their lower half a deep shade of the badge's own colour, on every badge (the game's own
  colours there, Rare's green on its yellow ball, clashed). The top stays dark, as the game's.

## 0.14.24 (2026-10-30)

- The item badges' words in the game's own badge font: its three-pixel-wide letters (read from the game's sheets;
  the R and e it cuts off at the ball's edge drawn whole), dark in their top four rows and the badge's own colour
  below, as the game's are; a little bigger than before.

## 0.14.23 (2026-10-29)

- The item badges' words easier to read in game: solid dark letters (the game's darkest letter colour, no outline),
  a touch bigger, and "Rare" as big as the others (a narrower R).
- The nations' crests: fuzzyren's Jeuno and Adoulin flags were passed over for their bare emblems (their corners are
  soft or rounded); the framed flag is picked by how much of its frame it fills.

## 0.14.22 (2026-10-29)

- The item badges in HD: Aug, Rare, Ex and Tmp, and the other sheet's Alt, Rare, Ex and Tmp. Each is a rendered ball
  (Blender's own sphere, `ui\render_badges.ps1`) with the game's badge letters, drawn again pixel by pixel, printed on
  it under a soft clear coat; coloured from your game's own badge at build time (its light where the game's is), its
  dark rim round it. No font needed. Gate cases item_badges and item_badges_alt.
- The UI scale is shown on the General page and in `/xh status`, with where it is set.
- A DLL that will not load says whether it is missing or blocked, and what to do.
- The first build is about 2 minutes shorter: the names' and damage numbers' fits run together.

## 0.14.21 (2026-10-29)

- The crash recorder keeps its list of the last events in a long session: past 2^31 events (646,000 frames on the
  test server) its count went negative and the report listed none.
- The release zip holds every page in `docs\`, and packing stops if a page links a file the zip leaves out (it had
  left out `docs\ASSET_RULES.md`, which ASSETS.md links).

## 0.14.20 (2026-10-29)

- "Downloading data...": the ellipsis meets its word instead of reading as "data ...", and the line stays evenly
  between the loading circles.

## 0.14.19 (2026-10-29)

- Two hot spots cut: the crash recorder's event note and the canvas's whole-pixel test. 1-2% less time in device
  calls a frame (the Status screen 1.722 to 1.686 ms median on DXVK).

## 0.14.18 (2026-10-29)

- A button's label never runs past the end of its button ("MasterLevels" in the Status menu did, with "Split
  run-together words" off). The DLL's word-split default is off, as the setting's is.

## 0.14.17 (2026-10-29)

- The character creator's "Change View" hint, as on PS2: the right stick pressed on a controller, Numpad 5 on the
  keyboard, following the hint settings. "Press the + Key to" reads "Press <key> key to" or "Press <button> button
  to". Setting: Button hints > Character creator > Change View hint.

## 0.14.16 (2026-10-29)

- The character creator in HD: its stat names and colon, "Press <key> to" with the key as a menu hint's, and the
  slanted line from the name's box drawn again.

## 0.14.15 (2026-10-29)

- The game's code is found by its bytes in FFXiMain.dll's executable sections, used only when found exactly once
  (`ffx_find`, as xiperf's `xi_find`): a game update that only moves the Window Effect's code no longer switches it
  off, and code found twice is never patched (the old search took the first match anywhere in the image). The font
  dump finds the game's font table through its getter instead of at 2026-10-05's address.
- `dll\test_code.exe`: on the unpacked 2026-10-05 image, at both load addresses, the Window Effect in and out
  exactly, again with the code moved 0x35 bytes, and refused (nothing written) on a changed byte or a pattern there
  twice. `tools\wrappers.ps1` runs it beside the other tests on all five Direct3D 8s when given the image.

## 0.14.14 (2026-10-29)

- `hdui_distance_on()`: 1 while xihdui shows xirange's distance at all (installed, on, its Target window row or the
  Network window's Distance on), whether or not a window that shows it is on screen. xirange 0.2.3 asks it, and while
  it says 1 draws none of its own number: with a target but no Target window up, xirange had stood in. Tested.

## 0.14.13 (2026-10-29)

- "Replace with distance" holds with no target: the window stays titled "Distance" and empty while xirange runs (it
  went back to "Network" and its numbers). Only with xirange not running is it the Network window again.
- With "Fade with the window" off, the distance shows once the window has faded out, where the game draws its
  numbers then (it was placed by the window's box, which is gone a moment after the window).
- The regression gate: a region with no approved image is never approved by itself (an older build run first had
  set the standard, its bug included): the build stops until it is looked at and approved. A replay that hangs
  fails its case after 120 s. New cases: the Network window faded out, with "Fade with the window" on and off, and
  with no target (0.14.12 fails them).

## 0.14.12 (2026-10-29)

- "Replace with distance": the distance comes and goes with the Network window, as its numbers do: drawn in their
  place every frame (the game draws them every frame, the window shown or not), faded with the window when "Fade with
  the window" is on, and always shown when it is off. xirange no longer draws its own while the window is hidden
  (0.14.10 told it the distance was not shown once the window faded).
- The replay regression gate (`tools\regress.py`, `tools\regress_cases.json`): the build replays a set of captures
  (one for each screen that broke this week: Port Bastok's effect, the Target window with the spell box, a two-line
  name, the title row's icon, the triangles beside Locked, the Network window's distance, the command menu, the
  title screen) through the new DLL, with the default settings and the player's own, and compares each region with
  the image approved for it. A changed region stops the build before anything is installed; `--accept` records new
  images once they are approved. Run against this week's builds it stops each one at its bug. The captures and images
  are game content: in `fonts\out\regress`, never committed.

## 0.14.11 (2026-10-29)

- The old hdui addon loaded beside xihdui (`/addon load hdui`) no longer switches xihdui off: an older copy turns
  every other copy off as it installs, and xihdui then did nothing but the old one's names (no HD menus, no distance,
  no Network window options). Asked off by an older copy, xihdui stays on and switches that one off, and says in the
  chat log to unload it. Tested (`test.exe`: an older copy loaded after).
- The menu canvas is the render target the game draws over the whole screen last in a frame, three frames running:
  a full-screen effect from a larger target (1920x1080, after a login) had stayed the canvas for good under 0.14.5's
  "a larger one replaces it", and the menus lost HD until xihdui was reloaded.

## 0.14.10 (2026-10-29)

From a review of the whole suite:

- An unloaded or switched-off xihdui no longer hides xirange's distance for good: xirange asks every xihdui loaded
  whether it drew the distance (`hdui_targetrow`), and a copy unhooked by an unload stopped counting frames, so it
  kept answering "drawn". Uninstalling, or turning xihdui off, now answers "not drawn".
- "Replace with distance" with the Network window hidden: the distance went nowhere (the window's text is dropped,
  and the option also turned the Target window's row off). With the window hidden the row is drawn, and the option
  is greyed out in the settings.
- The Network window's distance counts as drawn for xirange only while the window shows (faded out, xirange shows
  its own).
- The crash recorder records crashes in xihdui's own DLL again (it looked for `hdui-*.dll` only, since 0.13's
  rename); its report says xihdui.
- The menu canvas: a larger one found in place of the first gives back the stages still showing the first's
  picture.
- A new copy turns the older ones off only once its own HD files have loaded (files that fail to load left nothing
  running).
- The settings window: a change made as it closed is saved; its sliders, boxes and first size grow with the text
  (imguiscale's scale). The damage number preview is not cached blank when memory runs short.
- `/xh build` while a build runs says so, rather than starting a second one.
- Old DLLs are found by listing the addon folder (thousands of file deletes at each load before).
- The distance's and the retitled Network window's letters looked up by character from tables made at load, not by
  searching the glyph table for each letter every frame.
- "xihdui enabled", and xihdui's name in comments where hdui and minimapnative were left.

## 0.14.9 (2026-10-28)

- The submenu triangles (and the red pair beside "Locked") fitted to the game's texels by the native-size check: their
  outlines, a dark edge on the slanted sides and a darker back column, as the game's, searched on the check's own
  score. 93.0, from 73.0 (0.14.7); the pair share their shading, each outline is its own sprite's.
- The build stops when a piece's native-size score falls: each score is recorded in `tools\asset_scores.json`, and
  one more than half a point below it stops `assetcheck.py` (and so the build) before anything is installed;
  `assetcheck.py <ref> <hd> <out> --accept` records new scores, once the change is approved.
- The texture packer stops on two main pictures for one game texture (the DLL only ever uses the first, so the
  second never shows): the triangles' sheet is also the title letters' sheet, which hid every triangle redraw until
  0.14.6. `dup:` marks a known one; the chat's green bracket ball is the compass dot's texture (waiting on a
  decision: the compass dot's picture is the one used for both).
- A piece's check can name the picture shipped for it (the triangles': `wordtool`, the merged sheet).
- docs\ASSET_RULES.md: check every change before it is shown or installed, fit by the check's score, raise
  trade-offs while making a piece.

## 0.14.8 (2026-10-28)

- A release ships the HD security token and the PlayOnline logo ready-made (`ui\art\token.png`,
  `ui\art\playonline.png`, Square Enix's: ASSETS.md); a player's build used to leave both as the game's. A
  developer's build still makes the token again from the pictures in `fonts\out\ref` when they are there.

## 0.14.7 (2026-10-28)

- "Replace with distance" showed only the title with a Network numbers size other than 1: the code that sizes the
  window's numbers took the distance for them and hid it (the numbers being off). The distance is not a number.
- The distance's period: a pixel of space either side of its ink, measured from the letters' own ink near the
  baseline (each glyph's, read from the atlas at load), the digits after it drawn in. The letter spacing had left it
  standing apart ("12 . 19"), and a 1's ink starts well into its advance. Replaces 0.14.6's pixel nudge.
- The two triangles beside "Locked" are mirror images: one drawn, the other copied from it, with no darker back
  column (drawn at either edge of its quad, it made the pair look unlike).

## 0.14.6 (2026-10-28)

- A Distance tab in the settings, with "In the Target window" (it was in Menus).
- Network tab: "Replace with distance". The window is titled "Distance" and shows xirange's distance in place of its
  numbers and arrows (centred, at the numbers' size setting), while xirange shares one; the Target window then has
  no distance row. `replay_cap.exe ... netdist=on targetrow=<text>`.
- The distance's period sits a pixel on, against the digits after it (its narrow cell left a gap there); the
  digits keep their spacing.
- The windows stacked above the Target window (the spell's MP cost and recast) go up with it when drawn before it
  too: they were left where they were, clipped by the grown window. Those stacked above it last frame go up, in
  whatever order they are drawn.
- The Target window's wedges sit a pixel in, against its red frame: the window's background showed between them.
- The red triangles beside "Locked" (and the submenu triangles) are xihdui's at last: their texture is also the title
  screen letters' sheet ("wordtool", set 7), whose picture came first and still had the game's triangles. The two
  are one picture now (the letters', with the triangles pasted in). They have hard edges and no dark outline, with
  their fill's colour under their clear texels (`keep:` in `build_textures.py`): the game draws them unblended,
  alpha tested.

## 0.14.5 (2026-10-28)

- Menus, windows and the chat log were not HD (only the names were) after loading in Port Bastok: the game draws a
  full-screen effect there from a 256x256 render target before the menus, and xihdui took that for the menu canvas
  and never looked again, so it never found the real one. A square target is never taken for the canvas now, and a
  larger one found later replaces a smaller one. `test_canvas` draws such an effect first (0.14.4 fails it).
- `replay_cap.exe ... canvaslog=<file>`: the menu canvas's log (where it was found, the redirects) for a replay.

## 0.14.4 (2026-10-28)

- The distance row under a long name: the second line of a name the game wraps ("Auction / Counter") stayed down,
  over the distance. The name's letters now go up a row wherever they start, and the distance goes under the
  name's last line (measured the frame before).
- A window stacked right above the Target window (the spell's MP cost and recast) goes up a row with it, so the
  grown window no longer covers it; so does one stacked above that.

## 0.14.3 (2026-10-28)

- The submenu triangles (and the red ones beside "Locked") redrawn as the game's: an even fill, one darker column
  along the back, the slanted sides half as bright as the fill, every edge smoothed. They had a gradient darkening
  toward the back, a black outline, and hard, stepped edges.

## 0.14.2 (2026-10-28)

- The distance row: with an icon in the Target window's title row (a player's), the window stopped growing at the
  icon, which starts above the window's top, so the name stayed down over the distance. The window now takes in
  pieces from up to 20 above its top, and stops at anything below its bottom.

## 0.14.1 (2026-10-28)

- Distance in the Target window (Menus, on by default): xirange's distance to your target in a row of its own, under
  the target's name and above its HP bar, in the names' letters, when xirange 0.2+ says xihdui draws it ("Controlled
  by xihdui"). Read from xirange's shared block (`Local\xirange_<pid>`). The window grows a row upward to hold it, so
  "Locked" and the window under it stay put: its background and wedges reach up a row, the rest above the HP bar
  (borders, corners, side shading, title, name) goes up a row, and the corners' and shading's sides are filled in.
  `hdui_targetrow()` tells xirange how many frames since the row was drawn, so it hides its own overlay.
- The title-row text (`hdui_targettext`, `hdui_targetside`, xirange 0.1) is retired: both are kept so an older
  xirange still loads, but nothing is drawn and xirange 0.1 falls back to its own text. The replayer's `targettext=`
  and `targetside=` became `targetrow=<text>[,<argb>]`, which writes a shared block as xirange would.

## 0.14.0 (2026-10-28)

- A release you can install: `xihdui-<version>.zip` (`tools/release.sh`) holds the addon, the DLL and a builder,
  nothing made from the game or from a font. The player runs `build.cmd` once (Python 3.10+ with numpy and Pillow;
  no WSL, no MinGW): it makes the HD files from their own copy of the game and the fonts they choose, and puts them
  in the addon folder. `/xh build` runs it from the game (with the fonts chosen last time) and reloads when done.
- The fonts are chosen, part by part (`tools/fontroles.py`): the font xihdui is made with, a free alternative, another
  font of the player's (untested), or none (that part keeps the game's letters). The build recommends what is
  installed (the made-with font first). Font files may also go in the addon's `fonts\` folder. Kept in `fonts.json`.
- The game's textures come from its DAT files (`tools/game_refs.py`: 26 of them, by name, byte for byte as a capture
  saved them), not from captures. Those only in the game's memory (the big font's sheet, window pieces in a second
  format, fastdxt's uncompressed copies) are saved by the DLL the first time the game binds them (`hdui_harvest`,
  into `ref\`, listed in `hdui_harvest.txt`), for the next build.
- Without its HD files xihdui changes nothing and says how to build them; files built by another version are still
  read, with a note to build again (`hdui_build.txt`).
- `fonts\build_all.ps1` runs the same build (`tools/build.py`), then the DLL and the tests: its output is unchanged
  (checked: the same .bin files, byte for byte). `-MenuFont` is gone (`-Fonts ask` chooses the fonts again).
- `tools/release_test.ps1`: the zip unzipped into an empty folder, built there with a given Python and only free fonts,
  then the native tests on the result.
- `tools/wrappers.ps1`: the native tests on every Direct3D 8 players use (Windows', DXVK, d3d8to9, dgVoodoo2 on
  Direct3D 11 and 12), each printing which `d3d8.dll` ran. All pass. dgVoodoo's created `D3DSBT_ALL` state blocks
  keep no textures (with or without xihdui), so the two state-block checks now expect what the device does by itself.
- The README is for players (what it does, install, fonts, commands); how it works, the build, the layout and the
  tests moved to TECHNICAL.md.
- The chat log's top line fades out as it scrolls away, instead of vanishing in one frame (it flickered).

## 0.13.0 (2026-10-28)

- Renamed **xihdui** (the suite's names: xiperf, xihdui, ximap, xirange). The addon is `xihdui` (in
  `addons\xihdui`), its DLL `xihdui-<version>.dll`, its settings `xihdui.cfg`. Commands: `/xihdui`, or `/xh` for
  short; `/hdui` still answers. For addons that call it, nothing else changed: the exports keep their `hdui_` names,
  and so do the shared state (`Local\hdui_state_<pid>`) and the asset files (`hdui_*.bin`).
- To move over: load `xihdui` instead of `hdui` (scripts\<your script>.txt), and copy `addons\hdui\hdui.cfg` to
  `addons\xihdui\xihdui.cfg` to keep your settings.

## 0.12.40

- A crash recorder (`dll\crashrec.c`), for crashes that leave nothing behind (the game crashed at login on 10-26 and
  10-27 inside DXVK's d3d8.dll, at the same place, with no dump). hdui keeps a ring of its last 1024 events: the
  textures bound (the game's and its own), the ones it lets go of and holds (with their counts), state blocks begun,
  ended, captured, created and applied, render targets, presents and resets. On an access violation in d3d8.dll,
  d3d9.dll or hdui itself, it writes once `addons\hdui\crashes\<time>.dmp` (a minidump) and `<time>.txt` (where,
  the registers, the stack's return addresses, hdui's own textures and the ring), then lets the crash go on as before.
  Nothing is written otherwise. Tested (`hdui_crashtest`).

## 0.12.39

- hdui_targettext's text (xirange's distance) no longer covers an icon the game draws in the Target window's title
  row (a player's "?" at the window's top right): while one is there, the text ends left of the title instead. The
  game draws the icon after the title, so it is noted one frame and kept out of the way from the next (a window stays
  put).
- `hdui_targetside(side)`: the text right of the title (0), left of it (1), or right but left while an icon is there
  (2, the default). replay_cap: `targetside=<0|1|2>`.

## 0.12.38

- Text from another addon in the Target window's title row: `hdui_targettext(text, argb, dx, dy, size)` (for xirange,
  the distance to your target). hdui draws it right after the window's title "Target", in the names' letters (set 0)
  as the game draws them in its menus, right-aligned `dx` right of the title's middle, `dy` below its baseline, at
  `size` times the game's size; a text too wide for the room right of the title is drawn smaller, never over it.
  Drawn only when the game draws that title (so only with the window); returns the frames since it was last drawn,
  so the addon knows when to draw it some other way.
- replay_cap: `targettext=<text>[,<argb hex>[,dx[,dy[,size]]]]`; test.c: the export, and nothing drawn without the window.

## 0.12.37

- Fixed: damage numbers (and any of hdui's letters) at times drawn in the wrong colour or brightness. The game does
  not always turn off the second texture stage a draw before them used (captures show it left at MODULATE4X with no
  texture under some damage numbers and not others), and hdui's letters were drawn through it. hdui now turns stage 1
  off while it draws its letters, and while it draws the held-back damage numbers at the end of the scene.

## 0.12.36

- A damage number preview in the settings window (Names > Damage numbers): type any number and see it drawn as in
  battle, with the size, letter spacing and shape settings, the game's glow and colour for your hits, at its size on
  your screen. The DLL draws it from its atlas in memory (`hdui_preview`), only when the number or a setting changes.
- replay_cap: `preview=<number>` writes the preview to `<out>_preview.bmp`.

## 0.12.35

- hdui no longer leans on the Nameplate plugin. Its Nameplate settings ran `/nameplate` commands (and read and wrote
  Nameplate's settings file), which did nothing with the plugin not loaded. Now:
  - **Names shown** (all, none, all but yours, no players, no NPCs, each with or without yours) is hdui's own: the
    addon reads the game's entity list twice a second and the DLL draws neither the game's name nor its own for the
    names it hides (and their icon). Charmed players are hidden with the other players.
  - **Letter shape** (Names > Shape, `/hdui shape true|game`): the game draws names and damage numbers about 6%
    narrow at 16:9 (what the plugin corrected); "true" draws each letter in its own proportions. The default stays
    the game's.
  - The name and damage number heights in pixels are gone: hdui's own size settings do that.
  - Hiding Job Mastery stars is gone for now: it needs a capture of how the game draws them.
  - The "Nameplate plugin" section and the greying-out for it are gone from the settings window.

## 0.12.34

- Damage numbers are no longer hidden under names. The game draws them before the names and without writing depth;
  hdui already drew them after the names, but a name nearer the camera than the number's target still covered it
  (the names write depth). They are now drawn over everything, names included, unless "Names near walls" is off
  (hidden by walls, as in the game), where they keep the game's depth test.

## 0.12.33

- Fixed: in 0.12.32's glass style the scroll bar's thumb was moved a texel right, out past its track and off its end
  caps. The game already draws it a texel inside the track each side; it stays there, the glass tube's walls showing
  round it.

## 0.12.32

- The scroll bars in the glass style too, for consistency with the bars: the track a glass tube on end (a bright
  edge along its right, the light from the upper right as the sheet's; a softer one along its left), the thumb a
  texel inside it. The game's thumb fills its track; the clean style (`/hdui barstyle clean`) keeps it so.

## 0.12.31

- The party list's small MP bar is in the same glass tube as the HP/MP bars (its fill a texel inside its track); the
  clean style keeps it as before.

## 0.12.30

- HP/MP/TP bars in a glass tube, as the game's: the fill a texel inside its track (in the same place on every bar),
  the track's rows the tube's wall, a bright edge along its top and a softer one along its bottom. The clean style
  of before (the fill the track's whole height) is a setting: `/hdui barstyle clean`, or Menus > Look > HP/MP bars.
  (The party list's small MP bar is unchanged.)
- The chat's auto-translate brackets are the end-cap ball again (the project author's choice).
- ASSETS.md: every font the build uses, with its maker, licence, how to get it and a free alternative
  (`tools\asset_registry.py`, FONTS); the decisions on the pieces under the pass mark.

## 0.12.29

- Asset tiers: every piece of art is rated S (human made), A (human made, AI assisted), B (made by AI-written code),
  C (enlarged), D (AI upscaled: none) or F (AI generated: none), with its sources, licence and whether its source is
  in the repo. ASSETS.md's tier table is written from `tools\asset_registry.py` by `tools\asset_table.py`.
- Every piece that replaces one of the game's textures is checked at the game's size on every build
  (`tools\assetcheck.py`, now run from the registry, piece by piece: shape, alpha and colour; for letters, where they
  sit and how big, never their weight). Its score is in the tier table; those under the pass mark (85) are listed for
  the project author's decision.
- docs\ASSET_RULES.md: how art is made, checked, recorded, contributed and replaced (a replacement must be made at a
  higher tier). README: how AI was used.

## 0.12.28

- The chat's auto-translate brackets match the game's balls: the glass ball (no longer mirrored for the red one)
  with its light and shade evened toward each game ball's, so the red bracket is lit where the game's is (the glass
  ball's own lower right is in deep shadow, which made it look thinner, and mirroring it put its glint in the red
  half).
- ASSETS.md: the glass ball's source and licence ("Green Sphere 2 PNG" by clipartcotttage, CC BY 3.0, 2014).

## 0.12.27

- The coloured balls' outline is each game ball's own outline colour (its darker edge texels), a touch darker.

## 0.12.26

- The coloured balls' outline is dark, nearly black in each ball's hue, as the game's icons' edges are (the game
  ball's own edge colour, pale on the pale balls, looked off at small sizes). As thin as before.

## 0.12.25

- The coloured balls' outline is half as wide (half a texel at 16 across).

## 0.12.24

- The coloured balls (map markers, chat brackets, the days' balls) have a thin outline, as the game's do: the
  tinted glass ball's edge darkens into the game ball's own edge colour, a texel wide at 16 across.

## 0.12.23

- The chat's red (closing) auto-translate bracket looked shorter than the green: it is the ball's right half, and
  the glass ball's lower right is in shadow, so its bottom faded into the log. Its ball is now the glass ball
  mirrored, lit as the green one's left half is.

## 0.12.22

- The days' balls in the second row (Lightsday to Darksday) are centred where both of the game's rects for them
  (rows 16-30 and 17-31) agree, a little smaller: drawn from 17-31 (the clock's), Lightsday's was cut off at its top.

## 0.12.21

- "Prev" and "Next" (beside the red flags in the same sheet) in HD: Monotype Corsiva, the compass letters' font,
  light letters with a thin dark outline, each word fitted to the game's.
- The days' balls in the second row (Lightsday to Darksday) are a texel smaller: the game draws that row from rows
  16-30 and from 17-31, and the ball now fits both (no edge cut off).

## 0.12.20

- The day's ball beside the clock (all eight days) is the supplied glass ball, tinted each day's colour, as the
  map's and the chat's balls are.

## 0.12.19

- The coloured balls use the supplied glass ball as it is, only tinted each ball's colour (its light, shade and
  glint kept), instead of re-mapping its brightness to the game's and adding a rim.
- The player's marker on the map: its point is as deep a red as its ball. The game draws it about a third opaque,
  so it showed paler; hdui's copy of that arrowhead (only the player's, in the map's own arrowheads' sheet: not the
  menu cursor) is opaque and coloured so the game's tint gives the ball's red.

## 0.12.18

- The coloured balls (the map's markers and the chat's auto-translate brackets) are one marbled glass ball, a
  picture the project's author supplied (ui\art\sphere.png; its source in ASSETS.md), recoloured for each: its
  brightness, by rank, given the game ball's own colours of the same rank, so a pale ball keeps its broad white
  light and a dark one its small glint; a thin dark rim the game's colour; as see-through as the game's.

## 0.12.17

- The chat's auto-translate bracket balls (the red and green orbs, which minimapnative also draws on its maps) sit
  a third of a texel inside their cells, as the map markers' do since 0.12.16: drawn to the cell's edge, their sides
  were cut flat.

## 0.12.16

- A little lighter on the game's thread: about 0.1 ms a frame less in replayed town frames under DXVK (hdui's
  own work there was about 0.8 ms). The replacement textures' lookup, done on every texture the menus bind, finds
  a texture by its address straight away instead of searching its list; fminf, fmaxf and lroundf (called for every
  quad) are inline instead of calls into the C runtime; and the capture's check costs no call when no capture is
  running. What is drawn is the same.
- The map markers' balls sit a third of a texel inside their cells, so drawn to their cell's edge (minimapnative's
  maps) their sides are not cut flat.
- replay_cap's bench profile: the samples by module, and time in a call hdui made counted to the hdui function
  that made it (through the frame pointers).

## 0.12.15

- The map's markers in HD. Their balls (the player's marker's red stem, the small red dot, the four coloured balls)
  are redrawn as glass, as the game's are: each one's colours a smooth surface fitted to its own texels, its glint
  where and as big as the game's, a thin dark rim. The game turns the player's marker to where they face, its ball
  with it; the ball is now drawn upright, so its light is always from the upper left (the point still turns).
- replay_cap: a texture the capture saved is used as itself, not swapped for a render target of its size.

## 0.12.14

- Full macro names no longer flicker between cut and whole. The button the cursor is on is drawn a couple of pixels
  up and left of its place; counted as one more button, it put every button after it one place off, so the names
  shown no longer matched the set and hdui fell back to the cut ones, frame after frame. Buttons within 10 pixels
  of each other (they are 48 apart) are now one; each button's place is remembered; and the set found is kept
  while what is shown agrees with it, so a frame that cannot tell does not undo it.

## 0.12.13

- A macro of your own making ("Trd GC") is lettered like the game's own on the macro buttons. The game draws its
  name in the big font (the chat log's) rather than from the text-input sheet, so hdui drew it in the chat font, a
  different look, and the full macro name did not apply to it. On a macro button's name line those letters are now
  taken over as the other names' letters: their font, line, colour and blending (added by their alpha, as the game
  draws its own macros' names), one run per button, and the full name applies.

## 0.12.12

- "Full macro names" (Menus, Macro palette; off by default): the game cuts a long macro name to what fits its button
  ("SoloPlay" shows as "SoloPl"). On, the whole name is drawn, narrowed to fit the button. The names are read from
  your macro files (FINAL FANTASY XI\USER\<character>\mcr*.dat, read only, again every few seconds as the game writes
  them). Which set and row the palette shows is found from what it shows: the set whose names start with every name
  the buttons show.
- replay_cap: `macros=<mcr.dat>` (full macro names from that file); settings' values may have spaces (paths).

## 0.12.11

- Macro button names stay in their own button, in either letter spacing:
  - Neighbouring buttons' names ran together into one run of text. The gap between them is about a space, which the
    game does not draw: "SoloPl", "Nomin", "LeftA" and "Right" read as one line, and laid out as one, they drifted
    across buttons. hdui now notes where each button's tile is drawn, and a name never runs on into the next tile.
  - In the font's spacing each name also took on the shifts of the names before it (the rule that moves the second
    piece of a label the game draws in two, "Setting" + "s"). Macro names are always whole and skip that rule now.
  - A name stays 2 of its tile's 40 pixels inside either edge (the game starts names on the very edge, and the HD
    letters, bolder, crossed it); a name too wide is narrowed to fit.

## 0.12.10

- The settings window can no longer crash the game on a "%": Ashita's imgui text calls read their text as a printf
  format, so a status line with a % in it (a Network window title typed with one, say) made the C runtime stop the
  game. Every text the window draws has its % doubled first. (Found by xiperf's window, which did crash on "95%".)

## 0.12.9

- The macro palette's "Alt" and "Ctrl" are italic again, in the window titles' HD font, as the game draws them; the
  buttons' names stay upright and the digits stay fixed. The upright twin of the window titles' letters (set 8) is
  gone with it.

## 0.12.8

- Unloading or reloading hdui leaves nothing of it in the game's drawing. When another addon had hooked the same
  Direct3D calls after hdui, hdui stayed in that addon's chain as a pass-through until the game restarted, one more
  hop on every call for each reload (about 1-2% of the game's thread each, per xiperf's profiles). Our addons now
  share a small protocol (each DLL exports `xi_chain_next` and `xi_chain_relink` for its own hooks): leaving a slot
  it is not on top of, hdui walks the chain down and has the hook above it call what hdui called, for both its own
  hooks and the menu canvas's. A newer hdui also asks older copies (from this one on) to leave chains they were left
  in. A hook of an addon without the protocol still keeps hdui in its chain, as before.

## 0.12.7

- The macro palette's and macro book's buttons, fixed and upright:
  - The names are in the title screen's upright Nimbus Sans L Bold again. 0.10.6 had put them in the menus' italic
    font, so they leaned.
  - Their digits ("Alt 1"-"Alt 0") were broken: 1, 2, 3 and 9 showed as fragments. The text-input sheet they come
    from holds two fonts: its lower part is the title screen's label sheet at half size, but its upper part is a grid
    of its own, the text-entry font, which hdui did not know. That grid is measured now (fonts\wordtool_font.py) and
    drawn in the same upright font (set 7).
  - "Alt" and "Ctrl" come from the window titles' sheet, which leans. On the macro buttons they are drawn upright
    now, from an upright twin of the window titles' letters (set 8, the same cells). Window titles elsewhere keep
    their italic.
- The macro palette's button tile in HD: its rim, bevel and face redrawn from the game's own colours, smoothly (it
  was the compressed 32-texel picture enlarged, its 4x4 blocks showing).

## 0.12.6

- The settings window, redone to be easier to find things in, laid out and worded as minimapnative's (/mmn):
  - Tabs: General (on or off, presets), Names (names, near walls, damage numbers, the Nameplate plugin's settings
    together), Text (letter spacing, symbols, words), Menus (look, motion), Button hints, Network, Status.
  - Each tab opens with a line on what it covers; settings sit under gold section titles.
  - Labels are short where the section says the rest ("Size" under Names, not "Name size"; no "(Nameplate)" on each).
  - Every tooltip rewritten in one voice ("1: the game's size."), each sentence on its own line, wrapped narrow.
  - What hdui is doing, and the last change, moved to the Status tab (they were under every tab).

## 0.12.5

- Fixed a crash at login. DXVK's d3d8 state blocks keep plain pointers to the textures they hold (no reference), and
  a block the game made while hdui had one of its own textures bound (the HD sheet, a replacement, the menu canvas's
  shadow) kept it; once hdui let go of it (the shadow is let go of whenever no stage needs it), the game applying
  that block bound freed memory. State blocks now only ever get the game's textures: while the game records one, its
  SetTexture calls go through unswapped, and a capture (CaptureStateBlock, CreateStateBlock) sees the game's textures,
  hdui's put back after. Applying a block swaps in hdui's again, as before.

## 0.12.4

- The shared state block's version is read once: 0.12.3 read it from the DLL's file name every frame, which takes
  Windows' loader lock (a wait in the game's thread).

## 0.12.3

- Other addons can read hdui's state: a shared-memory block `Local\hdui_state_<process id>` (abi 1; whether hdui is
  live, the Window animation speed, whether hdui advances the Window Effect and its length, hdui's version), written
  by the copy that is installed and on, every frame; read as a seqlock. See `hdui_state_t` in dll\hdui.c.

## 0.12.2

- The chat log's bottom line keeps its g, p, q and y tails: drawn lower for their tails, they reached below the
  window's clip. For a row inside the clip, the clip is opened down to the tail while that letter is drawn (a row the
  clip cuts into at its bottom stays cut, as the game's).

## 0.12.1

- `/hdui profile` moved to fastdxt (`/fastdxt profile`): performance tools and fixes that are not about the UI live
  there. (0.12.0, never released, had put a light-glare fix in hdui; it is fastdxt 1.8's now.)

## 0.11.9

- `/hdui profile [seconds]`: where the game's frame time goes, sampled from inside the game (an outside profiler
  cannot open a game run as administrator). The thread that presents frames is paused for a moment about once a
  millisecond to read where it is; the report (CPU per thread, time by module, the busiest addresses and the game's
  code under them) goes to captures\profile_<time>.txt.

## 0.11.8

- An addon reload is as good as a restart: a reload to a new version leaves the old DLL loaded (it cannot be freed
  safely), and the new one now switches every other hdui copy in the game off when it starts (everything passed
  straight through, the Window Effect's code given back), so only one draws. A copy from before 0.11.0 cannot be
  switched off; hdui says so, and only then is a restart needed.
- "Window animation speed" is a slider: 0.5x to 4x in tenths (1x the game's; Ctrl+click to type one).

## 0.11.7

- The Window Effect is smooth at any frame rate. The game takes one step a frame (at least), so above 60 fps it ran
  fast and in 25 coarse steps. hdui now calls its own step function at the game's two places that advance it
  (opening, closing): the frame's real time, at 4 steps per 60th of a second, its fraction carried over; and the
  length is 100 steps at 1x (100 / the speed). So a window opens in the game's time at any frame rate, in fine steps.
  The speed setting moved into the DLL. Off or unloaded: the game's code and 25 steps back.

## 0.11.6

- "Window animation speed" (Menus): the game's Window Effect (windows growing open, shrinking closed) at 1x (the
  game's), 1.5x, 2x, 3x or 4x. Its length is one number in FFXiMain (25 steps with the effect on, 0 off), which
  every window's opening and closing is measured against; hdui keeps it at 25 / the speed (found by the code that
  sets it from the option; xi-interp research_notes\hdui\window_effect.md), and puts 25 back when off or unloaded.
  The Window Effect option itself (Config) still turns it on and off.

## 0.11.5

- The chat log's auto-translate brackets in HD: the green and the red ball (half of each is drawn) are the bars' cap
  ball in their own colours, as see-through as the game's (the red one had looked blotchy beside the green). Each half
  is drawn from just above the capitals to just below the baseline, as tall as the words it brackets, not the whole
  row's height.

## 0.11.4

- A chat row wholly above the window's clip is skipped too: the game's clip hides it, but hdui draws a letter with a
  tail a little lower, so its tails could show at the window's top.

## 0.11.3

- The chat log's top visible line was hidden: 0.11.1 hid any row the window's clip touched at its top, and the top
  line's empty texels above its capitals always are. A row is hidden now only when the clip cuts into its letters
  (more than four tenths of its height above it).

## 0.11.2

- General has one switch, "hdui enabled": off, the game exactly as it is without hdui (`/hdui on|off`). The separate
  "HD art and fonts" switch is gone (a saved setting for it is ignored).

## 0.11.1

From a review of the whole code (notes in xi-interp's research_notes\hdui\review_*.md):
- Every `/addon reload hdui` made with another addon hooked after hdui left the old hdui hooked underneath, and its
  hooks kept working: all of them drew, each over the last. With the new switches off, the old copies still drew
  the chat log in the font's spacing. A copy left under another hook now passes everything straight through. (Copies
  already loaded stay until the game restarts.)
- The switches:
  - turning hdui on again reads the device's stage 0 afresh, drops the Help and bottom lines' letters noted before,
    and frames are counted while it is off (nothing from before reads as this frame's);
  - turning it off draws what it held and drops deferred damage numbers;
  - a reload while it is off leaves the canvas off;
  - switching the art binds the right texture at once, without re-hashing the pack.
- Without the art, the game draws its own menu letters (hdui collected them and drew them at once, without the
  state changes the game makes around each), the canvas's art is point-sampled as the game's is, and the network
  window's title and the Help window's moved title still work (the titles' sheet is still read).
- The big font: its spacing, tails, inset and cursor only where its HD sheet is drawn. A letter without the font's
  metrics (the ideographic space) keeps the game's gap, rather than 14 texels that pulled the rest of a Japanese line
  over it. A line start is no longer moved by another line on its row (a second column or window).
- A chat row the window's clip cuts at its top (the window shrinking) is not drawn: its letters' tails, lower in the
  HD sheet since 0.10.9, reached into the row below.
- The settings window:
  - every tooltip is one short line, or none where the label says it;
  - settings that can have no effect are greyed out, with one line saying why: everything while hdui is off; the
    sizes, spacings, symbols, cursor and the rest of the art's while the art is off; the Nameplate plugin's (now
    labelled so, last in their tabs) without that plugin; the controller style without controller hints, the
    network title with the window hidden;
  - Menus: behaviour, then look, then spacing;
  - "Square Enix's look" also sets the faithful cursor and word splitting off;
  - network numbers size 3 works (the DLL refused 3).
- The build: the window titles' map is built before the steps that read it; more inputs are watched (helpers,
  fonts, the script itself). The DLL tests cover the two switches.

## 0.11.0

- General has two switches in place of its four ("HD text", "Letters from HD fonts", "Menus at full resolution",
  "Smooth window art", which no longer added up: with all four off the chat log was still hdui's):
  - **hdui**: off, hdui does nothing at all, the game drawn as if it were not loaded (`/hdui off`, `/hdui on`).
  - **HD art and fonts**: off, none of hdui's art: the game's own textures, its own letters where the game puts
    them, its big font untouched. What is not art stays: the menu canvas, the Help line's scroll, the network
    window's options (hidden, renamed, its numbers' size) and the button hints.
  The menu canvas and smooth window art are always on now. Settings saved under the old names are dropped.
- "Split run-together words" is off by default.
- The chat input line's text cursor: the game draws it where the next letter starts, taking no room, over that
  letter's edge. It is drawn centred on the gap between the letters instead, in either spacing, and the text after it
  no longer jumps as it blinks in the font's spacing (that letter went by the cursor when it was drawn, by the letter
  before it when it was not).

## 0.10.10

- "Split run-together words" (Menus) is marked experimental: it goes by capitals alone, so it can split in odd places
  or miss a word ("CopytoClipboard" comes out "Copyto Clipboard"). Its tooltip says so.

## 0.10.9

- The big font's letters with tails (g, j, p, q, y) ended flat, their tails squeezed to fit inside their cells. Each
  is now drawn higher in its HD cell, as far as its tail needs (about three texels), and hdui draws that cell as much
  lower: the letter lands in its place with its whole tail (hdui_bigfont.bin gives each cell's lift: format HDB2).
- The text cursor in the chat input line looked like two bars: the game's | is a solid bar, which 0.10.2 had drawn
  as a broken one (¦). It is solid again.
- In the font's spacing, a letter drawn on a row out of its line's order (the text cursor, drawn after its line)
  stayed where the game put it while the letters around it moved, so it jumped as the cursor moved. It now goes by
  where the letter left of it was placed.

## 0.10.8

- The red flags (beside the macro book and command menus, the Target window's sides): their faces carried the game's
  texel speckle, which enlarged read as blotches. Each face is now a smooth surface fitted to the game's colours on
  it; the shaded one has three (its lit upper face, the dark red crease, its lit lower face), meeting softly, where
  the crease had come out as a hard black line.

## 0.10.7

- The macro book's button labels have the command menu labels' soft drop shadow (the game draws none under them;
  under the command menu's it draws a faint copy two pixels right and down, which hdui softens): drawn the same.

## 0.10.6

- The macro book's buttons are lettered in the menus' own font (Nimbus Sans L Bold Italic), as the other menu
  buttons' labels: a glyph set of its own (7), the labels' letter boxes in the menu font.

## 0.10.5

- The macro book's buttons ("Book01" to "Book20") in HD: they are lettered from the game's text-input sheet, the
  title screen's letter sheet at half size (the same letters in the same places), which hdui had not mapped. They
  are now drawn as the title screen's buttons are, in Nimbus Sans L Bold.

## 0.10.4

- Auto-translate phrases in the chat log (the green and red brackets around "M. Silverpiece") in the font's spacing:
  the brackets stayed where the game put them while the letters moved, so they landed inside words or after the
  line. They move with the line now, each where the font's pen is after the letter before it, the letters after it
  keeping the game's gap from it.

## 0.10.3

- The chat log's last rows could come out jumbled ("r[its settings."), with letters drawn on top of each other or
  outside the window. With the network window not drawn, hdui took them for the title screens' bottom line and
  redrew them as its ticker. That line is told apart by its colour now (grey at half alpha, as the game draws it).
- Checked with Japanese chat: the kana and kanji are the game's size and sit where the game's do.

## 0.10.2

- The big font is two fonts, as the game's sheet is: its Latin letters (ASCII, Latin-1, Windows-1252) are a condensed
  Helvetica (the R's straight leg, the G's spur, the flat-cut t), now drawn from Nimbus Sans L Condensed Bold at the
  game's cap height; its kana, kanji and symbols stay Rodin DB, now at the game's size (an em of 31.5 texels, where
  their ink spans the game's: 28.5 drew them a tenth small). The findings: xi-interp's
  research_notes\hdui\bigfont_identity.md.
- The chat log's spacing is Square Enix's by default (the condensed letters spaced as the game spaces them); the
  font's own stays a choice, with no extra space to start.
- The game's | is a broken bar (¦), drawn as one.

## 0.10.1

- The big font in the font's own spacing: Rodin's letter widths and kerning, a line starting where the game starts
  it (the chat log, item lists and descriptions, the Help line; the title screens' bottom line stays centred). A new
  setting, "Spacing of the chat log and Help line" (Menus), switches between the font's spacing (the default, with
  extra space as for the other fonts) and Square Enix's.
- Letters with tails (p, g, y, j, q) sat high: each letter was centred on the game's ink, and the game's tails are
  shorter. Latin, Greek and Cyrillic letters now sit on the game's baseline, a tail shortened below it to end inside
  its cell as the game's do, a tall accented capital (É, Å) shortened above it.
- The quotes are the game's typographic ones again (“ ’ ‘, not straight), with a proportional width.
- The few cells left as the game's because they matched the font poorly (［, ⊆, ぴ, Greek and Cyrillic capitals, º,
  冏) are Rodin's too; ƒ, ˆ and ˜, which Rodin lacks, stay the game's.
- A letter whose ink reaches its cell's edge (the g's bowl) no longer shows a sliver at the edge of the letter drawn
  before it: big-font letters are sampled half an HD texel inside their cells.

## 0.10.0

- The big font (the chat log, the Help line, the title screens' bottom line, and every other line the game writes in
  it) is drawn again at twice the game's resolution from FOT-Rodin Pro DB, the font the game's sheet was made from
  (its letters' height and weight match the game's at its size). The whole sheet is replaced, Japanese included: the
  Latin and European letters, the symbols, the kana, the NEC special characters and the 6,355 kanji of JIS levels 1
  and 2, each letter centred where the game's ink is, so spacing and line height are unchanged. The few cells the
  font does not have (the game's placeholders, and some it draws too differently to be sure of) stay the game's.
  The font must be installed (Rodin is commercial; it is not shipped); without it the build leaves the sheet the
  game's.
- The texture pack can hold a picture as DXT5 (the big font's sheet, 4096x8192, is 32 MB that way), and pictures up
  to 8192 texels a side.

## 0.9.10

- The round buttons are as they were before 0.9.9 (the config pages looked right with them). minimapnative's zoom
  buttons, which showed the old picture's offset, are fixed in minimapnative instead.

## 0.9.9

- The round buttons (the config pages' window types 1 to 8, the title music numbers, minimapnative's zoom buttons)
  were drawn as a pill end with its drop shadow: the ball a texel up and left, a shadow down and right, so the
  number or sign on it sat off the ball. The game's is a disc centred in its square with no shadow; so is hdui's
  now, its shading fitted to the game's texels. The pills are unchanged.

## 0.9.8

- The job lists ("[SAM99/DRG58]Elv", the linkshell and search lists): the levels sat a pixel low, and a race ran into
  the "]" before it ("]Hum"). The game places these pieces by where their ink sits in their cells: its digits are a
  texel taller than its letters, their tops level, and a race's ink starts just clear of the "]". The HD pieces now
  do the same.

## 0.9.7

(0.9.4 to 0.9.6 were research builds.)
- `/hdui fontdump` writes the game's font tables (each letter's shape, its box, its parts' place on the sheet) to
  fontdump.txt, for research. It changes nothing.
- A prototype that wrote HD widths into the game's menu font (0.9.6, `/hdui gamewidths`) is removed: the menus'
  labels are stored ready-made, so it moved nothing in them. The findings are in xi-interp's
  research_notes\hdui\text_routines.md.

## 0.9.3

- The security token and the character list's MistralMN text were the game's again after a restart: fastdxt's
  no-compression switch had come on before the game loaded them, so they were made uncompressed, and the texture
  pack (which knows a texture by its bytes) did not know them. The pack now holds both copies of these: a texture's
  uncompressed copy (`fonts\out\ref\<name>_u.tex`, from a capture) gets the same HD picture.

## 0.9.2

- Brackets in labels ("Window Settings (Shared)"): the game tilts the small font's brackets to go with its italic
  letters, so hdui did not take them for letters; the "(" was left under "Shared" and the ")" at the game's place,
  far to the right. A tilted quad of a glyph is read as the upright one it is tilted about.
- Window type 3 in HD: its frame is type 1's (the same pieces), its background its own stripes, at 4x.
- Captures note which game code made each draw ("# from" lines: return addresses into FFXiMain.dll), for finding
  the game's own text routines. Only while capturing; nothing drawn changes.

## 0.9.1

- The network arrows are the glass arrows again, with the glint that runs along them as data is sent. It is the
  menu-cursor style that is gone (0.9.0 removed the wrong one): its picture is no longer built, nor the cursor's
  glass variant that made it.

## 0.9.0

Settings
- The settings window has two more tabs: **Button hints** (the controller button shown for a hint's "+") and
  **Network** (the window at the top right), out of the long Menus tab. Settings are renamed to say what they do
  ("Split run-together words", "Hint button", "Numbers and arrows fade with the window"...); hdui.cfg and the
  /hdui commands keep their keys.
- The network arrows' glass style is gone: the arrows are the menu cursor, in green (the `netarrowstyle` setting
  and its export are removed).
- Every Nameplate name mode has its button (two had none: "No players, nor mine" and "No NPCs, nor mine").
- Defaults and `/hdui reset` set the Nameplate plugin's settings too (they only reset hdui's copy of them).

Fixes
- Windows' own d3d8 puts its setters back over hdui's hooks when the game records a state block (ApplyStateBlock,
  SetTexture, SetRenderState, SetTextureStageState): they are put back after it, as after a Reset.
- A hook installed under hdui's that draws through the vtable from inside its own hook is drawn (it was refused),
  as a nested call with its own scratch buffers.
- Loading a help file shorter than the last one could read past its lines (the Help line's index was kept); its
  line count is checked against its size.
- Reloading the texture pack left hdui pointing at the released pictures; the cursor's other style and the faded
  pieces count as hdui's own when a state block brings them back.
- hdui does not start without its Reset hook (a held texture would make Reset fail): it says so.
- `/hdui perf`: the frame time was wrong (negative).
- The title screen's ring dots draw held text first; a 16-bit character beside a digit is no longer passed to isdigit.
- A texture pack or help file that cannot be read is reported. Logs are closed on unload; prompt.log is no longer
  written.

Faster (measured by replaying captured frames under DXVK: hdui's added time per frame in the busiest captures,
1.67 to 1.08 ms and 1.60 to 0.96 ms, and about 0.1 ms less again with SSE2)
- Glyph lookups and texture matches are counted, not timed (two timer reads each cost more than the lookup).
- The reason a run of text ended is written out only while a log or capture is recording.
- The DLL is built with SSE2 floats (the same pixels in every capture).

Art
- The race names drawn as pictures (Hume, Elvaan, Mithra, Tarutaru, Galka) in MistralMN, and the female and male
  signs (the game's, their edges smoothed), on a 4x sheet (`fonts\charinfo_art.py`).

Tools
- `replay_cap.exe ... bench=<n> [nohdui=1] [canvas=0]`: device-call time per frame, through hdui or without it;
  `REPLAY_PROFILE=<file>` samples where the time goes.
- New canvas tests: recording a state block, a block captured with the shadow then Reset, the canvas made again
  without Reset, a canvas after a ruled-out texture is freed, a re-entrant hook below. UI tests: every name mode
  has its button; the canvas tabs say when they cannot take effect.

## 0.8.68

- The target window's red flags are drawn as the game's, the way the faithful cursor is: crisp outlines, each face the
  game's own colours and texture (a fitted surface plus the game's detail), a thin edge in the game's edge colour
  (they had a glass streak, pink highlights and a heavy dark outline the game's do not have).

## 0.8.67

- The menu cursor's default style is faithful (the game's facets, detail and opacity); crystal stays an option.

## 0.8.66

- The menu cursor's animation is the game's: each facet carries the game's own detail (its frame enlarged smoothly,
  less the fitted colour surface), so the light and sparkle that move across it from frame to frame move as they
  did (the fitted facets alone changed only gently: the upper right face looked frozen). Its facets are curved colour
  surfaces now, and the head has the narrow bevel along its back that the game's lights up in some frames.

## 0.8.65

- `/hdui cursorstyle crystal|faithful` (Menus, "Menu cursor"): both cursors ship, to compare in game (faithful: the
  game's facets and opacity, nothing added). The cursor is drawn where the game puts it again (0.8.64's shift
  moved it everywhere).

## 0.8.64

- The menu cursor is a cut crystal in the game's own colours, as see-through as the game's (its opacity fitted facet
  by facet: the glass one was about 1.4 times as opaque, and covered the names it pointed at), with light along its
  ridges and upper edges and a glint at its tip (`ui\cursor.py crystal`); drawn 3 pixels left of where the game puts
  it, its tip clear of the text.

## 0.8.63

- Clean-up, no change to what is drawn (every replayed capture identical, pixel for pixel):
  - the Help line's old glide model (it followed the game's positions; the line is drawn by hdui's own clock now)
    and the other code it alone used; an always-on setting; a duplicated lookup; misplaced and orphaned comments
  - old DLLs: removed by a sweep of every older version, not a hand-kept list (which had stopped at 0.8.55, so
    0.8.56-0.8.62 were left behind in the addon's folder)
  - unused imports and functions in the build scripts; four one-off scripts retired (check_dat, preview_small,
    fit_asset, title_preview)
- ASSETS.md: how every font, icon and texture is made, and a provenance table of each piece (human-made, made
  programmatically by AI, generated by AI, upscaled by AI); README brought up to date.

## 0.8.62

- "+ : Sort" (its key, colon and label drawn apart): the key and the colon sit on the middle of the label's
  capitals, as in ": Manage Settings" (the game draws the label a pixel lower than the two; the colon sat low).

## 0.8.61

- A "+" on its own is a hint's key ("+ : Sort") only with its colon just right of it: the sell menu's quantity
  arrows (+ above the number, - below) keep their plain +.

## 0.8.60

- "Secured" sits level with the security token (its capitals' middle on the token's; it sat low), and the token is a
  touch darker, as the game's is (its darks most).

## 0.8.59

- The title screen's security token ("Secured") in HD: from the token's own product pictures (supplied, not
  committed: `fonts\out\ref\token_photo.jpg` and `token_photo2.jpg`), its LCD empty, without its key ring, the
  label's arrow drawn across the first picture covered from the second (fitted onto it), its edge smooth
  (`ui\securetoken.py`).

## 0.8.58

- The character list's hint reads ": Manage Settings" (it was "Settings Management", squeezed and sticking out of its
  window): reworded in the font's own proportions (the game squeezes it across), made smaller, as much both ways, if
  it would not end inside its window.
- A hint's button or keycap is never narrowed with a label that is; it, and its colon in the same run, sit on the
  middle of the text's capitals.
- The Numpad + keycap is a square key (Kenney's tall key, its middle cut, made when the atlas is built).
- A label's widest letter scale (which narrow letters take) counts its letters and digits only: a + or colon
  stretched the rest.

## 0.8.57

- `/hdui wordspace on|off` (Menus, "Space between run-together words"; on by default): the space hdui puts before a
  capital straight after a small letter in a label ("MasterLevels", "PortBastok") can be turned off.

## 0.8.56

- The bottom line's end stops two pixels short of the bar's right padding (its last period was cut).

## 0.8.55

- The title and character screens' bottom line scrolls as the Help line does (`/hdui helpscroll revamped`, the
  default): hdui draws it by the clock, from as far in from the bar's left as it stops short of its right, holding at
  its start, gliding at 55 pixels a second, holding at its end, fading out and back in. The game's own ticker (moved
  two pixels a frame, made for 30 frames a second: at 120 it raced, in steps) stays with `helpscroll classic`. A
  line that fits is the game's, centred.

## 0.8.54

- Closing quotes in the big font (the Help line, the title screen's bottom line: "We Are Vana'diel") face the right
  way: the font has only an opening one; one straight after a letter is drawn turned half round.
- The title music's numbers sit in the middle of their round buttons (the game's are left of it, and high).

## 0.8.53

- The "random" title music's dots are round: each is drawn with a texel more of the sheet round it (its dark rim
  reached its cell's edge, so it was cut into a square frame).

## 0.8.52

- The character list's information (the name, World, Race, Job, Level, Area) in HD: hdui draws it itself in
  MistralMN, the font the game's letters are (glyph set 6; `fonts\charinfo_font.py` maps the game's sheet), one size
  per line, as wide as the game's.
- The title screen config's "random" title music: its ring of six dots drawn with mipmaps (they looked square), a
  little smaller on an even ring a little wider, apart.

## 0.8.51

- "Gamepad Settings" (the title screen's config) no longer reads "Gamepad  Setting s": a label the game draws in
  pieces follows the piece before it even when that piece is drawn later in the frame (last frame's), letters
  overlapping allowed.
- "Select Character" no longer reads "Se lect": a capital I between small letters is drawn as the l it stands for
  (the game's I and l look alike, so it uses one for the other); and a small-font letter is matched to the largest
  glyph that fits its rectangle.
- A period before a digit in the names' font gets a fifth of the line's height of room (ver.30261006: the kerning
  of 0.8.50 did not show).
- A one-character label (the title music's numbers) is centred on the game's character, in its button.
- The small icon sheet in HD: enlarged, and the title music's note drawn again (Segoe UI Symbol, `ui\icons128.py`).

## 0.8.50

- The title screen's button letters (Select Character, Accept, ...) in HD: hdui draws them itself (glyph set 5,
  upright Nimbus Sans L Bold, the menu font not leaning; `fonts\label_font.py` maps the game's 512x512 letter sheet),
  one size per label, centred on the game's, in the menus' label spacing.
- The character list's selected bar stays on its track (the game drew its highlight, and the name in it, a pixel up
  and left).
- The names' font: a period before a digit gets a little more room (ver.30261006: the 3's foot met it).

## 0.8.49

- The character list's "+:Settings Management" shows the controller button (or keycap) as the menus' hints do: a
  hint's key and colon drawn as one run are found too.
- The character list's bars: no bright sliver down the left of the right-hand ball (the game adds the bar's track
  again after its caps, a pixel into the right one; ended where the cap begins).

## 0.8.48

- The title screen's buttons take the menu buttons' own colours (they had kept the old title pill's brightness), so
  on the same background they look the same.

## 0.8.47

- The title screen's buttons (Select Character, Accept, ...) in HD, lit as the menu buttons (`ui\buttons.py --title`).

## 0.8.46

- The title screen's version (ver.30261006_0): its underscore in the names' font, so it no longer stands apart.

## 0.8.45

- A menu hint's button and keycap are drawn larger (the button itself about 1.35 capitals tall, in line with the text),
  filled only (the outline style is gone: hard to read), snug against the hint's colon ("(Y): Sort", the colon and
  the label where the game puts them).
- prompts auto: the + (or keycap) comes back when you use the keyboard: only a key pressed, and a controller's digital
  button pressed, count; and the keyboard as the game reads it (DirectInput, Ashita's key_data), not only its window
  messages. Each switch is written to prompt.log in the addon's folder, with what caused it.

## 0.8.44

- A menu hint's keyboard key is shown as a Numpad + keycap (Kenney's, filled or outline as the buttons:
  `/hdui promptkey keycap|plain`; plain keeps the game's +).
- A menu hint's key, button or + is centred on the colon's middle (the game's + sat low).

## 0.8.43

- A menu hint's "+" ("+ : Sort", the key for the window's options) can show the controller button bound to the same
  thing, as the PS2 version did: `/hdui prompts auto|controller|keyboard` (automatic: the button while you use a
  controller, the + while you use the keyboard, changing as you switch), `/hdui promptstyle xbox|playstation|switch`,
  `/hdui promptfill filled|outline`, and `/hdui promptbutton auto|bottom|right|left|top` (automatic: the button bound
  in the game's gamepad settings, read from the registry). The buttons are Kenney's Input Prompts (CC0), drawn as glyphs of the menu font, so they
  take its colour and outline.

## 0.8.42

- The Help line is made whole from the letters the game draws in a single frame, read and matched against the game's
  help lines as a loop, so it is found wherever in its loop the game is (first seen where the game's line runs from
  its end into its start, it was never found, and the game's own line stayed). Its scroll starts from the beginning.

## 0.8.41

- The Help line scrolls smoothly at any frame rate. Its clock only moved every 32 ms (about 30 times a second):
  Direct3D 8 sets the FPU to single precision for the whole process, and milliseconds since the PC started (hundreds
  of millions) round to 32 there. hdui's clock now counts from hdui's start, and the Help line's from when it
  appeared, as an integer difference: to the microsecond.
- The network arrows' moving light is timed to the millisecond (it used Windows' 16 ms tick).
- The Help line's last letter is no longer clipped at the end of its scroll (its ink was taken a texel short).

## 0.8.40

- The Help line's right margin matches its left (27 pixels at 4K from the window's edge to the text, measured): the
  line was shown, and clipped, 2 pixels from the window's right edge.
- Showing or hiding the network window while the Help line scrolls starts its scroll again (its window's width
  changes), instead of jumping.
- netfade: the network numbers and arrows fade exactly as the window does (their opacity is the window background's,
  drawn just before them), not on a timer of their own after it has gone.
- `/hdui helplog` notes each frame where the Help line is drawn.

## 0.8.39

- The Help line's own scroll (0.8.34) is used also with the network window shown (the Help window at its own width).
- `/hdui helpscroll revamped|classic` (and the settings window): hdui's scroll, or the game's.
- The Help line ends as far in from the window's right edge as it starts from the left (measured: it stopped about
  two pixels nearer the edge).

## 0.8.38

- The network window hidden: its numbers and arrows stay hidden when its box is not drawn (the menus closed: the game
  still draws them). They were known only by being in the window's box, kept a second after it was last drawn.
- The network numbers and arrows are known by what they are (the numbers: the only menu text at alpha 0x90 in the top
  right; the arrows: the arrow sheet's head and shaft pieces there), so their size, fading and hdui's arrow apply
  also when the window is not drawn (after a reload with the menus closed, they were the game's).
- The Help line fades at the end of its scroll: the game adds it onto what is behind (alpha is not used), so it fades
  by its colour.
- The Help line ends as far in from the window's right edge (to its last letter's ink) as it starts from the left.
- `/hdui helplog` notes, every 600 frames, how many the Help line was drawn in.

## 0.8.37

- The widened Help window's right corners use the corners' faded copy where the game fades them (as other windows'
  corners do since 0.8.10): the faint upright line at its right edge is gone.

## 0.8.36

- The Help line keeps its own scroll through the game's loop: the game's line runs on past its end into its start,
  and the letters it showed there (its end, then its start) were taken for a new line, so the game's clipped line
  came back on the second scroll. Matched against the line written twice now, spaces left out.
- The Help line glides a little slower: 55 pixels a second.

## 0.8.35

- The Help line's own scroll runs uninterrupted: a whole line is now known by its text (the letters the game draws
  are part of it), not by where the game puts them. Before, the game's letters, a pixel or so from where the font's
  advances put hdui's, were taken for new letters: the line gained near-copies, was taken for a new line now and
  then, and its scroll started over (so it stopped short of the end, never faded, and jumped).
- The memory of lines seen before is gone (hdui draws only lines it makes whole from the game's help lines).

## 0.8.34

- The Help line (network window hidden) scrolls by hdui's own clock, not following the game's scroll (which is for
  its narrower window and moves in uneven steps): a whole line holds at its start for 2 seconds, glides left at an
  even 80 pixels a second until its end reaches the window's right edge, holds 2 seconds, fades out and starts again,
  fading in; a line that fits does not move. Smooth at any frame rate (its place is worked out from the clock each
  frame). A line hdui cannot make whole (not among the game's help lines) is left to the game.

## 0.8.33

- The Help line's scroll: never faster than the game's, and it stops when the line's end reaches the window's right
  edge (it could run on until nothing was left); how far it must scroll is measured from the line's first letter
  wherever it is (it was taken as the first letter seen).
- Smoother at any frame rate: the line moves along a straight line fitted through the game's recent positions (its
  speed even), not pulled toward each of the game's uneven steps.
- A sudden jump of the line to the left is believed only if it holds for three frames (one frame lined up wrongly
  could throw it).
- `/hdui helplog` (and `/hdui helplog off`): what the Help line does, to helplog.txt, for looking into a problem.
- The bars: only the dim track is taken as a bar's track (a selected slider's highlight, drawn over it from the same
  rows, could be taken for it).

## 0.8.32

- The Help line (network window hidden) is whole from its first frames: hdui reads which letters the game draws (the
  big font's cells are in character order), finds the line among the game's own help lines (ROM\165\75.DAT, read from
  your install into hdui_help.bin, never shipped) and draws the rest of it, each letter where the font's advances put
  it. Knowing the whole line, it scrolls only as far as the widened window needs, or not at all.
- The game clips its line to its own window (a viewport): widened while hdui draws the line, so it reaches the
  window's new right end.
- The Help line glides at an even speed (the game's speed, measured over its last steps), instead of easing in and
  out of each of the game's steps (which pulsed).
- The gap in the top line the Help title sits in moves with the title.
- tools\help_index.py, tools\bigfont_advances.py; replay_cap.exe help=<hdui_help.bin>.

## 0.8.31

- The network window hidden: hdui draws the Help line itself, across the whole widened window. It learns the line as
  the game shows it, draws every letter it knows (clipped smoothly at both edges, none of the game's: no more garbled
  letter at the end), and moves it smoothly between the game's positions in real time (the game's own scroll jumps in
  uneven whole-pixel steps), so it glides at any frame rate and pauses when the game's does. Once it has seen a whole
  scroll, it scrolls only as far as the wider window needs, or not at all. Lines are remembered (24 of them): opening
  the same menu again, its line is whole from the start. (A line seen for the first time fills the extra width as the
  game scrolls it in.)
- The Help window's title moves right with its window (where the network window's title was).

## 0.8.30

- The Nameplate plugin's settings are hdui's now (the Names and Damage numbers tabs, or `/hdui namepx <pixels>`,
  `/hdui dmgpx <pixels>`, `/hdui stars on|off`, `/hdui namemode all|none|hideself|hidepc|hidepcself|hidenpc|hidenpcself`):
  hdui runs Nameplate's own commands for them and saves its settings file, so /nameplate is not needed. The first time,
  hdui takes Nameplate's current values (nothing changes); after that, at load, only what differs is sent.
  (Nameplate is a separate, GPL-3 plugin: it stays loaded, and its own commands still work.)

## 0.8.29

- The scroll bars' empty track is drawn nearly opaque, in the windows' blue: the game adds it faintly onto what is
  behind, and it hangs past its window's edge, so the scene showed through it (a brown line beside the list). Over
  the thumb it is drawn as the game draws it, so the thumb shows as before.
- The scroll thumb is drawn from under where it sits again (0.8.25 lost it), so it sits evenly in its track.

## 0.8.28

- The scroll bars' track (and the thumb drawn from it) is lit from the front, as the game's is: light across its
  middle, its edges only a little darker (one side was dark, and tinted it showed as a brown line).
- The submenu triangles darken toward the back in one smooth gradient along their whole length.

## 0.8.27

- netfade: the network window's numbers and arrows are fully opaque while the window is on screen, and fade out
  (or in) over a fifth of a second as it goes (or comes). They were faded by the window background's alpha, which the
  game draws at 2 or so: one step down left them half transparent.

## 0.8.26

- The white submenu triangles in the menu buttons: their back (the straight side) darkens in a smooth gradient into
  the fill, not a hard darker line.

## 0.8.25

- The bars in battle (top left) stay in their tracks: each bar's fill is drawn on its own track (as tall, from its
  left end), wherever the game places the fill against it (inside it in the party list, flush with its top and a
  pixel left in battle, a pixel right on the party's MP bar), not at one fixed offset.

## 0.8.24

- The scroll bars: the track is a cylinder centred on itself, lit as the balls are, and the thumb is drawn from the
  part of it under where it sits (the game takes it from a texel to the right), so the thumb sits evenly in its track.
- The red underline under a chosen setting (Config): a smooth red line with a soft glow, fading at its ends (the
  notches at its ends were the texture compression's specks).
- Builds run only the steps that are out of date (`build_all.ps1 -Force` for all).

## 0.8.23

- The bars' gold caps are the shaded ball (the caps setting is gone), with no dark outline.
- The bars are lit as their caps are: each fill a cylinder lit from the upper left like the balls (brightest near the
  top, a glint along it, darker below), drawn as tall as the caps (the game draws the coloured fill a pixel short of
  them top and bottom), so a bar and its caps are one cylinder.
- The party MP bar: its small ends are half balls, and are drawn solid (the game adds them onto what is behind, so
  they came out pale); its fill lines up with its ends.
- The scroll bars: the ball at each end and the thumb are drawn the same way (turned on end, lit as the game's are).
- (Captures replayed: texture sheet bars marked in hdui_textures.bin.)

## 0.8.22

- The auction house's sales list: the date and the seller's name are two pieces of text again (the game draws them
  touching, the date two pixels lower), so the date no longer runs into the name at a wider spacing.

## 0.8.21

- The HP/MP/TP bars' fill is shaded as XIUI shades its bars: one straight gradient, light at the top to a fifth darker
  at the bottom (no bands, no dither), still tinted by the game's colour for each bar.
- The bars' gold end caps, five styles to compare (`/hdui caps <style>`, or the settings window), none with a dark
  outline: vanilla (the default: the game's own, each end's colours row by row, smooth: greenish above, gold below,
  the left end brighter, as the game lights them), xiui (XIUI's three-step gradient in the game's gold), button (the
  menu buttons' shading in gold), ball (0.8.16's shaded ball) and game (the game's, enlarged).
- `/hdui netfade on`: the network window's numbers and arrows show only while the window does, fading with it.

## 0.8.20

- `/hdui capture <frames>` records up to 300 frames in a row (an animation: the Help window's scrolling, the network
  arrows); `replay_cap.exe` plays them all through, saving each frame (out_000.bmp, out_001.bmp, ...).
- Each capture writes text.txt beside it: every run of text hdui read, what it says, where and in which glyph set,
  with ? for a glyph it did not recognise (and that glyph's place on the font sheet), and every font-sheet quad it
  did not recognise outside a run. (A regression like 0.8.17's commas shows at once.) `replay_cap.exe text=<file>`
  writes the same from a replay.
- `replay_cap.exe` finds a capture's textures whichever slash its path uses.
- The apostrophe in names over characters ("Fomor's Bats") is the names' font's (it was not recognised: found by the
  first text.txt).

## 0.8.19

- Network arrows, two styles to try (`/hdui netarrowstyle glass|cursor`, or the settings window):
  - glass: one smooth outline (the rod runs into the head through a rounded join), lit as the menu buttons are, a
    gradient from light above to dark below with a soft highlight band, see-through, a rim of light and a glint; a
    small glint runs along the rod in step with the game's own arrow animation (its speed, stopping when it stops)
  - cursor: the menu cursor's glass picture in green, its six frames advancing with the game's animation
- The network window's numbers and arrows keep your size, and hdui's arrows, while the window fades out (they are
  recognised by where they were, as the game stops drawing the window's background before them).
- The network window's contents sit in the middle of the window at a smaller size (they were a little low).

## 0.8.18

- The network arrows are one piece each, a rod running into a glass head, drawn by hdui in place of the game's head
  and shaft; while the game's arrows move (data sending), a soft light slides along the rod toward the head. The
  game's own arrow pieces on the sheet are left as they are (enlarged).
- The ellipsis after a shortened name meets the name (no gap) and is three round dots, smooth at any size.
- 33/50: the slash sits evenly between the raised and lowered numbers.
- Commas beside numbers ("3,215" for EXP) are the font's again (0.8.17's check for cut-off letters turned them away).
- "NEXTLevel" reads "NEXT Level": a capital after two capitals and before a small letter starts a word.
- "S 183" in the network window: a small space between a letter and the number after it.

## 0.8.17

- The network arrows: clean straight-sided glass heads; their rods keep the game's animation as a light pulse moving
  along them.
- 33/50: the fraction slash leans about 45 degrees, a little heavier, centred on the game's slash's ink.
- The cursor's folds across its middle are softer (the facets blend there).
- A letter the game cuts short at a window's edge (scrolling help text) is drawn as the game's piece, not taken for
  another letter.
- 1-bit-alpha sheets keep hard alpha edges (no specks around the gil coin); the target corner's glow stays in its rows.
- ASSETS.md: every graphic hdui replaces and how it is made.

## 0.8.16

(0.8.14 and 0.8.15 were test builds of the same work.)

- HUD pieces drawn again (`ui\hud.py`, `ui\cursor.py`), each sheet enlarged smoothly with the pieces hdui knows drawn
  over it from shapes fitted to the game's pixels:
  - the menu cursor's six frames, as glass: the facets' own colours (so its glint moves as the game's does), a bright
    rim inside the edge, soft folds and a hot glint; every frame where the game's starts (no hop as it animates)
  - the red flags beside the target window, as glass, and the white submenu triangles (red beside "Locked")
  - the network window's arrows: plain rods (no scrolling grooves) with glass heads
  - the HP/MP/TP bars' fill (a smooth gradient, no dither), their gold caps (shaded balls), the party MP bar (its
    two dark specks gone), the target window's red corner (a glowing line)
  - the compass: the game's own picture, its noise smoothed and its detail sharpened; its dot a shaded ball
- `tools\assetcheck.py`: each HD asset reduced to the game's size and scored against the game's (shape, alpha,
  colour), with a picture of the difference; `tools\fit_asset.py` fits a drawing's parameters to that score.
- The network window's title takes any text (letters, digits, punctuation, spaces; `/hdui nettitle My LS`, or a text
  box in the window); the title font has digits and punctuation for it.
- The network window's numbers keep their size while the window fades out (its box is kept a second after its
  background stops being drawn).
- 33/50: the slash is the numbers' font's own fraction slash, as bold as their digits.
- The ellipsis after a shortened party name: three periods a little smaller than the font's, closer together.
## 0.8.13

(0.8.12 was a test build of the same work.)

- 33/50 back where the game puts it; with the font's own characters its slash leans more, as a fraction's does.
- Menu labels: every letter of a stretch of the label font at one width (the game draws i, t and l narrower, which
  squeezed them: "Switch Target"); round letters (c, o, a, S) dip half as far below the baseline.
- With the font's own characters, the plus beside a number ("54 +4" in the status window) sits on the digits' middle.
- The ellipsis after a shortened party name: three periods apart enough that their outlines only meet, a little
  smaller (the font's own ran together into one bold blot).
- Damage numbers are drawn after the names, so a name no longer covers one: their draws are kept, with their
  states, and made when the scene ends.
- The network window: can be hidden (`/hdui netwindow off`), the Help window widened into its place; and given
  another title (`/hdui nettitle Distance`, or a choice in the window), set as closely as the game sets "Network".
  The Help window's text does not grow with it: the game draws only as much as fits its own width.
- The network window's numbers and arrows are found from this frame's window, not from the alpha they are drawn
  with or last frame's window, so they no longer jump while the window fades in or out; they are centred in it.
## 0.8.11

- With the font's own characters, a count the game draws as a staggered fraction (33/50 in the item list's title)
  is set on one line: both numbers on the slash's baseline. With Square Enix's shapes it stays the game's.

## 0.8.10

- Window type 1's silver trim as thick as the game's: a bright core as wide as its bright row, the glow over its dim
  rows.
- The marks down a window's sides at its corners are gone: the corner pieces' upright edges, which the game fades
  out down the sides. The game draws the same piece evenly as the box around a selected status icon, so the pack
  now carries a second copy without uprights, which the DLL binds only for draws whose vertex alpha fades across the
  quad (`faded:` in `tools\build_textures.py`). The status icon box keeps all four sides.
- The PlayOnline logo on the title sheet from a larger copy of it (`fonts\out\ref\playonline.png`, not committed),
  white with the game's dark edge.
## 0.8.9

(0.8.6 to 0.8.8 were test builds of the same work.)

- Window type 1 again: its pieces come in two formats (DXT1 and A1R5G5B5) and the windows in play were using the
  second, which 0.8.5 did not replace. Both are recreated now: thin silver lines with a soft glow, the faint side
  lines gone, the background stripes exact.
- The window title sheet's other pieces in HD (`ui\menu2fon_extras.py`): the job and race abbreviations, their
  digits, slash and brackets ("[BRD99/DNC55]Mit" in the search list) in Rockwell Bold; the rank letters and italic
  digits; the male and female signs; the four "Downloading data" dots. GEO and RUN, which sit on a second sheet,
  too. The PlayOnline logo stays the game's.
- A label the game draws in two runs ("Linkshell" then "2") keeps the game's gap when the first word is narrowed.
- An apostrophe the game draws as a raised comma ("San d'Oria") is the font's apostrophe, in the word.
- Crash fixes from the code review: the texture the game binds on stage 0 is held while hdui binds something in
  its place, and the menu canvas and its depth surface are held while stood in for (both could be freed by the game
  and then handed back to DXVK); unload rebinds a texture that is still alive.
- Faster: texture replacements are looked for on the menu canvas only (they are all menu art), and glyph lookups
  are remembered by rectangle.
- Settings are saved once a slider is let go, not every frame of a drag.
- `/hdui capture` keeps each capture in its own folder (`captures\<time>\`), with its textures.
- Removed: the unused whole-button drawing, `replay.exe`, `ui\abbrevs.py`.
## 0.8.5

- Window type 1 recreated rather than enlarged (`ui\window1.py`): its silver lines (along the top, through the
  titles and along the bottom) are a thin bright core with a soft glow instead of three thick texel rows; the faint
  lines down the sides, which faded out part way, are gone; the background stripes stay exact. `ui\lines.py` is
  folded in.

## 0.8.4

- `/hdui perf`: how long hdui's text layout, glyph lookups and texture replacements take per frame, against the
  whole frame

## 0.8.3

- Window type 1 in HD: the background's stripes exact at full resolution (no longer blurred into bands), and the
  frame's side lines crisp like the title lines (`ui\window1.py`)

## 0.8.2

- Window titles: each set as a whole word in the font's own spacing (kerning included), evenly fitted to the game's
  title width and centred on it; every letter at one slant (capitals were leaned back more than lowercase), no
  per-letter widths

## 0.8.0

- The menu font is Nimbus Sans L Bold Italic (URW): a Helvetica of regular width, squeezed to the game's, which
  matches the game's labels best
- Window titles: each letter centred where the game centres its own, so titles keep the game's spacing
- Removed the menu font option (bold or the nameplate font) and the button style option (classic or lit): menus use
  Nimbus, buttons the game's own shading in HD. The glyph atlas is back to 22 MB.

## 0.7.6

- The compass letters (N, E, W, S) in HD from Monotype Corsiva, each fitted to the game's letter (`ui\compass.py`)

## 0.7.5

- The true-proportions option is gone again (the Nameplate addon already fixes the 16:9 stretch)
- `build_all.ps1 -MenuFont <file>` builds the menu labels from another font (tried: Nimbus Sans L Bold Italic, a
  regular-width Helvetica squeezed to the game's width)

## 0.7.4

- `/hdui aspect true|game` (Names tab, "Name and number width"): names and damage numbers at their letters' own
  proportions (about 5% wider), or as wide as the game draws them (the default). A scan of captures
  (`tools\stretch.py`) found nothing else drawn stretched at 16:9.

## 0.7.3

- Menu buttons back to the game's own pieces (drawn from the HD texture): building them whole lost the pressed
  look and the game's layered shading. (The whole-button drawing stays in hdui, unused: a pack entry marked
  `text100:` turns it on.)
- Window titles take no label spacing: the spacing setting no longer squeezes them
- A held button or word is drawn under the states it was collected with (the last button of a menu, "Map", was
  drawn under the next draw's blending)
- `tools\stretch.py`: finds anything the game draws stretched in a capture; `replay_cap` takes `pills` and `smooth`.

## 0.7.2

- Menu buttons drawn by hdui: the pieces the game builds a button from are collected and the button drawn whole
  from one HD pill (its left end, its middle stretched, its right end), so every button has the same ends and no
  joins, whatever its width; its shadow likewise (under the whole button with `pills even`)
- Extra space between label letters gives way before the letters do: raising the spacing no longer makes the
  letters skinnier (a label may grow a little past the game's width; only if the font's own spacing does not fit is
  it narrowed)

## 0.7.1

- Words fitted to the game's width (titles, and labels in Square Enix's spacing) share the room evenly between
  their letters, instead of in proportion to each letter's width (no more "H elp", "S olo")

## 0.7.0

- Window titles drawn by hdui as text: each title letter the game draws is recognised, the title collected as a
  word and drawn again from HD letters (Rockwell Bold Italic) in its own glyph set, fitted to where the game puts
  it. No more per-letter boxes: no gaps, no clipping, even spacing in every window.
- The texture pack can mark a sheet as letters for hdui to draw (`text<N>:` in `tools\build_textures.py`)
- `boot.log` in the addon folder: each step of starting up and the first frames, to see where a crash happens

## 0.6.7

- `/hdui buttons classic|lit` (Menus tab, "Button style"): the game's own shading in HD (the default), or the lit
  button, now gentler: the left end lighter and no seam where the right end begins
- Window titles: each letter fitted to the box the game most often draws it from (`fonts\title_rects.py`, from
  captures), filling it as the game's letters do: no gaps ("S olo", "Netw ork"), no shrunken letters
- Menu words the game draws out of order ("Magic": M, g, i, a, c) stay one word ("M a gic" with tight spacing)
- Narrow letters widened to the game's keep the font's slant (the "i" leaned differently)

## 0.6.5

- Buttons redone as one lit object: a rod with round ends lit from the upper left (soft highlight, edges turning
  dark all round), in the game's own colours from dark to bright
- `/hdui pills even|game` (Menus tab, "Button shading"): the game draws each button see-through over a dark copy 2
  pixels down and right, so its top shows as a lighter band; "even" puts the shadow under the whole button
- Window titles: each letter's width fitted to its own space, so spacing follows the game's (no "Netw ork", no
  padded "o" in "Solo")

## 0.6.1

- Buttons: the bright band in the upper part blends into the rest of the gradient (no pill on a pill), and the
  round ends' highlight and shade are gentler
- Window titles: each letter leaves room in its cell for its soft dark edge (the S and o of "Solo" were cut)
- Window type 1's silver lines crisp at full resolution: their exact width, an anti-aliased edge, and a smooth
  shade across them instead of three steps (0.6.0 had blurred them)

## 0.6.0

- Buttons: one smooth shading over the whole pill (no vertical lines where the round ends begin, no banding), the
  game's own colours per channel (its hue shifts down the pill), and a monotone curve through the game's rows (no
  crease along the top)
- Window type 1's silver lines (the title line and the bottom line, and their corner pieces) drawn as soft glowing
  lines instead of three hard texel rows (`ui\lines.py`)
- Window titles: a thin soft rim behind each letter instead of the game's whole cell darkened (no dark blocks
  beside the first and last letters, no artifacts; even spacing)

## 0.5.9

- The menu buttons rebuilt in HD from a model measured on the game's own texture (`ui\buttons.py`): an exact capsule
  outline with its drop shadow, the game's vertical gradient (averaged over every straight stretch, so the
  compression's dither goes), and one lighting function over the surface's direction for body and round ends (the
  left highlight, the darker right end), fitted to every texel; no seams. Reduced back to the game's size, it agrees
  with the game's shape on 99% of texels and its shade within 5 levels.
- No dark seam down the middle of buttons when smoothed (pieces within their texture are clamped, not wrapped)
- Network panel: numbers and arrows centred in the window below its title; `/hdui netarrows off` hides the arrows
  and centres the numbers alone

## 0.5.8

- Menu art on the full-resolution menus is drawn smoothly, as the game's own stretch of its small menus did (the
  game magnifies it unfiltered and relied on that stretch, dithered shading included): the compass, frames, icons
  and buttons look as they should. /hdui smooth off shows every texel.
- Window titles: the line under a title fades into it again (the game's dark backing behind each letter is kept),
  and letters too big for their cell are made smaller rather than cut ("Solo")
- Network panel: only the green arrows scale with the numbers (the Commands window's red arrows and the frame's
  pieces no longer move), all about the panel's centre
- replay_cap plays a frame three times (what one frame learns, the next uses)

## 0.5.7

- The menu font back to 0.5.4's (the per-letter fit made letters blobby: their holes filled in; uneven lean)
- Window titles fixed: the font's own weight, each letter only widened to the game's and centred on it (even
  spacing), kept inside its own cell (no slivers of neighbouring letters), the sheet's glow pieces enlarged as the
  game samples them (no dark specks at the title lines)
- Stat numbers no longer glow: a number was drawn under the additive blending the game sets for the space after it
- Labels and buttons cover exactly the game's width in Square Enix's spacing, and never more in the font's (a
  label too wide for its room is narrowed)
- The network panel's arrows scale and move with its numbers, and hide with them

## 0.5.6

- Window titles in HD ("Status", "Network", "Help", "Say"...): the game's title letter sheet redrawn at 4x from
  Rockwell Bold Italic, each letter fitted to the game's pixels, and drawn in place of the game's
- HD replacements for any game texture (`hdui_textures.bin`): named by size, format and a hash of its pixels,
  drawn smoothly from a full mip chain; GetTexture still answers with the game's own. Native tests for it.

## 0.5.5

- The menu font fitted to the game's own pixels, glyph by glyph (width, weight, position; `fonts\fit_small.py`,
  scored against the game, with a comparison sheet): heavier and more upright, as the game's labels are
- Separate spacing for labels and buttons (`/hdui labelspacing`) and for names and numbers in menus
  (`/hdui menuspacing`): the party names can be spaced out while "Blue Mage" and the buttons are not
- The party list's "…" in the nameplate font, as tight as the game's; the clock's colon centred between the digits;
  a space the game draws with another blend mode no longer splits "Level 63"
- The network panel's numbers can be made smaller (`/hdui netsize`) or hidden (`/hdui nettext off`)
- Fixed: the menu canvas could go unfound (menus not in HD) when the game made it at the address of a texture
  ruled out before, e.g. after a device reset; one native test in four failed because of it
- Button-label shadows soft only on labels (a faint number no longer glows)
- For working on hdui with the game open: captures save every texture they use, `replay_cap.exe` draws a capture
  with those textures, and the addon runs /hdui commands written to `remote.txt` (`tools\remote.ps1`)

## 0.5.3

- Menu text stays whole: around every menu letter the game turns blending off and on again, and each of those
  ended the word, so every letter was laid out on its own (the cause of "Zofij a", "Ninj a", the stray comma and
  +, letters running into each other, and the extra-space slider doing nothing). A state change now only ends a word
  if it is still in effect at the next letter, and a word is always drawn under the states it was collected with.
- Menu labels grow at most a tenth past the room the game gave them, so they stay in their buttons
- A word break where the game squeezed a label ("Master Levels")
- replay_cap.exe skips the game's own vertex declarations (it crashed on a real capture)

## 0.5.2

- `/hdui capture` records one frame of everything the game draws; `replay_cap.exe` draws it again through hdui
  offline, pixel for pixel, so a problem seen in game can be looked at and fixed against the same screen
- The frame log and the capture say what ended each run of letters

## 0.5.1

- Menu words are laid out with the font's own advances and kerning: in Square Enix's spacing each word is then
  fitted into exactly the width the game gave it (no more "M a ge"); in the font's spacing the extra-space slider
  works for menus (it was being undone for nearly all menu text)
- Commas, colons and brackets beside numbers drawn in the numbers' font (only Square Enix's +, / and dash keep the
  game's shape)
- The nameplate-font option matches the party list's names: same weight, outline and width
- Button label shadows lighter

## 0.5.0

A polishing pass on the menu font:

- Letters drawn at one scale and weight for the whole font, each centred where the game puts it (no more letters
  each stretched their own way); wide letters narrowed to fit, so an M no longer runs into the next letter
- Helvetica Condensed Bold Oblique for the menu font, a little bolder, to match the game's weight
- A menu font setting: bold (as the game's), or the nameplate font everywhere for one even look
- "Menu symbols" (was "Menu letter shapes") now changes exactly what differs: the +, / and dash, Square Enix's
  (tall, flat, long) or the font's (a square +)
- Button labels' shadows drawn soft, so a label sits in its button as it did before
- The "…" in party names (it was drawn from the wrong glyph), the comma in EXP and gil amounts
- Damage numbers stay in front of names when names are kept readable near walls
- The settings window: each tab says what it covers, "HD fonts" moved to General, clearer tooltips, and the Menus
  tab says when "Menus at full resolution" is off

## 0.4.0

- The small menu font in HD: menu buttons, status labels (STR, HP...), the clock and map grid, the network panel,
  slashes, the green +, brackets, dashes, colons and %. Each glyph is found by the rectangle the game draws around it.
- A choice of letter shapes for it (`/hdui glyphs game|natural`, Menus tab): Square Enix's own shapes redrawn in HD
  (the tall +), or the font's (a square +; punctuation beside numbers drawn in the numbers' font)
- Menu text spacing works: menu text is gathered by line even where the game overlaps letters, leaves a gap for a
  space or draws a number from the right. Numbers stay right-aligned; squeezed button labels stay in their button.
- Digits share one baseline (the 6 in 1163 no longer sits higher)
- `replay.exe` draws a logged menu frame through hdui into an image, to check menus without the game

## 0.3.1

Fixes from a code review, each with a test:

- Loading hdui again after another addon had hooked the game's graphics after it no longer loops forever (a stack
  overflow); hdui picks up where it was. Unloading in that case says so.
- The game's font sheet is held while hdui draws its HD copy in its place, so its address cannot be reused
- After a device reset (alt-tab, window size), the new back buffer size is used and held draws are dropped cleanly
- GetTexture hands the game back its own sheet; state blocks no longer leave hdui's idea of the bound texture behind
- Menu text gets no depth nudge or depth-off; an icon before punctuation keeps its own alpha test
- The full-screen menu composite is never held back as an icon
- Each name is drawn in two draw calls (outlines, then fills) instead of two per letter
- Atlas files with impossible values are refused instead of drawing nothing
- The frame log reads exactly the vertices a draw uses
- The native tests also run on the game's own DXVK; new tests for chaining, Reset, long runs and bad files

## 0.3.0

- A settings window: `/hdui` opens it, with a tab each for general settings, names, damage numbers and menus, a
  "Square Enix's look" preset and a defaults button; every change applies at once and is saved
- Messages in the chat log are plain sentences (what changed, what is in HD, why something could not start)
- `/hdui status`, `/hdui help`, `/hdui sqex`, `/hdui reset`; `/hdui <setting>` without a value says what it is now
- The addon is split into a settings model, the window and the entry point; the model and the window have offline
  tests (LuaJIT, with stand-ins for the DLL and for imgui), run by the build with the native tests

## 0.2.0

- Menus, chat and the party list drawn at 4x (the menu canvas is redrawn at full resolution); `/hdui canvas on|off`
- Text on the menus gets the HD sheet and relayout too, left-aligned, with its own spacing (`/hdui menuspacing`)
- Uninstall leaves other hooks intact: if something hooked the device after hdui, it passes through instead

## 0.1.0

First version.

- Nameplates: the game's font sheet is swapped for a 4x copy while the 3D scene is drawn; each name is laid out
  again from a glyph atlas (font spacing with kerning and tracking, or Square Enix's), outlines first, unclipped
- Damage numbers: their own glyph set (gradient fill, thin outline) with separate spacing and size
- Icons drawn beside a name move with it
- Depth nudge so names clipping into a nearby wall stay readable
- Size option that grows names upward from their baseline
- Menus keep the original sheet (they are drawn on a small canvas)
