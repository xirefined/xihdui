# Models

The 3D models xihdui's pictures are rendered from, so anyone can change a piece and render it again. Players never need them: the pictures ship ready-made in `ui\art`.

| Model | Renders | How | Licence |
|---|---|---|---|
| `metal_ball.blend` | `ui\art\metal_ball.png`: the bars' end caps, the party MP bar's ends, the scroll bar's ball and its thumb's ends, the plain nameplate balls | `ui\render_metal_ball.ps1` (Blender) | "Metal ball" by sannas66, CC BY 4.0 ([ASSETS.md](../../ASSETS.md)) |

The other rendered pieces need no model file: the item badges and the glass orbs are built in Blender by code (`ui\render_badges.ps1`, `ui\blender_orb.py`), and the chest is read from your own game's files at render time (`ui\blender_chest.py`), so none of the game's models is in the repo.

A model added here needs a licence that allows sharing it, recorded in ASSETS.md with the changes made, as CC BY asks. Rendered pictures are new art: compare them in game before they replace what ships.
