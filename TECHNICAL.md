# xihdui: technical notes

How xihdui works, how it is built and tested. For installing and using it, see [README.md](README.md); for every
asset's source, licence and score, [ASSETS.md](ASSETS.md).

## Map

### Contents

- [How it works](#how-it-works): what the DLL changes in the game's drawing, and on which thread.
- [The build](#the-build-what-is-made-on-the-players-pc): how `build.cmd` makes the HD files on the player's PC.
- [Building from source](#building-from-source): the full build, for contributors.
- [Landing a change](#landing-a-change): how a change gets onto main.
- [Releases](#releases): the release tools and workflows.
- [Finding the game's code](#finding-the-games-code): byte patterns instead of addresses.
- [Tests](#tests): what each test checks.

### Where things are

- `addon/` the addon: what it does on any loader, the settings model, Ashita's entry, side and settings window
- `windower/` Windower's entry and side (`windower/xihdui/`) and `windower/MANIFEST`, the files Windower's zip gets
- `dll/` the native part: `xh.c` and `dll/xh/*.c` (the device hooks, drawing, textures, letters, the Help line, the
  title screen), `canvas.c` (the 4x menu canvas), `uiscale.c` (the UI scale while the game runs), `crashrec.c` (the
  crash recorder), `xi_find.h`, `xi_chain.c` and `render_call.h` (the suite's shared code), its build script, test harnesses and a
  capture replayer (`replay_cap.c`)
- `fonts/` the scripts that make the letters, and `build_all.ps1` (the project's own build)
- `ui/` the scripts that draw each HD picture (and `ui/prompts/`, Kenney's Input Prompts, CC0; `ui/art/`; `ui/models/`,
  the 3D models pictures are rendered from in Blender, with `ui/render_metal_ball.ps1` and `ui/render_badges.ps1`)
- `tools/` the build (`build.py`, `build.cmd`, `fontroles.py`, `game_refs.py`, `texture_table.py`), the texture
  packer, the Help line index, capture and asset checks, the release scripts and their tests, the remote control
  script (`remote.ps1`: the addon reads its commands only where its `remote\` folder exists, which the script makes;
  a player's install has none)
- `changes/` what each change waiting for a release says in the changelog
- `captures/` recorded screens that can be shared: the game's calls only (`tools/sharecap.py`)
- `tests/` the addon's tests (LuaJIT) and the in-game checklist
- `docs/` how assets are made and judged, and how the suite's mods talk (`PROTOCOL.md`); `research/` notes from
  investigations

### Invariants

- **Invariant:** no game file is changed. The HD files are built on the player's PC from their own game, and nothing
  of the game's is committed (`tools/ci.sh` refuses .tex, .bin, .dat and the like).
- **Invariant:** every hook, texture and bind is made on the thread that draws: on Windower through `render_post`
  (`dll\render_call.h`), on Ashita at a `d3d_present` ([How it works](#how-it-works), last point). Making one straight
  from a command or a load breaks this. **Invariant:** Windower's Lua thread never waits for a frame (the render thread
  may be waiting for it).
- **Invariant:** the game's code is found by its bytes, never at a fixed address (`ffx_find`, `dll\xh\gamecode.c`;
  `xh_code_find` for the UI scale). Where a pattern is missing or found twice, that feature does nothing. Only the
  Window Effect's speed changes the game's code.
- **Invariant:** the game's state blocks never capture xihdui's textures, and `GetTexture` answers with what the game
  bound. Nothing xihdui has let go of stays noted as bound on stage 0: an install, an uninstall, a Reset and a texture
  pack loaded again each go through `stage0_reset` (`dll\xh\states.c`), as the state block hooks bind back what is
  noted there.
- **Invariant:** the files the suite shares (`xiupdate.lua`, `xireport.lua` and its test, `tests/lua51_check.lua`,
  `tools/xiver.py` and `tools/test_xiver.py`, `tools/docscheck.py`, the three workflows, `xi_find.h`, `xi_chain.c`,
  `render_call.h` and its test, the README's load block) are changed here and copied to the other mods by
  `tools/suite.py`. `python tools/suite.py check` names any copy that differs.

## How it works

xihdui is an Ashita v4 and Windower 4 addon (`addon\`, LuaJIT on Ashita; `windower\xihdui\`, plain Lua 5.1, on
Windower) that loads a native DLL (`dll\`, C, built with MinGW). The DLL hooks
the game's Direct3D 8 device (its vtable, after checking each slot) and changes what is drawn, never a game file:

- **Names and damage numbers**: the game draws them letter by letter from a 256x256 font sheet. The DLL swaps in an
  HD copy of that sheet (`xh_sheet.bin`) on full-size targets, and relays out whole runs of letters from an HD
  glyph atlas (`xh_glyphs.bin`) with the font's own spacing (advance widths and kerning) or Square Enix's.
- **Menus**: the game draws its interface into a small render target and stretches it to the screen. The DLL
  (`dll\canvas.c`) redirects that target to one 4x larger and scales the game's draws into it, so menu letters
  (relaid out from the atlas's small-font sets) and pictures land at full resolution.
- **Pictures**: each game texture xihdui replaces is recognised by its size, format and an FNV-1a hash of its first
  level (`tex_hash`); the HD picture (`xh_textures.bin`) is bound in its place on the canvas. Some sheets are
  marked so the DLL draws their letters itself (window titles, the title screen's buttons, the character list).
- **The big font** (the chat log, the Help line): its 2048x4096 sheet replaced by a 2x one (DXT5), its letters'
  widths and kerning in `xh_bigfont.bin`; the Help line is drawn whole and scrolled on xihdui's own clock, from the
  game's help lines (`xh_help.bin`).
- **State blocks**: the game's state blocks never capture xihdui's textures (`hk_CreateStateBlock`,
  `hk_CaptureStateBlock`), and `GetTexture` answers with what the game bound.
- **Button rims**: menu buttons (the title and character screens', Config's, Yes and No, and in-game) are drawn as a black
  shadow a few pixels down and right, then the button added onto it, so along its top and left the button is added to
  the scene behind: a light, see-through rim. With Button shading even, a body that has such a shadow is drawn blended
  instead (`dll\xh\draw.c`, `rim_body`). How the rim is made and how to find its draws come from portfix's research
  ([voetre/portfix](https://github.com/voetre/portfix), MIT, docs/TECHNICAL.md "Menu button rims"); with portfix's own
  fix loaded too, whichever sees the draw first fixes it and the other finds it fixed.
- **The game's code**: only the Window Effect touches FFXiMain.dll's code (below).
- Exports keep their `xh_` names (xirange calls `xh_targetrow`; its distance comes from its shared block,
  `Local\xirange_<pid>`, read at each Present). A crash recorder
  (`dll\crashrec.c`) writes a minidump and xihdui's last events on an access violation in d3d8, d3d9 or xihdui. It
  sees the exception before anything that may handle it: when the game goes on drawing, the report says it was
  handled, and the next may be written (five a session at most).
- **The thread that draws**: the device is not made for two threads, and neither loader runs an addon's load, unload
  and commands on the thread that draws. Windower runs its Lua on a thread of its own; Ashita runs them on the thread
  the command came on (2026-11-30: a command on one thread, the game drawing on another); only Ashita's `d3d_*` events
  come on the thread that draws. So every hook, texture and bind is made there. On Windower each call into the DLL
  that may touch the device or the game's code is posted with a copy of what it takes (`render_post`,
  `dll\render_call.h`, the suite's shared copy) and made at the next Present after every call posted before it
  (xihdui's own Present hook makes it once installed, a Present hook of the header's before that). Windower's thread
  never waits for it: Windower's render thread may itself be waiting for that thread to take an event (a key), and a
  wait for the frame held both until it ran out (frames of exactly 5 s at zone changes, 2026-12-01). A call that gives
  nothing back returns at once; one with a result, or a buffer to fill, suspends the coroutine that made it (the module
  yields). The entry (`windower\xihdui\xihdui.lua`) runs xihdui's work as tasks, coroutines made one at a time in the
  order they came (the start at the first frame after the load event, each command, each frame's own), and goes on
  with a suspended one at a later prerender once its call is made (`collect`). Code that may wait inside a `pcall` uses
  `H.pcall` (Lua 5.1 cannot suspend inside `pcall`). With no frame, a task simply waits. A call posted by a Lua state
  unloaded since (a reload) is not made. The calls that touch neither (the process, the build's window, flags, look
  constants and counters: `cdef.direct` in `addon\xh_cdef.lua`) are made at once. The entry unloads as Ashita's does
  (`xh_uninstall_later`). On Ashita the entry
  (`addon\xihdui.lua`) makes the load at the first `d3d_present` after it and each command at the next one, and hands the unload to the DLL
  (`xh_uninstall_later`), whose own Present hook makes it once that frame is presented. Ashita never waits for the
  frame: its Present runs the addon's `d3d_present` (the same Lua) before the device's, so a wait would hold for good.
  An install makes any unload still waiting first (this copy's and other copies', `xh_unload_settle`), so a reload's
  unload never comes after its load. A copy unloaded under a hook that cannot be asked stays in its chains, passing
  calls on; once another copy is installed, that copy's menu canvas lets go of what it held too (`canvas_sleep`,
  `dll\canvas.c`), its hooks keeping their places for a later load of the same copy.
- **Tracing loads and unloads**: make an empty `chain.log` in the addon folder, and at each install and uninstall the
  DLL appends every slot it hooks: the vtable's entry, the next in its chain and the module each is in, with the frame,
  the thread and whether the copy was left in place (`soft`). It is flushed at once, so a crash right after keeps it.
  The file is looked for at each install: delete it and reload xihdui to stop (`dll\xh\install.c`, `chain_log`).

## The build: what is made on the player's PC

`tools\build.py` makes every HD file; a release's `build.cmd` runs it, and so does the project's own
`fonts\build_all.ps1`. Each step runs only when what it makes is missing or older than what it is made from. The
builder's own files are also checked by content (`<work>\builder.fingerprint`): a release's files keep the dates
stored in its zip, so after an update every step is made again once.

1. **Fonts** (`tools\fontroles.py`): fourteen roles (names, damage numbers, the menu font, window titles, the big
   font's Latin and kana, ...). For each, the made-with font, a free alternative, another font (untested) or none.
   Fonts are found by their family and style names (Pillow), in the addon's `fonts\` folder, the PC user's and Windows'
   font folders and, last, the free ones that come with xihdui (`fonts\free`; a release's `builder\fonts\free`). A
   first build shows what each part gets and which have no free font (`explain_fonts`). The answers are kept in `<work>\fonts.json` and handed to the scripts in
   `XIHDUI_FONTS`.
2. **The game's textures** (`tools\game_refs.py`): most are read from the DAT files by their texture names
   (ROM\119\51.DAT, 119\50, 0\13, 0\14), byte for byte as the game hands them to the graphics card (DXT1/DXT3), and
   written as a capture saves them (`ref\<name>.tex`); each hash is checked against the one xihdui was made with (a
   different one, after a game update, is still used and listed). A few exist only in the game's memory (the big
   font's sheet, the windows' pieces in A1R5G5B5, xiperf's uncompressed copies): the build writes their sizes and
   hashes to `xh_harvest.txt`, the DLL (`xh_harvest`) saves each the first time the game binds it into the addon's
   `ref\`, and the next build copies those in.
3. **The letters**: the game's glyph cells measured from 51.DAT (`fonts\measure.py`, `dmg_glyphs.py`,
   `small_font.py`), each font fitted to them (`fit_glyphs.py`, the slow step), then the HD sheet
   (`build_hd_sheet.py`) and the glyph atlas (`make_glyph_atlas.py`, sets 0-7).
4. **The pictures**: each drawn by its script in `ui\` (buttons, cursor, bars, windows, compass, ...) from its game
   texture, then packed (`tools\build_textures.py`). Which picture stands for which texture, with its mark and in
   the packing order, is one table, `tools\texture_table.py`; a build step says which of its pairs it made. A new
   picture is a row there and a step in `tools\build.py`; `fonts\out\xh_textures.txt` lists what a build packed.
   Only the letters are needed: a picture's step that fails (a game update that changed its texture, say) is said,
   its pictures left out (the game's own stay there), and the build goes on; `xh_build.txt` names them, and xihdui
   says so in game. `tools\try.cmd` still stops at one, as it works on that piece.
5. **Install**: the .bin files, `xh_harvest.txt` and `xh_build.txt` (the version and the fonts used) copied into
   the addon folder. With `--from-game` (`/xh build`) it asks nothing (a font part with no saved choice takes the
   recommended font; a game not found or Python's libraries missing stop it, saying how) and writes
   `xh_build_done.txt`, which the addon waits for before reloading. A part that had none or the free font for want of
   a better one (not declined) takes the better one once it is on the PC.

`/xh build` starts `build.cmd --from-game` through the DLL (`xh_spawn`, `dll\xh\host.c`), from a thread of the DLL's
own that the game never waits for. Called from the addon itself on Ashita, the game froze for good: Ashita hooks
`CreateProcessA`, and its hook calls `GetWindowTextA` on the game's window, a message only the game's thread answers,
while that thread waits in Ashita's drawing hook for a lock the addon thread holds while it runs a command.
`xh_spawned` tells the addon when Windows would not start it, or hasn't after 15 s.

`build.py --help` lists its options (`--fonts ask|saved|recommended|free`, `--force`, `--skip-fits`, `--check`).

**Linux, Steam Deck and macOS**: xihdui uses nothing Windows-only beyond what Ashita needs, so it should work
wherever Ashita v4 runs, under Wine, Proton or CrossOver (playing there is untested). A release carries its own
Windows Python (`python\`, below), which runs in the game's prefix as it is, so `build.cmd` works there as on Windows
(`/xh build` in game, Proton and macOS not tried): a 0.15.0 release built under Wine 9.0 (WSL,
Ubuntu 24.04) with only the fonts it carries made the same four HD files byte for byte as on Windows, in about seven
times as long. The builder also runs on the system's own Python 3 with numpy and
Pillow, from the addon folder:
`python3 builder/tools/build.py --game <the game folder in the prefix> --install . --work build`. The build looks
for installed fonts only in Windows' font folders, so put font files in the addon's `fonts` folder.

**Game updates**: the one place xihdui changes the game's code (the Window Effect's speed) is found by its bytes
(see "Finding the game's code"), so it survives an update that only moves that code; if an update changes the code
itself, xihdui leaves it alone and windows open at the game's speed until a new version.

## Building from source

A contributor's way is `python tools/dev.py setup`, then `check` and `install` ([CONTRIBUTING.md](CONTRIBUTING.md#setting-up)): it needs
nothing beyond a clone. What follows is the full build.

`fonts\build_all.ps1 -Install` runs `tools\build.py` into `fonts\out`, builds the DLL (`dll\build.sh` in WSL), runs
every test, and copies the result into the game's `ashita\addons\xihdui`. It needs Python 3 with numpy and Pillow,
and WSL with `i686-w64-mingw32-gcc` and `luajit`. The game is taken to be in `C:\Games\FFXI`; if it is elsewhere,
put `$game = '<your game folder>'` in a `local.ps1` beside the README (never committed). `-Fonts ask` chooses the
fonts again, `-Force` rebuilds everything, `-SkipFits` reuses the fits (not after a font changed). Everything built stays in `fonts\out` and is
never committed.

Windower's build goes into `<Windower folder>\addons\xihdui` (the files `windower\MANIFEST` lists, and the HD files).
With `$windower_dir = '<your Windower folder>'` in `local.ps1`, `-Install` installs both loaders from the one run;
`-AshitaOnly` installs Ashita's alone. `-Windower <folder>` names the folder in the command: alone it installs
Windower's only, with `-Install` both. Install both from one run, never two: the build's version comes from git
(`tools\xiver.py build`), and a commit landing between two runs names the second's files with another. (Not
`$windower`: PowerShell's names ignore case, so it would be the scripts' own `-Windower`; the build stops and says so.)
The first line of `/xh status` (`//xh status` on Windower) is the build running and when it loaded: check it after the
reload.

## Landing a change

`python tools\work.py new <name>` makes a copy (a git worktree) with the built files and a link to the gate's captures;
`work.py land` there takes a change to main: one landing at a time, main's newest merged in, the audit, the build, the
tests and the replay gate (every case also on 1440p and 1080p screens; with only the free fonts too) run on the result, the gate's pass recorded (`tools\gate-stamp.txt`, the digest of the code it passed on: `tools\gatestamp.py`), ASSETS.md's
tables written, and main moved on only if it is still where it was. The `changes\` file goes as it is, and no version
is set: a build's (0.18.1.7) comes from git, `tools\xiver.py build` ([docs/RELEASING.md](docs/RELEASING.md)). The gate's approved images are each copy's own;
those approved in it go to the main folder as it lands, and one approved in two places at once stops.

## Releases

How a release is made, step by step: [docs/RELEASING.md](docs/RELEASING.md). The tools:

- `tools/xiver.py` (the same in every xirefined repo): the version (`current`; `build`, a build's from git), the change
  files waiting (`pending`), and the release made in the files (`release X`: `changes/*.md` gathered into CHANGELOG.md
  as `## X (date)`, X set in both loaders' entries).
- `.github/workflows/prepare-release.yml` (Actions, **prepare release**, Run workflow): the release made from main on
  GitHub's runner, once `tools/gatestamp.py check` says the gate passed on main's code; `tools/ci.sh` and
  `tools/release.sh` run on it, then its commit and tag `vX` are pushed and `release.yml` makes the GitHub release with
  both zips, `SHA256SUMS.txt` and the changelog section as notes, marked pre-release. `release.yml` checks the stamp
  (the gate's pass, not the rehearsal) and runs `tools/ci.sh` itself too, so a tag pushed by hand gets those.
- `python tools\work.py stamp`, in a copy holding nothing else, before a release (optional, not required by prepare
  release): the build, the tests and the gate
  on main as it is, with only the free fonts too, then the release rehearsed (`tools\release.py`'s rehearsal), and its
  stamp landed, recording both.
- `python tools\release.py`, in the main folder, before a release: main clean, the gate's stamp main's code, nothing
  private (e-mails, and the words of an untracked `private.txt`), the gate with the free fonts too, then a rehearsal in
  a throwaway copy: the release GitHub would make, both zips, the release test on each. It publishes nothing. `--check`
  says what is in the way; `--bump minor` (major, a version) rehearses that release.
- `python tools\pybundle.py` (once; on Windows or Linux) makes `build\python`: python.org's embeddable Python for 64-bit
  Windows with numpy and Pillow unpacked into it from their PyPI wheels (their tests left out), so a player installs
  nothing. `build.cmd` uses it before any installed Python (`XIHDUI_PYTHON` overrides both). The versions and
  their sha256 are pinned in the script; numpy stays at 1.26, because numpy 2's Windows build calls a function (ucrtbase's `crealf`) that
  Wine 9.0 does not have.
- `wsl -e bash tools/release.sh` builds the DLLs and packs `build\release\xihdui-<version>.zip` and
  `xihdui-<version>-windower.zip` (`windower/MANIFEST`'s files in place of Ashita's): the addon, the DLL, `build.cmd`
  and `builder\` (the scripts, xihdui's own pictures in `ui\art` and every folder in it, Kenney's prompts), the bundled Python (`python\`), the docs. It packs only a
  release as made (`tools/xiver.py packable`: nothing waiting in `changes/`), refuses any .bin, .tex or capture and any font but the free
  ones (`fonts\free`, checked against their recorded sha256), stops when a committed file in `ui\art` or `ui\prompts` is not
  packed (but those it names as never read by the build), and stops if `build\python` is not made (with
  `XIREFINED_CI` set, as on GitHub, it makes it).
- `powershell -File tools\release_test.ps1 [-Windower] [-Fonts <folder>] [-Python <python.exe>] [-Compare <xh_textures.txt>] [-Zip <zip>]` unzips it (`-Windower`: the Windower zip; `-Zip`: one GitHub packed, from a "prepare release" dry run's artifact) into an empty folder,
  runs its `build.cmd` there with the bundled Python (or the one given) and only the free fonts it carries
  (`-Recommended`: this PC's fonts; `-Fonts`: more, as files), checks what it made and that the bundled Python made it, and runs the native
  tests on the result. It holds the result to the maintainer's free-fonts build (`fonts\out\free\xh_textures.txt`, or the one
  given): every texture that build replaced, the zip's build replaces too, but those a clean PC can't have yet (the textures
  saved from the game's memory, and crests from the maintainer's own flag pictures); and xihdui's own crests must be made.

## Finding the game's code

Where xihdui reads or changes FFXiMain.dll, it finds the code with `ffx_find` (`dll\xh\gamecode.c`), the suite's shared
`xi_find` (`dll\xi_find.h`, the same in every mod's DLL: [docs/PROTOCOL.md](docs/PROTOCOL.md)): a pattern of hex bytes, `?` for any byte, searched in the image's executable sections. Only a pattern
found exactly once is used; none, or two or more, and that feature stays off and nothing is written. The `?` bytes
are the ones that change with where the code sits (calls out of the function); offsets and constants must match, so a
pattern still matching means the same instructions. Data addresses are read from the instruction found. A game update
that only moves the code leaves them working; one that changes it switches that feature off (its code was not found
in this FFXiMain.dll) until a new version.

| What | Pattern (2026-10-05 address) | Then |
|---|---|---|
| Window Effect: N, its length in steps | `neg eax; sbb eax, eax; and al, 0xE7; add eax, 25; mov [N], eax` (0x199542) | N's address from the `mov` |
| Window Effect: opening | the time call, another call, `sub [esi+0x26], ax; cmp [esi+0x26], bp; jge` (0x11966c) | the time call is the one replaced; its function must start `mov ecx, [object]; fld [ecx+0x28]`, the same for both |
| Window Effect: closing | the time call, another call, `sub [esi+0x64], ax; jmp` (0x1177a2) | as above |

The Window Effect's steps: xihdui keeps N at 25 x 320 / the speed (8000 at 1x), so a window takes a new step every
frame up to 19,200 FPS. The game holds each window's steps left in a 16-bit signed word set from N, and reads N only
as (N - left) / N, sign-extended and divided in floating point (every reader of N in the 2026-11-02 client, read in
the running game), so N may go up to 32767: 32000 at the slowest speed the DLL takes (0.25x). A frame's steps are
kept to N, so one long frame can't wrap the game's 16-bit subtraction.

| What | Pattern (2026-10-05 address) | Then |
|---|---|---|
| UI scale (`dll\uiscale.c`): the menus' layout rectangle | the menus' set-up: `mov [l], bx; mov [t], bx; mov [r], ax; mov [b], si` | the rectangle's address from the first `mov`; the menu manager is 0x7C before it |
| UI scale: the graphics manager, the app object | the canvas taken to be bound (`mov edi, [eax+0x1E0]; mov ebp, [eax+0x1E8]`); the menu width's getter (`mov ax, [eax+0x14]; ret`) | their addresses from the `mov eax, [..]` before |
| UI scale: a render texture and a depth surface made, a window moved, the chat log laid out | each function's first bytes | called |
| The font table (`xh_fontdump`, research) | its getter: `mov eax, [esp+4]; test; jl; cmp eax, 18; jge; mov eax, [eax*4+table]; ret` (0x1c8c30) | the table's address from the getter |

`dll\test_code.exe <dll> <unpacked FFXiMain image> [load address]` checks this on the real image (never committed;
the 2026-10-05 build's), at both of the game's load addresses (0x10000000, 0x0E8E0000). The Window Effect goes in at
both places and comes out leaving the code exactly as it was; then the same with the game's code moved 0x35 bytes
up (as code added before it would); and it is refused, with nothing written, when a byte of what it looks for differs
or a pattern is there twice.

## Tests

- `tools/docscheck.py` (the same in every xirefined repo): the docs against the repo. Links and anchors, the
  commands the code answers against those the docs name, and `docs/commands.md` against `tools/gen_commands.lua`
  (whose `check` writes nothing). `tools/ci.sh` runs it, and `.claude/settings.json` as Claude Code stops.
- `dll\test.exe` (names, damage numbers, relayout, state blocks, Reset) and `dll\test_canvas.exe` (the 4x canvas):
  native harnesses on a real device in a hidden window. `build_all.ps1` runs them on Windows' Direct3D 8 and the
  game's DXVK.
- `dll\test_render_call.exe`: the suite's render-thread calls (`dll\render_call.h`) on a vtable of its own, no device:
  another hook going over the boot hook, the next call with it still in the chain (no loop), a call taken just as its
  time ran out (waited for), no frame at all (never made), the unload made later, the DLL's own Present hook, two
  callers at once, a boot hook cut out of the chain, the standoff with a hook that waits on the caller's thread
  (`render_call`) and none with `render_post`, and posts made in their order. `build_all.ps1` runs it too
  (`tools\native.py`).
- `tools\wrappers.ps1` runs both on every Direct3D 8 players use, each beside a copy of the programs: Windows' own,
  DXVK (on Vulkan), d3d8to9 (on Direct3D 9) and dgVoodoo2 (on Direct3D 11 and 12); each test prints which
  `d3d8.dll` ran and what it drew with. All pass. One difference, handled: dgVoodoo's created `D3DSBT_ALL` state
  blocks keep no textures (applying one leaves stage 0 as it is), so the state-block checks expect what the device
  does by itself and only check that xihdui's own texture never comes back. Given an unpacked FFXiMain.dll image
  (`$image` in `local.ps1`, or `XIHDUI_IMAGE`) it runs `dll\test_code.exe` too ([above](#finding-the-games-code)).
- `captures\` and `tools\sharecap.py`: what anyone can replay. A shared capture keeps the 2D draws that touch its case's regions and
  the states around them; each texture is only its size and its hash, found again in the player's own DATs and saved textures (a grey
  tile where it isn't: maps, items' icons). The chat's font is kept only wholly inside a region, and names in `private.txt` are taken out.
  `sharecap.py fill` makes them whole, `dev.py check` draws them with the build before and the build now.
- `tests\run.ps1`: the addon's Lua tests under LuaJIT, with a mock DLL and a mock imgui.
- `tests\IN_GAME.md`: what only the game can show.
- `dll\replay_cap.exe` draws a frame recorded by `/xh capture` again through xihdui, offline.
- `tools\regress.py`: the replay regression gate, run by the build before it installs. Each case in
  `tools\regress_cases.json` (a capture in `fonts\out\regress\captures`, settings, regions) is replayed with the default
  settings and with the player's (a snapshot of their xihdui.cfg, taken when the images were approved), and each
  region compared with its approved image: more than 0.5% of its pixels changed by more than 24 levels, or a mean
  change over 1.5, stops the build, with approved | new | difference pictures in `fonts\out\regress\report`.
  `python tools/review.py` shows every changed picture and score on one page, to approve or reject;
  `--accept` records all the new images at once (after they are looked at and approved). A bug fixed is a case added (`python tools/newcase.py` makes one from a report's capture): its
  capture, the settings it needs, the region it shows in.
