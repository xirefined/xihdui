**What this changes, and why**

- [ ] What changes for a player is in a file in `changes/` (not CHANGELOG.md)
- [ ] The docs say the new thing wherever they state what changed: the README, docs/commands.md (made by
      `tools/gen_commands.lua`), docs/features.md, TECHNICAL.md (AGENTS.md has the list); `tools/ci.sh` checks links and commands

**How it was checked** (`python tools/dev.py check`, in game, `try.cmd`, your captures)

<!-- if the shared captures changed, drag their pictures in here (fonts/out/regress/own) -->

**For art**
- [ ] Who made it, its source and licence are in `ART` and `PIECES` (`tools/asset_registry.py`) and in ASSETS.md
- [ ] Not made or enlarged by an AI model
- [ ] The score before and after, from `try.cmd`:

**For code**
- [ ] If written with AI: stated here, and run
- [ ] No game file, capture, font or anything of Square Enix's is added
