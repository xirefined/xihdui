/* the Help line, and the window widened (a piece of hdui.c, included by it) */
/* --- relayout ---------------------------------------------------------------------------------------------------- */
typedef struct { float x, y, z, rhw; DWORD c; float u, v; } vtx_t;          /* the game's glyph quads: fvf 0x144 */
static int in_nbox(const vtx_t *q, int nv) {     /* a draw of the network window (its pieces, title and numbers) */
    const float *b = nbox();
    if (!b) return 0;
    float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f;
    for (int i = 0; i < nv; i++) { x0 = fminf(x0, q[i].x); x1 = fmaxf(x1, q[i].x); y0 = fminf(y0, q[i].y); y1 = fmaxf(y1, q[i].y); }
    return x0 >= b[0] - 2 && x1 <= b[2] + 14 && y0 >= b[1] - 8 && y0 < b[3] - 1 && y1 <= b[3] + 3;
}
/* a piece of the network window's arrows (a head or a shaft of the 32x32 arrow sheet, in the top right), known by what
 * it is, so also when the window's box is not drawn (the menus closed: the game still draws them) */
static int net_arrow_piece(const vtx_t *q) {
    if (!net_area(q) || !g_tex0 || IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE) return 0;
    if (q[1].x - q[0].x > 16 || q[2].y - q[0].y > 16) return 0;
    D3DSURFACE_DESC td;
    if (FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) || td.Width != 32 || td.Height != 32) return 0;
    float tw = fabsf(q[1].u - q[0].u) * 32, th = fabsf(q[2].v - q[0].v) * 32;
    return (tw > 8.5f && tw < 11.5f && th > 3.5f && th < 4.5f) || (tw > 11.5f && tw < 12.5f && th > 7.5f && th < 8.5f);
}
/* the Help window's pieces at its right edge (just left of the network window, in its band): moved right (a corner,
 * a side) or widened (the background, the lines along the top and bottom) by the network window's width */
static int help_widen(vtx_t *q, int nv) {
    const float *b = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;   /* (last frame's: the Help window is drawn before it) */
    if (!b || nv != 4) return 0;
    float l = b[0], x0 = fminf(q[0].x, q[2].x), x1 = fmaxf(q[1].x, q[3].x), y0 = fminf(q[0].y, q[1].y), y1 = fmaxf(q[2].y, q[3].y);
    float d = b[2] - (l - 2);
    /* the gap in the top line the title sits in (three short pieces over the line, under the title): moved with the
     * title (see layout_menu) */
    if (fabsf(y0 - b[1]) < 1.5f && y1 - y0 <= 6 && x1 - x0 < 60 && x0 >= l - 160 && x1 < l - 30) {
        for (int i = 0; i < 4; i++) q[i].x += d;
        return 1;
    }
    if (!(x1 >= l - 30 && x1 <= l + 0.5f && y0 >= b[1] - 8 && y0 < b[3] - 1 && y1 <= b[3] + 3)) return 0;
    if (x0 >= l - 30) { for (int i = 0; i < 4; i++) q[i].x += d; return 1; }
    float dudx = (q[1].u - q[0].u) / fmaxf(q[1].x - q[0].x, 1e-3f);
    q[1].x += d; q[3].x += d; q[1].u += d * dudx; q[3].u += d * dudx;
    return 1;
}
/* --- the Help line, when the network window is hidden --------------------------------------------------------------
 * The game draws the Help window's line of text (in the big font) letter by letter, only the letters inside its own
 * window, and scrolls a long line in whole-pixel steps (2, 2, 1 ...: uneven, and no smoother at a higher frame rate).
 * With the window widened into the network window's place, hdui draws the line itself:
 *   it learns the whole line as the game shows it (each letter's place in the line, its picture and colour; a new
 *   line when the letters no longer match), from the letters the game draws each frame (lined up at Present);
 *   once it knows the whole line (one of the game's help lines, hdui_help.bin), it draws every letter of it across
 *   the widened window, clipped at both edges, and none of the game's, scrolled by its own clock (help_letter): held
 *   at its start, gliding at an even speed until its end reaches the window's right edge, held, faded out and in
 *   again; a line that fits does not move. */
