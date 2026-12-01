/* what the addon calls (a piece of xh.c, included by it) */
EXPORT void xh_active(int on) {
    if (!on && g_dev && refuse_older(__builtin_return_address(0))) return;
    on = on ? 1 : 0;
    if (on == g_active) return;
    if (!on) {
        if (g_dev && (g_nrun || g_have_cand) && !g_in_flush) { g_why = "xihdui turned off"; sync(g_dev); }
        g_ndg = g_ndv = 0;                         /* (deferred damage numbers: not drawn) */
        if (g_dev && g_tex0 && g_bound0 != g_tex0) ORIG(SetTex_t, V_SETTEX)(g_dev, 0, g_tex0);
        g_bound0 = g_tex0; g_swapped = 0; g_text_set = -1; g_bound_repl = -1;
        xh_canvas_enable(0);
        wfx_apply(0);
        g_active = 0;
        g_tt_frame = ~0u;                          /* (the distance: not drawn, for xirange) */
        if (g_dev) state_write(0);
    } else {
        g_nhf = 0; g_nbf[0] = g_nbf[1] = 0; g_bf_frame = ~0u;   /* (the Help line's and the bottom line's letters) */
        for (int i = 0; i < 8; i++) g_bt[i].frame = 0;
        g_frame += 2;                              /* (nothing noted before reads as this frame's or the last's) */
        if (g_dev) {
            IDirect3DBaseTexture8 *t = NULL;
            ORIG(GetTex_t, V_GETTEX)(g_dev, 0, &t);
            set_tex0(t); g_bound0 = t;
            if (t) IDirect3DBaseTexture8_Release(t);
        }
        g_active = 1;
        xh_canvas_enable(g_canvas_on);
        wfx_apply(1);
    }
}
/* xihdui's art (1), or none of it (0): see g_hdart */
EXPORT void xh_hdart(int on) {
    on = on ? 1 : 0;
    if (on == g_hdart) return;
    if (g_dev && g_active && !g_soft) {
        if (g_nrun && !g_in_flush) { g_why = "HD art switched"; sync(g_dev); }
        g_hdart = on;
        if (g_tex0) bind0(g_dev);                 /* (the game's texture, or its replacement, bound now) */
    } else g_hdart = on;
    if (g_dev) state_write(g_active);             /* (others told: ximap's HD points follow it) */
}

/* swap: use the HD sheet; top: 0 normal depth test, 1 nudge names `nudge` world units toward the camera, 2 always
 * on top; mips: trilinear filtering of the HD sheet. -1 (or a negative nudge) = unchanged */
EXPORT void xh_config(int swap, int top, int mips, float nudge) {
    if (swap >= 0) g_on_swap = swap;
    if (top >= 0) g_on_top = top;
    if (mips >= 0) g_on_mips = mips;
    if (nudge >= 0) g_nudge = nudge;
}

/* relayout on/off; sqex: 1 Square Enix's spacing, 0 the font's; tracking: extra space after each glyph in sheet
 * texels for the font's spacing. Negative (tracking <= -100) = unchanged. Names (set 0). */
EXPORT void xh_layout(int on, int sqex, float tracking) {
    if (on >= 0) g_on_layout = on;
    if (sqex >= 0) g_sqex[0] = sqex;
    if (tracking > -100) g_tracking[0] = tracking;
}

/* one glyph set's style (0 names, 1 damage numbers): sqex 1/0 (negative = unchanged), tracking (<= -100 =
 * unchanged), size (<= 0 = unchanged) */
EXPORT void xh_style(int set, int sqex, float tracking, float size) {
    if (set < 0 || set >= NSETS) return;
    if (sqex >= 0) g_sqex[set] = sqex;
    if (tracking > -100) g_tracking[set] = tracking;
    if (size > 0.1f && size < 10) g_size[set] = size;
}

/* the small menu font: 0 Square Enix's glyph shapes in HD (the tall +), 1 the font's own (and punctuation beside
 * nameplate digits in the nameplate font) */
EXPORT void xh_glyphs(int natural) { g_natural = natural ? 1 : 0; }

/* menu art on the 4x canvas: 1 smooth (the game's look), 0 as the game filters it (every texel shows) */
EXPORT void xh_smooth(int on) { g_smooth_art = on ? 1 : 0; }

