# What xihdui does

Everything, by where you see it. Settings are in `/xh` (each is also a command: [commands.md](commands.md)); how each piece is
made and how close it is to the game's: [ASSETS.md](../ASSETS.md).

## In the world

- **Names** in sharp letters at any distance, with the font's spacing or Square Enix's. Their size, spacing, letter shape and
  which are shown (all, none, not yours, not players', not NPCs') are settings.
- **Names near walls stay readable**: a name a little inside a wall still shows; one behind a building doesn't. How far is a
  setting.
- **Icons beside names** follow the name's size or their own. Most are drawn again: the GM sign, the new adventurer's "?",
  the "!" in a glass ball, the linkpearl, the blue "i", the three dots, the star, the chest, the flags, the team marks and
  more. Nine are still the game's, enlarged smoothly: the bazaar sack, the two hands, the green and the blue shield, the
  sword and shield, the sword, the horned face, the orange gem and the grey ring. Job Mastery stars can be hidden.
- **Damage numbers** in sharp letters and the game's colours, always over names, with their own size and spacing.

## Menus and windows

- **Drawn at your screen's resolution**, not stretched from the game's small picture, at any UI scale.
- **UI scale as you play**: a slider on the General page, or `/xh uiscale 3.5`. Saved when you let go: on Ashita in your
  Ashita boot file, on Windower in Windower's `settings.xml`. xihdui also writes `uiscale.cfg` in its folder, one line
  for each screen size, for launcher scripts that switch screens.
- **Ashita windows** (Ashita only): a slider on the General page sizes every addon's settings window, through
  [imguiscale](https://github.com/xirefined/imguiscale). Its System button follows your system's display scale (imguiscale
  1.6.0 or later).
- **Letters**: menus, buttons, window titles, job and race abbreviations, the software keyboard, item counts. Labels fit their
  buttons at any spacing. An experimental setting, off by default, puts a space in a label wherever a capital letter
  follows a small one, as in "Master Levels".
- **Windows**: types 1 and 3 (background and frame), the chat window's tabs, and how fast windows open and close. Types 2 and 4
  to 8 are the game's, enlarged.
- **Buttons, the cursor** (a cut glass gem, its light sweeping up it as the game's does) **and the submenu triangles**; button shading the game's or even (no light, see-through rim along the buttons' tops and left edges; the submenu triangles solid over soft shadows, as the letters'); square buttons (OK,
  Cancel, Take, Drop) with their "!" and "-".
- **The Records of Eminence's yellow "!"**: a yellow glass ball, the nameplates' "!" in it, where the game lays a yellow
  ball over its green one.
- **HP, MP and TP bars** in a glass tube with metal caps; the party list's MP bar and the scroll bars to match.
- **Lists**: the selected row lit as far as its window goes, its outline round the item's box, counts centred on it. The equipment
  screen's slot tiles and "Storage Options". Item badges (Rare, Ex, Aug, Alt, Tmp).
- **The Target window**: its frame, side wedges, "Locked" and its triangles, and a row for
  [xirange](https://github.com/xirefined/xirange)'s distance.
- **The Network window**: its arrows drawn again, their rings moving smoothly; its numbers resized or hidden, its title changed,
  the window hidden, or the distance to your target shown in its place.
- **Full macro names**, from your macro files, where the game cuts them (off by default).

## Chat and Help

- **The chat log and Help line** in sharp letters, Japanese too, with the font's spacing or Square Enix's.
- **The Help line scrolls smoothly** on its own clock, at any frame rate (or as the game does).
- The chat's top line fades as it scrolls away. The auto-translate brackets and the days' balls are drawn again.

## Controllers and keyboards

- **Menu hints** ("+ : Sort") show the button or key in use: Xbox, PlayStation or Switch, or a key. They follow your last input
  on Ashita. On Windower they show the keyboard's unless you set them to the controller (`//xh prompts`).
- **Change View** in the character creator says its button, as on PS2.

## Maps and the compass

- The compass's ring, dot and letters; the map's markers and player arrowhead; Wide Scan's crosshair; the conquest map's balls.

## Title screen, character list and creator

- The logo, buttons and letters; the pictures are not stretched on a wide screen. The character list's information, the creator's
  race names, stats and hints; the security token.
- "Downloading data…" evenly spaced, its marks at the game's own pace.

## Everything else

- **No game file is changed.** The HD files are made on your PC, from your game and your fonts; free fonts come with it.
- **Presets**: `/xh sqex` is Square Enix's look; `/xh reset` is xihdui's.
- **Nation crests** drawn anew for five nations (Bastok, San d'Oria, Windurst, Jeuno, Aht Urhgan). Adoulin's and the Shadow
  Lord's need fuzzyren's flag set, which you add yourself: [flags.md](flags.md).
- `/xh report` for a bug, `/xh capture` for something drawn wrong, and a line in the chat when a newer release is out (it can be
  turned off).
- Works with the game's own Direct3D 8, DXVK, d3d8to9 and dgVoodoo2, with the rest of the suite, and with
  [portfix](https://github.com/voetre/portfix) (their button rim fixes work together: [README](../README.md#works-with)).

## On Windower

Everything above works on Windower too, with these differences: there's no settings window (`//xh` lists the settings and
`//xh <setting> <value>` changes one), the menu hints follow the keyboard unless set to the controller, there's no check for a
newer release, and the Ashita windows slider is Ashita's alone.

## Not done

What is still the game's (the status icons, item icons, window types 2 and 4 to 8, the Trust icons, the campaign map and
more), and what only some setups miss: the README's [Not everything is HD yet](../README.md#not-everything-is-hd-yet).
