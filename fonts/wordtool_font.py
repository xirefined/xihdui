"""The text-input sheet's letters (ROM menu "wordtool", 256x256): the macro book's and the macro palette's buttons are
lettered from it, and it holds two fonts. Its lower part is the title screen's label sheet at half size, the same
letters in the same places (label_font.json, in the 512 sheet's texels). Its upper part is a grid of its own, 12
texels a cell and 11 a row, the text-entry font: the palette's "Alt 1"-"Alt 0" digits come from there. This writes
label_font.json's glyphs and the grid's, named grid<char> (in the 512 sheet's texels too, as xihdui reads this sheet),
as one glyph set (7) for make_glyph_atlas.py --titles.
usage: wordtool_font.py <wordtool.tex> <label_font.json> <out.json>"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load

X0, CELL, ROW_H, LUM = 3, 12, 10, 140
# each grid row: its top, where in a cell its letters' rectangles start, and its cells' characters (None: not a
# Latin character xihdui draws). The sheet is DXT1: its letters' edges bleed, so their widths are measured from the
# brighter texels only and kept to what a letter of the grid can be; the digits' rectangles are the game's own.
ROWS = [(96, 1, [None, None, None, None, '!', '?', ':', None, None, '/', '@', '1', '2', '3', '4', '5', '6', '7', '8', '9']),
        (107, 0, list('0ABCDEFGHIJKLMNOPQRS')),
        (118, 0, list('TUVWXYZabcdefghijklm')),
        (130, 0, list('nopqrstuvwxyz'))]          # (a texel lower than the others' step: its letters' fill ends at 138)
# the rectangles the game draws the palette's digits with (a capture's, 2026-10-26): what the grid must agree with
GAME = {'1': (136, 96, 5, 10), '2': (148, 96, 6, 10), '3': (160, 96, 6, 10), '4': (172, 96, 7, 10), '5': (184, 96, 6, 10),
        '6': (196, 96, 6, 10), '7': (208, 96, 6, 10), '8': (220, 96, 7, 10), '9': (232, 96, 7, 10), '0': (3, 107, 7, 10)}
# symbols below the grid's letters: those Config's keyboard tooltip draws on its keys ("-" Open Menu, "[" Screenshot,
# "]" Hide Windows; its dash a long one, drawn as the minus sign), and the software keyboard's (its punctuation,
# brackets, guillemets, ç œ ß, the dotless i under ì í î ï): the rectangles the game draws them with (captures of
# 2026-10-30) and their rows' tops. The same character may have two cells (the tooltip's brackets and the keyboard's).
# Not here, the sheet's own shapes sharpened instead (tools\build.py): the accents (cells of 3 texels, too small for an
# outline and a fill; the grave the acute's cell mirrored), and the arrows (Enter's not in the font; Backspace's, the
# font's, too thin beside the game's)
SYMBOLS = [('−', (62, 157, 9, 4), 151), ('[', (193, 141, 5, 12), 140), (']', (201, 141, 5, 12), 140),
           ("'", (65, 205, 3, 5), 205), ('"', (58, 205, 5, 5), 205), ('&', (40, 205, 9, 11), 205),
           ('#', (132, 206, 9, 10), 206), ('(', (117, 205, 5, 13), 205), (')', (123, 205, 4, 13), 205),
           ('[', (94, 205, 4, 13), 205), (']', (100, 205, 4, 13), 205), ('«', (177, 141, 6, 12), 141),
           ('»', (186, 141, 7, 12), 141), ('ç', (166, 207, 7, 10), 205), ('œ', (186, 207, 12, 8), 207),
           ('ß', (150, 205, 7, 10), 205), ('ı', (179, 182, 2, 8), 180)]

def grid(rgba):
    r = rgba.astype(np.float32)
    fill = (r[..., 3] > 0) & (r[..., :3].mean(-1) > LUM)
    out = {}
    for ri, (y, off, chars) in enumerate(ROWS):
        for i, ch in enumerate(chars):
            if ch is None: continue
            x = X0 + CELL * i + off
            if ch in GAME: rect = GAME[ch]
            else:
                cols = np.nonzero(fill[y:y + ROW_H, x:x + CELL - 2].any(axis=0))[0]
                if not len(cols): continue
                rect = (x, y, int(min(11, max(5, x + cols.max() + 2 - x))), ROW_H)   # (to the fill's last column, and its outline)
                if ch.islower():
                    # (a small letter from its own rows, its outline's included: the game's rectangles for Config's
                    # keyboard tooltip's "space" start where the letter does, two or three texels into the row, and
                    # a p's reaches below it; one covering less than the row's fill was not taken for the letter)
                    lit = (r[..., 3] > 0) & (r[..., :3].mean(-1) > 40)
                    rows = np.nonzero(lit[y:y + ROW_H + 1, x + cols.min():x + cols.max() + 1].any(axis=1))[0]
                    if len(rows): rect = (x, y + max(0, int(rows.min()) - 1), rect[2], int(rows.max() - max(0, rows.min() - 1)) + 2)
            ink = [2 * rect[0], 2 * rect[1], 2 * rect[2], 2 * rect[3]]
            out['grid' + ch] = dict(ink=ink, fill=[ink[0] + 1, ink[1] + 1, ink[2] - 2, ink[3] - 2], row=10 + ri,
                                    mask=np.ones((ink[3] - 2, ink[2] - 2), int).tolist(), baseline=2 * (y + ROW_H - 1), rect=rect)
    for n, (ch, rect, y) in enumerate(SYMBOLS):
        ink = [2 * v for v in rect]
        out['grid%d%s' % (n, ch)] = dict(ink=ink, fill=[ink[0] + 1, ink[1] + 1, ink[2] - 2, ink[3] - 2], row=14,
                                mask=np.ones((ink[3] - 2, ink[2] - 2), int).tolist(), baseline=2 * (y + ROW_H - 1), rect=rect)
    return out

if __name__ == '__main__':
    rgba, kind = load(sys.argv[1])
    S = json.load(open(sys.argv[2], encoding='utf-8'))
    G = grid(rgba)
    bad = [(c, G.get('grid' + c, {}).get('rect'), want) for c, want in GAME.items()
           if not G.get('grid' + c) or abs(G['grid' + c]['rect'][0] - want[0]) > 1 or abs(G['grid' + c]['rect'][2] - want[2]) > 1]
    if bad: print('the grid does not agree with the game\'s rectangles:', bad); sys.exit(1)
    for g in G.values(): del g['rect']
    S.update(G)
    json.dump(S, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'{len(S)} glyphs ({len(G)} from the grid) -> {sys.argv[3]}')
