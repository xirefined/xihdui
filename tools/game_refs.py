"""The game's textures xihdui's HD pictures are made from, read from the player's own install (never shipped).
Most are in the game's DAT files as the game hands them to the graphics card (DXT1/DXT3, the same bytes): each is found
by its texture name and written as a capture would save it (fonts\\out\\ref\\<name>.tex, see dump_tex in dll\\hdui.c).
The rest exist only in the game's memory (the big font's sheet, which the game builds; the copies it makes in
another format): the DLL saves each the first time the game binds it (HARVEST, written to hdui_harvest.txt for the
DLL: ref\\<name>.tex in the addon folder), and the next build reads them from there.
Each DAT texture's hash is what this version of xihdui was made with: a different one means the game has changed it
(after an update); it is still used, and listed.
usage: game_refs.py <game folder> <ref dir> [harvested ref dir]   (writes what it finds, prints what is missing)
       game_refs.py --harvest-list <out.txt>"""
import os, shutil, struct, sys

# ref name: (DAT under ROM, texture name (16 bytes: two 8-byte halves), the hash xihdui was made with)
DAT_REFS = {
    'menu2fon':    ('119/51', 'menu    menu2fon', 13843306493363189894),
    'compass':     ('119/51', 'menu    news    ', 2773321666546102485),
    'compassring': ('119/51', 'menu    compass ', 13292675181386401213),
    'compassdot':  ('119/51', 'menu    markgree', 773782391716468393),
    'at_open':     ('119/51', 'menu    markgree', 773782391716468393),
    'at_close':    ('119/51', 'menu    markred ', 12065096356088206351),
    'markblue':    ('119/51', 'menu    markblue', 10130031712844415377),
    'itemslot':    ('119/51', 'menu    itemslot', 11908965127457782897),
    'ustatshd':    ('119/51', 'menu    ustatshd', 3920627953511576811),
    'cursor':      ('119/51', 'anc     anc     ', 17923825185101281732),
    'maparrow':    ('119/51', 'anc     btwait  ', 16555941815426111304),
    'bars':        ('119/51', 'menu    gauge   ', 15055646737949494952),
    'buttons':     ('119/51', 'menu    buttonto', 8125571362723676356),
    'parts':       ('119/51', 'menu    colorbal', 1275677077377818773),
    'scroll':      ('119/51', 'menu    hnf999  ', 16073112828126715175),
    'markers':     ('119/51', 'menu    marker  ', 1797097645319473344),
    'netarrow':    ('119/51', 'menu    netmeter', 791277986681074169),
    'icons256':    ('119/51', 'menu    keytop  ', 15948459181275583038),
    'wordtool':    ('119/51', 'menu    keytop  ', 15948459181275583038),
    'georun':      ('119/51', 'menu    mn10font', 669005522663218938),
    'titlebutton': ('119/51', 'menu    b1n     ', 13827757375616536554),
    'titlelabels': ('119/51', 'menu    keytophd', 9502893458228401517),
    'chattab':     ('119/51', 'menu    feppal  ', 9230310772933554034),   # the chat window's tabs
    'slant':       ('119/51', 'menu    slant   ', 17345869841950789831),
    # the nations' crests (the Profile's Nation, ...): HD only from flag pictures the player supplies (ui\crests.py)
    'bcre':        ('119/51', 'menu    bcre    ', 2133256038816395677),
    'scre':        ('119/51', 'menu    scre    ', 15233374213883762235),
    'wcre':        ('119/51', 'menu    wcre    ', 9828613148667427444),
    'jcre':        ('119/51', 'menu    jcre    ', 8063166155899395994),
    'acre':        ('119/51', 'menu    acre    ', 16036041134974457580),
    'adcre':       ('119/51', 'menu    adcre   ', 5906454882472684112),
    'mcre':        ('119/51', 'menu    mcre    ', 12797850011671878824),
    'itemgenr':    ('119/51', 'menu    itemgenr', 15480193027282109180),   # the item badges: Aug, Rare, Ex, Tmp
    'itm2genr':    ('119/51', 'menu    itm2genr', 3639015286481911317),    # and the other sheet: Alt, Rare, Ex, Tmp
    'charinfo':    ('119/50', 'menu    chmkfnt ', 3561099430575911839),
    'token':       ('119/50', 'menu    otp     ', 17590135557339033767),
    'titlwin':     ('119/50', 'menu    titlwin ', 11608004056313295258),   # the title screen's logo
    'warning':     ('119/51', 'menu    warning ', 8853929808645055815),     # the warning triangle (the game's messages, as at log in)
    'mesicon':     ('119/51', 'menu    mesicon ', 17936313359945936131),     # the menus' small blue round icons (To List, Messages, ...)
    'msgicon':     ('119/51', 'menu    msgicon ', 12328588967520027471),     # the Friend List's online status pictures
    'banners1':    ('119/50', 'menu    ex1us   ', 7754109326632405187),    # the title screen's expansion banners
    'banners2':    ('119/50', 'menu    ex2us   ', 10053182991778290759),
    'banners3':    ('119/50', 'menu    ex5us   ', 7803042950943606428),
    'icons128':    ('0/13',   'menu    ustats  ', 10205985846898825367),
    'win1bg':      ('0/14',   'menu    newtex  ', 4422574362156008323),
    'hline':       ('0/14',   'menu    hfr1    ', 15175882176582237779),
    'hcorner':     ('0/14',   'menu    corner  ', 16862188374626383279),
    'win1side':    ('0/14',   'menu    vfr1    ', 5006127925638687267),
}
# ref name: (width, height, D3DFORMAT, hash): textures only in the game's memory, saved by the DLL when bound
HARVEST = {
    'background': (128, 128, 25, 15405808701992403843),   # window type 1's stripes, A1R5G5B5
    'corner':     (32, 32, 25, 9469753604107368579),
    'hframe':     (32, 32, 25, 1133014160756428675),
    'vframe':     (32, 32, 25, 15437452218002006915),
    'win3bg':     (128, 128, 25, 17155257018515653507),   # window type 3's stripes
    'bigfont':    (2048, 4096, 21, 7107581770875402170),  # the big font's sheet, A8R8G8B8, built by the game
    'charinfo_u': (256, 256, 25, 5941604036353452454),    # (uncompressed copies: fastdxt's no-compression switch)
    'token_u':    (64, 64, 21, 10161153770404466475),
    'titlwin_u':  (1024, 1024, 21, 11990902951948245287),
}
# DXT textures whose uncompressed copy is made here too (<name>_u.tex), from the compressed one: its hash
UNPACKED = {
    'banners1': 4584007471953286176,
    'banners2': 7337672970363632023,
    'banners3': 13944357198250544381,
    'msgicon': 16024007235621774411,
    'warning': 6223902351122280028,
    'mesicon': 14440820144554387829,
}
FOURCC = {b'DXT1': (0x31545844, 8), b'DXT3': (0x33545844, 16)}