/* buttons: 1 the shadow under the whole pill (even), 0 the game's (offset, the pill's top shows lighter through it) */
EXPORT void xh_pills(int under) { g_pill_under = under ? 1 : 0; }

/* out[4], per frame, averaged: ms of xihdui's text relayout and drawing (its glyph lookups included), glyphs looked up,
 * textures matched, and ms of the whole frame */
EXPORT void xh_perf(double *out) { out[0] = g_p_layout; out[1] = g_p_lookup; out[2] = g_p_repl; out[3] = g_p_frame; }

/* the network panel's numbers (top right): size (1 the game's; <= 0 unchanged), show (0 hidden; < 0 unchanged) */
EXPORT void xh_net(float size, int show) { if (size > 0.1f && size <= 3) g_net_size = size; if (show >= 0) g_net_show = show; }
/* the network panel's green arrows: 1 shown, 0 hidden (the numbers are then centred alone) */
EXPORT void xh_netarrows(int show) { g_net_arrows = show ? 1 : 0; }
EXPORT void xh_netfade(int on) { g_net_fade = on ? 1 : 0; }
/* a space before a capital straight after a small letter in a label ("MasterLevels", "PortBastok"): 1 on */
EXPORT void xh_wordspace(int on) { g_wordspace = on ? 1 : 0; }
/* A damage number drawn for the settings window's preview (xh_preview): laid out as one in the scene is (the size,
 * spacing and shape settings), then drawn here, in memory, from the atlas, as the game's two passes are drawn: its glow
 * added (the game's 0x..962626, SRCALPHA onto ONE) and the number over it (0x..c08080, SRCALPHA over), each colour the
 * atlas's times the vertex's (MODULATE) and its alpha four times theirs (MODULATE4X), texels under the game's alpha
 * reference (96) left out; the outline layer first, then the fill. At the game's size for this screen (2.83 screen
 * pixels per sheet texel at 3840 wide, from captures), on a dark ground. Into a managed texture (it survives a
 * Reset), redrawn only when the text or a setting changes. */
