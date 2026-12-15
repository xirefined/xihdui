/* loading the files, installing, other copies of the DLL (a piece of xh.c, included by it) */
static int load_atlas(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return -2;
    char magic[4]; uint32_t w, h, levels;
    if (fread(magic, 1, 4, f) != 4 || memcmp(magic, "HDN1", 4) || fread(&w, 4, 1, f) != 1 || fread(&h, 4, 1, f) != 1 || fread(&levels, 4, 1, f) != 1 ||
        w < 256 || h < 256 || w > 8192 || h > 8192 || levels == 0 || levels > 14) { fclose(f); return -3; }
    if (FAILED(IDirect3DDevice8_CreateTexture(g_dev, w, h, levels, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &g_hd))) { fclose(f); return -4; }
    for (uint32_t l = 0; l < levels; l++) {
        uint32_t lw = w >> l ? w >> l : 1, lh = h >> l ? h >> l : 1;
        D3DLOCKED_RECT lr;
        if (FAILED(IDirect3DTexture8_LockRect(g_hd, l, &lr, NULL, 0))) { fclose(f); return -5; }
        for (uint32_t y = 0; y < lh; y++) fread((uint8_t *)lr.pBits + y * lr.Pitch, 4, lw, f);
        IDirect3DTexture8_UnlockRect(g_hd, l);
    }
    size_t n = fread(g_ref, 1, sizeof g_ref, f);
    fclose(f);
    return n == sizeof g_ref ? 0 : -6;
}

