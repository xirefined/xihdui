/* which letter a quad is; kerning; the buttons and tabs text is placed by (a piece of xh.c, included by it) */
/* The big font's letters as the HD sheet draws them (xh_bigfont.bin, fonts\bigfont_hd.py), for its own spacing:
 * each cell's pen origin (texels from the cell's left; NAN: not the font's letter) and advance, and its kerning
 * pairs (sorted by cell, then next cell). */
#define BIGCELLS 8192
static float *g_bfo, *g_bfa;                /* origins, advances (NULL: not loaded) */
static float *g_bfl;                        /* lifts: how far each cell's letter is drawn above its place (texels), so a
                                             * tail fits in its cell; its quad is drawn that much lower (NULL: none) */
/* how far a big-font cell (code: its cell + 32) is drawn lower, in the quad's units (h: its height, 32 texels) */
static int g_big_hd;                        /* the big-font letter being drawn is drawn from its HD sheet */
static float big_lift(int code, float h) { int c = code - 32; return g_hdart && g_big_hd && g_bfl && c >= 0 && c < BIGCELLS ? g_bfl[c] * h / 32 : 0; }
typedef struct { uint16_t a, b; float k; } bkern_t;
static bkern_t *g_bfk; static uint32_t g_nbfk;
static int big_font(void) { return g_hdart && g_big_hd && g_bfo && !g_sqex[STYLE_BIG]; }
static float big_tracking(void) { return g_tracking[STYLE_BIG]; }
/* the font's metrics for a cell (code: its cell + 32) */
static int big_known(int code) { int c = code - 32; return g_bfo && c >= 0 && c < BIGCELLS && !isnan(g_bfo[c]); }
static float big_kern(int a, int b) {
    uint32_t lo = 0, hi = g_nbfk, key = (uint32_t)a << 16 | (uint32_t)b;
    while (lo < hi) {
        uint32_t m = (lo + hi) / 2, k = (uint32_t)g_bfk[m].a << 16 | g_bfk[m].b;
        if (k == key) return g_bfk[m].k;
        if (k < key) lo = m + 1; else hi = m;
    }
    return 0;
}
/* from a big-font letter's quad (code: its cell + 32, as help_code) to the next one's, w the quad's width (32
 * texels): the game's advance, or the font's (from the first's pen to the next's, kerning and the extra space
 * included); the game's where either is not the font's letter */
static float big_step(int code, int next, float w) {
    int a = code - 32, b = next - 32;
    if (!big_font() || a < 0 || b < 0 || a >= BIGCELLS || b >= BIGCELLS || isnan(g_bfo[a]) || isnan(g_bfo[b])) return help_adv(code, w);
    /* (a space takes no spacing of its own: with it, each step of chat spacing widened a word gap twice as much as the
     * letters', the letter before it having its own; its width CHAT_SPACE of the font's) */
    if (a == 0) return (g_bfo[a] + g_bfa[a] * CHAT_SPACE + big_kern(a, b) - g_bfo[b]) * w / 32;
    return (g_bfo[a] + g_bfa[a] + big_kern(a, b) + g_tracking[STYLE_BIG] - g_bfo[b]) * w / 32;
}
static double g_stats_runs, g_stats_glyphs;

typedef struct { int g; IDirect3DBaseTexture8 *tex; DWORD aref; float bl; vtx_t v[4]; } elem_t;
/* The scene's last name, for its stars: the middle the game centred it on, its depth, the frame (flush_impl) */
static float g_nm_mid, g_nm_z; static unsigned g_nm_frame = ~0u;
/* g: glyph index, or -1 for anything else: from the sheet (tex NULL), or an icon with its own texture (held a ref);
 * bl: the glyph's baseline on screen (NAN for spaces and anything without one) */
static elem_t g_run[MAXRUN];
/* the menu buttons (pills) drawn this frame and the last, from their shadows (each piece's nearly black copy, 2 pixels
 * down and right of it): left, top, right, bottom of each pill, its pieces joined; so a label never runs past the end
 * of its button ("MasterLevels" in the font's spacing did) */
