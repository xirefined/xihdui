# xihdui: guide for AI coding assistants

The guide for people is [CONTRIBUTING.md](CONTRIBUTING.md).

## What it is

An [Ashita v4](https://www.ashitaxi.com/) and [Windower 4](https://www.windower.net/) addon that draws FINAL FANTASY XI's text and interface at the screen's resolution.
A Lua addon loads a 32-bit DLL; the DLL hooks the game's Direct3D 8 device and changes what is drawn. **No game file is
changed.** The HD files are built on each player's PC from their own game and fonts. Details: [TECHNICAL.md](TECHNICAL.md).

| Folder | Contents |
|---|---|
| `addon/` | Lua: what xihdui does on any loader (`xh_app.lua`, plain Lua 5.1: no ffi, no Ashita), settings (`xh_core.lua`, plain too), the DLL's exports declared once for both loaders (`xh_cdef.lua`), Ashita's side (`xh_host_ashita.lua`: the DLL through ffi, chat, the boot file), window (`xh_ui.lua`, imgui), Ashita's entry and events (`xihdui.lua`) |
| `windower/xihdui/` | Windower's entry and side. No ffi: the DLL is its Lua module (`dll/windower/lua_module.c`, built as `xihdui-<v>-windower.dll`); every call that may touch the game's graphics or code is made on the game's render thread (`dll/render_call.h`), never on Windower's; every setting is a command |
| `dll/` | C: `xh.c` (text and textures; its pieces in `dll/xh/*.c` are included in order at its end and not compiled on their own), `canvas.c` (the menus' HD canvas), `uiscale.c`, `replay_cap.c` (replays a recorded frame offline) |
| `fonts/`, `ui/` | Python that makes the letters and the pictures |
| `tools/` | the build, checks, replay gate, landing and release; `dev.py` is the contributor's entry point |
| `captures/` | 33 of the gate's screens without game art, chat or player names (`tools/sharecap.py`) |
| `docs/`, `research/` | rules and findings; read before repeating an investigation |

**Shared with the suite.** These are the same file in all seven addons, changed here first: `addon/xiupdate.lua`,
`addon/xireport.lua` and its test, `tests/lua51_check.lua` (the Windower files `windower/MANIFEST` lists, in plain Lua
5.1), `tools/xiver.py` (the version, the change files, the changelog) with `tools/test_xiver.py`, `tools/docscheck.py`
(the docs against the code), and the three
workflows in `.github/workflows/` (`checks.yml`: `tools/ci.sh` and the pull-request rules; `prepare-release.yml`: a
release made from GitHub; `release.yml`: its GitHub release from `tools/release.sh`'s zips; see docs/RELEASING.md),
and the DLLs' shared code (`dll/xi_chain.c`, `dll/xi_find.h`, `dll/render_call.h` with its test `dll/test_render_call.c`:
docs/PROTOCOL.md).
After changing one, run `python tools/suite.py sync`. The README's load block (from `<!-- xirefined:load` to
`<!-- /xirefined:load -->`) is `suite-load-snippet.md`'s, in the folder the addons are in: `sync` writes it into every
README, and `check` says which differ.

Its internal prefix is `xh_` (its short command's letters): the DLL's exports (`xh_*`), the shared state (`Local\xh_state_<pid>`,
`xh_state_t`), the HD files (`xh_*.bin`), the source folder `dll/xh/` and the addon's `xh_*.lua`.

## Two kinds of checkout

- **Maintainer's:** has `local.ps1`, `fonts/out/regress/captures` and a folder with `main` checked out that other work shares.
- **Contributor's clone:** has none of those. Start with `python tools/dev.py setup`. The replay gate can't run there; the 33
  shared screens can. Say what was not checked, and never weaken a check to get past it. What runs in a clone is marked **any**.

## Making a change

1. **Work in a separate copy.** Clone: a branch. Maintainer's checkout: `python tools/work.py new <name>`. Never edit the folder
   with `main` checked out, and leave other copies alone (`python tools/work.py list`).
2. **Describe it** in `changes/<name>.md`: lines starting `- `, as they will read in the changelog.
   Never edit `CHANGELOG.md`, `addon.version`, `tools/gate-stamp.txt`, or the tables in `ASSETS.md` between
   `<!-- ... table: -->` marks: a release writes the first two, a landing the others. A build's version (0.18.1.7) comes
   from git, never a commit; a release is made only when the maintainer asks, on GitHub (`docs/RELEASING.md`).
3. **Make the change** in the style of the code around it (comment density, names, idiom). Comments say why.
4. **Check it** (below). State what was checked and what could not be.
   - **Facts about the game come from the game, never a guess:** frame orders and times, which cell or texture a draw
     uses, tints, offsets, what a value does while you turn or zone. Read them from it (a capture, `/xh capture`, through
     the replayer: `tools/probe.py`, `tools/capfile.py`; `/xh status`; a log of the value each frame on the test server)
     before building on them, and say where each came from. Not measurable yet? Say so and measure first; don't ship a
     guess as a fact.
   - **A picture or video of a fix is of the build that has it:** the first line of `/xh status` (`//xh status` on
     Windower) is the build running and when it loaded. Reload after installing, and check that before asking anyone to
     look.
   - **A sheet cell with more than one use** is checked against every use before it is changed: two of xihdui's own
     pieces (`tools/probe.py` and the Catalogue list the registry's pieces checked on a cell), or another addon that draws
     it too (ximap draws cells of the game's sheets from xihdui's HD pictures: its `XM_HDPACK=<xh_textures.bin>
     python tests\test_layout.py` tries a pack before it is installed, and the gate replays its cases with ximap over
     xihdui). The tracking arrow's cell 1,41-21,64, for one, is ximap's red arrow and a frame of the game's blue Wide
     Scan arrow.
5. **Land it.** Clone: a pull request. Maintainer's checkout: `python tools/work.py land --wait 60` after the maintainer's approval
   of anything visible, then `python tools/work.py done <name>` from the main folder.

A change to a command, a check or a rule goes into this file and CONTRIBUTING.md in the same change (and see
[Docs: part of every change](#docs-part-of-every-change)).

## Checks

| Check | Command | Where |
|---|---|---|
| What GitHub runs on a pull request (`tools/ci.sh`, `tools/xiver.py`), the HD files, and the shared captures before and after | `python tools/dev.py check` (`setup` first, `--addon <folder>` for an Ashita or Windower outside the game's folder; `install` puts the build in the player's game, Ashita's or Windower's files as the folder is, named by `xiver.py build`: ask them) | any |
| Lua tests, and the build's font choice | `bash tests/run.sh` (needs luajit, and python3 with Pillow for the font choice, skipped without it but on GitHub; WSL on Windows) | any |
| The DLL compiles | `bash dll/build.sh 0.0.0` (needs gcc-mingw-w64-i686) | any |
| Every picture and font recorded | `python -I tools/assetaudit.py art fonts` | any |
| HD files | `python tools/build.py` (finds the game; needs numpy and Pillow) | any, with the game |
| One piece of art, scored and shown | `tools\try.cmd <piece>` (`--list`, `--with mine.png`, `--capture <folder>`, `--install`, `--watch`) | any, with the game |
| Recorded captures, old build against new | `python tools/regress.py --dll new.dll --base old.dll --captures <folder>` | any, with the game, on Windows |
| Everything, and the replay gate | `fonts\build_all.ps1` (`-Install` copies the result into the game, and into Windower's too when `local.ps1` sets `$windower_dir`; `-AshitaOnly`: Ashita's alone; `-Windower <folder>` into that Windower's, the files `windower/MANIFEST` lists). Install both loaders from one run, never two: the version comes from git, and a commit landing in between names the second run's files with another | maintainer's |
| Before a release (optional): the gate on main as it is, with only the free fonts too, and the release rehearsed, its stamp landed (`gatestamp.py check --release` then passes) | `python tools/work.py stamp`, in a copy holding nothing else | maintainer's |
| Before a release: what is in the way, and a rehearsal (the gate with the free fonts, the release GitHub would make, both zips and their test) | `python tools/release.py` (`--check` first); publishes nothing. Windower's zip alone: `tools\release_test.ps1 -Windower` | maintainer's |
| The version, the change files waiting, this checkout's build | `python tools/xiver.py check` (`pending`, `build`) | any |
| The docs against the code (links, commands, `docs/commands.md`) | `python tools/docscheck.py` | any |

GitHub runs `tools/ci.sh` (the Lua tests, the DLL build, the audit, the docs; it refuses game files, DLLs, unrecorded fonts,
and pictures or archives outside `ui/art`, `ui/prompts` and `fonts/free` that `assetaudit.py`'s `ELSEWHERE` doesn't name) on
every push and pull request and on every release tag, and refuses a pull request that sets a version or edits CHANGELOG.md.

**The replay gate** (`tools/regress.py`) plays recorded game frames through the DLL and compares areas of the screen with approved
pictures. Each case also runs on 1440p and 1080p screens and, on every landing and stamp (`build_all.ps1 -Free`), with only the free fonts; the
words read must be the same in all. Differences are in `fonts/out/regress/report` (approved | new | difference). The maintainer
approves or rejects them on one page (`python tools/review.py`); an assistant presses nothing there and acts on what `--list`
says. The page's other view, the Catalogue (`python tools/review.py --portal` opens the page even when nothing waits), shows
every texture xihdui replaces: the game's beside the HD picture, what it is, its mark, and the pieces checked on it with
their scores (`tools/catalogue.py`; `python tools/catalogue.py` prints it). `--accept` and `--accept-new` are used only after that approval. A bug fix adds a case, made before the fix from the
report's capture: `python tools/newcase.py <zip|folder|latest> --name <case> --why "..."`. Captures and approved pictures hold game
content and chat: never commit, upload or describe what people say in them.
What the gate covers: `python tools/coverage.py` lists the registry's pieces no case draws inside a region it compares, and
cases whose regions show no replaced picture; `--captures <stamps>` says which captures show the uncovered pieces, with
the `newcase.py` command for each (a test server tour that opens every menu takes such captures).

**Reading a capture**: `tools/capfile.py` reads `capture.txt` (each draw: its render target, texture, vertices, box, UV) and
`text.txt` (the runs) once for every tool, and finds the game folder, the main folder, the newest DLL and the HD files; a new
tool uses it rather than parsing again.

**What is drawn at a spot** of a capture: `python tools/probe.py <capture|latest> --label Ammo` (or `--at x,y`, `--box ...`, in the
replayed picture's pixels). It lists each draw there: the game texture (named when it is one of `fonts/out/ref`), its cell, the HD
picture xihdui binds instead, the registry's pieces checked on that cell and their scores; and writes one sheet with the spot
replayed as the game draws it, with `hdart=0` and with xihdui, beside each draw's game cell and HD cell.

**Tuning a constant**: `python tools/sweep.py <capture|latest> --vary SLOT_CLOSE=1.5,2.5,3.5 --label Ammo` (or `--box`). The
capture is replayed with each value (several `--vary` for combinations) and the same cut of every replay laid out on one labelled
sheet, the source as it is first (`--game` adds the game's own). A look constant in `dll/xh/tune.c` needs no build (the replayer
takes `tune=NAME:value`); any other `#define` or `const` in `dll/` is compiled once per value.

**In the game**, the look constants in `dll/xh/tune.c` change without a build: `/xh tune` lists them, `/xh tune NAME value` sets
one at once and keeps it in `tune.txt` in the addon folder (read whenever xihdui loads), `/xh tune reset` puts them all back. A
value kept for good is written into `tune.c`, so the replay gate checks it; a constant tried often is moved into `tune.c`.

**A crash**: `python tools/crashmap.py [report.txt | latest]` turns each `xihdui-<v>.dll+0x...` in a crash report into the function,
source line (inlined callers too) and that version's code, from the build's twin with debugging information
(`dll/debug/xihdui-<v>.dll`); a version without one is built again from its commit.

## Art

[docs/ASSET_RULES.md](docs/ASSET_RULES.md) in full. In short:

- **No AI-generated or AI-upscaled art.** Code that draws, renders or fits from human-made or licensed sources is allowed, and is
  recorded as such. Tiers S to F are in [ASSETS.md](ASSETS.md#tiers); a piece takes its lowest part's tier; a replacement must be of
  a higher tier, or be voted in.
- **Everything is recorded:** maker, source, licence and tier in `tools/asset_registry.py` (`PIECES`, `ART`, `FONTS`, `BUNDLED`). A
  piece with no score says in `JUDGED` how it is judged. CC BY credit goes in every piece that uses the source.
- **Pictures drawn by a person** go in `ui/art/pieces/<piece>.png`; the build puts them in place (a piece in several places has
  `<piece>.1.png`, `.2`...; one whose places are one picture, `same` in the registry, takes one `<piece>.png` for all).
- A font keeps its own weight. Light (upper left), colours and edges match the game's; no shading is invented.
- Report the score before and after. A lower score is allowed when it is intended and stated.
- An issue for each piece to redo: `python tools/asset_issues.py` writes them into `out/issues/` from the registry and the ranking
  (one a row of "What to redo next", then every tier C piece; never the rest of a sheet as a whole), with `gh` commands and the pinned issue's body. It posts
  nothing, and puts no picture of the game's in an issue: that is the maintainer's call (the files mark where).

## Docs: part of every change

A change isn't done until every doc that states what it changed says the new thing. The docs are public: short
sentences, "you", plain words, and no one's name, path or PC; "the maintainer" where a role is needed.

| When you change | Also update |
|---|---|
| A command, its arguments or its reply | `docs/commands.md` (its settings part is made by `tools/gen_commands.lua`: run it, don't edit by hand); the README's Commands table if listed there; the reply or help text in the code |
| A setting or its default | `docs/commands.md` (made by `tools/gen_commands.lua`); the README's Settings if it names it; its tooltip in the settings window |
| Anything a player sees or does differently | a `changes/<name>.md` line, and the README section that describes it |
| A feature added, changed or removed | `docs/features.md`, and the README's What you get if it's big enough to be there |
| A message the addon prints | the README's Troubleshooting, if it quotes the message |
| A file, folder, build or test command | TECHNICAL.md (its Map and build section), CONTRIBUTING.md's steps, this file's Checks |
| How it works (threads, hooks, the game's code) | TECHNICAL.md, and its Invariants if one changes |
| Something only on Ashita, or only on Windower | say which, wherever the fact is stated |

Before you finish, search the docs for the old name, value or message (`git grep -n "<old>" -- "*.md"`) and fix every
hit. Then say in your report which docs you changed, or why none needed it.

`python3 tools/docscheck.py` checks what a script can: every relative link and #anchor, every command the code
answers named in the docs and every documented command still in the code, and `docs/commands.md` as `tools/gen_commands.lua` makes it. `tools/ci.sh` runs it
on every pull request, and `.claude/settings.json` runs it when Claude Code stops, after a change: it hands back any
fault once. A command left out of the docs on purpose goes in its `undocumented` list, with why.

## Never

- Commit or ship anything of Square Enix's beyond the pictures ASSETS.md lists as Square Enix's (token, PlayOnline
  logo, title logo, expansion banners, chest, E ball: the maintainer's decision), a capture (other than `captures/`), a `.bin`, `.tex`, DLL, or a font outside `fonts/free`.
- Write to the game's files, or automate play on the live servers. Game input is for a private test server only.
- Add to `captures/` by hand, or without looking at every picture `sharecap.py make` writes (its word list does not read the chat
  font). It removes the names listed in the untracked `private.txt`.
- Put anyone's name, e-mail, path or chat in the repo. Reports (`xireport.lua`) strip them.
- Rewrite history, push, publish, or make releases.
- Say something works that was not run. Say what was checked and what could not be.

## Pitfalls

- **Backslashes in shell heredocs are eaten** (`ui\art` can become a control character). Write scripts to a file.
- **Line endings are mixed** (LF and CRLF): keep each file's own; read and write with `newline=''`.
- Windows PowerShell 5.1's `Get-Content`/`Set-Content` corrupt UTF-8 (`…`). Don't rewrite files with them.
- **One PC hides bugs**: consider the free fonts, 1080p and 1440p, and other UI scales.
- An atlas slot that moves changes how small text looks everywhere: new glyphs are packed last (`late`, `make_glyph_atlas.py`).
- Glyph sets are numbered by position: one not made must leave its number empty (`--no-titles`, `--cells`).
- A clone's builds reuse steps done before (`tools/stepcache.py`, kept in `.git/xihdui-cache`; the rest in `.git/xihdui-made`), as do
  the DLL's compile and tests (`tools/native.py`) and gate replays. `XIHDUI_CACHE=off` turns it off; `check` compares every reused step
  with a fresh one. A player's build has no cache.
- A DLL of the same version reinstalled while the game is open keeps the loaded one until the game restarts.
- Builds run below normal priority and leave CPU free, because the game may be open (`tools/lowprio.py`).
- The Help line and the network arrows follow the clock: they differ between replays unless `clock=` is given.
- FFXI is a 32-bit game on Direct3D 8; DXVK, d3d8to9, dgVoodoo2 and Windows' own d3d8 all have to work, and Wine for the build.

## Committing

Use your own name, and say in the pull request if AI wrote the code and that it was run. A commit made by an assistant names the
assistant as author and committer.
