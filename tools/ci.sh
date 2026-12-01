#!/bin/bash
# What can be checked without the game, on Linux or in WSL (luajit, gcc-mingw-w64-i686, python3): the DLL and its test
# programs compile, the Lua tests pass, every picture and font in the repo is recorded, the Python parses, and nothing
# that must not be shared was added. .github/workflows/checks.yml runs it on every push and pull request, and "prepare
# release" on the release it makes. The replay gate needs the game's content: the maintainer's PC runs it, and
# tools/gate-stamp.txt says which code it passed on (tools/gatestamp.py).
#   bash tools/ci.sh
set -e
cd "$(dirname "$0")/.."
step() { echo "== $1"; }
step 'The DLL and its test programs compile'; bash dll/build.sh 0.0.0
step 'Lua tests'; bash tests/run.sh
step 'Every picture and font recorded'; python3 -I tools/assetaudit.py art fonts
step 'Python parses'; python3 -m compileall -q tools ui fonts
step "The gate's cases and the recorded scores are valid"
python3 -c "import json; json.load(open('tools/regress_cases.json')); json.load(open('tools/asset_scores.json'))"
step 'The docs agree with the repo'; python3 -I tools/docscheck.py
step 'Nothing that must not be shared'
bad=$(git ls-files | grep -iE '\.(tex|bin|dat|dll|exe|npz|bmp|log|ttc)$' ; git ls-files | grep -iE '\.(ttf|otf)$' | grep -v '^fonts/free/' || true)
if [ -n "$bad" ]; then echo "$bad"; exit 1; fi
echo "ci: every check passed"
