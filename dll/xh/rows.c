/* the big font's lines, the Target window's row, the stars, the selection boxes (a piece of xh.c, included by it) */
static struct { unsigned frame; float y0, w, gx, nx; int code; float pnx; int pcode, atgame; } g_bt[8]; static unsigned g_bti;
/* (pnx, pcode: the letter before the last: a letter the game draws where the last was, the text cursor's next (the
 * cursor takes no room), goes from it. atgame: a digit of a number set where the game set it, see dpup) */
static int g_bt_last = -1;                       /* the line the last draw was part of, for the next draw only */
/* where the big font's letters were placed this frame (a ring): a letter drawn on a row out of its line's order, at
 * a place a letter of the row was drawn at, goes where that one went */
#define BIGPLACED 2048
static struct { unsigned frame; float y0, gx, nx; } g_bp[BIGPLACED]; static unsigned g_bpi;
static int big_placed(float y0, float gx, float *nx) {
    int best = -1; float bx = -1e9f;
    for (int i = 0; i < BIGPLACED; i++) {
        unsigned f = g_bp[i].frame;
        if (f != g_frame || fabsf(g_bp[i].y0 - y0) > 0.5f || fabsf(g_bp[i].gx - gx) > 0.01f) continue;
        if (g_bp[i].gx > bx) { bx = g_bp[i].gx; best = i; }   /* (at its place exactly: a line start elsewhere is its own) */
    }
    if (best < 0) return 0;
    *nx = g_bp[best].nx + (gx - g_bp[best].gx);
    return 1;
}

/* How much of a big-font row cut at its top by its window's clip is drawn (clip: how far, in screen px, the clip's top
 * is below the row's; h: the row's height): whole while only the empty texels above its capitals are cut, then
 * fading evenly as more of it goes, gone once two thirds are (only its tails would be left). Faded, not cut off at
 * once: the chat log's top line, scrolling away a pixel at a time, popped out and back (it flickered). */
static float big_fade(float clip, float h) {
    float f = 1 - (clip / h - 0.15f) / (0.67f - 0.15f);
    return f >= 1 ? 1 : f <= 0 ? 0 : f;
}

/* a big-font letter's tail below its window's clip (the bottom row): the viewport opened down while it is drawn,
 * put back after (g_tail_vp_set) */
static D3DVIEWPORT8 g_tail_vp; static int g_tail_vp_set;
static HRESULT dpup(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride);
/* The Target window grown a row upward for the distance row (a menu quad q, as the game draws it; returns what to draw
 * instead). The window is the one its title was in last frame: from its background (the first of its pieces, the
 * size of the window, 112 by 44), each piece drawn after it inside it is moved until one is drawn outside it.
 * Pieces from its top: the background and the wedges either side, the window's height, reach up a row (the
 * background's texels kept a pixel each: its texture is tiled); the rest from its top down to above the HP bar (the
 * borders, corners, the shading at the sides, the title, the name) go up a row, and the corners and the shading, which
 * meet the bottom's, have the row they leave filled with their own bottom row stretched (the window's sides). The
 * name's letters go up wherever they start (a long name's second line starts lower, a door's third lower still, where a
 * monster's HP bar is; its lowest top is noted for the next frame's distance row, under it). The windows stacked right above it in its column last frame (the spell's
 * MP cost and recast, 2 above its top, drawn before it or after it), and any stacked above those, go up a row whole. */
