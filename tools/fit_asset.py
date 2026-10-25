"""Fits a recreated asset's drawing parameters to the game's: renders it (ui\\hud.py), reduces it to the game's size
and scores it as assetcheck.py does, then improves one parameter at a time (coordinate descent: each tried a step
up and down, the step halved when neither helps) for a few rounds. Prints the parameters found, to paste into
ui\\hud.py, and the score before and after.
usage: fit_asset.py <kind> <ref.tex> [rounds]      kind: compassring (the parameter table COMPASS)"""
import os, sys
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, '..', 'ui'))
from textures import load
import hud
from assetcheck import reduce

TABLES = {'compassring': ('COMPASS', 'FIT_COMPASS')}

def score(kind, p):
    fn, K = hud.KINDS[kind]
    sh = hud.Sheet(p, K)
    fn(p, sh)
    hd = (sh.a * 255).round().clip(0, 255).astype(np.uint8)
    g = p.astype(np.float32) / 255
    amax = max(g[..., 3].max(), 1e-6)
    g = np.dstack([g[..., :3] * g[..., 3:4], g[..., 3:4]])
    o = reduce(hd, p.shape[1], p.shape[0])
    # premultiplied colour and alpha, both at the game's alpha scale: what the eye sees on a plain background
    return 100 - np.abs(g - o)[..., :4].mean() / amax * 255 * 0.5

if __name__ == '__main__':
    kind, ref = sys.argv[1], sys.argv[2]
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    p, _ = load(ref)
    P = getattr(hud, TABLES[kind][0]); only = set(getattr(hud, TABLES[kind][1], P.keys()))
    base = score(kind, p); print('start %.3f' % base)
    step = {k: max(abs(v) * 0.15, 0.2) for k, v in P.items()}
    for rd in range(rounds):
        for k in [k for k in P if k in only]:
            v0, best = P[k], base
            for d in (step[k], -step[k]):
                P[k] = v0 + d
                s = score(kind, p)
                if s > best + 1e-4: best, v1 = s, P[k]
            if best > base: P[k] = v1; base = best
            else: P[k] = v0; step[k] *= 0.5
        print('round %d %.3f' % (rd + 1, base))
    print(TABLES[kind][0] + ' = dict(' + ', '.join('%s=%.3g' % (k, v) for k, v in P.items()) + ')')
