"""The nameplates' M globe (the nameplate icon sheet's texels 64-96, 96-128), its inputs for Blender (a developer's tool: the picture
ships ready-made in ui/art, so players never need it): the land as an equirectangular mask, from Natural Earth's 1:110m land
(naturalearthdata.com, public domain; kept as ui/art/ne_land.png), and the M (Monotype Corsiva's, the compass letters' font) as
distances over the icon. ui/blender_icons.py's piece globe makes the ball from them.
  python ui/globe_icon.py --land <ne_110m_land.geojson>        ui/art/ne_land.png from Natural Earth's file (done once)
  python ui/globe_icon.py --shape <out.npz>                    the inputs for Blender"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art')
MW, MH = 24.0, 17.0                     # the M's width and height (texels of the 32-texel icon), in the ball's middle

def land(geojson):
    W, H = 2048, 1024; g = json.load(open(geojson)); im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for f in g['features']:
        geo = f['geometry']
        for poly in ([geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates']):
            for k, ring in enumerate(poly):
                d.polygon([((lon + 180) / 360 * W, (90 - lat) / 180 * H) for lon, lat in ring], fill=0 if k else 255)
    im.save(os.path.join(ART, 'ne_land.png'), optimize=True)

def font():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
    import fontroles
    return fontroles.path('chancery')

def shape(out):
    from PIL import ImageFilter
    lm = np.asarray(Image.open(os.path.join(ART, 'ne_land.png')).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
    f = ImageFont.truetype(font(), 800)
    p = Image.new('L', (1600, 1200), 0); ImageDraw.Draw(p).text((300, 900), 'M', font=f, fill=255, anchor='ls')
    a = np.asarray(p); ys, xs = np.nonzero(a > 127); glyph = p.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    G = 512; S = G / 32
    gl = glyph.resize((int(MW * S), int(MH * S)), Image.LANCZOS); M = Image.new('L', (G, G), 0); M.paste(gl, (int((G - gl.width) / 2), int((G - gl.height) / 2)))
    m = np.asarray(M) > 127
    e = m ^ np.roll(m, 1, 0) | m ^ np.roll(m, 1, 1); pts = np.argwhere(e).astype(np.float32)     # (the outline; each texel's distance to it)
    yy, xx = np.mgrid[0:G, 0:G].astype(np.float32); dist = np.full((G, G), 1e9, np.float32)
    for i in range(0, len(pts), 256):
        q = pts[i:i + 256]; dist = np.minimum(dist, np.sqrt(((yy[..., None] - q[:, 0]) ** 2 + (xx[..., None] - q[:, 1]) ** 2)).min(-1))
    np.savez(out, land=lm, m=np.where(m, -dist, dist) / S)
    print('the globe\'s land and M written')

if __name__ == '__main__':
    if sys.argv[1] == '--land': land(sys.argv[2])
    else: shape(sys.argv[2])
