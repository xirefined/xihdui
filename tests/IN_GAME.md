# In-game checks

The harnesses cover the native code on Windows' own Direct3D 8 and on the game's DXVK, and the addon's Lua offline.
What only the game can show is listed here. After a change, go through the parts it touches; take a screenshot of
anything that looks wrong (`/screenshot`), and `/xh capture` while it is on screen: it records every call the
game makes for one frame (addons\hdui\capture.txt), which `dll\replay_cap.exe` makes again through hdui offline to
show the same screen, with a note of what ended each run of letters. (`/xh log` and `/xh canvaslog` record less.)

## Load

- `/addon reload hdui`: one message, "hdui <version> is on: ...". `/xh status` reads as plain sentences.
- `/xh` opens the settings window; every tab draws; changing a setting changes the game at once and survives a
  reload.

## A release's build (0.14.0: tools\release_test.ps1 covers it up to the game)

- With no HD files in the addon folder: `/addon load xihdui` says the files are not built yet and changes nothing.
- `/xh build`: a window opens and builds (asking only for fonts not chosen yet); when it ends xihdui says so and
  reloads itself, now in HD. A build that fails leaves its window open and xihdui says it stopped.
- After the first load with `hdui_harvest.txt` there: open the chat log, a window of type 1 and 3 (Config), stand on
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

- Multi-digit numbers and Miss! are sharp, centred on the target; both spacings work.

## Menus (the 4x canvas)

- Party list, chat, the command and battle menus: sharp, nothing missing or offset, the cursor where it should be.
- Windows over windows (open the main menu over the chat), scrolling the chat log, the map: all as before.
- `/xh canvas off` and on: the game's way and back, with no leftovers.
- Party list names: Square Enix's spacing by default; try `/xh menuspacing 1`.
- Party list and status digits on one baseline (1163: the 6 level with the 1s and the 3).
- Status, Equipment, Items: labels, buttons, slashes, the green +, the gil comma all sharp; `/xh menuspacing 1`
  changes their spacing (numbers stay right-aligned, long button labels stay inside their button).
- `/xh glyphs natural` and back: the + square or tall; (D-11) and 21:30 by the map in the digits' font.
- `/xh menufont names` and back: labels and buttons in the nameplate font, then bold again.
- Button labels: the shadow soft, the label sitting in its button. Party names cut short end in a proper "…".
- In a fight with names readable near walls: damage numbers never hidden behind a name.
- The settings window: every tab, every tooltip reads well; the Menus tab's notice with menus at full resolution off.

## Device changes

- Alt-tab out and back; change the window size if the setup allows: text stays HD, nothing turns black.
- Zone a few times: names come back in HD after each zone-in.

## Other addons

- Load and unload another addon that draws (minimap, XIUI) while hdui is on, then reload hdui: no freeze, no crash,
  and a message if hdui had to stay in place doing nothing.