static int g_prev_w, g_prev_h; static uint32_t g_prev_key;
static int set1_glyph(unsigned cp) {
    for (int i = 0; i < g_ngl; i++) if (g_gl[i].set == 1 && g_gl[i].kind == K_CELL && g_gl[i].cp == cp && g_gl[i].res != 2) return i;
    return -1;
}
static void prev_draw(float *img, int W, int H, const uint8_t *at, int ap, float x0, float y0, float dw, float dh,
                      const uint16_t *sl, const float *col, int add) {
    int ix0 = (int)floorf(x0), iy0 = (int)floorf(y0), ix1 = (int)ceilf(x0 + dw), iy1 = (int)ceilf(y0 + dh);
    for (int y = iy0 < 0 ? 0 : iy0; y < iy1 && y < H; y++)
        for (int x = ix0 < 0 ? 0 : ix0; x < ix1 && x < W; x++) {
            float u = sl[0] + ((x + 0.5f - x0) / dw) * sl[2] - 0.5f, v = sl[1] + ((y + 0.5f - y0) / dh) * sl[3] - 0.5f;
            int ui = (int)floorf(u), vi = (int)floorf(v); float fu = u - ui, fv = v - vi, L = 0, A = 0;
            for (int k = 0; k < 4; k++) {                  /* bilinear, inside the glyph's own rectangle */
                int uu = ui + (k & 1), vv = vi + (k >> 1);
                if (uu < sl[0] || vv < sl[1] || uu >= sl[0] + sl[2] || vv >= sl[1] + sl[3]) continue;
                float w = ((k & 1) ? fu : 1 - fu) * ((k >> 1) ? fv : 1 - fv);
                const uint8_t *t = at + vv * ap + uu * 2;   /* (A8L8: luminance, then alpha) */
                L += w * t[0]; A += w * t[1];
            }
            float a = A / 255 * col[3] * 4; if (a > 1) a = 1;
            if (a * 255 < 96) continue;
            float *d = img + (y * W + x) * 3;
            for (int c = 0; c < 3; c++) {
                float src = L / 255 * col[c];
                d[c] = add ? d[c] + src * a : src * a + d[c] * (1 - a);
            }
        }
}
EXPORT void *xh_preview(const char *text, int W, int H) {
    if (!g_dev || !g_atlas || !text || W < 8 || H < 8 || W > 2048 || H > 512) return NULL;
    uint32_t key = name_hash(text) ^ (uint32_t)(W * 7919 + H) ^ (uint32_t)(g_size[1] * 1000) * 31 ^ (uint32_t)(g_tracking[1] * 1000) * 131 ^
                   (uint32_t)(g_sqex[1] * 7 + g_true_shape * 13) ^ g_bb_w;
    if (g_prev && key == g_prev_key && W == g_prev_w && H == g_prev_h) return g_prev;
    if (g_prev && (W != g_prev_w || H != g_prev_h)) { IDirect3DTexture8_Release(g_prev); g_prev = NULL; }
    if (!g_prev && FAILED(IDirect3DDevice8_CreateTexture(g_dev, W, H, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &g_prev))) { g_prev = NULL; return NULL; }
    g_prev_w = W; g_prev_h = H;
    float *img = malloc(sizeof(float) * 3 * W * H);
    if (!img) return g_prev;                       /* (the key not taken: drawn when there is memory) */
    g_prev_key = key;
    for (int i = 0; i < W * H; i++) { img[i * 3] = 0.13f; img[i * 3 + 1] = 0.13f; img[i * 3 + 2] = 0.16f; }
    /* the number as a run of the game's cells, at the game's size, its baseline near the bottom */
    float sc = 2.83f * (g_bb_w ? g_bb_w : 3840) / 3840.0f;
    static elem_t saved[MAXRUN]; int nsaved = g_nrun;
    memcpy(saved, g_run, sizeof(elem_t) * (nsaved < MAXRUN ? nsaved : MAXRUN));
    int n = 0; float x = 0, top = H * 0.5f;
    for (const char *c = text; *c && n < MAXRUN; c++) {
        int gi = set1_glyph((unsigned char)*c);
        if (gi < 0) continue;
        const glyph_t *g = &g_gl[gi];
        elem_t *e = &g_run[n++];
        memset(e, 0, sizeof *e); e->g = gi; e->bl = NAN;
        float w = g->cw * sc, h = g->ch * sc, y = top - g->base * sc;
        for (int k = 0; k < 4; k++) { e->v[k].x = x + (k & 1 ? w : 0); e->v[k].y = y + (k & 2 ? h : 0); e->v[k].rhw = 1; }
        x += w;
    }
    if (n) {
        float px[MAXRUN], es[MAXRUN], ey[MAXRUN]; int gd[MAXRUN];
        int cv = g_canvas_pass; g_canvas_pass = 0;
        float base = layout_scene(n, 0, px, es, ey, gd);
        g_canvas_pass = cv;
        float lo = 1e9f, hi = -1e9f;                       /* (centred across the picture) */
        for (int i = 0; i < n; i++) { const glyph_t *g = &g_gl[gd[i]]; lo = fminf(lo, px[i] - g->ox / g_R * es[i]); hi = fmaxf(hi, px[i] - g->ox / g_R * es[i] + g->is[2] / g_R * es[i]); }
        float dx = W * 0.5f - (lo + hi) * 0.5f, dy = H * 0.72f - base;
        D3DLOCKED_RECT lr;
        if (SUCCEEDED(IDirect3DTexture8_LockRect(g_atlas, 0, &lr, NULL, D3DLOCK_READONLY))) {
            static const float glow[4] = { 0x96 / 255.0f, 0x26 / 255.0f, 0x26 / 255.0f, 0x23 / 255.0f };
            static const float fill[4] = { 0xc0 / 255.0f, 0x80 / 255.0f, 0x80 / 255.0f, 0x7f / 255.0f };
            for (int pass = 0; pass < 2; pass++)
                for (int layer = 0; layer < 2; layer++)
                    for (int i = 0; i < n; i++) {
                        const glyph_t *g = &g_gl[gd[i]]; const uint16_t *sl = layer ? g->fs : g->is;
                        float k = 1.0f / g_R;
                        prev_draw(img, W, H, lr.pBits, lr.Pitch, px[i] - g->ox * k * es[i] + dx, base - g->oy * k * ey[i] + dy,
                                  sl[2] * k * es[i], sl[3] * k * ey[i], sl, pass ? fill : glow, !pass);
                    }
            IDirect3DTexture8_UnlockRect(g_atlas, 0);
        }
    }
    memcpy(g_run, saved, sizeof(elem_t) * (nsaved < MAXRUN ? nsaved : MAXRUN)); g_nrun = nsaved;
    D3DLOCKED_RECT pr;
    if (SUCCEEDED(IDirect3DTexture8_LockRect(g_prev, 0, &pr, NULL, 0))) {
        for (int y = 0; y < H; y++) {
            uint32_t *row = (uint32_t *)((uint8_t *)pr.pBits + y * pr.Pitch);
            for (int x2 = 0; x2 < W; x2++) {
                const float *c = img + (y * W + x2) * 3; uint32_t r = c[0] >= 1 ? 255 : (uint32_t)(c[0] * 255), gg = c[1] >= 1 ? 255 : (uint32_t)(c[1] * 255), b = c[2] >= 1 ? 255 : (uint32_t)(c[2] * 255);
                row[x2] = 0xff000000u | r << 16 | gg << 8 | b;
            }
        }
        IDirect3DTexture8_UnlockRect(g_prev, 0);
    }
    free(img);
    return g_prev;
}
/* names and damage numbers: 1 their letters' own proportions, 0 the game's (a little narrow) */
EXPORT void xh_shape(int on) { g_true_shape = on ? 1 : 0; }
/* what xihdui itself gives its true shape this session, for an addon that would otherwise (xiwide asks before it does
 * its own, so the two never both do one): "title", the title screen's pictures (title_shape: on, with HD art, on a screen
 * that is not 4:3); "glyphs", text in its letters' own proportions (the shape setting). 1 while xihdui does it, else 0
 * (an unknown name too). Cheap: a few comparisons, no draw consulted */
