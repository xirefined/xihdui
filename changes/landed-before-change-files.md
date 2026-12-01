- The first release published on GitHub: a preview, for testing, and reports are what it is for. What it does is in the
  README ("What you get"); the changes before it are in the sections below (0.18.0 and 0.18.1 were not published).
- Button shading "even" now also takes away the light, see-through rim along the top and left of menu buttons (the title and character screens', and in game), most visible over a bright background; it works alongside portfix's own fix.
- The README's Works with says portfix runs alongside xihdui, and that their button rim fixes work together.
- For contributors: ASSETS.md says xihdui carries its own crests for five nations, and fuzzyren's flags are the player's own option.
- For contributors: ASSETS.md names the map pieces as they are: the player's red ball, the blue dot (players), the Wide Scan arrow's frames; the small red dot is checked too.
- The title and character screens' buttons sit evenly: each the same way on its shadow, as evenly spaced as the shadows (the game puts the buttons on whole pixels, so each sat a different way), with no dark edge along their tops and left sides; the chosen one stands out from the rest.
- Their round ends drawn as lit balls fitted to the game's own, as the round menu button is (they read as flat half-discs), one smooth shape with the middle.
- Each button's word on the button's middle, at any letter spacing (the game's sat a little right).
- The title and character screens' buttons: no seams where the game joins a button's three pieces (the middle shaded the same all the way across).
- The agreement screen's Accept and Decline: each its own button (they share a row, and were taken for one), so their words stay on them as the cursor moves between them.
- For contributors: ASSETS.md's "How AI was used" reads on its own (no "below").
- For contributors: ASSETS.md's "How AI was used" says where the credits are (no "below").
- For contributors: ASSETS.md's "How AI was used" points to the tier table for credits.
- The chosen title or character screen button stands out by a deeper shadow, not by moving: when the game turns a hover on and off as the mouse nears a button's edge, it no longer jumps.
- The chosen title or character screen button pops up again on hover, its word with it as in the game; the words no longer jitter on a hovered button (their centring, a frame behind the game's own movement, is taken out).
- The title and character screens' button words on their buttons' middles again, steadily: each button's word gets one nudge, held, so it pops with its button as in the game and never jitters (any letter spacing).
- The title and character screens' button words back where the game puts them: the centring of 0.18.1.15 is taken out (it was seen to settle as each menu appeared).
- The update check costs a frame almost nothing once it is done: whether the release it found is newer than yours is worked out once, when it is read or found, not every frame, and whether you are in game is asked only while there is something to say (about 2 microseconds less a frame, in each of the suite's addons).
- The male and female signs drawn again: on the character list traced from the game's brush strokes at their true weight, with the race names' own outline; on the window titles the same two made smaller (they were Segoe UI's).
- Settings, Ashita windows: a System button beside the size slider makes the size follow your system's own display
  scale (on Windows: Settings, Display, Scale), also after a restart or on another monitor, through imguiscale's
  `/imguiscale system` (imguiscale 1.5.0.6 or later). Moving the slider sets a size of your own again.
- The submenu triangles drawn again: smooth, slightly rounded corners, one even white as the buttons' letters (no stripe at the back, no dark edge). With the button shading even they are solid over their shadows (the game adds them, so the shadow showed through), and the shadow is soft and near, as the letters' are.
- The README says plainly what is not HD yet (the status icons, the campaign map, the pieces only enlarged), and has a Fonts section: the free fonts it comes with, how close they are, the fonts its look was made with (some commercial), the three parts that keep the game's letters without theirs, licences, and adding a font later.
- For contributors: `tools/asset_issues.py` writes a GitHub issue for each piece of art to redo (the bundled rows one an icon, with each one's size and cell), the `gh` commands to post them and the pinned issue's body; it posts nothing.
- The second row of the days' balls (Lightsday to Lightningday) as large as their cells allow, near the first row's size (they were drawn smaller).