/* xh_glyphs.bin: the relayout's glyph table, kerning and A8L8 atlas (see tools/fonts/make_glyph_atlas.py) */
static int load_glyphs(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return -12;
    char magic[4]; uint32_t h[5]; float rs2[2];
    if (fread(magic, 1, 4, f) != 4 || memcmp(magic, "HDG4", 4) || fread(h, 4, 5, f) != 5 || fread(rs2, 4, 2, f) != 2 ||
        h[3] > sizeof g_gl / sizeof g_gl[0] || h[4] > sizeof g_kp / sizeof g_kp[0]) { fclose(f); return -13; }
    if (fread(g_gl, sizeof(glyph_t), h[3], f) != h[3] || fread(g_kp, sizeof(kpair_t), h[4], f) != h[4]) { fclose(f); return -13; }
    g_ngl = h[3]; g_nkp = h[4]; g_aw = h[0]; g_ah = h[1]; g_R = rs2[0]; g_space = rs2[1];
    gmemo_clear();
    int sane = h[0] && h[1] && h[0] <= 8192 && h[1] <= 8192 && h[2] && h[2] <= 14 && g_R > 0 && isfinite(g_R) && isfinite(g_space);
    for (int i = 0; i < g_ngl && sane; i++) {
        if (g_gl[i].kind == K_CELL && (g_gl[i].cw <= 0 || g_gl[i].ch <= 0)) sane = 0;
        if (g_gl[i].kind == K_SMALL && g_gl[i].res != 2 && (g_gl[i].cw <= 2 || g_gl[i].ch <= 2)) sane = 0;   /* (res 2: found by codepoint, no cell) */
    }
    if (!sane) { g_ngl = g_nkp = 0; fclose(f); return -13; }
    /* set 0 by codepoint: its own punctuation (no cell) first, then any of its glyphs */
    memset(g_cp0, 0xff, sizeof g_cp0);
    for (int pass = 0; pass < 2; pass++)
        for (int i = 0; i < g_ngl; i++)
            if (g_gl[i].set == 0 && g_gl[i].cp < 128 && g_cp0[g_gl[i].cp] < 0 && (pass || g_gl[i].res == 2)) g_cp0[g_gl[i].cp] = (int16_t)i;
    memset(g_s0cell, 0xff, sizeof g_s0cell); memset(g_s0punct, 0xff, sizeof g_s0punct); memset(g_titlecp, 0xff, sizeof g_titlecp);
    for (int i = g_ngl - 1; i >= 0; i--) {           /* (backwards: the first of each wins, as the searches did) */
        unsigned cp = g_gl[i].cp; if (cp >= 128) continue;
        if (g_gl[i].set == 0 && g_gl[i].kind == K_CELL) g_s0cell[cp] = (int16_t)i;
        if (g_gl[i].set == 0 && g_gl[i].kind == K_PUNCT) g_s0punct[cp] = (int16_t)i;
        if (g_gl[i].set == SET_TITLE) g_titlecp[cp] = (int16_t)i;
    }
    g_cp0_ellipsis = -1;
    for (int i = 0; i < g_ngl; i++) if (g_gl[i].set == 0 && g_gl[i].cp == 0x2026) g_cp0_ellipsis = i;
    g_cp0_fslash = -1;
    for (int i = 0; i < g_ngl; i++) if (g_gl[i].set == 0 && g_gl[i].cp == 0x2044) g_cp0_fslash = i;
    memset(g_prompt_gl, 0xff, sizeof g_prompt_gl);
    for (int i = 0; i < g_ngl; i++)
        if ((g_gl[i].set == SET_SMALL || g_gl[i].set == SET_SMALL + 1) && g_gl[i].cp >= PROMPT_CP && g_gl[i].cp < PROMPT_CP + 8)
            g_prompt_gl[g_gl[i].set - SET_SMALL][g_gl[i].cp - PROMPT_CP] = (int16_t)i;
    for (int i = 0; i < g_ngl; i++)
        if ((g_gl[i].set == SET_SMALL || g_gl[i].set == SET_SMALL + 1) && g_gl[i].cp == PROMPT_KEY_CP)
            g_prompt_gl[g_gl[i].set - SET_SMALL][8] = (int16_t)i;
    memset(g_view_gl, 0xff, sizeof g_view_gl); memset(g_info_cp, 0xff, sizeof g_info_cp); memset(g_smallcp, 0xff, sizeof g_smallcp); g_s3plus = -1;
    for (int i = 0; i < g_ngl; i++) {
        const glyph_t *G = &g_gl[i];
        if ((G->set == SET_SMALL || G->set == SET_SMALL + 1) && G->cp >= VIEW_CP && G->cp < VIEW_CP + 3) g_view_gl[G->set - SET_SMALL][G->cp - VIEW_CP] = (int16_t)i;
        if ((G->set == SET_SMALL || G->set == SET_SMALL + 1) && G->cp == VIEW_KEY_CP) g_view_gl[G->set - SET_SMALL][3] = (int16_t)i;
        if (G->set == SET_INFO && G->kind == K_SMALL && G->res != 2 && G->cp < 128 && G->cw > 0) g_info_cp[G->cp] = (int16_t)i;
        if (G->set == SET_SMALL + 1 && G->kind == K_SMALL && G->res != 2 && G->cp == '+' && G->cw > 0) g_s3plus = i;
        if ((G->set == SET_SMALL || G->set == SET_SMALL + 1) && G->kind == K_SMALL && G->res != 2 && G->cp < 128 && G->cw > 0 &&
            g_smallcp[G->set - SET_SMALL][G->cp] < 0) g_smallcp[G->set - SET_SMALL][G->cp] = (int16_t)i;
    }
    memset(g_apos, 0xff, sizeof g_apos); memset(g_flat_desc, 0, sizeof g_flat_desc);
    for (int c = 0; c < 128; c++) g_m7[c] = -1;  /* set 7's letters by character: the label sheet's (not the text-input grid's) */
    for (int i = 0; i < g_ngl; i++)
        if (g_gl[i].set == SET_MACRO && g_gl[i].cp < 128 && g_gl[i].res != 2 && (g_m7[g_gl[i].cp] < 0 || g_gl[i].cy >= 300)) g_m7[g_gl[i].cp] = (int16_t)i;
    for (int i = 0; i < g_ngl; i++) if (g_gl[i].kind == K_SMALL && g_gl[i].cp == 'h' && g_gl[i].set < 8) g_flat_desc[g_gl[i].set] = (float)g_gl[i].is[3] - g_gl[i].oy;
    for (int i = 0; i < g_ngl; i++) if (g_gl[i].kind == K_SMALL && g_gl[i].cp == '\'' && g_gl[i].set < 8) g_apos[g_gl[i].set] = i;
    if (FAILED(IDirect3DDevice8_CreateTexture(g_dev, h[0], h[1], h[2], 0, D3DFMT_A8L8, D3DPOOL_MANAGED, &g_atlas))) { fclose(f); return -14; }
    for (uint32_t l = 0; l < h[2]; l++) {
        uint32_t lw = h[0] >> l ? h[0] >> l : 1, lh = h[1] >> l ? h[1] >> l : 1;
        D3DLOCKED_RECT lr;
        if (FAILED(IDirect3DTexture8_LockRect(g_atlas, l, &lr, NULL, 0))) { fclose(f); return -15; }
        size_t got = 0;
        for (uint32_t y = 0; y < lh; y++) got += fread((uint8_t *)lr.pBits + y * lr.Pitch, 2, lw, f);
        for (int i = 0; l == 0 && i < g_ngl; i++) {   /* each glyph's ink near its baseline: columns over a quarter */
            const glyph_t *G = &g_gl[i];
            g_inkl[i] = 1; g_inkr[i] = 0;                /* (none) */
            for (int x = 0; x < G->is[2] && G->is[0] + x < (int)lw; x++)
                for (int y = (int)(G->oy * 0.75f); y < G->is[3] && y <= (int)G->oy + 1 && G->is[1] + y < (int)lh; y++) {
                    const uint8_t *px = (const uint8_t *)lr.pBits + (G->is[1] + y) * lr.Pitch + (G->is[0] + x) * 2;
                    if (px[1] > 0x40) { if (g_inkl[i] > g_inkr[i]) g_inkl[i] = (int16_t)x; g_inkr[i] = (int16_t)(x + 1); break; }
                }
        }
        if (l == 0) for (int e = 0; e < 11; e++) for (int r = 0; r < EDGES; r++) { g_edge[e].l[r] = 1; g_edge[e].r[r] = 0; }
        for (int i = 0; l == 0 && i < g_ngl; i++) {
            const glyph_t *G = &g_gl[i]; int e = edge_of(i);
            if (e < 0 || !G->fs[3]) continue;
            for (int y = 0; y < G->fs[3] && G->fs[1] + y < (int)lh; y++) {
                int r = y * EDGES / G->fs[3];
                for (int x = 0; x < G->fs[2] && G->fs[0] + x < (int)lw; x++)
                    if (((const uint8_t *)lr.pBits + (G->fs[1] + y) * lr.Pitch + (G->fs[0] + x) * 2)[1] > 0x40) {
                        if (g_edge[e].l[r] > g_edge[e].r[r]) { g_edge[e].l[r] = (int16_t)x; g_edge[e].r[r] = (int16_t)(x + 1); }
                        if (x < g_edge[e].l[r]) g_edge[e].l[r] = (int16_t)x;
                        if (x + 1 > g_edge[e].r[r]) g_edge[e].r[r] = (int16_t)(x + 1);
                    }
            }
        }
        IDirect3DTexture8_UnlockRect(g_atlas, l);
        if (got != (size_t)lw * lh) { fclose(f); return -16; }
    }
    fclose(f);
    return 0;
}