EXPORT int xh_shapes(const char *what) {
    if (!what || !g_dev || !g_active || g_soft) return 0;   /* (uninstalled, the DLL left loaded: it does nothing) */
    if (!strcmp(what, "title")) return g_hdart && fabsf(title_stretch(xh_screen_aspect()) - 1) >= 0.01f;
    if (!strcmp(what, "glyphs")) return g_true_shape;
    return 0;
}
/* the Job Mastery stars over names: shown (1, the game's) or not drawn (0) */
EXPORT void xh_banners(int on) { g_banners = on ? 1 : 0; }
EXPORT void xh_stars(int on) { g_stars = on ? 1 : 0; }
/* the names in the scene to hide: all (1), or those in list (one per line; 0 and an empty list: none) */
EXPORT void xh_hidenames(int all, const char *list) {
    memset(g_hide, 0, sizeof g_hide); g_hide_n = 0; g_hide_all = all ? 1 : 0;
    for (const char *p = list; p && *p && g_hide_n < NHIDE / 2; ) {
        const char *e = strchr(p, '\n'); size_t len = e ? (size_t)(e - p) : strlen(p);
        if (len && len < 32) {
            char s[32]; memcpy(s, p, len); s[len] = 0;
            uint32_t i = name_hash(s) & (NHIDE - 1);
            while (g_hide[i][0] && strcmp(g_hide[i], s)) i = (i + 1) & (NHIDE - 1);
            if (!g_hide[i][0]) { memcpy(g_hide[i], s, len + 1); g_hide_n++; }
        }
        if (!e) break;
        p = e + 1;
    }
}
EXPORT void xh_helpscroll(int revamped) { g_help_scroll = revamped ? 1 : 0; }
/* the button drawn for a menu hint's "+": its place on the pad (0 bottom, 1 right, 2 left, 3 top), -1 the keyboard's;
 * style 0 Xbox, 1 PlayStation, 2 Switch; keycap: the keyboard's as a Numpad + keycap, else the game's "+" */
EXPORT void xh_prompt(int place, int style, int keycap) {
    g_prompt = place >= 0 && place < 4 ? place : -1; g_prompt_style = style >= 0 && style < 3 ? style : 0;
    g_prompt_key = keycap ? 1 : 0;
}
/* the character creator's Change View hint: on; the controller's button (1) or the keyboard's key (0) */
EXPORT void xh_viewhint(int on, int pad) { g_view_on = on ? 1 : 0; g_view_pad = pad ? 1 : 0; }
/* the network window: shown (1), or hidden with the Help window widened into its place (0) */
EXPORT void xh_netwindow(int on) {
    if ((on ? 1 : 0) != g_net_window) g_hline_q = now_ticks();   /* (the Help window's width changes: its line starts again) */
    g_net_window = on ? 1 : 0;
}
/* its title: any text (up to 31 characters: letters, digits, punctuation, spaces), or "" for the game's "Network" */
EXPORT void xh_nettitle(const char *s) { snprintf(g_net_title, sizeof g_net_title, "%s", s ? s : ""); }

