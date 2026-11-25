/* the Window Effect, and finding the game's code (a piece of hdui.c, included by it) */
/* --- the game's Window Effect: its speed, and smooth at any frame rate --------------------------------------------
 * The game opens and closes a window over N steps, N one int in
 * FFXiMain (25 with the option on, 0 off), every window's opening and closing measured against it (p = steps done /
 * N). Each update takes away max(1, the frame's time in 60 Hz ticks, truncated): at more than 60 frames a second one
 * step a frame, so it runs faster than meant and in 25 coarse steps. hdui calls its own function at the two places
 * that take steps away (opening, closing), in place of the game's time call there: the frame's own time, in ticks,
 * times WFX_M, its fraction carried to the next frame (the same for every window in a frame); and N kept at
 * 25 x WFX_M / the speed. So a window opens in the game's time (at 1x) at any frame rate, in many fine steps. The
 * game's time call is left alone everywhere else. Off (hdui off, uninstalled): the game's bytes and N = 25 back. */
#define WFX_M 4
static int *g_wfx_n;                                /* the game's N (NULL: not found) */
static uint8_t *g_wfx_site[2];                      /* the two calls of its time function (opening, closing) */
static uint8_t g_wfx_orig[2][5]; static int g_wfx_on;
static const float *const *g_wfx_time;              /* where its frame time lives: [*this + 0x28], in 60 Hz ticks */
static float g_wfx_speed = 1, g_wfx_acc, g_wfx_d; static unsigned g_wfx_frame = ~0u;
__attribute__((used)) static float __cdecl wfx_steps(void) {
    if (g_wfx_frame != g_frame) {                   /* (once a frame: every window opening this frame the same) */
        g_wfx_frame = g_frame;
        float t = 1;
        if (g_wfx_time && *g_wfx_time) t = *(const float *)((const uint8_t *)*g_wfx_time + 0x28);
        if (!(t > 0) || t > 60) t = 1;
        g_wfx_acc += t * WFX_M; g_wfx_d = floorf(g_wfx_acc); g_wfx_acc -= g_wfx_d;
    }
    return g_wfx_d;
}
/* what the game's code calls: wfx_steps, edx kept (the game's own time function touches only eax, ecx and the FPU;
 * a compiled function may use edx too) */
__attribute__((naked)) static void wfx_stub(void) {
    __asm__ volatile ("push %%edx\n\tcall %P0\n\tpop %%edx\n\tret" :: "i"(wfx_steps));
}
/* --- finding the game's code: by its bytes, not at a fixed address ------------------------------------------------
 * ffx_find(pattern): where a pattern of hex bytes ("?" any byte: "8B 0D ?? ?? ?? ?? D9 41 28") is in FFXiMain.dll's
 * executable sections, when it is there exactly once; else NULL (not there: a game update changed that code; more
 * than once: not sure which), and the feature that wanted it stays off, nothing written. "?" only for the bytes that
 * change with where the code sits (absolute addresses, calls out of the function); offsets and constants match. So a
 * game update that only moves the code leaves every feature working. Data addresses are read from the instruction
 * found. (As xiperf's xi_find, copied.) The image is the game's module, or the one hdui_code_image gave (tests). */
