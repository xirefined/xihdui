# Fonts for xihdui

xihdui draws its letters from fonts on your PC. None are included in the download, so `build.cmd` asks which to use
for each part of the interface (names, damage numbers, menus, window titles, the chat log, ...).

For each part you can choose:

- **The font xihdui is made with.** Some are commercial: Helvetica Condensed, Rockwell, FOT-Rodin, Monotype Corsiva,
  MistralMN.
- **A free alternative** that looks close. Two parts have none: the character list's information (MistralMN), and the
  GM sign (Georgia Bold Italic comes with Windows, Rockwell with Microsoft Office).
- **Another font of yours.** Not tested, so it may look off.
- **None.** That part keeps the game's own letters.

The build recommends what you have: the made-with font if it's installed, otherwise the free one.

## Adding a font

Install it as usual (right-click the file, Install), or put the font file in `addons\xihdui\fonts`. Then run
`build.cmd --fonts ask` to choose again (a plain `build.cmd` keeps your last choices).

## Which font draws what

Every font, what it draws, and where to get the free ones: [ASSETS.md](../ASSETS.md#fonts).
