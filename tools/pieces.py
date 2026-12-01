"""A drawn picture in place of what a script makes: ui\\art\\pieces\\<piece>.png, drawn over the piece's rectangle of its
HD sheet (the piece's checks in tools\\asset_registry.py say where; a piece with several has <piece>.1.png,
<piece>.2.png..., unless it is one picture in several places (its `same`): then <piece>.png goes in all of them, each
place after the first as see-through as the game's own picture there is next to the first, as the small nameplate icons are
next to their large one). Any size: resized to the rectangle's HD size, with its transparency. Fonts' pieces have none (they
are letters, not a picture). tools\\try.py tries one before it is added (XIHDUI_WITH: "<piece>=<file>")."""
import os, sys

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, here)
DIR = os.path.join(root, 'ui', 'art', 'pieces')

def places(piece):
    """[(texture, HD picture, rectangle or None)] a drawn picture of this piece goes to"""
    return [(c[0], c[3] if len(c) > 3 else c[0], c[1]) for c in piece['check'] or [] if c[2] == 'art']

def names(piece):
    """[name] of its drawn pictures, one a place (a `same` piece: its one name for every place)"""
    pl = places(piece)
    return [piece['id'] if len(pl) == 1 or piece.get('same') else f"{piece['id']}.{i}" for i in range(1, len(pl) + 1)]

def drawn():
    """{HD picture: [(texture, rectangle, file, like)]} of every drawn picture there is; like: None, or the (texture,
    rectangle) whose see-through-ness the picture has (a `same` piece's first place)"""
    from asset_registry import PIECES
    tried = dict([os.environ['XIHDUI_WITH'].split('=', 1)]) if os.environ.get('XIHDUI_WITH') else {}
    out = {}
    for p in PIECES:
        pl = places(p)
        for i, ((tex, hd, rect), name) in enumerate(zip(pl, names(p))):
            f = tried.get(name) or os.path.join(DIR, name + '.png')
            like = (pl[0][0], pl[0][2]) if p.get('same') and i else None
            if os.path.exists(f): out.setdefault(hd, []).append((tex, rect, f, like))
    return out

def apply(hd_path, over, ref_dir):
    """the drawn pictures put on an HD sheet (its own texels there replaced, transparency too)"""
    import numpy as np
    from PIL import Image
    from textures import load
    im = Image.open(hd_path).convert('RGBA')
    def game(tex): return load(os.path.join(ref_dir, tex + '.tex'))[0]
    def opacity(tex, rect):                              # (the game's picture's mean opacity where it is drawn)
        g = game(tex); x0, y0, x1, y1 = rect or (0, 0, g.shape[1], g.shape[0])
        a = g[y0:y1, x0:x1, 3].astype(np.float32)
        return float(a[a > 100].mean()) if (a > 100).any() else 255.0
    for tex, rect, f, *like in over:
        p = game(tex)
        k = im.width // p.shape[1]
        x0, y0, x1, y1 = rect or (0, 0, p.shape[1], p.shape[0])
        w, h = (x1 - x0) * k, (y1 - y0) * k
        a = np.asarray(Image.open(f).convert('RGBA'), np.float32) / 255
        if a.shape[:2] != (h, w):                       # (premultiplied: colour does not bleed from transparent texels)
            pm = np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]])
            pm = np.dstack([np.asarray(Image.fromarray(pm[..., c]).resize((w, h), Image.LANCZOS)) for c in range(4)]).clip(0, 1)
            a = np.dstack([(pm[..., :3] / np.maximum(pm[..., 3:], 1e-4)).clip(0, 1), pm[..., 3:]])
        if like and like[0]:
            a = a.copy(); a[..., 3] = (a[..., 3] * opacity(tex, rect) / opacity(*like[0])).clip(0, 1)
        im.paste(Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGBA'), (x0 * k, y0 * k))
    im.save(hd_path)
