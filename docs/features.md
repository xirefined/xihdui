# What xihdui does

Everything, by where you see it. Settings are in `/xh` (each is also a command: [commands.md](commands.md)); how each piece is
made and how close it is to the game's: [ASSETS.md](../ASSETS.md).

## In the world

- **Names** in sharp letters at any distance, with the font's spacing or Square Enix's. Their size, spacing, letter shape and
  which are shown (all, none, not yours, not players', not NPCs') are settings.
- **Names near walls stay readable**: a name a little inside a wall still shows; one behind a building doesn't. How far is a
  setting.
- **Icons beside names** follow the name's size or their own. The GM sign, the new adventurer's "?" and the "!" in a glass ball
  are drawn again; the rest are the game's, enlarged smoothly. Job Mastery stars can be hidden.
- **Damage numbers** in sharp letters and the game's colours, always over names, with their own size and spacing.

## Menus and windows

- **Drawn at your screen's resolution**, not stretched from the game's small picture, at any UI scale.
- **UI scale as you play**: a slider on the General page, or `/xh uiscale 3.5`. Saved in your Ashita boot file when you let go,
  and remembered for each screen size.
- **Letters**: menus, buttons, window titles, job and race abbreviations, the software keyboard, item counts. Labels fit their
  buttons at any spacing.
- **Windows**: types 1 and 3 (background and frame), the chat window's tabs, and how fast windows open and close.
- **Buttons, the cursor** (a cut glass gem, its light sweeping up it as the game's does) **and the submenu triangles**; button shading the game's or even (no light, see-through rim along the buttons' tops and left edges; the submenu triangles solid over soft shadows, as the letters'); square buttons (OK,
  Cancel, Take, Drop) with their "!" and "-".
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

- **Menu hints** ("+ : Sort") show the button or key in use: Xbox, PlayStation or Switch, or a key. They follow your last input.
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
- **HD nation flags**, from a flag set you supply: [flags.md](flags.md).
- `/xh report` for a bug, `/xh capture` for something drawn wrong, and a line in the chat when a newer release is out (it can be
  turned off).
- Works with the game's own Direct3D 8, DXVK, d3d8to9 and dgVoodoo2, with the rest of the suite, and with
  [portfix](https://github.com/voetre/portfix) (their button rim fixes work together: [README](../README.md#works-with)).

## Not done

The status icons (paused), the campaign map (not started), and pieces that are only enlarged
([what to redo next](../ASSETS.md#what-to-redo-next)).
