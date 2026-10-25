# Controller button prompts in place of keyboard hints: research

Status: research only (2026-10-25). Nothing in the game, the registry or the rest of the repo was changed.

## 1. Does FFXI PC draw controller button glyphs itself?

**The glyphs exist, left over from the PS2 game, but the PC build hardly uses them.**

### Small menu font ("font    font" sheet, ROM\119\51.DAT; captured as `12753500` 256x256 DXT3)

The small font in the sheet's top-left 128x128 has the four PS2 face buttons, already named by
`fonts\small_font.py` (`SMALL` list) and present in `fonts\out\small_font.json`:

| glyph | ink box x,y,w,h (sheet texels) | fill box | baseline |
|---|---|---|---|
| circle   | 100, 91, 10, 11 | 101, 92, 8, 9 | 101 |
| triangle | 110, 91, 10, 11 | 111, 92, 8, 9 | 101 |
| square   |   0,104, 10, 11 |   1,105, 8, 9 | 114 |
| cross (PS2 X, not ×) | 10,104, 9, 11 | 11,105, 7, 9 | 114 |
| (for reference) `+` | 111, 1, 8, 10 | 112, 2, 6, 8 | 10 |
| (for reference) cursor hand | 80, 92, 9, 11 | 81, 93, 7, 9 | 101 |

They sit on the row after `tuvwxyz{ cursor }` (circle, triangle), and at the start of the next row (square, cross),
before the tiny digits. The same sheet's pieces were in every capture (e.g.
`captures\20261024_180140\tex\12753500.tex`).

Where the DATs use them (scan of every ROM*.DAT for "font    font    " references whose texture rectangle holds the
glyph; script was a throwaway in the scratchpad):

- **circle, triangle: no reference in any DAT.**
- **square, cross: one reference each, only inside a glyph table**, the same table in ROM\0\1.DAT, ROM\91\15.DAT,
  ROM\118\111.DAT, ROM\119\51.DAT (at 0x2a3112 / 0x2a3150), ROM\176\75.DAT, ROM\178\14.DAT. That table is
  110 entries of 62 bytes starting at '!' (0x21) at 51.DAT 0x2a19d2, so square and cross are entries 96/97 (probably
  character codes 0x81/0x82). It is a mixed font table (most letters point at the big italic glyphs, drawn at small
  size), not the menu-hint layouts.
- Caveat: hdui already knows that the game makes up small-font rectangles at run time (they vary around a glyph), so
  "no DAT reference" doesn't prove the game never draws them. In all 14 captures' `text.txt` none of the four was
  drawn, though.

PC help text is button-neutral: ROM\97\42.DAT says "Press the confirm button…", "Press right directional button
to change chat modes". There's one PS2 leftover in 36.DAT: "Please do not press the \xED@/RESET button."

### The kana/symbol sheet (`12476e30`, 256x256, capture 20261024_182759)

This is the game's dynamic Shift-JIS glyph cache (kana, kanji, full-width symbols). It has ◇◆□■○●△▲☆★▽▼ and ×, the
standard SJIS symbols that chat and auto-translate can type. They look like button shapes but are generic, not
button art.

### Other captured textures

I went through all 266 unique captured textures (contact sheets in the scratchpad). None has controller art: no
controller picture, Xbox letters or shoulder buttons. The icons sheet has a red ✕ (icons256-like sheet `12476bf0`),
which is a cancel/invalid mark, not a button.

### Web

Nothing documents FFXI PC drawing button glyphs. Community material only says the PS2 used ○ = confirm (JP),
✕ = confirm (NA/EU), and that the PC gamepad config tool came from that layout.

## 2. Keyboard hints in menus and what they map to

What the DATs hold: the menu layouts in ROM\119\51.DAT draw their hints as fixed quads from the font sheet. Only
one prebaked "+ :" hint turned up in the scan:

- 51.DAT 0x3648b9: `+` (quad 7,8–15,18, tex 111,1,8,10), then `:` (quad 22,9), then "Languages". It's a
  menu2fon/buttonto layout next to "View All" / "Unity" buttons, most likely the Search / comment language filter.
  The hint the user saw ("+ : Sort") is the same kind (`+` then `:` then a word). In every capture `text.txt` logs it
  as a run whose first glyph is `+` followed by `:`.
- No "- :" hints. Every `-` reference in 51.DAT is a minus or dash in number layouts (23 refs).

What `+` and `-` mean on the keyboard (FFXI default keyboard layout):

