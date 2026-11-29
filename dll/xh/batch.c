/* quads drawn together, and the damage numbers drawn last; the states held back while a run is collected (a piece of xh.c, included by it) */
/* --- damage numbers drawn last in the scene ---------------------------------------------------------------------
 * The game draws the damage numbers before the names, so a name drawn after a number covers it where they meet. A
 * damage number's draws are kept (their vertices and the states they are drawn with) and made when the scene ends:
 * when the scene's picture is left for another as large, or at EndScene. The game's effects (a hit's flash, a death)
 * leave it for a small one and come back, before the names: kept through those. */
#define SMALL_RT 512                        /* (the menus' canvas is larger: what comes after the scene) */
static IDirect3DSurface8 *g_def_rt;         /* (compared only) */
static IDirect3DSurface8 *target_now(IDirect3DDevice8 *d) {
    IDirect3DSurface8 *s = NULL;
    if (SUCCEEDED(IDirect3DDevice8_GetRenderTarget(d, &s)) && s) IDirect3DSurface8_Release(s);
    return s;
}
static const D3DRENDERSTATETYPE DEF_RS[] = { D3DRS_ZENABLE, D3DRS_ZWRITEENABLE, D3DRS_ZFUNC, D3DRS_ALPHABLENDENABLE, D3DRS_SRCBLEND,
    D3DRS_DESTBLEND, D3DRS_ALPHATESTENABLE, D3DRS_ALPHAREF, D3DRS_ALPHAFUNC, D3DRS_CULLMODE, D3DRS_FOGENABLE,
    D3DRS_TEXTUREFACTOR };                   /* (the tint: without it a number took the last one's set: grey, olive) */
/* (stage 1: the game colours its damage numbers with it, four times the brightness of their own colour) */
static const D3DTEXTURESTAGESTATETYPE DEF_TSS1[] = { D3DTSS_COLOROP, D3DTSS_COLORARG1, D3DTSS_COLORARG2, D3DTSS_ALPHAOP, D3DTSS_ALPHAARG1, D3DTSS_ALPHAARG2 };
static const D3DTEXTURESTAGESTATETYPE DEF_TSS[] = { D3DTSS_COLOROP, D3DTSS_COLORARG1, D3DTSS_COLORARG2, D3DTSS_ALPHAOP, D3DTSS_ALPHAARG1,
    D3DTSS_ALPHAARG2, D3DTSS_MINFILTER, D3DTSS_MAGFILTER, D3DTSS_MIPFILTER, D3DTSS_ADDRESSU, D3DTSS_ADDRESSV };
