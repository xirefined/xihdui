# What's changing

One small file per change, named after it (`bar-caps.md`), holding the changelog's lines exactly as they should read:

    - The compass ring drawn by <name> (CC BY 4.0), in place of the game's enlarged.

No heading and no version: `tools/work.py land` adds them to CHANGELOG.md under `## Unreleased` and removes them; a
release (`tools/work.py release`) gives that section its version ([docs/RELEASING.md](../docs/RELEASING.md)).
Nobody edits CHANGELOG.md, `addon.version` or ASSETS.md's tables by hand, so two changes never collide there.
