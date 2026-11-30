# Releases

Changes land on main one at a time, each tested. Players get them in releases, made now and then when the maintainer
decides, so an update notice means something worth installing.

## Versions

- **A release** is three numbers: 0.17.21. Only `tools/work.py release` sets one.
- **A build between releases** is the last release and a fourth number, which each landing raises: 0.17.20.1,
  0.17.20.2, and so on. Every build's DLL has its own name (`xihdui-0.17.20.2.dll`), since a running game keeps a DLL
  of the same name loaded.
- They sort as numbers: 0.17.20 < 0.17.20.2 < 0.17.21. The update check compares the same way, so a build never says a
  release is out unless a newer one is.

## Between releases

Each change says what it does for a player in `changes/<name>.md` ([how](../changes/README.md)). Landing it
(`tools/work.py land`) adds those lines at the end of `## Unreleased`, at the top of CHANGELOG.md, and raises the build
number. Main is always the next release: everything on it has passed the build, the tests and the replay gate.

## Making a release

1. In a copy that holds nothing else: `python tools/work.py new release`, then there
   `python tools/work.py release` (0.17.21 after 0.17.20.x; `--minor` 0.18.0, `--major` 1.0.0, `--version 0.18.0`).
   `## Unreleased` becomes `## 0.17.21 (<date>)`, the version is set in both loaders' entries, every check runs, and it
   lands on main.
2. In the main folder: `python tools/release.py`. It checks main is that release and nothing private is in it, runs the
   build, tests and gates again (with the free fonts too), packs the zips, tests them as a new player gets them, and
   writes the notes. It prints the tag and publishing steps; publishing is the maintainer's.
3. `python tools/work.py done release`.

## A fix for a released version

When a fix can't wait for the next release: a branch from the release's tag (`git switch -c fix-0.17.21 v0.17.21`),
the fix and its `changes/` lines there, a release 0.17.22 from that branch, then the branch merged back into main.