#define MAXCOL 8
static float g_col[MAXCOL][4]; static int g_ncol;        /* this frame's windows in its column (their backgrounds) */
static float g_above[MAXCOL][4]; static int g_nabove;    /* last frame's stacked above it */
static const void *target_grow(IDirect3DDevice8 *d, const vtx_t *q) {
    float x0 = q[0].x, y0 = q[0].y, x1 = q[1].x, y1 = q[2].y, w = x1 - x0, h = y1 - y0;
    if (w > 100 && w < 130 && h > 38 && h < 50) {
        if (g_twc_target) g_tw_ny = g_twc_ny;      /* (the window before it was the Target window: its name kept) */
        g_twc[0] = x0; g_twc[1] = y0; g_twc[2] = x1; g_twc[3] = y1; g_twc_frame = g_frame; g_twc_ny = 0; g_twc_target = 0;
    }
    const float *b = g_tw;
    static vtx_t c[4]; memcpy(c, q, sizeof c);
    /* the game's letters in this window (kept if its title is "Target"): their lowest top, from the window's top (a
     * name's third line, a door's, starts 30 below it, where a monster's HP bar is) */
    int name = g_tex0 && g_tex0 == g_font && g_twc_frame == g_frame && x0 > g_twc[0] && x1 < g_twc[2] && y0 > g_twc[1] && y0 < g_twc[1] + 33;
    if (name) g_twc_ny = fmaxf(g_twc_ny, y0 - g_twc[1]);
    int grows = g_tt_text[0] && g_tw_frame != ~0u && g_frame - g_tw_frame <= 1;
    if (!g_tw_live) {
        /* a window in its column (a background as wide as it, not its own): noted; one stacked above it last frame
         * goes up a row, each piece drawn from its background on inside it */
        int col = grows && fabsf(x0 - b[0]) < 0.6f && fabsf(x1 - b[2]) < 0.6f && h > 16 && fabsf(y0 - b[1]) > 0.6f;
        if (col && g_ncol < MAXCOL) { g_col[g_ncol][0] = x0; g_col[g_ncol][1] = y0; g_col[g_ncol][2] = x1; g_col[g_ncol][3] = y1; g_ncol++; }
        if (g_ta_live && (x0 < g_ta[0] - 14 || x1 > g_ta[2] + 14 || y0 < g_ta[1] - 20 || y1 > g_ta[3] + 4 || y0 > g_ta[3] + 1 || !(y0 == y0)))
            g_ta_live = 0;
        for (int i = 0; col && !g_ta_live && i < g_nabove; i++)
            if (fabsf(y0 - g_above[i][1]) < 0.6f && fabsf(y1 - g_above[i][3]) < 0.6f) { memcpy(g_ta, g_above[i], sizeof g_ta); g_ta_live = 1; }
        if (g_ta_live) { for (int i = 0; i < 4; i++) c[i].y -= TROW_H; return c; }
        if (!grows || fabsf(x0 - b[0]) > 0.6f || fabsf(y0 - b[1]) > 0.6f || fabsf(x1 - b[2]) > 0.6f || fabsf(y1 - b[3]) > 0.6f) return q;
        g_tw_live = 1;
    } else if (x0 < b[0] - 14 || x1 > b[2] + 14 || y0 < b[1] - 20 || y1 > b[3] + 4 || y0 > b[3] + 1) {
        g_tw_live = 0;                            /* (an icon in the title row starts 10 above the top: a player's
                                                   * "?"; the window under it starts 2 below the bottom) */
        return target_grow(d, q);                 /* (perhaps the window above's background) */
    }
    int top = fabsf(y0 - b[1]) < 0.6f;
    if (top && fabsf(y1 - b[3]) < 0.6f) {        /* the background, the wedges */
        float dv = x0 > b[0] - 0.6f && x1 < b[2] + 0.6f ? (q[2].v - q[0].v) / h * TROW_H : 0;
        for (int i = 0; i < 2; i++) { c[i].y -= TROW_H; c[i].v -= dv; }
    } else if (y1 <= b[1] + 27 || name) {         /* (the HP bar starts 29 below the top; the name's cells end 25 below) */
        for (int i = 0; i < 4; i++) c[i].y -= TROW_H;
        if (top && h >= 16) {
            vtx_t f[4]; memcpy(f, q, sizeof f);
            float v = q[0].v + (q[2].v - q[0].v) * (h - 1.5f) / h;   /* (a pixel and a half up from its bottom) */
            for (int i = 0; i < 4; i++) { f[i].v = v; f[i].c = q[2 + (i & 1)].c; f[i].y = i < 2 ? y1 - TROW_H : y1; }
            ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, f, sizeof(vtx_t));
        }
    } else return q;
    return c;
}

/* xirange's shared block, Local\xirange_<pid> (its TECHNICAL.md, "The shared block"): read at each Present for the
 * next frame's distance row. A seqlock: seq odd while xirange writes; read, copy, read again: equal and even. Its frame
 * unchanged for half a second: xirange stopped. Drawn only with flags bit 0 ("Controlled by xihdui") and a target. */
