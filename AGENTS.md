# xihdui, for an AI working on it

For any coding assistant (Claude, Codex, Copilot, ...) and the person using it. People's version: [CONTRIBUTING.md](CONTRIBUTING.md).

## What it is

An [Ashita v4](https://www.ashitaxi.com/) addon that draws FINAL FANTASY XI's text and interface again at the screen's resolution.
A Lua addon loads a 32-bit DLL; the DLL hooks the game's Direct3D 8 device and changes what is drawn. **No game file is ever
changed.** The HD files are built on each player's PC from their own game and fonts. How it works in detail:
[TECHNICAL.md](TECHNICAL.md).

| Folder | What |
|---|---|
| `addon/` | Lua (LuaJIT): settings (`hdui_core.lua`), window (`hdui_ui.lua`), commands (`xihdui.lua`). `xiupdate.lua` and `xireport.lua` (and its test) are shared by six addons, the same file in each: changed here, then `python tools/suite.py sync` |
| `dll/` | C: `hdui.c` (text, textures: in pieces by feature, `dll/hdui/*.c`, included in order at its end and not compiled on their own), `canvas.c` (the menus' HD canvas), `uiscale.c`, `replay_cap.c` (plays a recorded frame offline) |
| `fonts/`, `ui/` | Python that makes the letters and the pictures |
| `tools/` | the build, checks, gate, landing, release; `dev.py` is a contributor's way in |
| `captures/` | 33 of the gate's screens without game art, chat or player names (`tools/sharecap.py`) |
| `docs/`, `research/` | rules and findings; read before redoing an investigation |

Names: the project was called hdui. Exports (`hdui_*`), files (`hdui_*.bin`) and many comments still say so, on purpose.

## Two kinds of copy: find out which you are in

- **The author's PC** has `local.ps1`, `fonts/out/regress/captures` and a `main` folder other sessions share. Everything below applies.
- **A contributor's clone** has none of those. Start with `python tools/dev.py setup`. You can't run the replay gate or see the
  author's screens, only the 33 shared ones (`captures/`); say so rather than guess, and never weaken a check to get past it. What
  you can run is marked **(anyone)**.

## Making a change

1. **Own copy.** Author's PC: `python tools/work.py new <name>`, and never edit the folder with `main` checked out (other
   sessions may be in it). Contributor: a branch in your fork.
2. **Say what changes** in `changes/<name>.md`: lines starting `- `, as they will read in the changelog.
   Never edit `CHANGELOG.md`, `addon.version`, or the tables in `ASSETS.md` between `<!-- ... table: -->` marks: landing writes them.
3. **Change it**, reading like the code around it (comment density, names, idiom). Comments say why, with a date or version
   when something was learned the hard way.
4. **Check it** (below).
5. **Land it.** Author's PC: `python tools/work.py land --wait 60` once the author has seen what they must. Contributor: a pull
   request; the author lands it.

## Checks

| Check | Command | Who |
|---|---|---|
| **What can be checked without the author, at once**, with the shared captures drawn before and after | `python tools/dev.py check` (`setup` first; `install` puts the build in the player's game: ask them) | anyone |
| Lua tests | `bash tests/run.sh` (needs luajit; WSL on Windows) | anyone |
| The DLL compiles | `bash dll/build.sh 0.0.0` (needs gcc-mingw-w64-i686) | anyone |
| Every picture and font recorded | `python -I tools/assetaudit.py art fonts` | anyone |
| HD files | `python tools/build.py` (finds the game; needs numpy and Pillow) | anyone with the game |
| One piece of art, scored and shown | `tools\try.cmd <piece>` (`--list`, `--with mine.png`, `--capture <folder>`, `--install`, `--watch`) | anyone with the game |
| Your own captures, old against new | `python tools/regress.py --dll new.dll --base old.dll --captures <folder>` | anyone with the game, on Windows |
| Everything, and the replay gate | `fonts\build_all.ps1` | the author's PC |
| A release: everything above, the zip, the test of it, its notes | `python tools/release.py` (`--check` first); it publishes nothing | the author's PC |

GitHub runs the first three and refuses game files, DLLs and unrecorded fonts.

**The replay gate** (`tools/regress.py`) plays recorded game frames through the DLL and compares areas of the screen with
pictures the author approved. Each case also runs on 1440p and 1080p screens, and for a release (`build_all.ps1 -Free`) with
only the free fonts; the words read must be the same in all. A stop is not a failure to get past: look at `fonts/out/regress/report` (approved | new |
difference). The author decides on one page: start
`python tools/review.py` for them (before, after, score; Approve and Reject), press nothing on it yourself, and act on what
`--list` says. `--accept` or `--accept-new` only after the author has looked and said yes. A bug fix adds a case, made before the fix from the report's
capture: `python tools/newcase.py <zip|folder|latest> --name <case> --why "..."`. The captures
and pictures hold game content and people's chat: never commit, upload or describe what people say in them.

## Art: the rules people care about most

[docs/ASSET_RULES.md](docs/ASSET_RULES.md) in full. In short:

- **No AI-generated or AI-upscaled art, ever.** You may write code that draws, renders or fits from human-made or licensed
  sources; say so honestly. Tiers S (a person drew it) to F are in [ASSETS.md](ASSETS.md#tiers); a piece takes its lowest
  part's tier; a replacement must be of a higher tier, or be voted in.
- **Record everything:** maker, source, licence, tier in `tools/asset_registry.py` (`PIECES`, `ART`, `FONTS`, `BUNDLED`). A
  piece with no score says in `JUDGED` how it is judged. CC BY credit goes in every piece that uses the source.
- **A person's picture** goes in `ui/art/pieces/<piece>.png`; the build puts it in place.
- Never thicken or thin a font to match the game's pixels. Match the game's light (upper left), colours and edges; don't
  invent shading. Redrawing the shaded nameplate icons in code was tried and rejected: that needs a person.
- Report the score before and after. Lower can be right, but on purpose and said.

## Never

- Commit or ship anything of Square Enix's, a capture (but `captures/`, below), a `.bin`, `.tex`, DLL, or a font outside `fonts/free`.
- Write to the game's files, or automate play on the live servers. Game input is for a private test server only.
- Add to `captures/` by hand, or without looking at every picture `sharecap.py make` writes (its word list does not read the chat's
  font: a name once got that far). It keeps out the names in the untracked `private.txt`.
- Put anyone's name, e-mail, path or chat in the repo. Reports (`xireport.lua`) strip them; keep it so.
- Rewrite history, push, publish, or make releases. The author does that.
- Say something works that you didn't run. Say what you checked, and what you couldn't.

## Things that cost us a day

- **Backslashes in shell heredocs get eaten** (`ui\art` became a control character in the changelog). Write scripts to a file.
- **Line endings are mixed** (LF and CRLF): keep each file's own; read and write with `newline=''`.
- Windows PowerShell 5.1's `Get-Content`/`Set-Content` corrupt UTF-8 (`…`). Don't rewrite files with them.
- **The author's PC hides bugs**: it has every commercial font and a 4K screen. Think of free fonts, 1080p, other UI scales.
- An atlas slot that moves changes how small text looks everywhere: new glyphs are packed last (`late`, `make_glyph_atlas.py`).
- Glyph sets are numbered by position: one not made must leave its number empty (`--no-titles`, `--cells`).
- Builds reuse steps done before, in any copy (`tools/stepcache.py`, kept in `.git/xihdui-cache`; the rest in `.git/xihdui-made`; a player's build has none); so are the DLL's
  compile and tests (`tools/native.py`) and every gate replay: a build with nothing changed takes 10 s, gate and all. Something
  odd? `XIHDUI_CACHE=off`, or `check` to compare every reused step with a fresh one.
- Builds run below normal priority and leave CPU free: the game is often open. Keep it so (`tools/lowprio.py`).
- The Help line and the network arrows follow the clock: they differ between replays unless `clock=` is given.
- FFXI is a 32-bit game on Direct3D 8; DXVK, d3d8to9 and Windows' own d3d8 all have to work, and Wine for the build.

## Committing

Author's sessions: author and committer both `Claude <noreply@anthropic.com>` (`GIT_AUTHOR_*`, `GIT_COMMITTER_*`). Contributors:
your own name; say in the pull request if AI wrote the code and that you ran it. AI-written code is welcome, and the project says
openly that its own is.
