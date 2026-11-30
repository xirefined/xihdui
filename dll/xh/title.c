/* the title and character screens: pictures, the Change View hint, the bottom line (a piece of xh.c, included by it) */
/* The title screen: the game lays it out for a 4:3 screen and stretches that across any other, its pictures with it (the logo a
 * third too wide at 16:9). Its pictures are drawn as they are on a 4:3 screen: as much narrower as the screen is wider, the
 * logo and the words under it about the logo's middle (the menu's), the expansions' banners and the small icons keeping their
 * right edges, a button as wide as before with its ends round. On a 4:3 screen nothing changes. Its letters are xihdui's own,
 * in their font's proportions already. (The same sheet on the character list is drawn as it is: not stretched.) */
static unsigned g_title_frame = ~0u; static float g_logo_cx;
static int title_shape(const vtx_t *q, vtx_t *o) {
    float f = title_stretch(xh_screen_aspect());
    if (fabsf(f - 1) < 0.01f || !g_hdart || !g_tex0) return 0;
    int b = g_bound_repl >= 0 && g_bound_repl < g_nrepl ? g_repl[g_bound_repl].bars : 0, up = recent(g_title_frame);
    float x0 = q[0].x, x1 = q[1].x, w = x1 - x0, h = q[2].y - q[0].y;
    if (b != BARS_LOGO && !up) return 0;
    D3DSURFACE_DESC td;
    if (IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td))) return 0;
    float u = q[0].u * td.Width, tu = (q[1].u - q[0].u) * td.Width, tv = (q[2].v - q[0].v) * td.Height;
    if (tu < 8 || tv < 8 || w < 4 || h < 4) return 0;
    float r = (w / tu) / (h / tv) * xh_canvas_stretch();     /* (how much wider than tall its texels are on the screen) */
    if (b == BARS_LOGO) {
        if (tu > 512 && tv > 256) {
            if (fabsf(r / f - 1) > 0.05f) return 0;          /* (the character list's: not stretched) */
            g_title_frame = g_frame; g_logo_cx = (x0 + x1) * 0.5f;
        } else if (!up || r < 0.5f * (1 + f)) return 0;
        x0 = g_logo_cx + (x0 - g_logo_cx) / f; x1 = g_logo_cx + (x1 - g_logo_cx) / f;
    } else if (b == BARS_TITLEBTN) {                         /* (three pieces: an end, the middle, stretched, an end) */
        /* (only a stretched one: the user agreement's page draws its buttons as they are, their ends narrowed there met the
         * middle in a bright line; the middle, whose width says nothing, as the ends last drawn) */
        static int wide = 1;
        if (tu > 90) wide = r > TITLEBTN_R * 0.5f * (1 + f);
        if (!wide) return 0;
        if (tu > 90 && u < 1) x1 = x0 + w / f;
        else if (tu > 90) x0 = x1 - w / f;
        else { float d = TITLEBTN_END * h * (f - 1) / xh_canvas_stretch(); x0 -= d; x1 += d; }
    } else if ((td.Width == 256 && fabsf(tu - 240) < 1 && fabsf(tv - 48) < 1) ||      /* (a banner: its sheet 256 or 64 tall) */
               (td.Width == 32 && td.Height == 32 && tu > 31 && tv > 31 && fabsf(r / f - 0.945f) < 0.08f) ||    /* (an icon) */
               (b == BARS_TOKEN && fabsf(r / f - 0.945f) < 0.08f))
        x0 = x1 - w / f;
    else return 0;
    memcpy(o, q, 4 * sizeof *o);
    o[0].x = o[2].x = x0; o[1].x = o[3].x = x1;
    return 1;
}

/* The title and character screens' buttons, with the shading even (dpup): the game draws all the buttons' black shadows first,
 * evenly spaced, then each button on whole pixels (so 22, 21, 20 and 20 canvas pixels apart) and its letters. Each shadow
 * stays where the game puts it; each button (and its letters) is moved to sit the same way on its shadow, TSH_OFF of its
 * height up and left of it, the chosen (gold) one TSH_RAISED, so the buttons are as evenly spaced as their shadows and the
 * chosen one stands out. */
static struct { vtx_t v[4]; IDirect3DBaseTexture8 *tex; unsigned frame; } g_tsh[16];
static int g_ntsh;
static struct { float x0, y0, x1, y1, dx, dy, bx0, bx1, wx0, wx1; unsigned frame; } g_trow[8];   /* (each button moved: where it
                                                     * was, how far; bx0, bx1: its ends, moved; wx0, wx1: the game's word on it) */
