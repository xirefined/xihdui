# Releases

Changes land on main one at a time, each tested. Players get them in releases, made now and then when the maintainer
decides, so an update notice means something worth installing. A release is made on GitHub, from main, with one click.

## Versions

- **The version in the repo is always a release's**: the last one, until the next is made. Only the release sets it;
  no change and no pull request touches `addon.version` (either loader's entry) or CHANGELOG.md.
- **A build between releases** is the last release and a fourth number: how many commits the build has since that
  release, merged branches' too (0.18.1.7), so it only ever grows on main. It is worked out from git when you build (`python tools/xiver.py build`), never
  committed: `fonts\build_all.ps1` names the DLL with it (`xihdui-0.18.1.7.dll`; a running game keeps a DLL of the
  same name loaded, so each build needs its own) and writes it into the copies it installs and into `xh_build.txt`.
  Without the release's tag (a clone without tags, or tags deleted) the fourth number counts every commit in the
  history instead, so it still only grows and stays above any build counted from a tag (`git fetch --tags` gives the
  release's own count).
- They sort as numbers: 0.18.1 < 0.18.1.7 < 0.18.2. The update check compares the same way, so a build never says a
  release is out unless a newer one is. The addon removes the older versions' and builds' DLLs from its folder.

## Between releases

Each change says what it does for a player in a file of its own, `changes/<name>.md`
([how](https://github.com/xirefined/xihdui/blob/main/changes/README.md)), and it stays there until a release. Two
changes never touch the same file, so pull requests don't collide over the changelog or the version.

- **A pull request** into main: the change and its `changes/` file. `.github/workflows/checks.yml` runs the tests that
  need no game (`tools/ci.sh`) and checks the pull request leaves the version and the changelog alone
  (`tools/xiver.py pr`). The replay gate needs the game: the maintainer runs it before a release (below).
- **On the maintainer's PC**, a change made in a copy lands with `python tools/work.py land`: the build, the tests and
  the replay gate run on it merged with main's newest, and the gate's pass is recorded in `tools/gate-stamp.txt` (the
  digest of the code it passed on: `tools/gatestamp.py`).

Main is always the next release. `python tools/xiver.py pending` lists what it would hold.

## Making a release

1. **The gate and a rehearsal on main as it is.** `python tools/work.py new gate`, then there `python tools/work.py
   stamp`: the build, the tests and the gate on main, with only the free fonts too, then the release GitHub would make
   rehearsed in a throwaway copy (both zips packed and tested as a new player gets them, `tools/release_test.ps1`); the
   new stamp, which records all of it, lands. Then `python tools/work.py done gate`, and push main. A landing's stamp
   is the gate with the maintainer's fonts only: "prepare release" refuses it.
2. **What is in the way** (optional): in the main folder, `python tools/release.py --check`. Without `--check` it runs
   the same gate and rehearsal as step 1 there, recording nothing.
3. **On GitHub**: Actions, **prepare release**, Run workflow on main: patch (0.18.1 to 0.18.2), minor (0.19.0), major
   (1.0.0), or an exact version. "Dry run" makes and tests it without pushing anything, and keeps the zips GitHub packed
   as the run's artifact (`release-zips`, for a week): `tools\release_test.ps1 -Zip <xihdui-X.zip>` (and `-Windower -Zip
   <xihdui-X-windower.zip>`, Ashita's zip beside it) builds and tests exactly those on Windows.

The workflow (`.github/workflows/prepare-release.yml`) refuses unless the gate's stamp is main's code
(`tools/gatestamp.py check`; the docs, `changes/` and the entries' version line don't count). Before a release,
`python tools/work.py stamp` can also record the gate with only the free fonts and a rehearsal of both zips, as a new
player gets them (`check --release` then passes); it isn't required. It gathers the change
files into CHANGELOG.md as `## <version> (<date>)` in the order they came onto main and deletes them, sets the version
in both entries (`tools/xiver.py release`), runs `tools/ci.sh` and `tools/release.sh` on that, commits
`<version>: release`, tags `v<version>`, and pushes both at once (nothing is pushed if main moved on meanwhile: run it
again). Then `.github/workflows/release.yml` publishes: it checks the tag's code again (the gate's stamp, without the
rehearsal, and `tools/ci.sh`, so a tag pushed by hand gets them too), packs the zips again from the tag on GitHub's runner (with
`XIREFINED_CI` set it makes the bundled Python there, from the downloads `tools/pybundle.py` checks by hash) and
creates the release `xihdui <version>`, its notes that version's CHANGELOG section with the zips' SHA-256, the zips and
`SHA256SUMS.txt` attached, marked pre-release while the workflow's `PRERELEASE` is `'true'`. Nothing is drafted or
attached by hand. Afterwards, pull main: the release commit is GitHub's.

If main is protected so that GitHub Actions may not push to it, give the workflow a token that may (a repository
secret `RELEASE_TOKEN`), or let GitHub Actions bypass the rule.

A release run that failed after the tag was pushed (the release itself not made): Actions, **release**, Run workflow,
with the tag. A tag already released is left as it is; a draft that a failed run left is deleted and made again.

The three workflows and `tools/xiver.py` are the same files in every xirefined repo: `tools/suite.py` checks the others'
copies against these, and `sync` copies them. Each repo's own `tools/ci.sh` and release script do the rest; the release
script packs only a release as made (`tools/xiver.py packable`) and, with `XIREFINED_CI` set, skips what needs the
player's game.

## A fix for a released version

When a fix can't wait for the next release: a branch from the release's tag (`git switch -c fix-0.18.2 v0.18.2`), the
fix and its `changes/` file there. Then the replay gate on the fix, in that folder: `fonts\build_all.ps1`, then
`python tools/gatestamp.py write --result "<its last regress: line>"` and a commit of `tools/gate-stamp.txt`
(`release.yml` refuses a tag whose code isn't the stamp's, and runs `tools/ci.sh` on it). Then locally
`python tools/xiver.py release 0.18.3`, a commit `0.18.3: release` and its tag `v0.18.3`, pushed (the tag on its own:
`git push origin v0.18.3`, which runs `release.yml`). Then the branch is merged back into main (main's
`tools/gate-stamp.txt` kept), its change file already gathered. Main's code has changed with it, so main needs the
gate's stamp again before its next release (step 1 above).
