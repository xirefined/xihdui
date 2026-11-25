# Redrawing small rendered icons

The "?", the "i" and the "!" orbs are now rendered in Blender: see [BLENDER_ICONS.md](BLENDER_ICONS.md). What follows finds the shape
and the colours, and is how the pictures drawn by code are made.

The method used for the new adventurer's question mark (`ui/question_mark.py`). It suits the game's other small icons that were made
from early-2000s 3D renders.

1. **Find the shape first; don't trace pixels.** A curve fitted to 32x32 pixels wobbles even when it scores well. Fit known shapes
   instead: place every candidate font's glyph on the icon (width, height, position, shear, outline width) and score it on the game's
   silhouette and its white together. For the question mark the result is Times New Roman, and its own curves are used. For shapes
   that are not letters: circles, even-width outlines and straight edges, with as few numbers as possible.
2. **Fit only the design's numbers** (size, position, outline width, dot radius), under its rules: the dot round, its ring as wide as
   the outline, a clear gap where parts meet. Where the game's pixels break a rule (its dot is an oval), the rule wins.
3. **Read the colours from the pixels**, smoothed: means by area and direction, as gradients. Compression blocks, dither (119 and 136
   of 255 for one opacity) and antialiased rims are not part of the design. This flat picture is kept as the fallback.
4. **Derive the form from the outline**: distance to the curve for edges and bands; for a rounded body, the height whose curvature is
   the same everywhere inside (`puffed`: the root of a Poisson equation's solution), which gives tubes and balls without modelling.
5. **Light it simply**: one lamp from the upper left; dark, middle and bright as a ramp of the hue; a third of the flat picture's
   gradient mixed in; one soft highlight; a thin dark edge; a soft shadow where one part is in front of another.
6. **Fit the light to the game's** (direction, heights, ramp), limited so it still looks round: the best score alone goes flat.
7. **Compare it large and at its real sizes, beside the game's** (44 to 128 pixels), then score it (`tools/assetcheck.py`).

Methods that gave poor results: tracing; a paint program's bevels (pink highlights, a plastic look); the day balls' picture as a
reflection (too dark and busy on a letter); bevelled 3D text (its white goes grey); blurring the white's edge to suggest a shine
(fuzzy); highlights that leave the hue (the game's red is pure).