static struct { float y0, x0, dx; unsigned frame; } g_tword[8];   /* (last frame's: how far each button's word moves to its middle) */
static int g_ntword;
static int g_ntrow;
static void tsh_note(const vtx_t *q) {                         /* a button's shadow, as the game draws it */
    if (g_ntsh && g_tsh[0].frame != g_frame) {
        /* (the frame before, now whole: how far each button's word is from its middle. The game draws a word's letters in no
         * set order, so they are laid out in pieces before the last is drawn; the screen holds still, so the next frame's
         * letters move by it. It moves the game's letters, and xihdui lays its own out on the game's: any letter spacing) */
        g_ntword = 0;
        for (int r = 0; r < g_ntrow && g_ntword < 8; r++)
            if (g_trow[r].bx1 > g_trow[r].bx0 && g_trow[r].wx1 > g_trow[r].wx0)
                g_tword[g_ntword++] = (typeof(g_tword[0])){ g_trow[r].y0, g_trow[r].x0, (g_trow[r].bx0 + g_trow[r].bx1 - g_trow[r].wx0 - g_trow[r].wx1) * 0.5f
                    + TSH_WORD_K * TSH_OFF * (g_trow[r].y1 - g_trow[r].y0), g_tsh[0].frame };   /* (TSH_WORD_K: toward its shadow) */
        g_ntsh = g_ntrow = 0;
    }
    if (g_ntsh >= 16) return;
    memcpy(g_tsh[g_ntsh].v, q, sizeof g_tsh[0].v); g_tsh[g_ntsh].tex = g_bound0; g_tsh[g_ntsh].frame = g_frame; g_ntsh++;
}
/* a button's piece (q): moved onto its shadow (o), as the other pieces of its row were; 0 when it has none */
static int tsh_body(IDirect3DDevice8 *d, const vtx_t *q, vtx_t *o) {
    if (!g_ntsh || g_tsh[0].frame != g_frame) return 0;
    float x0 = fminf(q[0].x, q[1].x), y0 = fminf(q[0].y, q[2].y), w = fabsf(q[1].x - q[0].x), h = fabsf(q[2].y - q[0].y);
    float dx = 0, dy = 0; int row = -1;
    for (int r = 0; r < g_ntrow && row < 0; r++)
        if (g_trow[r].frame == g_frame && fabsf(g_trow[r].y0 - y0) < 0.5f && x0 + w > g_trow[r].x0 && x0 < g_trow[r].x1) row = r;
    if (row < 0) {
        float u0 = fminf(q[0].u, q[1].u), v0 = fminf(q[0].v, q[2].v), crop = fmaxf(1.5f, h * 0.1f), bd = 1e9f;
        int best = -1;
        for (int i = 0; i < g_ntsh; i++) {
            const vtx_t *s = g_tsh[i].v;
            if (g_tsh[i].tex != g_bound0) continue;
            float ex = fminf(s[0].x, s[1].x) - x0, ey = fminf(s[0].y, s[2].y) - y0;
            if (fabsf(fminf(s[0].u, s[1].u) - u0) > 1e-3f || fabsf(fminf(s[0].v, s[2].v) - v0) > 1e-3f ||
                fabsf(fabsf(s[1].x - s[0].x) - w) > crop || fabsf(fabsf(s[2].y - s[0].y) - h) > crop ||
                ex < -0.5f || ey < -0.5f || ex > h * 0.3f || ey > h * 0.3f) continue;
            if (ex * ex + ey * ey < bd) { bd = ex * ex + ey * ey; best = i; }
        }
        if (best < 0 || g_ntrow >= 8) return 0;
        /* (every button the same way on its shadow, the chosen one too: it stands out by a deeper shadow, below, never by
         * moving, so the game turning a hover on and off as the mouse nears an edge changes its colour, nothing jumps) */
        DWORD c = q[0].c;
        int chosen = (c & 255) < ((c >> 16) & 255);                      /* (the chosen button is gold: less blue than red) */
        const vtx_t *s = g_tsh[best].v;
        dx = fminf(s[0].x, s[1].x) - TSH_OFF * h - x0; dy = fminf(s[0].y, s[2].y) - TSH_OFF * h - y0;
        /* (the button: its shadow's pieces, those meeting end to end from the matched one; another button on the same row,
         * Accept and Decline, is apart from it) */
        float rx0 = fminf(s[0].x, s[1].x), rx1 = fmaxf(s[0].x, s[1].x), sy = fminf(s[0].y, s[2].y);
        for (int grew = 1; grew; ) {
            grew = 0;
            for (int i = 0; i < g_ntsh; i++) {
                const vtx_t *t = g_tsh[i].v;
                float tx0 = fminf(t[0].x, t[1].x), tx1 = fmaxf(t[0].x, t[1].x);
                if (fabsf(fminf(t[0].y, t[2].y) - sy) > 0.5f || tx1 < rx0 - 0.5f || tx0 > rx1 + 0.5f) continue;
                if (tx0 < rx0 || tx1 > rx1) { rx0 = fminf(rx0, tx0); rx1 = fmaxf(rx1, tx1); grew = 1; }
            }
        }
        g_trow[g_ntrow] = (typeof(g_trow[0])){ rx0 - h * 0.3f, y0, rx1, y0 + h, dx, dy, 1e9f, -1e9f, 1e9f, -1e9f, g_frame };
        row = g_ntrow++;
        if (chosen && TSH_RAISED > TSH_OFF) {          /* (the deeper shadow: its own shadow again, further down and right) */
            float e = (TSH_RAISED - TSH_OFF) * h;
            blend_t was = blend_set(d, D3DBLEND_INVSRCALPHA);
            for (int i = 0; i < g_ntsh; i++) {
                const vtx_t *t = g_tsh[i].v;
                if (g_tsh[i].tex != g_bound0 || fabsf(fminf(t[0].y, t[2].y) - sy) > 0.5f || fmaxf(t[0].x, t[1].x) < rx0 - 0.5f ||
                    fminf(t[0].x, t[1].x) > rx1 + 0.5f) continue;
                vtx_t v[4]; memcpy(v, t, sizeof v);
                for (int j = 0; j < 4; j++) { v[j].x += e; v[j].y += e; }
                ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, v, sizeof(vtx_t));
            }
            blend_put(d, was);
        }
    } else { dx = g_trow[row].dx; dy = g_trow[row].dy; }
    g_trow[row].bx0 = fminf(g_trow[row].bx0, x0 + dx); g_trow[row].bx1 = fmaxf(g_trow[row].bx1, x0 + w + dx);
    memcpy(o, q, 4 * sizeof *o);
    for (int i = 0; i < 4; i++) { o[i].x += dx; o[i].y += dy; }
    return 1;
}
/* how far a button's word moves to the button's middle (row r): last frame's, from the ink as xihdui laid it out then */
static float tsh_wdx(int r) {
    for (int t = 0; t < g_ntword; t++)
        if (g_frame - g_tword[t].frame <= 2 && fabsf(g_tword[t].y0 - g_trow[r].y0) < 0.5f && fabsf(g_tword[t].x0 - g_trow[r].x0) < 2)
            return fabsf(g_tword[t].dx) < (g_trow[r].y1 - g_trow[r].y0) * 0.4f ? g_tword[t].dx : 0;   /* (a word moves a little, or not) */
    return 0;
}
/* a word on a title button laid out (runs.c): its ink from L to R (its middle x, its baseline y), as drawn; noted on its
 * button, less the move it was given, for the next frame's (its dim copy left out: dim) */