/* "Distance in the Target window" (the distance row, see g_trow_on): on or off */
EXPORT void xh_targetrowon(int on) { g_trow_on = on != 0; }

/* "Replace with distance" in the network window (see g_net_dist): on or off */
EXPORT void xh_netdist(int on) { g_net_dist = on != 0; }

/* 1 while xihdui shows xirange's distance (installed, on, with the Target window's row or the Network window's
 * Distance on): xirange then draws none of its own, whether or not a window that shows it is on screen; 0 else */
EXPORT int xh_distance_on(void) { return g_dev && g_active && !g_soft && (g_trow_on || (g_net_dist && g_net_window)); }

/* frames since the distance was last drawn, in its row or the network window (0 or 1: drawn; more: not, so
 * xirange draws its own) */
EXPORT unsigned xh_targetrow(void) { return g_tt_frame == ~0u ? ~0u : g_frame - g_tt_frame; }

/* retired (xirange 0.1's text in the title row, now the distance row): kept so an older xirange still loads; never
 * drawn, so it draws its own */
EXPORT unsigned xh_targettext(const char *s, unsigned argb, float dx, float dy, float size) {
    (void)s; (void)argb; (void)dx; (void)dy; (void)size; return ~0u;
}
EXPORT void xh_targetside(int side) { (void)side; }

/* names scaled by `size` around their baseline (1 = the game's size) */
EXPORT void xh_size(float size) { if (size > 0.1f && size < 10) g_size[0] = size; }

/* record every call the game makes for the next `frames` frames, from the next Present (replay_cap.exe makes
 * them again through xihdui) */
EXPORT int xh_capture(const char *path, int frames) {
    if (g_cap_next) fclose(g_cap_next);
    snprintf(g_cap_dir, sizeof g_cap_dir, "%s", path);           /* textures go to <capture's folder>\tex */
    char *slash = strrchr(g_cap_dir, '\\');
    if (slash) *slash = 0; else g_cap_dir[0] = 0;
    for (char *s = strchr(g_cap_dir, '\\'); g_cap_dir[0]; s = strchr(s + 1, '\\')) {   /* its folders, made as needed */
        if (s) *s = 0;
        CreateDirectoryA(g_cap_dir, NULL);
        if (!s) break;
        *s = '\\';
    }
    if (g_cap_dir[0]) { char t[MAX_PATH]; snprintf(t, sizeof t, "%s\\tex", g_cap_dir); CreateDirectoryA(t, NULL); }
    g_cap_next = fopen(path, "w");
    g_ndumped = 0;
    if (g_cap_next && g_cap_dir[0] && !g_textf) {         /* its text, beside it */
        char t[MAX_PATH]; snprintf(t, sizeof t, "%s\\text.txt", g_cap_dir);
        if ((g_textf = fopen(t, "w")) != NULL) g_textf_cap = 1;
    }
    g_cap_frames = frames > 0 ? frames : 1;
    if (g_cap_next) fprintf(g_cap_next, "# xihdui capture, back buffer %u wide\n", g_bb_w);
    return g_cap_next ? 0 : -1;
}

/* what the Help line does (new lines, completion, its position each time it moves) to a file, until called with NULL */
EXPORT int xh_helplog(const char *path) {
    if (g_hlog) { fclose(g_hlog); g_hlog = NULL; }
    if (path && path[0]) g_hlog = fopen(path, "w");
    return path && path[0] && !g_hlog ? -1 : 0;
}

