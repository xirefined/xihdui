/* the shared state other addons read; Present (a piece of xh.c, included by it) */
/* --- what other addons may read: xihdui's state, in shared memory -----------------------------------------------
 * A named block, "Local\xh_state_<process id>" (4096 bytes, xh_state_t at its start), written by the xihdui copy
 * that is installed and on, at every frame and whenever that changes; a copy turned off, uninstalled or switched off
 * by a newer one writes live 0. Read it as a seqlock: seq is odd while it is being written; read seq, the fields,
 * seq again, and use them when both are the same even number. Fields are only ever added at the end (size grows);
 * abi changes only if one changes meaning. */
typedef struct {
    uint32_t abi;            /* 1 */
    uint32_t size;           /* sizeof this struct, as written */
    volatile uint32_t seq;   /* odd while being written */
    uint32_t live;           /* 1: xihdui installed and on (its hooks drawing); 0 otherwise */
    uint32_t frame;          /* xihdui's frame count (moves while live) */
    float winspeed;          /* the Window animation speed setting: 1 the game's, 0.5 to 4 */
    int32_t wfx_xh;        /* 1: the Window Effect advanced by xihdui (real time, WFX_M steps per 60 Hz tick) */
    int32_t wfx_n;           /* the Window Effect's length in steps as xihdui keeps it (0: the option off; -1: not found) */
    int32_t wfx_steps_per_tick;   /* while wfx_xh, WFX_M (1 while another mod sets the length), else 0 */
    char version[16];        /* xihdui's version, from its file name ("0.12.3") */
    uint32_t hdart;          /* 1: xihdui's HD pictures shown (live, and its HD art on); 0: the game's own (ximap draws its
                              * map's points from xihdui's pack only then) */
} xh_state_t;
static xh_state_t *g_st; static HANDLE g_st_map; static char g_st_ver[16];
static void state_write(int live) {
    if (!g_st) {
        /* (the version from this DLL's file name, once: GetModuleFileName takes the loader lock) */
        char path[MAX_PATH]; HMODULE self = NULL;
        GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)state_write, &self);
        /* (xihdui-<version>.dll, or Windower's xihdui-<version>-windower.dll: the version is what follows "xihdui-", to
         * the next "-" or ".") */
        const char *f = GetModuleFileNameA(self, path, sizeof path) ? strrchr(path, '\\') : NULL;
        const char *v = f ? strchr(f, '-') : NULL;
        if (v) { snprintf(g_st_ver, sizeof g_st_ver, "%s", v + 1); char *d = strstr(g_st_ver, ".dll"); if (d) *d = 0; d = strchr(g_st_ver, '-'); if (d) *d = 0; }
        char name[64]; snprintf(name, sizeof name, "Local\\xh_state_%lu", (unsigned long)GetCurrentProcessId());
        g_st_map = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 4096, name);
        if (!g_st_map) return;
        g_st = MapViewOfFile(g_st_map, FILE_MAP_ALL_ACCESS, 0, 0, 4096);
        if (!g_st) { CloseHandle(g_st_map); g_st_map = NULL; return; }
    }
    uint32_t q = g_st->seq | 1;
    g_st->seq = q; MemoryBarrier();
    g_st->abi = 1; g_st->size = sizeof *g_st; g_st->live = live; g_st->frame = g_frame;
    g_st->winspeed = g_wfx_speed; g_st->wfx_xh = live && g_wfx_on; g_st->wfx_n = g_wfx_n ? *g_wfx_n : -1;
    g_st->wfx_steps_per_tick = live && g_wfx_on ? wfx_m() : 0;
    if (live) memcpy(g_st->version, g_st_ver, sizeof g_st_ver);
    g_st->hdart = live && g_hdart;
    MemoryBarrier(); g_st->seq = q + 1;
}

static void chain_log_line(const char *line);
/* each frame: the frame's length; N at what the speed (and the finer steps) want; 0 (the option off) left alone. N
 * changed since xihdui wrote it, to neither the game's 25 nor 0 (the option turned on or off): another mod writes it
 * (VanaCore's window.effects.speed), and from then on it is left to that mod, xihdui taking one step a tick */
