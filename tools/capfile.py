"""A capture (/xh capture) read once, for every tool that looks into one, and the places those tools need: the game
folder, the main folder, the newest built DLL, the HD files, the replayer.

capture.txt (written by dll\\xh\\capture.c): a line a call. Those read here:
  # xihdui capture, back buffer <w> wide   the screen's width (draws on the menu canvas are scaled up to it)
  G <w> <h> <n>                          the render target drawn on from here
  T <stage> <texture> <w> <h> <format>   a texture bound (stage 0: the one a draw shows)
  U <prim> <count> <stride> <fvf> <n> <words...>   a draw from the game's own vertices (floats as hex words)
  (not read here: F <ms>, a frame presented, that many ms after xihdui started; a bare F in older captures)
text.txt: a line a run of text xihdui read: frame, kind (screen, menu), x, y, baseline, glyph set, the words."""
import glob, os, re
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)

# ---------------------------------------------------------------- places

def game():
    """the game folder: local.ps1's ($game = '...', beside the README; never committed), else the usual place"""
    g, p = r'C:\Games\FFXI', os.path.join(root, 'local.ps1')
    if os.path.exists(p):
        m = re.search(r"\$game\s*=\s*['\"]([^'\"]+)", open(p, encoding='utf-8-sig').read())
        if m: g = m.group(1)
    return g

def addon(*p):
    """a path in the installed addon's folder"""
    return os.path.join(game(), 'ashita', 'addons', 'xihdui', *p)

def main_root():
    """the main folder (this one, or the one a work copy was made from)"""
    try:
        import sys
        sys.path.insert(0, here)
        import work
        return work.main_folder()
    except Exception:
        return root

def newest_dll():
    """this copy's newest built DLL, else the main folder's"""
    for r in (root, main_root()):
        got = sorted([d for d in glob.glob(os.path.join(r, 'dll', 'xihdui-*.dll')) if not d.endswith('-windower.dll')], key=os.path.getmtime)   # (the Ashita DLL: the replayer can't load Windower's)
        if got: return got[-1]
    raise SystemExit('no built DLL (dll\\xihdui-*.dll): build first')

def hd_dir():
    """this copy's fonts\\out (its HD files), else the main folder's"""
    for r in (root, main_root()):
        d = os.path.join(r, 'fonts', 'out')
        if os.path.exists(os.path.join(d, 'xh_textures.bin')): return d
    raise SystemExit('no fonts\\out\\xh_textures.bin: build first')

def use_replayer():
    """this copy's dll\\replay_cap.exe, or the main folder's where this copy has not built one (for regress.replay)"""
    import regress
    if not os.path.exists(os.path.join(regress.root, 'dll', 'replay_cap.exe')):
        m = main_root()
        if not os.path.exists(os.path.join(m, 'dll', 'replay_cap.exe')): raise SystemExit('no dll\\replay_cap.exe: build first')
        regress.root = m

def capture_dir(a):
    """a capture's folder: a folder, a stamp in the addon's captures, or "latest" (the newest there)"""
    caps = addon('captures')
    if a == 'latest':
        got = sorted(glob.glob(os.path.join(caps, '*', 'capture.txt')), key=os.path.getmtime)
        if not got: raise SystemExit('no captures in ' + caps)
        return os.path.dirname(got[-1])
    for d in (a, os.path.join(caps, a)):
        if os.path.exists(os.path.join(d, 'capture.txt')): return d
    raise SystemExit('no capture.txt in %s (give a capture folder, its stamp, or latest)' % a)

# ---------------------------------------------------------------- the draws

def draws(cap):
    """every draw from screen-space vertices (XYZRHW) in a capture (its folder, or its capture.txt), in order: dicts of
      line   its line in capture.txt
      rt     the render target's (w, h) (None before the first)
      tex    stage 0's (texture, w, h, format), texture as lower-case hex ('00000000': none)
      prim, stride, fvf, n   as the call gave them
      v      the vertices, n x 7 floats (x, y, z, rhw, colour, u, v), in the render target's pixels; None unless stride 28
      box    (x0, y0, x1, y1) in back-buffer pixels (a menu canvas draw scaled up); uv: (u0, v0, u1, v1) in texels
      colour the first vertex's colour (ARGB)
    and the back buffer's width."""
    path = cap if cap.endswith('.txt') else os.path.join(cap, 'capture.txt')
    bbw, rt, tex, out = None, None, None, []
    for n, line in enumerate(open(path)):
        f = line.split()
        if not f: continue
        if f[0] == '#':
            m = re.match(r'# xihdui capture, back buffer (\d+) wide', line)
            if m: bbw = int(m.group(1))
        elif f[0] == 'G': rt = (int(f[1]), int(f[2]))
        elif f[0] == 'T' and f[1] == '0': tex = (f[2].lower(), int(f[3]), int(f[4]), int(f[5]))
        elif f[0] == 'U' and tex and len(f) > 6 and int(f[4]) & 0xE == 4:
            stride, nv = int(f[3]), int(f[5])
            d = dict(line=n + 1, rt=rt, tex=tex, prim=int(f[1]), stride=stride, fvf=int(f[4]), n=nv, v=None, box=None, uv=None, colour=None)
            if stride == 28 and len(f) >= 6 + nv * 7:
                v = np.array([int(x, 16) for x in f[6:6 + nv * 7]], np.uint32).view(np.float32).reshape(nv, 7)
                s = (bbw or rt[0]) / rt[0] if rt else 1.0
                d.update(v=v, box=(v[:, 0].min() * s, v[:, 1].min() * s, v[:, 0].max() * s, v[:, 1].max() * s),
                         uv=(v[:, 5].min() * tex[1], v[:, 6].min() * tex[2], v[:, 5].max() * tex[1], v[:, 6].max() * tex[2]),
                         colour=int(f[6 + 4], 16))
            out.append(d)
    return out, bbw or 2560

def canvas(ds, bbw):
    """the menu canvas's size: the render target drawn on that is not the back buffer (None: none in the capture)"""
    return next((d['rt'] for d in ds if d['rt'] and d['rt'][0] != bbw), None)

def runs(cap, label=None, bbw=2560, canv=None):
    """text.txt's runs (those saying `label`, any case, when one is given): (words, kind, box in back-buffer pixels: x0,
    y0, x1, y1, the right edge estimated from the letters' count). A menu run is on the canvas, scaled up."""
    got = []
    p = os.path.join(cap, 'text.txt')
    if not os.path.exists(p): return got
    for line in open(p, encoding='utf-8', errors='replace'):
        m = re.match(r'\S+\s+(\w+)\s+x\s+(\S+)\s+y\s+(\S+)\s+baseline\s+(\S+)\s+set\s+(\d+)\s+"(.*)"\s*$', line)
        if not m or (label is not None and label.lower() not in m.group(6).lower()): continue
        s = bbw / canv[0] if m.group(1) == 'menu' and canv else 1.0
        x, y = float(m.group(2)), float(m.group(3))
        b = float(m.group(4)) if m.group(4) != 'na' else y + 10
        got.append((m.group(6), m.group(1), (x * s, y * s, (x + 6.5 * len(m.group(6))) * s, (b + 3) * s)))
    return got
