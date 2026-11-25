/* the shared state other addons read; Present (a piece of hdui.c, included by it) */
/* --- what other addons may read: hdui's state, in shared memory -----------------------------------------------
 * A named block, "Local\hdui_state_<process id>" (4096 bytes, hdui_state_t at its start), written by the hdui copy
 * that is installed and on, at every frame and whenever that changes; a copy turned off, uninstalled or switched off
 * by a newer one writes live 0. Read it as a seqlock: seq is odd while it is being written; read seq, the fields,
 * seq again, and use them when both are the same even number. Fields are only ever added at the end (size grows);
 * abi changes only if one changes meaning. */
typedef struct {
    uint32_t abi;            /* 1 */
    uint32_t size;           /* sizeof this struct, as written */
    volatile uint32_t seq;   /* odd while being written */
    uint32_t live;           /* 1: hdui installed and on (its hooks drawing); 0 otherwise */
    uint32_t frame;          /* hdui's frame count (moves while live) */
    float winspeed;          /* the Window animation speed setting: 1 the game's, 0.5 to 4 */
    int32_t wfx_hdui;        /* 1: the Window Effect advanced by hdui (real time, WFX_M steps per 60 Hz tick) */
    int32_t wfx_n;           /* the Window Effect's length in steps as hdui keeps it (0: the option off; -1: not found) */
    int32_t wfx_steps_per_tick;   /* WFX_M while wfx_hdui, else 0 */
    char version[16];        /* hdui's version, from its file name ("0.12.3") */
} hdui_state_t;
static hdui_state_t *g_st; static HANDLE g_st_map; static char g_st_ver[16];
static void state_write(int live) {
    if (!g_st) {
        /* (the version from this DLL's file name, once: GetModuleFileName takes the loader lock) */
        char path[MAX_PATH]; HMODULE self = NULL;
        GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)state_write, &self);
        const char *v = GetModuleFileNameA(self, path, sizeof path) ? strrchr(path, '-') : NULL;
        if (v) { snprintf(g_st_ver, sizeof g_st_ver, "%s", v + 1); char *d = strstr(g_st_ver, ".dll"); if (d) *d = 0; }
        char name[64]; snprintf(name, sizeof name, "Local\\hdui_state_%lu", (unsigned long)GetCurrentProcessId());
        g_st_map = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 4096, name);
        if (!g_st_map) return;
        g_st = MapViewOfFile(g_st_map, FILE_MAP_ALL_ACCESS, 0, 0, 4096);
        if (!g_st) { CloseHandle(g_st_map); g_st_map = NULL; return; }
    }
    uint32_t q = g_st->seq | 1;
    g_st->seq = q; MemoryBarrier();
    g_st->abi = 1; g_st->size = sizeof *g_st; g_st->live = live; g_st->frame = g_frame;
    g_st->winspeed = g_wfx_speed; g_st->wfx_hdui = live && g_wfx_on; g_st->wfx_n = g_wfx_n ? *g_wfx_n : -1;
    g_st->wfx_steps_per_tick = live && g_wfx_on ? WFX_M : 0;
    if (live) memcpy(g_st->version, g_st_ver, sizeof g_st_ver);
    MemoryBarrier(); g_st->seq = q + 1;
}

/* each frame: N at what the speed (and the finer steps) want; 0 (the option off) left alone */
static void wfx_frame(void) {
    if (!g_wfx_n || *g_wfx_n == 0) return;
    int want = (int)floorf(25.0f * (g_wfx_on ? WFX_M : 1) / g_wfx_speed + 0.5f);
    if (want < 1) want = 1;
    if (*g_wfx_n != want) *g_wfx_n = want;
}
/* the Window Effect's speed (1 the game's) */
EXPORT void hdui_winspeed(float k) { if (k >= 0.25f && k <= 8) g_wfx_speed = k; }
/* (tests, test_code.c) the game's code looked for in the image at img (an unpacked FFXiMain.dll, mapped and relocated)
 * from now on, found again; then the Window Effect's two places on or off there. 1: hdui's at both places; 0: the
 * game's (or not found); -1: refused (hdui's still in, at the image before) */