/* the texture pack's pictures let go, and nothing left pointing at them (stage 0 may still hold one: the device keeps
 * its own reference to it until the next SetTexture) */
static void free_repl(void) {
    for (int i = 0; i < g_nrepl; i++) {
        if (g_repl[i].hd) IDirect3DTexture8_Release(g_repl[i].hd);
        if (g_repl[i].faded) IDirect3DTexture8_Release(g_repl[i].faded);
        if (g_repl[i].extra) IDirect3DTexture8_Release(g_repl[i].extra);
        g_repl[i].hd = g_repl[i].faded = g_repl[i].extra = NULL;
    }
    g_nrepl = 0; g_bound_repl = g_text_set = -1;
    g_ncell_edge = 0;                             /* (the cells' see-through edges were the old pictures') */
}
static void release_textures(void) {
    rcache_release();
    free_repl();
    if (g_hd) { IDirect3DTexture8_Release(g_hd); g_hd = NULL; }
    if (g_atlas) { IDirect3DTexture8_Release(g_atlas); g_atlas = NULL; }
    if (g_prev) { IDirect3DTexture8_Release(g_prev); g_prev = NULL; }
    g_ngl = g_nkp = 0;
}

/* Other xihdui copies in the game: an addon reload that loads a new version leaves the old DLL loaded (pinned: a vtable
 * may still point into it). Each is switched off (xh_active(0), from 0.11.0 on: everything passes straight through,
 * the Window Effect's code given back), so only this copy draws and a reload is as good as a restart. g_old_stuck:
 * how many could not be (from before 0.11.0). */
static int g_old_stuck;
/* fn(module) for every other module loaded that exports `name` (the other xihdui copies). The list of modules is a
 * snapshot, which Windows may refuse while a module is being loaded (ERROR_BAD_LENGTH: Microsoft's advice is to try
 * again); refused, the other copies were left as they were (an old one still drawing beside this one) */
static void each_other_copy(const char *name, void (*fn)(HMODULE m, FARPROC f)) {
    HMODULE self = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)each_other_copy, &self);
    HANDLE sn = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, 0);
    for (int tries = 1; sn == INVALID_HANDLE_VALUE && GetLastError() == ERROR_BAD_LENGTH && tries < 20; tries++) {
        Sleep(1);
        sn = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, 0);
    }
    if (sn == INVALID_HANDLE_VALUE) return;
    MODULEENTRY32 me = { .dwSize = sizeof me };
    for (BOOL ok = Module32First(sn, &me); ok; ok = Module32Next(sn, &me)) {
        FARPROC f = me.hModule == self ? NULL : GetProcAddress(me.hModule, name);
        if (f) fn(me.hModule, f);
    }
    CloseHandle(sn);
}
static void retire_one(HMODULE m, FARPROC f) {
    (void)f;
    void (__cdecl *act)(int) = (void (__cdecl *)(int))(void *)GetProcAddress(m, "xh_active");
    if (act) act(0); else g_old_stuck++;
}
static void retire_others(void) { g_old_stuck = 0; each_other_copy("xh_install", retire_one); }
/* this copy, left in a chain as a pass-through when it was unloaded: out of it now where the hooks above can be
 * asked (a newer copy calls it on the old ones once it is installed: then the hook above is often the newer copy's).
 * Returns how many slots still pass through here. */