- **Numpad `-`: Main Menu** (well sourced: Steam guide and old manuals).
- **Numpad `+`: "Active Window / Window Options"** (my inference, check in game). FFXI's own gamepad help gives
  that function as "Selects active window / Sets options for each window". A menu's options sub-window (sort,
  language filter…) is exactly what "+ : Languages" / "+ : Sort" opens.
- Others for context: Numpad `*` = heal / lock target, Enter = confirm, Esc = cancel.

The gamepad side of those functions (`padsin000` slot numbers from the Ashita docs; defaults are FFXI's XInput
"Pattern E", which is what this PC has):

| function | padsin000 slot | Pattern E (XInput) default | PS layout equivalent (same physical button) |
|---|---|---|---|
| Active Window / Window Options (`+`) | 8 | **Y** (id 2) | Triangle |
| Main Menu (`-`) | 6 | **X** (id 1) | Square |
| Select / Confirm (Enter) | 7 | A (id 3) | Cross (NA/EU) |
| Cancel (Esc) | 5 | B (id 0) | Circle (NA/EU) |
| Heal / Lock target (Numpad `*`) | 4 | L3 (id 10) | L3 |
| Autorun | 0 | LB (8) | L1 |
| Macro palette Ctrl / Alt | 1 / 3 | LT (9) / RT (12) | L2 / R2 |
| Change view | 2 | R3 (13) | R3 |
| Hide menus | 9 | Back (15) | Select/Share |
| Logout window | 12 | Start (14) | Start/Options |
| Screenshot | 25 | RB (11) | R1 |
| Menu up/down/left/right (and targeting) | 21–24 | D-pad 6/7/5/4 | D-pad |

(That's the user's current registry, decoded below; it matches the Pattern E string posted on forums.)

## 3. How an addon can learn the user's bindings

Registry (read-only `reg query` on this PC; Steam NA install):
`HKLM\SOFTWARE\WOW6432Node\PlayOnlineUS\SquareEnix\FinalFantasyXI` (EU: `PlayOnlineEU`, JP: `PlayOnline`). Values
(REG_SZ, comma separated):

- `padmode000` = `1,1,0,0,1,1`: six flags, in Ashita's order: Enable Gamepad, Enable Force Feedback, Enable
  Sliders, Enable Hat Switches, Enable When Inactive, **Enable XInput** (the 6th; it decides which id table applies).
  The tool's help lists the same options in a different order (slider, hat, force feedback, XInput, inactive). Go by
  Ashita's order, which was checked against the client.
- `padsin000` = `8,9,13,12,10,0,1,3,2,15,-1,-1,14,-33,-33,32,32,-36,-36,35,35,6,7,5,4,11,-1,-1,-1,-1,-1,-1`.
  Slot i = action, value = button id. Ashita documents 27 slots: 0 autorun, 1 Ctrl macro, 2 1st/3rd person, 3 Alt
  macro, 4 heal/lock, 5 cancel, 6 main menu, 7 select/confirm, 8 active window, 9 hide menus, 10 menu-with-stick
  (held), 11 camera-with-stick (held), 12 logout, 13–16 movement U/D/L/R, 17–20 camera U/D/L/R, 21–24 menu U/D/L/R,
  25 screenshot, 26 toggle movement/menu/camera. This PC stores 32 values; the last 5 are -1 and undocumented.
- Button ids with **XInput on**: 0 B, 1 X, 2 Y, 3 A, 4 D-right, 5 D-left, 6 D-up, 7 D-down, 8 LB, 9 LT, 10 L3,
  11 RB, 12 RT, 13 R3, 14 Start, 15 Back, 16 / -1 none; axes 32/-32 LX, 33/-33 LY, 35/-35 RX, 36/-36 RY.
- Button ids with **XInput off (DirectInput)**, as documented for a PS-style pad: 0 Square, 1 Cross, 2 Circle,
  3 Triangle, 4 L1, 5 R1, 6 L2, 7 R2, 8 Select/Share, 9 Start/Options, 10 L3, 11 R3, 12 PS, 13 touchpad, 14 mic;
  axes 32/33 LX/LY, 34/37 RX/RY, 40/41 D-pad (POV). For other DirectInput pads the id is just "Button n+1" in the
  config tool, so the physical button can't be known: the user has to pick the controller style.
- `padexsin000`: same shape. On this PC it's all -1 except the axes. Undocumented, probably secondary bindings; ignore
  it.
