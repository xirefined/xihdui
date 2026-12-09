# The icons made in Blender

How the nameplate icons that are small renderings (the "?", the "i", the green and red "!") are made, so that any of
them can be made again, changed, or joined by another. The game's own look like early-2000s computer renderings shrunk to 32 texels;
these are such renderings again, at 512 pixels. The linkpearl has a scene of its own (`ui/blender_pearl.py`, described in it).

## Making them again

Needs Blender (5.1 was used; nothing to install in it), Python with numpy and Pillow, and Times New Roman (Windows) for the "?".

    powershell -File ui\render_icons.ps1                 all of them, into ui\art
    powershell -File ui\render_icons.ps1 -Only info      one: question, info, green, red
    powershell -File ui\render_icons.ps1 -Out C:\temp    somewhere else, to look before replacing

A render takes from half a minute to a few minutes on the processor. The pictures are kept in the repository and players never need
Blender; a render is run again only to change one. Samples and denoising differ a little between Blender versions: compare before
replacing.

| Icon | Picture | Made by | Used without it |
|---|---|---|---|
| "?" | `ui/art/question_cg.png` | `ui/blender_question.py`, from `ui/question_mark.py --shape` | `question_drawn.png` (lit by code), then `question_flat.png` |
| "i" | `ui/art/info_cg.png` | `ui/blender_icons.py`, piece `info` | `info_flat.png` (`ui/info_icon.py`) |
| green, red "!" | `ui/art/orb_green.png`, `orb_red.png` | `ui/blender_orb.py` | `orb_green_drawn.png`, `orb_red_drawn.png` (`ui/bang_orb.py`) |
| yellow "!" (Records of Eminence) | `ui/art/orb_yellow.png` | `ui/blender_orb.py`, piece `yellow`: the green "!" in yellow glass (`tint`, `fill`) | the game's: the green orb with its yellow day ball over it |
| M globe | `ui/art/globe_cg.png` | `ui/blender_icons.py`, piece `globe`, from `ui/globe_icon.py --shape` | the game's, enlarged |
| two arrows | `ui/art/orb_arrows.png` | `ui/blender_orb.py`, piece `arrows` | the game's, enlarged |
| Square Enix ball | `ui/art/se_ball.png` | `ui/blender_orb.py`, piece `se` | the game's, enlarged |

`ui/gm_sign.py` puts them on the nameplate sheet (`ustatshd`) and `ui/icons128.py` on the small icon sheet, each through
`question_mark.icon`, which takes the first picture there is and gives it the game's own opacity (its cells are drawn at about half,
0x77 to 0x88, the same all over: the game's glass is not see-through).

Where they lie (texels):

| Icon | `ustatshd` | `ustatshd`, small | `icons128` |
|---|---|---|---|
| "?" | 224,0 to 256,32 | 16,16 to 32,32 | 16,16 to 32,32 |
| "i" | 32,160 to 64,192 | | |
| green "!" | 64,64 to 96,96 | 48,0 to 64,16 | 48,0 to 64,16 |
| red "!" | 224,64 to 256,96 | 48,48 to 64,64 | 48,48 to 64,64 |
| Square Enix ball | 192,96 to 224,128 | | |
| M globe | 64,96 to 96,128 | | |
| two arrows | 224,96 to 256,128 | 96,32 to 112,48 | 96,32 to 112,48 |

## What they have in common

- **Nothing is drawn on a render afterwards.** Shape, colour, light, shadow and reflection are all in the scene.
- **The frame:** straight on, no perspective. A ball is 15.7 texels in radius in the 32-texel cell; the "?" fills its cell as the game's.
- **The lamp:** a soft round one, up, left and in front, at (-4.2, -5.2, 5.0) ball radii, 5 across. The game's icons are lit from there.
- **A sky,** paler above than below, and a weak light from behind, low and right: it lifts the dark side and the far edge.
- **Painted balls** (`blender_icons.py`): a rough body under a thin soft coat (no hard reflections), the outermost edge navy and not shiny.
- **A view transform of "Standard",** so colours come out as given.

They differ where they must. The "?" has a neutral sky and front
light, because blue on its red turns it pink. The glass has a room of its own.

## The shapes

- **A mark on a ball is part of the ball:** a cap of the sphere, or a band of it in another colour, so it turns away with it. Flat shapes laid
  on a sphere look stuck on.