int canvas_resplice(int (*held)(int slot));
int canvas_sleep(void);
/* this copy's hook for a vtable slot still in its chain (the canvas's hook for that slot stays under it) */
static int slot_held(int slot) { return slot >= 0 && slot < V_COUNT && g_orig[slot] != NULL; }
EXPORT int xh_resplice(void) {
    if (!g_vtbl || !g_soft) return 0;
    int left = 0;
    for (int i = 0; i < V_COUNT; i++) {
        if (!g_orig[i]) continue;
        if (xh_splice_out(g_vtbl, i, g_hookfn[i], g_orig[i])) { g_left[i] = g_orig[i]; g_orig[i] = NULL; } else left++;
    }
    canvas_sleep();                              /* (another copy is installed: this one's canvas only passes calls on) */
    return left + canvas_resplice(slot_held);
}
/* every other xihdui copy asked to leave the chains it was left in (those from 0.12.8 on: older ones cannot be) */
static void call_int_void(HMODULE m, FARPROC f) { (void)m; ((int (__cdecl *)(void))(void *)f)(); }
static void resplice_others(void) { each_other_copy("xh_resplice", call_int_void); }
/* how many older xihdui copies are still drawing (from before 0.11.0: only a restart stops them) */
EXPORT int xh_old_copies(void) { return g_old_stuck; }

/* dev: the game's IDirect3DDevice8; atlas: xh_sheet.bin; glyphs: xh_glyphs.bin (NULL: no relayout).
 * Returns 0, or a negative error. */
/* the crash report's line on xihdui's own textures */
static void cr_state(char *o, size_t n) {
    int k = snprintf(o, n, "frame %u, stage 0: the game's %p, bound %p; sheet %p, HD sheet %p, atlas %p, preview %p; %d replacements, %d cached:",
                     g_frame, (void *)g_tex0, (void *)g_bound0, (void *)g_font, (void *)g_hd, (void *)g_atlas, (void *)g_prev, g_nrepl, g_nrcache);
    for (int i = 0; i < g_nrcache && k > 0 && (size_t)k < n - 32; i++)
        if (g_rcache[i].idx >= 0) k += snprintf(o + k, n - k, " %p=%d", (void *)g_rcache[i].t, g_rcache[i].idx);
}
/* the crash recorder's files, written now (0 none; 1 the dump, 2 the report): a test */
EXPORT int xh_crashtest(void) { return cr_write(NULL, "test"); }

/* chain.log in the addon's folder, when it is there (made by hand: a trace for looking into a load or unload that
 * goes wrong): at each install and uninstall, every slot xihdui hooks, the vtable's entry, the next in its chain, and
 * the module each is in, appended and flushed at once (a crash right after must not lose it) */
static char g_chainlog[MAX_PATH];
static void chain_log_line(const char *line) {
    if (!g_chainlog[0]) return;
    FILE *f = fopen(g_chainlog, "a");
    if (f) { fputs(line, f); fclose(f); }
}
static void chain_log(const char *what) {
    if (!g_chainlog[0] || !g_vtbl) return;
    FILE *f = fopen(g_chainlog, "a");
    if (!f) return;
    HMODULE self = NULL; char me[MAX_PATH] = "?";
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)chain_log, &self);
    if (self) GetModuleFileNameA(self, me, sizeof me);
    fprintf(f, "%s by %s: frame %u, soft %d, device %p, vtable %p (now %p), thread %lu\n", what, strrchr(me, '\\') ? strrchr(me, '\\') + 1 : me,
            g_frame, g_soft, (void *)g_dev, (void *)g_vtbl, g_dev ? (void *)*(void ***)g_dev : NULL, (unsigned long)GetCurrentThreadId());
    for (int i = 0; i < V_COUNT; i++) {
        if (!g_hookfn[i]) continue;
        void *ps[3] = { g_vtbl[i], g_hookfn[i], g_orig[i] };
        char nm[3][64];
        for (int k = 0; k < 3; k++) {
            HMODULE m = NULL; char b[MAX_PATH] = "-";
            if (ps[k] && GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)ps[k], &m) && m)
                GetModuleFileNameA(m, b, sizeof b);
            const char *t = strrchr(b, '\\'); snprintf(nm[k], sizeof nm[k], "%s", t ? t + 1 : b);
        }
        fprintf(f, "  slot %2d: vtable %p (%s), ours %p (%s), next %p (%s)\n", i, ps[0], nm[0], ps[1], nm[1], ps[2], nm[2]);
    }
    fclose(f);
}

