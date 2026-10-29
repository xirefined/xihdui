# Roadmap

Where the game's UI stands in xihdui, and what is next. How each piece is made, and its score against the game's,
is in ASSETS.md; texture names and offsets in `xi-interp\research_notes\FFXI fonts\ui_textures_dive.md`
(ROM/119/51.DAT unless noted).

## Done

- **Text**: names, damage numbers, menu letters, the big font (chat log, Help line), the window titles, the compass
  letters, the job and race abbreviations, "Locked" and "Downloading data..." (the titles' sheet), the character
  list's information and the character creator's stats.
- **Windows and menus**: window type 1 (background and frame), the menu buttons and pills, the menu cursor, the
  HP/MP/TP bars, the scroll bars, the Network window (its title renamed, its numbers smaller or hidden).
- **The Help line**: drawn by xihdui from the game's help strings, with its own smooth scroll.
- **Balls and icons**: the days' balls, the map's markers, the auto-translate brackets, the 128 and 256 icon sheets,
  the security token, the title screen's buttons and letters.
- **Button hints**: "+ : Sort" and the character creator's "Change View" with a controller button or keyboard key.

## Next

- **Item badges** (Aug, Alt, Rare, Ex, Tmp, both sheets): rendered balls with the game's letters drawn again
  printed on them, on branch `glass-badges`, waiting for approval.
- **Metal end caps** for the bars and the scroll bars' knob, from a rendered metal ball: branch `metal-caps`,
  waiting for review.
- **The nations' crests**: HD from flag pictures the player supplies (docs/flags.md); none ship.
- **UI scale**: shown on the General page and in `/xh status`. Changing it needs the game restarted (it is Ashita's
  boot file's menu resolution); a setting that writes it for the next start is waiting for a decision.

## Parked

- **The Target window's side wedges**: the game draws them with the small red flag squeezed to 10x44. Plan: their
  own picture for that shape, used only at that size.

## Known issues

- The EXP-up status icon looks cut off on the menu canvas: a capture with it showing will say which texture and
  quad draw it (tools\textures.py) and whether the canvas clips it.
- Status icons (paused).
- Job Mastery stars: hiding them needs a capture showing how the game draws them.
- The campaign map: not started.
