# hdui

HD text and interface for FINAL FANTASY XI on Ashita v4: nameplates, damage numbers, menus, windows, the HUD and
the title screens drawn again at full resolution, instead of the game's low-resolution art stretched to the screen.
No game files are changed; everything happens at draw time.

## Features

- Nameplates and damage numbers redrawn from an HD glyph atlas, with outlines that never clip; names stay readable
  when they clip into a nearby wall, without showing through buildings
- Spacing: the font's own (advance widths and kerning, plus adjustable extra space) or Square Enix's original
- Menus drawn on a 4x canvas at full resolution: labels, window titles, buttons, the cursor, bars, scroll bars, the
  compass and the HUD's art in HD
- The big font (the chat log, the Help line, Japanese included) redrawn at 2x from the game's own fonts
  (Latin from Nimbus Sans L Condensed Bold, Japanese from Rodin DB: FOT-Rodin Pro DB must be installed to build)
- The Help line (and the title screens' bottom line) scrolled smoothly by hdui's own clock, with a fade
  (`helpscroll revamped`), or the game's own scroll (`classic`)
- Menu hints ("+ : Sort") show the controller button bound to them (Xbox, PlayStation or Switch letters), or a
  Numpad + keycap, switching as you use the keyboard or a controller
- The title and character screens: their buttons, letters, character information, icons and security token in HD
- The network window can be hidden, its numbers fading with it, the Help window taking its place
- A settings window (`/hdui`), with a preset for Square Enix's look

## How AI was used

hdui is open about where AI was used, piece by piece.

- **Code: AI-written.** All of hdui's code (the DLL, the addon, the build and its tools) was written by Claude
  (Anthropic's Claude Code), directed, checked in game and approved by the project's author.
- **Art: no AI image generation, no AI upscaling.** Every picture is made by that code from human-made sources: fonts
  from type foundries, the game's own art (read from your install, never shipped), and pictures people made and
  licensed (Kenney's CC0 icons; "Green Sphere 2 PNG" by clipartcotttage, CC BY 3.0). Each piece is rated on a tier
  scale, from S (human made) through A (human made, AI assisted), B (made by AI-written code), C (enlarged by ordinary
  resampling) to D (AI upscaled) and F (AI generated): D and F are empty.
- **Every piece is checked against the game's own at the game's size**, and its score listed.

The tiers, each piece's sources, licence and score: [ASSETS.md](ASSETS.md). How new or replacement assets are made
and judged (a replacement must come from a higher tier): [docs/ASSET_RULES.md](docs/ASSET_RULES.md).

## Layout

- `addon/` the Ashita addon: entry point, settings model, settings window
- `dll/` the native part (Direct3D 8 hooks, the menu canvas), its build script, test harnesses and a capture replayer
- `fonts/` the pipeline that builds the glyph atlas from the game's own glyphs and the fonts, and `build_all.ps1`
- `ui/` the scripts that draw each HD texture (and `ui/prompts/`, Kenney's Input Prompts, CC0)
- `tools/` the texture pack builder, the Help line index, capture and asset checks, the remote control script
- `tests/` the addon's tests (LuaJIT) and the in-game checklist
- `research/` notes from investigations

## Building

Run `fonts\build_all.ps1 -Install`. It needs the game installed, Python 3 with Pillow and numpy, WSL with
`i686-w64-mingw32-gcc` and `luajit`, and licensed copies of the fonts it uses (Helvetica Condensed Oblique and Bold
Oblique, Nimbus Sans L, Rockwell, Monotype Corsiva, MistralMN, Segoe UI Symbol). The built atlases and textures are
derived from the game and from those fonts, so they stay local and are not part of this repository. The build runs
every test (two native harnesses on Windows' own Direct3D 8, a DXVK pass, and the Lua tests) before installing.
The game is taken to be in `C:\Games\FFXI`; if yours is elsewhere, put `$game = '<your game folder>'` in a
`local.ps1` beside this README (it is never committed). The fonts and their free alternatives are listed in
[ASSETS.md](ASSETS.md).

## Commands

`/hdui` opens the settings. `/hdui status`, `/hdui help`, `/hdui sqex`, `/hdui reset`, `/hdui on|off` (hdui as a whole), and
`/hdui <setting> <value>` for each setting (`/hdui help` lists them). `/hdui capture [frames]` records what the game
draws, for looking into a problem. Settings are kept in `hdui.cfg`.
