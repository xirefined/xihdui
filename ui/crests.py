"""The nations' crests (the 32x32 flags beside "Nation" in the Profile, and wherever else the game shows them) at 4x,
made only from flag pictures the player supplies: none ship with xihdui (fuzzyren's "FFXI - Vana'diel nations/factions
flag & emblems HD", vgen.co/fuzzyren, is the set they are made for; credit the artist). Each picture is found in the
folder by the nation's name in its file name; of a nation's files, the one with its flag's background and border (its
corners opaque) is taken, as the game's crests have theirs. It is fitted whole to the crest's square and scaled down
smoothly (premultiplied, so its edges carry no dark fringe).
usage: crests.py <crest.tex> <nation> <flags folder> <out.png>
       nation: bastok, sandoria, windurst, jeuno, ahturhgan, adoulin, shadowlord. Exit 2: no picture for it."""
import os, re, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from textures import load

K = 4
NAMES = {'bastok': ['bastok'], 'sandoria': ['sandoria', 'san d', 'san_d', 'sandy'], 'windurst': ['windurst', 'windy'],
         'jeuno': ['jeuno'], 'ahturhgan': ['ahturhgan', 'aht urhgan', 'aht_urhgan', 'urhgan'], 'adoulin': ['adoulin'],
         'shadowlord': ['shadowlord', 'shadow lord', 'shadow_lord']}

def pictures(folder, nation):
    """the folder's pictures for that nation (by name, any case, with or without spaces and apostrophes)"""
    out = []
    for n in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not n.lower().endswith(('.png', '.webp', '.jpg', '.jpeg')): continue
        flat = re.sub(r"[^a-z0-9 _]", '', n.lower())
        if any(k in flat or k.replace(' ', '') in flat.replace(' ', '').replace('_', '') for k in NAMES[nation]): out.append(os.path.join(folder, n))
    return out

def coverage(path):
    """how much of its frame the picture fills, 0-1: the flag with its background and border fills nearly all of it
    (fuzzyren's 0.97 to 1.0, some with rounded or soft corners), an emblem on its own far less"""
    a = np.asarray(Image.open(path).convert('RGBA'))[..., 3]
    return float((a > 200).mean())

def make(path, side):
    """the picture fitted whole to side x side, scaled down premultiplied"""
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im, np.float32) / 255
    pm = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    h, w = pm.shape[:2]; s = side / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    small = np.stack([np.asarray(Image.fromarray(pm[..., i], 'F').resize((nw, nh), Image.LANCZOS)) for i in range(4)], -1).clip(0, 1)
    out = np.zeros((side, side, 4), np.float32)
    oy, ox = (side - nh) // 2, (side - nw) // 2
    out[oy:oy + nh, ox:ox + nw] = small
    A = out[..., 3:4]
    rgb = np.where(A > 1e-4, out[..., :3] / np.maximum(A, 1e-4), 0)
    return Image.fromarray((np.dstack([rgb, A]) * 255).round().clip(0, 255).astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    ref, nation, folder, out = sys.argv[1:5]
    rgba, _ = load(ref)
    found = pictures(folder, nation)
    if not found:
        print(f'{nation}: no picture in {folder}'); sys.exit(2)
    pick = max(found, key=coverage)               # (the framed flag over the bare emblem, as the game's crests are framed)
    make(pick, rgba.shape[0] * K).save(out)
    print(f'{nation}: {os.path.basename(pick)} -> {out}')