- `padguid000`: the DirectInput device GUID `{…}`.

**Ashita override:** Ashita hooks the client's registry reads. If the boot profile's `[ffxi.registry]` sets
`padmode000` / `padsin000` (anything other than -1), the game uses that instead. This PC's Ashita examples
(`config\boot\example*.ini`) set them to -1, and no other boot ini mentions them, so the registry is what the game
reads. The addon should do the same: profile value if set, else the registry. Read the boot ini only for those
`pad*` keys; never touch `config.json`.

In Lua (Ashita addons can call the Win32 API through FFI): `RegOpenKeyExA` / `RegQueryValueExA` on HKLM with
KEY_READ | KEY_WOW64_32KEY. Or do it in hdui.dll (C), which is simpler: read once at load, re-read when the user
asks.

Input at run time (optional, to show prompts only when the pad is in use): Ashita v4 gives addons `xinput_button`,
`xinput_state` and `dinput_button` events. Careful: their ids are XInput **bit positions** (0 D-up, 1 D-down, 2 D-left,
3 D-right, 4 Start, 5 Back, 6 LS, 7 RS, 8 LB, 9 RB, 12 A, 13 B, 14 X, 15 Y; see XIUI `modules\hotbar\devices.lua`),
which are **not** the FFXI `padsin000` ids above. Keep the two tables separate.

The keyboard can be rebound in newer clients (39.DAT: "Reset keyboard assignment to default?"). I didn't find where
that's stored, so the plan assumes the default keys.

## 4. Existing community work and glyph sources

- **XIUI** (installed here, `ashita\addons\XIUI`): its crossbar/hotbar module draws controller face-button images
  with schemes xbox, dualsense, switchpro, stadia, dinput (`assets\hotbar\controller\{Xbox,PlayStation,Nintendo,
  Stadia,Shared}\*.png`: A/B/X/Y, Circle/Square/Triangle/X, L1/L2/R1/R2, D-pad). It has a device/button map in
  `modules\hotbar\devices.lua`. No license or credit is stated for those PNGs, so don't copy them. It does NOT
  replace the game's menu hints.
- **tCrossBar / Crossbar** (ThornyFFXI, Ashita, GPL-3.0): controller macro bars with xinput/dinput themes and a
  PlayStation confirm-swap option. GPL, so don't take its art into hdui unless hdui is GPL too.
- **cBind** (ThornyFFXI): binds controller buttons to commands. Useful as a reference for reading input.
- Nothing found that swaps FFXI's own menu key hints for controller glyphs. This would be new.

Glyph sets to redistribute:

- **Kenney "Input Prompts"**: CC0, about 1500 files, 64x64 tiles plus vectors (SVG) and a font. Covers Xbox
  360/One/Series, PlayStation 1–5, Switch/Switch 2, Steam Deck, generic, keyboard and mouse. The best fit
  (https://kenney.nl/assets/input-prompts). Would need a download (not done; needs the user's OK).
- **Xelu's free controller and keyboard prompts** (also offered as CC0, widely used): a second choice. Check the
  license text before use.
- **Draw them in code.** That suits hdui better, since it already renders its glyphs and pieces procedurally at the
  menu's scale (`ui\*.py`): a disc or rounded rectangle with a letter (A/B/X/Y in the hdui font, LB/RT as pills,
  Start/Back as small ovals) or the PS shapes (circle, cross, square, triangle as strokes), white on a dark disc or
  in the brand colours (Xbox A green, B red, X blue, Y yellow; PS triangle green, circle red, cross blue, square pink).
  No license question, any resolution, and it matches the house style. Brand names stay out of the UI text
  ("Xbox style", "PlayStation style" labels in settings are descriptive use; no logos).

## 5. Plan for hdui

Goal: an option `hint glyphs = keyboard (default) | xbox | playstation | nintendo | generic`. When it isn't
keyboard, each menu hint `+ : Word` shows the button bound to the matching action in place of the `+`.

1. **Data**
   - A key→action table (small, fixed): `+` → Active Window / Window Options (padsin slot 8). Add more only if a hint
     using them turns up (`-` → Main Menu slot 6). Hints found so far: only `+`.
   - Bindings: `padmode000` (XInput flag) + `padsin000` (slot → id) from the Ashita profile if set, else the
     registry. Map id → physical button with the XInput table or the DirectInput table (DirectInput: trust it only for
     the PS-style pad; otherwise show "generic" numbered buttons, "B4" style).
   - Style → artwork: button → image cell in a new small RGBA atlas built offline by a `ui\buttons_prompts.py`
     (procedural, same pipeline as `ui\buttons.py`), or Kenney CC0 if the user prefers drawn art.
