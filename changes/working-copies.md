- For contributors: each change in a copy of its own (`tools\work.py new`), its changelog lines in a file of its own
  (`changes\`), and one way onto main (`tools\work.py land`): it merges main's newest, runs every check and the replay
  gate, sets the version, and writes the changelog and ASSETS.md's tables.
- The replay gate removes its pictures once it has passed (about 6 GB after a full run).