static void tsh_ink(float x, float y, float L, float R, int dim) {
    if (dim || !g_ntrow || g_trow[0].frame != g_frame) return;
    for (int r = 0; r < g_ntrow; r++) {
        if (g_trow[r].frame != g_frame || g_trow[r].bx1 < g_trow[r].bx0) continue;
        float y0 = g_trow[r].y0 + g_trow[r].dy, y1 = g_trow[r].y1 + g_trow[r].dy;
        if (x < g_trow[r].bx0 || x > g_trow[r].bx1 || y < y0 || y > y1 + 2) continue;
        float w = tsh_wdx(r);
        g_trow[r].wx0 = fminf(g_trow[r].wx0, L - w); g_trow[r].wx1 = fmaxf(g_trow[r].wx1, R - w);
        return;
    }
}
/* a letter (or its shadow) on a button that was moved: moved with it */
static int tsh_text(const vtx_t *q, vtx_t *o) {
    if (!g_ntrow || g_trow[0].frame != g_frame || g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_TITLEBTN) return 0;
    float cx = (q[0].x + q[1].x) * 0.5f, cy = (q[0].y + q[2].y) * 0.5f;
    for (int r = 0; r < g_ntrow; r++) {
        if (g_trow[r].frame != g_frame || cx < g_trow[r].x0 || cx > g_trow[r].x1 || cy < g_trow[r].y0 || cy > g_trow[r].y1) continue;
        float wdx = tsh_wdx(r);                                  /* (last frame's move of its word to the middle) */
        memcpy(o, q, 4 * sizeof *o);
        for (int i = 0; i < 4; i++) { o[i].x += g_trow[r].dx + wdx; o[i].y += g_trow[r].dy; }
        return 1;
    }
    return 0;
}

/* The expansions' banners on the title screen: the game draws one for each the account has, in a column, and none for its two
 * free ones, Rhapsodies of Vana'diel (the May 2015 version) and The Voracious Resurgence (August 2020). Those are added under the
 * last (last frame's lowest), as far apart as the rest, when the game's version, as the screen shows it, has them; and the column,
 * longer by them, is moved to the middle of the screen above the bottom line's bar */
