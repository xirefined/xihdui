# Contributing to xihdui

Anything helps: a picture, a bug report, a screenshot of something blurry, a fix. Nothing here is finished, and everything
is meant to be replaced by something better.

## How things work here

- **Everything is out in the open.** Every picture's maker, source, licence and tier is in [ASSETS.md](ASSETS.md), and how
  AI was used: the code is written by AI (Claude) and checked in game by a person; no art is made or enlarged by AI models.
- **Pieces are ranked by how they are made**, S (a person drew it) to F ([tiers](ASSETS.md#tiers)). A new piece may
  replace one of a lower tier. Exceptions are voted on ([rules](docs/ASSET_RULES.md#voting)).
- **Each piece has a score**: how closely it matches the game's own picture at the game's size. Looking better than the
  game is the point, so a low score can be right; it just has to be on purpose and said.
- **Nothing of Square Enix's is added**, and no font that can't be shared. No screenshots of the game in commits either;
  attach them to issues and pull requests.

## Art

What would help most is ranked in [What to redo next](ASSETS.md#what-to-redo-next).

You need the game with xihdui installed and built, and any paint program.

1. **Pick a piece** and say so in an [asset issue](https://github.com/petreman/xihdui/issues/new/choose), so two people
   don't draw the same one.
2. **See the game's picture.** In `addons\xihdui`, run `try.cmd <piece>` (`try.cmd --list` names them all). It opens the
   game's picture beside xihdui's, with the score.
3. **Draw yours** as a PNG with transparency, any size (at least eight times the game's; it's resized).
4. **Try it:** `try.cmd <piece> --with mine.png`. It takes about 15 seconds and changes nothing. Add `--install` (and `--watch`: again at each save) to see
   it in game (`/addon reload xihdui`); `build.cmd --force` puts everything back.
5. **Send it** in the issue: the PNG, your source file if you have one (SVG, PSD, Blender), the name to credit, and a
   licence (CC0 or CC BY 4.0, please). That is enough: someone can add it for you.

To add it yourself, in a pull request:
- the picture as `ui/art/pieces/<piece>.png`,
- its entry in `ART` in `tools/asset_registry.py` (who made it, licence, pieces), and the piece's new tier, sources and
  licence in `PIECES`,
- its row and credit in `ASSETS.md`, and what changes in a small file in `changes/` (its README says how).

`python tools/assetaudit.py art` says if a picture is missing its record. The tables in ASSETS.md, the
changelog and the version are written when a change lands, so leave those.

Pieces drawn from a **font** (names, menus, titles) take a font, not a picture. Know a closer one, or a free one for
Mistral? In the repo, `python tools/fontmatch.py yours.ttf` scores it against the game's own letters, beside the fonts in use; then
open an asset issue with what it says.

## Bugs

`/xh report`, then a [bug report](https://github.com/petreman/xihdui/issues/new/choose). For something drawn wrong,
`/xh capture` while it's on screen makes it replayable offline, which is usually what gets it fixed. A capture holds
everything on screen, chat and names too: look before you share.

## Code

**Using an AI assistant?** It reads [AGENTS.md](https://github.com/petreman/xihdui/blob/main/AGENTS.md) (Claude Code through CLAUDE.md;
most others by themselves; else point it there). It says how everything works, what it can check on your PC, and what not to do.

[TECHNICAL.md](TECHNICAL.md) says how it works and where things are.

- **The addon** (`addon/`, Lua) needs nothing built: edit, `/addon reload xihdui`.
- **The art scripts** (`ui/`, `fonts/`, Python): edit, then `tools\try.cmd <piece>` in the repo. The repo needs one
  whole build first: `python tools\build.py` (it finds the game, or `--game <folder>`).
- **The DLL** (`dll/`, C): `bash dll/build.sh 0.0.1` on Linux or WSL, with `gcc-mingw-w64-i686`.
- **Tests:** `bash tests/run.sh` (LuaJIT). GitHub runs these, the DLL build and the asset audit on every pull request.
- **Shared captures.** `captures\` holds the project's own screens as the game's calls only: no game art, chat or names. After a build,
  `python tools/sharecap.py fill` takes the art from your game and puts them in `fonts\out\shared`, for the commands below.
- **Your own captures**, for a screen that is not there. Make some (`/xh capture`), keep the old
  DLL or HD files, and compare:

  `python tools/regress.py --dll dll/xihdui-0.0.1.dll --base old.dll --captures <folder of captures>`

  `python tools/regress.py --dll dll/xihdui-0.0.1.dll --base-hd <old .bin files> --captures <folder>` for art

  It lists each screen that changed and draws old, new and the difference. The author runs the whole set before merging.

**A change in its own copy:** `python tools/work.py new <name>` makes one beside the repo, and the author lands it with
`work.py land`, which runs every check and the replay gate. A pull request works the same: a branch, and a file in
`changes/`.

A change should say what it fixes or shows better, and read like the code around it. AI-written code is welcome: say so,
and that you checked it in game. AI-generated or AI-upscaled **art** is not.

## Licence

Code you contribute is MIT, as the project. Art keeps the licence you give it, with your name on it.