#define NPILL 64
static float g_pill[2][NPILL][4]; static int g_npill[2]; static unsigned g_pill_frame[2] = { ~0u, ~0u };
static void note_pill(float x0, float y0, float x1, float y1) {
    int k = g_frame & 1;
    if (g_pill_frame[k] != g_frame) { g_pill_frame[k] = g_frame; g_npill[k] = 0; }
    for (int i = 0; i < g_npill[k]; i++) {
        float *p = g_pill[k][i];
        if (fabsf(p[1] - y0) < 1 && fabsf(p[3] - y1) < 1 && x0 <= p[2] + 1 && x1 >= p[0] - 1) {
            p[0] = fminf(p[0], x0); p[2] = fmaxf(p[2], x1); return;
        }
    }
    if (g_npill[k] < NPILL) { float *p = g_pill[k][g_npill[k]++]; p[0] = x0; p[1] = y0; p[2] = x1; p[3] = y1; }
}
/* the right end of the pill a label at (x, its baseline bl) sits in, for its letters (inside the pill's rounded end),
 * or 0: none */
static float pill_right(float x, float bl) {
    for (int f = 0; f < 2; f++) {
        int k = (g_frame - f) & 1;
        if (g_pill_frame[k] != g_frame - f) continue;
        for (int i = 0; i < g_npill[k]; i++) {
            const float *p = g_pill[k][i];
            if (x >= p[0] - 1 && x <= p[2] && bl >= p[1] && bl <= p[3] + 2) return p[2] - 0.3f * (p[3] - p[1]);
        }
    }
    return 0;
}
/* the chat window's tabs drawn this frame and the last (the body piece of each): left, top, bottom. Their words are the
 * window titles' letters; a word on a tab takes the labels' spacing, from where the game starts it (a title keeps the
 * game's width). The last such words (a tab's number, drawn as a picture, moves with its word's end): */
#define NTAB 32
static float g_tab[2][NTAB][3]; static int g_ntab[2]; static unsigned g_tab_frame[2] = { ~0u, ~0u };
static struct { unsigned frame; float base, game_r, our_r; } g_tabword[NTAB]; static unsigned g_ntabword;
static void note_tab(const vtx_t *q) {
    int k = g_frame & 1;
    if (g_tab_frame[k] != g_frame) { g_tab_frame[k] = g_frame; g_ntab[k] = 0; }
    if (g_ntab[k] < NTAB) { float *p = g_tab[k][g_ntab[k]++]; p[0] = q[0].x; p[1] = q[0].y; p[2] = q[2].y; }
}
static int tab_near(float x, float bl, float reach) {   /* reach: how far from a tab's left, in its heights */
    for (int f = 0; f < 2; f++) {
        int k = (g_frame - f) & 1;
        if (g_tab_frame[k] != g_frame - f) continue;
        for (int i = 0; i < g_ntab[k]; i++) {
            const float *p = g_tab[k][i], h = p[2] - p[1];
            if (x >= p[0] - 1 && x <= p[0] + reach * h && bl >= p[1] && bl <= p[2] + 2) return 1;
        }
    }
    return 0;
}
static int tab_at(float x, float bl) { return tab_near(x, bl, 2); }
/* a menu run's letters are s (spaces aside) */
static int run_says(int n, const char *s) {
    for (int i = 0; i < n; i++, s++) if (!*s || g_run[i].g < 0 || g_gl[g_run[i].g].cp != (unsigned char)*s) return 0;
    return !*s;
}
static unsigned g_gil_frame = ~0u; static float g_gil_x, g_gil_y;   /* "Current Gil", where the game last drew it */
static float g_icon[32][4]; static unsigned g_nicon;   /* square pictures of 28 to 40 (a menu's icons): middle, bottom, width, the frame */
typedef struct { float x, y; unsigned frame; } spot_t;
static spot_t g_sqb[16]; static unsigned g_nsqb;      /* the square buttons (OK, Cancel, Take...): and the frame */
static float g_sqf = 1, g_sqf_now = 1; static unsigned g_sqf_frame = ~0u;   /* how much their labels are shrunk to fit: last frame's, this one's */
static int g_sq_run;                             /* the run being laid out is one of those labels */
static float g_slotf = 1, g_slotf_now = 1; static unsigned g_slotf_frame = ~0u;   /* the labels' one size: last frame's, this one's */
typedef struct { unsigned frame; float game_r, base, dx, f; } slotnum_t;
static slotnum_t g_slotnum[8]; static unsigned g_nslotnum;   /* where a label's number goes: moved as its word was */
static int g_game_ver;                           /* the game's version, off the title screen (30261102): 0 not seen */
static int g_banners = 1;                        /* the banners xihdui adds there (xh_banners) */
#define USE_BLUE 0x407090
#define USE_BLUE_HD 0x365f7a                 /* 0.85 of it */
#define NIBOX 64
#define NSLOT 32
static spot_t g_slot[NSLOT]; static unsigned g_nslot;   /* the equipment screen's slot squares (32 by 32, a whole picture, faint): and the frame */
static spot_t g_ibox[NIBOX]; static unsigned g_nibox;   /* the items' boxes in lists: and the frame */
/* a list's selected row with an item's box: the box's left and top, the selection's colour and sheet, the frame */
static unsigned g_lit_frame = ~0u; static float g_lit_x, g_lit_y, g_lit_z; static DWORD g_lit_c; static int g_lit_repl = -1, g_lit_due;
/* "Storage Options" and the triangle after it (drawn before it): where the game ends the words, and how far the triangle moves,
 * as last laid out */