static void wfx_frame(void) {
    wfx_clock();
    if (!g_wfx_n || *g_wfx_n == 0) { g_wfx_wrote = -1; return; }
    if (!g_wfx_other && g_wfx_wrote >= 0 && *g_wfx_n != g_wfx_wrote && *g_wfx_n != 25) {
        g_wfx_other = 1;
        char l[96]; snprintf(l, sizeof l, "Window Effect: another mod sets its length (%d, xihdui had %d): left to it\n", *g_wfx_n, g_wfx_wrote);
        chain_log_line(l);
    }
    if (g_wfx_other) return;
    int want = (int)floorf(25.0f * (g_wfx_on ? WFX_M : 1) / g_wfx_speed + 0.5f);
    if (want < 1) want = 1;
    if (*g_wfx_n != want) *g_wfx_n = want;
    g_wfx_wrote = want;
}
/* the Window Effect's speed (1 the game's) */
EXPORT void xh_winspeed(float k) { if (k >= 0.25f && k <= 8) g_wfx_speed = k; }
/* (tests, test_code.c) the game's code looked for in the image at img (an unpacked FFXiMain.dll, mapped and relocated)
 * from now on, found again; then the Window Effect's two places on or off there. 1: xihdui's at both places; 0: the
 * game's (or not found); -1: refused (xihdui's still in, at the image before) */
EXPORT int xh_code_image(void *img, int on) {
    if (img != g_ffx_img) {
        if (g_wfx_on) return -1;
        g_ffx_img = img; g_wfx_n = NULL; g_wfx_site[0] = g_wfx_site[1] = NULL;
    }
    if (!g_wfx_on) { g_wfx_n = NULL; g_wfx_site[0] = g_wfx_site[1] = NULL; }   /* (looked for again: the code may have moved) */
    wfx_apply(on);
    return g_wfx_on;
}

/* xiperf's texture reuse hands a released texture back for the next CreateTexture of its kind: the same address, size
 * and format, new content. The replacement cache's "no match" entries are by address, size and format, so a picture
 * made into a reused texture showed the game's own until the next tidy (256 frames). xiperf counts the textures it
 * hands back (xiperf_texpool_generation, docs/PROTOCOL.md): when the count moves, what is not known to match is
 * looked at afresh. Its DLL is looked for among the loaded modules now and then (a list, no snapshot: cheap), and held
 * (a reference) once found, so its function is never called after it is unloaded. */
static unsigned (__cdecl *g_xp_gen)(void);
static unsigned g_xp_gen_seen;
static void xp_gen_find(void) {
    typedef BOOL(WINAPI *Enum_t)(HANDLE, HMODULE *, DWORD, DWORD *);
    static Enum_t en; static int looked;
    if (!looked) { looked = 1; en = (Enum_t)(void *)GetProcAddress(GetModuleHandleA("kernel32.dll"), "K32EnumProcessModules"); }
    HMODULE ms[512]; DWORD got = 0;
    if (!en || !en(GetCurrentProcess(), ms, sizeof ms, &got)) return;
    for (DWORD i = 0; i < got / sizeof ms[0] && i < 512; i++) {
        FARPROC f = GetProcAddress(ms[i], "xiperf_texpool_generation");
        HMODULE held = NULL;
        if (f && GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, (LPCSTR)f, &held)) {
            g_xp_gen = (unsigned (__cdecl *)(void))(void *)f; g_xp_gen_seen = g_xp_gen();
            return;
        }
    }
}
static void xp_gen_frame(void) {
    if (!g_nrepl && !g_nwant) return;                       /* (nothing cached that it could make stale) */
    if (!g_xp_gen) { if ((g_frame & 1023) == 512) xp_gen_find(); return; }
    unsigned g = g_xp_gen();
    if (g == g_xp_gen_seen) return;
    g_xp_gen_seen = g;
    rcache_tidy();                                          /* (the "no match" entries forgotten; matched ones are held) */
    if (!g_font) neg_clear();                               /* (nor is the font sheet known by address, while not found) */
}
/* (tests) xiperf looked for and its count read now, as a frame would */
EXPORT int xh_debug_xpgen(void) { if (!g_xp_gen) xp_gen_find(); xp_gen_frame(); return g_xp_gen != NULL; }

