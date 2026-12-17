/* replay_cap: makes every call of a captured game frame (/xh capture) again, in order, through xihdui, on a 4K
 * back buffer, and saves the result as a BMP: the game's screen as xihdui would draw it, without the game.
 *   replay_cap.exe xihdui-<v>.dll xh_sheet.bin xh_glyphs.bin capture.txt out.bmp [run log] [setting=value ...]
 * settings: spacing, menuspacing, dmgspacing, labelspacing (sqex or a number), glyphs (game|natural), layout (0|1),
 * tune=<NAME>:<value> (one of xh\tune.c's look constants; again for another), textures=<xh_textures.bin>, bigfont=<xh_bigfont.bin>, hdart (0|1), active (0|1), chatspacing (sqex or a number), smooth (0|1), pills (even|game), netsize (a number), nettext (on|off),
 * screen=<width> (the capture on a screen that wide, 16:9: the menus' layout as captured, as for a player there with the matching UI scale),
 * clock=<ms> (each frame that many ms after the last, whatever the PC's time: the Help line's scroll at the game's frame rate),
 * netwindow (on|off), nettitle (a word, or game), netfade (on|off), wordspace (on|off), size, iconsize and dmgsize (numbers),
 * shape (true|game), netarrows (on|off), winspeed (a number), namemode (none, else all), top (off|all|<yalms>), viewhint=<on>,<pad> (the character creator's Change View hint), targetrow=<text>[,<argb hex>] (the distance row, as xirange shares it), netdist (on|off), ximap=<dll>[:replace][:zoning=<cx>,<cy>] (ximap installed over xihdui),
 * text=<file>, help=<xh_help.bin> (the game's help lines), prompt=<place>,<style>,<keycap> (a menu hint's button) (the text xihdui read, run
 * by run, as text.txt beside a capture).
 * A capture of several frames (/xh capture <frames>) is played through, each frame saved: out_000.bmp, out_001.bmp...
 * The game's font sheet is the real one, the menu canvas a real render target, other textures the capture's own
 * (tex\, or a flat stand-in); draws that cannot be made again (from vertex buffers, untransformed) only end runs, as
 * they do in the game. The frame is played three times: the first lets xihdui find the menu canvas, the second
 * settles what lasts a frame, the third is saved.
 * bench=<n>: the frame is then played n times more, timing the device calls (through xihdui, or with noxihdui=1 straight
 * to Direct3D: the difference is xihdui's cost), and a state block (one render state) is applied where the game applied
 * one; prints the fastest and the median frame. Nothing is saved. */
#define COBJMACROS
#include <windows.h>
#include <d3d8.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static int BW = 3840, BH = 2160;                 /* (the capture's own width, 16:9, when it says another) */
static float g_sc = 1;                           /* screen=<width>: that wide instead, what the game drew straight to the screen scaled to it */
#define MAXTEX 512

static struct { char id[24]; IDirect3DTexture8 *t; } g_tex[MAXTEX];
static int g_ntex;

static char g_texdir[MAX_PATH];
static uint32_t *g_xr;                          /* targetrow=: the shared block written as xirange would */
static LONGLONG g_ticks;                        /* bench: time in device calls this pass */
#define TM(x) do { LARGE_INTEGER a_, b_; QueryPerformanceCounter(&a_); x; QueryPerformanceCounter(&b_); g_ticks += b_.QuadPart - a_.QuadPart; } while (0)
static int cmp_d(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return x < y ? -1 : x > y; }
/* bench with REPLAY_PROFILE=<file>: a thread samples this one's instruction pointer about every millisecond while the
 * timed frames play, and the samples' addresses inside xihdui's DLL (offsets from its base) are written to the file, one
 * per line, for matching against an unstripped build's symbols (nm). Samples elsewhere are counted by module. */
static HANDLE g_main; static volatile LONG g_prof_on, g_prof_stop; static DWORD g_prof_lo, g_prof_hi; static int g_prof_walk;
static DWORD g_prof[200000]; static int g_nprof, g_prof_out;
static DWORD g_eip[200000]; static int g_neip;   /* every sample's address (by module, at the end) */
static DWORD WINAPI prof_main(LPVOID p) {
    (void)p; timeBeginPeriod(1);
    while (!g_prof_stop) {
        Sleep(1);
        if (!g_prof_on) continue;
        CONTEXT c; memset(&c, 0, sizeof c); c.ContextFlags = CONTEXT_CONTROL;
        if (SuspendThread(g_main) == (DWORD)-1) continue;
        int ok = GetThreadContext(g_main, &c);
        DWORD caller = 0;              /* outside xihdui: the nearest return address into xihdui on the stack (what xihdui called) */
        if (ok && !(c.Eip >= g_prof_lo && c.Eip < g_prof_hi)) {
            const DWORD *sp = (const DWORD *)(uintptr_t)c.Esp;
            MEMORY_BASIC_INFORMATION mi;
            if (VirtualQuery(sp, &mi, sizeof mi)) {
                const DWORD *end = (const DWORD *)((BYTE *)mi.BaseAddress + mi.RegionSize);
                /* (the frame pointers' chain: live frames only; a stack scan finds stale return addresses) */
                const DWORD *bp = (const DWORD *)(uintptr_t)c.Ebp;
                for (int i = 0; i < 64 && bp >= sp && bp + 1 < end; i++) {
                    DWORD ret = bp[1];
                    if (ret >= g_prof_lo + 0x1000 && ret < g_prof_hi) { caller = ret; break; }
                    const DWORD *nb = (const DWORD *)(uintptr_t)bp[0];
                    if (nb <= bp) break;
                    bp = nb;
                }
                g_prof_walk += caller == 0;
            }
        }
        ResumeThread(g_main);
        if (!ok) continue;
        if (g_neip < 200000) g_eip[g_neip++] = c.Eip;
        if (c.Eip >= g_prof_lo && c.Eip < g_prof_hi) { if (g_nprof < 200000) g_prof[g_nprof++] = c.Eip - g_prof_lo; }
        else if (caller) { if (g_nprof < 200000) g_prof[g_nprof++] = 0x80000000u | (caller - g_prof_lo); }
        else g_prof_out++;
    }
    timeEndPeriod(1);
    return 0;
}                 /* the capture's tex folder (textures it saved), or empty */