#define HMAX 256
/* a big-font letter's corner sampled half an HD texel (of 64 a cell) inside its cell: no neighbour shows at its edge */
#define BIG_INSET(vx, g) do { float cu_ = ((g)->u0 + (g)->u1) * 0.5f, cv_ = ((g)->v0 + (g)->v1) * 0.5f; \
    (vx).u = cu_ + ((vx).u - cu_) * (31.5f / 32); (vx).v = cv_ + ((vx).v - cv_) * (31.5f / 32); } while (0)
typedef struct { float off, w, y0, y1, u0, v0, u1, v1; DWORD c; } hglyph_t;
static hglyph_t g_hs[HMAX]; static int g_nhs;   /* the line as learned, by place in it */
static hglyph_t g_hf[HMAX]; static int g_nhf;   /* the letters the game drew this frame (off: their x) */
static unsigned g_hdrawn = ~0u;                  /* the frame the line was drawn by hdui */
static float g_hpos = NAN;                        /* the game's line position (its first letter's x) */
static int g_hleftjump;                          /* frames in a row the line seemed to jump left (believed at 3) */
static float g_relabel_fit;                      /* a reworded label: the right edge it must end inside (0 none) */
static int g_wordspace = 0;                      /* labels: a space where a capital follows a small letter (off, as
                                                  * the setting's default: a replay without settings is the addon's) */
static int g_help_scroll = 1;                    /* the Help line: 1 hdui's own scroll (revamped), 0 the game's (classic) */
static int64_t g_hline_q;                        /* when the line now shown appeared (a counter value: hdui's scroll runs from it) */
static double help_since(void) { return (double)(now_ticks() - g_hline_q) * 1000.0 / (double)g_qpf.QuadPart; }   /* ms since then */
static FILE *g_hlog;                             /* hdui_helplog: what the Help line does, frame by frame */
#define HLOG(...) do { if (g_hlog) { fprintf(g_hlog, "f%u %.1f ", g_frame, now_ms()); fprintf(g_hlog, __VA_ARGS__); fputc('\n', g_hlog); fflush(g_hlog); } } while (0)
static float g_hstart = NAN;                     /* its position at its start */
static int g_habsent;                            /* frames without the line */
/* the game's help lines and the big font's advances (hdui_help.bin, see tools\help_index.py): a line is made whole
 * from the letters the game shows of it (its sheet's cells are in character order: a cell's number + 32 is its code) */
static uint8_t g_hadv[96];                       /* advance of each code 32-127, sheet texels (a cell is 32) */
static char *g_hblob; static const char **g_hline; static uint16_t *g_hlinelen; static int g_nhline;
static int g_hfull;                              /* the line learned is whole (from the help lines) */
static float g_hs_adj[HMAX];                     /* a whole line: each letter's shift from its pen (a turned quote's) */
static int g_hs_bf = -1; static float g_hs_trk;  /* the spacing it was laid out in (big_font(), the extra space) */
static int g_hline_idx = -1;                     /* which of the help lines it is */
static float g_hleft = NAN;                      /* where a line's first letter is when the game shows its start: its clip's left, less a half */