typedef struct {
    uint32_t magic, version, seq, frame;
    uint32_t t_index; float t_dist; uint32_t t_argb; char t_text[24];
    uint32_t track_req, track_index; float track_dist; uint32_t track_argb; char track_text[24];
    uint32_t flags;
} xr_block_t;
static void trow_frame(void) {
    static HANDLE map; static const volatile xr_block_t *blk; static unsigned tries;
    static uint32_t last; static double changed;
    g_tw_live = 0; g_ta_live = 0; g_tt_text[0] = 0; g_xr_text[0] = 0; g_xr_live = 0;
    /* the windows stacked above the Target window this frame, each 2 above the one below, for the next */
    g_nabove = 0;
    for (float top = g_tw[1]; g_nabove < MAXCOL; ) {
        int k = -1;
        for (int i = 0; i < g_ncol && k < 0; i++) if (fabsf(g_col[i][3] + 2 - top) < 2.5f) k = i;
        if (k < 0) break;
        memcpy(g_above[g_nabove++], g_col[k], sizeof g_col[k]); top = g_col[k][1];
    }
    g_ncol = 0;
    if (g_twc_target) g_tw_ny = g_twc_ny;
    g_tw_ny_prev = g_tw_ny; g_tw_ny = 0; g_twc_target = 0; g_twc_ny = 0;
    if (!g_trow_on && !g_net_dist) return;
    if (!blk) {                                  /* (xirange not loaded yet: looked for again every second or so) */
        if (tries++ % 60) return;
        char name[48]; snprintf(name, sizeof name, "Local\\xirange_%lu", GetCurrentProcessId());
        map = OpenFileMappingA(FILE_MAP_READ, FALSE, name);
        if (!map) return;
        blk = MapViewOfFile(map, FILE_MAP_READ, 0, 0, sizeof(xr_block_t));
        if (!blk) { CloseHandle(map); map = NULL; return; }
    }
    if (blk->magic != 0x474E5258 || blk->version != 1) return;
    xr_block_t b; int ok = 0;
    for (int i = 0; i < 4 && !ok; i++) {
        uint32_t s = blk->seq;
        if (s & 1) continue;
        memcpy(&b, (const void *)blk, sizeof b);
        ok = blk->seq == s;
    }
    if (!ok) return;
    double t = now_ms();
    if (b.frame != last) { last = b.frame; changed = t; }
    if (t - changed > 500 || !(b.flags & 1)) return;
    g_xr_live = 1;
    if (!b.t_index) return;
    b.t_text[23] = 0;
    snprintf(g_xr_text, sizeof g_xr_text, "%s", b.t_text); g_xr_c = b.t_argb;
    if (g_trow_on && !(g_net_dist && g_net_window)) { snprintf(g_tt_text, sizeof g_tt_text, "%s", b.t_text); g_tt_c = b.t_argb; }   /* (the network window's overrides it) */
}

/* A Job Mastery star over a name: in the 3D pass, a screen-space quad of the game's 256x256 icon sheet (ROM/119/51
 * "keytop"), its star cell (texels 192,64 to 224,96). The game draws one big and up to two small. */
static int g_stars = 1;
static int star_quad(const vtx_t *q) {
    if (fabsf(fminf(q[0].u, q[1].u) - 0.75f) > 0.002f || fabsf(fmaxf(q[0].u, q[1].u) - 0.875f) > 0.002f ||
        fabsf(fminf(q[0].v, q[2].v) - 0.25f) > 0.002f || fabsf(fmaxf(q[0].v, q[2].v) - 0.375f) > 0.002f || !g_tex0) return 0;
    D3DSURFACE_DESC td;
    return IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE &&
           SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width == 256 && td.Height == 256;
}
/* A star in its picture's shape (its cell is square), as icon_width does an icon beside the name: without Ashita's Nameplate
 * plugin (Windower, VanaCore) the game stretches the stars to the screen too, 1.78 times as wide as tall at 16:9. The game
 * draws them straight after their name, at its depth, the three centred on its middle (2026-12-17: so in each of 45 captures),
 * and they narrow about it, the distances between them too. Left as they are: a star with no such name, and another
 * picture than the game's own (an icon pack's may be drawn narrow, for the stretch). */