/* the game's help lines and the big font's advances (xh_help.bin, tools\help_index.py): returns how many lines */
EXPORT int xh_helptext(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    fseek(f, 0, SEEK_END); long size = ftell(f); fseek(f, 0, SEEK_SET);
    if (size < 108) { fclose(f); return -2; }
    char *b = malloc(size);
    if (!b || fread(b, 1, size, f) != (size_t)size || memcmp(b, "HDHL", 4)) { fclose(f); free(b); return -2; }
    fclose(f);
    uint32_t na, n; memcpy(&na, b + 4, 4);
    if (na != 96) { free(b); return -3; }
    memcpy(g_hadv, b + 8, 96); memcpy(&n, b + 104, 4);
    if (n > (uint32_t)(size - 108) / 2) n = (uint32_t)(size - 108) / 2;   /* (each line takes 2 bytes at least) */
    /* the line being learned or followed indexes the old lines: start over */
    g_nhs = 0; g_hpos = g_hstart = NAN; g_hfull = 0; g_hline_idx = -1;
    const char **lines = malloc(n * sizeof *lines); uint16_t *lens = malloc(n * sizeof *lens);
    if (!lines || !lens) { free(b); free(lines); free(lens); return -4; }
    long at = 108; uint32_t k = 0;
    for (; k < n && at + 2 <= size; k++) {
        uint16_t len; memcpy(&len, b + at, 2); at += 2;
        if (at + len > size) break;
        lines[k] = b + at; lens[k] = len; at += len;
    }
    free(g_hblob); free((void *)g_hline); free(g_hlinelen);
    g_hblob = b; g_hline = lines; g_hlinelen = lens; g_nhline = (int)k;
    return g_nhline;
}

/* the big font's letters' metrics (xh_bigfont.bin, fonts\bigfont_hd.py), for its own spacing: returns the kerning
 * pairs read, or a negative error (then the game's spacing, whatever the setting) */
EXPORT int xh_bigfont(const char *path) {
    free(g_bfo); free(g_bfa); free(g_bfl); free(g_bfk); g_bfo = g_bfa = g_bfl = NULL; g_bfk = NULL; g_nbfk = 0;
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    char magic[4]; uint32_t n, np;
    float *of = malloc(BIGCELLS * sizeof *of), *af = malloc(BIGCELLS * sizeof *af), *lf = calloc(BIGCELLS, sizeof *lf);
    int ok = of && af && lf && fread(magic, 1, 4, f) == 4 && (!memcmp(magic, "HDBF", 4) || !memcmp(magic, "HDB2", 4)) && fread(&n, 4, 1, f) == 1 && n == BIGCELLS;
    int v2 = ok && !memcmp(magic, "HDB2", 4);   /* (HDB2: each cell's lift too) */
    for (uint32_t i = 0; ok && i < n; i++) ok = fread(&of[i], 4, 1, f) == 1 && fread(&af[i], 4, 1, f) == 1 && (!v2 || fread(&lf[i], 4, 1, f) == 1);
    ok = ok && fread(&np, 4, 1, f) == 1 && np < 1u << 20;
    bkern_t *k = ok ? malloc((np ? np : 1) * sizeof *k) : NULL;
    for (uint32_t i = 0; ok && k && i < np; i++) ok = fread(&k[i].a, 2, 1, f) == 1 && fread(&k[i].b, 2, 1, f) == 1 && fread(&k[i].k, 4, 1, f) == 1;
    fclose(f);
    if (!ok || !k) { free(of); free(af); free(lf); free(k); return -2; }
    g_bfo = of; g_bfa = af; g_bfl = lf; g_bfk = k; g_nbfk = np;
    return (int)np;
}

/* the text xihdui reads, run by run, to a file (see g_textf), until called again with NULL */
/* (research, for the game's own text layout) the game's fonts as they are in memory, to a file: FFXiMain keeps 18
 * font pointers in a table (2026-10-05: at 0x10662e50; its getter, found by its bytes, at 0x101c8c30); a font's first word points to its shapes, one per
 * character from 0x20 (140, two-byte specials in 95 and 96); a shape's box is four shorts at +0x20 (x0 x1 y0 y1)
 * and its parts a list at +0x4 (node: next, ..., part at +0x10, skip flag at +0x14). For each shape: its box, and
 * its first part's bytes from +0x40 to +0xd0. Read with ReadProcessMemory, so a wrong guess fails, not crashes.
 * Returns the shapes written, or -1. Changes nothing. */