static const int BANNER_SINCE[2] = { 30150501, 30200801 };
static struct { unsigned frame; float prev, top, low, pitch, last_top, last_low; int is_last; } g_bn = { ~0u };
/* a banner the game draws (q): noted, and moved (o; 1 when it is) */
static int banner_move(const vtx_t *q, vtx_t *o) {
    float y = q[0].y, h = q[2].y - q[0].y, w = q[1].x - q[0].x;
    g_bn.is_last = 0;
    if (w < 60 || w < 3 * h) return 0;
    if (g_bn.frame != g_frame) {
        int seen = g_bn.frame != ~0u && g_frame - g_bn.frame <= 2;
        g_bn.last_top = seen ? g_bn.top : -1; g_bn.last_low = seen ? g_bn.low : -1;
        g_bn.frame = g_frame; g_bn.prev = -1; g_bn.top = 1e9f; g_bn.low = -1;
    }
    if (g_bn.prev >= 0 && y - g_bn.prev > h) g_bn.pitch = y - g_bn.prev;
    g_bn.prev = y; g_bn.top = fminf(g_bn.top, y); g_bn.low = fmaxf(g_bn.low, y);
    if (!g_banners) return 0;
    if (g_bn.last_low < 0) {                     /* (its first frame: where the column goes is not known yet; not drawn) */
        memcpy(o, q, 4 * sizeof *o);
        for (int i = 0; i < 4; i++) o[i].x -= 10000;
        return 1;
    }
    g_bn.is_last = fabsf(y - g_bn.last_low) < 0.5f;
    if (!(g_bn.pitch > h && g_bn.pitch < 1.6f * h)) g_bn.pitch = 1.21f * h;
    int more = (g_game_ver >= BANNER_SINCE[0]) + (g_game_ver >= BANNER_SINCE[1]);
    if (!more) return 0;
    float bar = canvas().h - BANNER_BAR, mid = (g_bn.last_top + g_bn.last_low + h + more * g_bn.pitch) * 0.5f;
    memcpy(o, q, 4 * sizeof *o);
    for (int i = 0; i < 4; i++) o[i].y += bar * 0.5f - mid;
    return 1;
}
/* after the game's last banner (q, as drawn): the two more */
static void more_banners(IDirect3DDevice8 *d, const vtx_t *q) {
    if (!g_bn.is_last || g_bn.frame != g_frame) return;
    g_bn.is_last = 0;
    IDirect3DBaseTexture8 *t = NULL;
    for (int i = 0; i < g_nrepl && !t; i++) if (g_repl[i].bars == BARS_BANNER && g_repl[i].extra) t = (IDirect3DBaseTexture8 *)g_repl[i].extra;
    if (!t) return;
    float step = g_bn.pitch;
    DWORD mn = tss(d, D3DTSS_MINFILTER), mg = tss(d, D3DTSS_MAGFILTER), mp = tss(d, D3DTSS_MIPFILTER);
    g_own++;
    IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MINFILTER, D3DTEXF_LINEAR); IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MAGFILTER, D3DTEXF_LINEAR);
    IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MIPFILTER, D3DTEXF_LINEAR);
    ORIG(SetTex_t, V_SETTEX)(d, 0, t);
    for (int k = 0, at = 1; k < 2; k++) {
        if (g_game_ver < BANNER_SINCE[k]) continue;
        vtx_t v[4]; memcpy(v, q, sizeof v);
        for (int i = 0; i < 4; i++) { v[i].y += step * at; v[i].u = i & 1 ? 239.75f / 256 : 0.25f / 256; v[i].v = ((i >> 1 ? 47.75f : 0.25f) + 64 * k) / 128; }
        at++;
        if (v[2].y > canvas().h * 0.95f) break;
        ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, v, sizeof(vtx_t));
    }
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MINFILTER, mn); IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MAGFILTER, mg);
    IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MIPFILTER, mp);
    g_own--;
}

/* the character creator's "Face 7 ..." drawn by the game (no font for its letters: the atlas's set 6 is then the game's own,
 * enlarged): the Change View hint drawn at its first four, once a frame */
static void info_letter(IDirect3DDevice8 *d, const vtx_t *q) {
    static int at; static float lx, ly;
    int gi = find_title(q, SET_INFO);
    if (gi < 0) { at = 0; return; }
    if (at && (fabsf(q[2].y - ly) > 12 || q[0].x < lx - 8 || q[0].x > lx + 8)) at = 0;
    at = g_gl[gi].cp == (unsigned char)"Face"[at] ? at + 1 : g_gl[gi].cp == 'F';
    lx = q[1].x; ly = q[2].y;
    if (at < 4) return;
    at = 0;
    if (g_view_frame == g_frame || !view_wanted()) return;
    g_view_frame = g_frame;
    vtx_t tm = q[0];
    sync(d);
    g_t_layout -= now_ms();
    view_hint(d, tm);
    g_t_layout += now_ms();
}
/* The Change View hint (see g_view_gl), where the PS2 version drew it: below the help line's band, toward the right,
 * "Change View" in the creator's own script (set 6, the colour and opacity of its stats, tm) and the camera's button before it. Two runs of
 * their own: the words, then the key (a "+" of the menu font, drawn as the button, see the run's key) */