static unsigned g_so_frame = ~0u; static float g_so_x, g_so_bl, g_so_dx;
static int g_run_dir;   /* menus: 1 drawn left to right, -1 right to left (numbers), 0 not known */
static int g_run_sort;                     /* menus: a letter came out of order; sort the run by position */
static vtx_t g_cand[4];                     /* the held quad and its texture (a ref) */
static IDirect3DBaseTexture8 *g_cand_tex;
static DWORD g_cand_aref;                   /* its alpha-test reference: the game sets another one for the font */


static int is_quad(const vtx_t *q) {
    return q[0].y == q[1].y && q[2].y == q[3].y && q[0].x == q[2].x && q[1].x == q[3].x && q[1].x > q[0].x && q[2].y > q[0].y;
}
static int min_i(int a, int b) { return a < b ? a : b; }
static int max_i(int a, int b) { return a > b ? a : b; }
/* the quad's texture rectangle on the sheet, in texels */
static void rect_of(const vtx_t *q, int r[4]) {
    r[0] = (int)lroundf(q[0].u * 256); r[1] = (int)lroundf(q[0].v * 256);
    r[2] = (int)lroundf((q[1].u - q[0].u) * 256); r[3] = (int)lroundf((q[2].v - q[0].v) * 256);
}
/* The game draws the same rectangles frame after frame: what each was found to be is remembered (direct-mapped by
 * rectangle and what was looked for; cleared when the glyph table is loaded) */
typedef struct { int16_t r[4], mode, gi; } gmemo_t;
#define GMEMO 2048
static gmemo_t g_gmemo[GMEMO];
static void gmemo_clear(void) { for (int i = 0; i < GMEMO; i++) g_gmemo[i].mode = -1; }
static gmemo_t *gmemo_slot(const int r[4], int mode) {
    uint32_t h = (uint32_t)r[0] * 73856093u ^ (uint32_t)r[1] * 19349663u ^ (uint32_t)r[2] * 83492791u ^ (uint32_t)r[3] * 2654435761u ^ (uint32_t)mode * 40503u;
    return &g_gmemo[(h ^ (h >> 15)) & (GMEMO - 1)];
}
static int gmemo_hit(const gmemo_t *m, const int r[4], int mode) {
    return m->mode == mode && m->r[0] == r[0] && m->r[1] == r[1] && m->r[2] == r[2] && m->r[3] == r[3];
}
static void gmemo_put(gmemo_t *m, const int r[4], int mode, int gi) {
    for (int i = 0; i < 4; i++) m->r[i] = (int16_t)r[i];
    m->mode = (int16_t)mode; m->gi = (int16_t)gi;
}
/* small: also look for small-font glyphs (menus only) */
static int find_glyph_impl(const int r[4], int small);
static int find_glyph(const vtx_t *q, int small) {
    g_t_lookup++;
    int r[4]; rect_of(q, r);
    int mode = small ? 1 + g_natural : 0;
    gmemo_t *m = gmemo_slot(r, mode);
    if (!gmemo_hit(m, r, mode)) gmemo_put(m, r, mode, find_glyph_impl(r, small));
    return m->gi;
}
static int find_glyph_impl(const int r[4], int small) {
    for (int i = 0; i < g_ngl; i++)                 /* in menus, the period and comma are the small font's */
        if (!g_gl[i].res && !(small && g_gl[i].kind == K_PUNCT) &&
            g_gl[i].cx == r[0] && g_gl[i].cy == r[1] && g_gl[i].cw == r[2] && g_gl[i].ch == r[3]) return i;
    /* a damage digit, the game's rectangle a row taller, shorter, higher or lower than its ink (the 1, 3, 4, 6, 8 and 9: they were
     * not known, so drawn from the sheet, without the size and spacing set, beside digits that were) */
    if (!small) for (int i = 0; i < g_ngl; i++)
        if (!g_gl[i].res && g_gl[i].set == 1 && g_gl[i].kind == K_CELL && abs(g_gl[i].cx - r[0]) <= 1 && abs(g_gl[i].cy - r[1]) <= 1 &&
            abs(g_gl[i].cw - r[2]) <= 1 && abs(g_gl[i].ch - r[3]) <= 1) return i;
    if (!small || r[2] <= 0 || r[3] <= 0) return -1;
    int want = SET_SMALL + g_natural, best = -1, besta = 0;
    for (int i = 0; i < g_ngl; i++) {
        const glyph_t *g = &g_gl[i];
        if (g->kind != K_SMALL || g->set != want) continue;
        int fx = g->cx + 1, fy = g->cy + 1, fw = g->cw - 2, fh = g->ch - 2;   /* the fill: the ink box less its outline */
        /* (and the rectangle about the glyph's width: a letter the game cuts short at a window's edge, a part of its
         * cell, must not be taken for another letter that happens to lie inside it; its height may be the line's,
         * as the comma's is in "3,215"). Of those inside, the largest: an l's rectangle also holds the I beside it
         * on the sheet ("SeIect"), an I's never the taller l. */
        if (r[0] <= fx && r[1] <= fy && fx + fw <= r[0] + r[2] && fy + fh <= r[1] + r[3] && r[2] <= g->cw + 4 && r[3] <= 16 && fw * fh > besta) {
            best = i; besta = fw * fh;
        }
    }
    return best;
}
/* A letter of a title sheet (glyph set set): the game's rectangle covers most of the letter's fill (it often
 * leaves the outline out, and varies from window to window); the one it covers best. */
