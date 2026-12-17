<div align="center">

# <img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/name-xihdui.png" alt="xihdui" height="84">

**Draws FINAL FANTASY XI's text and interface at your screen's resolution, on Ashita v4 and Windower 4.**

<a href="https://www.playonline.com/ff11us/"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/badge-ffxi.svg" alt="FINAL FANTASY XI"></a>
<a href="https://www.ashitaxi.com/"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/badge-ashita.svg" alt="Ashita v4"></a>
<a href="https://www.windower.net/"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/badge-windower.svg" alt="Windower 4"></a>
<a href="LICENSE"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/badge-mit.svg" alt="License: MIT"></a>

<a href="https://github.com/xirefined/xihdui/releases/latest"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/button-download.svg" alt="Download"></a>
<a href="https://xirefined.com/#mod-xihdui"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/button-website.svg" alt="Website"></a>
<a href="CHANGELOG.md"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/button-changelog.svg" alt="Changelog"></a>
<a href="https://github.com/xirefined/xihdui/issues/new/choose"><img src="https://raw.githubusercontent.com/xirefined/xirefined-site/main/site/art/readme/button-bug.svg" alt="Report a bug"></a>

</div>

---

<!-- screenshots: the maintainer adds them here (taken by hand; none generated) -->

The game draws its letters and menus small and stretches them to fit your screen, so they're soft. xihdui draws them again at your screen's resolution, from HD pictures it builds on your PC from your own game and fonts. No game file is changed. The 3D world, PlayOnline's screens and the windows of Ashita, Windower and other addons are left as they are.

It has been tested on Windows with Ashita and with Windower, at 16:9 and in a window at 4:3 and 21:9. Its drawing has also been checked on the game's Direct3D 8, DXVK, d3d8to9 and dgVoodoo2. Its build runs under Wine, but playing on Linux, Steam Deck or macOS isn't tested yet, nor is the Japanese game client.

The code is written by AI (Claude, by Anthropic). The maintainer decides what gets made and what ships. Changes are tested before they ship, and what hasn't been tested yet is listed above. [How AI is used and tested](docs/ai.md)

## What you get

