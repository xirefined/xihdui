# xihdui

Sharp, high-resolution text and interface for FINAL FANTASY XI on Ashita v4 and Windower 4.

Ashita v4 and Windower 4 · pre-release · MIT · changes no game files · on Ashita, checks GitHub once a day for a newer
version

<!-- screenshots: the maintainer adds them here (taken by hand; none generated) -->

## What you get

- **Names and damage numbers** in crisp letters. Names stay readable next to walls, and damage is always on top.
- **Menus, buttons, bars, the cursor and the title screens** redrawn at your screen's resolution, and windows of
  types 1 and 3. Some pictures are still the game's, enlarged (see
  [Not everything is HD yet](#not-everything-is-hd-yet)).
- **The chat log and the Help line** in sharp letters, Japanese too, from your second build (see
  [Install](#install)). The Help line scrolls smoothly.
- **Menus bigger or smaller as you play**, with a slider.
- **Menu hints for your controller** (Xbox, PlayStation or Switch) or your keyboard. No numeric keypad?
  [xikeys](https://github.com/xirefined/xikeys) makes the top row's + and 5 work.
- **A settings window** (`/xh`), with a preset for Square Enix's own look.

Everything it does: [docs/features.md](docs/features.md).

## Not everything is HD yet

This is the first public pre-release. It's for testing, and it isn't complete. Much of the interface is redrawn,
but not all of it. In the places below you still see the game's own pictures, enlarged and soft.

| What | Where you see it | When | What happens next |
|---|---|---|---|
| Status icons (the icons for effects on you, such as Protect, Haste and Poison) | the party list, the status window | always | Not started. A style has to be agreed first. |
| The campaign map (the war map of Wings of the Goddess) and its labels | the campaign menus | always | Not started. |
| Item icons, every item but the Linkpearl | the inventory, equipment, trade, delivery box and bazaar | always | Not planned. The coin beside Current Gil is the Gil item's own icon, enlarged. |
| Windows of types 2 and 4 to 8 (their backgrounds and frames) | every window, when you choose one of these window styles in Config | always | Not planned. Only types 1 and 3 are drawn again. The others are painted art. |
| The Trust list's role icons (the coloured swords) | the Trust list | always | Not planned. |
| The map pictures (zone, region and world maps) | the map screen | always | Not planned. The map's markers, your arrowhead and Wide Scan's arrow are HD. |
| The hand cursor, the arrows and the lone accents | the software keyboard | always | The hand is not planned. The arrows and accents are enlarged and sharpened. |
| A few small icons | choosing a spell's target | always | Not planned yet. |
| The pieces that are only enlarged: the compass ring; nine nameplate icons (the bazaar sack, the two hands, the green and the blue shield, the sword and shield, the sword, the horned face, the orange gem and the grey ring) and the small linkpearl; the coin beside Current Gil; the map's square gems and red X; the rest of the icon sheets (the kana sheet and others) | where each is drawn | always | Wanted: a hand-drawn version of each ([What to redo next](ASSETS.md#what-to-redo-next)). |
| The few chat log characters no font has (ƒ ˆ ˜ and the game's placeholders) | the chat log, rarely | always | Enlarged. |
| The chat log's and the Help line's letters, and parts of windows of types 1 and 3 | the chat log, the Help line, windows | after your first build, until your second | The game makes these only while it runs. Play once, then type `/xh build` (see [Install](#install)). |
| The character list's details, the race names and the Change View hint | the character list and the character creator | without Mistral, which comes with Microsoft Office | Install Mistral (or MistralMN), then type `/xh build` (see [Fonts](#fonts)). xihdui doesn't say in game that it's missing. |
| The GM sign | over a Game Master's name | without Georgia Bold Italic, which comes with Windows | Install it, then type `/xh build`. xihdui says so when it loads. |
| The copyright line | the title screen | without Arial Black, which comes with Windows | Install it, then type `/xh build`. xihdui says so when it loads. |
| A part whose font you set to "none" | where that part is drawn | when you chose "none" in `build.cmd` | Run `build.cmd --fonts ask` to choose again. |
| The menus' small blue round icons, the nameplates' blue sphere and the warning triangle | menus, over names, the game's messages | without PlayOnline's viewer files on your PC | They're made from PlayOnline's own pictures. The build says when it can't find them. |
| Adoulin's crest and the Shadow Lord's | the Profile, by names | without fuzzyren's flag set (not included) | See [docs/flags.md](docs/flags.md). The other five nations' crests are xihdui's own. |
| A picture the build couldn't make | where it's drawn. xihdui names it in game. | after a game update changed it, say | Type `/xh build`. If it stays, report it (see [Troubleshooting](#troubleshooting)). |

xihdui doesn't change PlayOnline's own screens before the game starts. It doesn't change Ashita's or Windower's
windows or other addons' windows either. ([imguiscale](https://github.com/xirefined/imguiscale) sizes Ashita's.)

Help is welcome. What's left to redraw is ranked, most seen first, in
[What to redo next](ASSETS.md#what-to-redo-next). You can try a picture you draw in place in seconds, with no
programming ([CONTRIBUTING.md](CONTRIBUTING.md#art)).
<!-- pinned issue: link "Art that needs a hand" here once it is posted -->

## Requirements

- [Ashita v4](https://www.ashitaxi.com/) or [Windower 4](https://www.windower.net/). Nothing else: free fonts and the
  Python the build needs come with it.
- The English game client. The Japanese client isn't tested.
- Tested with the game's own graphics (Direct3D 8) and with the replacements players use for it: DXVK, d3d8to9 and
  dgVoodoo2.
- Windows. On Linux, Steam Deck and macOS (through Wine, Proton or CrossOver), install as below into the Ashita folder
  inside the game's prefix, and run `build.cmd` there (`wine cmd /c build.cmd`). Put font files in
  `addons\xihdui\fonts`, because the build doesn't look in Linux's or macOS's font folders. The build is tested under
  Wine 9.0 on Linux, where it makes the same files as on Windows, only slower. Untested so far: macOS, Proton,
  `/xh build` and playing under Wine. Reports are welcome.
- Like every addon that changes the game, it's outside Square Enix's terms of service: use it at your own risk.
  Private servers have their own rules for addons, so check yours first.

## Install

### Ashita

1. Download `xihdui-<version>.zip` from [Releases](https://github.com/xirefined/xihdui/releases). Take the zip under
   Assets, not the green Code button.
2. Extract it into your Ashita folder, the one with `ashita-cli.exe` in it (on HorizonXI: `HorizonXI\Game`). The files
   land in `addons\xihdui`.
3. Run `addons\xihdui\build.cmd`. It makes the HD files from your game, and changes nothing in the game. The first
   time takes a minute or two, longer on a PC with fewer cores.
4. When the build shows which font each part of the interface gets, press Enter to keep them, or choose your own
   (see [Fonts](#fonts)).
5. In game, type `/addon load xihdui`.
6. Check it works: `/xh status` says which build is running, and whether names and menus are drawn in HD yet.
7. Build a second time, for the chat log. The game makes its letters only while it runs, so the first build can't.
   Play for a minute, and open the chat log and a few menus. When xihdui says **"Saved N of the game's pictures that
   show only while it runs"**, type `/xh build`. When it's done, xihdui reloads, and the chat log
   is HD too.

Optional: to load it every time, add `/addon load xihdui` to your Ashita script. That's the `.txt` file in Ashita's
`scripts` folder that your launcher profile runs (often `default.txt`). Put the line right after `/load addons` and
before the other plugins:

```
/load thirdparty
/load addons
/addon load xihdui
/load screenshot
```

If xihdui loads later in the script, the title screen shows the game's logo and letters for a second or two before
they turn HD. That's because the game draws while the script waits for slower plugins. Loading xihdui early doesn't
make the game start any slower.

If xihdui says something is missing after you load it, see [Troubleshooting](#troubleshooting).

### Windower

1. Download `xihdui-<version>-windower.zip` from [Releases](https://github.com/xirefined/xihdui/releases).
2. Extract it into your Windower folder, the one with `Windower.exe` in it. The files land in `addons\xihdui`.
3. Run `addons\xihdui\build.cmd`, as on Ashita (steps 3 and 4 above).
4. In game, type `//lua load xihdui`.
5. Check it works: `//xh status` says which build is running, and whether names and menus are drawn in HD yet.
6. Build a second time, for the chat log, as on Ashita (step 7 above): when xihdui says it saved the game's textures,
   type `//xh build`.

Optional: to load it every time, add `lua load xihdui` to `Windower\scripts\init.txt`.

On Windower:

- The commands are the same, typed `//xh` instead of `/xh`.
- There's no settings window. `//xh` lists the settings, and `//xh <setting> <value>` changes one. Every setting is
  in [docs/commands.md](docs/commands.md).
- `//xh uiscale` changes the UI scale at once. It's saved in Windower's own settings (`Windower\settings.xml`), as the
  UI scale of the profile you started the game with. The file as it was is kept beside it, as
  `settings.xml.xihdui-bak`.
- The button hints follow the keyboard unless you set them to the controller (`//xh prompts`), because Windower
  doesn't report the controller's buttons.
- There's no check for a newer release.

## Fonts

xihdui draws the game's letters again from fonts, on your PC. You don't need to find any fonts.

- **Free fonts come with it.** These are Noto Sans JP, Noto Sans Symbols 2, and TeX Gyre Bonum, Chorus, Cursor,
  Heros and Heros Cn. With only these, every part is drawn but three (below). They come close to the fonts xihdui
  was made with. Compared letter by letter with the game's, on a scale where 1 is identical, each part's free font
  is within 0.03 of its made-with font. The music note is further off
  ([how close they are](docs/fonts.md#how-close-they-are)).
- **The fonts xihdui was made with are used when your PC has them.** The build picks each one up on its own, in place
  of the free one. These come with Windows: Segoe UI Semibold, Segoe UI Symbol and Courier New Bold. These come with
  Microsoft Office: Bookman Old Style Bold (window titles) and Monotype Corsiva (the compass letters). Helvetica
  Condensed Oblique (names) and FOT-Rodin Pro DB (Japanese) are sold. Nimbus Sans L (menus, the chat log's Latin
  letters) is free, from Ghostscript, but few Windows PCs have it. xihdui can't include any of these. Which part
  takes which: [docs/fonts.md](docs/fonts.md).
- **Three parts need their own font**, because no free font is close. Without it you see the game's letters there,
  enlarged:
  - the character list's details, the race names and the Change View hint need Mistral (or MistralMN), which comes
    with Microsoft Office. xihdui doesn't say in game when it's missing.
  - the GM sign needs Georgia Bold Italic, which comes with Windows. xihdui says so when it's missing.
  - the title screen's copyright line needs Arial Black, which comes with Windows. xihdui says so when it's missing.
- **To add a font later**, install it, or put its .ttf or .otf file in `addons\xihdui\fonts`. Then type `/xh build`
  or run `build.cmd`. A part that had the game's letters or the free font only because the font was missing takes
  it. A part where you chose otherwise keeps your choice. To choose again part by part, run `build.cmd --fonts ask`.
- **A font you add needs your own licence for it.** xihdui only reads it from your PC.

## Update

1. Download the new zip.
2. Extract it into your Ashita or Windower folder, as when you installed it, over the old files. Don't delete
   `addons\xihdui` first, because that loses your HD files and font choices.
3. Run `build.cmd` (or type `/xh build` in game).
4. Type `/addon reload xihdui` (Windower: `//lua reload xihdui`).

Do steps 3 and 4 after a game update too. Your settings are kept. On Ashita, xihdui says in the chat log when a newer
release is out. It checks GitHub at most once a day and reads only the version number. `/xh update off` turns the
check off.

## Commands

Type `/xihdui` or `/xh` on Ashita, `//xihdui` or `//xh` on Windower.

| Command | What it does |
|---|---|
| `/xh` | Opens the settings window |
| `/xh status` | Says the build running and when it loaded, then whether names and menus are drawn in HD |
| `/xh status all` | The same, then the details a bug report needs and every setting |
| `/xh on` / `/xh off` | Turns xihdui on or off |
| `/xh sqex` | Sets everything to look closest to Square Enix's own |
| `/xh uiscale <n>` | Makes the menus bigger or smaller |
| `/xh build` | Rebuilds the HD files and reloads |
| `/xh update off` | Turns off the daily check for a newer release |
| `/xh report` | Makes a bug report (see [Troubleshooting](#troubleshooting)) |
| `/xh capture [what's wrong]` | Records a frame, for a bug report about something drawn wrong. Your words are saved with it |

All of them: [docs/commands.md](docs/commands.md).

## Settings

- **Where they're kept:** in `addons\xihdui\xihdui.cfg`. Change them in the settings window (`/xh`). Every setting,
  with its default: [docs/commands.md](docs/commands.md).
- **UI scale:** drag the slider on `/xh`'s General page (or type `/xh uiscale 3.5`) to make the menus bigger or smaller
  as you play. On Ashita it's saved when you let go, in your Ashita boot file as the game's menu resolution.
  The file as it was is kept beside it, ending `.xihdui-bak`.
- **Square Enix's look:** `/xh sqex` sets everything to look closest to the game's own.
- **Ashita windows** (Ashita only): with [imguiscale](https://github.com/xirefined/imguiscale) loaded, a slider on the
  General page sizes every addon's settings window. Its System button follows your system's display scale (it needs
  imguiscale 1.6.0 or later).
- **Nation crests:** xihdui draws its own for five nations. Adoulin's and the Shadow Lord's need fuzzyren's flag set,
  which you add yourself (optional, not included): [docs/flags.md](docs/flags.md).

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
- **[portfix](https://github.com/voetre/portfix)** (fixes for what the PC port draws wrongly): works alongside xihdui,
  on Ashita and Windower, in either load order. Both can take the light rim off the menu buttons. With both on, they
  never fight, and either one alone is enough.

## Troubleshooting

- **Nothing happens after loading it:** the folder must be `addons\xihdui`, not `addons\xihdui\xihdui` or
  `addons\xihdui-main`. Move the files so `xihdui.lua` is directly in `addons\xihdui`, then try `/xh status`.
- **The title screen flickers from the game's logo to the HD one at start:** load xihdui earlier in your Ashita
  script, right after `/load addons` (see [Install](#install)).
- **"Couldn't start: `xihdui-<version>.dll` is missing"** (on Windower, `xihdui-<version>-windower.dll`):
  the zip was only partly extracted. Extract the whole zip into your Ashita or Windower folder again. It puts the DLL
  in `addons\xihdui`, beside `xihdui.lua`. Then reload.
- **"... is there, but Windows would not load it":** your antivirus may have quarantined or blocked it. Restore it, add
  an exception for `addons\xihdui`, then reload.
- **"Couldn't start: ..." with another reason:** the message says what to do. For a missing or incomplete HD
  file, run `build.cmd` again. For **"another addon has cut xihdui out of the game's graphics too many times"**,
  restart the game.
- **"Only one can run: ... was switched off":** two copies of xihdui are loaded, in two folders. Unload the one the
  message names, as it says, and remove that folder.
- **"The HD files are not built yet":** type `/xh build` (or run `addons\xihdui\build.cmd`, then reload). After an
  update it says **"The HD files were built by xihdui `<version>`"**: do the same.
- **The chat log isn't sharp, after a first install:** the game makes the chat log's letters only while it runs, so
  the first build can't make them. When xihdui says **"Saved N of the game's pictures that show only while it
  runs"**, type `/xh build`.
- **"... of the game's pictures were saved since the last build":** type `/xh build` to make them HD. The game
  shows some pictures only while it runs, so xihdui saves them as it sees them.
- **The game's windows look blurry:** xihdui draws only windows of types 1 and 3 again. Choose one of those in Config to see
  them in HD ([Not everything is HD yet](#not-everything-is-hd-yet)).
- **The character list, the GM sign or the copyright line look blurry:** their font isn't on your PC. Add it, then
  type `/xh build` (see [Fonts](#fonts)).
- **Windows warns about `build.cmd`:** the zip came from the internet. Right-click the zip, choose Properties, tick
  Unblock, then extract it again.
- **"The build's window has not opened yet"** or **"Windows would not start the build"** (after `/xh build`): run
  `addons\xihdui\build.cmd` yourself, then reload. If it happens every time, report it (below).
- **"The build's window was closed before it was done":** type `/xh build` to start it again, and leave its window
  open until it ends.
- **The build stops:** it says why in one line. If you can't fix it, open an
  [issue](https://github.com/xirefined/xihdui/issues) with what it printed.
- **`/xh status` says "Menus: in HD, with N drawing problems":** while the menus look wrong, type `/xh canvaslog`. It records
  two frames in `canvas.log` in the addon folder. Attach that file to your report.
- **For something drawn wrong**, type `/xh capture` while it's on screen, followed by what's wrong if you like
  (`/xh capture the price digits overlap`), zip the folder it names and attach it to
  your report (over 25 MB, share a link instead). A capture holds everything that was on screen, chat and names too,
  so look before you share it.
- **The game crashed:** when the crash was in the game's graphics, xihdui writes what it saw in
  `addons\xihdui\crashes`, a `.txt` and a `.dmp` file named by the time. Attach the `.txt` to your report. The `.dmp`
  holds part of the game's memory, chat and names too, so share it only privately, if the maintainer asks for it.
- **To report a problem:** type `/xh report`, open a [new issue](https://github.com/xirefined/xihdui/issues/new/choose)
  and paste it. On Ashita it's on the clipboard, and on both loaders it's in `addons\xihdui\report.txt`. On Ashita it
  holds the versions, your graphics setup and xihdui's state. On Windower it holds xihdui's version and state only.
  Neither holds paths or names.

## Uninstall

1. Type `/addon unload xihdui` (Windower: `//lua unload xihdui`).
2. Close the game, then delete `addons\xihdui`: its DLL stays in use until the game closes. Your settings and HD
   files go with it.
3. Remove its line from your Ashita script (Windower: `scripts\init.txt`).
4. Optional, on Ashita: delete `config\addons\xihdui` too. It holds the update check's on/off and its last answer.

The UI scale you set stays in the game's settings (your Ashita boot file, or Windower's `settings.xml`).
To put that file back as it was before xihdui changed it, rename the copy beside it that ends in `.xihdui-bak`.

## Build it yourself

In WSL (Ubuntu: `sudo apt install gcc-mingw-w64-i686 luajit python3`), from a clone at a release tag (main holds
changes waiting for the next release, and the packer refuses it):

```bash
git checkout v<version>
py -3 tools/pybundle.py     # once, in Windows: the Python the zip carries, in build\python
bash tools/release.sh       # in WSL: builds the DLLs, packs build/release/xihdui-<version>.zip and -windower.zip
```

`bash tools/ci.sh` runs every check that needs no game. Building the HD files and comparing the screens needs the
game: `python tools/dev.py setup`, then `check`, in a clone ([CONTRIBUTING.md](CONTRIBUTING.md#setting-up)). Releases
are made on GitHub from main, by the "prepare release" workflow, which builds the same zips
(`.github/workflows/prepare-release.yml`). More: [TECHNICAL.md](TECHNICAL.md#building-from-source).

## Contributing

Art to redo is ranked in [ASSETS.md](ASSETS.md#what-to-redo-next), and `try.cmd` shows a new picture in place. For
code, run `python tools/dev.py setup` in a clone. Both are described in [CONTRIBUTING.md](CONTRIBUTING.md).

How the suite's mods work together (the hook chain, the shared state, the HD files other mods read):
[docs/PROTOCOL.md](docs/PROTOCOL.md).

## Credits and licence

MIT ([LICENSE](LICENSE)). The code is written with AI (Claude, by Anthropic) and tested in game. No art is
AI-generated. Kenney's Input Prompts (CC0); "Green Sphere 2 PNG" by clipartcotttage (CC BY 3.0); "Metal ball" by
sannas66 (CC BY 4.0). The security token, the PlayOnline logo, the title logo and the expansion banners are Square Enix's, and two
icons are made from its work (the chest from the game's own model, the ball from its logo's E). Every asset and its
source: [ASSETS.md](ASSETS.md). How it works and how to build it from source: [TECHNICAL.md](TECHNICAL.md). Changes:
[CHANGELOG.md](CHANGELOG.md).
