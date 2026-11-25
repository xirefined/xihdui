/* Where things are on the menu canvas, whatever its size (the UI scale; a window's shape): the one place that knows.
 *
 * The game lays its menus out from the canvas's edges, in canvas pixels, the same at every size: a window is so far from the
 * edge it is anchored to, and as large. So a place here is a distance from an edge, never a share of the canvas and never a
 * number from one canvas (they were both, and right on the 1010x568 one they were measured on: the bottom line was not
 * known on very small and very large ones, the Change View hint was off small ones). Pure: no state, no device (test.c tests it).
 *
 * Every distance was measured on the game's own windows at 1010x568; test.c checks they give the places they did there. */
#ifndef LAYOUT_H
#define LAYOUT_H

typedef struct { float w, h; } canvas_t;        /* the canvas (0, 0: not known yet) */

/* the network window, top right: 128 wide against the right edge, its rows 16 to 46 (a little room round them) */
static inline int at_network(canvas_t c, float x, float y) { return c.w > 0 && x > c.w - 132.0f && y < 56; }
/* (its background, the first of its pieces: where its top can be) */
static inline int at_network_top(canvas_t c, float y) { return c.h > 0 && y < 28.4f; }

/* the bar along the bottom of the title screens (and the character list and creator): a letter of its line, from its top y0
 * to its bottom y1 */
#define BAR_PAD 24.0f                           /* in from the bar's ends, either side: where its line starts and ends */
static inline int below_bar_top(canvas_t c, float y0) { return c.h > 0 && y0 >= c.h - 85.2f; }
static inline int at_bar(canvas_t c, float y0, float y1) { return below_bar_top(c, y0) && y1 <= c.h - 28.4f; }
static inline float bar_room(canvas_t c) { return c.w - 2 * BAR_PAD; }

/* the character creator's Change View hint, under that bar: its words' right end, and the baseline (its ink, the key's and
 * the words', centred between the bar's bottom with its glow and the canvas's) */
static inline float view_right(canvas_t c) { return c.w - 50.0f; }
static inline float view_baseline(canvas_t c) { return c.h - 17.5f; }

/* a viewport's far edge kept on the canvas (not known: as it is) */
static inline unsigned far_edge(float size, unsigned at, unsigned len) {
    return size > 0 && at + len > (unsigned)size ? (unsigned)size - at : len;
}
/* the title screen, laid out for 4:3 and stretched across the screen: how much (1 on a 4:3 screen) */
static inline float title_stretch(float aspect) { return aspect > 0 ? aspect * 3 / 4 : 1; }
#endif