#define NDEF_RS (sizeof DEF_RS / sizeof DEF_RS[0])
#define NDEF_TSS (sizeof DEF_TSS / sizeof DEF_TSS[0])
#define NDEF_TSS1 (sizeof DEF_TSS1 / sizeof DEF_TSS1[0])
typedef struct { int first, n; DWORD rs[NDEF_RS], tss[NDEF_TSS], tss1[NDEF_TSS1], fvf; } dgroup_t;
#define DEF_V 6144
static vtx_t g_dv[DEF_V];
static dgroup_t g_dg[96];
static int g_ndv, g_ndg, g_defer;           /* g_defer: the run being drawn is a damage number */
static void states_get(IDirect3DDevice8 *d, dgroup_t *g) {
    for (unsigned i = 0; i < NDEF_RS; i++) IDirect3DDevice8_GetRenderState(d, DEF_RS[i], &g->rs[i]);
    for (unsigned i = 0; i < NDEF_TSS; i++) IDirect3DDevice8_GetTextureStageState(d, 0, DEF_TSS[i], &g->tss[i]);
    for (unsigned i = 0; i < NDEF_TSS1; i++) IDirect3DDevice8_GetTextureStageState(d, 1, DEF_TSS1[i], &g->tss1[i]);
    IDirect3DDevice8_GetVertexShader(d, &g->fvf);
}
static void states_set(IDirect3DDevice8 *d, const dgroup_t *g) {
    for (unsigned i = 0; i < NDEF_RS; i++) ORIG(SetRS_t, V_SETRS)(d, DEF_RS[i], g->rs[i]);
    for (unsigned i = 0; i < NDEF_TSS; i++) ORIG(SetTSS_t, V_SETTSS)(d, 0, DEF_TSS[i], g->tss[i]);
    for (unsigned i = 0; i < NDEF_TSS1; i++) ORIG(SetTSS_t, V_SETTSS)(d, 1, DEF_TSS1[i], g->tss1[i]);
    ORIG(SetVS_t, V_SETVS)(d, g->fvf);
}
static int defer_batch(IDirect3DDevice8 *d, const batch_t *b) {
    if (g_ndg == (int)(sizeof g_dg / sizeof g_dg[0]) || g_ndv + b->n > DEF_V) return 0;   /* full: drawn now */
    if (!g_ndg) g_def_rt = target_now(d);
    dgroup_t *g = &g_dg[g_ndg++];
    g->first = g_ndv; g->n = b->n;
    memcpy(&g_dv[g_ndv], b->v, b->n * sizeof(vtx_t)); g_ndv += b->n;
    states_get(d, g);
    return 1;
}
/* rt: the target about to be set; NULL at EndScene */
static int defer_leaving(IDirect3DDevice8 *d, IDirect3DSurface8 *rt) {
    if (!g_ndg || target_now(d) != g_def_rt) return 0;
    return !rt || (rt != g_def_rt && surface_width(rt) > SMALL_RT);
}
static void defer_draw(IDirect3DDevice8 *d) {
    if (!g_ndg) return;
    dgroup_t now; states_get(d, &now);
    ORIG(SetTex_t, V_SETTEX)(d, 0, (IDirect3DBaseTexture8 *)g_atlas);
    /* (drawn after the names, a number is still behind a name nearer the camera than its target: the names write
     * depth. So it is drawn over everything, unless names are kept behind walls as in the game (top 0), where it
     * keeps the game's depth test) */
    for (int i = 0; i < g_ndg; i++) {
        states_set(d, &g_dg[i]);               /* (stage 1 as flush left it: on only for what it colours) */
        if (g_on_top) ORIG(SetRS_t, V_SETRS)(d, D3DRS_ZFUNC, D3DCMP_ALWAYS);
        ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLELIST, g_dg[i].n / 3, &g_dv[g_dg[i].first], sizeof(vtx_t));
    }
    states_set(d, &now);
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    g_ndg = g_ndv = 0;
}
static void draw_batch(IDirect3DDevice8 *d, batch_t *b) {
    if (!b->n) return;
    if (g_on_top == 1 && !g_canvas_pass && nudge(d, (uint8_t *)b->v, b->n, sizeof(vtx_t))) g_stats_nudged++;
    if (!(g_defer && g_atlas && defer_batch(d, b))) ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLELIST, b->n / 3, b->v, sizeof(vtx_t));
    b->n = 0;
}
static void draw_quad(IDirect3DDevice8 *d, float x0, float y0, float x1, float y1, float u0, float v0, float u1, float v1, const vtx_t *src) {
    batch_t *b = &g_batch;                              /* (never called with a batch pending) */
    b->n = 0;
    add_quad(b, x0, y0, x1, y1, u0, v0, u1, v1, src);
    draw_batch(d, b);
}

/* --- an icon kept inside its own cell of the HD picture ------------------------------------------------------------
 * The game draws an icon beside a name at a fraction of a pixel, and smoothing at the quad's edge then reads the cell
 * beside it on the sheet (the nameplate's "?" took a dark line from the Windurst crest next to it). Each side whose
 * strip of the cell is see-through moves in by as far as smoothing reaches at the size it is drawn: half a texel of
 * the coarser mip level it reads (the mips are 2x2 averages, so a cell's edge stays its own at every level). The quad
 * moves in with it, so the picture keeps its size and place; a side painted up to its edge is left as it was. */