static int star_shape(const vtx_t *q, vtx_t *o) {
    float w = q[1].x - q[0].x, h = q[2].y - q[0].y, mid = g_nm_mid, z = g_nm_z; unsigned f = g_nm_frame;
    if (g_nrun) { mid = (g_run[0].v[0].x + g_run[g_nrun - 1].v[1].x) * 0.5f; z = g_run[0].v[0].z; f = g_frame; }   /* (its name not drawn yet) */
    if (w <= 0 || h <= 0 || fabsf(w - h) < 0.5f || f != g_frame || fabsf(q[0].z - z) > 1e-5f) return 0;
    if (!replacement(g_tex0)) return 0;
    for (int i = 0; i < 4; i++) { o[i] = q[i]; o[i].x = mid + (q[i].x - mid) * h / w; }
    return 1;
}

static void lit_box(IDirect3DDevice8 *d);
/* the software keyboard's key icons on the text-input sheet (256 by 256; ui/keymarks.py draws the same cells): Backspace's
 * arrow, Enter's, Tab's (the other way round for its second), the list key's page and the lines in it */
static int key_icon(float u0, float v0, float u1, float v1) {
    static const float C[5][4] = { { 213, 247, 225, 253 }, { 226, 247, 239, 253 }, { 234, 221, 249, 228 }, { 206, 130, 216, 140 }, { 232, 88, 239, 96 } };
    for (int i = 0; i < 5; i++)
        if (fabsf(u0 * 256 - C[i][0]) < 0.6f && fabsf(v0 * 256 - C[i][1]) < 0.6f && fabsf(u1 * 256 - C[i][2]) < 0.6f && fabsf(v1 * 256 - C[i][3]) < 0.6f) return 1;
    return 0;
}
/* The list key's icon as bars on whole screen pixels: the page's four sides (its quad: 10 by 12 of the game's pixels), or the
 * three lines (theirs: 7 by 8, 4 right and 2 down of the page's corner, drawn before it). The game stretches the page's cell
 * taller, not the lines', and both land between pixels: as textures no two lines came out alike. Here every side and line is
 * as thick, the four gaps down the page are equal, and the page is as near its height as that allows, centred on its place.
 * Whole pixels of the screen, not of the canvas (k times the game's, then reduced to the screen): a canvas pixel a bar
 * covers in part is drawn that much opaque, as pieces of their own; a shadow's (soft: many copies) are whole.
 * The pieces (their number; 0: not this icon) are drawn from a solid texel, the page's left side (ui/keymarks.py). */