static void view_hint(IDirect3DDevice8 *d, vtx_t tm) {
    static const char text[] = "Change View";
    int gc = g_info_cp['C'];
    if (gc < 0 || g_s3plus < 0) return;
    canvas_t cv = canvas();
    if (cv.w <= 0) return;
    const float right = view_right(cv), bl = view_baseline(cv);
    float w = 0;
    for (const char *c = text; *c; c++) {
        int gi = *c == ' ' ? -1 : g_info_cp[(unsigned char)*c];
        w += gi < 0 ? 6 : g_gl[gi].cw - 1;
    }
    float pen = right - w, start = pen; int m = 0;
    for (const char *c = text; *c && m < MAXRUN; c++) {
        int gi = *c == ' ' ? -1 : g_info_cp[(unsigned char)*c];
        if (gi < 0) { pen += 6; continue; }
        const glyph_t *G = &g_gl[gi];
        elem_t *e = &g_run[m++];
        e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
        float x0 = pen, x1 = pen + G->cw, y0 = bl - G->base, y1 = y0 + G->ch;
        float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, v0 = G->cy / 256.0f, v1 = (G->cy + G->ch) / 256.0f;
        e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = v0;
        e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = v0;
        e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = v1;
        e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = v1;
        pen = x1 - 1;
    }
    if (!m) return;
    /* (the game draws the line it follows in its panel's viewport: the whole canvas while the hint is drawn) */
    D3DVIEWPORT8 vp0, vp; IDirect3DDevice8_GetViewport(d, &vp0);
    D3DSURFACE_DESC rd; IDirect3DSurface8 *rt = NULL;
    vp = vp0;
    if (SUCCEEDED(IDirect3DDevice8_GetRenderTarget(d, &rt)) && rt) {
        if (SUCCEEDED(IDirect3DSurface8_GetDesc(rt, &rd))) { vp.X = 0; vp.Y = 0; vp.Width = rd.Width; vp.Height = rd.Height; }
        IDirect3DSurface8_Release(rt);
    }
    g_own++; IDirect3DDevice8_SetViewport(d, &vp); g_own--;
    g_nrun = m; g_run_dir = 0; g_why = "change view hint"; flush_impl(d);
    /* the key: centred on the capitals' middle, its outline 4 left of the words */
    const glyph_t *P = &g_gl[g_s3plus], *C = &g_gl[gc];
    float cy = bl - (C->base - 1) * 0.5f, kw = P->cw * VIEW_KEY_K;
    elem_t *e = &g_run[0];
    e->g = g_s3plus; e->tex = NULL; e->aref = 0;
    float x1 = start - 4, x0 = x1 - kw, y0 = cy - P->ch * 0.5f, y1 = cy + P->ch * 0.5f;
    e->bl = y1;
    e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0;
    e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0;
    e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1;
    e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1;
    /* (the "+"'s own cell on its sheet: a run is measured by its cells, and the next run on the line follows it) */
    float u0 = P->cx / 256.0f, u1 = (P->cx + P->cw) / 256.0f, v0 = P->cy / 256.0f, v1 = (P->cy + P->ch) / 256.0f;
    e->v[0].u = u0; e->v[0].v = v0; e->v[1].u = u1; e->v[1].v = v0; e->v[2].u = u0; e->v[2].v = v1; e->v[3].u = u1; e->v[3].v = v1;
    g_nrun = 1; g_run_dir = 0; g_why = "change view key";
    g_view_key_run = 1; flush_impl(d); g_view_key_run = 0;
    g_own++; IDirect3DDevice8_SetViewport(d, &vp0); g_own--;
}

/* a letter of the Help line (the big font, in the Help window's band, left of the network window): noted, and the
 * line drawn by xihdui at the first of them each frame (returns 1: the game's letter is not drawn) */