2. **Detecting the hint**: hdui already recognises each small-font glyph and collects glyphs into runs (text.txt shows
   them). A hint is a run starting with the `+` glyph (K_SMALL, fill 112,2,6,8) whose next glyph is `:` with no
   glyph in between and the same baseline. That leaves out "+1" in item names, "Atk+5" and so on. Item names use the
   name font, but stats in menus use the small font, so the `:` test matters.
3. **Drawing**: put the image quad in place of the `+` quad: same baseline, height about the cap height times 1.2,
   centred on the `+`'s box. Leave the `:` and the word as they are, or shift them right by the extra width, which
   relayout already does for names. The image needs its own RGBA texture (the glyph atlas is A8L8 outline+fill), drawn
   the way `draw_icon` draws held icons.
4. **Settings UI**: the style in hdui's settings (addon\hdui_ui.lua) plus "show prompts only after a gamepad button
   was pressed" (xinput_button / dinput_button events, falling back to keyboard glyphs after key presses), and a
   "refresh bindings" button.
5. **Tests**: replay captures that have a `+ :` hint (make one: open the Search comment / item sort menu) through
   `dll\replay_cap.c`, and check that nothing else beginning with `+` changes.

Risks and open questions:

- `+` → "Window Options" is inferred. Check in game that Numpad + (and Y on the pad) opens what the hint names, in
  2–3 menus.
- PS confirm/cancel: JP-style setups swap circle/cross. Show the button actually bound (from padsin), never assume.
- DirectInput non-PS pads: ids are only numbers, so the "generic" style shows numbers.
- Ashita/registry mismatch if the user later sets `pad*` in the boot profile. Handle it by reading the profile
  first.
- Keyboard rebinding (newer client): not handled. Hints might name a key the user has moved (the same is true of
  the game's own hint).
- Width: a button image is wider than `+`. If the following text isn't shifted it can overlap the `:`. Shift the run,
  as name relayout does.
- Art licensing: use CC0 (Kenney) or procedural art. Not XIUI or Crossbar PNGs. No console logos.
- The PS2 circle/triangle/square/cross glyphs in the game's own sheet could serve as a zero-asset "PlayStation" style
  (hdui can already redraw them in HD). Only 4 buttons, though, and no shoulders or D-pad.

## Sources

- Ashita v4 docs, Configurations (`padmode000`, `padsin000` slots, XInput and DirectInput id tables):
  https://docs.ashitaxi.com/usage/configurations/
- Ashita quickstart (set pad* to -1 in the boot profile): https://ffxi-guides.github.io/ashita/ashita-quickstart.html
- FFXIAH: registry location and sample values: https://www.ffxiah.com/forum/topic/48169/unusual-gamepad-issue/
- FFXIAH: XInput patch, Pattern E string: https://www.ffxiah.com/forum/topic/47705/ffxi-and-x360-wireless-gamepad-after-xinput-patch
- FFXIAH: Ashita hooks registry reads: https://www.ffxiah.com/forum/topic/57877/controller-issue-inverted-controls-xiinputenable
- Steam Deck guide (same padsin string): https://christitus.com/hardest-game-to-play-on-steamdeck/
- Retail registry dump: https://pastebin.com/nSQC9gSd
- Steam discussion (Numpad - opens the menu): https://steamcommunity.com/app/39250/discussions/0/864958088468996568
- Allakhazam command list: https://ffxi.allakhazam.com/commands.html
- FFXIclopedia Controller page (PS2/Xbox defaults; not fetched, blocked): https://ffxiclopedia.fandom.com/wiki/Controller
- Local: `SquareEnix\FINAL FANTASY XI\ToolsUS\FFXiPadConfig.chm` and `FFXiPadConfig.exe` strings (function list and
  meanings, read-only).
- Kenney Input Prompts (CC0): https://kenney.nl/assets/input-prompts
- ThornyFFXI Crossbar (GPL-3.0): https://github.com/ThornyFFXI/Crossbar ; tCrossBar: https://github.com/ThornyFFXI/tCrossBar ;
  cBind: https://github.com/ThornyFFXI/cBind
- XIUI (local copy): `ashita\addons\XIUI\modules\hotbar\devices.lua`, `assets\hotbar\controller\`