#define CELL_SEEN 64
typedef struct { IDirect3DTexture8 *t; int x0, y0, x1, y1; int clear[4]; } cell_edge_t;   /* clear: see-through texels in from the left, right, top, bottom */
static cell_edge_t g_cell_edges[CELL_SEEN];
static unsigned g_ncell_edge;                    /* (forgotten when the HD pictures are loaded again: free_repl) */
/* how many see-through texels lie in from each side of a cell of an A8R8G8B8 picture's level 0 (0s if unreadable) */
static void cell_measure(IDirect3DTexture8 *t, cell_edge_t *e) {
    memset(e->clear, 0, sizeof e->clear);
    D3DSURFACE_DESC dd;
    if (FAILED(IDirect3DTexture8_GetLevelDesc(t, 0, &dd)) || dd.Format != D3DFMT_A8R8G8B8) return;
    if (e->x0 < 0 || e->y0 < 0 || e->x1 > (int)dd.Width || e->y1 > (int)dd.Height || e->x1 - e->x0 < 2 || e->y1 - e->y0 < 2) return;
    D3DLOCKED_RECT lr;
    if (FAILED(IDirect3DTexture8_LockRect(t, 0, &lr, NULL, D3DLOCK_READONLY))) return;
    if (!lr.pBits) { IDirect3DTexture8_UnlockRect(t, 0); return; }
    const uint8_t *b = lr.pBits;
    #define ALPHA(x, y) b[(size_t)(y) * lr.Pitch + (size_t)(x) * 4 + 3]
    int w = e->x1 - e->x0, h = e->y1 - e->y0;
    for (int side = 0; side < 4; side++) {
        int across = side < 2 ? w : h, along = side < 2 ? h : w, k = 0;
        for (; k < across / 2; k++) {
            int lit = 0;
            for (int j = 0; j < along && !lit; j++) {
                int x = side == 0 ? e->x0 + k : side == 1 ? e->x1 - 1 - k : e->x0 + j;
                int y = side == 0 || side == 1 ? e->y0 + j : side == 2 ? e->y0 + k : e->y1 - 1 - k;
                lit = ALPHA(x, y) != 0;
            }
            if (lit) break;
        }
        e->clear[side] = k;
    }
    #undef ALPHA
    IDirect3DTexture8_UnlockRect(t, 0);
}
static const cell_edge_t *cell_edges(IDirect3DTexture8 *t, int x0, int y0, int x1, int y1) {
    for (unsigned i = 0; i < g_ncell_edge && i < CELL_SEEN; i++) {
        cell_edge_t *e = &g_cell_edges[i];
        if (e->t == t && e->x0 == x0 && e->y0 == y0 && e->x1 == x1 && e->y1 == y1) return e;
    }
    cell_edge_t *e = &g_cell_edges[g_ncell_edge++ % CELL_SEEN];
    e->t = t; e->x0 = x0; e->y0 = y0; e->x1 = x1; e->y1 = y1;
    cell_measure(t, e);
    return e;
}
/* q's corners moved in where its cell's edges are see-through (o: the four corners, as q's: top left, top right, bottom
 * left, bottom right); 0 when nothing moves */
