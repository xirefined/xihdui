# Roadmap

Current features: [docs/features.md](docs/features.md). What is still the game's: the README's
[Not everything is HD yet](README.md#not-everything-is-hd-yet). Art to redo, ranked: [ASSETS.md](ASSETS.md#what-to-redo-next).

## Wanted

Art:
- Hand-drawn compass ring (`compassring`) and nameplate icons still enlarged (`sackicon`, `handsicon`, `shieldgreen` and the
  rest: `try.cmd --list`).
- Hand-drawn (tier S) versions of pieces already drawn by code: the menu cursor (`cursor`), the bar end caps (`barcaps`) and
  the red flags (`flags`).
- Not planned, and wanted only with a style agreed first: the item icons (thousands), the window types 2 and 4 to 8 (painted
  art), the Trust list's role icons and the map pictures.
- A free font close to Mistral (the character list's script), and one for the GM sign (Gelasio Bold Italic is untested).
- A closer free symbol for the music note (`musicnote`).

Testing:
- Playing under Proton, Wine, CrossOver and macOS (only the build is tested there).
- Playing on 1080p and 1440p screens. Most art was tuned at 4K; the replay gate checks every case at 1440p and 1080p too.
- Noto Sans JP in the chat log, by someone who reads Japanese.
- `python tools/dev.py setup` on a new PC.

Code:
- The status icons (the icons for effects on you, such as Protect and Haste) and the campaign map (the war map of Wings of
  the Goddess). Neither is started: a style has to be agreed first.

## Out of scope

- AI-generated or AI-upscaled art ([rules](docs/ASSET_RULES.md)).
- Fitting a font's weight to the game's pixels: fonts keep their own weight.
- Keys and input: see [xikeys](https://github.com/xirefined/xikeys). Performance: see [xiperf](https://github.com/xirefined/xiperf).

## Known issues

- Drawn this way by the game, not by xihdui: the EXP-up status icon's cut edges, and the character creator's race name drawn several
  times while it changes (about 10 frames).