static int help_letter(IDirect3DDevice8 *self, const vtx_t *q) {
    const float *b = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
    if (!b || !g_tex0 || IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE) return 0;
    float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
    if (w < 8 || w > 24 || h < 8 || h > 24 || q[0].y < b[1] - 8 || q[2].y > b[3] + 3 || q[0].x < 120 || q[1].x > b[0] + 14) return 0;
    D3DSURFACE_DESC td;
    if (FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) || td.Width < 1024) return 0;   /* (the big font's sheet) */
    if (g_nhf < HMAX) {
        hglyph_t *g = &g_hf[g_nhf++];
        g->off = q[0].x; g->w = w; g->y0 = q[0].y; g->y1 = q[2].y; g->u0 = q[0].u; g->v0 = q[0].v; g->u1 = q[1].u; g->v1 = q[2].v; g->c = q[0].c;
    }
    /* (where its lines start: the left edge the game clips them to. It was learned from the lines seen, a line first seen part
     * scrolled took it left, up to 8 a time, and every line after was drawn cut off there: "elect an item.") */
    if (g_nhf == 1) {
        D3DVIEWPORT8 vp;
        g_own++; int ok = SUCCEEDED(IDirect3DDevice8_GetViewport(self, &vp)); g_own--;
        if (ok && vp.X > 100 && vp.Width > 100 && vp.Width < 1000) {
            if (g_hfull && !isnan(g_hstart) && fabsf(g_hstart - (vp.X - 0.5f)) > 0.01f) g_hstart = vp.X - 0.5f;
            g_hleft = vp.X - 0.5f;
        }
    }
    if (g_hdrawn == g_frame) return 1;
    if (!g_nhs || !g_hfull || isnan(g_hstart)) return 0;   /* (a line not whole yet: the game's, as it draws it) */
    if (big_font() != g_hs_bf || (g_hs_bf && g_tracking[STYLE_BIG] != g_hs_trk)) help_relayout();   /* (the spacing changed) */
    /* The whole line is known: xihdui draws all of it now, under the states the game set for its letters, and scrolls
     * it itself, by the clock (not following the game's own scroll, which is for its narrower window and moves in
     * uneven steps): it holds at its start, glides left at an even speed (55 pixels a second) until its end reaches the window's right
     * edge, holds there, fades out, and starts again, fading in; a line that fits does not move. */
    /* the Help window's right edge: the network window's right edge when the Help window is widened into its place,
     * else its own (just left of the network window) */
    float wr = g_net_window ? b[0] - 2 : b[2];
    /* the line shows where the game's would: from the left edge of the viewport the game clips it to (x 136 in a
     * window from 129.5), to as far in from the window's (widened) right edge */
    D3DVIEWPORT8 vp0, vp1;
    g_own++;
    int have_vp = SUCCEEDED(IDirect3DDevice8_GetViewport(self, &vp0)) && vp0.Width > 100 && vp0.Width < 1000;
    g_own--;
    /* (the game's right edge is a pixel nearer its window's edge than its left: here the right mirrors the left, 6.5
     * in, and half a pixel more for the first letter's ink sitting inside its cell: measured, 27 pixels a side at 4K) */
    float L = have_vp ? (float)vp0.X : g_hstart + g_hs[0].off - 4, R = wr - 7.0f;
    /* its end: the last letter's ink (to the right of its last column: its advance less 4 texels) a pixel inside the
     * right edge, so it is not clipped */
    const hglyph_t *last = &g_hs[g_nhs - 1];
    float ink_r = last->off + big_step(help_code(last), ' ', last->w) - 4.0f * last->w / 32;
    float need = fmaxf(0, g_hstart + ink_r - (R - 1.0f)), d = g_hstart, fade = 1;
    if (need > 0) {
        const double HOLD = 2000, SPEED = 0.055, FADE = 300;  /* ms; canvas pixels a ms (55 a second); ms */
        double since = help_since(), run = need / SPEED, cycle = HOLD + run + HOLD + FADE, tt = fmod(fmax(0, since), cycle);
        d = g_hstart - (float)fmin(need, fmax(0, tt - HOLD) * SPEED);
        if (tt > cycle - FADE) fade = (float)((cycle - tt) / FADE);                       /* fading out */
        else if (since > cycle && tt < FADE) fade = (float)(tt / FADE);                   /* back at the start, fading in */
    }
    HLOG("draw at %.2f, fade %.2f (window %.1f-%.1f)", d, fade, L, R);
    /* the game's viewport, widened to the window's new right edge while the line is drawn (clipped at R below) */
    int vp_set = 0;
    g_own++;
    if (have_vp && vp0.X + vp0.Width < (DWORD)ceilf(R)) {
        vp1 = vp0; vp1.Width = (DWORD)ceilf(R) + 1 - vp0.X;
        vp1.Width = far_edge(canvas().w, vp1.X, vp1.Width);
        vp_set = SUCCEEDED(IDirect3DDevice8_SetViewport(self, &vp1));
    }
    g_own--;
    vtx_t c[4];
    for (int i = 0; i < g_nhs; i++) {
        const hglyph_t *g = &g_hs[i];
        float x0 = d + g->off, x1 = x0 + g->w;
        if (x1 <= L || x0 >= R) continue;
        float cx0 = fmaxf(x0, L), cx1 = fminf(x1, R), du = (g->u1 - g->u0) / g->w;
        for (int k = 0; k < 4; k++) {
            c[k] = q[k];
            c[k].x = k & 1 ? cx1 : cx0; c[k].y = (k & 2 ? g->y1 : g->y0) + big_lift(help_code(g), g->y1 - g->y0); c[k].c = g->c;
            if (fade < 1) {                               /* (the game adds the line onto what is behind: fainter is darker) */
                DWORD cc = c[k].c;
                c[k].c = (cc & 0xff000000) | (DWORD)(((cc >> 16) & 255) * fade) << 16 | (DWORD)(((cc >> 8) & 255) * fade) << 8 | (DWORD)((cc & 255) * fade);
            }
            c[k].u = g->u0 + ((k & 1 ? cx1 : cx0) - x0) * du; c[k].v = k & 2 ? g->v1 : g->v0;
            BIG_INSET(c[k], g);                       /* (half an HD texel inside its cell, as in hk_DPUP) */
        }
        ORIG(DPUP_t, V_DPUP)(self, D3DPT_TRIANGLESTRIP, 2, c, sizeof(vtx_t));
    }
    if (vp_set) { g_own++; IDirect3DDevice8_SetViewport(self, &vp0); g_own--; }
    g_hdrawn = g_frame;
    return 1;
}

