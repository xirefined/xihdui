# How the suite's mods work together

The suite's DLLs load into the same game process. xihdui, ximap, xiperf and xiwide hook the game's Direct3D device, often the same entries. xirange's and xikeys' DLLs (Windower only) hook nothing: xikeys' reads the game's memory, and xirange's writes the block other mods read (section 6). This is the contract between them: what each one exports or shares, and how the others are expected to use it. Any mod can follow it; nothing here needs a particular loader (Ashita or Windower).

Three files carry the shared code: `dll/xi_chain.c` (the hook chain), `dll/xi_find.h` (finding the game's code and its Direct3D device) and `dll/render_call.h` (calls made on the render thread: section 9, with its test `dll/test_render_call.c`). xihdui's copies are the master; `python tools/suite.py sync` copies them into the other DLL repos and `python tools/suite.py check` reports any copy that differs. Change them in xihdui only.

## 1. The hook chain (`xi_chain.c`)

Several DLLs replace the same entry of the game's `IDirect3DDevice8` vtable (DrawPrimitiveUP, SetTexture, Present...). The vtable holds one function; each hook calls the one it replaced. A DLL that simply put its old pointer back would cut out every hook placed after it, so the suite's DLLs answer three exports about their own hook functions:

| Export | Answer |
|---|---|
| `int xi_chain_next(void *hook, void **next)` | 1, and in `*next` the function `hook` calls next; 0 if `hook` is not one of this DLL's |
| `int xi_chain_relink(void *hook, void *next)` | 1 once `hook` calls `next` from now on; 0 if it is not one of this DLL's |
| `int xi_chain_first(void *hook)` | optional: 1 while `hook` has to be called before any other hook in its slot |

A hook is looked up by its address: the walker finds the module containing it (`GetModuleHandleEx` from an address) and asks that module's exports. A module without them ends the walk. Chains are walked at most 32 steps.

`xi_chain.c` provides the walks (all `static`, for the DLL that includes it):

- **has** (`xi_chain_has(vtbl, slot, mine)`): 1 while `mine` is in the slot's chain, either on top or below hooks that answer `xi_chain_next`.
- **place** (`xi_chain_place(vtbl, slot, mine, &my_next)`):
  - **last** (the default): `mine` goes on top of the vtable and is called first, calling what was there.
  - **first**: when the hooks on top answer `xi_chain_first` with 1, `mine` goes just under the lowest of them, and that hook is relinked to call `mine`.
  - `*my_next` is set before anything can call `mine`.
  - Placing a hook already in the chain does nothing. Placed again under a "first" hook, it would end up calling itself.
- **unhook** (`xi_chain_unhook(vtbl, slot, mine, my_next)`):
  - On top: the vtable gets `my_next` back.
  - Below another hook: the hook that calls `mine` is relinked to call `my_next`, and `mine` is out of the chain.
  - Returns 0 when a hook above it belongs to a DLL that cannot be asked. `mine` then has to stay in the chain as a pass-through, calling `my_next`, until the game closes. A DLL that is reloaded keeps its old copy loaded for that reason.
- **write** (`xi_chain_write(vtbl, slot, fn)`): the slot set, made writable for the write.

With `XI_CHAIN_REGISTRY` defined before including it, `xi_chain.c` also keeps a table of the DLL's hooks (`xi_chain_register(hook, &next)`) and exports `xi_chain_next` and `xi_chain_relink` from it. A DLL with its own bookkeeping (xihdui) exports them itself.

Who is first: ximap's hooks read the game's own draws before xihdui replaces them, so ximap answers `xi_chain_first` for its working hooks, and xihdui, whichever loads last, goes in under them.

## 2. Finding the game's code (`xi_find.h`)

| Function | What it finds |
|---|---|
| `xi_find(image, pattern)` | where `pattern` is in the module at `image`, in its executable sections only |
| `xi_find_in(at, len, pattern)` | the same within `[at, at + len)` |
| `xi_device(image)` | the game's `IDirect3DDevice8`, or NULL |

Patterns:

- A pattern is hex bytes, with `?` or `??` for any byte, and spaces anywhere between bytes: `8b 44 24 08 e8 ? ? ? ? 85 c0`.
- Its first byte must be fixed. It may be any length.
- A pattern is taken only when it is there **exactly once**. Not there means another build of the game, or not the game. More than once means it is not certain which one is meant. Either way the result is NULL, and the feature that wanted it stays off without writing anything.
- Use `?` only for the bytes that change with where the code sits: absolute addresses, and calls out of the function. Keep offsets and constants. A game update that only moves the code then keeps it found, and one that changes the code turns the feature off instead of patching the wrong place.

The device: the game keeps its graphics object in a global, with the device at `+0x0C` in it. The global is found by the game's own code that reads it (two known sites; the second one is used if the first moved). The result is checked: IDirect3DDevice8's 97 vtable entries must be readable, and the first, the 62nd and the last must be in code: committed, executable memory, a loaded module's or code made at run time (VanaCore's d3d11 and d3d12 renderers give the game a device whose methods are in no module). Otherwise `xi_device` returns NULL, as it does before the game has made its device.

