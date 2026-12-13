# xihdui commands and settings

Made from the addon's settings by `tools/gen_commands.lua`; don't edit by hand.

These are Ashita's. On Windower each is `//xh` in place of `/xh`, with these differences: `//xh` gives the status (there is no settings window; `//xh status all` lists the settings), `//xh uiscale <n>` saves to Windower's `settings.xml`, `//xh report` writes `report.txt` only (no clipboard; xihdui's version and state, without the system's versions and graphics setup), and there is no `update` (no check for a newer release). See the README's "On Windower".

## Commands

| Command | What it does |
|---|---|
| `/xh` | Opens the settings window |
| `/xh status` | Says the build running and when it loaded, then in a line or two whether names and menus are drawn in HD, the UI scale, and anything not working |
| `/xh status all` | Says the same, then what a bug report needs, one `label: values` line each: the counters, the menus' size, the look constants tried and every setting (`/xh report` holds the same) |
| `/xh uiscale` | Says the UI scale (how big the menus are) |
| `/xh uiscale <n>` | Changes the UI scale (bigger is bigger menus) and saves it in your Ashita boot file (under VanaCore: its `[ffxi] resolution.ui`) |
| `/xh help` | Says the main commands in one line, and that this page lists them all |
| `/xh on` | Turns xihdui on |
| `/xh off` | Turns xihdui off |
| `/xh sqex` | Square Enix's look: their spacing everywhere, the game's sizes, names hidden by walls |
| `/xh reset` | Back to xihdui's defaults |
| `/xh build` | Builds the HD files again (with the fonts chosen last time) and reloads xihdui |
| `/xh report` | Copies a bug report (versions, your graphics setup, xihdui's state; no paths or names) to the clipboard and saves it to report.txt |
| `/xh capture [frames] [what's wrong]` | Records what the game draws (1 to 300 frames), for a bug report; it holds what is on screen, chat and names too. Words after it are saved beside it, in note.txt |
| `/xh update [on \| off \| now]` | The check for a newer xihdui on GitHub (once a day; it only tells you): on, off, or check now |
| `/xh <setting> <value>` | Changes one setting (below); `/xh <setting>` says its value |

`/xihdui` works in place of `/xh`. Settings are kept in `addons\xihdui\xihdui.cfg`.

## Settings

### General

| Setting | Values | Default |
|---|---|---|
| `active`: xihdui enabled | on or off | `on` (on) |

### Names

| Setting | Values | Default |
|---|---|---|
| `namemode`: Names shown | all, none, hideself, hidepc, hidepcself, hidenpc or hidenpcself | `all` (all of them) |
| `size`: Name size | a number from 0.5 to 3 (1 is the game's size) | `1` (the game's size) |
| `iconsize`: Icon size beside names | a number from 0.5 to 3 (1 is the game's size) | `1` (as big as the name makes them) |
| `spacing`: Name spacing | a number from -5 to 10, or sqex for Square Enix's spacing | `1.5` (the font's own, plus 1.5) |
| `top`: Names near walls | how many yalms a name may sit inside a wall and still show (0 to 10), off, or all | `2` (readable up to 2 yalms inside a wall) |
| `shape`: Letter shape of names and damage numbers | true (the letters' own proportions) or game (a little narrow, as the game draws them) | `game` (the game's (a little narrow)) |
| `stars`: Job Mastery stars over names | on or off | `on` (shown, as in the game) |

### Damage numbers

| Setting | Values | Default |
|---|---|---|
| `dmgsize`: Damage number size | a number from 0.5 to 3 (1 is the game's size) | `1` (the game's size) |
| `dmgspacing`: Damage number spacing | a number from -5 to 10, or sqex for Square Enix's spacing | `2` (the font's own, plus 2) |

### Menus

| Setting | Values | Default |
|---|---|---|
| `menuspacing`: Spacing of names and numbers | a number from -5 to 10, or sqex for Square Enix's spacing | `sqex` (Square Enix's original) |
| `labelspacing`: Spacing of labels and buttons | a number from -5 to 10, or sqex for Square Enix's spacing | `sqex` (Square Enix's original) |
| `chatspacing`: Spacing of the chat log and Help line | a number from -5 to 10, or sqex for Square Enix's spacing | `sqex` (Square Enix's original) |
| `wordspace`: Split run-together words (experimental) | on or off | `off` (off) |
| `glyphs`: Menu symbols | game (Square Enix's symbols, like the tall +) or natural (the font's own, like a square +) | `game` (Square Enix's (a tall +, a flat /, a long dash)) |
| `pills`: Button shading | even (no light rim along a button's top and left) or game (the game's: a light, see-through rim there) | `even` (even (no light rim)) |
| `winspeed`: Window animation speed | a number from 0.5 to 4 (times the game's speed; 1 is the game's) | `1` (the game's) |
| `macronames`: Full macro names | on or off | `off` (as the game cuts them) |
| `banners`: Rhapsodies and Resurgence banners | on or off | `on` (shown on the title screen, under the game's) |
| `helpscroll`: Help line scroll | revamped (xihdui's own smooth scroll) or classic (the game's) | `revamped` (xihdui's own, smooth) |

### Button hints

| Setting | Values | Default |
|---|---|---|
| `prompts`: Hint button | auto (the button while you use a controller, the + while you use the keyboard), controller or keyboard | `auto` (follows your last input) |
| `promptstyle`: Controller style | xbox, playstation or switch | `xbox` (Xbox) |
| `promptbutton`: Controller button | auto (the button bound to it in the game's gamepad settings), or bottom, right, left or top | `auto` (the one bound in the game's gamepad settings) |
| `promptkey`: Keyboard key | keycap (a Numpad + key) or plain (the game's +) | `keycap` (a Numpad + keycap) |
| `viewhint`: Change View hint | on or off | `on` (shown in the character creator (as on PS2: R3, or Numpad 5; with the keyboard, not on its name screen)) |

### Distance

| Setting | Values | Default |
|---|---|---|
| `targetrow`: Distance in the Target window | on or off | `on` (on (under the name; the window a row taller)) |

### Network

| Setting | Values | Default |
|---|---|---|
| `netwindow`: Network window | on or off | `on` (shown) |
| `nettitle`: Network window title | any text of up to 31 letters, digits, punctuation and spaces, or game for the game's "Network" | `game` (Network, as in the game) |
| `netdist`: Replace with distance | on or off | `off` (off) |
| `nettext`: Network numbers | on or off | `on` (shown) |
| `netsize`: Network numbers size | a number from 0.5 to 3 (1 is the game's size) | `1` (the game's size) |
| `netarrows`: Network arrows | on or off | `on` (shown) |
| `netfade`: Numbers and arrows fade with the window | on or off | `off` (off (always shown, as in the game)) |
