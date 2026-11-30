#!/bin/bash
# The Lua tests and a syntax check of every addon file (tests\run.ps1's, for Linux and WSL: needs luajit)
cd "$(dirname "$0")"
fail=0
for f in ../addon/*.lua ../windower/xihdui/*.lua; do luajit -e "assert(loadfile([[$f]]))" || fail=1; done
for t in test_core test_ui test_app test_ashita_entry test_windower test_xireport test_xiupdate lua51_check; do luajit $t.lua || fail=1; done
exit $fail
