# hdui

HD text for FINAL FANTASY XI on Ashita v4: nameplates and damage numbers drawn again at full resolution, with
proper font spacing, instead of the game's low-resolution font sheet stretched to the screen. No game files are
changed; everything happens at draw time.

## Features (0.1.0)

- Nameplates and damage numbers redrawn from an HD glyph atlas, with outlines that never clip
- Spacing: the font's own (advance widths and kerning, plus adjustable tracking) or Square Enix's original
- Icons beside a name move with it; names grow upward when scaled
- Names stay readable when they clip into a nearby wall, without showing through buildings
- Menus are left as they are

## Layout

- `addon/` the Ashita addon (`/hdui help`)
- `dll/` the native part, its build script and tests
- `fonts/` the pipeline that builds the atlases from the game's own glyphs (`build_all.ps1`)

## Building

Run `fonts\build_all.ps1 -Install`. It needs the game installed, Python 3 with Pillow and numpy, WSL with
`i686-w64-mingw32-gcc`, and licensed copies of the fonts it fits. The built atlases are derived from the game and
from those fonts, so they stay local and are not part of this repository.

## Commands

`/hdui`, `/hdui help`, `/hdui spacing <n>|sqex`, `/hdui size <x>`, `/hdui dmgspacing <n>|sqex`, `/hdui dmgsize <x>`,
`/hdui top <yalms>|off|all`, `/hdui layout on|off`, `/hdui on|off`. Settings are kept in `hdui.cfg`.
