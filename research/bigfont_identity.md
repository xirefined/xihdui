# Big font identity (FFXI PC `bigfont.tex`)

Research notes (2026-10-26). The scripts that measured it were scratch files and are not kept.

## Headline

**The sheet is two typefaces, not one.**

1. **Latin (cells 0–95, and very likely 622+ and 704+): a Helvetica Condensed design, at a weight between
   Regular and Bold.** The vertical-leg R, spurred G, Helvetica g/y tails, flat t/f terminals and the true-condensed
   proportions all fit, with no extra x-scale needed. The descender letters (g j p q y) are hand-squashed to end at
   row 30. Rodin is not the Latin: its R has a diagonal leg, its G has no spur, and its glyphs need an 0.88 x-squeeze to fit.
2. **Kana and kanji (cells 96+ and 1024+): FOT-Rodin DB (Fontworks) at about 32 px em (em = the cell).** The ink
   matches DB with no emboldening. Two kana differ in form: ひ (and so び/ぴ) and ふ open with a long horizontal
   stroke. This points to an older or different Rodin cut, perhaps NewRodin or a pre-Pro Rodin; that is unconfirmed.
3. **The rasteriser is a hinting one.** Horizontal stems are exactly 3 texels. Overshoots are flattened (O, C, G and S
   are 22 tall, not 23). The x-height snaps from 15.6 to 16. Coverage has at most 16 levels (4-bit AA). This fits
   Fontworks' FiT rasteriser, whose name is in FFXiMain.dll; the link is inference.

So "between DB and B" was an artefact: we were fitting Rodin to Latin glyphs that are not Rodin.

## Evidence: binaries (read-only scan of the game folder)

- **`FFXiMain.dll`:**
  - Has `?CreateFiTWrapper@FiTWrapper@Font@Component@@SAPAV123@PAEJPAUSSettings@123@@Z` at 0x62140.
  - Has `FiTWrapperd.dll` at 0x62190 (the trailing `d` is the usual debug-build suffix).
  - Has `FiTRodinL-U.fit` at 0x658b0.
  - No `FiTWrapper*.dll` and no `.fit`, `.ttf` or `.otf` files exist anywhere in the install. The only "font" files
    are PlayOnline's `fnt000/001.bin` and `polfnt_*_8bit.png`; the latter is not a real PNG.
- **Inference:**
  - A dev or tool path loaded Fontworks' FiT engine with a Rodin `.fit` font. "U" is probably Unicode.
  - "L" might mean Light, but the shipped kana and kanji measure as DB, so "L" may mean something else, or that path
    is unused.
  - The shipped sheet is pre-rendered.
- **Resource names:** `font    moji`, `font    high`, `font    usgaiji` and `font    fontshp` are the font resources
  in the DATs.

## Evidence: web

- **FiT is Fontworks' rasteriser:** Fontworks sells a rasterize engine called "FiT", used with Scaleform (GTMF 2009 talk).
  https://www.gamebusiness.jp/article/2009/06/10/20.html
- **Square Enix uses the Rodin family:** Fontworks credits New Rodin in FINAL FANTASY XV and DRAGON QUEST XI.
  https://en.fontworks.co.jp/fontsearch/newrodinpro-b/ and https://en.fontworks.co.jp/fontsearch/NewRodinPro-M/
- **Community:** FF Pixel Remaster modders name "FOT New Rodin" as the font used on other FF games.
  https://www.nexusmods.com/finalfantasy6/mods/18
