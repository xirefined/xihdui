#!/bin/bash
# Builds xihdui-<version>.dll (32-bit, for FFXI) and its tests (run on Windows):
#   ./test.exe xihdui-<v>.dll xh_sheet.bin xh_glyphs.bin     nameplates, damage numbers, relayout
#   ./test_canvas.exe xihdui-<v>.dll                               the 4x menu canvas
#   ./test_code.exe xihdui-<v>.dll FFXiMain.unpacked.bin [load address]   finding the game's code, moved too
#   ./test_render_call.exe                                         the suite's render-thread calls (render_call.h)
#   ./replay_cap.exe xihdui-<v>.dll xh_sheet.bin xh_glyphs.bin capture.txt out.bmp ...   a captured frame, drawn to a BMP
set -e
pids=()
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT      # (the same bytes whenever the source is: no build time, no version in its own name)
here="$(cd "$(dirname "$0")" && pwd)"
v="${1:-0.0.0}"
# (SSE2 floats: 0.1 ms a frame quicker than x87 in replays, drawing the same pixels. The image base is fixed: the
# linker otherwise picks one from the output's path, the random $tmp, and the same source gave other bytes each build;
# Windows still moves the DLL where that address is taken)
i686-w64-mingw32-gcc -O2 -Wall -msse2 -mfpmath=sse -shared -static-libgcc -s -Wl,--no-insert-timestamp -Wl,--image-base=0x6b400000 -o "$tmp/xihdui.dll" "$here/xh.c" "$here/canvas.c" "$here/uiscale.c" "$here/crashrec.c" & pids+=($!)
# Windower 4's: the same code as a Lua C module (windower/lua_module.c, which includes xh.c) calling Lua through
# Windower's LuaCore.dll, by an import library made from windower/luacore.def (nothing of Windower's in the repository)
i686-w64-mingw32-dlltool -d "$here/windower/luacore.def" -l "$tmp/libluacore.a" -D LuaCore.dll
i686-w64-mingw32-gcc -O2 -Wall -msse2 -mfpmath=sse -shared -static-libgcc -s -Wl,--no-insert-timestamp -Wl,--image-base=0x6b400000 -Wl,--kill-at -o "$tmp/xihdui-windower.dll" "$here/windower/lua_module.c" "$here/canvas.c" "$here/uiscale.c" "$here/crashrec.c" "$tmp/libluacore.a" & pids+=($!)
# (the twins with debugging information, the same code at the same offsets: debug\xihdui-<v>.dll and
# debug\xihdui-<v>-windower.dll, for tools\crashmap.py)
mkdir -p "$tmp/debug" "$here/debug"
i686-w64-mingw32-gcc -O2 -Wall -msse2 -mfpmath=sse -shared -static-libgcc -g -Wl,--no-insert-timestamp -Wl,--image-base=0x6b400000 -o "$tmp/debug/xihdui.dll" "$here/xh.c" "$here/canvas.c" "$here/uiscale.c" "$here/crashrec.c" & pids+=($!)
i686-w64-mingw32-gcc -O2 -Wall -msse2 -mfpmath=sse -shared -static-libgcc -g -Wl,--no-insert-timestamp -Wl,--image-base=0x6b400000 -Wl,--kill-at -o "$tmp/debug/xihdui-windower.dll" "$here/windower/lua_module.c" "$here/canvas.c" "$here/uiscale.c" "$here/crashrec.c" "$tmp/libluacore.a" & pids+=($!)
i686-w64-mingw32-gcc -O1 -Wall -Wl,--no-insert-timestamp -o "$here/test.exe" "$here/test.c" -ld3d8 -lgdi32 & pids+=($!)
i686-w64-mingw32-gcc -O1 -Wall -Wl,--no-insert-timestamp -o "$here/test_canvas.exe" "$here/test_canvas.c" -ld3d8 -lgdi32 & pids+=($!)
i686-w64-mingw32-gcc -O1 -Wall -Wl,--no-insert-timestamp -o "$here/test_code.exe" "$here/test_code.c" & pids+=($!)
i686-w64-mingw32-gcc -O1 -Wall -Wl,--no-insert-timestamp -o "$here/test_render_call.exe" "$here/test_render_call.c" & pids+=($!)
i686-w64-mingw32-gcc -O1 -Wall -Wl,--no-insert-timestamp -o "$here/replay_cap.exe" "$here/replay_cap.c" -ld3d8 -lgdi32 -lwinmm & pids+=($!)
for p in "${pids[@]}"; do wait "$p"; done; cp "$tmp/xihdui.dll" "$here/xihdui-$v.dll"          # (all at once; set -e stops at one that failed)
cp "$tmp/debug/xihdui.dll" "$here/debug/xihdui-$v.dll"
cp "$tmp/debug/xihdui-windower.dll" "$here/debug/xihdui-$v-windower.dll"
cp "$tmp/xihdui-windower.dll" "$here/xihdui-$v-windower.dll"
echo "built $here/xihdui-$v.dll, xihdui-$v-windower.dll, test.exe, test_canvas.exe, test_code.exe, test_render_call.exe and replay_cap.exe"
