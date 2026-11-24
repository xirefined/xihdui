# Making an early-2000s CG icon from a tiny one

How the new adventurer's question mark was redrawn (`ui/question_mark.py`, 2026-11-24). The same steps suit the game's other small
rendered icons. What the project author asked for on the way is kept, as it decides more than the numbers do.

1. **Find the real shape first; don't trace pixels.** A curve fitted to 32x32 pixels wobbles, however well it scores. Fit known
   shapes instead: every installed font's glyph was placed on the icon (width, height, place, shear, outline width) and scored on
   the game's silhouette and its white together. Times New Roman won by far, and its own curves are used. For a thing that is not a
   letter: circles, even-width outlines and straight edges, as few numbers as possible.
2. **Fit only the numbers of the design** (size, place, outline width, the dot's radius), under its rules: the dot round, its ring as
   wide as the outline, a clear gap where parts meet. Leave the game's shape where a rule makes it better designed (its dot is an oval).
3. **Read the colours from the pixels**, smoothed: means by area and direction, as gradients. Its compression blocks, dither (119 and
   136 of 255 for one opacity) and antialiased rims are not the design. That flat picture is worth keeping: it is the fallback.
4. **Give it form from its own outline**: distance to the curve for edges and bands; for a rounded body, the height whose curvature
   is the same everywhere inside (`puffed`: a Poisson equation, its root), which gives tubes and balls without any modelling.
5. **Light it simply**, as such renders were: one lamp from the upper left, dark, middle and bright as a ramp of the hue itself, a
   third of the flat picture's gradient mixed in (the light falls off along the icon as the game's does), one soft highlight, a thin
   dark edge, a soft shadow where one part is in front of another.
6. **Fit the light to the game's** (its direction, heights, ramp) with limits that keep it looking round: the best score alone goes flat.
7. **Judge it large and at its real sizes, beside the game's** (44 to 128 pixels), then score it (`tools/assetcheck.py`).

Tried and turned down: tracing; Affinity's bevels (pink highlights, a plastic look); the day balls' picture as the reflection (too dark
and busy on a letter); bevelled 3D text (its white goes grey); blurring the white's edge to look like a shine (fuzzy); highlights that
leave the hue (the game's red is pure).