static int help_key(const hglyph_t *a, const hglyph_t *b) { return fabsf(a->u0 - b->u0) < 1e-5f && fabsf(a->v0 - b->v0) < 1e-5f && fabsf(a->u1 - b->u1) < 1e-5f; }
/* where the frame's letters sit in the learned line: the line's position (d) and how many letters agree */
static int help_align(float *d) {
    int best = 0; float bd = 0;
    for (int i = 0; i < g_nhs; i++) {
        if (!help_key(&g_hs[i], &g_hf[0])) continue;
        float dd = g_hf[0].off - g_hs[i].off;
        int ok = 0;
        for (int j = 0; j < g_nhf; j++)
            for (int k = 0; k < g_nhs; k++)
                if (fabsf(g_hs[k].off - (g_hf[j].off - dd)) < 0.6f) { ok += help_key(&g_hs[k], &g_hf[j]); break; }
        if (ok > best) { best = ok; bd = dd; }
    }
    *d = bd;
    return best;
}
static void help_learn_at(float d) {
    for (int j = 0; j < g_nhf; j++) {
        float off = g_hf[j].off - d;
        int k = 0, have = 0;
        while (k < g_nhs && g_hs[k].off < off - 0.6f) k++;
        if (k < g_nhs && fabsf(g_hs[k].off - off) < 0.6f) have = 1;
        if (have || g_nhs == HMAX) continue;
        memmove(&g_hs[k + 1], &g_hs[k], (g_nhs - k) * sizeof *g_hs);
        g_hs[k] = g_hf[j]; g_hs[k].off = off; g_nhs++;
    }
}
static int help_code(const hglyph_t *g) {
    int cx = (int)(fminf(g->u0, g->u1) * 64 + 0.5f), cy = (int)(fminf(g->v0, g->v1) * 128 + 0.5f);   /* (2048 x 4096, 32-texel cells; never negative) */
    return cy * 64 + cx + 32;
}
static void help_glyph_for(hglyph_t *g, int code, const hglyph_t *like, float off) {
    int cell = code - 32;
    *g = *like; g->off = off;
    g->u0 = (cell % 64) * 32 / 2048.0f; g->u1 = g->u0 + 32 / 2048.0f;
    g->v0 = (cell / 64) * 32 / 4096.0f; g->v1 = g->v0 + 32 / 4096.0f;
}
static float help_adv(int code, float w) { int a = code >= 32 && code < 128 ? g_hadv[code - 32] : 0; return (a ? a : 14) * w / 32; }
static float big_step(int code, int next, float w);   /* (below: the big font's spacing, the game's or the font's) */
static int big_font(void);
static float big_tracking(void);                 /* (below: chatspacing's extra space) */
/* a whole line's letters placed from its first, each where the spacing in use (chatspacing: the game's or the
 * font's) puts it after the one before; again whenever that spacing changes (help_letter), as a line stays whole
 * while the game shows it */
static void help_relayout(void) {
    float off = 0;
    for (int i = 0; i < g_nhs; i++) {
        g_hs[i].off = off + g_hs_adj[i];
        off += big_step(help_code(&g_hs[i]), i + 1 < g_nhs ? help_code(&g_hs[i + 1]) : ' ', g_hs[i].w);
    }
    g_hs_bf = big_font(); g_hs_trk = big_tracking();
}
/* the line made whole, from the letters the game draws this frame: read (the big font's cells are in character
 * order), found in one of the game's help lines (as a loop, spaces left out: the game's line runs on past its end
 * into its start, so it may show its end and then its start), and that line laid out whole from its first letter,
 * each letter where the font's advances put it, starting where the game starts its lines (hdui's scroll starts over) */