#define LIST_MAX 36                                    /* (four bars, each 3 by 3: its edges, its middle) */
static int edges(float a, float b, float at[4], float cov[3]) {   /* a to b, cut where its covered pixels change: the pieces */
    float ia = ceilf(a - 0.01f), ib = floorf(b + 0.01f); int n = 0;
    if (ia > ib) { at[0] = ib; at[1] = ia; cov[0] = b - a; return 1; }
    at[0] = ia;
    if (ia - a > 0.01f) { at[0] = ia - 1; at[1] = ia; cov[n++] = ia - a; }
    if (ib > ia) { at[n + 1] = ib; cov[n++] = 1; }
    if (b - ib > 0.01f) { at[n + 1] = ib + 1; cov[n++] = b - ib; }
    return n;
}
static int list_icon(const vtx_t *q, int soft, vtx_t out[LIST_MAX][4]) {
    float w = q[1].x - q[0].x, h = q[2].y - q[0].y, u = fminf(q[0].u, q[1].u) * 256, v = q[0].v * 256;
    float k = xh_canvas_k(), s = xh_canvas_screen();   /* (a pixel of the game's: on the canvas, on the screen) */
    int page = fabsf(u - 206) < 0.6f && fabsf(v - 130) < 0.6f, lines = fabsf(u - 232) < 0.6f && fabsf(v - 88) < 0.6f;
    if (!(page && fabsf(w - 10) < 0.1f && fabsf(h - 12) < 0.1f) && !(lines && fabsf(w - 7) < 0.1f && fabsf(h - 8) < 0.1f)) return 0;
    if (s <= 0) return 0;
    float x = (q[0].x - (lines ? 4 : 0) + 0.5f) * s, y = (q[0].y - (lines ? 2 : 0) + 0.5f) * s;   /* (the page's corner, on the screen) */
    int t = max_i(1, (int)lroundf(s)), gap = max_i(1, (int)lroundf((12 * s - 5 * t) / 4)), H = 5 * t + 4 * gap;
    int x0 = (int)lroundf(x), x1 = (int)lroundf(x + 10 * s), y0 = (int)lroundf(y + (12 * s - H) * 0.5f), y1 = y0 + H, n = 0, m = 0;
    int b[4][4];
#define BAR(a, c, d, e) (b[n][0] = (a), b[n][1] = (c), b[n][2] = (d), b[n][3] = (e), n++)
    if (page) { BAR(x0, y0, x1, y0 + t); BAR(x0, y1 - t, x1, y1); BAR(x0, y0 + t, x0 + t, y1 - t); BAR(x1 - t, y0 + t, x1, y1 - t); }
    else for (int i = 1; i <= 3; i++) BAR((int)lroundf(x + 4.6f * s), y0 + i * (t + gap), x1 - t, y0 + i * (t + gap) + t);
#undef BAR
    for (int i = 0; i < n; i++) {
        float ax[4], ay[4], cx[3], cy[3], r = k / s; int nx = 1, ny = 1;
        if (soft) { ax[0] = b[i][0] * r; ax[1] = b[i][2] * r; ay[0] = b[i][1] * r; ay[1] = b[i][3] * r; cx[0] = cy[0] = 1; }
        else { nx = edges(b[i][0] * r, b[i][2] * r, ax, cx); ny = edges(b[i][1] * r, b[i][3] * r, ay, cy); }
        for (int c = 0; c < nx; c++) for (int d = 0; d < ny; d++, m++) for (int j = 0; j < 4; j++) {
            vtx_t *o = &out[m][j]; *o = q[j]; o->u = 206.5f / 256; o->v = 135.0f / 256;
            o->x = ax[c + (j & 1)] / k - 0.5f; o->y = ay[d + (j >> 1)] / k - 0.5f;
            o->c = (o->c & 0xffffff) | ((DWORD)((o->c >> 24) * cx[c] * cy[d] + 0.5f) << 24);
        }
    }
    return m;
}
static HRESULT __stdcall hk_DPUP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride) {
    if (!g_active || g_soft || g_gone) return ORIG(DPUP_t, V_DPUP)(self, pt, count, data, stride);
    HRESULT hr = dpup(self, pt, count, data, stride);
    if (g_lit_due) lit_box(self);
    if (g_tail_vp_set) { g_tail_vp_set = 0; g_own++; IDirect3DDevice8_SetViewport(self, &g_tail_vp); g_own--; }
    return hr;
}
static const vtx_t *list_bars(const vtx_t *q) {
    /* A list's bars (the gauge sheet's top rows, 16 tall), in the list window the item boxes are in (its right edge 179 right of
     * a box's left; its scroll bar, when there is one, 173):
     * - the selected row's (174 wide, red): the game's starts left of the item's box, over its icon, and stops where a scroll bar
     *   would be whether there is one or not: from the box's right to the window's right, or the scroll bar. (A list without
     *   boxes, the magic's: its left end the game's.) The box is lit under its icon instead: lit_box
     * - "Storage Options"' (166 wide, grey): the game's is a pixel below its box and 3 past the window's right, over a scroll bar */
    static vtx_t moved[4];
    static spot_t sb[8]; static unsigned nsb;            /* the scroll bars */
    if (!g_tex0 || !g_hdart) return q;
    float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
    float u0 = q[0].u * 64, u1 = q[1].u * 64, v0 = q[0].v * 64, v1 = q[2].v * 64;
    if (fabsf(w - 8) < 0.01f && h > 60 && fabsf(u0 - 56) < 0.05f && fabsf(u1 - 64) < 0.05f) {
        sb[nsb++ & 7] = (spot_t){ q[0].x, q[0].y, g_frame };
        return q;
    }
    int sel = fabsf(w - 174) < 0.1f && (q[0].c & 0xffffff) == 0x804141, bar = fabsf(w - 166) < 0.1f && (q[0].c & 0xffffff) == 0x808080;
    if ((!sel && !bar) || fabsf(h - 16) > 0.1f || fabsf(u0) > 0.05f || fabsf(u1 - 64) > 0.05f || fabsf(v0) > 0.05f || fabsf(v1 - 8) > 0.05f) return q;
    D3DSURFACE_DESC td;
    if (IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) ||
        td.Width != 64 || td.Height != 64) return q;
    float bx = sel ? q[0].x + 1 : q[0].x - 16, by = sel ? q[0].y : q[0].y - 1, x0 = q[0].x, x1 = bx + 179;
    int box = 0;
    for (int b = 0; b < NIBOX && !box; b++) box = g_ibox[b].frame == g_frame && fabsf(g_ibox[b].x - bx) < 0.1f && fabsf(g_ibox[b].y - by) < 0.1f;
    if (bar && !box) return q;
    if (box) x0 = bx + 16;
    if (box && sel) { g_lit_frame = g_frame; g_lit_x = bx; g_lit_y = by; g_lit_c = q[0].c; g_lit_repl = g_bound_repl; }   /* (the box itself lit: lit_box) */
    for (int i = 0; i < 8; i++) if (sb[i].frame && recent(sb[i].frame) && fabsf(sb[i].x - (bx + 173)) < 0.6f && sb[i].y < q[2].y) x1 = bx + 173;
    memcpy(moved, q, sizeof moved);
    moved[0].x = moved[2].x = x0; moved[1].x = moved[3].x = x1;
    if (bar) for (int i = 0; i < 4; i++) moved[i].y -= 1;
    return moved;
}
/* the selected row's light on its item's box, drawn right after the box and so under the icon and the count (the game's is over
 * all three): the box is the one of last frame's selection, a selection that moves lights its new box a frame later */
