"""The game's big font sheet (2048x4096: the chat log, the Help line, the title screens' bottom line), each 32-texel
cell's character. The sheet is the game's own character table, block after block:
  ASCII (cells 0-95, a cell's number + 32 its code); every JIS X 0208 symbol, letter and kana in Shift-JIS order
  (from 96); the European letters (Latin-1's from 0xC0, then Windows-1252's 0x80-0xBF); half-width katakana; NEC's
  special characters (circled numbers, Roman numerals, squared units); placeholders (diamonds: left the game's); and
  the kanji of JIS X 0208 levels 1 and 2 in Shift-JIS order (from cell 1024).
Where each block sits is found by matching the font's letters against the game's cells (the offset with the best
correlation, block by block), so a cell in a block is that block's character.
Writes JSON: {"cells": {cell: character}, "unmatched": [cells with ink not named]} and prints each block's place.
usage: bigfont_map.py <bigfont.tex> <font> <out.json>"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load
import numpy as np
from PIL import Image, ImageDraw, ImageFont

tex, fontp, out = sys.argv[1:4]
a, _ = load(tex)
lum = a[..., :3].astype(np.float32).mean(-1) / 255
cells = lum.reshape(128, 32, 64, 32).transpose(0, 2, 1, 3).reshape(-1, 32, 32)
ink = cells.reshape(len(cells), -1).max(1) > 0
font = ImageFont.truetype(fontp, 28 * 4)

def centred(c):
    ys, xs = np.nonzero(c > 0.3)
    if not len(xs): return c
    return np.roll(np.roll(c, 16 - (ys.min() + ys.max()) // 2, 0), 16 - (xs.min() + xs.max()) // 2, 1)
def render(ch):
    im = Image.new('L', (32 * 4, 32 * 4), 0)
    ImageDraw.Draw(im).text((16 * 4, 16 * 4), ch, font=font, fill=255, anchor='mm')
    return centred(np.asarray(im.resize((32, 32), Image.BOX), np.float32) / 255)
def unit(m):
    m = m.reshape(len(m), -1) - m.reshape(len(m), -1).mean(1, keepdims=True)
    return m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-9)
C = unit(np.stack([centred(c) for c in cells]))

def sjis(lo, hi, codec='cp932'):
    out = []
    for code in range(lo, hi + 1):
        lead, trail = code >> 8, code & 0xff
        if not (0x40 <= trail <= 0xfc) or trail == 0x7f: continue
        try: ch = bytes([lead, trail]).decode(codec)
        except UnicodeDecodeError: continue
        if len(ch) == 1: out.append(ch)
    return out

def place(chars, lo, hi, name):
    """the start cell in [lo, hi] where chars (in order) match the game's cells best"""
    R = unit(np.stack([render(c) for c in chars]))
    best = None
    for s in range(lo, hi + 1):
        n = min(len(chars), len(cells) - s)
        sel = ink[s:s + n]
        if sel.sum() < n // 2: continue
        sc = float((C[s:s + n][sel] * R[:n][sel]).sum(1).mean())
        if not best or sc > best[0]: best = (sc, s)
    print('%-30s %4d characters at cell %4d (correlation %.2f)' % (name, len(chars), best[1], best[0]))
    return best[1], R

names = {}
for i in range(96): names[i] = chr(32 + i)
# (the game's quotes are typographic: its " an opening double quote, its ' a closing single one, its ` an opening one;
# its | a broken bar)
names[0x22 - 32], names[0x27 - 32], names[0x60 - 32], names[0x7c - 32] = '“', '’', '‘', '¦'
blocks = [
    ('JIS symbols, letters, kana', [c for c in sjis(0x8140, 0x84be, 'shift_jis')], 90, 100),
    ('Latin-1 letters (0xC0-0xFF)', [chr(c) for c in range(0xc0, 0x100)], 600, 660),
    ('Windows-1252 (0x80-0xBF)', [bytes([c]).decode('cp1252', 'replace') for c in range(0x80, 0xc0)], 680, 740),
    ('half-width katakana', [bytes([c]).decode('cp932') for c in range(0xa1, 0xe0)], 740, 790),
    ('NEC special characters', sjis(0x8740, 0x879c), 900, 960),
    ('kanji, levels 1 and 2', sjis(0x889f, 0x9ffc, 'shift_jis') + sjis(0xe040, 0xeaa4, 'shift_jis'), 1020, 1028),
]
low = []
for name, chars, lo, hi in blocks:
    s, R = place(chars, lo, hi, name)
    for k, ch in enumerate(chars):
        if s + k >= len(cells) or not ink[s + k] or ch == '�': continue
        # (where the block sits is certain: each cell in it is its character; one that matches poorly, a thin or
        # wide letter the game drew narrower, is listed)
        if float(C[s + k] @ R[k]) <= 0.15 and s + k not in names: low.append('%d U+%04X' % (s + k, ord(ch)))
        names.setdefault(s + k, ch)
print('named though they match poorly:', ', '.join(low))
unmatched = [int(i) for i in np.nonzero(ink)[0] if int(i) not in names]
json.dump({'cells': {str(k): v for k, v in sorted(names.items())}, 'unmatched': unmatched}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print(len(names), 'cells named;', len(unmatched), 'cells with ink left the game\'s:', unmatched[:40], '...' if len(unmatched) > 40 else '')