static void help_complete(void) {
    if (g_hfull || !g_nhline || g_nhf < 3) return;
    char seen[HMAX]; int n = 0, first = -1;
    for (int j = 0; j < g_nhf; j++) {             /* (the game draws them left to right) */
        int c = help_code(&g_hf[j]);
        if (c < 32 || c > 126) return;
        if (c == ' ') continue;
        if (first < 0) first = j;
        seen[n++] = (char)c;
    }
    if (n < 3) return;
    static char ns[2 * HMAX]; static int16_t at[2 * HMAX];
    for (int l = 0; l < g_nhline; l++) {
        const char *L = g_hline[l]; int len = g_hlinelen[l], m = 0;
        if (len > HMAX) continue;
        for (int i = 0; i < len; i++) if (L[i] != ' ') { ns[m] = L[i]; at[m] = (int16_t)i; m++; }
        if (n > m || (n < 8 && n != m)) continue;   /* (a few letters could be in many lines: at least 8, or all) */
        for (int i = 0; i < m; i++) { ns[m + i] = ns[i]; at[m + i] = at[i]; }
        int k = -1;
        for (int i = 0; i + n <= 2 * m && k < 0; i++) if (!memcmp(ns + i, seen, n)) k = i;
        if (k < 0) continue;
        const hglyph_t *like = &g_hf[first];
        for (int i = 0; i < len; i++) {
            help_glyph_for(&g_hs[i], (unsigned char)L[i], like, 0);
            g_hs_adj[i] = 0;
            /* the font has one double quote, an opening one (“): one closing a quotation (after a letter, "We are
             * Vana'diel") is that turned half round (”), moved back to where the opening one sits in its cell (its
             * ink: rows 6-13, columns 3-11 of 32) */
            if (L[i] == '"' && i && L[i - 1] != ' ') {
                hglyph_t *g = &g_hs[i]; float t;
                t = g->u0; g->u0 = g->u1; g->u1 = t; t = g->v0; g->v0 = g->v1; g->v1 = t;
                float sy = (g->y1 - g->y0) / 32;
                g_hs_adj[i] = -17 * g->w / 32; g->y0 -= 12 * sy; g->y1 -= 12 * sy;
            }
        }
        g_nhs = len; g_hfull = 1; g_hline_idx = l;
        help_relayout();
        g_hstart = !isnan(g_hleft) ? g_hleft : 135.5f;   /* (where the game starts its lines: 135.5 in its Help window) */
        g_hline_q = now_ticks();
        HLOG("whole: help line %d, %d letters (seen %d, from its letter %d)", l, len, n, at[k]);
        return;
    }
}
/* at Present: line up the frame's letters with the line, learn new ones, note the line's movement */
static void help_frame(void) {
    static unsigned frames, drawn;               /* (how often the line is drawn by hdui: in the log) */
    frames++; if (g_hdrawn == g_frame) drawn++;
    if (frames >= 600) { HLOG("the line drawn by hdui in %u of the last %u frames", drawn, frames); frames = drawn = 0; }
    if (!g_nhf) {
        if (++g_habsent > 30 && g_nhs) { g_nhs = 0; g_hpos = g_hstart = NAN; g_hfull = 0; g_hline_idx = -1; }
        return;
    }
    g_habsent = 0;
    float d = 0;
    /* a whole line: still the same while the letters the game draws are part of its text (where the game puts them
     * does not matter: hdui scrolls it itself; nothing more is learned) */
    if (g_hfull && g_hline_idx >= 0) {
        /* (the game's line is a loop: past its end it runs on into its start, so the letters shown may be its end
         * then its start: matched against the line written twice, spaces left out) */
        char seen[HMAX + 1], line[2 * HMAX + 2]; int n = 0, m = 0;
        for (int j = 0; j < g_nhf && n < HMAX; j++) {   /* (the game draws them left to right) */
            int c = help_code(&g_hf[j]);
            if (c != ' ') seen[n++] = c >= 32 && c < 127 ? (char)c : 1;
        }
        const char *L = g_hline[g_hline_idx]; int len = g_hlinelen[g_hline_idx], same = 0;
        for (int r = 0; r < 2; r++) for (int i = 0; i < len && m < 2 * HMAX; i++) if (L[i] != ' ') line[m++] = L[i];
        for (int k = 0; k + n <= m && !same; k++) same = !memcmp(line + k, seen, n);
        if (same) { g_nhf = 0; return; }
        HLOG("the line's text changed");
    }
    if (g_nhs && !g_hfull && help_align(&d) >= (g_nhf * 3 + 4) / 5) help_learn_at(d);
    else {                                       /* a new line: one learned before, or from scratch */
        HLOG("new line (%d letters this frame; %d known before)", g_nhf, g_nhs);
        g_hline_q = now_ticks();
        g_nhs = 0; g_hpos = g_hstart = NAN; g_hfull = 0; g_hline_idx = -1;
        d = g_hf[0].off;
        help_learn_at(d);
    }
    if (isnan(g_hpos)) {
        g_hpos = d;
        if (isnan(g_hstart)) g_hstart = d;
        HLOG("line at %.1f, %d letters known, start %.1f", d, g_nhs, g_hstart);
    }
    else if (d < g_hpos - 30 && ++g_hleftjump < 3) {
        HLOG("left jump %.1f -> %.1f not yet believed", g_hpos, d);   /* (a frame lined up wrongly: wait and see) */
    }
    else if (fabsf(d - g_hpos) > 0.01f) {         /* the game's line moved (its start: the furthest right it has been) */
        g_hleftjump = 0;
        if (fabsf(d - g_hpos) > 30) HLOG("jump %.1f -> %.1f (start %.1f)", g_hpos, d, g_hstart);
        g_hpos = d;
        if (d > g_hstart) g_hstart = d;
    } else g_hleftjump = 0;
    help_complete();
    g_nhf = 0;
}
#pragma pack(push, 1)
typedef struct { int16_t cx, cy, cw, ch; uint16_t cp, kind; float base, adv; uint16_t fs[4], is[4]; float ox, oy, sq; uint16_t set, res; } glyph_t;
typedef struct { uint16_t a, b; float v; } kpair_t;
#pragma pack(pop)
/* kinds: a nameplate cell (matched by its exact rectangle), punctuation, a space, a glyph of the small menu font
 * (matched by the rectangle the game draws containing its fill: the game's rectangles vary around a glyph).
 * res flags: 1 match by containment (small font), 2 no cell (punctuation found by codepoint, set 0) */