- **Not found:** No source (Fontworks case studies, Square Enix credits, FFXIAH, Windower/Ashita, JP sites) names
  FFXI's font. Searches in EN and JP turned up nothing. Fontworks' case list (https://en.fontworks.co.jp/case/) does
  not list FFXI as far as search shows.

## Evidence: measurements

All proportions below are scaled so that cap H = 22 texels. Correlation (corr) is the mean per-glyph Pearson
correlation after centroid alignment and a ±1 texel sub-texel search; renders use 4–8x supersampling. Ink is the
render's sum divided by the game's sum (RGB coverage, alpha > 0).

### Latin stems and proportions (`metrics.py`)

| | H stem | H bar | l stem | n stem | o side | o top | x-ht | desc (p) | H width |
|---|---|---|---|---|---|---|---|---|---|
| **game** | 3.27 | 3.00 | 3.00 | 3.00 | 2.93 | 3.00 | 16.0 | **3.0** | **15** |
| Rodin DB | 3.27 | 2.76 | 3.19 | 3.07 | 3.13 | 2.54 | 15.6 | 5.45 | 16.6 |
| Rodin B | 4.23 | 3.53 | 4.09 | 4.01 | 4.06 | 3.22 | 15.7 | 5.45 | 17.2 |
| Nimbus Sans L Cond Regular | 2.45 | 2.65 | 2.20 | 2.20 | 2.30 | 2.40 | 16.0 | 6.33 | 14.3 |
| Nimbus Sans L Cond Bold | 3.77 | 3.78 | 3.48 | 3.48 | 3.62 | 3.62 | 16.3 | 6.33 | 14.6 |

**What the table shows:**
- **Widths:** the game's glyph widths average 0.874 of Rodin DB's at cap 22 (median over 66 glyphs; `widths.py`). The
  game's H width of 15 sits between Helvetica Condensed (14.3–14.6) and Rodin (16.6).
- **Descenders:** the game's are about half of any font's (3 texels against 5.4–6.6). They were edited to fit the
  cell, with the baseline at 28.

### Latin shape score (`latin2.py`, `cond.py`, `cond2.py`)

The letters scored are the 57 with no descenders; g j p q y are listed separately.

| candidate (size = cap 22) | x-scale | corr | ink | gjpqy |
|---|---|---|---|---|
| **Nimbus Sans L Condensed Regular, +0.25 texel/side emboldening** | 1.00 | **0.964** | 0.96 | 0.81 |
| Nimbus Sans L Cond, 50/50 Regular/Bold coverage blend | 1.00 | 0.962 | 0.97 | – |
| Nimbus Sans L Condensed Bold | 1.00 | 0.946 | 1.15 | 0.85 |
| Arial / Nimbus Regular x0.84, +0.25 | 0.84 | 0.943–0.944 | 0.93–0.95 | 0.80–0.82 |
| Nimbus Sans L Condensed Regular (plain) | 1.03 | 0.942 | 0.81 | 0.81 |
| Arial Narrow Bold | 1.01 | 0.935 | 1.13 | 0.88 |
| Yu Gothic B | 0.92 | 0.935 | 1.03 | 0.82 |
| Rodin B | 0.87 | 0.932 | 1.11 | 0.86 |
| Rodin DB, +0.25 | 0.88 | 0.927 | 1.05 | 0.83 |
| Rodin DB | 0.88 | 0.920 | 0.89 | 0.83 |
| "Helvetica Condensed" files in LOCALAPPDATA | 1.05 | 0.889–0.91 | – | – |
| Segoe UI SB, MS Sans Serif, Open Sans SB, Tahoma B, Verdana B | – | 0.87–0.91 | – | – |

**Notes on the score table:**
- **True condensed beats a scaled regular:** the condensed font at x-scale 1.00 scores 0.964; the regular squeezed to
  0.84 scores 0.943. So the design is a real condensed cut, not a squeeze.
- **The installed "Helvetica Condensed" files are suspect:** their Regular and Medium measure the same (2.43 stem),
  so they are mislabeled or knock-offs. Don't use them as reference.

**Per-letter, Nimbus Cond Regular +0.25 against Rodin DB x0.88:**

| letter | Nimbus Cond | Rodin DB | note |
|---|---|---|---|
| R | 0.986 | 0.830 | vertical leg |
| G | 0.925 | 0.917 | spur |
| M | 0.987 | – | |
| W | 0.982 | – | |
| k | 0.982 | – | |
| 7 | 0.981 | – | |
| 1 | 0.980 | – | |
| f | 0.977 | – | |
| t | 0.967 | – | |
| & | 0.966 | 0.869 | |
| Q | 0.940 | 0.850 | |
| a | 0.912 | – | |
| @ | 0.883 | – | |
| g | 0.741 | – | squashed descender |
| y | 0.866 | – | squashed descender |

### Kana and kanji (`corr.py cjk`, `cjk2.py`)

| font | kana corr (ink) | kanji corr (ink) | best size |
|---|---|---|---|
| **Rodin DB** | **0.874 (1.07)** | **0.902 (1.04)** | 31.5–32.5 px |
| Rodin B | 0.833 (1.33) | 0.848 (1.28) | 32–32.5 |
| Rodin M | 0.793 (0.63) | 0.826 (0.70) | 31.5 |
| Yu Gothic B | 0.757 (1.15) | 0.870 (1.07) | 31.5–34 |
| MS PGothic | 0.685 (0.75) | 0.836 (0.89) | 32 |
| Rodin L / EB / UB | 0.68–0.75 | 0.67–0.73 | – |

**Checks on the kana and kanji:**
- **Single glyphs (Rodin DB):** ア 0.953, さ 0.933, ふ 0.846, ぴ 0.708 (a different ひ form), 漢 0.849 (Yu Gothic B
  scores 0.897 on 漢).
- **Emboldening only hurts:** adding +1/8 or +2/8 texel per side to DB drops kanji to 0.887 and 0.869, with ink at
  1.18 and 1.27.
- **PIL/FreeType's own hinting at 32 px** scores 0.85, because its hinter is not FiT's.
- **Cell fill:** the game's CJK fills the cell as a 32 px em. If the Latin were Rodin at the same em, cap H would be
  25, not 22; this independently says the Latin comes from a different font.

### Advances (`cjk.py`, `adv2.py`)

- **Not from any outline font:** the game's ASCII advances fit no font's metrics. For every font the slope is about
  0.5–0.65 and the RMS residual is 2–2.7 texels.
- **Better explained by ink width:** advance ≈ 0.75 × ink width + 8.3 (RMS 1.3). The advance minus the ink width is
  2–10, most often 4.
- **Like a doubled 1x table:** all advances are even and digits are tabular (18). The table looks like the original
  1x font's integer advances, doubled.
- **Consequence:** advances can't identify the typeface. Keep using `bigfont_adv.json` as is.

## What is confirmed and what is inference

**Confirmed (measured):**
- The Latin and the CJK come from different typefaces at different scales.
- The CJK matches Rodin DB in weight and shape better than any other installed font.
- The Latin matches a true Helvetica Condensed design (Nimbus Sans L Condensed is a Helvetica Condensed clone)
  better than Rodin, Arial, Yu Gothic and the others, at a weight between its Regular and Bold.
- The rasteriser grid-fits: stems snap to whole texels, there are no overshoots, and coverage is 4-bit.
- The descenders are hand-shortened.

**Inference:**
- The Latin is probably Linotype **Neue Helvetica 67 Medium Condensed**, or another mid-weight Helvetica Condensed,
  perhaps one bundled with a Japanese font as its proportional Latin.
- FiT rendered the sheet (FiT strings in FFXiMain).
- The odd ひ/ふ forms come from an earlier Rodin cut, or from NewRodin.
- What "L" means in `FiTRodinL-U.fit`.

## Recommendation

- **Latin: use Nimbus Sans L Condensed** (`%LOCALAPPDATA%\Microsoft\Windows\Fonts\NimbusSanL-ReguCond.ttf`) at
  ≈30.6 px per 32-texel cell (cap 22). Embolden it by about +0.25 texel per side, or blend it about 50/50 with
  `NimbusSanL-BoldCond.ttf`; this gives corr 0.964 and ink 0.96. Keep the game's squashed descender treatment:
  shorten g j p q y so they end at row 30.
- **Kana and kanji: keep FOT-Rodin Pro DB** at ≈32 px em (the cell), with no emboldening.
- **Not installed, worth trying if you can get them** (none were downloaded):
  - **Neue Helvetica 67 Medium Condensed** (Linotype/Monotype; sold on linotype.com, myfonts.com and fonts.com).
    It is confirmed if a no-emboldening render beats 0.964 with ink near 1.0, and if R/G/a/@ improve.
  - **FOT-NewRodin Pro DB** (Fontworks; LETS subscription or fontworks.co.jp). It is confirmed if its ひ/ふ (and
    び/ぴ) open with the long horizontal stroke seen in cells ひ, ぴ and ふ, and if its kana score beats Rodin Pro DB's
    0.874.
  - An older non-Pro "FOT-Rodin" (FiT/bitmap era) can't be bought today.


## Follow-up (2026-10-26): Neue Helvetica 67 Medium Condensed

Installed by the user and scored with latin2.py's method at a 22-texel cap height (size 30.8):

| Font | Shape correlation | Ink |
|---|---|---|
| Neue Helvetica 67 Medium Condensed | 0.911 | 1.07 |
| Nimbus Sans L Condensed Bold | 0.946 | 1.15 |
| Nimbus Sans L Condensed Regular | 0.942 | 0.81 |

- **Weight:** Neue's is right.
- **Shape:** its round letters are wider than the game's: O 0.68 vs 0.89 (Nimbus Bold), @ 0.57 vs 0.92, G 0.75 vs 0.91, also 0, C, e and c. It wins on straight letters (L, T, F, E, M).
- **So:** the game's Latin is likely classic Helvetica Condensed (Medium or Bold), not Neue.
- **Decision:** the user kept Nimbus Sans L Condensed Bold (hdui 0.10.2).
