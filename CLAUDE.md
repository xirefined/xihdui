# Working on xihdui with Claude

Several sessions work on this at once. These rules keep them apart; CONTRIBUTING.md and docs/ASSET_RULES.md hold the rest.

- **Never edit the folder that has `main` checked out.** It only takes what lands. `python tools/work.py new <name>` makes a
  copy on its own branch (seconds, about 370 MB, the gate's captures shared); edit, build and commit there.
- **Say what changes** in `changes/<name>.md` (the changelog's lines). Don't edit CHANGELOG.md, `addon.version` or ASSETS.md's
  written tables: landing writes them.
- **Land** with `python tools/work.py land` in the copy, once the project author has approved what they need to see. It
  stops rather than guess. Install from the main folder after landing, not before, unless trying something in game.
- The gate's approved images are accepted (`regress.py --accept`) only after the author has looked; landing carries them.
- Commit as Claude, author and committer both (GIT_AUTHOR_*, GIT_COMMITTER_*). Never push, publish or rewrite history.
- When it's on main, `python tools/work.py done <name>` from the main folder.
