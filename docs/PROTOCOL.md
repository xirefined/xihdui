# How the suite's mods work together

The suite's DLLs (xihdui, ximap, xiperf, xiwide, xikeys, xirange's Windower DLL) load into the same game process and
often hook the same things. This is the contract between them: what each one exports or shares, and how the others are
expected to use it. Any mod can follow it; nothing here needs a particular loader (Ashita or Windower).

Two files carry the shared code: `dll/xi_chain.c` (the hook chain) and `dll/xi_find.h` (finding the game's code and its
Direct3D device). xihdui's copies are the master; `python tools/suite.py sync` copies them into the other DLL repos and
`python tools/suite.py check` reports any copy that differs. Change them in xihdui only.

## 1. The hook chain (`xi_chain.c`)

Several DLLs replace the same entry of the game's `IDirect3DDevice8` vtable (DrawPrimitiveUP, SetTexture, Present...).
The vtable holds one function; each hook calls the one it replaced. A DLL that simply put its old pointer back would cut
out every hook placed after it, so the suite's DLLs answer three exports about their own hook functions:

| Export | Answer |
|---|---|
| `int xi_chain_next(void *hook, void **next)` | 1, and in `*next` the function `hook` calls next; 0 if `hook` is not one of this DLL's |
| `int xi_chain_relink(void *hook, void *next)` | 1 once `hook` calls `next` from now on; 0 if it is not one of this DLL's |
| `int xi_chain_first(void *hook)` | optional: 1 while `hook` has to be called before any other hook in its slot |

A hook is looked up by its address: the walker finds the module containing it (`GetModuleHandleEx` from an address) and
asks that module's exports. A module without them ends the walk. Chains are walked at most 32 steps.

`xi_chain.c` provides the walks (all `static`, for the DLL that includes it):

- **has** (`xi_chain_has(vtbl, slot, mine)`): 1 while `mine` is in the slot's chain, either on top or below hooks that
  answer `xi_chain_next`.
- **place** (`xi_chain_place(vtbl, slot, mine, &my_next)`):
  - **last** (the default): `mine` goes on top of the vtable and is called first, calling what was there.
  - **first**: when the hooks on top answer `xi_chain_first` with 1, `mine` goes just under the lowest of them, and that
    hook is relinked to call `mine`.
  - `*my_next` is set before anything can call `mine`.
  - Placing a hook already in the chain does nothing. Placed again under a "first" hook, it would end up calling itself.
- **unhook** (`xi_chain_unhook(vtbl, slot, mine, my_next)`):
  - On top: the vtable gets `my_next` back.
  - Below another hook: the hook that calls `mine` is relinked to call `my_next`, and `mine` is out of the chain.
  - Returns 0 when a hook above it belongs to a DLL that cannot be asked. `mine` then has to stay in the chain as a
    pass-through, calling `my_next`, until the game closes. A DLL that is reloaded keeps its old copy loaded for that
    reason.
- **write** (`xi_chain_write(vtbl, slot, fn)`): the slot set, made writable for the write.

With `XI_CHAIN_REGISTRY` defined before including it, `xi_chain.c` also keeps a table of the DLL's hooks
(`xi_chain_register(hook, &next)`) and exports `xi_chain_next` and `xi_chain_relink` from it. A DLL with its own
bookkeeping (xihdui) exports them itself.

Who is first: ximap's hooks read the game's own draws before xihdui replaces them, so ximap answers `xi_chain_first` for
its working hooks, and xihdui, whichever loads last, goes in under them.

## 2. Finding the game's code (`xi_find.h`)

| Function | What it finds |
|---|---|
| `xi_find(image, pattern)` | where `pattern` is in the module at `image`, in its executable sections only |
| `xi_find_in(at, len, pattern)` | the same within `[at, at + len)` |
| `xi_device(image)` | the game's `IDirect3DDevice8`, or NULL |

Patterns:

- A pattern is hex bytes, with `?` or `??` for any byte, and spaces anywhere between bytes: `8b 44 24 08 e8 ? ? ? ? 85 c0`.
- Its first byte must be fixed. It may be any length.
- A pattern is taken only when it is there **exactly once**. Not there means another build of the game, or not the game.
  More than once means it is not certain which one is meant. Either way the result is NULL, and the feature that wanted
  it stays off without writing anything.
- Use `?` only for the bytes that change with where the code sits: absolute addresses, and calls out of the function.
  Keep offsets and constants. A game update that only moves the code then keeps it found, and one that changes the code
  turns the feature off instead of patching the wrong place.

The device: the game keeps its graphics object in a global, with the device at `+0x0C` in it. The global is found by the
game's own code that reads it (two known sites; the second one is used if the first moved). The result is checked:
IDirect3DDevice8's 97 vtable entries must be readable, and the first, the 62nd and the last must be in a loaded module's
code. Otherwise `xi_device` returns NULL, as it does before the game has made its device.

## 3. xihdui's shared state: `Local\xh_state_<pid>`

xihdui creates a named file mapping, `Local\xh_state_<process id>` (4096 bytes), with this structure at its start. The
copy of xihdui that is installed and on writes it every frame and whenever it changes. A copy that is turned off,
uninstalled or replaced by a newer one writes `live` 0.

