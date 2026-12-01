# xihdui

Sharp, high-resolution text and interface for FINAL FANTASY XI on Ashita v4 and Windower 4.

<!-- screenshots: the maintainer adds them here (taken by hand; none generated) -->

## What you get

- **Names and damage numbers** in crisp letters: names readable next to walls, damage always on top
- **Menus, windows, buttons, bars, the cursor and the title screens** redrawn at your screen's resolution (some of their
  pictures are still the game's own, enlarged: [Not everything is HD yet](#not-everything-is-hd-yet))
- **The chat log and Help line** in sharp letters (Japanese too); the Help line scrolls smoothly
- **Menus bigger or smaller as you play**, with a slider
- **Menu hints for your controller** (Xbox, PlayStation or Switch) or your keyboard (no numeric keypad?
  [xikeys](https://github.com/xirefined/xikeys) makes the top row's + and 5 work)
- **A settings window** (`/xh`), with a preset for Square Enix's own look

Everything it does: [docs/features.md](docs/features.md).

No game file is changed.

## Not everything is HD yet

xihdui is a preview (a pre-release): much of the interface is redrawn, not all of it. These are still the game's own
pictures:

- the status icons (their HD version is paused),
- the campaign map (not started),
- the pieces that are only enlarged (tier C in [ASSETS.md](ASSETS.md#tier-table)), among them the compass ring and several
  nameplate, menu and map icons.

What is left, the most seen first: [What to redo next](ASSETS.md#what-to-redo-next). Help is welcome: a picture you draw
can be tried in place in seconds, no programming needed ([CONTRIBUTING.md](CONTRIBUTING.md#art)).
<!-- pinned issue: link "Art that needs a hand" here once it is posted -->

## Fonts

xihdui draws the game's letters again from fonts, on your PC.

- **It comes with free fonts, so it works without any.** They come close: each part's free font is within 0.03 of
  the font it was made with, letter by letter against the game's (1 being the same; [docs/fonts.md](docs/fonts.md#how-close-they-are)).
- **The look it was made for, and any screenshots, use the fonts listed in [docs/fonts.md](docs/fonts.md).** Some of
  them are commercial (Helvetica Condensed Oblique, FOT-Rodin Pro DB) or come with Windows or Microsoft Office, so
  xihdui can't include them. When your PC has one, the build uses it instead of the free one, on its own.
- **Three parts keep the game's own letters without their font**, as no free one is close: the character list's
  information (Mistral, with Office), the GM sign (Georgia Bold Italic, with Windows) and the title screen's copyright
  line (Arial Black, with Windows).
- **A font you add needs your own licence for it.** xihdui only reads it from your PC.
- **To add one later**, install it (or put its .ttf or .otf file in `addons\xihdui\fonts`), then run
  `build.cmd --fonts ask`.

## Requirements

- [Ashita v4](https://www.ashitaxi.com/), or [Windower 4](https://www.windower.net/) (see [On Windower](#on-windower))
- No fonts needed: free ones come with it ([Fonts](#fonts))
- Tested with the game's own graphics and with DXVK, d3d8to9 and dgVoodoo2.
- Linux, Steam Deck and macOS (Wine, Proton or CrossOver): install as below, into the Ashita folder inside the game's
  prefix, and run `build.cmd` there (`wine cmd /c build.cmd` in the prefix). The build was tested under Wine 9.0 on
  Linux: the same files as on Windows, only slower. Put your font files in `addons\xihdui\fonts`: the build doesn't
  look in Linux's or macOS's own font folders. Untested so far: macOS, Proton, `/xh build` and playing under Wine.
  Reports are welcome.

## Install

1. Download `xihdui-<version>.zip` from [Releases](https://github.com/xirefined/xihdui/releases) (not the green
   Code button).
2. Extract it into your Ashita folder: the one with `ashita-cli.exe`, `addons` and `scripts` in it (on HorizonXI:
   `HorizonXI\Game`). It lands in `addons\xihdui`.
3. Run `addons\xihdui\build.cmd` and follow it (a minute or two the first time; longer on a PC with fewer cores). It shows which
   font each part of the interface gets (press Enter, or choose your own) and makes the HD files from your game. It changes nothing in the game. It brings its own
   Python (`addons\xihdui\python`), so there is nothing else to install.
4. In game: `/addon load xihdui`. To load it every time, add that line to your Ashita script (the `.txt` in `scripts` your
   boot file names), right after `/load addons` and before the other plugins:

   ```
   /load thirdparty
   /load addons
   /addon load xihdui
   /load screenshot
   ```

   Lower down, the title screen shows the game's own logo and letters for a second or two before they turn HD: the game
   draws while the script waits for slower plugins to load. The game takes as long to start either way.

If xihdui says it has no HD files, run `build.cmd` again. If it says it saved a picture the game only shows while
running, type `/xh build` to add it.

### On Windower

1. Download `xihdui-<version>-windower.zip` from [Releases](https://github.com/xirefined/xihdui/releases).
2. Extract it into your Windower folder (the one with `Windower.exe` and `addons` in it). It lands in `addons\xihdui`.
3. Run `addons\xihdui\build.cmd`, as above.
4. In game: `//lua load xihdui`. To load it every time, add `lua load xihdui` to `Windower\scripts\init.txt`.

The commands are the same with `//xh` in place of `/xh`. Windower has no settings window here: `//xh` lists the
settings, and `//xh <setting> <value>` changes one (`//xh help` lists them all). Also on Windower: `//xh uiscale`
changes the UI scale at once and keeps it in Windower's own settings, as the UI scale of the profile you started
the game with (`Windower\settings.xml`, copied first to `settings.xml.xihdui-bak`); the button hints follow the
keyboard unless set to the controller (`//xh prompts`), as Windower does not report the controller's buttons; and
there is no check for a newer release.

## Update

Extract the new zip **over** your `addons\xihdui` folder (don't delete it first: that loses your HD files and font
choices), run `build.cmd` (or `/xh build` in game), then `/addon reload xihdui` (`//lua reload xihdui` on Windower).
Do the same after a game update. Your settings are kept.

xihdui tells you in the chat when a newer release is out (it checks GitHub at most once a day and only reads
the version number; nothing is downloaded). `/xh update off` turns the check off.

## Commands

| Command | What it does |
|---|---|
| `/xihdui`, `/xh` | Opens the settings |
| `/xh status` | Says what is in HD right now |
| `/xh on` / `/xh off` | Turns xihdui on or off |
| `/xh sqex` | Square Enix's look |
| `/xh uiscale <n>` | Makes the menus bigger or smaller |
| `/xh build` | Rebuilds the HD files and reloads |
| `/xh update off` | Turns off the daily check for a new release |
| `/xh report` | Copies a bug report to the clipboard (on Windower: saved to `report.txt`) |
| `/xh capture` | Records a frame, for a bug report |

`/xihdui` works in place of `/xh` in every command. On Windower they're `//xh` ([On Windower](#on-windower) says what
differs). All of them: [docs/commands.md](docs/commands.md).

## Settings

Settings are kept in `addons\xihdui\xihdui.cfg` and changed in the settings window (`/xh`); every one, with its
default: [docs/commands.md](docs/commands.md).

- **UI scale:** drag the slider on `/xh`'s General page (or `/xh uiscale 3.5`) to make the menus bigger or smaller as
  you play. It's saved in your Ashita boot file when you let go (its menu resolution, `0037` and `0038`; a copy of the
  file as it was is kept beside it, ending `.xihdui-bak`).
- **Square Enix's look:** `/xh sqex` sets everything to look closest to the game's own.
- **HD nation flags:** optional, from fuzzyren's flag set (not included): [docs/flags.md](docs/flags.md).

## Works with

<!-- xirefined:load (the same in every xirefined README; xihdui's tools/suite.py checks it) -->
- Works on its own, and with the rest of the suite: xihdui, ximap, xirange, xiperf, xiwide, imguiscale, xikeys. To load
  them all on Ashita, put these lines in your Ashita script in this order, xihdui first, right after `/load addons`
  (so the title screen never flickers):

  ```
  /addon load xihdui
  /addon load imguiscale
  /addon load xiperf
  /addon load xiwide
  /addon load xirange
  /addon load ximap
  /addon load xikeys
  ```

  On Windower, add `lua load xihdui`, `lua load xiperf`, `lua load xiwide`, `lua load xirange`, `lua load ximap` and
  `lua load xikeys` to `Windower\scripts\init.txt`, in that order. imguiscale is Ashita only.
<!-- /xirefined:load -->
- [portfix](https://github.com/voetre/portfix) (fixes for what the PC port draws wrongly) works alongside it, on Ashita and
  Windower, in either load order. Both take away the light rim along the top and left of the menu buttons (xihdui's
  Button shading, `even` by default; portfix's `buttons` fix): with both on, whichever sees a button first fixes it and
  the other leaves it be, so the two never fight. Either one alone is enough.

## Troubleshooting

- **Nothing happens after `/addon load xihdui`:** check the folder is `addons\xihdui` (not
  `addons\xihdui\xihdui` or `addons\xihdui-main`), then `/xh status`.
- **The title screen flickers from the game's logo to the HD one at start:** load xihdui earlier in your Ashita script,
  right after `/load addons` ([Install](#install), step 4).
- **"xihdui could not start: xihdui-<version>.dll is not in ...":** the zip was extracted only in part. Extract the
  whole zip over `addons\xihdui` (the DLL goes beside `xihdui.lua`), then reload.
- **"... is there but Windows would not load it":** your antivirus may have quarantined or blocked it. Restore it, add
  an exception for `addons\xihdui`, then reload.
- **"xihdui's HD files are not built yet":** run `addons\xihdui\build.cmd` (or `/xh build`), then reload. After an
  update it says **"The HD files were built by xihdui <version>"**: the same, `/xh build`.
- **"... of the game's pictures were saved since the HD files were built":** `/xh build` adds them (the game shows some
  pictures only while running, so xihdui saves them as it sees them).
- **Windows warns about `build.cmd`:** the zip came from the internet. Right-click the zip, Properties, tick
  Unblock, then extract it again.
- **"The build's window has not opened yet"** or **"Windows would not start the build"** (after `/xh build`): run
  `addons\xihdui\build.cmd` yourself, then reload. If it happens every time, open an issue with `/xh report`.
- **The build stops:** it says why in one line. If you can't fix it, open an
  [issue](https://github.com/xirefined/xihdui/issues) with what it printed.
- **A problem to report:** type `/xh report`, open a [new issue](https://github.com/xirefined/xihdui/issues/new/choose)
  and paste it (on Ashita it's on the clipboard; on both it's in `addons\xihdui\report.txt`). It holds the versions, your graphics setup
  and xihdui's state, and no paths or names. For a drawing problem, also type `/xh capture` while it's on screen, zip
  the folder it names and attach it (over 25 MB, share a link instead). A capture holds everything that was on screen,
  chat and names too, so look before you share it.

## Uninstall

Ashita: `/addon unload xihdui`, delete `addons\xihdui`, and remove the line from your Ashita script. Windower:
`//lua unload xihdui`, delete `Windower\addons\xihdui`, and remove `lua load xihdui` from `Windower\scripts\init.txt`.

The UI scale you set stays in the game's settings (Ashita's boot file, or Windower's `settings.xml`). To put back the
file as it was before xihdui changed it, rename the copy beside it that ends in `.xihdui-bak`.

## Contributing

Art to redo is ranked in [ASSETS.md](ASSETS.md#what-to-redo-next); `try.cmd` shows a new picture in place. For code, run
`python tools/dev.py setup` in a clone. Both are described in [CONTRIBUTING.md](CONTRIBUTING.md).

How the suite's mods work together (the hook chain, the shared state, the HD files other mods read):
[docs/PROTOCOL.md](docs/PROTOCOL.md).

## Credits and licence

MIT ([LICENSE](LICENSE)). The code is written with AI (Claude, by Anthropic) and tested in game; no art is AI-generated.
Kenney's Input Prompts (CC0); "Green Sphere 2 PNG" by clipartcotttage (CC BY 3.0); "Metal ball" by sannas66 (CC BY 4.0); the
security token, PlayOnline logo and title logo are Square Enix's. Every asset and its source: [ASSETS.md](ASSETS.md). How it
works and how to build it from source: [TECHNICAL.md](TECHNICAL.md). Changes: [CHANGELOG.md](CHANGELOG.md).

Like every addon that changes the game, it's outside Square Enix's terms of service. Use at your own risk.