EXPORT int hdui_code_image(void *img, int on) {
    if (img != g_ffx_img) {
        if (g_wfx_on) return -1;
        g_ffx_img = img; g_wfx_n = NULL; g_wfx_time = NULL; g_wfx_site[0] = g_wfx_site[1] = NULL;
    }
    if (!g_wfx_on) { g_wfx_n = NULL; g_wfx_site[0] = g_wfx_site[1] = NULL; }   /* (looked for again: the code may have moved) */
    wfx_apply(on);
    return g_wfx_on;
}

static HRESULT __stdcall hk_Present(IDirect3DDevice8 *self, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) {
    cr_note(CR_PRESENT, NULL, g_frame, 0);
    /* (off, frames still counted: nothing noted "this frame" before hdui was turned off looks current when it is
     * turned on again) */
    if (!g_active || g_soft) { g_frame++; return ORIG(Present_t, V_PRESENT)(self, a, b, w, r); }
    FLUSH(self);
    g_ndg = g_ndv = 0;                           /* (drawn at EndScene; none is drawn outside a scene) */
    wfx_frame();
    macro_frame();
    state_write(1);
    cap("F\n");
    if (g_netnum_frame == g_frame) { memcpy(g_netnum_prev, g_netnum, sizeof g_netnum_prev); g_netnum_prev_frame = g_frame; }
    net_frame();
    {                                            /* performance: this frame's times into the running averages */
        double t = now_ms(), a = 0.02;
        if (g_last_present >= 0) g_p_frame += a * (t - g_last_present - g_p_frame);
        g_last_present = t;
        g_p_layout += a * (g_t_layout - g_p_layout); g_p_lookup += a * (g_t_lookup - g_p_lookup); g_p_repl += a * (g_t_repl - g_p_repl);
        g_t_layout = g_t_lookup = g_t_repl = 0;
    }
    if (g_cap && --g_cap_frames <= 0) { fclose(g_cap); g_cap = NULL; if (g_textf && g_textf_cap) { fclose(g_textf); g_textf = NULL; g_textf_cap = 0; } }
    if (g_cap_next && !g_cap) { g_cap = g_cap_next; g_cap_next = NULL; }   /* a capture starts with a frame */
    g_frame++;
    g_ncomp = 0;                                     /* (the keyboard's accented letters: noted afresh each frame) */
    if (g_log && --g_log_frames <= 0) { fclose(g_log); g_log = NULL; }
    if ((g_frame & 255) == 0 && g_font && g_tex0 != g_font) {
        /* only our reference left (the game released its sheet): let it go too */
        ULONG n = IDirect3DBaseTexture8_AddRef(g_font);
        rel(g_font);
        if (n <= 2) { rel(g_font); g_font = NULL; }
    }
    if ((g_frame & 255) == 128) rcache_tidy();
    /* textures found not to be the sheet: forget them now and then, as their addresses get reused (only while the
     * sheet is not found: once it is, it is held and its address cannot be reused) */
    if ((g_frame & 1023) == 0 && !g_font) neg_clear();
    return ORIG(Present_t, V_PRESENT)(self, a, b, w, r);
}

void hdui_before_reset(void) {
    release_run(g_nrun); g_nrun = 0; g_run_dir = 0; g_npend = 0; g_run_sort = 0; g_ndg = g_ndv = 0;
    if (g_have_cand) { IDirect3DBaseTexture8_Release(g_cand_tex); g_cand_tex = NULL; g_have_cand = 0; }
    set_tex0(NULL); g_swapped = 0; g_canvas_pass = 0; g_rt_full = 1;   /* Reset clears the device's state */
}
void hdui_after_reset(UINT bb_w) { if (bb_w) g_bb_w = bb_w; }

/* ---------------------------------------------------------------------------------------------------------------- */
static void *g_hookfn[V_COUNT];
void hdui_chain_place(void **vtbl, int slot, void *mine, void **my_next);
static void patch(int i, void *fn) {
    g_hookfn[i] = fn;
    if (g_vtbl[i] == fn) return;            /* still there from a soft uninstall: g_orig is still the next in chain */
    hdui_chain_place(g_vtbl, i, fn, &g_orig[i]);
}
