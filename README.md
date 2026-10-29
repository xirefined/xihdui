# xihdui

HD text and interface for FINAL FANTASY XI on Ashita v4. Names over characters, damage numbers, menus, windows, the
chat log, the HUD and the title screens are drawn again sharp at your screen's resolution, instead of the game's
small pictures stretched to fit. No game file is changed.

## What it does

- Names and damage numbers in crisp letters with clean outlines; names stay readable next to walls without showing
  through buildings
- Menus drawn at full resolution: their letters, window titles, buttons, the cursor, the HP/MP/TP bars, scroll bars,
  the compass and the HUD
- The chat log and the Help line (Japanese too) in sharp letters, and the Help line scrolling smoothly
- Menu hints show the controller button you use (Xbox, PlayStation or Switch), or a keyboard key
- The title screen and the character list in HD
- The network window can be hidden, the Help window taking its place
- A settings window (`/xh`), with a preset for Square Enix's own look

## Requirements

- [Ashita v4](https://www.ashitaxi.com/)
- [Python](https://www.python.org/downloads/) 3.10 or later, for the one-time build (below)
- Some fonts: the build tells you which, and every one but one has a free choice

It works with the game's own Direct3D 8 and with the common replacements for it (DXVK, d3d8to9, dgVoodoo2).

## Install

xihdui's HD letters and pictures are made from your own copy of the game and from fonts, and those can't be shared.
So the download holds xihdui and a builder, and you make the HD files once on your PC (again after each update).

1. Download `xihdui-<version>.zip` from the [releases](https://github.com/petreman/xihdui/releases) and extract it
   into your game folder (the one with `ashita` in it). It lands in `ashita\addons\xihdui`.
2. Install Python if you don't have it. On the installer's first page, tick "Add python.exe to PATH".
3. Run `build.cmd` in `ashita\addons\xihdui`. It asks which font to use for each part of the interface (see
   [Fonts](#fonts)), reads what it needs from the game's files without changing them, and puts the HD files in the
   addon folder. The first build takes about ten minutes. If Python's numpy and Pillow libraries are missing, it
   offers to install them.
4. In game, `/addon load xihdui` (or add that line to your Ashita script to load it at start-up). `/xh` opens the
   settings.

Without its HD files xihdui changes nothing and tells you so. `/xh build` runs the build from the game, with the
fonts you chose last time, and reloads xihdui when it's done.

A few of the game's pictures (the chat log's letters, some window pieces) only exist while the game runs. xihdui
saves each one the first time you see it and tells you; type `/xh build` then to make their HD versions.

**Linux, Steam Deck and macOS:** it uses nothing Windows-only beyond what Ashita itself needs, so it should work
wherever Ashita v4 runs, including under Wine, Proton or CrossOver. It hasn't been tested there yet; if you try it,
please say how it went in an [issue](https://github.com/petreman/xihdui/issues). To build there, either install
Windows Python inside the game's Wine prefix and run `build.cmd` as above (`/xh build` then works too), or run your
system's Python 3 (with numpy and Pillow) on the builder directly, from the addon folder:
`python3 builder/tools/build.py --game <the game folder in the prefix> --install . --work build`. The build only
looks for installed fonts in Windows' font folders, so put the font files in the addon's `fonts` folder.

## Fonts

For each part of the interface the build offers:

- the font xihdui is made with (some are commercial: Helvetica Condensed, Rockwell, FOT-Rodin, Monotype Corsiva,
  MistralMN),
- a free alternative,
- another font of yours (not tested, so it may look off),
- or none: that part keeps the game's own letters.

It recommends what you have: the made-with font if it's installed, otherwise the free one. Install a font as usual,
or put its file in `ashita\addons\xihdui\fonts`. `build.cmd --fonts ask` asks again. Every font, what it draws and
where to get the free ones: [ASSETS.md](ASSETS.md#fonts).

## Commands

- `/xh` opens the settings window
- `/xh status` says what is in HD right now; `/xh help` lists every setting
- `/xh on` / `/xh off` turns xihdui on or off; `/xh sqex` Square Enix's look; `/xh reset` xihdui's defaults
- `/xh <setting> <value>` changes one setting
- `/xh build` builds the HD files again and reloads
- `/xh capture` records what the game draws, for reporting a problem

`/xihdui` works in place of `/xh`. Settings are kept in `xihdui.cfg`.

## Game updates

The one place xihdui changes the game's code (the Window Effect's speed) is found by the code's own bytes, not at a
fixed address, so it keeps working when a game update only moves that code. If an update changes the code itself,
xihdui doesn't find it and leaves it alone: windows open at the game's own speed until a new version. After a game update or
updating xihdui, run `build.cmd` (or `/xh build`) again.

## Square Enix's terms

Like every Ashita addon that changes how the game draws, this is outside what Square Enix's terms of service allow.
Use it at your own risk.

## How AI was used

- **Code: AI-written.** All of xihdui's code was written by Claude (Anthropic's Claude Code), directed, checked in
  game and approved by the project's author.
- **Art: no AI image generation, no AI upscaling.** Every picture is made by that code from human-made sources:
  fonts, the game's own art (read from your install), and pictures people made. The release ships two of Square
  Enix's pictures ready-made, the security token and the PlayOnline logo; the rest of the game's art is never
  shipped. Each
  piece is rated and checked against the game's own; the details are in [ASSETS.md](ASSETS.md).

## Licence and credits

MIT (see [LICENSE](LICENSE)), by petreman. Kenney's Input Prompts (CC0); "Green Sphere 2 PNG" by clipartcotttage
(CC BY 3.0). The security token and PlayOnline logo are Square Enix's. What ships and what is built on your PC, with every source: [ASSETS.md](ASSETS.md). How xihdui works,
how to build it from source and how it is tested: [TECHNICAL.md](TECHNICAL.md).
