/* the network window and panel (a piece of xh.c, included by it) */
/* The network panel (top right of the menu canvas): its numbers (S, R, the %) and the green arrows beside them are
 * scaled about the middle of the two together, and put in the middle of the window below its title line, so they
 * shrink together and stay centred; hidden, both go. All from this frame's window (the game draws its background
 * before what is in it), so nothing jumps while the window fades in or out: the middle of the contents is last
 * frame's while the window has not moved, else the window's own. The numbers are the text in the window below its
 * title; the arrows the small pieces there (the frame's pieces are at its edges, or larger). */
static float g_net_l = 1e9f, g_net_r, g_net_t = 1e9f, g_net_b, g_net_ax, g_net_ay;
static float g_nbox[4], g_nbox_cur[4];          /* the network window's box (its background): last frame and this one */
static DWORD g_nbox_a;                           /* its background's alpha this frame (0: not drawn) */
static float g_seen_box[4], g_abox[4];          /* the box the contents were seen in: this frame, and with the anchor */
static float g_net_prev[4];                     /* where the contents were last frame (the game's places), or 0s */
static int net_area(const void *v) {
    const float *q = v;                          /* x0, y0 of the first vertex; x1 and y1 of the last */
    return at_network(canvas(), q[0], q[1]);
}
static const float *nbox(void) { return g_nbox_cur[2] > g_nbox_cur[0] ? g_nbox_cur : g_nbox[2] > g_nbox[0] ? g_nbox : g_abox[2] > g_abox[0] ? g_abox : NULL; }
static void net_seen(float l, float r, float t, float b) { const float *x = nbox(); if (x) memcpy(g_seen_box, x, sizeof g_seen_box); if (l < g_net_l) g_net_l = l; if (r > g_net_r) g_net_r = r; if (t < g_net_t) g_net_t = t; if (b > g_net_b) g_net_b = b; }
/* (ax, ay): the point the contents are scaled about; (wx, wy): where it goes */
static int net_place(float *ax, float *ay, float *wx, float *wy) {
    const float *b = nbox();
    if (!b) return 0;
    /* below the title line (5.5: its three rows); 1.2 higher, as the numbers' cells have more room above their digits
     * than below (measured: so the contents' ink sits in the middle, as the game's does at their own size) */
    *wx = (b[0] + b[2]) * 0.5f; *wy = (b[1] + 5.5f + b[3]) * 0.5f - 1.2f;
    int same = fabsf(g_abox[0] - b[0]) < 0.5f && fabsf(g_abox[1] - b[1]) < 0.5f && fabsf(g_abox[2] - b[2]) < 0.5f && fabsf(g_abox[3] - b[3]) < 0.5f;
    if (same && g_net_ax > 0) { *ax = g_net_ax; *ay = g_net_ay; } else { *ax = *wx; *ay = *wy; }
    return 1;
}
/* inside the window, below its title line (top: how far below the window's top) and above its bottom line */
static int net_inside(float x0, float y0, float x1, float y1, float top) {
    const float *b = nbox();
    if (b && x0 >= b[0] && x1 <= b[2] && y0 >= b[1] + top && y1 <= b[3] - 3.0f) return 1;
    /* or where the contents were last frame: fading out, the game draws the window's background differently, or not
     * at all, while still drawing what is in it */
    const float *p = g_net_prev;
    return p[2] > p[0] && x0 >= p[0] - 3.0f && x1 <= p[2] + 3.0f && y0 >= p[1] - 3.0f && y1 <= p[3] + 3.0f;
}
static int net_moving(void) { return g_net_size != 1.0f || !g_net_arrows; }
/* with netfade on, how opaque the contents are: as the window's background is this frame (drawn before them), against
 * its alpha while shown (0x31), so they fade in and out with the window; 0 when it is not drawn */
static float net_alpha(void) { return !g_net_fade ? 1.0f : fminf(1.0f, g_nbox_a / (float)0x31); }
static void fade_c(DWORD *c, float f) { *c = (*c & 0xffffff) | (DWORD)((*c >> 24) * f + 0.5f) << 24; }
/* The network window can be hidden, the Help window to its left widened into its place, and given another title.
 * Its box is its background quad (the top one in the top right: the window below it starts lower), seen last frame. */
static char g_net_title[32];                     /* its title, or "" for the game's */
static int g_retitled; static float g_title_cx, g_title_extra;   /* the run being drawn is the title retitled: centred
                                                                      * here, the game's tightening of each gap */
static unsigned g_nbox_age;                      /* frames since the window's background was last drawn */
/* The distance row ("Distance in the Target window"): xirange's text (its shared block, Local\xirange_<pid>) in a row
 * of its own under the target's name, above its HP bar, in the names' letters (set 0) at their size. The Target
 * window grows a row to hold it, upward (what sits below it, "Locked" and the window under it, stays put): what the
 * game draws in it above the HP bar goes up a row, its background, wedges and side pieces reach up a row further. */
#define TROW_H 12                                /* the row: a little more than the game's menu line (10: the party window's HP, MP, TP) */
static int g_trow_on;                            /* the setting (xh_targetrowon) */
static char g_tt_text[48]; static DWORD g_tt_c = 0xffffffff;   /* this frame's text ("": none) and colour */
static unsigned g_tt_frame = ~0u;                /* the frame the row was last drawn in */
/* the window (its background: left, top, right, bottom, as the game draws it) as the title "Target" was last seen
 * in, the frame; the latest background-sized quad this frame, the frame; growing it now, from its background on */
