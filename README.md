# hdui

HD text for FINAL FANTASY XI on Ashita v4: nameplates, damage numbers and menus drawn again at full resolution,
with proper font spacing, instead of the game's low-resolution text stretched to the screen. No game files are
changed; everything happens at draw time.

## Features

- Nameplates and damage numbers redrawn from an HD glyph atlas, with outlines that never clip
- Spacing: the font's own (advance widths and kerning, plus adjustable extra space) or Square Enix's original
- Menus, chat and the party list drawn at full resolution
- Icons beside a name move with it; names grow upward when scaled
- Names stay readable when they clip into a nearby wall, without showing through buildings
- A settings window (`/hdui`), with a preset for Square Enix's look

## Layout

- `addon/` the Ashita addon: entry point, settings model, settings window
- `dll/` the native part, its build script and test harnesses
- `fonts/` the pipeline that builds the atlases from the game's own glyphs, and `build_all.ps1`
- `tests/` the addon's tests (LuaJIT)

## Building

Run `fonts\build_all.ps1 -Install`. It needs the game installed, Python 3 with Pillow and numpy, WSL with
`i686-w64-mingw32-gcc` and `luajit`, and licensed copies of the fonts it fits. The built atlases are derived from
the game and from those fonts, so they stay local and are not part of this repository. The build runs every test
(two native harnesses on Windows' own Direct3D 8, and the Lua tests) before installing.

## Commands

`/hdui` opens the settings. `/hdui status`, `/hdui help`, `/hdui sqex`, `/hdui reset`, `/hdui on|off`, and
`/hdui <setting> <value>` for each setting (`/hdui help` lists them). Settings are kept in `hdui.cfg`.
