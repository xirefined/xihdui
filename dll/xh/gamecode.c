/* the Window Effect, and finding the game's code (a piece of xh.c, included by it) */
/* --- the game's Window Effect: its speed, and smooth at any frame rate --------------------------------------------
 * The game opens and closes a window over N steps, N one int in
 * FFXiMain (25 with the option on, 0 off), every window's opening and closing measured against it (p = steps done /
 * N). Each update takes away the game's frame time in 60 Hz ticks ([its object + 0x28]); what that holds depends on
 * what paces the game (the loader, TrueFPS, VanaCore: whole ticks, at least one, in some), so above 60 frames a second
 * it can run faster than meant, and always in 25 coarse steps. xihdui calls its own function at the two places that
 * take steps away (opening, closing), in place of the game's time call there: the last frame's length by xihdui's own
 * clock (now_ms, from one Present to the next), in ticks, times WFX_M, its fraction carried to the next frame (the
 * same for every window in a frame); and N kept at 25 x WFX_M / the speed. So a window opens in the game's time (at
 * 1x) at any frame rate and under any loader, in many fine steps. The game's time call is left alone everywhere else.
 * Another mod that writes N itself (VanaCore's window.effects.speed above 1 sets 25 / its speed every frame): xihdui
 * leaves N to it and takes one step a tick, so the time is still real and that mod's speed holds (the steps coarse).
 * Off (xihdui off, uninstalled): the game's bytes and N = 25 back.
 * WFX_M: as many steps as the game's numbers hold, so a step is never longer than a frame. Each window keeps its steps
 * left in a 16-bit signed word (+0x26 opening, +0x64 closing, set from N), and the game reads them only as (N - left)
 * / N, sign-extended to 32 bits and divided in floating point (FFXiMain +0x11AB14, +0x11B6E0, +0x11B5E0: the 2026-11-02
 * client, read in the running game), so N may be up to 32767. At the slowest speed xihdui takes (0.25x) N is
 * 100 x WFX_M: 320 keeps it at 32000. That is 19,200 steps a second, a new one every frame up to 19,200 FPS (4, before:
 * 240 a second, and frames above 240 FPS took none). */
#define WFX_M 320
static int *g_wfx_n;                                /* the game's N (NULL: not found) */
static uint8_t *g_wfx_site[2];                      /* the two calls of its time function (opening, closing) */
static uint8_t g_wfx_orig[2][5]; static int g_wfx_on;
static float g_wfx_speed = 1, g_wfx_acc, g_wfx_d; static unsigned g_wfx_frame = ~0u;
static double g_wfx_last = -1, g_wfx_ms = 1000.0 / 60;   /* now_ms() at the last Present; the last frame's length */
static int g_wfx_wrote = -1, g_wfx_other;           /* N as xihdui last wrote it; another mod writes N (left to it) */
static int wfx_m(void) { return g_wfx_other ? 1 : WFX_M; }
/* at each Present: the frame's length (a first frame, or one after more than a second, as one tick) */
static void wfx_clock(void) {
    double t = now_ms();
    g_wfx_ms = g_wfx_last >= 0 && t - g_wfx_last > 0 && t - g_wfx_last <= 1000 ? t - g_wfx_last : 1000.0 / 60;
    g_wfx_last = t;
}
__attribute__((used)) static float __cdecl wfx_steps(void) {
    if (g_wfx_frame != g_frame) {                   /* (once a frame: every window opening this frame the same) */
        g_wfx_frame = g_frame;
        g_wfx_acc += (float)(g_wfx_ms * 60.0 / 1000.0) * wfx_m(); g_wfx_d = floorf(g_wfx_acc); g_wfx_acc -= g_wfx_d;
        /* (a step past the whole length only ends the effect: kept to N, so the game's 16-bit sub can't wrap) */
        if (g_wfx_n && *g_wfx_n > 0 && g_wfx_d > (float)*g_wfx_n) g_wfx_d = (float)*g_wfx_n;
    }
    return g_wfx_d;
}
/* (tests, test.c) frames frames of ms each, by the clock wfx_steps reads: the steps they take in all */
EXPORT float xh_wfx_test(int frames, double ms) {
    float n = 0;
    for (int i = 0; i < frames; i++) { g_wfx_ms = ms; g_frame++; n += wfx_steps(); }
    return n;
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
 * found. (xi_find.h: the suite's one finder, any length of pattern.) The image is the game's module, or the one xh_code_image gave (tests). */
static uint8_t *g_ffx_img;
static uint8_t *ffx_image(void) { return g_ffx_img ? g_ffx_img : (uint8_t *)GetModuleHandleA("FFXiMain.dll"); }
static uint8_t *ffx_find(const char *pat) { return xi_find(ffx_image(), pat); }   /* (xi_find.h, the suite's) */
uint8_t *xh_code_find(const char *pat) { return ffx_find(pat); }   /* (uiscale.c) */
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
        /* (the time function both call, to be sure of the places: "mov ecx, [its object]; fld [ecx+0x28] ...") */
        const uint8_t *f = o + 5 + *(const int32_t *)(o + 1);
        if (f == c + 5 + *(const int32_t *)(c + 1) && f[0] == 0x8B && f[1] == 0x0D && f[6] == 0xD9 && f[7] == 0x41 && f[8] == 0x28) {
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
/* on: xihdui's step function at both places; off: the game's bytes back, and N 25 again (unless the option is off) */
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
        g_wfx_on = on; g_wfx_acc = 0; g_wfx_last = -1;
    }
    if (!on && g_wfx_n && *g_wfx_n != 0 && *g_wfx_n != 25 && !g_wfx_other) *g_wfx_n = 25;
}