- Names and damage numbers are soft, and the game hides a name that sits even a little inside a wall. xihdui draws both in sharp letters, damage numbers over names, and still shows a name up to 2 yalms inside a wall.
- Menus, buttons, bars, the cursor and the title screens are stretched from a small picture. xihdui draws them at your screen's resolution, and windows of types 1 and 3 with them.
- The chat log and the Help line are soft too. xihdui draws them in sharp letters, Japanese included, after a second build ([Install](#install), last step). The Help line scrolls smoothly at any frame rate.
- The game sets the size of its menus before it starts. With xihdui a slider makes them bigger or smaller as you play.
- Menu hints such as "+ : Sort" show the button or key you use: Xbox, PlayStation or Switch buttons, or a key.

Everything xihdui does is in [docs/features.md](docs/features.md).

## Not everything is HD yet

This is a preview release. Status icons, item icons, the Trust list's icons, the map pictures and windows of types 2 and 4 to 8 are still the game's, enlarged. The full list, and what each needs: [docs/features.md](docs/features.md#not-hd-yet).

## Requirements

- [Ashita v4](https://www.ashitaxi.com/) or [Windower 4](https://www.windower.net/). The free fonts and the Python the build needs come with xihdui.
- The English game client.
- Like every addon that changes the game, it's outside Square Enix's terms of service: use it at your own risk. Private servers have their own rules for addons, so check yours first.

## Install

### Ashita

1. Download `xihdui-<version>.zip` from [Releases](https://github.com/xirefined/xihdui/releases). Take the zip under Assets, not the green Code button.
2. Extract it into your Ashita folder, the one with `ashita-cli.exe` in it (on HorizonXI: `HorizonXI\Game`). The files land in `addons\xihdui`.
3. Run `addons\xihdui\build.cmd`. It makes the HD files from your game, and changes nothing in the game. When it shows which font each part of the interface gets, press Enter to keep them, or choose your own (see [Fonts](#fonts)). The first build takes several minutes.
4. Add `/addon load xihdui` to your Ashita script, right after `/load addons`, so it loads every time. That's the `.txt` file in Ashita's `scripts` folder that your launcher profile runs (often `default.txt`). If the game is already running, also type `/addon load xihdui`.
5. Check it works: `/xh status` says **"On: names, numbers and menus in HD"** once the game has drawn them. If xihdui says something is missing instead, see [Troubleshooting](#troubleshooting).
6. Build a second time, for the chat log. The game makes its letters only while it runs, so the first build can't. Play for a minute, and open the chat log and a few menus. When xihdui says **"Saved N of the game's pictures that show only while it runs"**, type `/xh build`. xihdui reloads when the build is done, and the chat log is HD too.

Keep the line right after `/load addons`, before the other plugins:

```
/load thirdparty
/load addons
/addon load xihdui
/load screenshot
```

Loaded later in the script, xihdui leaves the game's logo and letters on the title screen for a second or two before they turn HD, because the game draws while the script waits for slower plugins. Loading it early doesn't make the game start any slower.

### Windower

1. Download `xihdui-<version>-windower.zip` from [Releases](https://github.com/xirefined/xihdui/releases). Take the zip under Assets, not the green Code button.
2. Extract it into your Windower folder, the one with `Windower.exe` in it. The files land in `addons\xihdui`.
3. Run `addons\xihdui\build.cmd`. It makes the HD files from your game, and changes nothing in the game. When it shows which font each part of the interface gets, press Enter to keep them, or choose your own (see [Fonts](#fonts)). The first build takes several minutes.
4. Add `lua load xihdui` to `Windower\scripts\init.txt`, so it loads every time. If the game is already running, also type `//lua load xihdui`.
5. Check it works: `//xh status` says **"On: names, numbers and menus in HD"** once the game has drawn them. If xihdui says something is missing instead, see [Troubleshooting](#troubleshooting).
6. Build a second time, for the chat log. The game makes its letters only while it runs, so the first build can't. Play for a minute, and open the chat log and a few menus. When xihdui says **"Saved N of the game's pictures that show only while it runs"**, type `//xh build`. xihdui reloads when the build is done, and the chat log is HD too.

Windower has no settings window. `//xh status all` lists the settings, and `//xh <setting> <value>` changes one. The menu hints show the keyboard's keys, because Windower doesn't report the controller's buttons. To show your controller's buttons, type `//xh prompts controller`, and `//xh promptstyle playstation` (or `switch`) for a PlayStation or Switch controller.

### VanaCore

[VanaCore](https://github.com/CatsAndBoats/VanaCore) runs Ashita addons from its own `addons\ashita` folder.

1. Download `xihdui-<version>.zip` (the Ashita one) from [Releases](https://github.com/xirefined/xihdui/releases).
2. Extract it anywhere, then move its `addons\xihdui` folder into VanaCore's `addons\ashita` folder, so you have `VanaCore\addons\ashita\xihdui`.
3. Add `/addon load xihdui` to `VanaCore\scripts\boot.txt`. VanaCore loads addons as your character logs in; to have the title screen in HD too, set `delay.login=0` under `[addons]` in `vanacore.ini`.
4. Start the game and type `/xh build`. The build runs in its own window, takes the game's folder from the running game, and xihdui reloads when it's done. Then build a second time for the chat log, as in step 6 above.

While xihdui is loaded, VanaCore's True Font leaves the letters to it. The UI scale slider sets VanaCore's own UI resolution.

VanaCore also styles the names over characters, and its defaults make the icons beside them (a linkshell's pearl, a new adventurer's `?`) less than half their size, and the Job Mastery stars small and close together. For names and icons at the game's own size and spacing, add these lines to the `[graphics]` section of `vanacore.ini`, then restart the game:

```ini
nameplates=stretched
nameplates.font=game
nameplates.center=0
nameplates.pearl.size=1
nameplates.pearl.x=0
nameplates.pearl.y=0
nameplates.bazaar.x=0
nameplates.bazaar.y=0
nameplates.stars.size=1
nameplates.stars.spacing=100
nameplates.stars.x=0
nameplates.stars.y=0
```

### Linux, Steam Deck and macOS

Through Wine, Proton or CrossOver, install as above into the Ashita folder inside the game's prefix, and run the build there with `wine cmd /c build.cmd`. The build looks for fonts only in Windows' font folders, so put any font files you add in `addons\xihdui\fonts`. Under Wine 9.0 the build makes the same files as on Windows, only slower.

## Fonts

xihdui draws the game's letters again from fonts, on your PC. You don't need to find any fonts.

Free fonts come with it: Noto Sans JP, Noto Sans Symbols 2, and TeX Gyre Bonum, Chorus, Cursor, Heros and Heros Cn. With only these, every part is drawn but three (below). They come close to the fonts xihdui was made with. Compared letter by letter with the game's, on a scale where 1 is identical, each part's free font is within 0.03 of its made-with font. The music note is further off ([how close they are](docs/fonts.md#how-close-they-are)).

The build uses a made-with font in place of the free one when your PC has it. Segoe UI Symbol and Courier New Bold come with Windows. Bookman Old Style Bold (window titles) and Monotype Corsiva (the compass letters) come with Microsoft Office. Helvetica Condensed Oblique (names) and FOT-Rodin Pro DB (Japanese) are sold. Nimbus Sans L (menus, the chat log's Latin letters) is free, from Ghostscript, but few Windows PCs have it. xihdui can't include any of these. Which part takes which: [docs/fonts.md](docs/fonts.md).

Three parts need a font of their own, because no free font is close. Without it you see the game's letters there, enlarged:

- the character list's details, the race names and the Change View hint need Mistral (or MistralMN), which comes with Microsoft Office. xihdui doesn't say in game when it's missing.
- the GM sign needs Georgia Bold Italic, which comes with Windows. xihdui says so when it's missing.
- the title screen's copyright line needs Arial Black, which comes with Windows. xihdui says so when it's missing.

To add a font later, install it, or put its .ttf or .otf file in `addons\xihdui\fonts`. Then type `/xh build` or run `build.cmd`. A part that had the game's letters or a free font only because the font was missing takes it. A part where you chose otherwise keeps your choice. To choose again part by part, run `build.cmd --fonts ask`. A font you add needs your own licence for it. xihdui only reads it from your PC.

## Update

1. Download the new zip.
2. Extract it where you extracted the first one, over the old files. Don't delete `addons\xihdui` first, because that loses your HD files and font choices.
3. If the game is running, type `/xh build` (Windower: `//xh build`). xihdui reloads as the new version when the build is done. Otherwise run `addons\xihdui\build.cmd`, and the new version loads the next time you start the game.

Build again the same way after a game update. Your settings are kept. On Ashita, xihdui says in the chat log when a newer release is out. It checks GitHub at most once a day and reads only the version number. `/xh update off` turns the check off. Windower has no update check.

## Commands

Type `/xihdui` or `/xh` on Ashita, `//xihdui` or `//xh` on Windower.

| Command | What it does |
|---|---|
| `/xh` | Opens the settings window |
| `/xh status` | Says the build running and when it loaded, then whether names and menus are drawn in HD |
| `/xh status all` | The same, then the details a bug report needs and every setting |
| `/xh on` / `/xh off` | Turns xihdui on or off |
| `/xh sqex` | Sets everything to look closest to Square Enix's |
| `/xh uiscale <n>` | Makes the menus bigger or smaller |
| `/xh build` | Rebuilds the HD files and reloads |
| `/xh update off` | Turns off the daily check for a newer release |
| `/xh report` | Makes a bug report (see [Troubleshooting](#troubleshooting)) |
| `/xh capture [what's wrong]` | Records a frame, for a bug report about something drawn wrong. Your words are saved with it |

On Windower, `//xh` gives the status instead of opening a window, and there's no update command. All the commands and settings: [docs/commands.md](docs/commands.md).

## Settings

xihdui keeps its settings in `addons\xihdui\xihdui.cfg`. On Ashita you change them in the settings window (`/xh`), on Windower with `//xh <setting> <value>`. Every setting, with its default, is in [docs/commands.md](docs/commands.md).

The UI scale slider on the window's General page, or `/xh uiscale 3.5`, makes the menus bigger or smaller as you play. On Ashita it's saved when you let go, in your Ashita boot file as the game's menu resolution. On Windower it's saved in `Windower\settings.xml`, as the UI scale of the profile you started the game with. Either way, the file as it was is kept beside it, ending `.xihdui-bak`. Under VanaCore it's VanaCore's own interface resolution (`[ffxi] resolution.ui` in `vanacore.ini`, the same setting as /vana's UI resolution), which changes at once; a share of the window there ("50% of the game window") stays a share.

On Ashita, with [imguiscale](https://github.com/xirefined/imguiscale) loaded, a slider on the General page sizes every addon's settings window. Its System button follows Windows' display scale. Under VanaCore the slider isn't there: imguiscale stays off, and VanaCore sizes addon windows itself in /vana, under Addons > Layout.

xihdui draws its own nation crests for five nations. Adoulin's and the Shadow Lord's need fuzzyren's flag set, which isn't included and which you add yourself: see [docs/flags.md](docs/flags.md).

## Works with

xihdui is part of [xirefined](https://github.com/xirefined), a set of FFXI addons.

<!-- xirefined:load (the same in every xirefined README; xihdui's tools/suite.py checks it) -->
The xirefined addons all work together. If you use several, load them in this order.

On Ashita, in your Ashita script, right after `/load addons` (xihdui first, so the title screen doesn't flicker):

```
/addon load xihdui
/addon load imguiscale
/addon load xiperf
/addon load xiwide
/addon load xirange
/addon load ximap
/addon load xikeys
```

On Windower, in `Windower\scripts\init.txt` (imguiscale is Ashita only):

```
lua load xihdui
lua load xiperf
lua load xiwide
lua load xirange
lua load ximap
lua load xikeys
```
<!-- /xirefined:load -->

[portfix](https://github.com/voetre/portfix) fixes things the PC port draws wrongly. It works alongside xihdui on Ashita and Windower, in either load order. Both can take the light rim off the menu buttons. Either one alone is enough, and with both on they don't fight.

## Troubleshooting

| What you see | What to do |
|---|---|
| Nothing happens after loading it | The folder must be `addons\xihdui`, not `addons\xihdui\xihdui` or `addons\xihdui-main`. Move the files so `xihdui.lua` is directly in `addons\xihdui`, then try `/xh status`. |
| Windows warns about `build.cmd` | The zip came from the internet. Right-click the zip, choose Properties, tick Unblock, then extract it again. |
| **"The HD files are not built yet"** | Type `/xh build`, or run `addons\xihdui\build.cmd` and then reload. After an update it says **"The HD files were built by xihdui `<version>`"**: do the same. |
| The chat log isn't sharp after a first install | The first build can't make its letters. When xihdui says **"Saved N of the game's pictures that show only while it runs"**, type `/xh build`. |
| **"N of the game's pictures were saved since the last build"** | Type `/xh build` to make them HD. The game shows some pictures only while it runs, so xihdui saves them as it sees them. |
| The title screen shows the game's logo, then the HD one | Load xihdui earlier in your Ashita script, right after `/load addons` (see [Install](#ashita)). |
| **"Couldn't start: `xihdui-<version>.dll` is missing"** (on Windower, `xihdui-<version>-windower.dll`) | The zip was only partly extracted. Extract the whole zip into your Ashita or Windower folder again, then reload. |
| **"Couldn't start: ... is there, but Windows would not load it"** | Your antivirus may have blocked it. Restore it, add an exception for `addons\xihdui`, then reload. |
| **"Couldn't start: ..."** with another reason | The message says what to do. For a missing or incomplete HD file, run `build.cmd` again. For **"another addon has cut xihdui out of the game's graphics too many times"**, restart the game. |
| **"Only one can run: ... was switched off"** | Two copies of xihdui are loaded, from two folders. Unload the one the message names, as it says, and delete that folder. |
| The game's windows look blurry | xihdui draws only windows of types 1 and 3. Choose one of those in the game's Config. |
| The character list, the GM sign or the copyright line look blurry | Their font isn't on your PC. Add it, then type `/xh build` (see [Fonts](#fonts)). |
| **"The build's window has not opened yet"** or **"Windows would not start the build"** | Run `addons\xihdui\build.cmd` yourself, then reload. If it happens every time, report it. |
| **"The build's window was closed before it was done"** | Type `/xh build` to start it again, and leave its window open until it ends. |
| **"The build stopped: ..."** | The build's window says why. If you can't fix it, open an [issue](https://github.com/xirefined/xihdui/issues) with what it printed. |
| `/xh status` says **"Menus: N drawing problems"** | While the menus look wrong, type `/xh canvaslog`. It records two frames in `canvas.log` in the addon folder. Attach that file to your report. |
| Something is drawn wrong | While it's on screen, type `/xh capture`, and what's wrong if you like (`/xh capture the price digits overlap`). Zip the folder it names and attach it to your report, or share a link if it's over 25 MB. A capture holds everything on screen, chat and names too, so look before you share it. |
| The game crashed | When the crash was in the game's graphics, xihdui writes a `.txt` and a `.dmp` file, named by the time, in `addons\xihdui\crashes`. Attach the `.txt` to your report. The `.dmp` holds part of the game's memory, chat and names too, so share it only privately, if the maintainer asks for it. |

To report a problem, type `/xh report` and open a [new issue](https://github.com/xirefined/xihdui/issues/new/choose). On Ashita the report is on your clipboard, so paste it in. On both loaders it's also saved in `addons\xihdui\report.txt`, which you can attach. On Ashita it holds the versions, your graphics setup and xihdui's state. On Windower it holds xihdui's version and state only. Neither holds paths or names.

## Uninstall

1. With the game closed, delete `addons\xihdui`. Your settings and HD files go with it.
2. Remove its line from your Ashita script (Windower: `scripts\init.txt`).
3. Optional, on Ashita: delete `config\addons\xihdui` too. It holds the update check setting and its last answer.

The UI scale you set stays in the game's settings: your Ashita boot file, Windower's `settings.xml`, or under VanaCore its `vanacore.ini`. To put that file back as it was before xihdui first changed it, replace it with the copy beside it that ends in `.xihdui-bak`.

## Build it yourself

In WSL (Ubuntu: `sudo apt install gcc-mingw-w64-i686 luajit python3`), from a clone at a release tag (main holds changes waiting for the next release, and the packer refuses it):

```bash
git checkout v<version>
py -3 tools/pybundle.py     # once, in Windows: the Python the zip carries, in build\python
bash tools/release.sh       # in WSL: builds the DLLs, packs build/release/xihdui-<version>.zip and -windower.zip
```

`bash tools/ci.sh` runs every check that needs no game. Building the HD files and comparing the screens needs the game: `python tools/dev.py setup`, then `check`, in a clone ([CONTRIBUTING.md](CONTRIBUTING.md#setting-up)). Releases are made on GitHub from main, by the "prepare release" workflow, which builds the same zips (`.github/workflows/prepare-release.yml`). More: [TECHNICAL.md](TECHNICAL.md#building-from-source).

## Contributing

What's left to redraw is ranked, most seen first, in [ASSETS.md](ASSETS.md#what-to-redo-next). `try.cmd` shows a picture you draw in place in seconds, with no programming. For code, run `python tools/dev.py setup` in a clone. Both are described in [CONTRIBUTING.md](CONTRIBUTING.md).
<!-- pinned issue: link "Art that needs a hand" here once it is posted -->

How the xirefined addons work together (the hook chain, the shared state, the HD files other addons read): [docs/PROTOCOL.md](docs/PROTOCOL.md).

## Credits and licence

MIT ([LICENSE](LICENSE)). The code is written by AI (Claude, by Anthropic). No art is AI-generated. Kenney's Input Prompts (CC0); "Green Sphere 2 PNG" by clipartcotttage (CC BY 3.0); "Metal ball" by sannas66 (CC BY 4.0). The security token, the PlayOnline logo, the title logo and the expansion banners are Square Enix's, and two icons are made from its work (the chest from the game's model, the ball from its logo's E). Every asset and its source: [ASSETS.md](ASSETS.md). How it works and how to build it from source: [TECHNICAL.md](TECHNICAL.md). Changes: [CHANGELOG.md](CHANGELOG.md).
