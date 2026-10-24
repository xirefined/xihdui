# Changelog

## 0.3.0

- A settings window: `/hdui` opens it, with a tab each for general settings, names, damage numbers and menus, a
  "Square Enix's look" preset and a defaults button; every change applies at once and is saved
- Messages in the chat log are plain sentences (what changed, what is in HD, why something could not start)
- `/hdui status`, `/hdui help`, `/hdui sqex`, `/hdui reset`; `/hdui <setting>` without a value says what it is now
- The addon is split into a settings model, the window and the entry point; the model and the window have offline
  tests (LuaJIT, with stand-ins for the DLL and for imgui), run by the build with the native tests

## 0.2.0

- Menus, chat and the party list drawn at 4x (the menu canvas is redrawn at full resolution); `/hdui canvas on|off`
- Text on the menus gets the HD sheet and relayout too, left-aligned, with its own spacing (`/hdui menuspacing`)
- Uninstall leaves other hooks intact: if something hooked the device after hdui, it passes through instead

## 0.1.0

First version.

- Nameplates: the game's font sheet is swapped for a 4x copy while the 3D scene is drawn; each name is laid out
  again from a glyph atlas (font spacing with kerning and tracking, or Square Enix's), outlines first, unclipped
- Damage numbers: their own glyph set (gradient fill, thin outline) with separate spacing and size
- Icons drawn beside a name move with it
- Depth nudge so names clipping into a nearby wall stay readable
- Size option that grows names upward from their baseline
- Menus keep the original sheet (they are drawn on a small canvas)