static void lit_box(IDirect3DDevice8 *d) {
    g_lit_due = 0;
    if (g_lit_repl < 0 || g_lit_repl >= g_nrepl || g_repl[g_lit_repl].bars != 1) return;
    IDirect3DBaseTexture8 *t = (IDirect3DBaseTexture8 *)(g_repl[g_lit_repl].extra ? g_repl[g_lit_repl].extra : g_repl[g_lit_repl].hd);
    vtx_t v[4]; memset(v, 0, sizeof v);
    for (int i = 0; i < 4; i++) {
        int r = i & 1, b = i >> 1;
        v[i].x = g_lit_x + 16 * r; v[i].y = g_lit_y + 16 * b; v[i].z = g_lit_z; v[i].rhw = 1; v[i].c = g_lit_c;
        v[i].u = r ? 16 / 174.0f : 0; v[i].v = b ? 8 / 64.0f : 0;
    }
    DWORD mn = tss(d, D3DTSS_MINFILTER), mg = tss(d, D3DTSS_MAGFILTER);
    blend_t was = blend_set(d, D3DBLEND_ONE);
    g_own++;
    IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MINFILTER, D3DTEXF_LINEAR); IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MAGFILTER, D3DTEXF_LINEAR);
    ORIG(SetTex_t, V_SETTEX)(d, 0, t);
    ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, v, sizeof(vtx_t));
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MINFILTER, mn); IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MAGFILTER, mg);
    g_own--;
    blend_put(d, was);
}
/* A selection box round a 32-unit tile (the equipment menu's chosen slot): four 17x17 quarters of the gauge sheet's
 * corner (texels 1,32 to 18,49, mirrored), a 34-unit box the game puts flush with the tile's top left, two units over
 * at its right and bottom. Moved up and left by one: one unit over on every side, centred on the tile. */