/* the game's texture as the capture saved it (tex\<id>.tex), or NULL */
static IDirect3DTexture8 *saved_tex(IDirect3DDevice8 *dev, const char *id) {
    char path[MAX_PATH]; snprintf(path, sizeof path, "%s\\%s.tex", g_texdir, id);
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    char magic[4]; uint32_t h[5]; IDirect3DTexture8 *t = NULL;
    if (fread(magic, 1, 4, f) == 4 && !memcmp(magic, "HDTX", 4) && fread(h, 4, 5, f) == 5 &&
        SUCCEEDED(IDirect3DDevice8_CreateTexture(dev, h[0], h[1], 1, 0, (D3DFORMAT)h[2], D3DPOOL_MANAGED, &t))) {
        D3DLOCKED_RECT lr;
        if (SUCCEEDED(IDirect3DTexture8_LockRect(t, 0, &lr, NULL, 0))) {
            uint8_t *row = malloc(h[3]);
            for (uint32_t y = 0; y < h[4] && fread(row, 1, h[3], f) == h[3]; y++)
                memcpy((uint8_t *)lr.pBits + y * lr.Pitch, row, h[3] < (uint32_t)lr.Pitch ? h[3] : (uint32_t)lr.Pitch);
            free(row);
            IDirect3DTexture8_UnlockRect(t, 0);
        }
    }
    fclose(f);
    return t;
}

static IDirect3DTexture8 *stand_in(IDirect3DDevice8 *dev, const char *id, UINT w, UINT h) {
    for (int i = 0; i < g_ntex; i++) if (!strcmp(g_tex[i].id, id)) return g_tex[i].t;
    if (g_ntex == MAXTEX) return NULL;
    IDirect3DTexture8 *saved = g_texdir[0] ? saved_tex(dev, id) : NULL;
    if (saved) { snprintf(g_tex[g_ntex].id, sizeof g_tex[g_ntex].id, "%s", id); g_tex[g_ntex++].t = saved; return saved; }
    if (w == 0 || h == 0) return NULL;
    if (w > 512) w = 512;
    if (h > 512) h = 512;
    IDirect3DTexture8 *t = NULL;
    if (FAILED(IDirect3DDevice8_CreateTexture(dev, w, h, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &t))) return NULL;
    D3DLOCKED_RECT lr;
    if (SUCCEEDED(IDirect3DTexture8_LockRect(t, 0, &lr, NULL, 0))) {
        for (UINT y = 0; y < h; y++) for (UINT x = 0; x < w; x++) ((uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch))[x] = 0x60383850;
        IDirect3DTexture8_UnlockRect(t, 0);
    }
    snprintf(g_tex[g_ntex].id, sizeof g_tex[g_ntex].id, "%s", id);
    g_tex[g_ntex++].t = t;
    return t;
}

/* the back buffer as a BMP */
/* (a device lost meanwhile, as when a game starts full screen, draws nothing and says nothing: the picture would be black) */
static int lost(IDirect3DDevice8 *dev) {
    HRESULT hr = IDirect3DDevice8_TestCooperativeLevel(dev);
    if (FAILED(hr)) printf("the device was lost %#lx\n", hr);
    return FAILED(hr);
}
static int present(IDirect3DDevice8 *dev) {
    HRESULT hr = IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
    if (FAILED(hr)) printf("Present failed %#lx\n", hr);
    return FAILED(hr);
}
static int save_bmp(IDirect3DSurface8 *bb, const char *path) {
    D3DLOCKED_RECT lr;
    if (FAILED(IDirect3DSurface8_LockRect(bb, &lr, NULL, D3DLOCK_READONLY))) { printf("lock failed\n"); return 2; }
    FILE *f = fopen(path, "wb");
    if (!f) { IDirect3DSurface8_UnlockRect(bb); printf("cannot write %s\n", path); return 2; }
    uint32_t rowb = BW * 3, fsize = 54 + rowb * BH;
    uint8_t hdr[54] = { 'B', 'M' };
    memcpy(hdr + 2, &fsize, 4); uint32_t off = 54, dib = 40, wd = BW, ht = BH; uint16_t planes = 1, bpp = 24;
    memcpy(hdr + 10, &off, 4); memcpy(hdr + 14, &dib, 4); memcpy(hdr + 18, &wd, 4); memcpy(hdr + 22, &ht, 4);
    memcpy(hdr + 26, &planes, 2); memcpy(hdr + 28, &bpp, 2);
    fwrite(hdr, 1, 54, f);
    static uint8_t row[8192 * 3];
    for (int y = BH - 1; y >= 0; y--) {
        const uint32_t *px = (const uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch);
        for (int x = 0; x < BW; x++) { row[x * 3] = px[x] & 255; row[x * 3 + 1] = (px[x] >> 8) & 255; row[x * 3 + 2] = (px[x] >> 16) & 255; }
        fwrite(row, 1, rowb, f);
    }
    fclose(f);
    IDirect3DSurface8_UnlockRect(bb);
    return 0;
}

/* what a replay holds: let go of before the next of a batch, which has a fresh copy of the DLL and a fresh device. (The
 * D3D8 object itself is kept: making one takes most of a second, four fifths of a short replay.) */
static IDirect3D8 *g_d3d;
static IDirect3DDevice8 *g_rdev; static HWND g_rwin; static HMODULE g_rmod; static IDirect3DTexture8 *g_rfont;
static IDirect3DSurface8 *g_rbb, *g_rzs; static char *g_rtext;
static struct { UINT w, h; IDirect3DTexture8 *t; IDirect3DSurface8 *s; } rts[8]; static int nrt;