## 3. xihdui's shared state: `Local\xh_state_<pid>`

xihdui creates a named file mapping, `Local\xh_state_<process id>` (4096 bytes), with this structure at its start. The copy of xihdui that is installed and on writes it every frame and whenever it changes. A copy that is turned off, uninstalled or replaced by a newer one writes `live` 0.

| Offset | Type | Field | Meaning |
|---|---|---|---|
| 0 | u32 | `abi` | 1; changes only if a field changes meaning |
| 4 | u32 | `size` | the structure's size as written (56 today; 52 before `hdart`) |
| 8 | u32 | `seq` | odd while it is being written |
| 12 | u32 | `live` | 1: xihdui installed, on and drawing; 0 otherwise |
| 16 | u32 | `frame` | xihdui's frame count (moves while `live`) |
| 20 | f32 | `winspeed` | the Window animation speed setting: 1 the game's, 0.5 to 4 (the setting's range; the DLL takes 0.25 to 8) |
| 24 | i32 | `wfx_xh` | 1: the game's Window Effect is advanced by xihdui (in real time, finer steps) |
| 28 | i32 | `wfx_n` | the Window Effect's length in steps as xihdui keeps it (0: the option off; -1: not found) |
| 32 | i32 | `wfx_steps_per_tick` | xihdui's steps per 60 Hz tick while `wfx_xh`, else 0 |
| 36 | char[16] | `version` | xihdui's version, from its file name ("0.17.5") |
| 52 | u32 | `hdart` | 1: xihdui's HD pictures are shown (`live`, and its HD art on); 0: the game's own. An addon drawing with xihdui's pack (ximap's map points) uses it only while this is 1 |

Read it as a seqlock: read `seq`, copy the fields, read `seq` again, and use the copy only when both reads are the same even number. Fields are only ever added at the end (`size` grows); read only what `size` covers. ximap reads it to open and close its own window in step with the game's.

## 4. xihdui's HD files

Both files are in xihdui's addon folder. They are built by xihdui's tools and are read whole at load. All numbers are little-endian.

### `xh_textures.bin`: the HD pictures

xihdui finds the game's textures by their bytes and draws its HD picture in their place. ximap reads the same pack for sheets it draws itself, outside the game's canvas.

| Part | Layout |
|---|---|
| header | `'HDR2'`, u32 count (older packs: `'HDR1'`, without the text set) |
| each entry | u32 game width, u32 game height, u32 game format (a D3DFORMAT or a DXT FourCC), u64 hash, i32 text set, u32 HD width, u32 HD height, u32 levels, then the levels |