static void settle_others(void);
EXPORT int xh_install(void *dev, const char *atlas, const char *glyphs) {
    unload_settle(); settle_others();            /* (an unload asked for and not yet made: made first) */
    {                                            /* the crash recorder, its files beside the atlas (the addon's folder) */
        char dir[MAX_PATH]; snprintf(dir, sizeof dir, "%s", atlas ? atlas : "");
        char *sl = strrchr(dir, '\\'); if (sl) *sl = 0; else dir[0] = 0;
        cr_install(dir, cr_state);
        char cl[MAX_PATH]; snprintf(cl, sizeof cl, "%s\\chain.log", dir);
        FILE *t = fopen(cl, "rb"); if (t) { fclose(t); snprintf(g_chainlog, sizeof g_chainlog, "%s", cl); } else g_chainlog[0] = 0;
    }
    if (g_dev) return -1;
    /* (no device: Windower's module found none in the game's code, before the game made it or after an update moved it.
     * Refused, said by the addon, rather than the first texture made through NULL) */
    if (!dev) return -7;
    /* stay loaded for the life of the game: a vtable may still point here if something hooked it after us */
    HMODULE self;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN, (LPCSTR)xh_install, &self);
    g_dev = dev;
    int e = load_atlas(atlas);
    if (!e && glyphs) e = load_glyphs(glyphs);
    if (e) { release_textures(); g_dev = NULL; return e; }
    /* (only now: a copy uninstalled whose files then fail to load stays gone, its hooks passing through, for a caller
     * still holding one) */
    int was_gone = g_gone; g_gone = 0;
    retire_others();                               /* (only now: files that fail to load leave the older copy running) */
    IDirect3DSurface8 *s = NULL;
    if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(g_dev, 0, D3DBACKBUFFER_TYPE_MONO, &s)) && s) { g_bb_w = surface_width(s); IDirect3DSurface8_Release(s); }
    if (SUCCEEDED(IDirect3DDevice8_GetRenderTarget(g_dev, &s)) && s) { g_rt_full = surface_width(s) >= g_bb_w; IDirect3DSurface8_Release(s); }
    neg_clear();
    set_tex0(NULL); stage0_reset(NULL); g_font = g_font2 = NULL;
    /* After a soft uninstall our hooks are still in the chain (under another hook): patching again would loop
     * (ours -> theirs -> ours ...). They just start working again. */
    if (g_soft && *(void ***)g_dev == g_vtbl) {
        /* (its canvas, let go of while another copy was installed (xh_resplice): working again first, where its hooks
         * still are, and on top where they were taken out, so this copy's own go above them) */
        int ce = xh_canvas_install(g_dev);
        if (ce && ce != -1) { release_textures(); g_dev = NULL; g_gone = was_gone; return -8; }
        g_soft = 0;
        /* (the slots it left cleanly, spliced out, get its hooks again, on top; the rest are still in their chains) */
        for (int i = 0; i < V_COUNT; i++) if (g_hookfn[i] && !g_orig[i]) patch(i, g_hookfn[i]);
        resplice_others();
        xh_canvas_enable(g_active && g_canvas_on);   /* (xihdui off across a reload: the canvas stays off) */
        wfx_apply(g_active);
        chain_log("install again (soft)");
        return 0;
    }
    g_vtbl = *(void ***)g_dev;
    /* the 4x menu canvas first, so our hooks sit on top of its own and call through to them */
    /* (its Reset hook lets xihdui drop what it holds before a Reset: without it, a held DEFAULT-pool texture would make
     * Reset fail and leave the device lost, so xihdui does not run without it) */
    int ce = xh_canvas_install(g_dev);
    if (ce && ce != -1) { release_textures(); g_dev = NULL; g_gone = was_gone; return -8; }
    xh_canvas_enable(g_active && g_canvas_on);   /* (xihdui off across a reload: the canvas stays off) */
    g_soft = 0;
    patch(V_GETTEX, hk_GetTexture); patch(V_APPLYSB, hk_ApplyStateBlock); patch(V_CAPTURESB, hk_CaptureStateBlock); patch(V_CREATESB, hk_CreateStateBlock); patch(V_SETPS, hk_SetPixelShader);
    patch(V_PRESENT, hk_Present); patch(V_SETRT, hk_SetRenderTarget); patch(V_SETTEX, hk_SetTexture);
    patch(V_DP, hk_DP); patch(V_DIP, hk_DIP); patch(V_DPUP, hk_DPUP); patch(V_DIPUP, hk_DIPUP);
    patch(V_ENDSCENE, hk_EndScene); patch(V_CLEAR, hk_Clear); patch(V_SETXFORM, hk_SetTransform); patch(V_SETVP, hk_SetViewport);
    patch(V_SETRS, hk_SetRenderState); patch(V_SETTSS, hk_SetTextureStageState); patch(V_SETVS, hk_SetVertexShader);
    wfx_apply(g_active);
    resplice_others();
    chain_log("installed");
    return 0;
}