def fnv(rows):
    h = 1469598103934665603
    for c in rows: h = ((h ^ c) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h

def textures(d, name):
    """each texture named `name` in a DAT's bytes: (width, height, D3DFORMAT, level 0's bytes). A texture is a flag
    byte (0xA1: DXT), its 16-byte name, a BITMAPINFOHEADER, then the four-character code, its size, a dword, the
    blocks (as fonts\\ffxitex.py reads it)"""
    nb = name.encode('latin1'); p = 0
    while True:
        j = d.find(nb, p)
        if j < 0: return
        p = j + 1; o = j - 1
        if o < 0 or d[o] != 0xA1: continue
        w, h, planes, bpp = struct.unpack_from('<iiHH', d, o + 21)
        k = o + 57
        cc = bytes(d[k:k + 4]); cc = cc if cc in FOURCC else cc[::-1]
        if cc not in FOURCC or not (0 < w <= 4096 and 0 < abs(h) <= 4096): continue
        fmt, bs = FOURCC[cc]
        n = ((w + 3) // 4) * ((abs(h) + 3) // 4) * bs
        yield w, abs(h), fmt, bytes(d[k + 12:k + 12 + n])

# the Gil item's icon (item 65535), beside "Current Gil": in the item DAT, not among the DAT textures above
GIL_DAT = '174/48'
def gil_icon(d):
    """the currency DAT's first item's icon, 32x32 BGRA with whole alpha 255, or None. Each item is 0xC00 bytes, every byte
    turned 5 bits right; at 0x280 the icon's length, then a flag 0x91, its 16-byte name, a BITMAPINFOHEADER, 256 BGRA colours
    (alpha 128 is whole), and the rows from the bottom up"""
    r = bytes(((b >> 5) | (b << 3)) & 255 for b in d[:0xC00])
    if len(r) < 0xC00 or r[0x284] != 0x91 or struct.unpack_from('<iiHH', r, 0x284 + 21) != (32, 32, 1, 8): return None
    k = 0x284 + 57; pal, px = r[k:k + 1024], r[k + 1024:k + 2048]
    out = b''.join(pal[i * 4:i * 4 + 3] + bytes([min(255, pal[i * 4 + 3] * 255 // 128)]) for y in range(31, -1, -1) for i in px[y * 32:y * 32 + 32])
    return out if len(out) == 4096 else None

# items' icons xihdui puts its own in place of: ref name -> (item, the general items' DATs it is in, either language's)
ITEM_DATS = ('176/101', '178/40')
ITEM_REFS = {'itempearl': 515}                  # the Linkpearl (tinted by the game with its linkshell's colour)
def item_icon(rec, item):
    """the icon in item's record of a general items' DAT (items 0-4095, one 0xC00-byte record each, as gil_icon reads them),
    exactly as the game puts it in memory (32x32 BGRA, rows top down, alpha 128 whole): what its hash is made from; None if
    the record isn't that item's"""
    r = bytes(((b >> 5) | (b << 3)) & 255 for b in rec[:0xC00])
    if len(r) < 0xC00 or struct.unpack_from('<I', r)[0] != item or r[0x284] != 0x91 or struct.unpack_from('<iiHH', r, 0x284 + 21) != (32, 32, 1, 8): return None
    k = 0x284 + 57; pal, px = r[k:k + 1024], r[k + 1024:k + 2048]
    return b''.join(pal[i * 4:i * 4 + 4] for y in range(31, -1, -1) for i in px[y * 32:y * 32 + 32])

def write_tex(path, w, h, fmt, level0):
    """a capture's .tex: 'HDTX', u32 width, height, format, pitch, rows, then the rows (a row of 4x4 blocks)"""
    bs = 8 if fmt == 0x31545844 else 16
    pitch, rows = ((w + 3) // 4) * bs, (h + 3) // 4
    data = b'HDTX' + struct.pack('<5I', w, h, fmt, pitch, rows) + level0
    write_if_changed(path, data)

def write_if_changed(path, data):
    """the file written only if its bytes differ (what is made from it is dated by it: rewriting it unchanged would
    have every picture made from it made again)"""
    try:
        with open(path, 'rb') as f:
            if f.read() == data: return
    except OSError: pass
    with open(path, 'wb') as f: f.write(data)

def tex_hash(path):
    """(width, height, format, hash) of a .tex, as tools\\build_textures.py's ref_hash"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_textures import ref_hash
    return ref_hash(path)

def extract(game, ref, harvested=None):
    """write every ref this PC can give into `ref`: the DAT ones from the game, the harvested ones copied from the
    addon's ref folder (when their hash is the one listed). Returns (written, changed, missing) names"""
    rom = os.path.join(game, 'SquareEnix', 'FINAL FANTASY XI', 'ROM')
    os.makedirs(ref, exist_ok=True)
    cache, written, changed, missing = {}, [], [], []
    for n, (dat, tname, want) in DAT_REFS.items():
        p = os.path.join(rom, *dat.split('/')) + '.DAT'
        if dat not in cache: cache[dat] = open(p, 'rb').read() if os.path.exists(p) else b''
        found = list(textures(cache[dat], tname))
        if not found: missing.append(n); continue
        # the one xihdui was made with if it is there; else (the game changed it) the first
        pick = next((t for t in found if fnv(t[3]) == want), None)
        if pick is None: pick = found[0]; changed.append(n)
        write_tex(os.path.join(ref, n + '.tex'), *pick)
        written.append(n)
    p = os.path.join(rom, *GIL_DAT.split('/')) + '.DAT'
    gil = gil_icon(open(p, 'rb').read(0xC00)) if os.path.exists(p) else None
    if gil: write_if_changed(os.path.join(ref, 'gilitem.tex'), b'HDTX' + struct.pack('<5I', 32, 32, 21, 128, 32) + gil); written.append('gilitem')
    else: missing.append('gilitem')
    items = next((p for p in (os.path.join(rom, *x.split('/')) + '.DAT' for x in ITEM_DATS) if os.path.exists(p)), None)
    for n, item in ITEM_REFS.items():
        ic = None
        if items:
            with open(items, 'rb') as f: f.seek(item * 0xC00); ic = item_icon(f.read(0xC00), item)
        if ic: write_if_changed(os.path.join(ref, n + '.tex'), b'HDTX' + struct.pack('<5I', 32, 32, 21, 128, 32) + ic); written.append(n)
        else: missing.append(n)
    for n, (w, h, fmt, want) in HARVEST.items():
        src = os.path.join(harvested, n + '.tex') if harvested else None
        if src and os.path.exists(src) and tex_hash(src) == (w, h, fmt, want):
            write_if_changed(os.path.join(ref, n + '.tex'), open(src, 'rb').read()); written.append(n)
        elif not os.path.exists(os.path.join(ref, n + '.tex')):
            missing.append(n)
    for n, want in UNPACKED.items():
        src, dst = os.path.join(ref, n + '.tex'), os.path.join(ref, n + '_u.tex')
        if not os.path.exists(src): continue
        if os.path.exists(dst) and tex_hash(dst)[3] == want: continue
        d = open(src, 'rb').read()
        w, h, fmt = struct.unpack_from('<3I', d, 4)
        if fmt not in (0x33545844, 0x31545844): continue
        body = unpack_dxt(w, h, d[24:], fmt == 0x31545844)
        write_if_changed(dst, b'HDTX' + struct.pack('<5I', w, h, 21, w * 4, h) + body)
        if tex_hash(dst)[3] != want: changed.append(n + '_u')
    return written, changed, missing

def unpack_dxt(w, h, body, dxt1):
    """the A8R8G8B8 rows Direct3D makes of a DXT3 (or DXT1) texture (exact colours, rounded at the end)"""
    out, size = bytearray(w * h * 4), 8 if dxt1 else 16
    for k in range(len(body) // size):
        by, bx = divmod(k, w // 4)
        alpha = 0 if dxt1 else struct.unpack_from('<Q', body, k * size)[0]
        c0, c1, bits = struct.unpack_from('<HHI', body, k * size + size - 8)
        three = dxt1 and c0 <= c1                          # (DXT1's other kind of block: a colour between, and none)
        pal = []
        for n0, n1 in ((2, 0), (0, 2), (1, 1)) if three else ((3, 0), (0, 3), (2, 1), (1, 2)):
            n = n0 + n1
            pal.append([(510 * (n0 * (c0 >> sh & m) + n1 * (c1 >> sh & m)) + n * m) // (2 * n * m) for sh, m in ((0, 31), (5, 63), (11, 31))] + [255])
        if three: pal.append([0, 0, 0, 0])
        for j in range(16):
            at = ((by * 4 + j // 4) * w + bx * 4 + j % 4) * 4; c = pal[bits >> 2 * j & 3]
            out[at:at + 4] = bytes(c if dxt1 else c[:3] + [(alpha >> 4 * j & 15) * 17])
    return bytes(out)

def harvest_list(path):
    """hdui_harvest.txt for the DLL: one line per texture to save, '<name> <width> <height> <format> <hash>'"""
    with open(path, 'w', newline='\n') as f:
        f.write('# textures xihdui saves when the game binds them (ref\\<name>.tex), for its next build\n')
        for n, (w, h, fmt, hsh) in HARVEST.items(): f.write(f'{n} {w} {h} {fmt} {hsh:016x}\n')

if __name__ == '__main__':
    if sys.argv[1] == '--harvest-list': harvest_list(sys.argv[2]); sys.exit()
    w, c, m = extract(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    print(f'{len(w)} game textures read' + (f'; changed by the game: {", ".join(c)}' if c else '') +
          (f'; not found: {", ".join(m)}' if m else ''))
