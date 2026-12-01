# Roadmap

Current features: [docs/features.md](docs/features.md). Art to redo, ranked: [ASSETS.md](ASSETS.md#what-to-redo-next).

## Wanted

Art:
- Hand-drawn compass ring (`compassring`), the nameplate icons still enlarged (`sackicon`, `handsicon`, `shieldgreen` and the rest: `try.cmd --list`), menu cursor (`cursor`), bar end caps (`barcaps`) and
  red flags (`flags`).
- A free font close to Mistral (the character list's script), and one for the GM sign (Gelasio Bold Italic is untested).
- A closer free symbol for the music note (`musicnote`).

Testing:
- Playing under Proton, Wine, CrossOver and macOS (only the build is tested there).
- 1080p and 1440p screens (most art was tuned at 4K).
- Noto Sans JP in the chat log, by someone who reads Japanese.
- `python tools/dev.py setup` on a new PC.

Code:
- The status icons (paused) and the campaign map (not started).

## Out of scope

- AI-generated or AI-upscaled art ([rules](docs/ASSET_RULES.md)).
- Fitting a font's weight to the game's pixels: fonts keep their own weight.
- Keys and input: see [xikeys](https://github.com/xirefined/xikeys). Performance: see [xiperf](https://github.com/xirefined/xiperf).

## Known issues

- Status icons are the game's own.
- Drawn this way by the game, not by xihdui: the EXP-up status icon's cut edges, and the character creator's race name drawn several
  times while it changes (about 10 frames).