/* Returns 0, or 1 when another hook had been installed on top of ours: then nothing is unhooked (that would cut it
 * out); our hooks and the canvas just pass everything through until the next install. */
EXPORT int xh_uninstall(void) {
    chain_log("uninstall: before");
    cr_uninstall();
    g_tt_frame = ~0u;                              /* (the distance not drawn from now: this copy's frames stop counting
                                                    * once it is unhooked, and xirange asks every copy loaded) */
    if (!g_dev) return -1;
    wfx_apply(0);                                  /* (the game's Window Effect as it was) */
    state_write(0);
    int rebind = g_bound0 != g_tex0, ours = 1;
    /* each slot given back: on top, unpatched; below another hook, spliced out of its chain where that hook's DLL
     * can be asked to (above); else left in it, passing calls through (g_soft) */
    for (int i = 0; i < V_COUNT; i++) {
        if (!g_orig[i]) continue;
        if (g_vtbl[i] == g_hookfn[i]) unpatch(i);
        else if (xh_splice_out(g_vtbl, i, g_hookfn[i], g_orig[i])) { g_left[i] = g_orig[i]; g_orig[i] = NULL; }
        else ours = 0;
    }
    /* the canvas's hooks sit below ours: given back once ours all are (else only switched off, as it stays in the
     * chains ours stay in, to be switched on again by the next install) */
    if (ours) { xh_canvas_uninstall(); g_gone = 1; }
    else { g_soft = 1; xh_canvas_enable(0); }
    g_canvas_pass = 0; g_ndg = g_ndv = 0;
    release_run(g_nrun); g_nrun = 0;
    if (g_have_cand) { IDirect3DBaseTexture8_Release(g_cand_tex); g_cand_tex = NULL; g_have_cand = 0; }
    release_textures();                  /* first: a rebind through our own (still chained) hook must not swap again */
    g_swapped = 0;
    if (rebind) IDirect3DDevice8_SetTexture(g_dev, 0, g_tex0);   /* still held (set_tex0), so still alive */
    set_tex0(NULL); stage0_reset(NULL);          /* (nothing of ours noted as bound: the next install starts clean) */
    if (g_font) { IDirect3DBaseTexture8_Release(g_font); g_font = NULL; }
    if (g_font2) { IDirect3DBaseTexture8_Release(g_font2); g_font2 = NULL; }
    if (g_log) { fclose(g_log); g_log = NULL; }
    if (g_cap) { fclose(g_cap); g_cap = NULL; }
    if (g_cap_next) { fclose(g_cap_next); g_cap_next = NULL; }
    if (g_hlog) { fclose(g_hlog); g_hlog = NULL; }
    if (g_textf) { fclose(g_textf); g_textf = NULL; g_textf_cap = 0; }
    chain_log(ours ? "uninstall: after (given back)" : "uninstall: after (left in, soft)");
    g_dev = NULL; g_swapped = 0;
    return ours ? 0 : 1;
}

/* --- the unload made on the thread that draws (Ashita). Ashita runs an addon's load, unload and commands on the thread
 * the command came on while another draws (2026-11-30: a command on 42716, the game drawing on 35420), so an unhook,
 * a texture let go or the game's texture bound again from there ran while the game was drawing. Waiting there for the
 * next frame could hold for good: the waiting thread holds the addon's Lua, which Ashita's Present runs before the
 * device's. So the unload is asked for and left: xihdui's own Present hook makes it after its next frame
 * (unload_settle), with no one waiting; the DLL stays loaded (pinned) till then. An install settles one still waiting
 * first, this copy's and any other's, so a reload's unload never comes after its load. */
static volatile LONG g_unload_later;
/* 0 asked (made after the next frame), -1 not installed */
EXPORT int xh_uninstall_later(void) {
    if (!g_dev) return -1;
    InterlockedExchange(&g_unload_later, 1);
    return 0;
}
/* an unload still waiting, made now (on the thread that draws: Present, or an install made there); 1 if one was */
static int unload_settle(void) {
    if (!InterlockedExchange(&g_unload_later, 0)) return 0;
    xh_uninstall();
    return 1;
}
EXPORT int xh_unload_settle(void) { return unload_settle(); }
static void settle_others(void) { each_other_copy("xh_unload_settle", call_int_void); }

