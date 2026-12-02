#!/bin/bash
# The Lua tests and a syntax check of every addon file, and the build's font choice (tests\run.ps1's, for Linux and WSL:
# needs luajit, and python3 with Pillow for the last)
cd "$(dirname "$0")"
fail=0
for f in ../addon/*.lua ../windower/xihdui/*.lua; do luajit -e "assert(loadfile([[$f]]))" || fail=1; done
for t in test_core test_ui test_app test_ashita_entry test_windower test_xireport test_xiupdate lua51_check; do luajit $t.lua || fail=1; done
# the build's font choice (/xh build's window never stops to ask): Python with Pillow (python3-pil). Without it, said and
# skipped, but on GitHub, whose workflows install it
if python3 -c 'import PIL' 2>/dev/null; then python3 -I test_build_fonts.py || fail=1
elif [ -n "$GITHUB_ACTIONS" ]; then echo "test_build_fonts.py: no Pillow for python3"; fail=1
else echo "test_build_fonts.py: skipped (no Pillow for python3 here: sudo apt install python3-pil)"; fi
exit $fail
