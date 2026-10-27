# Roadmap

Where each remaining piece of the game's UI stands, and how it will be done. Texture names and offsets are in
`xi-interp\research_notes\FFXI fonts\ui_textures_dive.md` (ROM/119/51.DAT unless noted).

## Done

- The window titles ("Status", "Network", "Say", "Help"...): the game spells them letter by letter from
  `menu menu2fon`; that sheet is redrawn at 4x with each title letter fitted from Rockwell Bold Italic
  (`fonts\title_font.py`, `fonts\fit_small.py`, `ui\titles.py`) and bound in place of the game's
  (`hdui_textures.bin`, `tools\build_textures.py`). The job and race abbreviations on the same sheet are only
  enlarged so far.
- The network numbers: smaller (`netsize`) or hidden (`nettext off`).

## Next

- **Compass letters**: `menu news` (32x32: N E / W S, 16x16 each), a chancery italic tinted by the game. Monotype
  Corsiva (installed: MTCORSVA.TTF) is the first candidate, fitted the same way as the titles; then a replacement
  sheet like menu2fon's.
- **"Locked"** and **"Downloading data..."**: no texture of their own; most likely letters of menu2fon (the titles'
  font), so the title work may already cover them. A capture with a monster locked on, and one while zoning,
  settle it.
- **The job and race abbreviations** on menu2fon (WAR, BLU, Hum...): the same fit, letter by letter.
- **Network title**: renaming it ("Distance") means drawing other letters where the game draws N-e-t-w-o-r-k:
  hdui can remap the letters it is given (the same hook that relays out menu text). Moving the distance addon's
  text into the box is that addon's setting, not hdui's.

## Menu buttons, faithfully (done in 0.5.9: ui\buttons.py; the larger menu b1n is next)

`menu buttonto` (64x64, DXT1) holds the pill pieces: round end caps and straight middles, grey with a vertical
shading gradient; the game tints them blue, orange or grey per state. `menu b1n` (128x128) is the game's own
larger pill. The plan, all programmatic:

1. Measure the gradient: the brightness of every row of the pill (top highlight, the band below it, the dark lower
   half, the rim), and the end caps' radius, from the game's texels (`fonts\out\ref\buttons.tex` from a capture).
2. Model it: a capsule (straight sides, round ends) whose brightness down its height follows the measured curve
   (a few linear segments or a spline fitted to it), with the rim as an outline of measured width and shade.
3. Render it at 4x with analytic anti-aliasing (signed distance to the capsule), keeping the texture's layout so
   the game's UVs still land on the right pieces; compare reduced to 1x against the game's texels (the fit score,
   as for the fonts); iterate until it matches.
4. Bind it in place of the game's (`hdui_textures.bin`). `menu b1n` is a second reference for the shape.

## Window type 1

The background (horizontal stripes, 128x128) and the frame pieces (32x32) are axis-aligned pixel art: in the
replay of a capture, smooth filtering of an exact 4x copy changed almost nothing visible, as the game already draws
them close to 1:1 on the 4x canvas. The difference, if any, is at the frame's rounded corners and the title bars'
glow: those come next, made the same way as the buttons (measured, modelled, rendered).

## Known issues

- The EXP-up status icon looks cut off on the menu canvas: a capture with it showing will say which texture and
  quad draw it (tools\textures.py) and whether the canvas clips it.
- Status icons (paused).
- Job Mastery stars: hiding them (the Nameplate plugin's hidestars) needs a capture showing how the game draws them.