/* xh_textures.bin (tools\build_textures.py): 'HDR1' or 'HDR2', u32 count; each: u32 width, height, format, u64 hash (of
 * the game's texture, see tex_hash), (HDR2: i32 text, what the picture is: a letter sheet 0-63, or a TEXT_ kind), u32
 * HD width, height, levels, then each level's BGRA rows (or, with levels' 0x100 set, one level of DXT5 blocks). Returns
 * the number loaded, or a negative error: then none is kept (a pack read in part would leave some pictures HD while the
 * addon says the game's own are used). Optional: without it nothing else is replaced. */
static int textures_failed(FILE *f, IDirect3DTexture8 *t, int e) {
    if (t) IDirect3DTexture8_Release(t);
    fclose(f);
    stage0_reset(g_dev); rcache_release(); free_repl();
    return e;
}
EXPORT int xh_textures(const char *path) {
    if (!g_dev) return -1;
    stage0_reset(g_dev);                           /* (first: a replacement bound now is let go of below) */
    rcache_release();
    free_repl();
    FILE *f = fopen(path, "rb");
    if (!f) return -2;
    char magic[4]; uint32_t n;
    if (fread(magic, 1, 4, f) != 4 || (memcmp(magic, "HDR1", 4) && memcmp(magic, "HDR2", 4)) || fread(&n, 4, 1, f) != 1 || n > MAXREPL) return textures_failed(f, NULL, -3);
    int v2 = !memcmp(magic, "HDR2", 4);
    for (uint32_t i = 0; i < n; i++) {
        uint32_t a[3], b[3]; uint64_t h; int32_t text = -1;
        /* (levels with 0x100 set: one level of DXT5 blocks, a large picture that would not fit uncompressed, the big
         * font's sheet at 2x) */
        if (fread(a, 4, 3, f) != 3 || fread(&h, 8, 1, f) != 1 || (v2 && fread(&text, 4, 1, f) != 1) || fread(b, 4, 3, f) != 3) return textures_failed(f, NULL, -3);
        int dxt = (b[2] & 0x100) != 0;
        if (dxt) b[2] = 1;
        if (!b[0] || !b[1] || b[0] > 8192 || b[1] > 8192 || !b[2] || b[2] > 14 || (dxt && ((b[0] | b[1]) & 3))) return textures_failed(f, NULL, -3);
        IDirect3DTexture8 *t = NULL;
        if (FAILED(IDirect3DDevice8_CreateTexture(g_dev, b[0], b[1], b[2], 0, dxt ? D3DFMT_DXT5 : D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &t))) return textures_failed(f, NULL, -4);
        for (uint32_t l = 0; l < b[2]; l++) {
            uint32_t lw = b[0] >> l ? b[0] >> l : 1, lh = b[1] >> l ? b[1] >> l : 1;
            D3DLOCKED_RECT lr; size_t got = 0, want = dxt ? (size_t)(lw / 4) * (lh / 4) : (size_t)lw * lh;
            if (FAILED(IDirect3DTexture8_LockRect(t, l, &lr, NULL, 0))) return textures_failed(f, t, -5);
            if (dxt) for (uint32_t y = 0; y < lh / 4; y++) got += fread((uint8_t *)lr.pBits + y * lr.Pitch, 16, lw / 4, f);   /* (rows of blocks) */
            else for (uint32_t y = 0; y < lh; y++) got += fread((uint8_t *)lr.pBits + y * lr.Pitch, 4, lw, f);
            IDirect3DTexture8_UnlockRect(t, l);
            if (got != want) return textures_failed(f, t, -6);
        }
        if (text == TEXT_FADED || text == TEXT_EXTRA) {   /* the faded copy (or other picture) of the entry with the same key before it */
            int j = g_nrepl - 1;
            while (j >= 0 && !(g_repl[j].w == a[0] && g_repl[j].h == a[1] && g_repl[j].fmt == a[2] && g_repl[j].hash == h)) j--;
            IDirect3DTexture8 **slot = j < 0 ? NULL : text == TEXT_FADED ? &g_repl[j].faded : &g_repl[j].extra;
            if (slot && !*slot) *slot = t; else IDirect3DTexture8_Release(t);
            continue;
        }
        g_repl[g_nrepl++] = (repl_t){ a[0], a[1], a[2], h, t, NULL, NULL, text >= 0 && text < 64 ? text : -1, text == TEXT_BARS ? 1 : text == TEXT_SCROLL ? 2 : text == TEXT_CURSOR ? 3 : text == TEXT_MARKERS ? 4 : text == TEXT_INFO ? BARS_INFO : text == TEXT_TABS ? BARS_TABS : text == TEXT_LOGO ? BARS_LOGO : text == TEXT_TITLEBTN ? BARS_TITLEBTN : text == TEXT_TOKEN ? BARS_TOKEN : text == TEXT_BANNER ? BARS_BANNER : 0 };
    }
    fclose(f);
    return g_nrepl;
}