static HRESULT present_frame(IDirect3DDevice8 *self, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) {
    render_run();                                /* (a call from Windower's thread, made here: render_call.h) */
    cr_note(CR_PRESENT, NULL, g_frame, 0);
    { static int told; if (!told) { told = 1; char l[64]; snprintf(l, sizeof l, "first Present: thread %lu\n", (unsigned long)GetCurrentThreadId()); chain_log_line(l); } }
    /* (off, frames still counted: nothing noted "this frame" before xihdui was turned off looks current when it is
     * turned on again) */
    if (!g_active || g_soft || g_gone) { g_frame++; return ORIG(Present_t, V_PRESENT)(self, a, b, w, r); }
    FLUSH(self);
    g_ndg = g_ndv = 0;                           /* (drawn at EndScene; none is drawn outside a scene) */
    wfx_frame();
    macro_frame();
    state_write(1);
    cap("F %.2f\n", now_ms());                  /* (the frame's time: an animation's real pace, read from a capture) */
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
        if (n <= 2) { rel(g_font); g_font = g_font2; g_font2 = NULL; }
    }
    if ((g_frame & 255) == 64 && g_font2 && g_tex0 != g_font2) {   /* (the other one the same way) */
        ULONG n = IDirect3DBaseTexture8_AddRef(g_font2);
        rel(g_font2);
        if (n <= 2) { rel(g_font2); g_font2 = NULL; }
    }
    if ((g_frame & 255) == 128) rcache_tidy();
    xp_gen_frame();
    /* textures found not to be the sheet: forget them now and then, as their addresses get reused (only while the
     * sheet is not found: once it is, it is held and its address cannot be reused) */
    if ((g_frame & 1023) == 0 && !g_font) neg_clear();
    /* Present passed on with the game's own texture on stage 0, ours bound again after it: what is below may save the
     * device's state behind our hooks (Windower does, in its Present, and applies it again later), and DXVK's d3d8
     * state blocks keep plain pointers: one of ours saved there and released before it is applied (a reload, which
     * Windower runs from inside its Present) left a freed texture bound, and DXVK crashed a few frames later */
    int ours = g_bound0 != g_tex0;
    if (ours) { ORIG(SetTex_t, V_SETTEX)(self, 0, g_tex0); g_bound0 = g_tex0; g_swapped = 0; }
    HRESULT hr = ORIG(Present_t, V_PRESENT)(self, a, b, w, r);
    if (ours && g_active && !g_soft && !g_gone && g_dev && g_tex0 && g_bound0 == g_tex0) bind0(self);
    return hr;
}

/* the unload asked for on another thread (Ashita's, xh_uninstall_later), made here once the frame is presented: on
 * the thread that draws, between frames, with nothing of xihdui's below on the stack */
static int unload_settle(void);
static HRESULT __stdcall hk_Present(IDirect3DDevice8 *self, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) {
    HRESULT hr = present_frame(self, a, b, w, r);
    unload_settle();
    return hr;
}

void xh_before_reset(void) {
    release_run(g_nrun); g_nrun = 0; g_run_dir = 0; g_npend = 0; g_run_sort = 0; g_ndg = g_ndv = 0;
    if (g_have_cand) { IDirect3DBaseTexture8_Release(g_cand_tex); g_cand_tex = NULL; g_have_cand = 0; }
    /* Reset clears the device's state: stage 0 holds nothing after it (and what it held may be freed with it) */
    set_tex0(NULL); stage0_reset(NULL); g_canvas_pass = 0; g_rt_full = 1;
}
void xh_after_reset(UINT bb_w) { if (bb_w) g_bb_w = bb_w; }

/* ---------------------------------------------------------------------------------------------------------------- */
static void *g_hookfn[V_COUNT];
void xh_chain_place(void **vtbl, int slot, void *mine, void **my_next);
static void patch(int i, void *fn) {
    g_hookfn[i] = fn;
    if (g_vtbl[i] == fn) return;            /* still there from a soft uninstall: g_orig is still the next in chain */
    xh_chain_place(g_vtbl, i, fn, &g_orig[i]);
}
