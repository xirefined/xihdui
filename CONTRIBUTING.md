# Contributing to xihdui

Contributions of any size are accepted: pictures, fonts, bug reports, screenshots of something blurry, fixes.
xihdui's scope is the game's text and interface in HD. Keys and input belong in xikeys, and speed in xiperf
([what's out of scope](https://github.com/xirefined/xihdui/blob/main/ROADMAP.md#out-of-scope)). Before a large
change, ask in an issue first. The maintainer answers when they can; a week is normal.

| I want to | You need | Start at |
|---|---|---|
| say something is wrong | the game | [Bugs](#bugs) |
| draw something better | the game, a paint program | [Art](#art) |
| find a closer font | the game, a clone | [Fonts](#fonts) |
| change the code | a clone; the game to see it drawn | [Setting up](#setting-up), then [Code](#code) |
| fix the words | nothing | edit on GitHub |

## How things work here

- **Sources are recorded.** Every picture's maker, source, licence and tier is in [ASSETS.md](ASSETS.md), with how AI was used:
  the code is written with AI (Claude) and tested in game; no art is made or enlarged by AI models.
- **Pieces are ranked by how they are made**, S (a person drew it) to F ([tiers](ASSETS.md#tiers)). A new piece may
  replace one of a lower tier. Exceptions are voted on ([rules](docs/ASSET_RULES.md#voting)).
- **Each piece has a score**: how closely it matches the game's own picture at the game's size. A low score is allowed when the
  difference is intended and stated.
- **Nothing more of Square Enix's is added**: the pictures listed as Square Enix's in [ASSETS.md](ASSETS.md) (the
  security token, the PlayOnline logo, the title logo, the expansion banners, the chest and the E ball) are the only
  ones, kept by the maintainer's decision. No font that can't be shared either. No screenshots of the game in commits either;
  attach them to issues and pull requests.
- **The maintainer reviews every change**, and compares what changes on screen before it is merged.

## Bugs

`/xh report`, then a [bug report](https://github.com/xirefined/xihdui/issues/new/choose). For something drawn wrong,
`/xh capture` while it's on screen makes it replayable offline, which makes most drawing bugs fixable. A capture holds
everything on screen, chat and names too: look before you share. It is never added to the repo.

## Art

Pieces to redo are ranked in [What to redo next](ASSETS.md#what-to-redo-next). A piece with an issue of its own (label
`asset`) has what "done" means there: the size, the cell and the score to beat (written by `tools/asset_issues.py`).

You need the game with xihdui installed and built, and any paint program. No clone.

1. **Pick a piece** and say so in an [asset issue](https://github.com/xirefined/xihdui/issues/new/choose), so two people
   don't draw the same one.
2. **See the game's picture.** In `addons\xihdui`, run `try.cmd <piece>` (`try.cmd --list` names them all). It opens the
   game's picture beside xihdui's, with the score.
3. **Draw yours** as a PNG with transparency, any size (at least eight times the game's; it's resized).
4. **Try it:** `try.cmd <piece> --with mine.png`. It takes about 15 seconds and changes nothing. Add `--install` (and
   `--watch`: again at each save) to see it in game (`/addon reload xihdui`); `build.cmd --force` puts everything back.
5. **Send it** in the issue: the PNG, your source file if you have one (SVG, PSD, Blender), the name to credit, and a
   licence (CC0 or CC BY 4.0). It can be added to the repo for you.

To add it yourself, in a pull request:
- the picture as `ui/art/pieces/<piece>.png` (make the `pieces` folder if it isn't there),
- its entry in `ART` in `tools/asset_registry.py` (who made it, licence, pieces), and the piece's new tier, sources and
  licence in `PIECES`,
- its row and credit in `ASSETS.md`, and what changes in a small file in `changes/` ([how](https://github.com/xirefined/xihdui/blob/main/changes/README.md)).

`python tools/dev.py check` in a clone says if a record is missing. Leave the tables in ASSETS.md (written when a change
lands), and the changelog and the version (a release writes them, from the `changes/` files): a pull request that
touches either is refused. Changes are released together, now and then ([docs/RELEASING.md](docs/RELEASING.md)).

## Fonts

Names, menus and titles are drawn from fonts: they take a font, not a picture. A closer font, or a free one for Mistral, is welcome.
In a clone that is [set up](#setting-up), `python tools/fontmatch.py yours.ttf` scores it against the game's own letters, beside
the fonts in use ([how close each is now](docs/fonts.md#how-close-they-are)). Then open an asset issue with what it says.

## Setting up

For the code, the fonts and the art scripts. Clone the repo anywhere (not into the game's folder) and, in it:

```
python tools/dev.py setup
```

It lists what this PC has and what is missing, with the command that gets it, makes the HD files for the first time (2 to 10
minutes) and keeps how things are drawn now, to compare with. Run it again until it says Ready. Ashita or Windower installed
outside the game's folder: `python tools/dev.py setup --addon "<its addons\xihdui folder>"` (it's remembered).

| You need | For |
|---|---|
| Python 3.10 or later, with numpy and Pillow | everything |
| The game, with a [release](https://github.com/xirefined/xihdui/releases) of xihdui installed and played with once | anything drawn (some of the game's pictures exist only in its memory, and xihdui saves them as it sees them) |
| WSL (`wsl --install`) with `gcc-mingw-w64-i686` and `luajit` | the DLL and the Lua tests; without them, GitHub runs those on your pull request |

On Linux there is no WSL to install, and the captures can't be drawn. With the game in a Wine prefix, point `--addon`
at the `addons\xihdui` folder inside it.

## Code

[TECHNICAL.md](TECHNICAL.md) says how it works and where things are. **Using an AI assistant?** It reads
[AGENTS.md](https://github.com/xirefined/xihdui/blob/main/AGENTS.md) (Claude Code through CLAUDE.md; most others by themselves;
else point it there).

1. **A branch, and the change.**
   - The addon (`addon/`, Lua) needs nothing built.
   - The art scripts (`ui/`, `fonts/`, Python): `tools\try.cmd <piece>` remakes one piece in seconds.
   - The DLL (`dll/`, C): `dev.py check` compiles it.
2. **Check it:** `python tools/dev.py check` (about a minute). It runs what GitHub runs on a pull request (`tools/ci.sh`, through
   WSL on Windows, and the version and change-file checks; without WSL's compiler and LuaJIT, the steps that need neither, and
   it says which it left to GitHub), makes the HD files, and draws 33 of the
   project's own screens the way they were and the way they are now: each that differs is named, with a picture of old, new and
   the difference. Those screens are in `captures/` as the game's calls only, with no game art, chat or player names; the art is
   taken from your game.
3. **See it in game:** `python tools/dev.py install`, then `/addon reload xihdui` (Windower: `//lua reload xihdui`; a Windower
   folder gets Windower's files). It replaces the xihdui you have. Your settings are kept. To go back, extract the release
   into your Ashita or Windower folder again and run `build.cmd`. Its DLL is named by your commit's build number (`xihdui-0.18.1.7.dll`), because a
   running game keeps a DLL of the same name loaded: installing again without a new commit, restart the game (it says so). [tests/IN_GAME.md](https://github.com/xirefined/xihdui/blob/main/tests/IN_GAME.md) lists what
   only the game can show. The first line of `/xh status` is the build running and when it loaded: check it before you take
   a picture or video of your change, so it shows the build that has it.
   - **Facts about the game come from the game:** frame orders and times, which cell or texture a draw uses, tints,
     offsets, what a value does while you turn or zone. Read them (a capture through `tools/probe.py`, `/xh status`, a log
     on a test server) and say in the pull request where each came from; one you couldn't measure, say so.
   - **A sheet cell with more than one use** (two of xihdui's pieces, or another addon such as ximap that draws it too) is
     checked against every use before it is changed.
4. **Describe the change** in a file in `changes/` ([how](https://github.com/xirefined/xihdui/blob/main/changes/README.md)), as it will read in the changelog.
5. **Open a pull request.** Say how it was checked, and attach the pictures of what changed. GitHub compiles and tests it; the
   maintainer runs it against the full set of recorded screens and merges it.

The maintainer's full build installs with `fonts\build_all.ps1 -Install`: Ashita's and, when `local.ps1` sets
`$windower_dir`, Windower's from the same run, with one version (`-AshitaOnly`: Ashita's alone; [TECHNICAL.md](TECHNICAL.md)).

After pulling main's newest, and before your own change, `python tools/dev.py check` then `python tools/dev.py base`: "before" is
then the newest main.

**A screen that isn't in the set:** record your own (`/xh capture`) and compare with
`python tools/regress.py --dll <new.dll> --base <old.dll> --captures <folder>` (and `--base-hd <old .bin files>` for art).

A few things are the same in all the suite's addons: `addon/xiupdate.lua`, `addon/xireport.lua` (and its test),
`tests/lua51_check.lua` (an addon's Windower files in plain Lua 5.1, nothing of Ashita's; nothing to check without them),
`tools/xiver.py` and its test, `tools/docscheck.py`, the three workflows in `.github/workflows/`, the DLLs' shared code
(`dll/xi_chain.c`, `dll/xi_find.h`, `dll/render_call.h` and its test) and the README's load block (between
`<!-- xirefined:load` and `<!-- /xirefined:load -->`). Change them here, in xihdui. They are kept by the maintainer:
`python tools/suite.py check` names any addon whose copy differs.

A change should say what it fixes or improves, and follow the style of the code around it. AI-written code is accepted if it is
stated and has been run. AI-generated or AI-upscaled **art** is not accepted.

## Licence

Code you contribute is MIT, as the project. Art keeps the licence you give it, with your name on it.