- **A raised mark is inflated,** not bevelled: the height whose curvature is the same everywhere inside the outline (`puffed()`: a Poisson
  equation, its root). A height from the distance to the outline leaves ridges along the middle.
- **The "i"** is raised toward the viewer rather than out from the ball, so it keeps its outline.
- **The "?"** is `question_mark.py`'s shape (Times New Roman's, identified by fitting every installed font; `docs/CG_ICONS.md`), as distances
  on a grid: the red inflated, the white swelling a little out of it with a fine groove round it, the dot a ball in front. Smoothing the
  mesh draws its outline in, so it is grown 0.1 texel first; more than that touches the cell's top.
- **The "!"** is `ui/art/exclaim.png`, the menus' own, moved to the ball's middle. Its outline is kept as it is.

## The glass

A solid ball with an index of 1.45. Four things make it read as glass and not as a button:

1. **What is seen through it is bent.** A ray that leaves the ball from a point a fraction `b` of the way out comes from
   `2 (asin b - asin(b / 1.45))` round behind, on the opposite side. `blender_orb.py` uses that backwards: for every direction of the
   room it works out where on the ball it will be seen (`px_`, `py_`) and gives it the light wanted there. So the game's layout can be
   set directly: a pale floor seen at the top, ending in a curved line; a dark wall below with a warm side and a cool one; light gathered
   low and right.
2. **What it reflects is separate** (a second picture, chosen by kind of ray): the lamp, up and left, and a sheen over what is inside, which
   pales the top of the "!" and puts it behind the glass. A point `b` of the way out reflects what is `180 - 2 asin b` degrees from
   straight behind.
3. **The lights lie at the outline and melt inward** (`hr`, `hd` up left; `cr`, `cw` low right), over a dark core, with no dark band
   outside them and no line inside. That is the game's, and it is what makes a ball of it: a highlight set in from the edge, running
   parallel to it, is a button's bevel. Both taper to nothing along the edge.
4. **The edge's colours part** a little (`fringe`: red, green and blue apart), with a few coloured flecks round it (`fleck`), as the game's.

Two workings to know: the lamps on the "!" are linked to it alone (in the glass they show as pale discs), and the ball is transparent to
shadow rays, or no light would reach what is inside. The far wall reflects only partly (`echo`): all of it lays an upside-down copy of the
"!" across the picture.

## The M globe

A painted ball as the "i": the land is Natural Earth's 1:110m map (public domain; `ui/art/ne_land.png`, made once by
`ui/globe_icon.py --land` from its file), turned to face the viewer at `lon`, `lat`; the M is Monotype Corsiva's (the compass
letters' font), raised toward the viewer and outlined as the "i" is. A white polar cap was tried and dropped: at 32 texels a blob.

## The chest

The game's own model, not a model of our own: the chest NPC (file id 2260, `ROM/8/113.DAT`; the id from xi-model-viewer's NPC list)
exported to `.glb` with xi-tools (github.com/vekien/xi-tools, GPL-3.0; `xi mesh export <the DAT> --all-parts --output <folder>`, which
only reads the DAT), then `ui/blender_chest.py` renders it: turned and tilted as the game's icon (`az`, `el`, fitted to it by score), the
icons' lamp up and left, its texture exactly as the game has it.

Its colour is not warmed to the icon's. The game's 32-texel icon is a warmer, brighter brown than its own model's texture, so
tinting the texture toward it would raise the score; it was tried and turned down. The icon's brown came from however its picture
was first rendered, not from the chest: the model's texture is the chest as the game draws it in the world, and the icon is meant
to be that chest. So the texture is never tinted or edited (nor a patch of it painted out), and its lower score is accepted.

## The two arrows

In the "!" orbs' glass, unchanged: only what is inside differs. Each arrow is a band round one circle (`ar`, `aw`) ending in a straight
triangular head (`ahw` half its base, `ahl` its length, its base at `ahead` degrees), `aspan` degrees long; the other is the same turned
half a turn. Each tail is cut along a line parallel to the other head's inner edge (tip to inner barb), `agap` from it. Their faces are
flat with a rounded edge (`flat`, `smooth`), not inflated as the "!" is: inflated, an arrow is a tube.

