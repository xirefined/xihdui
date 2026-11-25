/* window titles as other words; the Target window's distance (a piece of hdui.c, included by it) */
/* The network window's title ("Network", its letters from the title sheet) as another word: the word's letters, in
 * the font's own spacing, centred where the game centred its own. Returns the run's new length. */
static int g_net_retitled;                       /* the run being drawn is the network window's title, retitled */
static int net_retitle(int n) {
    static const char game[] = "Network";
    g_net_retitled = 0;
    if (n != 7 || !net_area(g_run[0].v)) return n;
    for (int i = 0; i < n; i++) if (g_run[i].g < 0 || g_gl[g_run[i].g].set != SET_TITLE || g_gl[g_run[i].g].cp != (unsigned char)game[i]) return n;
    const elem_t *f = &g_run[0], *l = &g_run[n - 1];
    int r0[4]; rect_of(f->v, r0);
    float sx = (f->v[1].x - f->v[0].x) / r0[2], sy = (f->v[2].y - f->v[0].y) / r0[3];
    float gl = ink_left(f), gr = ink_left(l) + g_gl[l->g].cw * sx, bl = f->bl;
    /* how much the game's word is closer set than the font sets it, per gap: the new word is set as close */
    float es = sx * g_size[STYLE_MENU], k = 1.0f / g_R, nat = 0;
    for (int i = 0; i + 1 < n; i++) nat += g_gl[g_run[i].g].adv * es;
    nat += (g_gl[l->g].is[2] - g_gl[l->g].ox) * k * es + g_gl[f->g].ox * k * es;
    g_title_extra = ((gr - gl) - nat) / (n - 1);
    vtx_t tm = f->v[0];
    release_run(n);
    int m = 0; float pen = 0;
    int gn = g_titlecp['n'];                     /* the title's 'n': a space is half its width */
    float space = gn >= 0 ? g_gl[gn].cw * sx * 0.55f : 0;
    for (const char *c = net_dist() ? "Distance" : g_net_title; *c && m < MAXRUN; c++) {
        if (*c == ' ') { pen += space > 0 ? space : 3.0f; continue; }
        int gi = (unsigned char)*c < 128 ? g_titlecp[(unsigned char)*c] : -1;
        if (gi < 0) continue;
        const glyph_t *G = &g_gl[gi];
        if (G->cw <= 0 && gn >= 0) G = &g_gl[gn];   /* (no cell of the game's: placed as an 'n' would be) */
        elem_t *e = &g_run[m++];
        e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
        float x0 = pen, x1 = pen + G->cw * sx, y0 = bl - G->base * sy, y1 = y0 + G->ch * sy;
        float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, v0 = G->cy / 256.0f, v1 = (G->cy + G->ch) / 256.0f;
        e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = v0;
        e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = v0;
        e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = v1;
        e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = v1;
        pen = x1;
    }
    g_retitled = m > 0; g_title_cx = (gl + gr) * 0.5f; g_net_retitled = m > 0;
    return m;
}

/* the Target window's title ("Target", the title sheet's letters) */
static int target_title(int n) {
    static const char game[] = "Target";
    if (n != 6) return 0;
    for (int i = 0; i < n; i++) if (g_run[i].g < 0 || g_gl[g_run[i].g].set != SET_TITLE || g_gl[g_run[i].g].cp != (unsigned char)game[i]) return 0;
    return 1;
}
/* The text for the distance row (g_tt_text) as a run of set 0's letters, as the game draws them in its
 * menus (each cell at half its size on the sheet, rounded down: a 19 by 23 cell drawn 9 by 11, each letter's a
 * pixel over the one before), size s: its cells end at right, on baseline bl, from the title's vertex tm (its colour
 * the text's). Built right to left, as the game draws a menu's numbers, so it is laid out from its right end.
 * Returns the run's length; *start: its left end. */