/* the DLL keeps itself loaded for good (in the game it must): here that request only finds it */
static BOOL WINAPI no_pin(DWORD flags, LPCSTR name, HMODULE *m) {
    if (flags & GET_MODULE_HANDLE_EX_FLAG_PIN) flags = (flags & ~GET_MODULE_HANDLE_EX_FLAG_PIN) | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT;
    return GetModuleHandleExA(flags, name, m);
}
static void unpin(HMODULE m) {
    BYTE *b = (BYTE *)m; IMAGE_NT_HEADERS *nh = (IMAGE_NT_HEADERS *)(b + ((IMAGE_DOS_HEADER *)b)->e_lfanew);
    DWORD rva = nh->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress;
    for (IMAGE_IMPORT_DESCRIPTOR *d = (IMAGE_IMPORT_DESCRIPTOR *)(b + rva); rva && d->Name; d++) {
        IMAGE_THUNK_DATA *nt = (IMAGE_THUNK_DATA *)(b + d->OriginalFirstThunk), *t = (IMAGE_THUNK_DATA *)(b + d->FirstThunk);
        for (; d->OriginalFirstThunk && nt->u1.AddressOfData; nt++, t++) {
            if (nt->u1.Ordinal & IMAGE_ORDINAL_FLAG) continue;
            if (strcmp((char *)((IMAGE_IMPORT_BY_NAME *)(b + nt->u1.AddressOfData))->Name, "GetModuleHandleExA")) continue;
            DWORD old; VirtualProtect(&t->u1.Function, sizeof t->u1.Function, PAGE_READWRITE, &old);
            t->u1.Function = (DWORD)(uintptr_t)no_pin;
            VirtualProtect(&t->u1.Function, sizeof t->u1.Function, old, &old);
        }
    }
}
/* 0 when nothing of the last replay is left */
static int let_go(void) {
    int bad = 0;
    char name[MAX_PATH] = ""; if (g_rmod) GetModuleFileNameA(g_rmod, name, sizeof name);
    int (*un)(void) = g_rmod ? (void *)GetProcAddress(g_rmod, "xh_uninstall") : NULL;
    if (g_rdev && un) { int r = un(); if (r > 0) bad |= 1; }
    if (g_rdev) {
        IDirect3DDevice8_SetTexture(g_rdev, 0, NULL); IDirect3DDevice8_SetTexture(g_rdev, 1, NULL);
        IDirect3DDevice8_SetRenderTarget(g_rdev, g_rbb, g_rzs);
        for (int i = 0; i < nrt; i++) { if (rts[i].s) IDirect3DSurface8_Release(rts[i].s); if (rts[i].t) IDirect3DTexture8_Release(rts[i].t); }
        for (int i = 0; i < g_ntex; i++) if (g_tex[i].t) IDirect3DTexture8_Release(g_tex[i].t);
        if (g_rfont) IDirect3DTexture8_Release(g_rfont);
        if (g_rbb) IDirect3DSurface8_Release(g_rbb);
        if (g_rzs) IDirect3DSurface8_Release(g_rzs);
        if (IDirect3DDevice8_Release(g_rdev) > 0) bad |= 2;
    }
    if (g_rwin) DestroyWindow(g_rwin);
    if (g_rmod) { FreeLibrary(g_rmod); if (GetModuleHandleA(name)) bad |= 4; }
    free(g_rtext);
    g_rdev = NULL; g_rwin = NULL; g_rmod = NULL; g_rfont = NULL; g_rbb = g_rzs = NULL; g_rtext = NULL;
    memset(rts, 0, sizeof rts); nrt = 0; memset(g_tex, 0, sizeof g_tex); g_ntex = 0; BW = 3840; BH = 2160; g_sc = 1; g_ticks = 0;
    return bad;
}

static int replay(int argc, char **argv);
/* replay_cap batch <file>: each line's arguments (tabs between them) replayed in turn, "done <line> <result>" said after each.
 * Stops (exit 9) when a replay left something behind, so the next would not start fresh: the rest are for another process */
static int batch(const char *path) {
    FILE *f = fopen(path, "rb"); if (!f) { printf("no %s\n", path); return 2; }
    static char line[16384]; int n = 0;
    while (fgets(line, sizeof line, f)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!*line) { n++; continue; }
        char *av[256] = { "replay_cap" }; int ac = 1;
        for (char *p = line; p && ac < 255; ) { av[ac++] = p; p = strchr(p, '\t'); if (p) *p++ = 0; }
        int r = replay(ac, av), left = let_go();
        printf("done %d %d\n", n++, r); fflush(stdout);
        if (left) { printf("left behind: %d\n", left); fflush(stdout); fclose(f); ExitProcess(9); }
    }
    fclose(f); fflush(stdout);
    ExitProcess(0);
}

int main(int argc, char **argv) {
    if (argc == 3 && !strcmp(argv[1], "batch")) return batch(argv[2]);
    return replay(argc, argv);
}