static int find_title_impl(const int r[4], int set);
static int find_title(const vtx_t *q, int set) {
    g_t_lookup++;
    int r[4]; rect_of(q, r);
    int mode = 8 + set;
    gmemo_t *m = gmemo_slot(r, mode);
    if (!gmemo_hit(m, r, mode)) gmemo_put(m, r, mode, find_title_impl(r, set));
    return m->gi;
}
static int find_title_impl(const int r[4], int set) {
    int best = -1, bestc = 0;
    for (int i = 0; i < g_ngl; i++) {
        const glyph_t *g = &g_gl[i];
        if (g->kind != K_SMALL || g->set != set) continue;
        int fx = g->cx + 1, fy = g->cy + 1, fw = g->cw - 2, fh = g->ch - 2;
        int ox = min_i(r[0] + r[2], fx + fw) - max_i(r[0], fx), oy = min_i(r[1] + r[3], fy + fh) - max_i(r[1], fy);
        if (ox >= fw - 2 && oy >= fh - 2 && ox > 0 && oy > 0 && ox * oy > bestc) { bestc = ox * oy; best = i; }
    }
    return best;
}
/* where a glyph's baseline is on screen, from its quad (cells and small-font glyphs; NAN for anything else) */
static float baseline_of(int gi, const vtx_t *q) {
    if (gi < 0 || (g_gl[gi].kind != K_CELL && g_gl[gi].kind != K_SMALL)) return NAN;
    int r[4]; rect_of(q, r);
    return q[0].y + (g_gl[gi].cy - r[1] + g_gl[gi].base) * (q[2].y - q[0].y) / r[3];
}
/* names and menu text one family, damage numbers another: a run never mixes them */
static int family(int gi) { return g_gl[gi].set == 1; }
/* Does this glyph quad continue the menu text collected so far? The game draws menu text with cells overlapping a
 * pixel, leaves a few pixels for a space it does not draw, and draws numbers from the right. Returns 1 (to the
 * right of the last glyph), -1 (to its left: drawn right to left), 0 (not the same text). */
/* The macro palette's buttons (and the macro book's): each a tile, the bars sheet's 32x32 cell at its lower right
 * drawn stretched, its name and "Alt 1" inside it. Noted as the game draws them (this frame's, else the last's), so
 * a name's letters are one run per button (the gap between two buttons' names is about a space: they read as one
 * line, and laid out as one their letters drift across buttons) and fit inside their own tile. */
#define MTILES 128
static float g_mtile[MTILES][4]; static unsigned g_mtile_frame[MTILES]; static int g_nmtile;
static void note_mtile(const vtx_t *q) {
    float *t = g_mtile[g_nmtile % MTILES];
    t[0] = fminf(q[0].x, q[1].x); t[1] = fminf(q[0].y, q[2].y); t[2] = fmaxf(q[0].x, q[1].x); t[3] = fmaxf(q[0].y, q[2].y);
    g_mtile_frame[g_nmtile % MTILES] = g_frame; g_nmtile++;
}
/* the tile a point is in, or -1 */
static int mtile_at(float x, float y) {
    for (int i = 0; i < MTILES && i < g_nmtile; i++)
        if (g_mtile_frame[i] + 1 >= g_frame && x >= g_mtile[i][0] && x < g_mtile[i][2] && y >= g_mtile[i][1] && y < g_mtile[i][3]) return i;
    return -1;
}
static int same_mtile(const vtx_t *a, const vtx_t *b) {
    int ta = mtile_at(a[0].x + 0.5f, (a[0].y + a[2].y) * 0.5f), tb = mtile_at(b[0].x + 0.5f, (b[0].y + b[2].y) * 0.5f);
    return ta < 0 || tb < 0 || ta == tb;
}

