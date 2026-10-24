#!/bin/bash
# Builds hdui-<version>.dll (32-bit, for FFXI) and its test (runs on Windows: ./test.exe hdui-<v>.dll sheet.bin)
set -e
here="$(cd "$(dirname "$0")" && pwd)"
v="${1:-1.0}"
i686-w64-mingw32-gcc -O2 -Wall -shared -static-libgcc -s -o "$here/hdui-$v.dll" "$here/hdui.c"
i686-w64-mingw32-gcc -O1 -Wall -o "$here/test.exe" "$here/test.c" -ld3d8 -lgdi32
echo "built $here/hdui-$v.dll and test.exe"