/* xh_harvest.txt (tools\game_refs.py): the game's textures to save for the next build, '<name> <width> <height>
 * <format> <hash in hex>' a line, each to <dir>\<name>.tex the first time the game binds it (one already there is
 * left out). Returns how many are waited for; path NULL stops it. */
EXPORT int xh_harvest(const char *path, const char *dir) {
    g_nwant = 0;
    if (!path || !dir) return 0;
    FILE *f = fopen(path, "r");
    if (!f) return -1;
    snprintf(g_want_dir, sizeof g_want_dir, "%s", dir);
    char line[256];
    while (g_nwant < (int)(sizeof g_want / sizeof g_want[0]) && fgets(line, sizeof line, f)) {
        want_t w = { 0 };
        unsigned long long h;
        if (line[0] == '#' || sscanf(line, "%31s %u %u %u %llx", w.name, &w.w, &w.h, &w.fmt, &h) != 5) continue;
        w.hash = h;
        char have[MAX_PATH];
        snprintf(have, sizeof have, "%s\\%s.tex", dir, w.name);
        if (GetFileAttributesA(have) != INVALID_FILE_ATTRIBUTES) continue;
        g_want[g_nwant++] = w;
    }
    fclose(f);
    rcache_release();                                  /* (textures already looked at are looked at again) */
    return g_nwant;
}
/* how many textures xh_harvest has saved since it was given its list */
EXPORT int xh_harvested(void) { int n = 0; for (int i = 0; i < g_nwant; i++) n += g_want[i].done == 1; return n; }

/* for the tests: out[3] = replacements bound, textures checked against them, the last hash computed (low 32 bits) */
EXPORT void xh_debug_repl(double *out) { out[0] = g_stats_repl; out[1] = g_stats_repl_checked; out[2] = (double)(uint32_t)g_repl_last_hash; out[3] = g_stats_repl_drawn; }

/* for the tests: the texture really bound on a stage (GetTexture answers with what the game bound) */
EXPORT void *xh_debug_bound(DWORD stage) {
    IDirect3DBaseTexture8 *t = NULL;
    if (!g_dev || FAILED(g_orig[V_GETTEX] ? ORIG(GetTex_t, V_GETTEX)(g_dev, stage, &t) : IDirect3DDevice8_GetTexture(g_dev, stage, &t))) return NULL;
    if (t) IDirect3DBaseTexture8_Release(t);
    return t;
}

/* the menu canvas at 4x on / off (takes effect at the next Present) */
EXPORT void xh_canvas(int on) { g_canvas_on = on ? 1 : 0; if (g_active) xh_canvas_enable(g_canvas_on); }

/* a copy's version from its file name (xihdui-<v>.dll): 1 if read */
static int mod_version(HMODULE m, int v[3]) {
    char p[MAX_PATH];
    if (!m || !GetModuleFileNameA(m, p, sizeof p)) return 0;
    const char *n = strrchr(p, '\\'); n = n ? n + 1 : p;
    return !_strnicmp(n, "xihdui-", 7) && sscanf(n + 7, "%d.%d.%d", &v[0], &v[1], &v[2]) == 3;
}
static int g_older_refused;                      /* an older copy loaded later tried to turn this one off (times) */
static char g_older_path[MAX_PATH];              /* and which: its DLL */
/* An older copy loaded after this one (a trial of an earlier version, loaded beside this one) turns every other copy off as it
 * installs: this one would go off and the old one draw. Asked off by an older copy, this one stays on and turns that
 * one off instead. */
static int refuse_older(void *ret) {
    HMODULE self = NULL, caller = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)refuse_older, &self);
    if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)ret, &caller) ||
        caller == self) return 0;
    int a[3], b[3];
    if (!mod_version(caller, a) || !mod_version(self, b)) return 0;
    int older = a[0] != b[0] ? a[0] < b[0] : a[1] != b[1] ? a[1] < b[1] : a[2] < b[2];
    if (!older) return 0;
    void (__cdecl *act)(int) = (void (__cdecl *)(int))(void *)GetProcAddress(caller, "xh_active");
    if (act) act(0);
    if (!GetModuleFileNameA(caller, g_older_path, sizeof g_older_path)) g_older_path[0] = 0;
    g_older_refused++;
    return 1;
}
/* times an older copy, loaded later, was turned off for trying to turn this one off (the addon says so) */
EXPORT int xh_older_refused(void) { return g_older_refused; }
EXPORT const char *xh_older_path(void) { return g_older_path; }

/* xihdui on (1) or doing nothing (0: every hook straight through, the canvas off, the game's own texture back on stage
 * 0: the game as if xihdui were not loaded). Called between frames (from the addon). */