static const vtx_t *sel_box(const vtx_t *q) {
    static vtx_t moved[4];
    float w = fabsf(q[1].x - q[0].x), h = fabsf(q[2].y - q[0].y);
    /* (round an item's box in a list, 16 by 16: four 9x9 quarters, the game's 2 right of it: round it, 1 out on each side) */
    if (g_tex0 && fabsf(w - 9) < 0.01f && fabsf(h - 9) < 0.01f && g_hdart) {
        float a0 = fminf(q[0].u, q[1].u) * 64, a1 = fmaxf(q[0].u, q[1].u) * 64, b0 = fminf(q[0].v, q[2].v) * 64, b1 = fmaxf(q[0].v, q[2].v) * 64;
        if (fabsf(a0 - 2) > 0.05f || fabsf(a1 - 11) > 0.05f || fabsf(b0 - 33) > 0.05f || fabsf(b1 - 42) > 0.05f) return q;
        for (int b = 0; b < NIBOX; b++) {
            const spot_t *B = &g_ibox[b];
            float x = fminf(q[0].x, q[1].x) - B->x, y = fminf(q[0].y, q[2].y) - B->y;
            if (B->frame != g_frame || (fabsf(x - 1) > 0.1f && fabsf(x - 10) > 0.1f) || (fabsf(y + 1) > 0.1f && fabsf(y - 8) > 0.1f)) continue;
            memcpy(moved, q, sizeof moved);
            for (int i = 0; i < 4; i++) moved[i].x -= 2;
            return moved;
        }
        return q;
    }
    if (fabsf(w - 17) > 0.01f || fabsf(h - 17) > 0.01f || !g_tex0) return q;
    float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64, v0 = fminf(q[0].v, q[2].v) * 64, v1 = fmaxf(q[0].v, q[2].v) * 64;
    if (fabsf(u0 - 1) > 0.05f || fabsf(u1 - 18) > 0.05f || fabsf(v0 - 32) > 0.05f || fabsf(v1 - 49) > 0.05f) return q;
    D3DSURFACE_DESC td;
    if (IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) ||
        td.Width != 64 || td.Height != 64) return q;
    memcpy(moved, q, sizeof moved);
    float by = -1;
    /* (round a square button, OK, Cancel...: the game's a pixel up and left of round its face, which it draws a pixel down and right) */
    for (unsigned b = 0; b < 16 && by < 0; b++) {
        const spot_t *B = &g_sqb[b]; float x = fminf(q[0].x, q[1].x) - B->x, y = fminf(q[0].y, q[2].y) - B->y;
        if (B->frame == g_frame && (fabsf(x + 2) < 0.1f || fabsf(x - 15) < 0.1f) && (fabsf(y + 2) < 0.1f || fabsf(y - 15) < 0.1f)) by = 1;
    }
    for (int i = 0; i < 4; i++) { moved[i].x += by; moved[i].y += by; }
    return moved;
}

/* "Downloading data…"'s marks: four each side of the words (the title sheet's texels 73-113, rows 1-16; the right
 * side's drawn mirrored), the widest nearest the words. The game dims one mark on both sides at once, the outermost
 * first, for four of its frames each, then none for four (a twenty-frame cycle), counting the frames it draws: at its
 * own 30 a second (frame-rate divisor 2) a 0.67 s cycle, and faster wherever it draws more (TrueFPS, Windower's
 * divisor 1). Dimmed here by the clock instead, at the game's own 30 steps a second, both sides from one step a frame
 * (the left side had been left to the game's count: the two sides ran apart). */
#define DL_STEPS 30                         /* the steps a second: the game's own frames a second */
static int g_paced = 1;                     /* 0: the game's own dimming, as captured (replays: the same picture each run) */
EXPORT void xh_paced(int on) { g_paced = on ? 1 : 0; }
/* the mark dimmed now (0 the outermost, 3 the widest; 4: none), the same for every draw of a frame */
static int dl_dimmed(void) {
    static unsigned frame = ~0u; static int dim;
    if (frame != g_frame) { frame = g_frame; dim = (int)((int64_t)(now_ms() * DL_STEPS / 1000) % 20) / 4; }
    return dim;
}
static const vtx_t *dl_marks(const vtx_t *q) {
    static vtx_t paced[4];
    if (!g_paced) return q;
    float u0 = fminf(q[0].u, q[1].u) * 256, u1 = fmaxf(q[0].u, q[1].u) * 256, v0 = fminf(q[0].v, q[2].v) * 256, v1 = fmaxf(q[0].v, q[2].v) * 256;
    if (fabsf(v0 - 1) > 0.05f || fabsf(v1 - 16) > 0.05f || u0 < 72.5f || u1 > 113.5f || !g_tex0) return q;
    static const float starts[4] = { 73, 79, 87, 98 };         /* (the marks by their cells: the outermost first) */
    int mark = -1;
    for (int i = 0; i < 4; i++) if (fabsf(u0 - starts[i]) < 0.05f) mark = i;
    if (mark < 0) return q;
    D3DSURFACE_DESC td;
    if (IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) ||
        td.Width != 256 || td.Height != 256) return q;
    DWORD rgb = dl_dimmed() == mark ? 0x616161 : 0x808080;
    memcpy(paced, q, sizeof paced);
    for (int i = 0; i < 4; i++) paced[i].c = (paced[i].c & 0xff000000) | rgb;
    return paced;
}