static float g_tw[4]; static unsigned g_tw_frame = ~0u;
static float g_twc[4]; static unsigned g_twc_frame = ~0u;
static int g_tw_live;
static int g_ta_live; static float g_ta[4];        /* the window above it being moved up */
static float g_tw_ny, g_tw_ny_prev;               /* the name's lowest letter top, below the window's top (0: none) */
static float g_twc_ny; static int g_twc_target;   /* the same for the window being drawn; its title was "Target" */
static void help_frame(void);
static void trow_frame(void);
static void net_frame(void) {                    /* at Present: this frame's extent is next frame's anchor */
    help_frame();
    trow_frame();
    /* the window kept for a second after its background was last seen: fading out, the game stops drawing it before
     * the numbers in it, which would otherwise go back to their own size */
    if (g_nbox_cur[2] > g_nbox_cur[0]) { memcpy(g_nbox, g_nbox_cur, sizeof g_nbox); g_nbox_age = 0; }
    else if (++g_nbox_age > 120) memset(g_nbox, 0, sizeof g_nbox);
    memset(g_nbox_cur, 0, sizeof g_nbox_cur); g_nbox_a = 0;
    if (g_net_r > 0) {
        g_net_ax = (g_net_l + g_net_r) * 0.5f; g_net_ay = (g_net_t + g_net_b) * 0.5f; memcpy(g_abox, g_seen_box, sizeof g_abox);
        g_net_prev[0] = g_net_l; g_net_prev[1] = g_net_t; g_net_prev[2] = g_net_r; g_net_prev[3] = g_net_b;
    } else { g_net_ax = g_net_ay = 0; memset(g_abox, 0, sizeof g_abox); memset(g_net_prev, 0, sizeof g_net_prev); }
    g_net_l = 1e9f; g_net_r = 0; g_net_t = 1e9f; g_net_b = -1e9f;
}
static UINT g_bb_w;                        /* back buffer width */
static int g_on_swap = 1, g_on_top = 1, g_on_mips = 1;   /* top: 0 normal depth test, 1 nudge by g_nudge, 2 always on top
                                                          * (1, as the addon's default "2": a replay with no settings is the addon's) */
/* g_active 0: xihdui does nothing (every hook straight through to the game's device, the canvas off): the game as if
 * xihdui were not loaded. g_hdart 0: none of xihdui's art (no replacement textures, no HD letters: the game's own text,
 * where the game puts it, its big font untouched); what is not art stays (the menu canvas, the Help line's scroll,
 * the network window's options and numbers, the hint buttons) */
static int g_active = 1, g_hdart = 1;
static int g_gone;                          /* every slot given back (uninstalled with nothing on top): a hook still
                                             * called passes straight through, to g_left */
static int g_soft;                          /* uninstalled while another hook sat on top of ours (an addon reload with
                                             * another addon loaded after xihdui): every hook passes straight through, as
                                             * with g_active 0, until xihdui is installed again */
static float g_nudge = 2.0f;                 /* world units (about yalms) a name may sit inside a wall and still show */
static float g_nudge_extra;                  /* more, for what is being drawn now (damage numbers) */
typedef struct { IDirect3DBaseTexture8 *tex; unsigned frame; float x0, y0, x1, y1, u0, v0, u1, v1; int sub; } rimshadow_t;
static rimshadow_t g_rimsh[32]; static unsigned g_nrimsh;   /* (buttons' shadows drawn this frame: for their bodies' rims) */
static int g_pill_under = 1;                 /* buttons: their shadow under the whole pill (1) or the game's offset (0) */
static int g_smooth_art = 1;                 /* menu art on the canvas filtered smoothly (as the game's stretch did) */
static unsigned g_frame;
static double g_stats_swaps, g_stats_draws, g_stats_checked, g_stats_rejected, g_stats_nudged;

/* a texture xihdui lets go of, noted for the crash recorder (with the count left) */
static ULONG rel(void *t) { ULONG n = IDirect3DBaseTexture8_Release((IDirect3DBaseTexture8 *)t); cr_note(CR_RELEASE, t, n, 0); return n; }
static ULONG hold(void *t) { ULONG n = IDirect3DBaseTexture8_AddRef((IDirect3DBaseTexture8 *)t); cr_note(CR_HOLD, t, n, 0); return n; }

/* textures already found not to be the sheet (pointer cache, cleared now and then since pointers get reused) */
#define NEG 4096
static void *g_neg[NEG];
static void neg_clear(void) { memset(g_neg, 0, sizeof g_neg); }
static int neg_has(void *p) { unsigned h = ((uintptr_t)p >> 4) & (NEG - 1); for (int i = 0; i < 8; i++) { void *q = g_neg[(h + i) & (NEG - 1)]; if (q == p) return 1; if (!q) return 0; } return 0; }
static void neg_add(void *p) { unsigned h = ((uintptr_t)p >> 4) & (NEG - 1); for (int i = 0; i < 8; i++) { void **q = &g_neg[(h + i) & (NEG - 1)]; if (!*q || *q == p) { *q = p; return; } } g_neg[h] = p; }

/* frame log */
static FILE *g_log;
static int g_log_frames;
static char g_log_path[MAX_PATH];