/* The title and character screens' bottom line (the big font, along the bar at the bottom): the game draws all of
 * a long line every frame and moves it two pixels a frame as a ticker, looping (made for 30 frames a second: at
 * 120 it races, in whole-pixel steps). With the revamped Help scroll it is drawn as the Help line is: by xihdui, by
 * the clock, from last frame's letters (their text and the game's spacing): from as far in from the bar's left as
 * it ends from its right, holding, gliding at 55 pixels a second, holding at its end, fading out and in again. A
 * line that fits is the game's (it centres it). Returns 1: the game's letter is not drawn. */
#define BAR_MAX 512
static hglyph_t g_bf[2][BAR_MAX]; static int g_nbf[2]; static unsigned g_bf_frame = ~0u; static int g_bfi;
static hglyph_t g_bl[BAR_MAX]; static int g_nbl; static char g_bl_text[BAR_MAX + 1]; static float g_bl_w;
static float g_bl_x0, g_bl_gw;                   /* the line's first letter and its width, as the game laid it out */
static int64_t g_bl_q; static unsigned g_bl_drawn = ~0u;
static const vtx_t *g_big_q;                    /* the big-font letter being drawn, as the game gave it (or NULL) */
/* a big-font letter of the bottom line: in the bar's band, the line's colour, the big font's sheet, out of the game */
static int bar_band(const vtx_t *q) {
    float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
    if (w < 8 || w > 24 || fabsf(w - h) > 0.5f || !at_bar(canvas(), q[0].y, q[2].y)) return 0;
    /* (its letters are grey at half alpha, 80808080, as the menus' titles; the chat log's, whose last rows reach this
     * band too, are at 7f: without this, with the network window not drawn, a chat row was taken for the line) */
    if (q[0].c != 0x80808080) return 0;
    if (g_nbox[2] > g_nbox[0] || !g_tex0 || IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE) return 0;   /* (no network window: not in the game) */
    D3DSURFACE_DESC td;
    return SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width == 2048 && td.Height == 4096;
}
/* at a frame's first letter of the line (before it is placed: hk_DPUP centres a line that fits by it), the line
 * made from last frame's letters */