static int icon_inset(IDirect3DTexture8 *hd, const vtx_t *q, float dx, vtx_t *o) {
    D3DSURFACE_DESC dd;
    if (FAILED(IDirect3DTexture8_GetLevelDesc(hd, 0, &dd))) return 0;
    float W = (float)dd.Width, H = (float)dd.Height;
    float x0 = q[0].x + dx, x1 = q[1].x + dx, y0 = q[0].y, y1 = q[2].y;
    float u0 = q[0].u, u1 = q[1].u, v0 = q[0].v, v1 = q[2].v;
    if (!(x1 - x0 > 1 && y1 - y0 > 1 && u1 > u0 && v1 > v0)) return 0;        /* (an upright quad, its picture the right way round) */
    /* the cell in the HD picture's texels (the game's cells are whole texels of its own, so whole ones here) */
    int cx0 = (int)floorf(u0 * W + 0.5f), cx1 = (int)floorf(u1 * W + 0.5f), cy0 = (int)floorf(v0 * H + 0.5f), cy1 = (int)floorf(v1 * H + 0.5f);
    const cell_edge_t *e = cell_edges(hd, cx0, cy0, cx1, cy1);
    if (!e->clear[0] && !e->clear[1] && !e->clear[2] && !e->clear[3]) return 0;
    /* how far smoothing reaches, in texels: half a texel of the coarser level of the two it blends (0.5 when it magnifies) */
    float rx = (u1 - u0) * W / (x1 - x0), ry = (v1 - v0) * H / (y1 - y0), r = fmaxf(rx, ry);
    int levels = (int)IDirect3DTexture8_GetLevelCount(hd), L = r > 1 ? (int)floorf(log2f(r)) + 1 : 0;
    if (L > levels - 1) L = levels - 1;
    float reach = L > 0 ? (float)(1 << (L - 1)) : 0.5f;
    float in[4];
    for (int s = 0; s < 4; s++) in[s] = fminf(reach, (float)e->clear[s]);
    u0 += in[0] / W; x0 += in[0] / rx; u1 -= in[1] / W; x1 -= in[1] / rx;
    v0 += in[2] / H; y0 += in[2] / ry; v1 -= in[3] / H; y1 -= in[3] / ry;
    for (int i = 0; i < 4; i++) o[i] = q[i];
    o[0].x = o[2].x = x0; o[1].x = o[3].x = x1; o[0].y = o[1].y = y0; o[2].y = o[3].y = y1;
    o[0].u = o[2].u = u0; o[1].u = o[3].u = u1; o[0].v = o[1].v = v0; o[2].v = o[3].v = v1;
    return 1;
}

/* draw a quad of another texture with the alpha-test reference it was drawn with */
static void draw_icon(IDirect3DDevice8 *d, IDirect3DBaseTexture8 *tex, DWORD aref, const vtx_t *q, float dx, int nudged) {
    DWORD cur = rs(d, D3DRS_ALPHAREF);
    if (cur != aref) ORIG(SetRS_t, V_SETRS)(d, D3DRS_ALPHAREF, aref);
    /* (in the scene, beside a name: its HD picture, smoothly filtered; a sheet of letters is not one) */
    IDirect3DBaseTexture8 *hd = g_on_swap && g_hdart && !g_canvas_pass ? replacement(tex) : NULL;
    if (hd && g_repl_idx >= 0 && g_repl[g_repl_idx].text >= 0) hd = NULL;
    static const D3DTEXTURESTAGESTATETYPE ft[3] = { D3DTSS_MINFILTER, D3DTSS_MAGFILTER, D3DTSS_MIPFILTER };
    DWORD was[3] = { 0 };
    if (hd) for (int i = 0; i < 3; i++) { was[i] = tss(d, ft[i]); ORIG(SetTSS_t, V_SETTSS)(d, 0, ft[i], D3DTEXF_LINEAR); }
    ORIG(SetTex_t, V_SETTEX)(d, 0, hd ? hd : tex);
    vtx_t in[4];                                /* (kept inside its cell: icon_inset) */
    int moved = hd && ICON_EDGE > 0.5f && IDirect3DBaseTexture8_GetType(hd) == D3DRTYPE_TEXTURE && icon_inset((IDirect3DTexture8 *)hd, q, nudged ? dx : 0, in);
    if (moved && nudged) draw_quad(d, in[0].x, in[0].y, in[1].x, in[2].y, in[0].u, in[0].v, in[1].u, in[2].v, q);
    else if (moved) ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, in, sizeof(vtx_t));
    else if (nudged) draw_quad(d, q[0].x + dx, q[0].y, q[1].x + dx, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q);
    else ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, q, sizeof(vtx_t));
    if (hd) for (int i = 0; i < 3; i++) ORIG(SetTSS_t, V_SETTSS)(d, 0, ft[i], was[i]);
    if (cur != aref) ORIG(SetRS_t, V_SETRS)(d, D3DRS_ALPHAREF, cur);
}