static uint8_t *g_ffx_img;
static uint8_t *ffx_image(void) { return g_ffx_img ? g_ffx_img : (uint8_t *)GetModuleHandleA("FFXiMain.dll"); }
/* the pattern as bytes and a mask (1: must match); its length, or 0 if it is not a pattern */
static int ffx_parse(const char *pat, uint8_t *v, uint8_t *m, int max) {
    int n = 0;
    for (const char *p = pat; *p; ) {
        if (*p == ' ') { p++; continue; }
        if (n == max) return 0;
        if (*p == '?') { v[n] = 0; m[n++] = 0; p += p[1] == '?' ? 2 : 1; continue; }
        int h = 0;
        for (int k = 0; k < 2; k++, p++) {
            char c = *p;
            int d = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
            if (d < 0) return 0;
            h = h * 16 + d;
        }
        v[n] = (uint8_t)h; m[n++] = 1;
    }
    return n;
}
/* how often the pattern is in [at, at + len) (counting stops at 2), and where the first one is */
static int ffx_count(uint8_t *at, size_t len, const uint8_t *v, const uint8_t *m, int n, uint8_t **first) {
    int c = 0;
    if (len < (size_t)n) return 0;
    for (uint8_t *p = at, *end = at + len - n; p <= end && c < 2; p++) {
        p = memchr(p, v[0], end - p + 1);
        if (!p) break;
        int i = 1;
        while (i < n && (!m[i] || p[i] == v[i])) i++;
        if (i == n && !c++) *first = p;
    }
    return c;
}
static uint8_t *ffx_find(const char *pat) {
    uint8_t v[256], m[256], *f = NULL, *g, *b = ffx_image();
    int n = ffx_parse(pat, v, m, 256), c = 0;
    if (!n || !m[0] || !b || IsBadReadPtr(b, 0x400) || b[0] != 'M' || b[1] != 'Z') return NULL;
    uint32_t pe = *(const uint32_t *)(b + 0x3c);
    if (pe > 0x300 || memcmp(b + pe, "PE\0\0", 4)) return NULL;
    const IMAGE_NT_HEADERS32 *nt = (const IMAGE_NT_HEADERS32 *)(b + pe);
    const IMAGE_SECTION_HEADER *sec = IMAGE_FIRST_SECTION(nt);
    for (int i = 0; i < nt->FileHeader.NumberOfSections && c < 2; i++) {
        uint8_t *at = b + sec[i].VirtualAddress;
        size_t len = sec[i].Misc.VirtualSize;
        if (!(sec[i].Characteristics & IMAGE_SCN_MEM_EXECUTE) || !len) continue;
        if (IsBadReadPtr(at, len)) return NULL;
        c += ffx_count(at, len, v, m, n, c ? &g : &f);
    }
    return c == 1 ? f : NULL;
}
uint8_t *hdui_code_find(const char *pat) { return ffx_find(pat); }   /* (uiscale.c) */
/* Window Effect: N's store ("neg eax; sbb eax, eax; and al, 0xE7; add eax, 25; mov [N], eax": 25 or 0), and the two
 * places that take steps away (the time call, another call, then "sub [esi+0x26], ax; cmp [esi+0x26], bp; jge" when
 * opening, "sub [esi+0x64], ax; jmp" when closing) */
static void wfx_find_all(void) {
    if (g_wfx_site[0]) return;                     /* (found; N alone found: the sites looked for again) */
    uint8_t *g = ffx_find("F7 D8 1B C0 24 E7 83 C0 19 A3");
    uint8_t *o = ffx_find("E8 ?? ?? ?? ?? E8 ?? ?? ?? ?? 66 29 46 26 66 39 6E 26 7D 04");
    uint8_t *c = ffx_find("E8 ?? ?? ?? ?? E8 ?? ?? ?? ?? 66 29 46 64 EB");
    if (!g) return;
    g_wfx_n = *(int **)(g + 10);
    if (o && c) {
        /* (the time function both call: "mov ecx, [its object]; fld [ecx+0x28] ...") */
        const uint8_t *f = o + 5 + *(const int32_t *)(o + 1);
        if (f == c + 5 + *(const int32_t *)(c + 1) && f[0] == 0x8B && f[1] == 0x0D && f[6] == 0xD9 && f[7] == 0x41 && f[8] == 0x28) {
            g_wfx_time = *(const float *const **)(f + 2);
            g_wfx_site[0] = o; g_wfx_site[1] = c;
            memcpy(g_wfx_orig[0], o, 5); memcpy(g_wfx_orig[1], c, 5);
        }
    }
}
static void wfx_write(uint8_t *at, const uint8_t *bytes) {
    DWORD old;
    if (VirtualProtect(at, 5, PAGE_EXECUTE_READWRITE, &old)) {
        memcpy(at, bytes, 5);
        VirtualProtect(at, 5, old, &old);
        FlushInstructionCache(GetCurrentProcess(), at, 5);
    }
}
/* on: hdui's step function at both places; off: the game's bytes back, and N 25 again (unless the option is off) */
static void wfx_apply(int on) {
    wfx_find_all();
    on = on && g_wfx_site[0];
    if (on != g_wfx_on) {
        for (int i = 0; i < 2 && g_wfx_site[i]; i++) {
            uint8_t call[5] = { 0xE8 };
            int32_t rel = (int32_t)((uintptr_t)wfx_stub - ((uintptr_t)g_wfx_site[i] + 5));
            memcpy(call + 1, &rel, 4);
            wfx_write(g_wfx_site[i], on ? call : g_wfx_orig[i]);
        }
        g_wfx_on = on; g_wfx_acc = 0;
    }
    if (!on && g_wfx_n && *g_wfx_n != 0 && *g_wfx_n != 25) *g_wfx_n = 25;
}