static void bar_new_frame(void) {
    if (g_bf_frame != g_frame) {                        /* a new frame: last frame's letters make the line */
        g_bfi ^= 1; g_nbf[g_bfi] = 0; g_bf_frame = g_frame;
        const hglyph_t *L = g_bf[g_bfi ^ 1]; int n = g_nbf[g_bfi ^ 1];
        if (n >= 2) {
            static hglyph_t s[BAR_MAX]; memcpy(s, L, n * sizeof *s);
            for (int i = 1; i < n; i++) { hglyph_t t = s[i]; int j = i - 1; while (j >= 0 && s[j].off > t.off) { s[j + 1] = s[j]; j--; } s[j + 1] = t; }
            int m = n;                                  /* (two copies, the loop wrapping: one) */
            if (!(n & 1)) {
                int same = 1;
                for (int i = 0; i < n / 2 && same; i++) same = help_code(&s[i]) == help_code(&s[i + n / 2]);
                if (same) m = n / 2;
            }
            char text[BAR_MAX + 1];                     /* ('?': the empty cells the game puts between copies) */
            for (int i = 0; i < m; i++) { int c = help_code(&s[i]); text[i] = (char)(c >= 32 && c < 127 ? c : '?'); }
            text[m] = 0;
            /* (a copy starts anywhere in the loop: the line's first letter is the one after the empty cells) */
            int st = 0;
            for (int i = 0; i < m; i++) if (text[i] != '?' && text[(i + m - 1) % m] == '?') { st = i; break; }
            char rot[BAR_MAX + 1]; for (int i = 0; i < m; i++) rot[i] = text[(i + st) % m]; rot[m] = 0;
            int e = m; while (e > 0 && (rot[e - 1] == '?' || rot[e - 1] == ' ')) e--;   /* (the gap before the next copy) */
            rot[e] = 0;
            if (strcmp(rot, g_bl_text)) { memcpy(g_bl_text, rot, e + 1); g_bl_q = now_ticks(); }
            /* (its letters in a row: from the second copy where the loop wraps; with one copy drawn, what wraps is
             * only the empty cells, left off) */
            float x0 = s[st].off;
            g_nbl = 0;
            for (int i = 0; i < e; i++) {
                hglyph_t g = m < n ? s[st + i] : s[(st + i) % m]; g.off -= x0;
                g_bl[g_nbl++] = g;
            }
            g_bl_x0 = x0; g_bl_gw = g_nbl ? g_bl[g_nbl - 1].off + help_adv(help_code(&g_bl[g_nbl - 1]), g_bl[g_nbl - 1].w) : 0;
            if (big_font())                             /* (the font's spacing: each from the one before) */
                for (int i = 1; i < g_nbl; i++) g_bl[i].off = g_bl[i - 1].off + big_step(help_code(&g_bl[i - 1]), help_code(&g_bl[i]), g_bl[i - 1].w);
            g_bl_w = g_nbl ? g_bl[g_nbl - 1].off + big_step(help_code(&g_bl[g_nbl - 1]), ' ', g_bl[g_nbl - 1].w) : 0;
        } else g_nbl = 0;
    }
}
static int bar_letter(IDirect3DDevice8 *self, const vtx_t *q) {
    if (!bar_band(q)) return 0;
    canvas_t cv = canvas();
    float w = q[1].x - q[0].x;
    bar_new_frame();
    if (g_nbf[g_bfi] < BAR_MAX) {
        hglyph_t *g = &g_bf[g_bfi][g_nbf[g_bfi]++];
        g->off = q[0].x; g->w = w; g->y0 = q[0].y; g->y1 = q[2].y; g->u0 = q[0].u; g->v0 = q[0].v; g->u1 = q[1].u; g->v1 = q[2].v; g->c = q[0].c;
    }
    float L = BAR_PAD, room = bar_room(cv), R = L + room;
    /* (a line that fits: the game's, centred; in the font's spacing, moved to the game's centre in hk_DPUP) */
    if (!g_nbl || g_bl_w <= room) return 0;
    if (g_bl_drawn == g_frame) return 1;
    g_bl_drawn = g_frame;
    float d = L, fade = 1;
    {
        float need = g_bl_w - (room - 2.0f);             /* (its last letter's ink a little inside the right end, not cut) */
        const double HOLD = 2000, SPEED = 0.055, FADE = 300;   /* as the Help line's */
        double since = (double)(now_ticks() - g_bl_q) * 1000.0 / (double)g_qpf.QuadPart;
        double run = need / SPEED, cycle = HOLD + run + HOLD + FADE, tt = fmod(fmax(0, since), cycle);
        d = L - (float)fmin(need, fmax(0, tt - HOLD) * SPEED);
        if (tt > cycle - FADE) fade = (float)((cycle - tt) / FADE);
        else if (since > cycle && tt < FADE) fade = (float)(tt / FADE);
    }
    int add = rs(self, D3DRS_SRCBLEND) == D3DBLEND_ONE;  /* (added: fainter is darker; else by its alpha) */
    vtx_t c[4];
    for (int i = 0; i < g_nbl; i++) {
        const hglyph_t *g = &g_bl[i];
        float x0 = d + g->off, x1 = x0 + g->w;
        if (x1 <= L || x0 >= R) continue;
        float cx0 = fmaxf(x0, L), cx1 = fminf(x1, R), du = (g->u1 - g->u0) / g->w;
        for (int k = 0; k < 4; k++) {
            c[k] = q[k];
            c[k].x = k & 1 ? cx1 : cx0; c[k].y = (k & 2 ? g->y1 : g->y0) + big_lift(help_code(g), g->y1 - g->y0);
            DWORD cc = g->c;
            if (fade < 1) cc = add ? (cc & 0xff000000) | (DWORD)(((cc >> 16) & 255) * fade) << 16 | (DWORD)(((cc >> 8) & 255) * fade) << 8 | (DWORD)((cc & 255) * fade)
                                   : (cc & 0xffffff) | (DWORD)((cc >> 24) * fade) << 24;
            c[k].c = cc;
            c[k].u = g->u0 + ((k & 1 ? cx1 : cx0) - x0) * du; c[k].v = k & 2 ? g->v1 : g->v0;
            BIG_INSET(c[k], g);                       /* (half an HD texel inside its cell, as in hk_DPUP) */
        }
        ORIG(DPUP_t, V_DPUP)(self, D3DPT_TRIANGLESTRIP, 2, c, sizeof(vtx_t));
    }
    return 1;
}

/* the big font's lines being laid out in the font's spacing (see hk_DPUP), one a row: the last letter's place, the
 * game's (gx) and xihdui's (nx), and its code (BIG_ICON: an auto-translate bracket's piece, drawn between letters) */
#define BIG_ICON -1
