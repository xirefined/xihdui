/* a collected run drawn (a piece of xh.c, included by it) */
static void flush(IDirect3DDevice8 *d) {
    double t = now_ms();
    /* (a macro name taken over from the big font: drawn as the game draws its own macros' names, added by their alpha
     * (SRCALPHA onto ONE); the big font's own states add them whole, and xihdui's passes, shadow and letters, add up white) */
    DWORD ab = 0, sb = 0, db = 0; int over = g_run_bigmacro;
    if (over) {
        ab = rs(d, D3DRS_ALPHABLENDENABLE); sb = rs(d, D3DRS_SRCBLEND); db = rs(d, D3DRS_DESTBLEND);
        g_own++;
        IDirect3DDevice8_SetRenderState(d, D3DRS_ALPHABLENDENABLE, TRUE);
        IDirect3DDevice8_SetRenderState(d, D3DRS_SRCBLEND, D3DBLEND_SRCALPHA);
        IDirect3DDevice8_SetRenderState(d, D3DRS_DESTBLEND, D3DBLEND_ONE);
        g_own--;
    }
    /* stage 1 off while our letters are drawn: the game's text is one texture, but it does not always turn off the
     * second stage a draw before it used. Not for damage numbers, whose colour it is: the picture times the tint, then
     * four times their own colour (as long as it reads no texture of its own) */
    DWORD c1 = D3DTOP_DISABLE, a1 = D3DTOP_DISABLE;
    IDirect3DDevice8_GetTextureStageState(d, 1, D3DTSS_COLOROP, &c1); IDirect3DDevice8_GetTextureStageState(d, 1, D3DTSS_ALPHAOP, &a1);
    int s1 = c1 != D3DTOP_DISABLE || a1 != D3DTOP_DISABLE;
    if (s1 && !g_canvas_pass && g_nrun > 0 && g_run[0].g >= 0 && g_gl[g_run[0].g].set == 1) {
        static const D3DTEXTURESTAGESTATETYPE A[4] = { D3DTSS_COLORARG1, D3DTSS_COLORARG2, D3DTSS_ALPHAARG1, D3DTSS_ALPHAARG2 };
        int reads = 0;
        for (int i = 0; i < 4; i++) { DWORD v = 0; IDirect3DDevice8_GetTextureStageState(d, 1, A[i], &v); if ((v & D3DTA_SELECTMASK) == D3DTA_TEXTURE) reads = 1; }
        if (!reads) s1 = 0;
    }
    if (s1) { ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_COLOROP, D3DTOP_DISABLE); ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_ALPHAOP, D3DTOP_DISABLE); }
    flush_impl(d);
    if (s1) { ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_COLOROP, c1); ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_ALPHAOP, a1); }
    g_run_bigmacro = 0;
    if (over) {
        g_own++;
        IDirect3DDevice8_SetRenderState(d, D3DRS_ALPHABLENDENABLE, ab);
        IDirect3DDevice8_SetRenderState(d, D3DRS_SRCBLEND, sb);
        IDirect3DDevice8_SetRenderState(d, D3DRS_DESTBLEND, db);
        g_own--;
    }
    g_t_layout += now_ms() - t;
}
static int edge_of(int gi) {
    if (gi < 0) return -1;
    if (gi == g_cp0_fslash || (g_cp0_fslash < 0 && gi == g_cp0['/'])) return 10;
    const glyph_t *G = &g_gl[gi];
    return G->set == 0 && G->kind == K_CELL && G->cp >= '0' && G->cp <= '9' ? G->cp - '0' : -1;
}
/* the numbers on the menus as drawn: where the game starts and ends each, its first and last digit and their places */
typedef struct { unsigned frame; float gl, gr, gy; struct { int e; float x, y, sx, sy; } d[2]; } numrun_t;
static numrun_t g_num[16]; static unsigned g_nnum;
/* The Ballista scoreboard (top left in a match): a team crest, the score ("0 -0"), the other team's crest; under them a
 * Petra and its count ("x 0"). The game draws the crests at fixed places and the count low beside its stone; xihdui puts
 * the right crest as far past the score's ink as the left crest ends before it (so the gap stays even whatever the
 * letters' spacing), and the count on the stone's middle. The pieces as drawn this frame (left crest, score, Petra) */
static struct { unsigned frame; float r, y0, y1; } g_crest_l;               /* the left crest: its right edge */
static struct { unsigned frame; float l, r, y0, y1; } g_score;              /* the score's ink: first digit's left, last's right */
static struct { unsigned frame; float x1, y0, y1; } g_petra;                /* the Petra's quad */
/* a canvas quad of the nameplate sheet's crest cells (texels 160-224, 32-64) or the small icon sheet's Petra (64-80, 32-48),
 * by the game's texture (its size) and the cell its UVs take: noted, and the right crest moved; 1 if q was changed */