Drawn anew, not traced: the game's arrows at 32 texels are a blur, and fitting this shape to their pixels gave short stubby stems that
read as two hooks. The proportions came from a common two-arrow sync icon instead; the game's layout (heads up left and down right)
and its green and orange are kept.

What is asked of it, all at once: the "!" orbs' glass; the arrows close (gap 1.5 texels); every tail ending at the cut, parallel to
the other head's inner edge (so `aspan` stays 180: a stem that runs out first ends square); short stems, which come only from big heads;
the orange arrow pointing down and to the right (45 degrees, `ahead` 45); centred and round. Measure each before showing it.

## The Square Enix ball

The logo's E is used as it is, never redrawn or modelled: its outline (three rectangles) and its red bar, in the logo's own units and
colours (#e20a16), become a plain picture. That picture is laid on a grey ball inside the glass, straight from the front (a projection
along the view), with no light on it: it keeps its outline and its colours exactly. The grey ball is lit by the lamp as any ball, which
is what makes the icon read round; the glass round it adds the gloss and the rim. The glass's floor and warm lights are off for it.
The E is as large as the game's (`eh`, about two thirds of the ball's height as it shows); the glass bends less than the "!" orbs' (`ior`
1.15), or the E's corners would bend; it still reflects as strongly as glass (`rior`), so its gloss curves over the E, as the game's does. A
glass that bends little and reflects little makes the ball look flat.

What did not work: the E bent onto the ball's surface (crooked); the E as a modelled solid (not the logo); an E floating in clear glass
with nothing behind it (a flat disc); a light, even glass (a button).

## Changing one

Every number is an option: `name=value` after the output path, or the dictionary `O` in the script. Try at `size=320 samples=48`.

| To | Change |
|---|---|
| make the glass darker or lighter | `top`, `front`, `see` (blender_orb) |
| move or soften the light up left | `hk` (strength), `ha` (half its length, degrees), `hr` (where), `hd` (how far inward) |
| soften the line between the pale and the dark | `floorw`, `cut` up |
| put the "!" further behind the glass | `front` up |
| change the light low right | `caustic`, `cr` (where), `cw` (how wide), `edgelow` |
| strengthen the rim's colours | `fringe`, `fleck` |
| change a ball's colours | `blue`, `white`, `line` (linear, 0 to 1) |
| harden the highlight | `coatrough` down, `keysize` down |
| raise the "i" | `lift` |

Then: compare with the game's at 16, 32, 65 and 98 pixels on light and dark; score it (`tools/assetcheck.py`, or `tools/try.py <piece>`);
look at it in a game frame. The replayer does not draw the icons over names, so that is done in the game: put the new cell in the place of
one that is on screen (a new adventurer's "?") in a copy of `xh_textures.bin`, reload, take a picture, and put the file back. The
"i" is over any A.M.A.N. Liaison, and beside "Target" when one is targeted. Last: the records (`tools/asset_registry.py`, `ASSETS.md`).

## Adding one

For a painted ball: a function in `blender_icons.py` that takes the sphere's points and returns where each goes and its colour, an entry in
its settings, and a line in `render_icons.ps1`. Keep the lamp, the sky's direction, the radius and the edge. Make a flat picture too, for use
without the render. A thing that is a flat graphic in the game (dots, star, moon, petal, snowflake, leaf, flags, crests) is not made a ball.

## What did not work

- **Lighting painted by code over modelled shapes:** the border and the marks did not belong to one surface. Either all in the scene or none.
- **Photographs as the glass's surroundings:** the ball reads as real, but full of somebody's room.
- **The three dots as a ball:** they belong to a flat set (the friend list's status icons) and are drawn flat.
- **An even bright line or dark band round the edge:** a button or a disc in a bezel, on glass above all.
- **One even grey over the glass, or a wide white one:** flat, or milky. The sheen has to fade from a spot, over a dark core.
- **A hard white oval as the highlight, or a crescent set in from the edge:** a sticker, and a bevel.
- **A glossy coat on red:** pink. Less coat, a pure red, a neutral sky.
- **Harder light for more drama on the "?":** it darkens the white's sides and scores lower.
- **Blender's default look:** grey. The colours want to be stronger and the light softer than seems right large.
- **Judging large:** decide at 32 to 65 pixels over a scene.