- **hash**: 64-bit FNV-1a over the game texture's level 0, row by row, each row's texel bytes only, with no pitch padding (the bytes the game uploads).
- **text set**: -1 for a picture. 0 to 63: a sheet of letters xihdui draws itself from that glyph set (64 to 99 are not used, and the DLL takes them as pictures). 100 and up mark xihdui's special entries, among them 101 a faded copy of the entry before, 102 another picture drawn in its place, and 103 to 112 particular sheets. A reader that only wants pictures takes the **first** entry for a texture and skips the copies after it.
- **levels**: the mip levels, each `max(1, w >> l)` by `max(1, h >> l)` texels of BGRA rows. With 0x100 set, there is one level of DXT5 blocks instead (16 bytes per 4×4 block).

### `xh_glyphs.bin`: the letters

| Part | Layout |
|---|---|
| header | `'HDG4'`, u32 atlas width, u32 atlas height, u32 atlas levels, u32 glyph count, u32 kerning pair count, f32 atlas pixels per game texel, f32 the space's advance (texels, glyph set 0) |
| glyphs | glyph count × 52 bytes, packed |
| kerning | pair count × 8 bytes: u16 left codepoint, u16 right codepoint, f32 adjustment (texels) |
| atlas | the levels, each `max(1, w >> l)` by `max(1, h >> l)` texels of A8L8 rows (2 bytes per texel; alpha 0x80 is opaque, as in the game's own sheet) |

A glyph, 52 bytes in order:

| Bytes | Fields |
|---|---|
| 0–7 | i16 cell x, y, width, height: the letter's cell on the game's sheet |
| 8–11 | u16 codepoint (words on the sheet, such as "Miss!", get private-use codepoints from U+E000), u16 kind (0 a sheet cell, 1 small-font punctuation, 2 a space) |
| 12–19 | f32 baseline (texels from the cell's top), f32 advance (texels) |
| 20–27 | u16 ×4: the fill slot in the atlas (x, y, width, height; pixels) |
| 28–35 | u16 ×4: the ink slot in the atlas (pixels) |
| 36–47 | f32 origin x, y in the slot (pixels, the pen at the baseline), f32 where the pen goes in the cell (texels from its left) to put the letter where the game's is |
| 48–51 | u16 glyph set, u16 reserved |

This file is xihdui's own format. Other mods should treat it as read-only and expect it to change with xihdui's major versions.

## 5. Screen shape: xihdui and xiwide

xiwide reshapes the 3D scene for wide screens: it changes perspective projections only, never the 2D. xihdui reshapes some of its own 2D drawing (the title screen's pictures, and its letters' proportions). The two never reshape the same thing, so neither has to ask the other, and today neither does.

Both still export what they reshape, for any addon that wants to know:

| Export | DLL | Answer |
|---|---|---|
| `int xh_shapes(const char *what)` | xihdui | 1 while xihdui gives `what` its true shape itself: `"title"` (the title screen's pictures, with HD art, on a screen that is not 4:3) or `"glyphs"` (text in its letters' own proportions); 0 otherwise, also for unknown names and while xihdui is off or unloaded |
| `float xw_aspect(void)` | xiwide | the screen shape xiwide projects the scene for; 0 while it is off |
| `int xw_shapes(const char *what)` | xiwide | 1 for what xiwide reshapes now (`"3d"`), 0 otherwise |

Nothing in the suite calls these today. xiwide doesn't look for xihdui's DLL, and xihdui doesn't look for xiwide's. Each DLL's own test checks its answers. A new caller finds the DLL among the loaded modules and asks the newest copy (a reload leaves the old copy loaded, switched off). A missing export means 0. The calls are cheap and safe to make every frame.

## 6. Target distance: xihdui and xirange

xirange measures the distance to the target. xihdui can show it in the Target window's row, or in place of the Network window's numbers; xirange then draws none of its own.

| Export | DLL | Answer |
|---|---|---|
| `int xh_distance_on(void)` | xihdui | 1 while xihdui shows the distance (installed, on, with the Target window's row or the Network window's distance on), whether or not that window is on screen now; 0 otherwise |
| `unsigned xh_targetrow(void)` | xihdui | frames since xihdui last drew the distance: 0 or 1 means it is drawn now, more means it is not, and xirange draws its own; `0xFFFFFFFF` means never |

Several xihdui copies may be loaded after reloads, and the newest is not always the one at work. xirange asks every loaded copy that has `xh_distance_on` and uses the one that answers 1. Copies without it (before 0.14.14) are judged by the newest one's `xh_targetrow`.

### xirange's shared block: `Local\xirange_<pid>`

xirange writes what it measures each frame into a named file mapping, `Local\xirange_<process id>` (4096 bytes, made by xirange; 100 bytes used, little-endian, no padding). xihdui reads it at each Present for the next frame's distance row. The layout's reference is xirange's `TECHNICAL.md` ("The shared block"); this table follows it.

| Offset | Type | Field | Meaning |
|---|---|---|---|
| 0 | u32 | `magic` | 0x474E5258 (`XRNG`) |
| 4 | u32 | `version` | 1; changes only if a field moves, changes size or goes |
| 8 | u32 | `seq` | odd while xirange writes |
| 12 | u32 | `frame` | one more each frame xirange writes |
| 16 | u32 | `t_index` | the target's entity index; 0 for no target |
| 20 | f32 | `t_dist` | the distance to the target, in yalms, centre to centre |
| 24 | u32 | `t_argb` | the colour xirange shows the distance in (ARGB) |
| 28 | char[24] | `t_text` | the distance as xirange writes it (with its decimals setting), NUL-terminated |
| 52 | 40 bytes | reserved | 0 (ximap's tracked entity until xirange 0.3.3; xihdui's reader still names these bytes `track_*`) |
| 92 | u32 | `flags` | bit 0: xirange's "Controlled by xihdui" setting (`by_xihdui`) is on |
| 96 | u32 | `size` | the bytes laid out, 100 (0 from xirange before 0.2.5: read it as 96) |

- Read it as a seqlock, as section 3's: read `seq`, copy, read `seq` again, and use the copy only when both are the same even number. Check `magic`, `version` 1, and that `size` covers what you read.
- `frame` unchanged for half a second means xirange has stopped. On unload it writes no target and `flags` 0, then lets go of the mapping.
- xihdui draws the distance only with `flags` bit 0 set and a target. While the mapping isn't there, it looks for it again about once a second.
- The layout is written down three times: `xr_share.lua` (xirange on Ashita), `dll/windower/xr_native.c` (xirange on Windower) and xihdui's reader in `dll/xh/rows.c`. A change to it changes all three.

## 7. Versions that work together

The builds tested together on 2026-12-01 (main of each repo, as `tools/xiver.py build` names them). The first public release of each is made from these; at each release, put its version here.

| Mod | Tested together | What it needs from the others |
|---|---|---|
| xihdui | 0.18.1.167 | imguiscale with `/imguiscale system`, for the settings window's System button |
| ximap | 0.31.0.41 | xihdui with `hdart` in its shared state (built after 0.18.1) to draw its map's points the game's way while xihdui's HD art is off; with an older xihdui, `live` alone decides (section 3) |
| xirange | 0.4.0.29 | xihdui 0.14.14 or later for `xh_distance_on` (section 6) |
| xiperf | 2.50.36 | nothing; xihdui reads its `xiperf_texpool_generation` (section 10) |
| xiwide | 0.4.0.29 | nothing (section 5) |
| imguiscale | 1.5.0.30 | nothing |
| xikeys | 1.2.0.22 | nothing |

Older versions still load beside newer ones. Where one side lacks an export or a field, the other falls back to working alone, as each section above describes. xihdui, ximap, xiperf and xiwide carry the shared `render_call.h` (section
9) from their builds of 2026-12-01 on.

## 8. Game sheet cells with more than one use

A cell of a game texture can be drawn for more than one thing, in more than one tint, by the game, by xihdui or by ximap. xihdui's picture of that cell is what every one of them gets (ximap reads xihdui's pack: section 4), so it has to look right in each use. A cell listed here is changed only after it is checked in each use (`docs/ASSET_RULES.md`). This is the master table for the suite; ximap's side is in its `TECHNICAL.md` ("The game's sheets ximap draws").

Tints are the vertex colour as ARGB hex. On screen the game doubles them: colour = texel × tint × 2 / 255, and the same for alpha. Cells are texels on the game's sheet (x0,y0-x1,y1).

| Sheet | Cell | Uses (who draws it) | Tint | xihdui's picture | Source |
|---|---|---|---|---|---|
| maparrow (64x64) | 1,41-21,64 | the player's point on the map screen (the game) and on ximap's map (`draw_player`) | `803141`, alpha 66, 8a or 0c | its own: the sheet's extra, `maparrow_player` (the DLL binds it for this cell with this tint; ximap reads the extra) | capture scan, 303 captures, 2026-12-01; ximap `TECHNICAL.md` |
| maparrow | 1,41-21,64 | the Wide Scan tracking arrow's 4th frame (the game's compass, ximap's `draw_track`) | `c02080f0` | the sheet's own cell: a frame of the cursor-head animation | ximap `/xm status`, read live, 2026-12-01 |
| maparrow | 1,9-21,32; 22,9-42,32; 43,9-63,32; 22,41-42,64; 43,41-63,64 | the Wide Scan arrow's frames 1-3, 5, 6, in that play order with 1,41-21,64 as the 4th, about 100 ms each | `c02080f0` (`2080a0` also seen) | the sheet's own | ximap `/xm status`, 2026-12-01; capture scan |
| cursor (64x64) | six frames: 0,22-32,42; 0,43-32,63; 32,1-64,21; 32,22-64,42; 32,43-64,63; 0,1-32,21 (play order, about 65 ms each) | the menu cursor (the game); the target's cursor on ximap's map; the Wide Scan arrow's frames are made from these, step for step (`ui/hud.py` `CURSOR_PLAY`) | `808080` (ximap); `c02080a0` seen once in the game's | the sheet's own | ximap `/xm status`, 2026-12-01; capture scan |
| markers (64x64) | 32,16-48,32 | the player's ball on the map screen (the game); ximap's ball (`ballx`) | `808080` | the sheet's own | ximap `TECHNICAL.md`; capture scan |
| parts (64x64) | the days' balls, 16-texel cells, 0,0-64,31 | the clock's day ball (the game); the day's orb under ximap's map | `808080`; ximap `61808080` | the sheet's own | ximap `TECHNICAL.md`; `tour_equipment` capture |
| icons256 / wordtool (256x256, one texture) | 243,95-253,107 | the submenu triangle on a menu button (white, its shadow a faint copy taken away from the scene); the triangle after "Storage Options" (grey); the red triangles beside "Locked" | `c0808080` (shadow `31808080`); `802121` for "Locked" | the sheet's own; "Storage Options" and "Locked" from pictures of their own (`tabtri`, `locktri`) | probe of capture 20261026_213136; capture scan |
| icons256 / wordtool | 243,82-253,94 | the triangle pointing left; the other "Locked" one | `c0808080`; `802121` | the sheet's own; "Locked" its own picture | capture scan |
| icons256 / wordtool | the whole sheet | the software keyboard's and macro buttons' letters (glyph set 7) and the icons | `808080` | one picture for both (`tools/build.py`: the letters' sheet with the icons' triangles) | `tools/build.py` |

A use not listed here is not known not to exist: before changing a cell, look for its draws in captures (`tools/probe.py`, or a scan of all captures) and add what turns up.

## 9. Calls made on the render thread (`render_call.h`)

The game's device is not made for two threads, and neither loader runs all of an addon's Lua on the thread that draws: Windower runs it on a thread of its own, Ashita runs load, unload and commands on the thread the command came on. A DLL call from there that hooks the device, makes or lets go of its things, or runs the game's code is handed to the render thread with `render_call.h` (xihdui, ximap, xiperf and xiwide each include their copy):

| Call | What it does |
|---|---|
| `render_post(dev, p, run, keep)` | `run` with `p`'s data made at the next frame, after every call posted before it, no one waiting; `render_post_done(p)` polled at a later frame, `render_post_free(p)` (Windower's) |
| `render_call(dev, run, ctx, ms)` | `run(ctx)` made at the next frame, the caller waiting: 1 once made; 0 when no frame came in `ms`, and then it is never made. Never from a thread the render thread may wait on |
| `render_later(dev, &job)` | the job made at the next frame, no one waiting (Ashita's unload: its Present runs the Lua a waiting thread would hold; work done once a frame) |
| `render_settle(&job)` | the job, if still waiting, made now on the render thread (a load settles its own unload first) |
| `render_run()` | for a DLL's own Present hook: what waits is made there |

- **The boot hook.** Before a DLL's own hooks are in, a Present hook of the header's goes on top of the vtable for the call, makes what waits at the next frame, and takes itself out while it is still on top. When another hook went over it meanwhile, it stays in that chain for good, passing calls through and making later calls from there. It is never put in a second time: it keeps one "next", and put in again it would call round the chain it is already in (ximap 0.31.0.3 crashed at boot that way). The slot is changed by compare-and-swap, and the DLL is pinned once the hook has gone in.
- **A hook cut out.** A hook of another DLL or program that is placed without compare-and-swap (it read the slot just before the boot hook went in, and wrote itself in just after) cuts the boot hook out of the chain while it is still marked in; so does a hook over it that stops calling down. So the header has 32 boot hooks, each with its own "next": a call not taken in 0.5 s while none of its hooks is on top puts a fresh one on top, and the one waited on in vain is not counted on until it runs again. None is ever put in twice. Hooks placed on the render thread by the suite's DLLs read and write the slot without compare-and-swap too (`xi_chain_place`, ximap's install and restack), so a boot hook going in from a Lua thread at that moment is what this covers.
- **Walks stop at it.** The boot hook does not answer `xi_chain_next`, so a walk of the chain (section 1) ends there, as at any hook of a DLL without the protocol. It is on top for at most a frame unless another hook goes over it.
- **No waiting on Windower.** Windower's render thread may wait, in Windower's own hook, for an addon's Lua thread to take an event (a key, a packet). A Lua thread waiting there for the next frame then held the game until its wait ran out (frames of exactly 5 s at zone changes, 2026-12-01). So Windower's callers post (`render_post`) and never wait: xihdui and ximap suspend the coroutine that needs a result and go on at a later prerender, xiperf the same, xiwide asks again at each frame until its switch is made. With no frame, nothing waits; the work goes on when one comes.
- **Never on the caller's thread.** A call is never made on the caller's thread, frame or not. A `render_call` the render thread took just as its time ran out is waited for, as it is being made.

## 10. Texture reuse: xiperf and the texture caches

xiperf can hand a texture the game released back for the next one the game makes of its kind: the same address, size and format, with new content. An addon that keeps textures by address (xihdui's cache of which game textures have an HD picture) must look at them afresh when that happens.

| Export | DLL | Answer |
|---|---|---|
| `unsigned xiperf_texpool_generation(void)` | xiperf | how many textures the pool has handed back so far: when it moves, an address seen before may be another texture now |

xihdui looks for the export among the loaded modules now and then (until found), holds that DLL once found, reads the count each frame and, when it moves, forgets what it had found not to match. The call is cheap.