static void emit_cand(IDirect3DDevice8 *d) {
    g_have_cand = 0; g_in_flush = 1;
    draw_icon(d, g_cand_tex, g_cand_aref, g_cand, 0, 0);
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    rel(g_cand_tex); g_cand_tex = NULL;
    g_in_flush = 0;
}
/* States the game changes while a run of glyphs is held. Around every menu glyph the game turns alpha blending off
 * and on again and changes the texture addressing, then sets them back before the next glyph; so a change only
 * ends a run if the state is still different when the next glyph comes. Until then it is noted, and a run is
 * always drawn under the states it was collected with (they are put back for the draw, then the game's again). */
typedef struct { char kind; DWORD a, b, old, now; } pend_t;
#define MAXPEND 48
static pend_t g_pend[MAXPEND];
static int g_npend;
static void pend_apply(IDirect3DDevice8 *d, int now) {
    for (int i = 0; i < g_npend; i++) {
        const pend_t *p = &g_pend[i];
        DWORD v = now ? p->now : p->old;
        if (p->kind == 'R') ORIG(SetRS_t, V_SETRS)(d, (D3DRENDERSTATETYPE)p->a, v);
        else if (p->kind == 'S') ORIG(SetTSS_t, V_SETTSS)(d, p->a, (D3DTEXTURESTAGESTATETYPE)p->b, v);
        else ORIG(SetVS_t, V_SETVS)(d, v);
    }
}
/* note a change; 0 when there is no room (then the run is drawn now) */
static int pend_note(char kind, DWORD a, DWORD b, DWORD old, DWORD v) {
    for (int i = 0; i < g_npend; i++)
        if (g_pend[i].kind == kind && g_pend[i].a == a && g_pend[i].b == b) { g_pend[i].now = v; return 1; }
    if (g_npend == MAXPEND) return 0;
    g_pend[g_npend++] = (pend_t){ kind, a, b, old, v };
    return 1;
}
/* every noted state is back to what it was: the run goes on */
static int pend_settled(char *why, size_t n) {
    for (int i = 0; i < g_npend; i++)
        if (g_pend[i].old != g_pend[i].now) {
            if (!(g_log || g_cap)) { snprintf(why, n, "a change of state"); return 0; }   /* (written out only to be shown) */
            snprintf(why, n, "%s %lu%s: %lu -> %lu (since the last glyph)", g_pend[i].kind == 'R' ? "render state" : g_pend[i].kind == 'S' ? "stage state" : "vertex format",
                     (unsigned long)(g_pend[i].kind == 'S' ? g_pend[i].b : g_pend[i].a), g_pend[i].kind == 'S' ? " (stage 0)" : "", (unsigned long)g_pend[i].old, (unsigned long)g_pend[i].now);
            return 0;
        }
    return 1;
}
static void sync(IDirect3DDevice8 *d) {
    char tmp[8];
    int restore = g_npend && !pend_settled(tmp, sizeof tmp);
    if (restore) pend_apply(d, 0);              /* the held run's own states */
    if (g_have_cand) emit_cand(d);
    if (g_nrun) flush(d);
    if (restore) pend_apply(d, 1);              /* and the game's again */
    g_npend = 0;
}
static void release_run(int n) {
    for (int i = 0; i < n; i++) if (g_run[i].tex) { rel(g_run[i].tex); g_run[i].tex = NULL; }
}