static int replay(int argc, char **argv) {
    if (argc < 6) { printf("usage: replay_cap dll sheet glyphs capture.txt out.bmp [runlog] [setting=value ...]\n"); return 2; }
    static uint8_t ref[0x10000];
    FILE *f = fopen(argv[2], "rb");
    if (!f) { printf("no sheet\n"); return 2; }
    fseek(f, -(long)sizeof ref, SEEK_END); fread(ref, 1, sizeof ref, f); fclose(f);
    f = fopen(argv[4], "rb");
    if (!f) { printf("no capture\n"); return 2; }
    fseek(f, 0, SEEK_END); long size = ftell(f); fseek(f, 0, SEEK_SET);
    char *text = g_rtext = malloc(size + 1); fread(text, 1, size, f); text[size] = 0; fclose(f);
    { const char *bw = strstr(text, "back buffer "); UINT n = bw ? (UINT)atoi(bw + 12) : 0; if (n >= 640 && n <= 8192) { BW = (int)n; BH = (int)n * 9 / 16; } }
    int CW = BW;                                     /* (the capture's width) */
    for (int a = 7; a < argc; a++) if (!strncmp(argv[a], "screen=", 7)) { int n = atoi(argv[a] + 7); if (n >= 640 && n <= 8192) { g_sc = (float)n / CW; BW = n; BH = n * 9 / 16; } }
    int on_bb = 1;                                   /* the screen is what is drawn to */
    snprintf(g_texdir, sizeof g_texdir, "%s", argv[4]);              /* <capture's folder>\tex */
    { char *sl = strrchr(g_texdir, '\\'), *s2 = strrchr(g_texdir, '/'); if (s2 > sl) sl = s2;   /* (either slash) */
      if (sl) snprintf(sl, sizeof g_texdir - (sl - g_texdir), "\\tex"); else snprintf(g_texdir, sizeof g_texdir, "tex"); }

    HMODULE m = g_rmod = LoadLibraryA(argv[1]);
    if (!m) { printf("no dll\n"); return 2; }
    unpin(m);
    int (*install)(void *, const char *, const char *) = (void *)GetProcAddress(m, "xh_install");
    void (*layout)(int, int, float) = (void *)GetProcAddress(m, "xh_layout");
    void (*style)(int, int, float, float) = (void *)GetProcAddress(m, "xh_style");
    void (*glyphs)(int) = (void *)GetProcAddress(m, "xh_glyphs");
    void (*other)(void) = (void *)GetProcAddress(m, "xh_debug_other");
    int (*logf)(const char *, int) = (void *)GetProcAddress(m, "xh_log");
    void (*stats)(double *) = (void *)GetProcAddress(m, "xh_stats");
    if (!other) { printf("this xihdui has no xh_debug_other (0.5.2 or later)\n"); return 2; }

    WNDCLASSA wc = { 0 }; wc.lpfnWndProc = DefWindowProcA; wc.hInstance = GetModuleHandleA(NULL); wc.lpszClassName = "hdrc";
    RegisterClassA(&wc);
    HWND w = g_rwin = CreateWindowA("hdrc", "hdrc", WS_OVERLAPPEDWINDOW, 0, 0, 640, 360, NULL, NULL, wc.hInstance, NULL);
    if (!g_d3d) g_d3d = Direct3DCreate8(D3D_SDK_VERSION);
    IDirect3D8 *d3d = g_d3d;
    D3DPRESENT_PARAMETERS pp = { 0 };
    pp.BackBufferWidth = BW; pp.BackBufferHeight = BH; pp.BackBufferFormat = D3DFMT_X8R8G8B8; pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.Windowed = TRUE; pp.hDeviceWindow = w; pp.EnableAutoDepthStencil = TRUE; pp.AutoDepthStencilFormat = D3DFMT_D24S8;
    pp.Flags = D3DPRESENTFLAG_LOCKABLE_BACKBUFFER;
    IDirect3DDevice8 *dev = NULL;
    HRESULT hr = IDirect3D8_CreateDevice(d3d, 0, D3DDEVTYPE_HAL, w, D3DCREATE_SOFTWARE_VERTEXPROCESSING, &pp, &dev);
    if (FAILED(hr)) { pp.AutoDepthStencilFormat = D3DFMT_D16; hr = IDirect3D8_CreateDevice(d3d, 0, D3DDEVTYPE_HAL, w, D3DCREATE_SOFTWARE_VERTEXPROCESSING, &pp, &dev); }
    if (FAILED(hr)) { printf("CreateDevice failed %#lx\n", hr); return 2; }
    g_rdev = dev;

    int bench = 0, noxihdui = 0, scene = 0, last = 0;                 /* (last=1: of several frames, only the last one's picture) */
    for (int a = 7; a < argc; a++) { if (!strcmp(argv[a], "last=1")) last = 1; if (!strcmp(argv[a], "scene=1")) scene = 1; if (!strncmp(argv[a], "bench=", 6)) bench = atoi(argv[a] + 6); if (!strcmp(argv[a], "noxihdui=1")) noxihdui = 1; }
    IDirect3DTexture8 *font = NULL;
    IDirect3DDevice8_CreateTexture(dev, 256, 256, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &font); g_rfont = font;
    D3DLOCKED_RECT lr;
    IDirect3DTexture8_LockRect(font, 0, &lr, NULL, 0);
    for (int y = 0; y < 256; y++) for (int x = 0; x < 256; x++) {
        const uint8_t *b = ref + ((y >> 2) * 64 + (x >> 2)) * 16; int i = (y & 3) * 4 + (x & 3);
        uint32_t rgb = 0xffffff;
        if (noxihdui) {                                    /* (the game's own letters shown: their dark outlines too) */
            uint32_t c0 = b[8] | b[9] << 8, c1 = b[10] | b[11] << 8, k = (b[12 + (y & 3)] >> ((x & 3) * 2)) & 3, ch[3];
            static const int sh[3] = { 11, 5, 0 }, mx[3] = { 31, 63, 31 };
            for (int j = 0; j < 3; j++) {
                uint32_t p = ((c0 >> sh[j]) & mx[j]) * 255 / mx[j], q = ((c1 >> sh[j]) & mx[j]) * 255 / mx[j];
                ch[j] = k == 0 ? p : k == 1 ? q : k == 2 ? (2 * p + q) / 3 : (p + 2 * q) / 3;
            }
            rgb = ch[0] << 16 | ch[1] << 8 | ch[2];
        }
        ((uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch))[x] = ((uint32_t)(((b[i >> 1] >> ((i & 1) * 4)) & 15) * 17) << 24) | rgb;
    }
    IDirect3DTexture8_UnlockRect(font, 0);
    if (bench > 1000) bench = 1000;
    if (!noxihdui && install(dev, argv[2], argv[3]) != 0) { printf("install failed\n"); return 2; }
    /* ximap=<dll>[:replace][:zoning=<cx>,<cy>]: ximap installed over xihdui, as the game loads them (its draws and
     * what it hides go through the same chain): the game's compass replaced; just after a zone change, the compass last
     * seen there. The suite's interplay replayed, not xihdui alone. */
    for (int a = 7; a < argc; a++) if (!strncmp(argv[a], "ximap=", 6)) {
        char spec[MAX_PATH]; snprintf(spec, sizeof spec, "%s", argv[a] + 6);
        char *opt = strchr(spec + 2, ':');           /* (past a drive's "F:") */
        if (opt) *opt++ = 0;
        HMODULE xm = LoadLibraryA(spec);
        /* ximap's exports (xm_*) */
#define XM_PROC(n) (!xm ? NULL : (void *)GetProcAddress(xm, "xm_" n))
        int (*xinst)(void *) = XM_PROC("install");
        void (*xcfg)(int, float, float, const char *) = XM_PROC("config");
        void (*xrep)(int, int) = XM_PROC("replace");
        void (*xtc)(float, float) = XM_PROC("test_compass");
        void (*xzo)(int) = XM_PROC("zoning");
#undef XM_PROC
        if (!xinst || xinst(dev) != 0) { printf("ximap did not install\n"); return 2; }
        if (xcfg) xcfg(1, 8, 1, "Map");
        for (char *o = opt; o && *o; ) {
            char *next = strchr(o, ':'); if (next) *next++ = 0;
            float zx, zy;
            if (!strcmp(o, "replace") && xrep) xrep(1, 1);
            else if (sscanf(o, "zoning=%f,%f", &zx, &zy) == 2 && xtc && xzo) { xtc(zx, zy); xzo(1); }
            o = next;
        }
        printf("ximap installed over xihdui (%s)\n", spec);
    }
    {   /* the clock-paced pieces ("Downloading data"'s marks) as the game drew them in the capture: the same each run
         * (paced=1 among the settings: by the clock, as in the game) */
        void (*paced)(int) = (void *)GetProcAddress(m, "xh_paced");
        if (paced && !noxihdui) paced(0);
    }
    for (int a = 7; a < argc && !noxihdui; a++) {       /* settings */
        char k[32], v[MAX_PATH];
        const char *eq = strchr(argv[a], '=');     /* (the value may have spaces: a path) */
        if (!eq || eq == argv[a] || eq - argv[a] >= (int)sizeof k || strlen(eq + 1) >= sizeof v) continue;
        memcpy(k, argv[a], eq - argv[a]); k[eq - argv[a]] = 0; strcpy(v, eq + 1);
        int set = !strcmp(k, "spacing") ? 0 : !strcmp(k, "dmgspacing") ? 1 : !strcmp(k, "menuspacing") ? 2 : -1;
        if (set >= 0) { if (!strcmp(v, "sqex")) style(set, 1, -1000, -1); else style(set, 0, (float)atof(v), -1); }
        if (!strcmp(k, "glyphs")) glyphs(!strcmp(v, "natural"));
        void (*fakeclock)(double) = (void *)GetProcAddress(m, "xh_fakeclock");
        if (fakeclock && !strcmp(k, "clock")) fakeclock(atof(v));    /* (clock=16.667: each frame 1/60 s after the last) */
        if (!strcmp(k, "layout")) layout(atoi(v), -1, -1000);
        void (*canvas)(int) = (void *)GetProcAddress(m, "xh_canvas");
        if (canvas && !strcmp(k, "canvas")) canvas(atoi(v));
        void (*pills)(int) = (void *)GetProcAddress(m, "xh_pills");
        if (pills && !strcmp(k, "pills")) pills(!strcmp(v, "even"));
        void (*smooth)(int) = (void *)GetProcAddress(m, "xh_smooth");
        if (smooth && !strcmp(k, "smooth")) smooth(atoi(v));
        int (*textures)(const char *) = (void *)GetProcAddress(m, "xh_textures");
        if (textures && !strcmp(k, "textures")) printf("%d replacements\n", textures(v));
        void (*net)(float, int) = (void *)GetProcAddress(m, "xh_net");
        if (net && !strcmp(k, "netsize")) net((float)atof(v), -1);
        if (net && !strcmp(k, "nettext")) net(-1, !strcmp(v, "on"));
        void (*netwin)(int) = (void *)GetProcAddress(m, "xh_netwindow");
        void (*nettitle)(const char *) = (void *)GetProcAddress(m, "xh_nettitle");
        if (netwin && !strcmp(k, "netwindow")) netwin(!strcmp(v, "on"));
        if (nettitle && !strcmp(k, "nettitle")) nettitle(!strcmp(v, "game") ? "" : v);
        int (*clog)(const char *, int) = (void *)GetProcAddress(m, "xh_canvas_log");
        if (clog && !strcmp(k, "canvaslog")) clog(v, 100);   /* the menu canvas's log (its finding, redirects), to a file */
        void (*netdist)(int) = (void *)GetProcAddress(m, "xh_netdist");
        if (netdist && !strcmp(k, "netdist")) netdist(!strcmp(v, "on"));   /* the network window replaced with the distance (with targetrow=) */
        void (*trowon)(int) = (void *)GetProcAddress(m, "xh_targetrowon");
        if (trowon && !strcmp(k, "targetrow")) {        /* text[,argb hex]: the distance row, from a shared block as xirange's */
            char t[24] = ""; unsigned c = 0xffffffff;
            sscanf(v, "%23[^,],%x", t, &c);
            char name[48]; snprintf(name, sizeof name, "Local\\xirange_%lu", GetCurrentProcessId());
            HANDLE h = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, 4096, name);
            uint32_t *b = h ? MapViewOfFile(h, FILE_MAP_WRITE | FILE_MAP_READ, 0, 0, 4096) : NULL;
            if (b) {
                b[0] = 0x474E5258; b[1] = 1; b[2] = 0; b[3] = 1;   /* magic, version, seq, frame */
                b[4] = t[0] ? 1 : 0; b[6] = c; memcpy(b + 7, t, sizeof t);   /* the target (targetrow= alone: none): index, colour, text */
                b[23] = 1;                                         /* flags: "Controlled by xihdui" */
                g_xr = b;
            }
            trowon(1);
        }
        int (*tune)(const char *, float) = (void *)GetProcAddress(m, "xh_tune");
        if (!strcmp(k, "tune")) {
            char nm[64]; const char *c = strchr(v, ':');
            if (tune && c && c - v < (int)sizeof nm) { memcpy(nm, v, c - v); nm[c - v] = 0; if (!tune(nm, (float)atof(c + 1))) printf("tune: no %s\n", nm); }
            else printf("tune=%s: NAME:value, and a DLL with xh_tune\n", v);
        }
        void (*hdart)(int) = (void *)GetProcAddress(m, "xh_hdart");
        if (hdart && !strcmp(k, "hdart")) hdart(atoi(v));
        void (*active)(int) = (void *)GetProcAddress(m, "xh_active");
        if (active && !strcmp(k, "active")) active(atoi(v));
        int (*bigfont)(const char *) = (void *)GetProcAddress(m, "xh_bigfont");
        if (bigfont && !strcmp(k, "bigfont")) printf("%d big-font kerning pairs\n", bigfont(v));
        if (!strcmp(k, "chatspacing")) { if (!strcmp(v, "sqex")) style(4, 1, -1000, -1); else style(4, 0, (float)atof(v), -1); }
        int (*helptext)(const char *) = (void *)GetProcAddress(m, "xh_helptext");
        if (helptext && !strcmp(k, "help")) printf("%d help lines\n", helptext(v));
        int (*textlog)(const char *) = (void *)GetProcAddress(m, "xh_textlog");
        if (textlog && !strcmp(k, "text")) textlog(v);
        void (*prompt)(int, int, int) = (void *)GetProcAddress(m, "xh_prompt");
        if (prompt && !strcmp(k, "prompt")) { int pl = -1, st = 0, kc = 1; sscanf(v, "%d,%d,%d", &pl, &st, &kc); prompt(pl, st, kc); }
        void (*helpscroll)(int) = (void *)GetProcAddress(m, "xh_helpscroll");
        if (helpscroll && !strcmp(k, "helpscroll")) helpscroll(!strcmp(v, "revamped"));
        void (*netfade)(int) = (void *)GetProcAddress(m, "xh_netfade");
        if (netfade && !strcmp(k, "netfade")) netfade(!strcmp(v, "on"));
        void (*wordspace)(int) = (void *)GetProcAddress(m, "xh_wordspace");
        if (wordspace && !strcmp(k, "wordspace")) wordspace(!strcmp(v, "on"));
        /* (the rest of the player's settings the gate passes: tools\regress.py CFG) */
        if (style && !strcmp(k, "size")) style(0, -1, -1000, (float)atof(v));       /* the names' size */
        void (*iconsize)(float) = (void *)GetProcAddress(m, "xh_iconsize");
        if (iconsize && !strcmp(k, "iconsize")) iconsize((float)atof(v));
        if (style && !strcmp(k, "dmgsize")) style(1, -1, -1000, (float)atof(v));    /* the damage numbers' */
        void (*paced)(int) = (void *)GetProcAddress(m, "xh_paced");
        if (paced && !strcmp(k, "paced")) paced(atoi(v));
        void (*shape)(int) = (void *)GetProcAddress(m, "xh_shape");
        if (shape && !strcmp(k, "shape")) shape(!strcmp(v, "true"));
        void (*bnr)(int) = (void *)GetProcAddress(m, "xh_banners");
        if (bnr && !strcmp(k, "banners")) bnr(!strcmp(v, "on"));
        void (*stars)(int) = (void *)GetProcAddress(m, "xh_stars");
        if (stars && !strcmp(k, "stars")) stars(!strcmp(v, "on"));
        void (*netarrows)(int) = (void *)GetProcAddress(m, "xh_netarrows");
        if (netarrows && !strcmp(k, "netarrows")) netarrows(!strcmp(v, "on"));
        void (*winspeed)(float) = (void *)GetProcAddress(m, "xh_winspeed");
        if (winspeed && !strcmp(k, "winspeed")) winspeed((float)atof(v));
        void (*viewhint)(int, int) = (void *)GetProcAddress(m, "xh_viewhint");
        if (viewhint && !strcmp(k, "viewhint")) { int on = 1, pad = 0; sscanf(v, "%d,%d", &on, &pad); viewhint(on, pad); }   /* on,pad */
        /* names shown: none hides them all; the other modes need the game's entities (who is a player), so all */
        void (*hidenames)(int, const char *) = (void *)GetProcAddress(m, "xh_hidenames");
        if (hidenames && !strcmp(k, "namemode")) hidenames(!strcmp(v, "none"), "");
        void (*config)(int, int, int, float) = (void *)GetProcAddress(m, "xh_config");   /* names near walls, as the addon */
        if (config && !strcmp(k, "top")) { if (!strcmp(v, "off")) config(-1, 0, -1, -1); else if (!strcmp(v, "all")) config(-1, 2, -1, -1); else config(-1, 1, -1, (float)atof(v)); }
        if (!strcmp(k, "labelspacing")) { if (!strcmp(v, "sqex")) style(3, 1, -1000, -1); else style(3, 0, (float)atof(v), -1); }
        /* macros=<mcr.dat>: full macro names on, from that file */
        void (*macronames)(int) = (void *)GetProcAddress(m, "xh_macronames");
        int (*macrofile)(const char *) = (void *)GetProcAddress(m, "xh_macro_file");
        if (macronames && macrofile && !strcmp(k, "macros")) { macronames(1); printf("macro file %s: %s\n", v, macrofile(v) ? "read" : "not read"); }
    }

    IDirect3DSurface8 *bb = NULL, *zs = NULL;
    IDirect3DDevice8_GetRenderTarget(dev, &bb); IDirect3DDevice8_GetDepthStencilSurface(dev, &zs); g_rbb = bb; g_rzs = zs;
    /* render targets the game draws to, by size (the menu canvas, and any small ones): a texture of the same size
     * bound later is that target */
    static uint8_t vbuf[1 << 20];
    int saved = 0, frames = 0, frame = 0;
    for (const char *s = text; s; s = strchr(s, '\n')) { if (*s == '\n') s++; if (*s == 'F') frames++; }
    int trace = getenv("REPLAY_TRACE") != NULL, shader = 0;   /* shader: the game's own vertex declaration is set */
    DWORD sb = 0;                                    /* bench: the state block applied where the game applied one */
    if (bench) { DWORD v = 0; IDirect3DDevice8_GetRenderState(dev, D3DRS_DITHERENABLE, &v); IDirect3DDevice8_BeginStateBlock(dev);
                 IDirect3DDevice8_SetRenderState(dev, D3DRS_DITHERENABLE, v); IDirect3DDevice8_EndStateBlock(dev, &sb); }
    double *ms = bench ? malloc(sizeof *ms * bench) : NULL; LARGE_INTEGER qf; QueryPerformanceFrequency(&qf);
    if (bench) frames = 1;                           /* (a capture of several frames: each pass goes up to its first) */
    const char *profpath = bench ? getenv("REPLAY_PROFILE") : NULL;
    HANDLE prof = NULL;
    if (profpath) {
        IMAGE_DOS_HEADER *dh = (IMAGE_DOS_HEADER *)m; IMAGE_NT_HEADERS *nh = (IMAGE_NT_HEADERS *)((BYTE *)m + dh->e_lfanew);
        g_prof_lo = (DWORD)(uintptr_t)m; g_prof_hi = g_prof_lo + nh->OptionalHeader.SizeOfImage;
        DuplicateHandle(GetCurrentProcess(), GetCurrentThread(), GetCurrentProcess(), &g_main, THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT, FALSE, 0);
        prof = CreateThread(NULL, 0, prof_main, NULL, 0, NULL);
    }
    /* scene=1: what is drawn in the world (names, damage numbers) kept. The game draws the world to a picture as large as the
     * screen (here the screen itself) and copies it over the screen before its menus: that copy, a stand-in here, hid them */
    int copy = 0;
    for (int pass = 0; pass < 3 + bench && !saved; pass++) {   /* 0 finds the canvas, 1 what lasts a frame, 2 is saved */
        if (pass == 2 && !noxihdui && argc > 6 && strcmp(argv[6], "-")) logf(argv[6], 1);
        g_ticks = 0; on_bb = 1;
        g_prof_on = pass >= 3;
        IDirect3DDevice8_BeginScene(dev);
        char *p = text;
        while (*p) {
            char *e = strchr(p, '\n'); if (e) *e = 0;
            char c = p[0];
            if (trace) { fprintf(stderr, "%.60s\n", p); fflush(stderr); }
            if (c == 'T') {
                unsigned long st, fmt; char id[24]; unsigned tw, th; int sheet;
                if (sscanf(p + 2, "%lu %23s %u %u %lu %d", &st, id, &tw, &th, &fmt, &sheet) == 6) {
                    IDirect3DBaseTexture8 *t = NULL;
                    if (sheet) t = (IDirect3DBaseTexture8 *)font;
                    if (!t && g_texdir[0]) {    /* (a texture the capture saved is that one, not a render target its size) */
                        char path[MAX_PATH]; snprintf(path, sizeof path, "%s\\%s.tex", g_texdir, id);
                        if (GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES) t = (IDirect3DBaseTexture8 *)stand_in(dev, id, tw, th);
                    }
                    for (int r = 0; r < nrt && !t; r++) if (rts[r].w == tw && rts[r].h == th) t = (IDirect3DBaseTexture8 *)rts[r].t;
                    if (st == 0) copy = !t && (int)tw == CW && (int)th == CW * 9 / 16;
                    if (!t && strcmp(id, "00000000") && strcmp(id, "(nil)") && tw) t = (IDirect3DBaseTexture8 *)stand_in(dev, id, tw, th);
                    TM(IDirect3DDevice8_SetTexture(dev, st, t));
                }
            } else if (c == 'R') {
                int st; unsigned long v; if (sscanf(p + 2, "%d %lu", &st, &v) == 2) TM(IDirect3DDevice8_SetRenderState(dev, st, v));
            } else if (c == 'S') {
                unsigned long sg, v; int t; if (sscanf(p + 2, "%lu %d %lu", &sg, &t, &v) == 3) TM(IDirect3DDevice8_SetTextureStageState(dev, sg, t, v));
            } else if (c == 'V') {
                unsigned long v; if (sscanf(p + 2, "%lu", &v) == 1) { shader = v & 1; if (!shader) TM(IDirect3DDevice8_SetVertexShader(dev, v)); }   /* odd: a declaration of the game's own */
            } else if (c == 'P') {
                TM(IDirect3DDevice8_SetPixelShader(dev, 0));
            } else if (c == 'X') {
                int t; float mm[16];
                if (sscanf(p + 2, "%d %f %f %f %f %f %f %f %f %f %f %f %f %f %f %f %f", &t, &mm[0], &mm[1], &mm[2], &mm[3], &mm[4], &mm[5], &mm[6], &mm[7],
                           &mm[8], &mm[9], &mm[10], &mm[11], &mm[12], &mm[13], &mm[14], &mm[15]) == 17)
                    TM(IDirect3DDevice8_SetTransform(dev, t, (const D3DMATRIX *)mm));
            } else if (c == 'W') {
                D3DVIEWPORT8 vp; if (sscanf(p + 2, "%lu %lu %lu %lu %f %f", &vp.X, &vp.Y, &vp.Width, &vp.Height, &vp.MinZ, &vp.MaxZ) == 6) {
                    if (on_bb && g_sc != 1) { vp.X = (DWORD)(vp.X * g_sc + 0.5f); vp.Y = (DWORD)(vp.Y * g_sc + 0.5f); vp.Width = (DWORD)(vp.Width * g_sc + 0.5f); vp.Height = (DWORD)(vp.Height * g_sc + 0.5f); }
                    TM(IDirect3DDevice8_SetViewport(dev, &vp));
                }
            } else if (c == 'C') {
                unsigned long n, fl, col, sten; float z;
                if (sscanf(p + 2, "%lu %lu %lx %f %lu", &n, &fl, &col, &z, &sten) == 5) TM(IDirect3DDevice8_Clear(dev, 0, NULL, fl, col, z, sten));
            } else if (c == 'G') {
                unsigned rw, rh; int z;
                if (sscanf(p + 2, "%u %u %d", &rw, &rh, &z) == 3) {
                    on_bb = rw >= (unsigned)CW || rw == 0;
                    if (on_bb) TM(IDirect3DDevice8_SetRenderTarget(dev, bb, zs));
                    else {
                        int r = 0;
                        while (r < nrt && (rts[r].w != rw || rts[r].h != rh)) r++;
                        if (r == nrt && nrt < 8) {
                            rts[r].w = rw; rts[r].h = rh; rts[r].t = NULL; rts[r].s = NULL;
                            IDirect3DDevice8_CreateTexture(dev, rw, rh, 1, D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &rts[r].t);
                            if (rts[r].t) IDirect3DTexture8_GetSurfaceLevel(rts[r].t, 0, &rts[r].s);
                            nrt++;
                        }
                        if (r < nrt && rts[r].s) TM(IDirect3DDevice8_SetRenderTarget(dev, rts[r].s, NULL));
                    }
                }
            } else if (c == 'B' && sb) {
                TM(IDirect3DDevice8_ApplyStateBlock(dev, sb));
            } else if (c == 'D' || c == 'B') {
                if (!noxihdui) TM(other());
            } else if (c == 'U') {
                int pt; unsigned cnt, stride, nv; unsigned long fvf; int used = 0;
                if (sscanf(p + 2, "%d %u %u %lu %u%n", &pt, &cnt, &stride, &fvf, &nv, &used) == 5 && (size_t)nv * stride <= sizeof vbuf) {
                    char *q = p + 2 + used;
                    DWORD *wds = (DWORD *)vbuf;
                    for (unsigned i = 0; i < nv * stride / 4; i++) wds[i] = strtoul(q, &q, 16);
                    if (on_bb && g_sc != 1 && (fvf & D3DFVF_POSITION_MASK) == D3DFVF_XYZRHW) {
                        /* (the menu canvas's copy to the screen, the one draw the game makes from 0,0 to the screen's size, not
                         * half a pixel up and left: from 0,0 on this screen too, as there. Scaled by its pixel edges it began
                         * between pixels, where xihdui does not put it right: the menus a third of a pixel off, and softer) */
                        const float *q0 = (const float *)vbuf, *q3 = (const float *)(vbuf + 3 * stride);
                        float half = nv == 4 && q0[0] == 0 && q0[1] == 0 && q3[0] == (float)CW && q3[1] == (float)(CW * 9 / 16) ? 0 : 0.5f;
                        for (unsigned i = 0; i < nv; i++) { float *v = (float *)(vbuf + i * stride); v[0] = (v[0] + half) * g_sc - half; v[1] = (v[1] + half) * g_sc - half; }
                    }
                    if (scene && copy && on_bb && nv == 4 && (fvf & D3DFVF_POSITION_MASK) == D3DFVF_XYZRHW) {
                        const float *v0 = (const float *)vbuf, *v3 = (const float *)(vbuf + 3 * stride);
                        if (fabsf(v3[0] - v0[0]) > BW * 0.9f && fabsf(v3[1] - v0[1]) > BH * 0.9f) { if (!e) break; *e = 10; p = e + 1; continue; }
                    }
                    if (!shader && !(fvf & 1) && (fvf & D3DFVF_POSITION_MASK) == D3DFVF_XYZRHW && nv) TM(IDirect3DDevice8_DrawPrimitiveUP(dev, pt, cnt, vbuf, stride));
                    else if (!noxihdui) TM(other());
                }
            } else if (c == 'E') {
                TM(IDirect3DDevice8_EndScene(dev));
                IDirect3DDevice8_BeginScene(dev);
            } else if (c == 'F') {
                if (g_xr) g_xr[3]++;                     /* (the shared block's frame: xirange still writing) */
                TM(IDirect3DDevice8_EndScene(dev));
                if (bench && pass >= 3) ms[pass - 3] = (double)g_ticks * 1000.0 / qf.QuadPart;
                if (pass < 2 || bench) { if (present(dev)) return 2; }
                else if (frames > 1 && frame < frames - 1) {   /* each frame of several saved, then on to the next */
                    char out[MAX_PATH]; snprintf(out, sizeof out, "%s", argv[5]);
                    char *dot = strrchr(out, '.'); if (dot) *dot = 0;
                    snprintf(out + strlen(out), sizeof out - strlen(out), "_%03d.bmp", frame++);
                    if (!last && (lost(dev) || save_bmp(bb, out))) return 2;
                    if (present(dev)) return 2;
                    IDirect3DDevice8_BeginScene(dev);
                    if (!e) break;
                    *e = '\n'; p = e + 1;
                    continue;
                } else saved = 1;
                if (e) *e = '\n';
                break;
            }
            if (!e) break;
            *e = '\n'; p = e + 1;
        }
    }
    if (bench) {
        if (prof) {
            g_prof_stop = 1; WaitForSingleObject(prof, 2000);
            FILE *pf = fopen(profpath, "w");
            if (pf) { for (int i = 0; i < g_nprof; i++) fprintf(pf, "%lx\n", (unsigned long)g_prof[i]); fclose(pf); }
            {   /* the samples by module */
                char names[16][64]; int counts[16] = { 0 }, nm = 0;
                for (int i = 0; i < g_neip; i++) {
                    HMODULE hm = NULL; char path[MAX_PATH] = "?";
                    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)(uintptr_t)g_eip[i], &hm))
                        GetModuleFileNameA(hm, path, sizeof path);
                    const char *b = strrchr(path, '\\'); b = b ? b + 1 : path;
                    int k = 0; while (k < nm && strcmp(names[k], b)) k++;
                    if (k == nm && nm < 16) { snprintf(names[nm], 64, "%s", b); nm++; }
                    if (k < 16) counts[k]++;
                }
                for (int k = 0; k < nm; k++) printf("bench module %-24s %6d samples (%.1f%%)\n", names[k], counts[k], 100.0 * counts[k] / (g_neip ? g_neip : 1));
            }
            printf("bench profile: %d samples in xihdui, %d elsewhere (%d not traced to xihdui), to %s\n", g_nprof, g_prof_out, g_prof_walk, profpath);
        }
        qsort(ms, bench, sizeof *ms, cmp_d);
        printf("bench %s: device calls per frame %.3f ms fastest, %.3f ms median (%d frames)\n", noxihdui ? "without xihdui" : "through xihdui", ms[0], ms[bench / 2], bench);
        {   /* what a few calls xihdui makes on every draw cost here */
            LARGE_INTEGER a, b; DWORD h = 0, v = 0; IDirect3DBaseTexture8 *tx = NULL;
            QueryPerformanceCounter(&a); for (int i = 0; i < 100000; i++) IDirect3DDevice8_GetVertexShader(dev, &h); QueryPerformanceCounter(&b);
            double vs = (double)(b.QuadPart - a.QuadPart) * 1e9 / qf.QuadPart / 100000;
            QueryPerformanceCounter(&a); for (int i = 0; i < 100000; i++) IDirect3DDevice8_GetRenderState(dev, D3DRS_ALPHAREF, &v); QueryPerformanceCounter(&b);
            double rs = (double)(b.QuadPart - a.QuadPart) * 1e9 / qf.QuadPart / 100000;
            QueryPerformanceCounter(&a); for (int i = 0; i < 100000; i++) { IDirect3DDevice8_GetTexture(dev, 0, &tx); if (tx) IDirect3DBaseTexture8_Release(tx); } QueryPerformanceCounter(&b);
            double gt = (double)(b.QuadPart - a.QuadPart) * 1e9 / qf.QuadPart / 100000;
            QueryPerformanceCounter(&a); for (int i = 0; i < 100000; i++) QueryPerformanceCounter(&b); QueryPerformanceCounter(&b);
            double qp = (double)(b.QuadPart - a.QuadPart) * 1e9 / qf.QuadPart / 100000;
            printf("bench one call: GetVertexShader %.0f ns, GetRenderState %.0f ns, GetTexture+Release %.0f ns, QueryPerformanceCounter %.0f ns\n", vs, rs, gt, qp);
        }
        void (*perf)(double *) = noxihdui ? NULL : (void *)GetProcAddress(m, "xh_perf");
        if (perf) { double o[4]; perf(o); printf("bench xihdui's own: text %.3f ms (%.0f glyphs looked up), %.0f textures matched\n", o[0], o[1], o[2]); }
        return 0;
    }
    void (*drepl)(double *) = (void *)GetProcAddress(m, "xh_debug_repl");
    if (drepl) { double r[4]; drepl(r); printf("replacements bound %g, checked %g, last hash ..%08lx, drawn smoothly %g\n", r[0], r[1], (unsigned long)r[2], r[3]); }
    double s[11]; stats(s);
    printf("%g runs, %g glyphs laid out\n", s[9], s[10]);
    for (int a = 7; a < argc; a++) {                 /* preview=<text>: the settings window's damage number preview, to <out>_preview.bmp */
        if (strncmp(argv[a], "preview=", 8)) continue;
        void *(*preview)(const char *, int, int) = (void *)GetProcAddress(m, "xh_preview");
        IDirect3DTexture8 *pt = preview ? preview(argv[a] + 8, 480, 160) : NULL;
        D3DLOCKED_RECT pr; char out[MAX_PATH]; snprintf(out, sizeof out, "%s", argv[5]);
        char *dot = strrchr(out, '.'); if (dot) *dot = 0; strncat(out, "_preview.bmp", sizeof out - strlen(out) - 1);
        if (!pt || FAILED(IDirect3DTexture8_LockRect(pt, 0, &pr, NULL, D3DLOCK_READONLY))) { printf("no preview\n"); continue; }
        FILE *pf = fopen(out, "wb");
        if (pf) {
            uint32_t rowb = 480 * 3, fsize = 54 + rowb * 160, off = 54, dib = 40, wd = 480, ht = 160; uint16_t planes = 1, bpp = 24;
            uint8_t hdr[54] = { 'B', 'M' };
            memcpy(hdr + 2, &fsize, 4); memcpy(hdr + 10, &off, 4); memcpy(hdr + 14, &dib, 4); memcpy(hdr + 18, &wd, 4); memcpy(hdr + 22, &ht, 4);
            memcpy(hdr + 26, &planes, 2); memcpy(hdr + 28, &bpp, 2);
            fwrite(hdr, 1, 54, pf);
            static uint8_t prow[480 * 3];
            for (int y = 159; y >= 0; y--) {
                const uint32_t *px = (const uint32_t *)((uint8_t *)pr.pBits + y * pr.Pitch);
                for (int x = 0; x < 480; x++) { prow[x * 3] = px[x] & 255; prow[x * 3 + 1] = (px[x] >> 8) & 255; prow[x * 3 + 2] = (px[x] >> 16) & 255; }
                fwrite(prow, 1, sizeof prow, pf);
            }
            fclose(pf); printf("preview saved to %s\n", out);
        }
        IDirect3DTexture8_UnlockRect(pt, 0);
    }
    if (frames > 1) {
        char out[MAX_PATH]; snprintf(out, sizeof out, "%s", argv[5]);
        char *dot = strrchr(out, '.'); if (dot) *dot = 0;
        snprintf(out + strlen(out), sizeof out - strlen(out), "_%03d.bmp", frame);
        printf("%d frames saved\n", frame + 1);
        return lost(dev) ? 2 : save_bmp(bb, out);
    }
    return lost(dev) ? 2 : save_bmp(bb, argv[5]);
}