enum { K_CELL = 0, K_PUNCT = 1, K_SPACE = 2, K_SMALL = 3 };
/* the small font's sets: SET_SMALL + shapes (0 Square Enix's where they are their own, like the tall +; 1 the font's
 * throughout) */
enum { SET_SMALL = 2, SET_TITLE = 4, SET_LABELS = 5, SET_INFO = 6, SET_MACRO = 7 };   /* (4: the window titles' letters, after the two small-font
                                                          * sets; 5: the title screen's button letters; 6: the character list's information) */
#define OWN_SHEET(set) ((set) == SET_LABELS || (set) == SET_INFO || (set) == SET_MACRO)   /* (5, 6, 7: a sheet of their own) */
/* (7: the macro book's buttons, on the labels' sheet at half size, in the menus' own font) */
#define SMALL_SHAPES_GAME(set) ((set) == SET_SMALL)
static glyph_t g_gl[1024]; static int g_ngl;
/* each glyph's ink in its letter layer, in the bottom band of its letters (its baseline up a quarter of the way to its
 * top, where a period sits: italic letters lean, so their ink higher up says little about the gap to one): the first
 * column and one past the last (atlas pixels from its left; l >= r: none), measured as the atlas is loaded */
/* the number font's digits (set 0) and its fraction slash: their ink's left and right in each of EDGES rows from its top to its
 * bottom (atlas px from its slot's left; left > right: none), as the atlas is loaded */
#define EDGES 48
static struct { int16_t l[EDGES], r[EDGES]; } g_edge[11];      /* (0-9, the slash) */
static int edge_of(int gi);
static int16_t g_inkl[sizeof g_gl / sizeof g_gl[0]], g_inkr[sizeof g_gl / sizeof g_gl[0]];
/* by character (ASCII), for text hdui writes itself (the distance, a window's new title): set 0's cells and its
 * punctuation, and the window titles' letters; -1 none (filled as the glyphs are loaded) */
static int16_t g_s0cell[128], g_s0punct[128], g_titlecp[128];
static int16_t g_cp0[128];                  /* set 0's glyph for an ASCII codepoint (natural punctuation), -1 none */
static int g_cp0_ellipsis = -1;             /* and its ellipsis */
/* controller face buttons in the menu font (make_glyph_atlas.py PROMPTS: codepoint 0xF7A0 + button: A, B, X, Y,
 * cross, circle, square, triangle), in both small-font sets; and which to draw in place of a menu hint's "+" ("+ : Sort",
 * the key for the window's options): its place on the pad (0 bottom, 1 right, 2 left, 3 top; -1 none: the keyboard's),
 * the style (0 Xbox, 1 PlayStation, 2 Switch: Nintendo's letters, placed as on its pad) */
#define PROMPT_CP 0xF7A0
static int16_t g_prompt_gl[2][9];                 /* (8: the Numpad + keycap) */
#define PROMPT_KEY_CP 0xF7B0
static int g_prompt = -1, g_prompt_style, g_prompt_key = 1;   /* key: the keycap for the "+", else the game's "+" */
/* the character creator's "Change View" hint, as the PS2 version drew it (the PC version has none): the camera's
 * button, the right stick pressed (make_glyph_atlas.py VIEW_PROMPTS: 0xF7C0 + style: Xbox's, PlayStation's R3, Switch's),
 * else the keyboard's Numpad 5 (0xF7C8), in both small-font sets [set][style; 3 the key]; on, the controller in use
 * (hdui_viewhint), the frame drawn; and while the key's run is drawn */
