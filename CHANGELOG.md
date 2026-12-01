# Changelog

## Unreleased

- Button shading "even" now also takes away the light, see-through rim along the top and left of menu buttons (the title and character screens', and in game), most visible over a bright background; it works alongside portfix's own fix.
- The README's Works with says portfix runs alongside xihdui, and that their button rim fixes work together.
- For contributors: ASSETS.md says xihdui carries its own crests for five nations, and fuzzyren's flags are the player's own option.
- For contributors: ASSETS.md names the map pieces as they are: the player's red ball, the blue dot (players), the Wide Scan arrow's frames; the small red dot is checked too.
- The title and character screens' buttons sit evenly: each the same way on its shadow, as evenly spaced as the shadows (the game puts the buttons on whole pixels, so each sat a different way), with no dark edge along their tops and left sides; the chosen one stands out from the rest.
- Their round ends drawn as lit balls fitted to the game's own, as the round menu button is (they read as flat half-discs), one smooth shape with the middle.
- Each button's word on the button's middle, at any letter spacing (the game's sat a little right).
- The title and character screens' buttons: no seams where the game joins a button's three pieces (the middle shaded the same all the way across).
- The agreement screen's Accept and Decline: each its own button (they share a row, and were taken for one), so their words stay on them as the cursor moves between them.
- For contributors: ASSETS.md's "How AI was used" reads on its own (no "below").
- For contributors: ASSETS.md's "How AI was used" says where the credits are (no "below").
- For contributors: ASSETS.md's "How AI was used" points to the tier table for credits.
- The chosen title or character screen button stands out by a deeper shadow, not by moving: when the game turns a hover on and off as the mouse nears a button's edge, it no longer jumps.
- The chosen title or character screen button pops up again on hover, its word with it as in the game; the words no longer jitter on a hovered button (their centring, a frame behind the game's own movement, is taken out).
- The title and character screens' button words on their buttons' middles again, steadily: each button's word gets one nudge, held, so it pops with its button as in the game and never jitters (any letter spacing).
- The title and character screens' button words back where the game puts them: the centring of 0.18.1.15 is taken out (it was seen to settle as each menu appeared).
- The update check costs a frame almost nothing once it is done: whether the release it found is newer than yours is worked out once, when it is read or found, not every frame, and whether you are in game is asked only while there is something to say (about 2 microseconds less a frame, in each of the suite's addons).
- The male and female signs drawn again: on the character list traced from the game's brush strokes at their true weight, with the race names' own outline; on the window titles the same two made smaller (they were Segoe UI's).
- Settings, Ashita windows: a System button beside the size slider makes the size follow your system's own display
  scale (on Windows: Settings, Display, Scale), also after a restart or on another monitor, through imguiscale's
  `/imguiscale system` (imguiscale 1.5.0.6 or later). Moving the slider sets a size of your own again.
- The submenu triangles drawn again: smooth, slightly rounded corners, one even white as the buttons' letters (no stripe at the back, no dark edge). With the button shading even they are solid over their shadows (the game adds them, so the shadow showed through), and the shadow is soft and near, as the letters' are.
- The README says plainly what is not HD yet (the status icons, the campaign map, the pieces only enlarged), and has a Fonts section: the free fonts it comes with, how close they are, the fonts its look was made with (some commercial), the three parts that keep the game's letters without theirs, licences, and adding a font later.
- For contributors: `tools/asset_issues.py` writes a GitHub issue for each piece of art to redo (the bundled rows one an icon, with each one's size and cell), the `gh` commands to post them and the pinned issue's body; it posts nothing.
- The second row of the days' balls (Lightsday to Lightningday) as large as their cells allow, near the first row's size (they were drawn smaller).
- The map's arrowheads drawn again as the menu cursor's head is (a cut gem pointing down), each lit as the game's: the player's still opaque in the ball's red, and the Wide Scan tracking arrow's frames.
- The build finds ximap's newest DLL whatever its version looks like (a test build named ximap-0.31.0.5.3 stopped the replay gate).
- For contributors: releases are made on GitHub (Actions, "prepare release"), from main, when the maintainer decides:
  the `changes/` files are gathered into the changelog then, and the version set then. A change or a pull request no
  longer touches the version or CHANGELOG.md (a pull request that does is refused); a test build's fourth number
  (0.18.1.7) comes from git when it is built (`tools/xiver.py build`). The replay gate's pass is recorded in
  `tools/gate-stamp.txt`, and a release needs it to be main's code (docs/RELEASING.md).
- For contributors: a work copy made before this: merge main into it before `tools/work.py land`, so the landing runs
  the new `work.py`.
- Where the addon's folder can't be listed, the DLLs of builds up to .999 after the release are removed (up to .199).

## 0.18.1 (2026-11-30)

- The first release published on GitHub: a preview, for testing, and reports are what it is for. What it does is in the
  README ("What you get"); the changes before it are in the sections below (0.18.0 was not published).
- On Ashita, `/xh build` froze the game for good: Ashita's own hook of starting a program waited on the game's window
  while the game waited on the addon. The DLL now starts the build's window from a thread of its own, so the game never
  waits for it; if the window hasn't opened after 15 seconds, xihdui says so once and tells you to run build.cmd in the
  addon folder.
- `/xh build`'s window no longer stops to ask about fonts, out of sight behind the game, when a part of the fonts has no
  saved choice yet (one added since your last build): it takes the recommended font, as Enter there did, and says so.
  build.cmd in the addon folder still asks, and `build.cmd --fonts ask` chooses them all again.
- The Status window's EXP bar caps are solid again, as the game's: they were drawn mostly see-through.
- The update check sees pre-releases: it asked GitHub for the latest full release only, and the suite's releases are
  published as pre-releases, so it never told anyone of one. It now asks for the list and takes the highest version.
- On Windower, `//xh help` no longer offers a settings window, `//xh update` or a copy on the clipboard, none of which
  Windower has: `//xh` lists the settings, and `//xh report` saves report.txt.
- The README, TECHNICAL.md and docs say what `/xh build` does now (no font question; the window started by the DLL),
  cover Windower (its commands, its uninstall), count three fonts with no free one, and say to push a release tag on
  its own.
- On Ashita, xihdui hooks the game's graphics, makes and lets go of its pictures, and switches on and off only on the
  thread that draws: Ashita runs an addon's load, unload and commands on another thread while the game draws, which
  could crash the game while xihdui loaded, unloaded or took a command such as `/xh off`. Now the load is made at the
  first frame after it, each `/xh` command at the next frame (its reply a frame later), and the unload by the DLL once
  that frame is shown. The same fault crashed the game on Windower, fixed there in 0.17.7.
- The "Downloading data..." marks dim on both sides together, at the game's own pace (each mark 133 ms, a 0.67 s cycle)
  at any frame rate. The left side had followed the game's count of frames, so with TrueFPS (or Windower at 60) it ran
  up to five times too fast and out of step with the right.
- A capture notes each frame's time (`F <ms>`), so an animation's real pace can be read from it.

## 0.18.0 (2026-11-29)

- Not published: held for testing, and released as 0.18.1.
- For contributors: a landing no longer makes a version. It adds its lines under "## Unreleased" and raises the build number (0.17.20.1 after 0.17.20); `tools/work.py release` makes a release from what has landed. See docs/RELEASING.md.
- For contributors: a pushed release tag makes the GitHub release (`.github/workflows/release.yml`, the same in every
  xirefined repo, kept so by `tools/suite.py`): the zips packed on GitHub by `tools/release.sh`, their SHA-256 and the
  changelog section as notes, marked pre-release. `tools/release.sh` packs only a release.
- For contributors: TECHNICAL.md describes the release flow as it is (build numbers, `work.py release`, both zips, the
  GitHub workflow); the README's troubleshooting quotes xihdui's own messages.
- For contributors: no Python warnings from the tools on Python 3.12 (backslashes in four files' strings doubled; the
  strings are the same).

## 0.17.20 (2026-11-29)

- Config's keyboard tooltip: "space" on its key is HD. Its small letters come from the text-input sheet's grid, drawn from rectangles that start where each letter does. Those weren't recognised, so the game's own were left. The grid's last row is a texel lower than its step put it, so its letters now sit on the same baseline as the row above. A new gate case covers the key on its own: in the whole tooltip the change was too small for the gate to see.
- Letters on a key (the software keyboard's, the tooltip's "space") no longer get the soft shadow xihdui draws under the macro book's labels. The game draws its own shadow there or none, and the second one stood out below the word.
- The software keyboard's key letters are 85% of the game's size and centred on the ball itself, which sits half a texel left of its picture's middle and three quarters of a texel up. Before, they were the game's size and centred on the picture, so they looked too big and sat right and low. New look constants KEY_SIZE, KEY_DX, KEY_DY and KEY_LINE (`/xh tune`) set their size, where their middle is, and whether they share one baseline.

## 0.17.19 (2026-11-29)

- The update check, the bug-report message and every link now point at the addon's home on GitHub, github.com/xirefined/xihdui.

## 0.17.18 (2026-11-29)

- The chat log's auto-translate brackets lit as the game's: one highlight where the game's is, in the ball's own colour, and the red ball lit along its right edge, so the closing bracket is as thick as the opening one; both as thick as the game's.

## 0.17.17 (2026-11-29)

- The round button (the chat log's - and +, the software keyboard's keys, the title screen's config buttons) is drawn as a lit ball, fitted to the game's own round button: bright at the upper left, shaded toward the lower right, its edge round all the way. Before, it took the long buttons' lighting, which flattened its top. The long buttons are unchanged.

## 0.17.16 (2026-11-29)

- The red triangles beside "Locked" (the Target window) in the shape of the one after "Storage Options", with its black outline; their red fades from the game's at the bottom to the word's at the top.

## 0.17.15 (2026-11-29)

- The red flags beside the window titles and the Target window cut as gems, as the menu cursor is: two faces meeting at a ridge, the game's own reds, a thin sharp light along the ridge, edges lit as glass and a thin even border.

## 0.17.14 (2026-11-29)

- Windower: //xh uiscale keeps the UI scale for the next start too, as the UI scale of the profile the game was started with in Windower's settings.xml (that one value only; the file is copied first to settings.xml.xihdui-bak).
- For contributors: tools\native.py keeps Windower's DLL with the rest of the build (build_all -Windower found none when the build was taken from before).

## 0.17.13 (2026-11-29)

- One menu cursor: the glass gem with the sweeping sheen is the only one now, and the Menu cursor setting (`cursorstyle`) is gone. A `cursorstyle` line left in xihdui.cfg is ignored.

## 0.17.12 (2026-11-29)

- README: the suite's load lines list xihdui on Windower too.

## 0.17.11 (2026-11-29)

- xihdui for Windower 4 can be installed: xihdui-<version>-windower.zip, extracted into the Windower folder, then build.cmd and //lua load xihdui (README: On Windower). The build finds Windower's addons\xihdui too.
- For contributors: windower/MANIFEST lists the files Windower gets; fonts\build_all.ps1 -Windower <folder> installs them; the release packs and tests both zips (tools\release_test.ps1 -Windower).

## 0.17.10 (2026-11-29)

- The menu cursor's crystal style: its light is now one sheen sweeping up the stone, as the game's does, stepping evenly from frame to frame and gone past it on the game's dark frame; its highlights the game's own cream rather than white, nearer the game's colours. (The Blender light it used before is gone.)

## 0.17.9 (2026-11-29)

- Windower: xihdui's hooks go under ximap's, as on Ashita (they went above when xihdui loaded after ximap), and its shared state says its version (it said "windower").

## 0.17.8 (2026-11-29)

- The README in the suite's shared layout (What you get, Requirements, Install, Update, Commands, Settings, Works with, Troubleshooting, Uninstall, Contributing, Credits and licence), with a link to docs/PROTOCOL.md for contributors.

## 0.17.7 (2026-11-29)

- The addon is split for a Windower build to come: what xihdui does is in xh_app.lua (plain Lua, the same on any loader), Ashita's side in xh_host_ashita.lua. Nothing changes in game.
- The DLL can make the few Windows calls the addon needs (this process, the registry, the window's size, the build's window), for a loader whose Lua cannot make them itself.
- A Windower 4 build of xihdui is under way: its entry and side (windower\xihdui), and the DLL as Windower's Lua module (xihdui-<version>-windower.dll). Not released yet.
- Nameplate icons (the "?" and the rest) are drawn as wide as their picture for the height the game gives them. Without Ashita's Nameplate plugin (on Windower) the game stretched them to 16:9; on Ashita nothing changes.
- Reloading xihdui while the game is drawing (as Windower runs a reload) no longer crashes: a hook it has given back passes calls on instead of calling nothing.
- xihdui's own textures are never left bound as a frame ends: what saves the device's state behind its hooks (Windower) no longer keeps one that is later freed (a crash a few frames after loading or reloading on Windower).
- On Windower, every call xihdui's Lua makes into its DLL is made on the game's render thread (Windower runs addons' Lua on a thread of its own): xihdui's textures made from that thread broke DXVK's list of mapped textures, and the game crashed a few frames after xihdui loaded, about every second time.
- Research commands: /xh canvaslog [frames] (up to 600), /xh canvas on | off (the 4x menu canvas, until reloaded); a chain.log file in the addon folder traces each install and uninstall.

## 0.17.6 (2026-11-29)

- `docs/PROTOCOL.md`: how the suite's mods work together, written down: the hook chain, the shared state block, the HD files ximap reads, the screen-shape and target-distance exports, and which versions work together.
- The suite's shared DLL code in two files, `dll/xi_chain.c` (the hook chain) and `dll/xi_find.h` (finding the game's code and its Direct3D device), xihdui's the master copy, kept the same in the other DLLs by `tools/suite.py`. xihdui uses them itself; its code finder no longer has a limit on a pattern's length.

## 0.17.5 (2026-11-29)

- The menu cursor's crystal style redrawn: a cut glass gem on the game's own outline (narrower than before, its corners fitted to the game's six frames), its facets reaching a thin even border, a ridge down the head and a + on the tail; each facet takes the game's colour frame by frame, so it animates as the game's does, with the light of the same gem modelled and rendered in Blender (`ui/blender_cursor.py`, its picture `ui/art/cursor_light.png` shipped ready-made).

## 0.17.4 (2026-11-29)

- README: the suite's load lines say xiwide runs on Windower too.

## 0.17.3 (2026-11-29)

- tests/lua51_check.lua, the suite's one Lua 5.1 check (Windower files in plain Lua 5.1, nothing of Ashita's), run by the tests and kept the same in every addon by tools/suite.py, which also makes the shared tests a repo lacks.

## 0.17.2 (2026-11-29)

- xh_shapes(what): 1 while xihdui itself gives "title" (the title screen's pictures) or "glyphs" (text in its letters' own proportions) its true shape, for xiwide to leave that to it.
- The suite's shared files and the README load block include xiwide; tools/suite.py sync also writes the README load block from the suite's snippet.

## 0.17.1 (2026-11-29)

- An icon beside a name is kept inside its own cell of the HD picture: drawn between pixels, its edge no longer picks up the icon beside it on the sheet (the nameplate's "?" had a thin dark line from the Windurst crest). Only see-through edges move in, by as far as smoothing reaches at the size drawn; the picture keeps its size and place. /xh tune ICON_EDGE 0 draws them as before.

## 0.17.0 (2026-11-29)

- One name throughout: the command is /xh (or /xihdui), and the internal prefix is xh_: the DLL's exports (xh_*), the shared state (Local\xh_state_<pid>, xh_state_t), the HD files (xh_textures.bin, xh_glyphs.bin, xh_sheet*), the source folder dll/xh and the addon's xh_core.lua and xh_ui.lua. Addons that call xihdui (ximap, xirange, xiperf) need their versions made for these names.
- The replayer's option for the game's own drawing is noxihdui=1, and it reads ximap's exports by their xm_ names only.
- Captures begin "# xihdui capture"; the shared captures were given that first line.
- tools/work.py's check for what a shell edit leaves behind follows a renamed file to its old path, so only its own new lines are looked at.

## 0.16.102 (2026-11-29)

- The replayer finds ximap's exports by their xm_ names (ximap 0.30.8 and later).

## 0.16.101 (2026-11-29)

- The remote control (for working on xihdui with the game open) runs only where the addon's remote folder exists: a player's install has none, and tools/remote.ps1 makes it.
- xihdui's own name in what players see (the Help line's setting, an error message).
- The README's load instructions are the suite's shared block, and tools/suite.py check names any of the six READMEs whose block differs or is missing.

## 0.16.100 (2026-11-29)

- The "Downloading data..." marks dim at the game's own pace again (30 steps a second, a 0.67 s cycle); they had been twice that.

## 0.16.99 (2026-11-29)

- The Ballista scoreboard's right crest also follows a long score that runs past where the game puts the crest ("100 -99").

## 0.16.98 (2026-11-29)

- The Ballista scoreboard: the score's dash in the numbers' font, centred between them; the right team crest as far from the score as the left one; the Petra count on its stone's middle.

## 0.16.97 (2026-11-29)

- The plain balls (nameplate icons, and the small icon sheet's) in HD: the pale stone ball, the white ball and bead, and the white ball with the GM sign's red triangle, as soft shaded balls.

## 0.16.96 (2026-11-29)

- The small nameplate icons drawn as the large ones: the red status ball, the wakaba mark, the GM sign, the M globe and the linkpearl use their HD pictures; the rest (the bazaar sack, the shields, ...) their large cell made small, on both icon sheets.

## 0.16.95 (2026-11-29)

- The tan, silver and gold flags (nameplate icons) drawn anew as cloth in the wind: smooth curves, an even gap from round-ended poles, shaded along their folds.

## 0.16.94 (2026-11-29)

- The warning triangle's round corners are whole: they reached the edge of the part of its texture the game draws, and were cut flat there. The triangle sits a little in from that edge, and its corners keep their curve.

## 0.16.93 (2026-11-29)

- The red and blue banners (nameplate team marks, both sizes, and the small icon sheet's) drawn anew: flat, the emblem's outline as smooth curves, the game's colours.

## 0.16.92 (2026-11-29)

- Reloading xihdui several times in a row with ximap loaded no longer freezes the game: a hook of xihdui's left in the game's chain by an unload is used where it is, never placed again under ximap's (it was told to call itself).

## 0.16.91 (2026-11-28)

- Two replay gate cases from a capture tour of the test server's menus: the map's marker balls, the player's arrowhead and the Square Enix ball over a GM's name (tour_map), and the equipment menu's coloured balls (tour_equipment). tools/coverage.py reads the gate's regions at their own scale (it had read them at the screen's width, and reported a case's region as off its subject when it was not).

## 0.16.90 (2026-11-28)

- tools/coverage.py --captures takes a capture tour's list, and suggests the fewest cases that cover the most (named after the tour's scenes).

## 0.16.89 (2026-11-28)

- tools/coverage.py: which of the registry's pieces the replay gate covers (drawn inside a region a case compares), which cases' regions show no replaced picture, and which captures show the uncovered ones, with the newcase command for each.

## 0.16.88 (2026-11-28)

- The review page has a second view, the Catalogue: every texture xihdui replaces, the game's beside the HD picture, with what it is and the pieces checked on it with their scores, filtered by a word. python tools/review.py --portal opens the page even when nothing waits to be decided.

## 0.16.87 (2026-11-28)

- tools\remote.ps1 gives a game reloading xihdui a few seconds to come back before saying it is not open.

## 0.16.86 (2026-11-28)

- work.py land refuses what a shell edit can leave in a change unseen: a carriage return or another control character in a line, a tab in a file that had none, line endings turned to CRLF, a C string cut at a line's end.

## 0.16.85 (2026-11-28)

- The nameplates' chest rendered anew from the game's own chest model, at the game's icon's angle.

## 0.16.84 (2026-11-28)

- tools/texture_table.py: which HD picture stands for which game texture, every pair in its packing order with what it is; the build's steps say which they made. xh_textures.bin is unchanged. fonts/out/xh_textures.txt now writes a pair with two marks (keep:tabs) whole.

## 0.16.83 (2026-11-28)

- The DLL is the same bytes whenever its source is (its image base fixed; the linker had picked one from the build's temporary folder), so a release can be checked against its source and the replay gate's remembered replays hold across builds.
- dll\ keeps the newest 12 DLLs and their debugging twins; older ones are deleted after a build (any version is built again from its commit).
- build_all.ps1 -Reload reloads xihdui in every open game (tools\remote.ps1 -Game all).

## 0.16.82 (2026-11-28)

- tools/capfile.py reads a capture once for every tool (probe, sweep, stretch, textures, crashmap and newcase use it), with the game folder, the newest DLL and the HD files; their output is unchanged.

## 0.16.81 (2026-11-28)

- Look constants tried without a build: dll\xh\tune.c holds thirteen (the labels' spacing on tabs, icons and equipment slots, the view hint's key, the title buttons' ends, the music ring's dots). /xh tune lists them, /xh tune NAME value sets one at once (kept in tune.txt in the addon folder, read when xihdui loads), /xh tune reset puts them back. The replayer takes tune=NAME:value, so tools/sweep.py tries them without compiling.

## 0.16.80 (2026-11-28)

- tools\remote.ps1 names the right version (0.16.79) when the open xihdui is too old for its own remote file.

## 0.16.79 (2026-11-28)

- Each game takes remote commands from its own file (remote\<process id>.in), and says who it is beside it (retail or a private server, its character): with the retail game and a test server's both open, tools\remote.ps1 sends a command only to the one named (-Game retail, -Game private or a process id), and refuses when it is not clear which. -Games lists them.

## 0.16.78 (2026-11-28)

- The nameplates' sakura petal, snowflake and moon drawn anew as clean flat shapes.

## 0.16.77 (2026-11-28)

- The nameplates' red status ball drawn anew, flat, as the Friend List's other status icons.

## 0.16.76 (2026-11-28)

- tools/crashmap.py: a crash report's xihdui addresses as functions and source lines. Each build also makes the DLL's twin with debugging information (dll/debug/); an older version's is built again from its commit.

## 0.16.75 (2026-11-28)

- tools/sweep.py: a tuning sheet: the DLL compiled with other values for a constant (or several), one capture replayed with each, the same cut of each side by side. tools/probe.py uses the main folder's replayer where a work copy has not built one.

## 0.16.74 (2026-11-28)

- tools/probe.py: what is drawn at a spot of a capture (by label, point or box): the game texture and cell, the HD picture in its place, the pieces checked there and their scores, and the spot replayed three ways on one sheet. The build lists which picture stands for which texture (fonts/out/xh_textures.txt).

## 0.16.73 (2026-11-28)

- Maintainer tools: `work.py land` stops unless it commits as main's commits do (`--as-me` to commit as yourself).

## 0.16.72 (2026-11-28)

- The wakaba mark (the trial player's nameplate icon) drawn anew: the standard mark, flat, at the game's angle.

## 0.16.71 (2026-11-28)

- The equipment screen's slot labels (Ammo, Range, Hands, Ring 1, ...): all one size and spacing, as close as their letters go without touching, each in the middle of its square (Ear 1 and Ring 1 with their numbers, as small as their words).

## 0.16.70 (2026-11-28)

- The M globe (a nameplate icon) rendered in Blender: Natural Earth's land on a ball, a white M in the compass letters' font.

## 0.16.69 (2026-11-28)

- The Linkpearl item's icon in HD (in your item lists, and large beside its description), the same pearl as by names, in
  your linkshell's colour.

## 0.16.68 (2026-11-28)

- A crash fixed: after `/addon reload xihdui` the game could crash (a texture the game gave no memory for when read).

## 0.16.67 (2026-11-28)

- The Return button's arrow (the delivery box) in HD: clean, in the game's cyan.

## 0.16.66 (2026-11-28)

- The two arrows (a nameplate icon) drawn anew: two clean arrows in the "!" orbs' glass, rendered in Blender.

## 0.16.65 (2026-11-28)

- Aht Urhgan's flag in HD without any download, from a scan of the printed flag, in the Profile.

## 0.16.64 (2026-11-25)

- The gil coin in the trade box (beside its amount) is the Gil item's icon too, as beside "Current Gil".

## 0.16.63 (2026-11-25)

- The triangle before "more..." in the search results (and wherever else the game draws it) in HD, as the one after "Storage Options".

## 0.16.62 (2026-11-25)

- The warning triangle (as at log in) without the black block round it: PlayOnline's picture's soft shadow left out.

## 0.16.61 (2026-11-25)

- The Square Enix ball: no dark bump beside it (the next icon's edge no longer bleeds in).

## 0.16.60 (2026-11-25)

- The nameplates' blue sphere from PlayOnline now really used (0.16.59 built it but kept the game's).

## 0.16.59 (2026-11-25)

- The nameplates' blue sphere made from PlayOnline's own sphere (its wallpaper's), and the warning triangle from PlayOnline's, both read from your PlayOnline.

## 0.16.58 (2026-11-25)

- The nations' flags in HD without any download: Bastok's and Windurst's drawn anew, Jeuno's and San d'Oria's from the printed game
  manual, in the Profile and by names. Your own flag pictures (fuzzyren's) are still used first where you have them.

## 0.16.57 (2026-11-25)

- The Square Enix ball redrawn: the logo's E, as it is, in a grey glass ball rendered in Blender.

## 0.16.56 (2026-11-25)

- The Friend List's status pictures in PlayOnline's proportions: a thinner ring, a larger face, the page rounder.

## 0.16.55 (2026-11-25)

- The menus' small blue round icons (the Friend List's To List, Messages, Online Stat. and nine more) twice as sharp: PlayOnline's own copies, read from your PlayOnline.

## 0.16.54 (2026-11-25)

- The Friend List's online status pictures (Online, Away, Invisible, the page) in HD, flat as the game's.
- The nameplates' Away icon (three dots) drawn flat, from the same drawing (it was a ball).
- The DLL takes up to 256 replaced textures (it was 64, and 63 were used).
- A label under an icon (the Friend List's Online, Away, Invisible) centred on it in any font and spacing (it grew to the right).

## 0.16.53 (2026-11-25)

- The nameplates' yellow star drawn anew: flat, even points and sides, its gold shaded as the game's.

## 0.16.52 (2026-11-25)

- The "!" orbs' glass rendered anew: the light lies along the edge and melts inward, with no ring round it, and the "!" sits behind the glass's sheen.
- docs/BLENDER_ICONS.md: how the icons made in Blender are made, changed and added to; ui/render_icons.ps1 renders them all.

## 0.16.51 (2026-11-25)

- Building the HD files no longer stops for want of a file the release left out; icons beside an enlarged name stay level with it at every icon size.
- A person's picture can replace the window stripes, trim, corners and sides, the PlayOnline letters, the security token and the triangles, as it could the rest.
- `/xh update` says why a check failed (no connection, timed out), not "none published".
- On windows under 800x600, the UI scale goes no higher than the game can follow.
- `/xh report` lists xikeys.

## 0.16.50 (2026-11-25)

- The new adventurer's question mark modelled and rendered in Blender, its light the other redrawn icons'.

## 0.16.49 (2026-11-25)

- The green and red "!" icons modelled and rendered in Blender: a ball of real glass, lit more closely to the game's, the "!" a solid inside it.

## 0.16.48 (2026-11-25)

- README: where to load xihdui in the Ashita script (right after `/load addons`), so the title screen never shows the game's logo first.

## 0.16.47 (2026-11-25)

- The linkpearl by a name is a pearl: a round 3D ball in mother-of-pearl with a matching pair of hooks, in place of the game's enlarged. It takes
  the linkshell's colour as before.

## 0.16.46 (2026-11-25)

- The blue "i" icon beside names modelled and rendered in Blender, in the same scene as the three dots.

## 0.16.45 (2026-11-25)

- The title screen's copyright line in HD, in its own font (Arial Black, which comes with Windows; without it, the game's).

## 0.16.44 (2026-11-25)

- The three blue dots icon beside names drawn again: a ball with three dimples, modelled and rendered in Blender.

## 0.16.43 (2026-11-25)

- The title screen's banners, with the two added, as far from the top of the screen as from the bottom line's window, at any UI scale.

## 0.16.42 (2026-11-25)

- The HD expansion banners also show when the game's textures are loaded uncompressed (xiperf's switch).

## 0.16.41 (2026-11-25)

- The blue "i" icon beside names drawn again, in the new adventurer's question mark's style.

## 0.16.40 (2026-11-25)

- The title screen's expansion banners in HD, their logos at one size and centred; the three Abyssea ones one picture.
- Two more under them, for Rhapsodies of Vana'diel and The Voracious Resurgence, when the game's version has them (Settings, Menus:
  on or off); the column is then centred above the bottom line.

## 0.16.39 (2026-11-25)

- Documentation updated.

## Earlier versions

Earlier changes are in the git history. Current features: [docs/features.md](docs/features.md).
