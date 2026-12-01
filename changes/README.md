# What's changing

One small file per change, named after it (`bar-caps.md`), holding the changelog's lines exactly as they should read:

    - The compass ring drawn by <name> (CC BY 4.0), in place of the game's enlarged.

Lines only contributors care about start `- For contributors: `. No heading and no version: the files wait here until a
release, which gathers them into CHANGELOG.md under its version, in the order they came onto main, and deletes them
([docs/RELEASING.md](../docs/RELEASING.md)). `python tools/xiver.py pending` shows what is waiting.
Nobody edits CHANGELOG.md, `addon.version` or ASSETS.md's tables by hand, so two changes never collide there.