static int rd(uintptr_t at, void *out, size_t n) { SIZE_T got = 0; return at && ReadProcessMemory(GetCurrentProcess(), (LPCVOID)at, out, n, &got) && got == n; }
EXPORT int xh_fontdump(const char *path) {
    /* (the table through its getter: "mov eax, [esp+4]; test eax, eax; jl; cmp eax, 18; jge; mov eax, [eax*4+table];
     * ret; xor eax, eax; ret") */
    const uint8_t *get = ffx_find("8B 44 24 04 85 C0 7C 0D 83 F8 12 7D 08 8B 04 85 ?? ?? ?? ?? C3 33 C0 C3");
    FILE *f = get ? fopen(path, "w") : NULL;
    if (!f) return -1;
    uintptr_t base = (uintptr_t)ffx_image(), fonts = *(const uint32_t *)(get + 16);
    fprintf(f, "# FFXiMain at %p, fonts at %p\n", (void *)base, (void *)fonts);
    int n = 0;
    for (int fi = 0; fi < 18; fi++) {
        uint32_t font = 0, arr = 0;
        if (!rd(fonts + fi * 4, &font, 4) || !font || !rd(font, &arr, 4) || !arr) { fprintf(f, "font %d none\n", fi); continue; }
        fprintf(f, "font %d at %08lx shapes %08lx\n", fi, (unsigned long)font, (unsigned long)arr);
        for (int i = 0; i < 140; i++) {
            uint32_t s = 0; int16_t box[4]; uint32_t head = 0, cnt = 0;
            if (!rd(arr + i * 4, &s, 4) || !s || !rd(s + 0x20, box, 8)) continue;
            rd(s + 0x14, &cnt, 4); rd(s + 0x4, &head, 4);
            fprintf(f, "  c %02x shape %08lx box %d %d %d %d parts %lu", 0x20 + i, (unsigned long)s, box[0], box[1], box[2], box[3], (unsigned long)cnt);
            uint32_t node = head, part = 0; uint8_t skip = 0, pb[0x90]; char name[17] = { 0 };
            for (int pi = 0; pi < 4 && node; pi++) {           /* (the list's node: next at +0, the part at +0x10) */
                if (!rd(node + 0x10, &part, 4) || !rd(node + 0x14, &skip, 1) || !part || !rd(part + 0x40, pb, sizeof pb)) break;
                rd(part + 0x32, name, 16);
                for (int k = 0; k < 16; k++) if (name[k] && (name[k] < 32 || name[k] > 126)) name[k] = '.';
                const float *v = (const float *)(pb + 0x10);   /* (+0x50: four vertices of 7 floats; u, v at 5 and 6) */
                fprintf(f, " | part %08lx skip %d tex \"%s\" uv %.4f %.4f %.4f %.4f offs %d %d %d %d", (unsigned long)part, skip, name,
                        v[5], v[6], v[3 * 7 + 5], v[3 * 7 + 6], ((const int16_t *)(pb + 0x80))[0], ((const int16_t *)(pb + 0x80))[1],
                        ((const int16_t *)(pb + 0x80))[2], ((const int16_t *)(pb + 0x80))[3]);
                if (!rd(node, &node, 4)) break;
            }
            fputc('\n', f); n++;
        }
    }
    fclose(f);
    return n;
}
EXPORT int xh_textlog(const char *path) {
    if (g_textf) { fclose(g_textf); g_textf = NULL; g_textf_cap = 0; }
    if (path && path[0]) g_textf = fopen(path, "w");
    return path && path[0] && !g_textf ? -1 : 0;
}

/* for replay_cap.exe: a draw it does not make again (from a vertex buffer, or untransformed) still ends a run */
EXPORT void xh_debug_other(void) { if (g_dev) FLUSH(g_dev); }

/* log every draw that uses the sheet for the next `frames` frames */
EXPORT int xh_log(const char *path, int frames) {
    if (g_log) fclose(g_log);
    snprintf(g_log_path, sizeof g_log_path, "%s", path);
    g_log = fopen(g_log_path, "w");
    g_log_frames = frames;
    return g_log ? 0 : -1;
}

/* out[11]: sheet found, swaps, draws with the HD sheet, textures checked, rejected, render target full, back buffer
 * width, frames, draws nudged, names laid out, glyphs laid out */
EXPORT void xh_stats(double *out) {
    out[0] = g_font != NULL; out[1] = g_stats_swaps; out[2] = g_stats_draws; out[3] = g_stats_checked;
    out[4] = g_stats_rejected; out[5] = g_rt_full; out[6] = g_bb_w; out[7] = g_frame; out[8] = g_stats_nudged;
    out[9] = g_stats_runs; out[10] = g_stats_glyphs;
}
