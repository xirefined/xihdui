- For contributors: releases are made on GitHub (Actions, "prepare release"), from main, when the maintainer decides:
  the `changes/` files are gathered into the changelog then, and the version set then. A change or a pull request no
  longer touches the version or CHANGELOG.md (a pull request that does is refused); a test build's fourth number
  (0.18.1.7) comes from git when it is built (`tools/xiver.py build`). The replay gate's pass is recorded in
  `tools/gate-stamp.txt`, and a release needs it to be main's code (docs/RELEASING.md).
- For contributors: a work copy made before this: merge main into it before `tools/work.py land`, so the landing runs
  the new `work.py`.
- Where the addon's folder can't be listed, the DLLs of builds up to .999 after the release are removed (up to .199).
