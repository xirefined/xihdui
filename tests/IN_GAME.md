# In-game checks

The other checks run without the game (CONTRIBUTING.md, TECHNICAL.md). What only the game can show is listed here. After a
change, go through the parts it touches. Take a screenshot of anything that looks wrong, and `/xh capture` while it is on screen:
it records every call the game makes for one frame (`addons\xihdui\captures`), which `dll\replay_cap.exe` draws again offline.

## Load

- `/addon reload xihdui`: one line, "[xihdui] <version> on. /xh for settings." (Windower: "[xihdui] <version> on. //xh for settings."). `/xh status` is at most 6 short lines, the first `xihdui <version> running, loaded at <time>.` (the version installed, the time of that reload); `/xh status all` adds the counters and every setting.
- `/xh` opens the settings window; every tab draws; changing a setting changes the game at once and survives a
  reload.

## A release's build (`tools\release_test.ps1` covers it up to the game)

- With no HD files in the addon folder: `/addon load xihdui` says the files are not built yet and changes nothing.
- `/xh build`: a window opens and builds without asking anything (a font part not chosen yet takes the recommended
  font, and the window says so); the game keeps running meanwhile. When it ends xihdui says so and reloads itself, now
  in HD. A build that fails leaves its window open and xihdui says it stopped.
- After the first load with `xh_harvest.txt` there: open the chat log, a window of type 1 and 3 (Config), stand on
  the title screen and the character list: xihdui says it saved the game's textures (`ref\bigfont.tex`, the
  windows' pieces). `/xh build` again: the chat log and those windows then in HD.
- Files built by an older version: a note at load to build again.

## Names (a town: many players and NPCs)

- Names are sharp at all distances; outlines are whole (no flat edges at the sides).
- Icons left of a name (?, the new-player leaf) sit next to the name, not where the game's wider name started.
- Punctuation in names (Rabid Wolf, I.M.) has proper commas and periods.
- Stand against a wall: your name stays readable; a building between you and an NPC still hides theirs.
- Settings window: Square Enix's spacing vs the font's, a few sizes: names stay centred over heads and grow upward.

## Damage numbers (a fight)

- Multi-digit numbers and Miss! are sharp, one colour, centred on the target, always over names (also as the target dies); both
  spacings work.

## Menus

- Party list, chat, the command and battle menus: sharp, nothing missing or offset, the cursor where it should be.
- Windows over windows (open the main menu over the chat), scrolling the chat log, the map: all as before.
- Party list names: Square Enix's spacing by default; try `/xh menuspacing 1`.
- Party list and status digits on one baseline (1163: the 6 level with the 1s and the 3).
- Status, Equipment, Items: labels, buttons, slashes, the green +, the gil comma all sharp; `/xh menuspacing 1`
  changes their spacing (numbers stay right-aligned, long button labels stay inside their button).
- `/xh glyphs natural` and back: the + square or tall; (D-11) and 21:30 by the map in the digits' font.
- Button labels: the shadow soft, the label sitting in its button. Party names cut short end in a proper "…".
- In a fight with names readable near walls: damage numbers never hidden behind a name.
- The settings window: every tab, every tooltip reads well.

- The UI scale slider dragged: the menus follow, HD and all, and it is kept after a restart.

## Title screens (logged out)

- The title screen, character list and creator: buttons, letters and hints sharp, nothing stretched or offset.

## Device changes

- Alt-tab out and back; change the window size if the setup allows: text stays HD, nothing turns black.
- Zone a few times: names come back in HD after each zone-in.

## Other addons

- Load and unload another addon that draws (ximap, XIUI) while xihdui is on, then reload xihdui: no freeze, no crash.
  On both loaders the unload is made by the DLL at its next frame, so nothing is said when xihdui has to stay in place
  doing nothing (`chain.log` traces it: TECHNICAL.md, "Tracing loads and unloads").
