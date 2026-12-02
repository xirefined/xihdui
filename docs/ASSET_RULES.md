# Asset rules

How xihdui's art is made, checked and replaced. They apply to every piece, whoever makes it. The tiers and every current piece
are in [ASSETS.md](../ASSETS.md).

## Tiers

| Tier | Made | Means |
|---|---|---|
| **S** | human made | a person made the HD picture itself |
| **A** | from a human-made source | a human-made source (a font, a licensed picture, a supplied photo) rendered, cut out, fitted, tinted or outlined by code |
| **B** | made by AI-written code | shapes, gradients and lighting computed by code, sized and coloured from the game's pixels |
| **C** | enlarged | the game's picture enlarged by ordinary resampling or repeated: nothing recreated |
| **D** | AI upscaled | a learned upscaler. Not used |
| **F** | AI generated | an image-generating model. Not used; any exception is decided by vote and listed with its model |

- A piece made of parts takes its lowest part's tier; parts that can be told apart are listed apart.
- **A replacement must be made at a higher tier than the piece it replaces.** Exceptions are decided by vote and recorded in
  ASSETS.md with the reason.

## Making a piece

1. **Start from the game's texture.** Save it from a capture (`/xh capture`) into `fonts\out\ref`. A replacement
   matches one exact texture by its contents; cells of a sheet beyond the piece being made are not changed (the map's
   arrowheads are not the menu cursor's).
2. **Find every rectangle the game draws from it.** Scan the captures for the texture's draws (the texels each one
   uses) before drawing anything. The art must sit clear of every rectangle's edge, at least a third of a texel in,
   or it is cut flat or loses a row (the day balls are drawn from two rectangles a texel apart).
3. **Match the game's piece, not a background.** Its light direction (the game's art is lit from the upper left),
   colours, outline and opacity come from the game's own texels. Check it on at least two backgrounds, and don't tune
   it for one.
4. **Fonts keep their own weight.** Letters are fitted to the game's size, place and baseline, never thickened or
   thinned to the game's pixels.
   Every font used is listed in `tools\asset_registry.py` (`FONTS`): its maker, licence, how to get it, and a free
   alternative for anyone building without it. A new font is added there before it is used.
