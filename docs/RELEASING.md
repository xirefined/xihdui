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

Each change says what it does for a player in `changes/<name>.md` ([how](https://github.com/xirefined/xihdui/blob/main/changes/README.md)). Landing it
(`tools/work.py land`) adds those lines at the end of `## Unreleased`, at the top of CHANGELOG.md, and raises the build
number. Main is always the next release: everything on it has passed the build, the tests and the replay gate.

## Making a release

1. In a copy that holds nothing else: `python tools/work.py new release`, then there
   `python tools/work.py release` (0.17.21 after 0.17.20.x; `--minor` 0.18.0, `--major` 1.0.0, `--version 0.18.0`).
   `## Unreleased` becomes `## 0.17.21 (<date>)`, the version is set in both loaders' entries, every check runs, and it
   lands on main.
2. In the main folder: `python tools/release.py`. It checks main is that release and nothing private is in it, runs the
   build, tests and gates again (with the free fonts too), packs the zips, tests them as a new player gets them, and
   writes the notes. It prints the tag and push commands; pushing is the maintainer's.
3. `python tools/work.py done release`.

## On GitHub

Pushing the release's tag (`v0.18.0`) makes the GitHub release. Push main, then the tag on its own
(`git push origin main`, then `git push origin v0.18.0`): GitHub starts no workflow when more than three tags are pushed
at once, and GitHub Desktop's Push sends every annotated tag on main with it. Nothing is drafted or attached by hand: `.github/workflows/release.yml` runs
`bash tools/release.sh` on GitHub's runner (Ubuntu; with `XIREFINED_CI` set it makes the bundled Python there, from the
downloads `tools/pybundle.py` checks by hash), then creates the release named `xihdui 0.18.0`, its notes that version's
CHANGELOG section with the zips' SHA-256, the zips and `SHA256SUMS.txt` attached, marked pre-release while the
workflow's `PRERELEASE` is `'true'`. The workflow is the same file in every xirefined repo: `tools/suite.py` checks the
others' copies against this one, and `sync` copies it. Each repo's release script packs only a release and, with
`XIREFINED_CI` set, skips what needs the player's game.

## A fix for a released version

When a fix can't wait for the next release: a branch from the release's tag (`git switch -c fix-0.17.21 v0.17.21`),
the fix and its `changes/` lines there, a release 0.17.22 from that branch, then the branch merged back into main.
