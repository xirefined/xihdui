# Controller button prompts: findings

What the game stores about controllers and menu key hints. Button hints themselves are a feature (docs/features.md); this is the
reference behind them. Bindings were decoded from Ashita's documentation and the client's registry values.

## Button glyphs in the game

The small menu font's sheet (`font    font`, ROM\119\51.DAT) holds the four PS2 face buttons:

| glyph | ink box x,y,w,h (texels) | fill box | baseline |
|---|---|---|---|
| circle | 100, 91, 10, 11 | 101, 92, 8, 9 | 101 |
| triangle | 110, 91, 10, 11 | 111, 92, 8, 9 | 101 |
| square | 0, 104, 10, 11 | 1, 105, 8, 9 | 114 |
| cross | 10, 104, 9, 11 | 11, 105, 7, 9 | 114 |
| `+` (for reference) | 111, 1, 8, 10 | 112, 2, 6, 8 | 10 |

In a scan of every DAT for references to these rectangles, circle and triangle have none; square and cross have one each, in a glyph
table (110 entries of 62 bytes from '!' at 51.DAT 0x2a19d2; the same table is in ROM\0\1, 91\15, 118\111, 176\75 and 178\14). The game
builds some small-font rectangles at run time, so this does not prove they are never drawn. None was drawn in the captures examined.

The game's Shift-JIS glyph cache has generic symbols (◇ ◆ □ ■ ○ ● △ ▲ ☆ ★ ▽ ▼ ×) that chat can type. No captured texture has
controller art. PC help text does not name buttons ("Press the confirm button…").

## Menu hints and what they mean

Menu layouts in ROM\119\51.DAT draw hints as fixed quads from the font sheet. One prebaked "+ :" hint was found (0x3648b9, before
"Languages"); the others ("+ : Sort") are drawn the same way: a `+`, a `:`, then a word. No "- :" hints were found.

A hint is recognised as a run that starts with the `+` glyph followed directly by `:` on the same baseline. That excludes "+1" in item
names and "Atk+5".

| function | keyboard default | `padsin000` slot | XInput "Pattern E" | PlayStation layout |
|---|---|---|---|---|
| Active window / window options (`+`) | Numpad + | 8 | Y (2) | Triangle |
| Main menu (`-`) | Numpad - | 6 | X (1) | Square |
| Confirm | Enter | 7 | A (3) | Cross |
| Cancel | Esc | 5 | B (0) | Circle |
| Heal / lock target | Numpad * | 4 | L3 (10) | L3 |
| Autorun | | 0 | LB (8) | L1 |
| Macro palette Ctrl / Alt | | 1 / 3 | LT (9) / RT (12) | L2 / R2 |
| Change view | Numpad 5 | 2 | R3 (13) | R3 |
| Hide menus | | 9 | Back (15) | Select |
| Logout window | | 12 | Start (14) | Start |
| Screenshot | | 25 | RB (11) | R1 |
| Menu up/down/left/right | | 21-24 | D-pad 6/7/5/4 | D-pad |

JP-style setups swap circle and cross, so the button shown is the one actually bound.

## Where bindings are stored

`HKLM\SOFTWARE\WOW6432Node\PlayOnlineUS\SquareEnix\FinalFantasyXI` (`PlayOnlineEU`, `PlayOnline` for EU and JP), REG_SZ, comma
separated:

- `padmode000`: six flags: gamepad, force feedback, sliders, hat switches, when inactive, XInput.
- `padsin000`: slot i is the action, the value is the button id. Documented slots: 0 autorun, 1 Ctrl macro, 2 first/third person,
  3 Alt macro, 4 heal/lock, 5 cancel, 6 main menu, 7 confirm, 8 active window, 9 hide menus, 10 menu with stick (held), 11 camera with
  stick (held), 12 logout, 13-16 movement, 17-20 camera, 21-24 menu, 25 screenshot, 26 toggle movement/menu/camera. 32 values are
  stored; the last five are -1 and undocumented.
- `padexsin000`: the same shape, undocumented. `padguid000`: the DirectInput device GUID.
- **XInput ids:** 0 B, 1 X, 2 Y, 3 A, 4 D-right, 5 D-left, 6 D-up, 7 D-down, 8 LB, 9 LT, 10 L3, 11 RB, 12 RT, 13 R3, 14 Start, 15 Back,
  16 and -1 none; axes ±32 LX, ±33 LY, ±35 RX, ±36 RY.
- **DirectInput ids** (PlayStation-style pad): 0 Square, 1 Cross, 2 Circle, 3 Triangle, 4 L1, 5 R1, 6 L2, 7 R2, 8 Select, 9 Start, 10 L3,
  11 R3, 12 PS, 13 touchpad, 14 mic; axes 32/33 LX/LY, 34/37 RX/RY, 40/41 D-pad. For other pads the id is only "button n+1".

Ashita hooks the client's registry reads: a `padmode000` or `padsin000` other than -1 in the boot profile's `[ffxi.registry]` is used
instead of the registry. Ashita's `xinput_button` event ids are XInput bit positions (0 D-up, 1 D-down, 2 D-left, 3 D-right, 4 Start,
5 Back, 6 LS, 7 RS, 8 LB, 9 RB, 12 A, 13 B, 14 X, 15 Y), not the `padsin000` ids.

Keyboard rebinding in newer clients is not read: hints assume the default keys.

## Sources

- Ashita v4, configurations: https://docs.ashitaxi.com/usage/configurations/
- Ashita quickstart: https://ffxi-guides.github.io/ashita/ashita-quickstart.html
- FFXIAH, registry location and values: https://www.ffxiah.com/forum/topic/48169/unusual-gamepad-issue/
- FFXIAH, Pattern E: https://www.ffxiah.com/forum/topic/47705/ffxi-and-x360-wireless-gamepad-after-xinput-patch
- FFXIAH, Ashita's registry hooks: https://www.ffxiah.com/forum/topic/57877/controller-issue-inverted-controls-xiinputenable
- The game's `FFXiPadConfig.chm` and `FFXiPadConfig.exe` (function names)
- Kenney, Input Prompts (CC0), the glyphs used: https://kenney.nl/assets/input-prompts