/* A number being set a digit at a time (the auction's price): the digit under the cursor is orange, the rest white. One
 * number all the same: as pieces, one for each colour, its digits moved as the cursor did. */
static int num_glyph(int gi) {
    if (gi < 0) return 0;
    int cp = g_gl[gi].cp;
    return g_gl[gi].kind == K_SPACE || (g_gl[gi].kind == K_CELL && g_gl[gi].set == 0 && cp >= '0' && cp <= '9') || cp == ',';   /* (the comma is the small font's) */
}
static int num_cursor(DWORD a, int ga, DWORD b, int gb) {
    DWORD ca = a & 0xffffff, cb = b & 0xffffff;
    return g_canvas_pass && (a >> 24) == (b >> 24) && ((ca == 0xa06040 && cb == 0x808080) || (ca == 0x808080 && cb == 0xa06040)) && num_glyph(ga) && num_glyph(gb);
}

static int menu_next(const elem_t *last, const vtx_t *q, int gi, float bl) {
    if ((q[0].c != last->v[0].c && !num_cursor(q[0].c, gi, last->v[0].c, last->g)) || fabsf(q[0].z - last->v[0].z) > 1e-5f) return 0;
    if (gi >= 0 && g_gl[gi].set == SET_MACRO && !same_mtile(last->v, q)) return 0;   /* (another button's name) */
    if (gi < 0 || last->g < 0)                              /* something not in the tables: only exactly after */
        return g_run_dir >= 0 && fabsf(q[0].x - last->v[1].x) < 0.05f && fabsf(q[0].y - last->v[0].y) < 0.05f;
    if (family(gi) != family(last->g)) return 0;
    /* the same baseline, give or take the pixel the game's rectangles vary by (lines are a glyph height apart) */
    float h = fmaxf(q[2].y - q[0].y, last->v[2].y - last->v[0].y);
    /* (between two of the names' cells, which agree to half a pixel on a line, a smaller step is another field: the
     * auction house's date, 2 pixels lower, and the seller's name straight after it) */
    float tol = g_gl[gi].kind == K_CELL && g_gl[last->g].kind == K_CELL ? fminf(0.25f * h, 1.5f) : 0.25f * h;
    if (!isnan(bl) && !isnan(last->bl)) { if (fabsf(bl - last->bl) > tol) return 0; }
    else if (q[0].y > last->v[2].y || q[2].y < last->v[0].y) return 0;   /* a space: on the same line at least */
    /* long button labels are squeezed: letters overlap by up to a third of their height */
    float lo = -0.4f * h, hi = 0.45f * h;
    float fwd = q[0].x - last->v[1].x, rev = last->v[0].x - q[1].x;
    if (g_run_dir >= 0 && fwd >= lo && fwd <= hi) return 1;
    if (g_run_dir <= 0 && rev >= lo && rev <= hi) return -1;
    return 0;
}
static float kern(uint16_t a, uint16_t b) {
    for (int i = 0; i < g_nkp; i++) if (g_kp[i].a == a && g_kp[i].b == b) return g_kp[i].v;
    return 0;
}
/* quads as triangle lists, so a whole layer of a name is one draw */
typedef struct { vtx_t v[MAXRUN * 6]; int n; } batch_t;
static batch_t g_batch;
static void add_quad(batch_t *b, float x0, float y0, float x1, float y1, float u0, float v0, float u1, float v1, const vtx_t *src) {
    if (b->n + 6 > MAXRUN * 6) return;
    vtx_t tl = { x0, y0, src->z, src->rhw, src->c, u0, v0 }, tr = { x1, y0, src->z, src->rhw, src->c, u1, v0 };
    vtx_t bl = { x0, y1, src->z, src->rhw, src->c, u0, v1 }, br = { x1, y1, src->z, src->rhw, src->c, u1, v1 };
    vtx_t *o = &b->v[b->n];
    o[0] = tl; o[1] = tr; o[2] = bl; o[3] = tr; o[4] = br; o[5] = bl;
    b->n += 6;
}