#define VIEW_CP 0xF7C0
#define VIEW_KEY_CP 0xF7C8
#define VIEW_KEY_K 1.5f                   /* (the key's size: a hint's times this, as tall as the script's capitals) */
static int16_t g_view_gl[2][4];
static unsigned g_name_frame = ~0u;        /* the character creator's name screen seen ("Press the + Key") */
static int recent(unsigned f) { return f != ~0u && g_frame - f <= 2; }
static int g_view_on = 1, g_view_pad; static unsigned g_view_frame = ~0u; static int g_view_key_run;
static int16_t g_info_cp[128];                    /* set 6's letters by character (the hint's words), -1 none */
static int g_s3plus = -1;                         /* the menu font's "+" (set 3: a cell to stand the key in) */
static int16_t g_smallcp[2][128];                /* the menu font's letters by character (sets 2, 3), -1 none */
/* the colon of a menu hint (drawn after its key): where its ink starts, its baseline, and when (the key is drawn
 * against it, as the frame before) */
static float g_hint_colon_x, g_hint_colon_bl; static unsigned g_hint_colon_frame = ~0u;
/* and its key (drawn before its colon): where it ends and its baseline */
static float g_hint_key_x, g_hint_key_bl; static unsigned g_hint_key_frame = ~0u;
/* the character creator's "Press the + Key to generate a random name.": drawn "Press <key> to ...", the key as a menu
 * hint's. The game draws "+Key" first, then "Press the", then "to": the "+Key" run where the game put it (its left and
 * right, its baseline, the game's space before it), where "Press" ends as drawn and where the key ends (each the frame
 * before, for the runs drawn ahead of it) */
static float g_kp_x0, g_kp_x1, g_kp_bl, g_kp_gap = 4; static unsigned g_kp_frame = ~0u;
static float g_kp_press, g_kp_press_base; static unsigned g_kp_press_frame = ~0u;   /* (and the line's baseline as drawn) */
static float g_kp_end; static unsigned g_kp_end_frame = ~0u;
/* the menus' labels as drawn (this frame and the last): where the game starts each, its baseline and ours, for a
 * hint's key and colon to sit on the middle of the capitals of the label after them ("+ : Sort") */
typedef struct { float x, bl, base; unsigned frame; } hint_label_t;
static hint_label_t g_hlabels[16]; static unsigned g_nhlabel;
static int hint_label_base(float after_x, float bl, float *base) {
    const hint_label_t *best = NULL;
    for (int i = 0; i < 16; i++) {
        const hint_label_t *L = &g_hlabels[i];
        if ((L->frame != g_frame && L->frame + 1 != g_frame) || L->x < after_x - 6 || L->x > after_x + 20 || fabsf(L->bl - bl) > 3) continue;
        if (!best || L->x < best->x || (L->x == best->x && L->frame > best->frame)) best = L;
    }
    if (best) *base = best->base;
    return best != NULL;
}
static const int8_t PROMPT_BUTTON[3][4] = { { 0, 1, 2, 3 }, { 4, 5, 6, 7 }, { 1, 0, 3, 2 } };   /* (style, place) -> button */
static int g_cp0_fslash = -1;               /* and its fraction slash (as bold as its digits) */
static int g_natural;                       /* small font: 0 Square Enix's shapes, 1 the font's own */
static int g_apos[8];                       /* each small-font set's apostrophe, or -1 */
static float g_flat_desc[8];                /* how far below the baseline a flat-bottomed letter's ink goes (h), atlas px */
static kpair_t g_kp[4096]; static int g_nkp;
static IDirect3DTexture8 *g_atlas;          /* our glyph atlas (A8L8): an outline and a fill slot per glyph */
static IDirect3DTexture8 *g_prev;           /* the settings window's damage number preview (hdui_preview) */
#define MAXRUN 96
static float g_aw, g_ah, g_R, g_space;      /* atlas size, atlas px per sheet texel, space advance (texels) */
static int g_on_layout = 1;
/* per glyph set (0 names, 1 damage numbers): spacing 0 the font's (advances, kerning, tracking) or 1 Square Enix's
 * cells; tracking: extra space after every glyph, in sheet texels; size: scale around the baseline */
#define NSETS 5                             /* 2: nameplate text on the menu canvas (party list...), 3: its labels, */
#define STYLE_MENU 2                        /* 4: the big font (the chat log, the Help line: only spacing) */
#define STYLE_LABEL 3
#define STYLE_BIG 4
static int g_sqex[NSETS] = { 0, 0, 1, 1, 1 };
static float g_tracking[NSETS] = { 1.5f, 1.0f, 1.0f, 1.0f, 0.0f };
static float g_size[NSETS] = { 1.0f, 1.0f, 1.0f, 1.0f, 1.0f };