| Offset | Type | Field | Meaning |
|---|---|---|---|
| 0 | u32 | `abi` | 1; changes only if a field changes meaning |
| 4 | u32 | `size` | the structure's size as written (56 today; 52 before `hdart`) |
| 8 | u32 | `seq` | odd while it is being written |
| 12 | u32 | `live` | 1: xihdui installed, on and drawing; 0 otherwise |
| 16 | u32 | `frame` | xihdui's frame count (moves while `live`) |
| 20 | f32 | `winspeed` | the Window animation speed setting: 1 the game's, 0.5 to 4 |
| 24 | i32 | `wfx_xh` | 1: the game's Window Effect is advanced by xihdui (in real time, finer steps) |
| 28 | i32 | `wfx_n` | the Window Effect's length in steps as xihdui keeps it (0: the option off; -1: not found) |
| 32 | i32 | `wfx_steps_per_tick` | xihdui's steps per 60 Hz tick while `wfx_xh`, else 0 |
| 36 | char[16] | `version` | xihdui's version, from its file name ("0.17.5") |
| 52 | u32 | `hdart` | 1: xihdui's HD pictures are shown (`live`, and its HD art on); 0: the game's own. An addon drawing with xihdui's pack (ximap's map points) uses it only while this is 1 |

Read it as a seqlock: read `seq`, copy the fields, read `seq` again, and use the copy only when both reads are the same
even number. Fields are only ever added at the end (`size` grows); read only what `size` covers. ximap reads it to open
and close its own window in step with the game's.

## 4. xihdui's HD files

Both files are in xihdui's addon folder. They are built by xihdui's tools and are read whole at load. All numbers are
little-endian.

### `xh_textures.bin`: the HD pictures

xihdui finds the game's textures by their bytes and draws its HD picture in their place. ximap reads the same pack for
sheets it draws itself, outside the game's canvas.

| Part | Layout |
|---|---|
| header | `'HDR2'`, u32 count (older packs: `'HDR1'`, without the text set) |
| each entry | u32 game width, u32 game height, u32 game format (a D3DFORMAT or a DXT FourCC), u64 hash, i32 text set, u32 HD width, u32 HD height, u32 levels, then the levels |

- **hash**: 64-bit FNV-1a over the game texture's level 0, row by row, each row's texel bytes only, with no pitch padding (the bytes the game uploads).
- **text set**: -1 for a picture. 0 to 99: a sheet of letters xihdui draws itself from that glyph set. 100 and up mark
  xihdui's special entries, among them 101 a faded copy of the entry before, 102 another picture drawn in its place, and
  103 to 112 particular sheets. A reader that only wants pictures takes the **first** entry for a texture and skips the
  copies after it.
- **levels**: the mip levels, each `max(1, w >> l)` by `max(1, h >> l)` texels of BGRA rows. With 0x100 set, there is one
  level of DXT5 blocks instead (16 bytes per 4×4 block).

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

This file is xihdui's own format. Other mods should treat it as read-only and expect it to change with xihdui's major
versions.

## 5. Screen shape: xihdui and xiwide

xiwide reshapes the 3D scene for wide screens. xihdui reshapes some of its own drawing itself, so the two must never both
reshape the same thing.

| Export | DLL | Answer |
|---|---|---|
| `int xh_shapes(const char *what)` | xihdui | 1 while xihdui gives `what` its true shape itself: `"title"` (the title screen's pictures, with HD art, on a screen that is not 4:3) or `"glyphs"` (text in its letters' own proportions); 0 otherwise, also for unknown names |
| `float xw_aspect(void)` | xiwide | the screen shape xiwide projects the scene for; 0 while it is off |
| `int xw_shapes(const char *what)` | xiwide | 1 for what xiwide reshapes now (`"3d"`), 0 otherwise |

xiwide looks for loaded modules named `xihdui-*.dll` at most every 3 seconds. A reload leaves the old copy loaded, so it
asks the last one listed, which is the newest, and leaves to xihdui whatever xihdui answers 1 for. Without an answer,
xihdui reshapes nothing. The calls are cheap and safe to make every frame.

## 6. Target distance: xihdui and xirange

xirange measures the distance to the target. xihdui can show it in the Target window's row, or in place of the Network
window's numbers; xirange then draws none of its own.

| Export | DLL | Answer |
|---|---|---|
| `int xh_distance_on(void)` | xihdui | 1 while xihdui shows the distance (installed, on, with the Target window's row or the Network window's distance on), whether or not that window is on screen now; 0 otherwise |
| `unsigned xh_targetrow(void)` | xihdui | frames since xihdui last drew the distance: 0 or 1 means it is drawn now, more means it is not, and xirange draws its own; `0xFFFFFFFF` means never |

Several xihdui copies may be loaded after reloads, and the newest is not always the one at work. xirange asks every
loaded copy that has `xh_distance_on` and uses the one that answers 1. Copies without it (before 0.14.14) are judged by
the newest one's `xh_targetrow`.

## 7. Versions that work together

| Mod | Version |
|---|---|
| xihdui | 0.17.x |
| ximap | 0.30.9 or later |
| xirange | 0.3.5 or later |
| xiperf | 2.42 or later |
| xiwide | 0.3 or later |

Older versions still load beside newer ones. Where one side lacks an export, the other falls back to working alone,
described in each section above.
