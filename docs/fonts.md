# Fonts for xihdui

xihdui draws the game's letters again from fonts. **It comes with free ones, so you don't need to find any.** The fonts
it was made with look closest to the game; any of those on your PC is used instead of the free one. They are commercial
or come with Windows or Office, so they can't be included.

| Part | Made with | Where that comes from | Comes with xihdui |
|---|---|---|---|
| Names over characters, party names | Helvetica Condensed Oblique | commercial (Linotype) | TeX Gyre Heros Cn Italic |
| Damage numbers | Helvetica Condensed Bold Oblique | commercial (Linotype) | TeX Gyre Heros Cn Bold Italic |
| Menu labels and buttons, the number on a chat tab | Nimbus Sans L Bold Italic | free (Ghostscript, Linux distributions) | TeX Gyre Heros Bold Italic |
| Title screen buttons, the software keyboard | Nimbus Sans L Bold | free (Ghostscript, Linux distributions) | TeX Gyre Heros Bold |
| Rank letters | Nimbus Sans L Regular | free (Ghostscript, Linux distributions) | TeX Gyre Heros Regular |
| Chat log and Help line | Nimbus Sans L Bold Condensed | free (Ghostscript, Linux distributions) | TeX Gyre Heros Cn Bold |
| Japanese in the chat log and Help line | FOT-Rodin Pro DB | commercial (Fontworks) | Noto Sans JP Medium |
| Window titles, the chat tabs' words | Bookman Old Style Bold (slanted by the build) | with Microsoft Office | TeX Gyre Bonum Bold (slanted too) |
| Job and race abbreviations | Courier New Bold | with Windows | TeX Gyre Cursor Bold |
| Compass letters, "Prev" and "Next" | Monotype Corsiva | with Microsoft Office | TeX Gyre Chorus |
| Male and female signs, the music note | Segoe UI Symbol | with Windows | Noto Sans Symbols 2 |

## The two you would have to find

These have no free font that is close. Without theirs they keep the game's own letters; everything else works. (The character
creator's Change View hint is written in the game's letters, enlarged.)

| Part | Font | Where |
|---|---|---|
| The character list's information, the character creator's race names and stats | **MistralMN** | commercial; not with Windows or Office (Office's Mistral has another name, so it is not found as this one) |
| The GM sign over a Game Master's name | **Georgia Bold Italic** | comes with Windows (look for it on Linux and macOS) |

## How close they are

Each letter against the game's pixels (1 is the same; 2026-11-24, every font on the author's PC tried):

| Part | Made with | Comes with xihdui |
|---|---|---|
| Window titles | Bookman Old Style Bold, slanted: 0.97 | TeX Gyre Bonum Bold, slanted: 0.95 |
| Job and race abbreviations | Courier New Bold: 0.93 | TeX Gyre Cursor Bold: 0.92 |

## Choosing

`build.cmd` shows what each part gets on your PC. Press Enter to build with that, or `c` to choose part by part: the font
xihdui is made with, the free one, another font of yours (not tested, so it may look off), or none (the game's own
letters).

## Adding a font later

Install it as usual (right-click the file, Install), or put its .ttf or .otf file in `addons\xihdui\fonts`. The file's
name doesn't matter: fonts are known by the name inside them. Then run `build.cmd --fonts ask` (a plain `build.cmd`
keeps your last choices, and says when a font xihdui is made with has turned up).

When a new version of xihdui is made with another font for a part, and that font is on your PC, the next build uses it, unless you had
chosen the free font, one of your own or none for that part. (0.16.22: Bookman Old Style Bold for the window titles, Courier
New Bold for the abbreviations.)

## Licences

The free fonts are unchanged, in `addons\xihdui\builder\fonts\free`, each with its licence (SIL Open Font License, or
GUST Font License for TeX Gyre) and where it is from. Every font's maker and licence: [ASSETS.md](../ASSETS.md#fonts).
