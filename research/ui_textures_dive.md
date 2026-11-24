# UI textures that still draw text or chrome as low-res pixels (dive, 2026-10-24)

Research notes, from xihdui's early days (then "hdui"): some paths and numbers have moved since. Made read-only from the
game's texture headers, `fonts/ffxitex.py`, 4K screenshots and a capture. Offsets point at the texture header's flag
byte (0xA1).

**Current Western set** = `ROM/119/51.DAT`. The same textures sit at the **same offsets** in `ROM/176/75` and
`ROM/178/14` (the other Western languages) and in `ROM/91/15` (the JP set; there `menu2fon` is at 0x245810). Older
copies are in `ROM/118/111` and `ROM/0/1`, at different offsets.

## Table of finds

| # | item | texture | DAT @ offset | size / format | status |
|---|---|---|---|---|---|
| 1 | Window headers ("Say", "Network", "Status", "Party", "Target", "Commands"…) | `menu menu2fon`, rows (c): caps y 160–172, lowercase y 173–185 | 119/51 @0x225630 | 256x256 DXT3 | **confirmed** from the capture (below) |
| 2 | Compass letters N E / W S (four 16x16 cells) | `menu news` | 119/51 @0x200090 | 32x32 DXT3 | **found**. The letters are grey/white; the red comes from vertex tint |
| 2b | Compass dial (the disc behind the letters) | `menu compass` | 119/51 @0x2119d0 | 32x32 DXT3 | found (chrome, no text) |
| 2c | Alternative "O" letter (Ouest/Oeste: French) | `menu compass-` | 176/75 and 178/14 @0x257350 | 16x16 DXT3 | found, only in those language sets |
| 3 | "Locked" (target window) | most likely `menu2fon` row (c) glyphs, tinted red | 119/51 @0x225630 | — | **probable, not confirmed**: no capture with a lock-on yet. There is no "Locked" word texture anywhere |
| 3b | the red ▶ ◀ arrows around "Locked" | probably `menu colorbal` (red pennants, bottom right) | 119/51 @0x203670 | 64x64 DXT1 | probable |
| 4 | "Downloading data..." | no word texture in any DAT. Probably `menu2fon` row (c) glyphs; the pulsing dots •●● are `menu2fon` top row (x 72–112, y 2–15) | 119/51 @0x225630 | — | **text not found as a texture**. Dots found |
| 5a | Menu pill buttons (one grey texture; blue/orange come from vertex tint) | `menu buttonto` | 119/51 @0x2025b0 | 64x64 DXT1 | found (see menu_elements.md) |
| 5b | Large first-party pill (reference art) | `menu b1n` | 119/51 @0x2475b0 (also 119/50 @0x129670) | 128x128 DXT1 | found |
| 5c | Window type 1 (blue stripes) | `newtex` / `hfr1` / `corner` / `vfr1` | 0/14: @0x30 / 0x2090 / 0x22f0 / 0x2550 | 128² / 32² / 32² / 32², all DXT1 | found |
| 5d | Window type 2 (brushed metal) | newtex / hfr1 / corner / vfr1 | 0/15: 0x30 / 0x2090 / 0x22f0 / 0x2550 | same | found |
| 5e | Window type 3 (blue stripes, softer) | newtex / corner / hfr1 / vfr1 | 0/16: 0x30 / 0x2090 / 0x22f0 / 0x2550 | same | found |
| 5f | Window type 4 (dark stone) | hfr1 / corner / newtex / vfr1 | 0/17: 0x30 / 0x290 / 0x4f0 / 0x2550 | same | found |
| 5g | Window type 5 (flat grey gradient) | corner / newtex / vfr1 / hfr1 | 0/18: 0x30 / 0x290 / 0x22f0 / 0x2550 | same | found |
| 5h | Window type 6 (gold-cornered black frame, blue marble) | hfr1 / vfr1 / corner / newtex | 0/19: 0x30 / 0x290 / 0x4f0 / 0x750 | same | found |
| 5i | Window type 7 (parchment, beige frame) | newtex / hfr1 / vfr1 / corner | 0/20: 0x30 / 0x2090 / 0x22f0 / 0x2550 | same | found |
| 5j | Window type 8 (teal organic) | corner / vfr1 / hfr1 / newtex | 0/21: 0x30 / 0x290 / 0x4f0 / 0x750 | same | found |
| 5k | Menu cursor hand | `menu yubi` | 119/51 @0x212290 | 32x32 DXT1 | found |
| 5l | Gauges (fill bar, track, bulb) | `menu gauge` | 119/51 @0x202e10 | 64x64 DXT1 | found |
| 6 | HP / MP / TP labels | **no dedicated texture**. In the Status window they are the small menu font (`font font`, already handled). The battle Commands window in the screenshots shows **no** labels next to the gauges, and `gauge` has none baked in | — | — | **not found** as a separate texture |
| 7a | "Aug" "Rare" "Ex" item badges | `menu itemgenr` | 119/51 @0x2148b0 | 32x32 DXT1 | found, baked words |
| 7b | "Alt" "Rare" "Ex" "Tmp" badges (newer) | `menu itm2genr` | 119/51 @0x26ef70 | 32x32 DXT3 | found, baked words |
| 7c | "Prev" / "Next" script + red pennants + coloured orbs | `menu colorbal` | 119/51 @0x203670 | 64x64 DXT1 | found, baked words |
| 7d | "SELECT" "START" "L3" "R3" "L" "R1" "2" pad labels | `menu lrbutton` | 119/51 @0x210970 | 64x64 DXT3 | found (pad UI only) |
| 7e | "On" "Off", "あ" "a" keys | `menu feppal` | 119/51 @0x20c790 | 64x64 DXT1 | found (software keyboard / IME) |
| 7f | Service logos ("XI", "TM", "EQII", "FMO") | `menu cicon` | 119/51 @0x20d850 | 64x64 DXT1 | found (logo art) |
| 7g | Round blue message icons (some with "No", "OK"-style marks) | `menu mesicon` | 119/51 @0x2130d0 | 64x64 DXT1 | found (icons) |
| 7h | ○ × □ △ pad symbols | `menu marubatu` | 119/51 @0x211e30 | 32x32 DXT3 | found |
| 7i | "GEO" "RUN" (+ JP config words) | `menu mn10font` | 119/51 @0x269670 | 128x128 DXT3 | found (survey #7) |
| 7j | "Mnt" (mount) | `menu mnt` | 0/13 @0x2bd0 | 16x16 DXT3 | found, tiny baked word |
| 7k | "Congratulations!" (rainbow) | `hanabi_2text01` | 136/79 @0x7460 (also 372/35 @0x8460) | 256x64 DXT3 | found (event effect) |
| 7l | Help/compose/message icons | `menu msgicon` | 119/51 @0x203ed0 | 64x64 DXT1 | found (icons, no words) |

The survey already lists these, so they are not repeated here: `lvup`/`lvdw` banners, `titlwin`, `chmkfnt`,
`ex*us` logos, `dg_font`, `keytop(hd)`, and the JP label sheets (`menufont`, `menu4fon`, `mn3`–`mn12font`).

## Evidence for the headers (item 1)

The capture shows the canvas drawing 27 glyph quads from one 256x256 DXT3 texture. Each quad is 6–9 texels wide and
7–10 tall, with these UVs:

```
Say     S(190,161,8,10) a(22,175) y(236,175)
Network N(137,161) e(59,175) t(190,174) w(217,175) o(146,175) r(174,175) k(107,173)
Status  S(190,161) t(190,173) a(22,175) t u(197,175) s(181,175)        (x2)
Party   P(158,161) a r t y
```

Cutting those rects out of `menu2fon` spells the words exactly (`headers_composed_from_capture_6x.png`). They also
match the screen pixel for pixel (`screen_Status_vs_menu2fon.png`). So the headers are **not** a sheet of
pre-drawn words. They are run-time strings drawn glyph by glyph from `menu2fon` row (c).

This is the sheet hdui's notes called "29a62448-like 256x256". That was a pointer from another session, not a
hash. The upper half of `menu2fon` is empty in the Western set; the JP set fills it with words.

The glyphs sit at fixed cells: caps A–X on y≈160–172, then "Y Z a–z" on y≈173–185, about 10.6 / 9.5 texels
apart. The capture gives exact rects for 14 letters. The rest can be read off the sheet, or taken from a capture of
more windows.

## What the text looks like, and font guesses

* **Headers / "Target" / likely "Locked" (`menu2fon` c).** A very heavy slab serif with bracket-less square serifs,
  low contrast and a big x-height. It is only slightly oblique: the sheet reads as italic at 4x, but on screen it
  looks upright. White fill with a 1-texel grey/dark outline. Caps ~9–10 texels, x-height ~7.
  Best guesses: **Rockwell Extra Bold / Rockwell Bold**, **Clarendon Bold**, or **ITC Lubalin Graph Demi**; at this
  size Courier Bold made much heavier is also close. This agrees with the survey's #6 call. "Locked" uses the same
  heavy slab in red, consistent with the same glyphs under a red vertex tint.
* **Compass N E W S (`news`).** A calligraphic, chancery-style italic serif: swash N, tall narrow letters, thick
  diagonals, little drop shadow. Grey/white, tinted red in game. Guess: **ITC Zapf Chancery Medium** or
  **Monotype Corsiva**. The "Prev/Next" script in `colorbal` is the same calligraphic family.
* **Item badges (`itemgenr`, `itm2genr`).** Tiny bold condensed sans in coloured roundels (Aug, Rare, Ex, Alt,
  Tmp). Pixel-drawn; any condensed bold grotesque works.
* **"Mnt".** A 16x16 pixel badge, bold sans.
* **"Congratulations!".** A rainbow-gradient rounded sans; looks like **Comic Sans / Tempus Sans**-type casual
  lettering. Treat it as art.
* **Pills, frames, backgrounds.** No text. Pills are a vertex-tinted grey capsule. Window types 1, 3 and 5 are
  geometric (stripes, gradient), so they can be rebuilt as vectors. Types 2, 4, 6, 7 and 8 are painted (metal, stone,
  marble, parchment, organic) and need a scaler or new art.

## Not found / open

* **"Downloading data..."**: there is no texture with these words in any ROM DAT. In the JP set the equivalent
  (データダウンロード中…) is baked in `menufont` next to the •●● dots. The Western set keeps only the dots at the top
  of `menu2fon`, so the English text is drawn from glyphs, most likely `menu2fon` row (c) (it may be `font moji`).
  Needs a capture taken while zoning to confirm.
* **"Locked"**: no word texture. The `menu2fon` glyphs plus `colorbal` arrows are inferred from the screenshot's
  style only. Capture once with a monster locked on to confirm.
* **HP/MP/TP labels in battle**: no dedicated texture exists. The 4K battle screenshots show no labels beside the
  Commands-window gauges. The labels in the Status window are the small `font font` font (already handled). If the
  user means some other spot, a capture of that screen will show which sheet draws it.
* **Theme mapping**: the order 0/14 → type 1 … 0/21 → type 8 comes from menu_elements.md (VTABLE order) and the
  look of the screenshots. It has not been checked against the config setting by switching themes.
* Campaign-map labels (from the roadmap) were not part of this dive. The map art is `menumap conquest` 512x512.

## Files in ui_dive/

Raw previews are named `ROM_<rom>_<dat>_<offset>_<name>.png`. Also:

* `menu2fon_rowc_headers_4x.png`: the header glyph rows;
* `menu2fon_top_loading_dots_4x.png`: the loading dots;
* `headers_composed_from_capture_6x.png`: words rebuilt from the capture's UVs;
* `screen_Status_vs_menu2fon.png` and `screen_Target_Locked.png`: screenshot crops;
* all 32 window-theme textures from `ROM_0_14` to `ROM_0_21`.