5. **Everything is built from source.** Each HD picture is written by a script in the repo (`ui\`, `fonts\`) from
   its sources: the game's texture, an installed font, or a picture in `ui\art\` with its licence. No hand-edited
   output; the same sources give the same pixels. A picture a person drew for one piece goes in `ui\art\pieces`
   (`<piece>.png`, with its ART entry): the build puts it in the piece's place (`tools\pieces.py`); a nameplate icon's one
   picture goes in its large cell and its small ones.
6. **Transparency is handled properly.** Resize premultiplied (colour times alpha), and keep hard edges where the
   game's texture is drawn with on/off transparency.
7. **Pieces the game turns or animates** are drawn as they should look at every angle (the map's balls are drawn
   upright by the DLL, so their light never turns).

## Checking a piece

- **At the game's size.** `tools\assetcheck.py` reduces the HD picture to the game's size (the way the GPU averages
  it) and compares it with the game's, texel by texel: shape (where it is drawn), alpha and colour; for letters, where
  their ink sits and how big, not their weight. The build runs it on every piece in `tools\asset_registry.py`.
- **The pass mark is 85** (100 is the game's own picture). A piece under it is listed in ASSETS.md until it is reworked or
  accepted as it is; the decision and its date go in the registry (`decision`). An intended difference is described there
  too (`design`).
- **In the game's own scene.** Replay a capture of the screen it appears on (`dll\replay_cap.exe`) and compare the
  piece at screen size with the game's.
- **Before it is shown or installed, every time it changes.** Run the check on the piece and compare its score with
  the one before: a change is reported with both scores and the side-by-side. A piece that is fitted (its outline, its
  shading) is fitted by the check's own score, searched, not by eye.
- **No score falls unnoticed.** Each check's score is recorded in `tools\asset_scores.json`. The build stops when one
  falls more than half a point below it; the new score is recorded (`tools/review.py`, or `assetcheck.py ... --accept`)
  after the change has been reviewed with its scores.
- **The picture checked is the one the game gets.** One game texture can have two names (the submenu triangles' sheet
  is also the title letters' sheet; the chat's green bracket ball is the compass dot): the DLL uses only the first
  picture for a texture. The packer stops on a second main picture for one texture (`dup:` marks a known one), and a
  piece's check names the picture that is shipped.
- **A cell with more than one use is checked in each.** A cell the game, xihdui or ximap draws for more than one thing
  (in another tint, or as a frame of an animation) is listed in `docs/PROTOCOL.md` section 8. Its new picture is checked
  in every use listed there before it is shown (a replay of each, its tint applied) and the table kept up to date. The
  map's arrowhead was the player's point and a frame of the Wide Scan arrow: changed for one, it broke the other.
- **ximap's arrow is checked against every new pack.** The build runs ximap's arrow check on the pack it made
  (`XM_HDPACK=<pack> python ..\ximap\tests\test_layout.py --only point_red`): it fails on a pack that breaks
  ximap's red point. Skipped, with a line saying so, when ximap is not checked out beside xihdui.
- **Trade-offs are raised early.** Where a piece cannot match the game without one (accuracy against a pair matching, a
  sharp edge against the game's stepped one), the choices and their scores are put up for review before it is finished.

## Recording a piece

Every piece has an entry in `tools\asset_registry.py`: its tier, how it is made, what it is made from, the source's
licence, whether the source is in the repo, the rectangles it is checked on, and any intended difference.
ASSETS.md's tier table is written from it (`tools\asset_table.py`); its sections say how each piece is made. A
licensed source names its author, title, link, licence and the changes made to it (as CC BY asks), in the row of every
piece it is used in, not only once.

- **Every picture in the repo is recorded.** Each file in `ui\art` and `ui\prompts` has an entry in the registry's
  `ART`: who made it, its licence, and the pieces it is in.
- **Every texture replaced is checked, or the registry says why not** (`UNCHECKED`), and every piece with no check
  says how it is judged instead (`JUDGED`).
- **Every font used is in `FONTS`**, even one a script reads directly.
- `tools\assetaudit.py` checks all three, and that ASSETS.md's tables list exactly the registry's pieces and fonts:
  `tools\release.sh` makes no zip and `build.py --check` stops when it finds a gap.
- **A decision keeps its evidence.** A decision names its date; the scores it was made on are in ASSETS.md's tier table
  and `tools\asset_scores.json` at the commit that recorded it, and `assetcheck.py` run at that commit draws the
  side-by-side again. The side-by-sides themselves are never committed: they hold the game's pixels.

## Voting

An exception to the tier rule is voted on in its GitHub issue ("Asset proposal"): a thumbs up or down on the first post,
open for at least a week. The maintainer decides ties and may decline; the result, its date and a link to the issue
go in the piece's `decision` in `tools\asset_registry.py`, so it shows in ASSETS.md.

## Contributing a replacement

(Step by step: [CONTRIBUTING.md](../CONTRIBUTING.md#art).)

1. Its tier, with proof: the source's link, author, licence and date (and the source file where there is one: SVG,
   PSD, a model); for S, how it was made.
2. The native-size check of the new piece and of the one it replaces, side by side.
3. A replay of the screen it appears on, the old piece and the new one in the same scene.
4. Its registry entry and its section in ASSETS.md.

It is accepted when it is made at a higher tier than the piece it replaces and, on review (or by a vote), matches the game
at least as well.

## Releasing

Before a release that changes art: the native-size check run and its flags decided on, the replay looked at,
ASSETS.md's tables written (`tools\work.py land` does it) and the change's `changes/<name>.md` line. The release itself
is made on GitHub ([RELEASING.md](RELEASING.md)).