static int ballista_piece(vtx_t *q) {
    if (!g_canvas_pass || !g_tex0 || (g_font && g_tex0 == g_font) || IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE) return 0;
    D3DSURFACE_DESC td;
    if (FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td))) return 0;
    float u0 = fminf(q[0].u, q[1].u) * td.Width, v0 = fminf(q[0].v, q[2].v) * td.Height;
    float u1 = fmaxf(q[0].u, q[1].u) * td.Width, v1 = fmaxf(q[0].v, q[2].v) * td.Height;
    if (td.Width == 128 && td.Height == 64 && fabsf(u0 - 64) < 0.5f && fabsf(v0 - 32) < 0.5f && fabsf(u1 - 80) < 0.5f && fabsf(v1 - 48) < 0.5f) {
        g_petra.frame = g_frame; g_petra.x1 = q[1].x; g_petra.y0 = q[0].y; g_petra.y1 = q[2].y;
        return 0;
    }
    if (td.Width != 256 || td.Height != 256 || fabsf(v0 - 32) > 0.5f || fabsf(v1 - 64) > 0.5f || fabsf(u1 - u0 - 32) > 0.5f ||
        (fabsf(u0 - 160) > 0.5f && fabsf(u0 - 192) > 0.5f)) return 0;
    if (g_score.frame != g_frame || q[2].y < g_score.y0 || q[0].y > g_score.y1) {   /* (before the score: the left one) */
        g_crest_l.frame = g_frame; g_crest_l.r = q[1].x; g_crest_l.y0 = q[0].y; g_crest_l.y1 = q[2].y;
        return 0;
    }
    /* (after the score, on its line: the right one, wherever the game put it; a long score runs over its place) */
    if (g_crest_l.frame != g_frame || q[0].x <= g_crest_l.r) return 0;
    float dx = g_score.r + (g_score.l - g_crest_l.r) - q[0].x;
    if (fabsf(dx) < 0.01f) return 0;
    for (int i = 0; i < 4; i++) q[i].x += dx;
    return 1;
}
/* how near a digit's ink comes to the slash's middle line (x0, y0)-(x1, y1): side 1 its right edge, 0 its left */
static float slash_gap(const numrun_t *N, int di, int side, float x0, float y0, float x1, float y1) {
    float best = 1e9f, L2 = (x1 - x0) * (x1 - x0) + (y1 - y0) * (y1 - y0);
    for (int r = 0; r < EDGES; r++) {
        int l = g_edge[N->d[di].e].l[r], rr = g_edge[N->d[di].e].r[r];
        if (l > rr) continue;
        float x = N->d[di].x + (side ? rr : l) * N->d[di].sx, y = N->d[di].y + (r + 0.5f) * N->d[di].sy;
        float t = fminf(1, fmaxf(0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2));
        best = fminf(best, hypotf(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)));
    }
    return best;
}
static void flush_impl(IDirect3DDevice8 *d) {
    int n = g_nrun;
    if (!n || g_in_flush) return;
    g_in_flush = 1; g_nrun = 0;
    if (g_log || g_cap) {                       /* the run's text and what ended it */
        char text[MAXRUN + 1]; int k = 0;
        for (int i = 0; i < n; i++) { int g = g_run[g_run_dir < 0 ? n - 1 - i : i].g; text[k++] = g >= 0 && g_gl[g].cp > 31 && g_gl[g].cp < 127 ? (char)g_gl[g].cp : '?'; }
        text[k] = 0;
        if (g_log) fprintf(g_log, "   run \"%s\" (%d) ended by %s\n", text, n, g_why);
        cap("# run \"%s\" (%d) ended by %s\n", text, n, g_why);
    }
    int sorted = g_run_sort;
    if (g_run_sort) {                           /* out of order: by position (insertion sort, runs are short) */
        for (int i = 1; i < n; i++) { elem_t t = g_run[i]; int j = i - 1; while (j >= 0 && g_run[j].v[0].x > t.v[0].x) { g_run[j + 1] = g_run[j]; j--; } g_run[j + 1] = t; }
        g_run_sort = 0;
    }
    if (g_textf && (g_cap || !g_textf_cap)) {        /* (a capture's: from its first frame) */
        int set = -1, unknown = 0;
        float x = 1e9f, y = 1e9f, bl = NAN;
        for (int i = 0; i < n; i++) {
            const elem_t *e = &g_run[i];
            if (e->g >= 0 && set < 0) set = g_gl[e->g].set;
            if (e->g >= 0 && isnan(bl)) bl = e->bl;
            if (e->g < 0 && !e->tex) unknown++;
            x = fminf(x, e->v[0].x); y = fminf(y, e->v[0].y);
        }
        fprintf(g_textf, "f%-4u %-6s x %7.1f y %7.1f baseline %7.1f set %2d  \"", g_frame, g_canvas_pass ? "menu" : "screen", x, y, bl, set);
        for (int i = 0; i < n; i++) {
            const elem_t *e = &g_run[g_run_dir < 0 ? n - 1 - i : i];
            if (e->tex) fputs("[icon]", g_textf);
            else if (e->g < 0) fputc('?', g_textf);
            else put_utf8(g_textf, g_gl[e->g].kind == K_SPACE ? ' ' : (unsigned)g_gl[e->g].cp);
        }
        fputc('"', g_textf);
        if (unknown) {                               /* each ? with its rectangle on the font sheet */
            fputs("   <- ? not recognised:", g_textf);
            for (int i = 0; i < n; i++) {
                const elem_t *e = &g_run[i];
                if (e->g >= 0 || e->tex) continue;
                int r[4]; rect_of(e->v, r);
                fprintf(g_textf, " %d,%d %dx%d", r[0], r[1], r[2], r[3]);
            }
        }
        fputc('\n', g_textf);
    }
    g_why = "";
    if (g_run_dir < 0 && !sorted)               /* menus: drawn right to left; laid out left to right */
        for (int i = 0, j = n - 1; i < j; i++, j--) { elem_t t = g_run[i]; g_run[i] = g_run[j]; g_run[j] = t; }
    /* the hidden network window's title and numbers: in its box, or (the box not drawn: the menus closed, when the game
     * still draws the numbers) the numbers known by their alpha (0x90: no other menu text) in the top right */
    if (g_canvas_pass && !g_net_window && (in_nbox(g_run[0].v, 4) || (net_area(g_run[0].v) && (g_run[0].v[0].c >> 24) == 0x90))) {
        release_run(n); g_run_dir = 0; g_run_sort = 0; g_in_flush = 0; return;
    }
    if (!g_canvas_pass) { g_nm_mid = (g_run[0].v[0].x + g_run[n - 1].v[1].x) * 0.5f; g_nm_z = g_run[0].v[0].z; g_nm_frame = g_frame; }   /* (its stars: star_shape) */
    /* a name the settings hide (in the scene; its icon too): not drawn, neither the game's nor ours */
    if (!g_canvas_pass && (g_hide_all || g_hide_n)) {
        char t[64]; int k = 0, set = -1;
        for (int i = 0; i < n; i++) {
            const elem_t *e = &g_run[i];
            if (e->tex || e->g < 0) continue;
            if (set < 0) set = g_gl[e->g].set;
            unsigned cp = g_gl[e->g].kind == K_SPACE ? ' ' : g_gl[e->g].cp;
            if (k < 63 && cp >= 32 && cp < 127) t[k++] = (char)cp;
        }
        while (k && t[k - 1] == ' ') k--;
        t[k] = 0;
        const char *name = t; while (*name == ' ') name++;
        if (set == 0 && name_hidden(name)) { release_run(n); g_run_dir = 0; g_run_sort = 0; g_in_flush = 0; return; }
    }
    /* the Target window's title: the window it is in (the background drawn just before it, round its middle) noted
     * for the next frame; with the window grown, the distance row drawn after the title, under where the name is */
    int tt = 0; vtx_t tt_v = g_run[0].v[0];
    /* the character creator's "Face 7 Hair B Size M" (set 6): the Change View hint drawn after it, once a frame */
    int vh = g_canvas_pass && n >= 4 && g_run[0].g >= 0 && g_gl[g_run[0].g].set == SET_INFO;
    for (int i = 0; vh && i < 4; i++) vh = g_run[i].g >= 0 && g_gl[g_run[i].g].cp == (unsigned char)"Face"[i];
    vh = vh && view_wanted();
    if (g_canvas_pass && target_title(n)) {
        float cx = (g_run[0].v[0].x + g_run[n - 1].v[1].x) * 0.5f, ty = g_run[0].bl + (g_tw_live ? TROW_H : 0);
        if (g_twc_frame == g_frame && cx > g_twc[0] && cx < g_twc[2] && ty > g_twc[1] - 4 && ty < g_twc[1] + 12) {
            memcpy(g_tw, g_twc, sizeof g_tw); g_tw_frame = g_frame; g_twc_target = 1;
        }
        tt = g_tw_live && g_tt_text[0];
    }
    int netd = 0;                                /* (the network window's title, the distance to draw after it) */
    if (g_canvas_pass && (g_net_title[0] || net_dist())) { n = net_retitle(n); netd = g_net_retitled && net_dist(); }
    if (g_canvas_pass) n = macro_fullname(n);
    int ref = -1;                               /* a sheet cell to measure the name's scale and baseline by */
    for (int i = 0; i < n && ref < 0; i++) if (g_run[i].g >= 0 && g_gl[g_run[i].g].kind == K_CELL) ref = i;
    for (int i = 0; i < n && ref < 0; i++) if (g_run[i].g >= 0 && g_gl[g_run[i].g].kind == K_SMALL) ref = i;
    struct saved s = before_draw(d);
    if (ref < 0) {                              /* only punctuation or spaces: draw them as the game would */
        for (int i = 0; i < n; i++) {
            const vtx_t *q = g_run[i].v;
            if (g_run[i].tex) { draw_icon(d, g_run[i].tex, g_run[i].aref, q, 0, 1); continue; }
            ORIG(SetTex_t, V_SETTEX)(d, 0, g_hdart || !g_font ? (IDirect3DBaseTexture8 *)g_hd : g_font);
            draw_quad(d, q[0].x, q[0].y, q[1].x, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q);
        }
    } else {
        float px[MAXRUN], es[MAXRUN], ey[MAXRUN];        /* each element's pen on screen, and its scale */
        int gd[MAXRUN], foreign = 0;                       /* the glyph drawn for each element */
        unsigned char hid[MAXRUN] = { 0 };                 /* (left out: "the + Key", see g_kp_x0) */
        g_sq_run = 0;
        float base = g_canvas_pass ? layout_menu(n, ref, px, es, ey, gd) : layout_scene(n, ref, px, es, ey, gd);
        /* the distance's period: a pixel of space either side of its ink, the digits after it drawn in to it (the
         * letter spacing, set for words, left it standing apart; and a 1's ink starts well into its advance) */
        for (int i = 0; g_run_centre_dot && i < n; i++) {
            if (gd[i] < 0 || g_gl[gd[i]].cp != '.') continue;
            int l = -1, r = -1;
            for (int j = 0; j < n; j++) {
                if (j == i || gd[j] < 0) continue;
                if (px[j] < px[i] && (l < 0 || px[j] > px[l])) l = j;
                if (px[j] > px[i] && (r < 0 || px[j] < px[r])) r = j;
            }
            if (l < 0 || r < 0 || g_inkl[gd[i]] >= g_inkr[gd[i]] || g_inkl[gd[l]] >= g_inkr[gd[l]] || g_inkl[gd[r]] >= g_inkr[gd[r]]) continue;
            #define INK_L(j) (px[j] + (g_inkl[gd[j]] - g_gl[gd[j]].ox) / g_R * es[j])   /* (the letter's own ink) */
            #define INK_R(j) (px[j] + (g_inkr[gd[j]] - g_gl[gd[j]].ox) / g_R * es[j])
            float out = (INK_L(i) - INK_R(l)) - 1;
            px[i] -= out;
            float in = (INK_L(r) - INK_R(i)) - 1;
            for (int j = 0; j < n; j++) if (j != i && gd[j] >= 0 && px[j] > px[i]) px[j] -= in;
            if (g_net_dist_run) for (int j = 0; j < n; j++) px[j] += (out + in) * 0.5f;   /* (centred as it was) */
            #undef INK_L
            #undef INK_R
        }
        /* (without the art: the game's letters where the game put them, but for the network window's (its options:
         * hidden, renamed, scaled, which xihdui draws) and a hint's button, below) */
        int art_run = g_hdart || (g_canvas_pass && net_area(g_run[0].v));
        /* a number on its own in a round button (the title music's 1-6): its ink on the button's middle (the game's
         * sits left of it, and a little high) */
        /* a key of the software keyboard: its letter's ink on the key's middle (the game's sit where each letter's
         * cell puts them, some well left or right); its shadow (drawn first, a quarter as opaque) two pixels down and
         * right of it, as the game's. The period, comma and quotes stay as high as they sit in a letter: on the
         * middle of a capital there. */
        int keyed = 0;
        if (g_canvas_pass && n == 1 && gd[0] >= 0 && g_gl[g_run[0].g].set == SET_MACRO) {
            const vtx_t *q = g_run[0].v;
            float qx = (q[0].x + q[1].x) * 0.5f, qy = (q[0].y + q[2].y) * 0.5f, bd = 1e9f; const float *bb = NULL;
            for (unsigned i = 0; i < KBALLS && i < g_nkball; i++) {
                if (g_kball_frame[i] != g_frame) continue;
                float d = hypotf(g_kball[i][0] - qx, g_kball[i][1] - qy);
                if (d < 8.0f && d < bd) { bd = d; bb = g_kball[i]; }
            }
            if (bb) {
                /* (KEY_SIZE: the letters against the game's; KEY_DX, KEY_DY: where the middle is, from the key's
                 * picture's middle (the ball sits up and left in its sixteen texels, its shadow below it); KEY_LINE: 0,
                 * each letter's ink on that middle; 1, all on one baseline, a capital's middle there, as typed text) */
                const glyph_t *G = &g_gl[gd[0]]; float k = 1.0f / g_R;
                es[0] *= KEY_SIZE; ey[0] *= KEY_SIZE;
                float sh = (q[0].c >> 24) < 0x50 ? 2.0f : 0, mx = bb[0] + KEY_DX + sh, my = bb[1] + KEY_DY + sh;
                int cp = G->cp, low = cp == '.' || cp == ',' || cp == '\'' || cp == '"';
                int hg = low || KEY_LINE != 0 ? cap_glyph(G->set) : -1;
                px[0] = mx - (G->is[2] * 0.5f - G->ox) * k * es[0];
                float own = my + (G->oy - G->is[3] * 0.5f) * k * ey[0], line = own;
                if (hg >= 0) { const glyph_t *H = &g_gl[hg]; line = my + (H->oy - H->is[3] * 0.5f) * k * ey[0]; }
                base = low ? line : own + (line - own) * KEY_LINE;
                keyed = 1;
            }
        }
        if (!keyed && g_canvas_pass && n == 1 && gd[0] >= 0 && g_gl[gd[0]].kind == K_SMALL) {
            const vtx_t *q = g_run[0].v;
            float qx = (q[0].x + q[1].x) * 0.5f, qy = (q[0].y + q[2].y) * 0.5f, bd = 1e9f; const float *bb = NULL;
            for (int i = 0; i < 32; i++) {
                if (g_rbtn_frame[i] != g_frame) continue;
                float d = hypotf(g_rbtn[i][0] - qx, g_rbtn[i][1] - qy);
                if (d < 6.0f && d < bd) { bd = d; bb = g_rbtn[i]; }
            }
            if (bb) {
                const glyph_t *G = &g_gl[gd[0]]; float k = 1.0f / g_R;
                px[0] = bb[0] - (G->is[2] * 0.5f - G->ox) * k * es[0];
                base = bb[1] + (G->oy - G->is[3] * 0.5f) * k * ey[0];
            }
        }
        /* "Secured" beside the title screen's security token: its capitals' middle on the token's (it sat low) */
        if (g_canvas_pass && g_tok_frame == g_frame && gd[0] >= 0 && g_gl[gd[0]].kind == K_SMALL && g_run[0].v[0].x >= g_tok[0] - 2 &&
            g_run[0].v[0].x <= g_tok[0] + 30 && g_run[0].v[0].y < g_tok[3] && g_run[0].v[2].y > g_tok[2]) {
            int hg = cap_glyph(g_gl[gd[0]].set);
            if (hg >= 0) {
                const glyph_t *H = &g_gl[hg]; float k = 1.0f / g_R;
                float mid = base - (H->oy - H->is[3] * 0.5f) * k * ey[0];
                base += g_tok[1] - mid;
            }
        }
        if (g_canvas_pass && n > 1 && gd[0] >= 0 && g_gl[gd[0]].kind == K_SMALL) {
            hint_label_t *L = &g_hlabels[g_nhlabel++ & 15];
            L->x = g_run[0].v[0].x; L->bl = g_run[0].bl; L->base = base; L->frame = g_frame;
        }
        /* the name in a selected bar of the character list: raised with it by the game, so put back down with it */
        if (g_canvas_pass && g_hl_frame == g_frame && g_run[0].v[0].x >= g_hl[0] - 1 && g_run[0].v[0].x <= g_hl[2] &&
            g_run[0].v[0].y >= g_hl[1] - 1.5f && g_run[0].v[2].y <= g_hl[3] + 0.5f) {
            for (int i = 0; i < n; i++) px[i] += 1;
            base += 1;
        }
        /* a slash on its own, between the numbers of a count the game draws as a fraction (33/50 in the item list's
         * title, the 33 raised, the 50 lowered): in the font's own characters, the numbers' font's slash (outlined as
         * they are), at their size (the game's slash is as tall as their cells), centred on the game's, leaning more */
        int fs = g_cp0_fslash >= 0 ? g_cp0_fslash : g_cp0['/'];
        if (g_canvas_pass && g_natural && n == 1 && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL && g_gl[g_run[0].g].cp == '/' && fs >= 0) {
            const vtx_t *q = g_run[0].v; const glyph_t *G = &g_gl[fs], *gs = &g_gl[g_run[0].g];
            float kk = 1.0f / g_R;
            /* where the game's slash is inside its rectangle (its glyph's ink box), and how tall: ours there */
            int rr[4]; rect_of(q, rr);
            float sxq = (q[1].x - q[0].x) / rr[2], syq = (q[2].y - q[0].y) / rr[3];
            float cx = q[0].x + (gs->cx + gs->cw * 0.5f - rr[0]) * sxq, cy = q[0].y + (gs->cy + gs->ch * 0.5f - rr[1]) * syq;
            gd[0] = fs;
            es[0] = ey[0] = (q[2].y - q[0].y) / 23.0f * 1.2f;   /* about the digits' scale: their cells are 23 texels tall */
            /* (a little right of the game's: its numbers, in the font's spacing, sit further right below than above) */
            px[0] = cx + (G->ox - G->is[2] * 0.5f) * kk * es[0] + 0.2f * G->is[3] * kk * ey[0];
            base = cy + (G->oy - G->is[3] * 0.5f) * kk * ey[0];
            /* as far from the upper number's last digit as from the lower one's first, by their shapes (its middle line to their
             * ink; the numbers as last drawn, the game draws the slash before them) */
            const numrun_t *up = NULL, *dn = NULL; int se = edge_of(fs), a = 2, b = EDGES - 3;
            for (int i = 0; i < 16; i++) {
                const numrun_t *N = &g_num[i];
                if (!recent(N->frame)) continue;
                if (fabsf(N->gr - (q[0].x + 4)) < 4 && fabsf(N->gy - (q[0].y - 4)) < 1.5f && (!up || N->frame > up->frame)) up = N;
                if (fabsf(N->gl - (q[0].x + 5)) < 4 && fabsf(N->gy - (q[0].y + 6)) < 1.5f && (!dn || N->frame > dn->frame)) dn = N;
            }
            while (se >= 0 && a < b && g_edge[se].l[a] > g_edge[se].r[a]) a++;
            while (se >= 0 && a < b && g_edge[se].l[b] > g_edge[se].r[b]) b--;
            if (up && dn && se >= 0 && a < b && up->d[1].e >= 0 && dn->d[0].e >= 0)
                for (int it = 0; it < 16; it++) {
                    float ox = px[0] - G->ox * kk * es[0], oy = base - G->oy * kk * ey[0], hh = G->fs[3] * kk * ey[0] / EDGES;
                    float xa = ox + (g_edge[se].l[a] + g_edge[se].r[a]) * 0.5f * kk * es[0], xb = ox + (g_edge[se].l[b] + g_edge[se].r[b]) * 0.5f * kk * es[0];
                    float ya = oy + (a + 0.5f) * hh, yb = oy + (b + 0.5f) * hh;
                    float gu = slash_gap(up, 1, 1, xa, ya, xb, yb), gd2 = slash_gap(dn, 0, 0, xa, ya, xb, yb), mv = (gd2 - gu) * 0.5f;
                    if (fabsf(mv) < 0.005f) break;
                    px[0] += fmaxf(-1, fminf(1, mv));
                }
        }
        /* a colon on its own in a menu: perhaps a hint's (after its key): noted, for the key next frame */
        if (g_canvas_pass && n == 1 && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL && g_gl[g_run[0].g].cp == ':') {
            g_hint_colon_x = ink_left(&g_run[0]); g_hint_colon_bl = g_run[0].bl; g_hint_colon_frame = g_frame;
            /* (a hint's: its key drawn just left of it this frame; then on the middle of its label's capitals, as
             * the key is: the label the game draws a pixel lower than the two) */
            float tb;
            if (g_hint_key_frame == g_frame && g_run[0].v[0].x > g_hint_key_x && g_run[0].v[0].x - g_hint_key_x < 40 &&
                fabsf(g_run[0].bl - g_hint_key_bl) < 3 && hint_label_base(g_run[0].v[1].x, g_run[0].bl, &tb)) {
                int hg = cap_glyph(g_gl[g_run[0].g].set);
                if (hg >= 0 && gd[0] >= 0) {
                    const glyph_t *H = &g_gl[hg], *C = &g_gl[gd[0]]; float k = 1.0f / g_R;
                    float target = tb - (H->oy - H->is[3] * 0.5f) * k * ey[0], mid = base - (C->oy - C->is[3] * 0.5f) * k * ey[0];
                    base += target - mid;
                }
            }
        }
        /* a menu hint's key: a "+" on its own ("+ : Sort", its colon drawn apart), or starting a run with its colon
         * ("+:Settings Management" on the character list). The controller button bound to the same thing (the
         * window's options), as the PS2 version drew it, when one is chosen, centred where the game's "+" is, not
         * leaning; it, or the "+", centred on the colon's middle (the game's "+" sits low) */
        float dy0 = 0, dy1 = 0;                         /* (the key's own move up or down, and its colon's: the rest stay on the line) */
        int with_colon = n >= 2 && g_run[1].g >= 0 && g_gl[g_run[1].g].cp == ':';
        /* (a "+" on its own is a hint's key only with its colon just right of it, on its line, noted last frame: not
         * the quantity's + and - above and below a number in the sell menu, a plus and nothing more) */
        int lone_hint = n == 1 && g_hint_colon_frame + 1 >= g_frame && g_hint_colon_x > g_run[0].v[0].x &&
                        g_hint_colon_x - g_run[0].v[1].x < 40 && fabsf(g_hint_colon_bl - g_run[0].bl) < 3;
        if (g_canvas_pass && !g_view_key_run && (lone_hint || with_colon) && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL && g_gl[g_run[0].g].cp == '+' &&
            (g_gl[g_run[0].g].set == SET_SMALL || g_gl[g_run[0].g].set == SET_SMALL + 1)) {
            int si = g_gl[g_run[0].g].set - SET_SMALL;
            /* (the controller's button; else the keyboard's key, Numpad +, as a keycap; else the game's "+") */
            int pg = g_prompt >= 0 ? g_prompt_gl[si][PROMPT_BUTTON[g_prompt_style][g_prompt]] : g_prompt_key ? g_prompt_gl[si][8] : -1;
            float k = 1.0f / g_R;
            if (pg >= 0) {
                const vtx_t *q = g_run[0].v; const glyph_t *G = &g_gl[pg], *gs = &g_gl[g_run[0].g];
                int rr[4]; rect_of(q, rr);
                float sxq = (q[1].x - q[0].x) / rr[2], cx = q[0].x + (gs->cx + gs->cw * 0.5f - rr[0]) * sxq;
                gd[0] = pg;
                es[0] = ey[0];                          /* (its own shape: never narrowed with a label that is) */
                px[0] = cx + (G->ox - G->is[2] * 0.5f) * k * es[0];
                /* snug against its colon ("(Y): Sort", not "(Y) : Sort"): its outline meeting the colon's, the colon
                 * and the label where the game puts them */
                if (with_colon && gd[1] >= 0)           /* (its colon in the run: where that is drawn) */
                    px[0] = px[1] - g_gl[gd[1]].ox * k * es[1] - (G->is[2] - G->ox) * k * es[0];
                else if (g_hint_colon_frame + 1 >= g_frame && g_hint_colon_x > cx && g_hint_colon_x - cx < 40 && fabsf(g_hint_colon_bl - g_run[0].bl) < 3)
                    px[0] = g_hint_colon_x - (G->is[2] - G->ox) * k * es[0];
            }
            /* on the middle of the text's capitals (an H of the same font; a glyph's middle is its bitmap's: its
             * outline is even round it), and its colon with it, when drawn in the same run */
            int hg = cap_glyph(g_gl[g_run[0].g].set);
            if (hg >= 0) {
                const glyph_t *H = &g_gl[hg], *G = &g_gl[gd[0]];
                float hm = (H->oy - H->is[3] * 0.5f) * k;
                /* (its colon apart, "+ : Sort": the label's own baseline, which the game puts a pixel lower) */
                float tb;
                float lift = !with_colon && hint_label_base(g_hint_colon_x + 4, g_run[0].bl, &tb) ? tb - base : 0;
                dy0 = ((G->oy - G->is[3] * 0.5f) * k - hm) * ey[0] + lift;
                if (with_colon && gd[1] >= 0) { const glyph_t *C = &g_gl[gd[1]]; dy1 = ((C->oy - C->is[3] * 0.5f) * k - hm) * ey[1]; }
            }
            g_hint_key_x = g_run[0].v[1].x; g_hint_key_bl = g_run[0].bl; g_hint_key_frame = g_frame;
            if (pg >= 0) art_run = 1;
        }
        /* the Change View hint's key (view_hint): the camera's button or key in the "+"'s place, centred on its cell,
         * a little larger than a hint's (beside the creator's larger script) */
        if (g_view_key_run && gd[0] >= 0) {
            int si = g_gl[g_run[0].g].set - SET_SMALL;
            int vg = si >= 0 && si < 2 ? g_view_gl[si][g_view_pad ? g_prompt_style : 3] : -1;
            if (vg >= 0) {
                const glyph_t *G = &g_gl[vg]; const vtx_t *q = g_run[0].v; float k = 1.0f / g_R;
                gd[0] = vg; ey[0] *= VIEW_KEY_K; es[0] = ey[0];
                float cx = (q[0].x + q[1].x) * 0.5f, cy = (q[0].y + q[2].y) * 0.5f;
                px[0] = cx + (G->ox - G->is[2] * 0.5f) * k * es[0];
                dy0 = cy - (base - (G->oy - G->is[3] * 0.5f) * k * ey[0]);
                art_run = 1;
            } else hid[0] = 1;
        }
        /* the character creator's "Press the + Key to": the key in place of "the + Key" (see g_kp_x0) */
        int small_run = g_canvas_pass && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL &&
                        (g_gl[g_run[0].g].set == SET_SMALL || g_gl[g_run[0].g].set == SET_SMALL + 1);
        int kp_recent = g_kp_frame != ~0u && g_kp_frame + 1 >= g_frame;
        if (small_run && n == 4 && run_says(n, "+Key")) g_name_frame = g_frame;
        /* (the title screen's "ver.30261102_1", the game's version: the year, month and day after its 30) */
        if (g_canvas_pass && n >= 12 && g_run[3].g >= 0 && g_gl[g_run[3].g].cp == '.' && g_run[0].g >= 0 && g_gl[g_run[0].g].cp == 'v') {
            int v = 0, i = 4;
            for (; i < 12 && g_run[i].g >= 0 && g_gl[g_run[i].g].cp < 128 && isdigit(g_gl[g_run[i].g].cp); i++) v = v * 10 + g_gl[g_run[i].g].cp - '0';
            if (i == 12) g_game_ver = v;
        }
        /* ("Current Gil": the coin beside it is the Gil item's icon, dpup) */
        if (g_canvas_pass && n == 10 && run_says(n, "CurrentGil")) { g_gil_frame = g_frame; g_gil_x = g_run[0].v[0].x; g_gil_y = g_run[0].v[0].y; }
        if (small_run && g_hdart && n == 4 && run_says(n, "+Key")) {
            int si = g_gl[g_run[0].g].set - SET_SMALL;
            int pg = g_prompt >= 0 ? g_prompt_gl[si][PROMPT_BUTTON[g_prompt_style][g_prompt]] : g_prompt_key ? g_prompt_gl[si][8] : -1;
            g_kp_x0 = g_run[0].v[0].x; g_kp_x1 = g_run[n - 1].v[1].x; g_kp_bl = g_run[0].bl; g_kp_frame = g_frame;
            if (pg >= 0) {
                const glyph_t *G = &g_gl[pg]; float k = 1.0f / g_R;
                /* the letters' spacing as laid out ("Key"), for the word after the key */
                float sp = gd[1] >= 0 && gd[2] >= 0 ? (px[2] - px[1]) - g_gl[gd[1]].adv * es[1] : 0;
                gd[0] = pg; es[0] = ey[0];
                /* after "Press" as drawn, a space of the game's; else where the game's "+" is */
                /* (and on the line's baseline: the game draws "+Key" a pixel above "Press the") */
                if (g_kp_press_frame != ~0u && g_kp_press_frame + 1 >= g_frame) { px[0] = g_kp_press + g_kp_gap + G->ox * k * es[0]; base = g_kp_press_base; }
                int hg = cap_glyph(g_gl[g_run[0].g].set);   /* (on the middle of the text's capitals, as a hint's key) */
                if (hg >= 0) { const glyph_t *H = &g_gl[hg]; dy0 = ((G->oy - G->is[3] * 0.5f) - (H->oy - H->is[3] * 0.5f)) * k * ey[0]; }
                /* then the word: the keyboard's "Key" (the game's), a controller's "button" (letters of the same set,
                 * in the run's place), a space after the key */
                float pen = px[0] + (G->is[2] - G->ox) * k * es[0] + g_kp_gap;
                const char *word = g_prompt >= 0 ? "button" : "key";
                int nw = (int)strlen(word), ok = 1;
                for (int j = 0; j < nw && ok; j++) ok = g_smallcp[si][(unsigned char)word[j]] >= 0;
                if (!ok) { for (int i = 1; i < n; i++) hid[i] = 1; pen -= g_kp_gap; }
                else {
                    float s1 = es[1], y1 = ey[1];
                    for (int j = 0; j < nw; j++) {
                        int i = 1 + j;
                        if (i >= n) { g_run[i] = g_run[n - 1]; hid[i] = 0; }
                        g_run[i].g = gd[i] = g_smallcp[si][(unsigned char)word[j]]; es[i] = s1; ey[i] = y1;
                        px[i] = pen; pen += g_gl[gd[i]].adv * es[i] + sp;
                    }
                    for (int i = 1 + nw; i < n; i++) hid[i] = 1;
                    if (1 + nw > n) n = 1 + nw;
                    pen -= sp;
                }
                /* (the game's colour for the key's words is a yellowish one: the rest of the hint's, white) */
                for (int i = 0; i < n; i++) for (int v = 0; v < 4; v++) g_run[i].v[v].c = (g_run[i].v[v].c & 0xff000000) | 0x808080;
                g_kp_end = pen; g_kp_end_frame = g_frame;
                art_run = 1;
            }
        } else if (small_run && g_hdart && kp_recent && n > 3 && gd[n - 4] >= 0 && gd[n - 1] >= 0 && gd[n - 2] >= 0 && gd[n - 3] >= 0 &&
                   g_gl[gd[n - 1]].cp == 'e' && g_gl[gd[n - 2]].cp == 'h' && g_gl[gd[n - 3]].cp == 't' && fabsf(g_run[0].bl - g_kp_bl) < 3 &&
                   g_run[n - 1].v[1].x <= g_kp_x0 + 0.5f && g_run[n - 1].v[1].x > g_kp_x0 - 12) {
            /* "Press the": without "the"; where "Press" ends as drawn, for the key */
            float k = 1.0f / g_R;
            g_kp_gap = fmaxf(2.0f, g_kp_x0 - g_run[n - 1].v[1].x);
            for (int i = n - 3; i < n; i++) hid[i] = 1;
            const glyph_t *L = &g_gl[gd[n - 4]];
            g_kp_press = px[n - 4] + (L->is[2] - L->ox) * k * es[n - 4]; g_kp_press_base = base; g_kp_press_frame = g_frame;
        } else if (small_run && g_hdart && kp_recent && g_kp_end_frame != ~0u && g_kp_end_frame + 1 >= g_frame && gd[0] >= 0 &&
                   fabsf(g_run[0].bl - g_kp_bl) < 3 && g_run[0].v[0].x >= g_kp_x1 - 0.5f && g_run[0].v[0].x < g_kp_x1 + 12) {
            /* "to" after it: as far from the key as the game's from its "Key" */
            float k = 1.0f / g_R; const glyph_t *F = &g_gl[gd[0]];
            float sh = g_kp_end + (g_run[0].v[0].x - g_kp_x1) - (px[0] - F->ox * k * es[0]);
            for (int i = 0; i < n; i++) px[i] += sh;
        }
        if (!art_run) {                               /* (as the game drew them: its vertices, its states) */
            after_draw(d, s); memset(&s, 0, sizeof s);
            /* (the Help window's title, the network window hidden: moved as far as its window grew, as in layout_menu) */
            float dx = 0;
            const float *nb = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
            float gr = g_run[n - 1].v[1].x;
            if (!g_net_window && g_canvas_pass && nb && g_run[0].g >= 0 && g_gl[g_run[0].g].set == SET_TITLE && gr <= nb[0] + 0.5f &&
                gr >= nb[0] - 200 && g_run[0].v[0].y >= nb[1] - 8 && g_run[0].v[0].y <= nb[1] + 8)
                dx = nb[2] - (nb[0] - 2);
            for (int i = 0; i < n; i++) {
                vtx_t q[4]; memcpy(q, g_run[i].v, sizeof q);
                for (int k = 0; k < 4; k++) q[k].x += dx;
                if (g_run[i].tex) { draw_icon(d, g_run[i].tex, g_run[i].aref, q, 0, 0); continue; }
                ORIG(SetTex_t, V_SETTEX)(d, 0, g_font ? g_font : g_tex0);   /* (the game's font sheet) */
                ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, q, sizeof(vtx_t));
            }
            goto done;
        }
        /* the network panel's numbers (S, R, the %): the only menu text the game draws at alpha 0x90, in the top
         * right of the canvas. They can be made smaller (toward their right edge, on their baseline) or hidden. */
        float nl = 1e9f, nr = 0, nt = 1e9f, nb = -1e9f;
        for (int i = 0; i < n; i++) { nl = fminf(nl, g_run[i].v[0].x); nr = fmaxf(nr, g_run[i].v[1].x); nt = fminf(nt, g_run[i].v[0].y); nb = fmaxf(nb, g_run[i].v[2].y); }
        /* (in the window below its title, or, the window not drawn, known by their alpha) */
        if (g_canvas_pass && !g_net_dist_run && net_area(g_run[0].v) && g_gl[g_run[ref].g].set != SET_TITLE &&
            (net_inside(nl, nt, nr, nb, 0.5f) || (g_run[0].v[0].c >> 24) == 0x90))   /* (its title is the title sheet's; the
                                                                                     * distance xihdui draws in it is not a number) */ {
            net_seen(nl, nr, nt, nb);
            float fa = net_alpha();
            if (g_netnum_frame != g_frame) { g_netnum[0] = nl; g_netnum[1] = nt; g_netnum[2] = nr; g_netnum[3] = nb; g_netnum_frame = g_frame; }
            else { g_netnum[0] = fminf(g_netnum[0], nl); g_netnum[1] = fminf(g_netnum[1], nt); g_netnum[2] = fmaxf(g_netnum[2], nr); g_netnum[3] = fmaxf(g_netnum[3], nb); }
            if (net_dist()) netd = 1;                /* (the numbers come every frame, the window shown or not: the
                                                      * distance in their place) */
            if (!net_shown() || fa <= 0) goto done;
            if (fa < 1) for (int i = 0; i < n; i++) for (int v = 0; v < 4; v++) fade_c(&g_run[i].v[v].c, fa);
            float ax, ay, wx, wy;
            if (net_moving() && net_place(&ax, &ay, &wx, &wy)) {
                for (int i = 0; i < n; i++) { px[i] = wx + (px[i] - ax) * g_net_size; es[i] *= g_net_size; ey[i] *= g_net_size; }
                base = wy + (base - ay) * g_net_size;
            }
        }
        for (int i = 0; i < n; i++) if (g_run[i].g < 0) foreign = 1;
        float k = 1.0f / g_R;
        if (g_canvas_pass && n <= 4 && edge_of(gd[0]) >= 0 && edge_of(gd[0]) < 10 && edge_of(gd[n - 1]) >= 0 && edge_of(gd[n - 1]) < 10) {   /* (a number: for a fraction's slash) */
            numrun_t *N = &g_num[g_nnum++ & 15];
            N->frame = g_frame; N->gl = g_run[0].v[0].x; N->gr = g_run[n - 1].v[1].x; N->gy = g_run[0].v[0].y;
            for (int e = 0; e < 2; e++) {
                int i = e ? n - 1 : 0; const glyph_t *G = &g_gl[gd[i]];
                N->d[e].e = edge_of(gd[i]); N->d[e].x = px[i] - G->ox * k * es[i]; N->d[e].y = base - G->oy * k * ey[i];
                N->d[e].sx = k * es[i]; N->d[e].sy = G->fs[3] * k * ey[i] / EDGES;
            }
        }
        /* the Ballista score ("0 -0"): where its ink starts and ends, for the right crest (ballista_piece) */
        if (g_canvas_pass) {
            int dash = -1, d0 = -1, d1 = -1;
            for (int i = 0; i < n; i++) {
                if (gd[i] >= 0 && g_gl[gd[i]].cp == '-' && g_gl[gd[i]].set == 0 && run_digit(run_beside(i, n, -1), n) && run_digit(run_beside(i, n, 1), n)) dash = i;
                if (run_digit(i, n)) { if (d0 < 0) d0 = i; d1 = i; }
            }
            if (dash >= 0) {
                const glyph_t *A = &g_gl[gd[d0]], *B = &g_gl[gd[d1]];
                g_score.frame = g_frame; g_score.y0 = g_run[0].v[0].y; g_score.y1 = g_run[0].v[2].y;
                g_score.l = px[d0] - A->ox * k * es[d0];
                g_score.r = px[d1] - B->ox * k * es[d1] + B->is[2] * k * es[d1];
            }
        }
        /* the Petra's count beside its stone ("x 0", under the score): on the stone's middle (the game sets it low) */
        if (g_canvas_pass && g_petra.frame == g_frame && n >= 2 && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_CELL && g_gl[g_run[0].g].cp == 'x' &&
            g_run[0].v[0].x >= g_petra.x1 - 2 && g_run[0].v[0].x <= g_petra.x1 + 12 && g_run[0].v[2].y > g_petra.y0 && g_run[0].v[0].y < g_petra.y1) {
            int j = run_beside(0, n, 1);
            if (run_digit(j, n) && gd[j] >= 0) {
                const glyph_t *D = &g_gl[gd[j]];
                base += (g_petra.y0 + g_petra.y1) * 0.5f - (base - (D->oy - D->is[3] * 0.5f) * k * ey[j]);
            }
        }
        /* A faint pass of menu text (31: a third) is the shadow under a button label: drawn soft (several faint copies
         * around it), as it was when the whole menu was drawn small and stretched, so the label sits in its button.
         * Text a little less faint (40-5f) is text of its own, shown faint: the equipment menu's empty slots ("Head",
         * 49): drawn sharp, its fill alone (its dark outline, that faint, only smeared it). */
        DWORD a0 = g_run[0].v[0].c >> 24;
        int small = g_run[ref].g >= 0 && g_gl[g_run[ref].g].kind == K_SMALL;
        int on_tab = g_canvas_pass && small && g_gl[g_run[ref].g].set == SET_TITLE && tab_at(ink_left(&g_run[0]), g_run[ref].bl);
        int soft = g_canvas_pass && a0 < 0x40 && small && !(g_sq_run && a0 != 0x31), passes = soft ? 9 : 1;
        int faint = g_canvas_pass && a0 >= 0x40 && a0 < 0x60 && small;
        /* The macro book's buttons: the game draws no shadow under their labels, as it does under the command menu's
         * (a faint copy, 31808080, two pixels right and down): drawn here the same, softly, before the label. Only in
         * a macro button: the same letters on a key (the software keyboard's, Config's keyboard tooltip's "space")
         * have the game's own shadow or none, and a second one under them stood out below the word */
        int shadowed = !soft && g_canvas_pass && g_run[ref].g >= 0 && g_gl[g_run[ref].g].set == SET_MACRO &&
                       mtile_at(g_run[0].v[0].x + 0.5f, (g_run[0].v[0].y + g_run[0].v[2].y) * 0.5f) >= 0;
        if (shadowed) passes = 10;
        /* damage numbers a little nearer than names, so a name never covers the number popping up below it */
        g_nudge_extra = !g_canvas_pass && g_run[ref].g >= 0 && g_gl[g_run[ref].g].set == 1 ? 1.5f : 0.0f;
        g_defer = g_nudge_extra > 0 && !foreign;   /* (drawn after the names: see defer_draw) */
        ORIG(SetTex_t, V_SETTEX)(d, 0, (IDirect3DBaseTexture8 *)g_atlas);
        for (int p = 0; p < passes; p++) {
            int sh = shadowed && p < 9;              /* (the macro book's shadow passes, then its label) */
            float sx0 = soft || sh ? (p % 3 - 1) * 0.7f + (sh ? 2 : 0) : 0, sy0 = soft || sh ? (p / 3 - 1) * 0.7f + (sh ? 2 : 0) : 0;
            for (int layer = faint ? 1 : 0; layer < 2; layer++) {    /* all outlines in one draw, then all fills in another */
                for (int i = 0; i < n; i++) {
                    const elem_t *e = &g_run[i];
                    if (e->g < 0 || hid[i]) continue;
                    const glyph_t *g = &g_gl[gd[i]];
                    if (g->kind == K_SPACE) continue;
                    const uint16_t *sl = layer ? g->fs : g->is;
                    float x0 = px[i] - g->ox * k * es[i] + sx0, y0 = base - g->oy * k * ey[i] + sy0 + (i == 0 ? dy0 : i == 1 ? dy1 : 0);
                    if (g_canvas_pass && g->cp == '+' && g->set == 0) {   /* a plus beside digits ("54 +4"): on their middle */
                        int j = i + 1 < n && gd[i + 1] >= 0 && g_gl[gd[i + 1]].cp < 128 && isdigit(g_gl[gd[i + 1]].cp) ? i + 1 : i && gd[i - 1] >= 0 && g_gl[gd[i - 1]].cp < 128 && isdigit(g_gl[gd[i - 1]].cp) ? i - 1 : -1;
                        if (j >= 0) {
                            const glyph_t *D = &g_gl[gd[j]];
                            y0 += (D->is[3] * 0.5f - D->oy) * k * ey[j] - (g->is[3] * 0.5f - g->oy) * k * ey[i];
                        }
                    }
                    if (g_canvas_pass && g->cp == '-' && g->set == 0) {   /* a dash between digits ("0 -0"): on their middle, halfway between their ink */
                        int a = run_beside(i, n, -1), b = run_beside(i, n, 1);
                        if (run_digit(a, n) && run_digit(b, n) && gd[a] >= 0 && gd[b] >= 0) {
                            const glyph_t *A = &g_gl[gd[a]], *B = &g_gl[gd[b]];
                            float ar = px[a] - A->ox * k * es[a] + A->is[2] * k * es[a], bl = px[b] - B->ox * k * es[b];
                            x0 = (ar + bl) * 0.5f - g->is[2] * k * es[i] * 0.5f + sx0;
                            y0 += (A->is[3] * 0.5f - A->oy) * k * ey[a] - (g->is[3] * 0.5f - g->oy) * k * ey[i];
                        }
                    }
                    if (g_canvas_pass && g->kind == K_SMALL && g->set < 8 && g_flat_desc[g->set] > 0) {
                        float over = (g->is[3] - g->oy) - g_flat_desc[g->set];   /* a round letter's dip below the baseline */
                        if (over > 0 && over <= 4) y0 -= 0.5f * over * k * ey[i];
                    }
                    vtx_t src = e->v[0];
                    if (soft) src.c = (src.c & 0xffffff) | ((a0 / 10) << 24);   /* together, lighter than the game's */
                    if (sh) src.c = 0x00808080 | ((0x31 / 10) << 24);
                    if (on_tab && !layer) src.c = (src.c & 0xffffff) | ((DWORD)(a0 * TAB_OUTLINE) << 24);
                    add_quad(&g_batch, x0, y0, x0 + sl[2] * k * es[i], y0 + sl[3] * k * ey[i],
                             sl[0] / g_aw, sl[1] / g_ah, (sl[0] + sl[2]) / g_aw, (sl[1] + sl[3]) / g_ah, &src);
                    if (layer && p == passes - 1) g_stats_glyphs++;
                }
                draw_batch(d, &g_batch);
            }
        }
        g_nudge_extra = 0; g_defer = 0; g_retitled = 0;
        if (foreign) {                                    /* icons: moved with the name, at its size and their own */
            int nset = g_gl[g_run[ref].g].set < STYLE_MENU ? g_gl[g_run[ref].g].set : 0;
            float isz = g_canvas_pass ? 1 : g_size[nset] * g_icon_size;
            for (int i = 0; i < n; i++) {
                const vtx_t *q = g_run[i].v;
                if (g_run[i].g >= 0) continue;
                float dx = px[i] - q[0].x;
                float iw = g_run[i].tex && !g_canvas_pass ? icon_width(g_run[i].tex, q) : q[1].x - q[0].x;   /* (its picture's shape) */
                if (g_run[i].tex && !g_canvas_pass && (isz != 1 || g_size[nset] != 1 || fabsf(iw - (q[1].x - q[0].x)) > 0.5f)) {   /* (its middle as far over the baseline as the name's size puts it) */
                    vtx_t z[4]; memcpy(z, q, sizeof z);
                    float w = iw * isz, h = (q[2].y - q[0].y) * isz, my = base + ((q[0].y + q[2].y) * 0.5f - base) * g_size[nset];
                    z[0].x = z[2].x = px[i]; z[1].x = z[3].x = px[i] + w; z[0].y = z[1].y = my - h * 0.5f; z[2].y = z[3].y = my + h * 0.5f;
                    draw_icon(d, g_run[i].tex, g_run[i].aref, z, 0, 1); continue;
                }
                if (g_run[i].tex) { draw_icon(d, g_run[i].tex, g_run[i].aref, q, dx, 1); continue; }
                ORIG(SetTex_t, V_SETTEX)(d, 0, (IDirect3DBaseTexture8 *)g_hd);
                draw_quad(d, q[0].x + dx, q[0].y, q[1].x + dx, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q);
            }
        }
        g_stats_runs++;
    }