static int target_text_build(const char *text, float s, float right, float bl, vtx_t tm, float *start) {
    float pen = right;
    int m = 0, g0 = g_s0cell['0'];               /* (set 0's '0': a space is half its width) */
    for (int c = (int)strlen(text) - 1; c >= 0 && m < MAXRUN; c--) {
        unsigned ch = (unsigned char)text[c];
        if (ch == ' ') { pen -= g0 >= 0 ? (g_gl[g0].cw / 2) * s * 0.5f : 2 * s; continue; }
        if (ch >= 128) continue;                 /* (a letter's cell; else a punctuation mark's: the period) */
        int gi = g_s0cell[ch] >= 0 ? g_s0cell[ch] : g_s0punct[ch];
        if (gi < 0) continue;
        const glyph_t *G = &g_gl[gi];
        elem_t *e = &g_run[m++];
        e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
        float sx = (float)(G->cw / 2) / G->cw * s, sy = (float)(G->ch / 2) / G->ch * s;
        float x1 = pen, x0 = pen - G->cw * sx, y0 = bl - G->base * sy, y1 = y0 + G->ch * sy;
        float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, v0 = G->cy / 256.0f, v1 = (G->cy + G->ch) / 256.0f;
        e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = v0;
        e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = v0;
        e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = v1;
        e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = v1;
        *start = x0;
        pen = x0 + (G->kind == K_CELL ? s : 0);  /* (the game's cells overlap by a pixel: "Olden" in the same window;
                                                  * a period's narrow cell does not; it is centred when laid out) */
    }
    return m;
}
/* that run at the names' size from `left` (where the name starts), or smaller if it would reach past `right` (a long
 * text, the 12 decimals of xirange's test mode, stays inside the window) */
static int target_text_run(float left, float right, float bl, vtx_t tm) {
    DWORD a = g_tt_c >> 24, r = (g_tt_c >> 16) & 255, gg = (g_tt_c >> 8) & 255, b = g_tt_c & 255;
    tm.c = a << 24 | (r >> 1) << 16 | (gg >> 1) << 8 | b >> 1;   /* (the game's text colours: 0x80 is full) */
    float start = right;
    int m = target_text_build(g_tt_text, 1, right, bl, tm, &start);
    if (m && start < left && right > left) m = target_text_build(g_tt_text, (right - left) / (right - start), right, bl, tm, &start);
    for (int i = 0; i < m; i++) for (int k = 0; k < 4; k++) g_run[i].v[k].x += left - start;
    return m;
}
/* "Replace with distance": xirange's distance in the network window, where its numbers were (net_place: the middle
 * below its title line), a size and a half of the names' letters times the numbers' size setting, narrower if it
 * would not fit; fading with the window as the numbers would (netfade) */
static int net_dist_run(vtx_t tm) {
    float ax, ay, wx, wy, room;
    const float *b = nbox();
    if (b && net_place(&ax, &ay, &wx, &wy)) room = b[2] - b[0] - 12;
    else if (g_netnum_frame == g_frame) {          /* (the window not drawn for a while: where the game's numbers are) */
        const float *nb = g_netnum_prev_frame + 1 == g_frame ? g_netnum_prev : g_netnum;
        wx = (nb[0] + nb[2]) * 0.5f; wy = (nb[1] + nb[3]) * 0.5f - 1.2f; room = nb[2] - nb[0] + 24;
    } else return 0;
    DWORD a = (DWORD)((g_xr_c >> 24) * net_alpha()), r = (g_xr_c >> 16) & 255, gg = (g_xr_c >> 8) & 255, bb = g_xr_c & 255;
    tm.c = a << 24 | (r >> 1) << 16 | (gg >> 1) << 8 | bb >> 1;
    float s = 1.5f * g_net_size, start = 0;
    int m = target_text_build(g_xr_text, s, 0, wy + 4.5f * s, tm, &start);
    if (m && -start > room && room > 0) { s *= room / -start; m = target_text_build(g_xr_text, s, 0, wy + 4.5f * s, tm, &start); }
    for (int i = 0; i < m; i++) for (int k = 0; k < 4; k++) g_run[i].v[k].x += wx + start * 0.5f - start;
    return m;
}

/* draw the collected name: laid out with the font's metrics, centred on the game's layout */
static void flush_impl(IDirect3DDevice8 *d);
static void view_hint(IDirect3DDevice8 *d, vtx_t tm);
static void info_letter(IDirect3DDevice8 *d, const vtx_t *q);
/* (not on the name screen for the keyboard: the game does not change the view while a name is typed) */
static int view_wanted(void) { return g_hdart && g_view_on && (g_view_pad || !recent(g_name_frame)); }