done:
    cr_note(CR_BIND, g_bound0, 0, 1);
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    after_draw(d, s);
    release_run(n);
    g_run_dir = 0;
    g_in_flush = 0;
    /* the distance row: a run of its own, from where the name starts (5 in from the window's left), on the name's
     * last line's baseline as the game drew it (its letters' tops 12 below the window's top, the baseline 10 below
     * that; a long name's second line 18) before it went up a row, and a pixel lower */
    float tt_bl = g_tw[1] + (g_tw_ny_prev > 0 ? g_tw_ny_prev : 12) + 11;
    if (tt && (g_nrun = target_text_run(g_tw[0] + 5, g_tw[2] - 5, tt_bl, tt_v)) > 0) {
        g_run_dir = -1; g_why = "distance row";
        g_run_centre_dot = 1; flush_impl(d); g_run_centre_dot = 0;
        g_tt_frame = g_frame;
    }
    /* the distance in the network window, once a frame (after its title, or in place of its numbers, which the game
     * draws every frame, the window shown or not): faded with the window as the numbers are (netfade), else always
     * shown; either way it is xihdui's, so xirange draws none of its own */
    if (netd && g_net_dist_frame != g_frame) {
        g_net_dist_frame = g_frame; g_tt_frame = g_frame;
        if (net_alpha() > 0 && (g_nrun = net_dist_run(tt_v)) > 0) {
            g_run_dir = -1; g_why = "distance (network window)";
            g_net_dist_run = g_run_centre_dot = 1; flush_impl(d); g_net_dist_run = g_run_centre_dot = 0;
        }
    }
    if (vh && g_view_frame != g_frame) { g_view_frame = g_frame; view_hint(d, tt_v); }
}
