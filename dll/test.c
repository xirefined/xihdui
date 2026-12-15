/* xihdui test: a real Direct3D 8 device (Windows' own d3d8.dll) in a hidden window, a copy of the game's font sheet
 * built from the reference blocks in the atlas file (A8R8G8B8, as with xiperf's no-compression, and DXT3), and
 * checks of: the swap on a full-size render target, none on a small one (menu canvas), none for other textures,
 * depth state restored after a draw, the frame log, and a clean uninstall.
 * Also the relayout: a name's glyph quads collected and drawn again from the glyph atlas, centred, in both spacings.
 * usage: test.exe <xihdui dll> <xh_sheet.bin> <xh_glyphs.bin> */
#define COBJMACROS
#include <windows.h>
#include <d3d8.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <stdlib.h>
#include "layout.h"

static int fails;
#define CHECK(c, ...) do { if (c) printf("ok    "); else { printf("FAIL  "); fails++; } printf(__VA_ARGS__); printf("\n"); } while (0)

static uint8_t ref[0x10000];

/* what stage 0 really holds: through the DLL while it is installed (GetTexture answers with the game's view) */
static void *(*dbg_bound)(DWORD);
static IDirect3DBaseTexture8 *bound(IDirect3DDevice8 *d) {
    IDirect3DBaseTexture8 *t = NULL;
    if (dbg_bound && (t = dbg_bound(0)) != NULL) return t;
    IDirect3DDevice8_GetTexture(d, 0, &t);
    if (t) IDirect3DBaseTexture8_Release(t);
    return t;
}
static IDirect3DBaseTexture8 *game_view(IDirect3DDevice8 *d) {
    IDirect3DBaseTexture8 *t = NULL;
    IDirect3DDevice8_GetTexture(d, 0, &t);
    if (t) IDirect3DBaseTexture8_Release(t);
    return t;
}

/* "Downloading data…"'s marks as xihdui passes them on: a hook under it (in place before it installs) noting, for
 * each side, which mark is drawn dimmed (4: none) and how many marks were drawn this frame */
typedef HRESULT(__stdcall *dDPUP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, const void *, UINT);
static void *m_dpup; static int m_dim[2], m_drawn;
static HRESULT __stdcall m_DPUP(IDirect3DDevice8 *s, D3DPRIMITIVETYPE p, UINT c, const void *d, UINT st) {
    const struct { float x, y, z, rhw; DWORD c; float u, v; } *q = d;
    if (p == D3DPT_TRIANGLESTRIP && c == 2 && st == 28 && fabsf(fminf(q[0].v, q[2].v) * 256 - 1) < 0.05f && fabsf(fmaxf(q[0].v, q[2].v) * 256 - 16) < 0.05f) {
        static const float starts[4] = { 73, 79, 87, 98 };
        float u0 = fminf(q[0].u, q[1].u) * 256;
        for (int i = 0; i < 4; i++) if (fabsf(u0 - starts[i]) < 0.05f) {
            m_drawn++;
            if ((q[0].c & 0xffffff) == 0x616161) m_dim[q[0].u > q[1].u] = i;
        }
    }
    return ((dDPUP_t)m_dpup)(s, p, c, d, st);
}

/* a stand-in for another addon hooking the same slots after xihdui (as Ashita, hdnames or anything else could) */
typedef HRESULT(__stdcall *dSetTex_t)(IDirect3DDevice8 *, DWORD, IDirect3DBaseTexture8 *);
typedef HRESULT(__stdcall *dPresent_t)(IDirect3DDevice8 *, const RECT *, const RECT *, HWND, const RGNDATA *);
static void **d_vt; static void *d_settex, *d_present; static int d_calls;
static HRESULT __stdcall d_SetTexture(IDirect3DDevice8 *s, DWORD st, IDirect3DBaseTexture8 *t) { d_calls++; return ((dSetTex_t)d_settex)(s, st, t); }
static HRESULT __stdcall d_Present(IDirect3DDevice8 *s, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) { d_calls++; return ((dPresent_t)d_present)(s, a, b, w, r); }
static void d_put(int i, void *fn) { DWORD old; VirtualProtect(&d_vt[i], sizeof(void *), PAGE_EXECUTE_READWRITE, &old); d_vt[i] = fn; VirtualProtect(&d_vt[i], sizeof(void *), old, &old); }
static void dummy_install(IDirect3DDevice8 *dev) { d_vt = *(void ***)dev; d_settex = d_vt[61]; d_present = d_vt[15]; d_put(61, d_SetTexture); d_put(15, d_Present); }
static void dummy_uninstall(void) { d_put(61, d_settex); d_put(15, d_present); }

/* another stand-in, one that speaks our addons' chain protocol (xi_chain_next, xi_chain_relink: exported from this
 * program, as ximap's DLL would): xihdui, unloaded under it, must leave its chain altogether */
static void *p_settex, *p_present; static int p_calls;
static HRESULT __stdcall p_SetTexture(IDirect3DDevice8 *s, DWORD st, IDirect3DBaseTexture8 *t) { p_calls++; return ((dSetTex_t)p_settex)(s, st, t); }
static HRESULT __stdcall p_Present(IDirect3DDevice8 *s, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) { p_calls++; return ((dPresent_t)p_present)(s, a, b, w, r); }
__declspec(dllexport) int xi_chain_next(void *hook, void **next) {
    if (hook == (void *)p_SetTexture) { *next = p_settex; return 1; }
    if (hook == (void *)p_Present) { *next = p_present; return 1; }
    return 0;
}
static int p_relinks = -1;                         /* (how many more relinks it allows; -1: every one) */
__declspec(dllexport) int xi_chain_relink(void *hook, void *next) {
    if (p_relinks == 0) return 0;
    if (p_relinks > 0) p_relinks--;
    if (hook == (void *)p_SetTexture) { p_settex = next; return 1; }
    if (hook == (void *)p_Present) { p_present = next; return 1; }
    return 0;
}
/* xiperf's count of the textures its pool handed back out, stood in for by this program (xihdui looks for the export
 * among the loaded modules) */
static unsigned t_xpgen;
__declspec(dllexport) unsigned xiperf_texpool_generation(void) { return t_xpgen; }
/* (and asks to be first, while p_first: as ximap does) */
static int p_first;
__declspec(dllexport) int xi_chain_first(void *hook) { return p_first && (hook == (void *)p_SetTexture || hook == (void *)p_Present); }
static void pdummy_install(IDirect3DDevice8 *dev) { d_vt = *(void ***)dev; p_settex = d_vt[61]; p_present = d_vt[15]; d_put(61, p_SetTexture); d_put(15, p_Present); }
static void pdummy_uninstall(void) { d_put(61, p_settex); d_put(15, p_present); }
static IDirect3DDevice8 *t_dev;                     /* (a frame presented on a thread of its own: a hang is seen, not waited out) */
static DWORD WINAPI present_thread(LPVOID u) { (void)u; IDirect3DDevice8_Present(t_dev, NULL, NULL, NULL, NULL); return 0; }

/* a copy of a file with bytes changed at an offset, or cut short */
static int write_variant(const char *src, const char *dst, long at, const void *bytes, size_t n, long cut) {
    FILE *f = fopen(src, "rb"); if (!f) return 0;
    fseek(f, 0, SEEK_END); long len = ftell(f); fseek(f, 0, SEEK_SET);
    char *b = malloc(len); fread(b, 1, len, f); fclose(f);
    if (bytes) memcpy(b + at, bytes, n);
    f = fopen(dst, "wb"); if (!f) { free(b); return 0; }
    fwrite(b, 1, cut ? cut : len, f); fclose(f); free(b);
    return 1;
}

/* layout.h: the places measured on the 1010x568 canvas, and the same distances from the edges on others */
static void layout_test(void) {
    static const canvas_t C[] = { { 1010, 568 }, { 1113, 626 }, { 640, 360 }, { 1707, 960 }, { 2560, 1440 }, { 800, 600 } };
    canvas_t none = { 0, 0 };
    int net = 1, bar = 1, view = 1;
    for (int i = 0; i < (int)(sizeof C / sizeof C[0]); i++) {
        canvas_t c = C[i];
        net &= at_network(c, c.w - 127.5f, 16) && at_network(c, c.w - 20, 45) && !at_network(c, c.w - 140, 20) && !at_network(c, c.w - 20, 60) && at_network_top(c, 16) && !at_network_top(c, 30);
        bar &= at_bar(c, c.h - 63, c.h - 47) && !at_bar(c, c.h - 100, c.h - 84) && !at_bar(c, c.h - 40, c.h - 24) && bar_room(c) == c.w - 48;
        view &= view_right(c) == c.w - 50 && view_baseline(c) == c.h - 17.5f;
    }
    CHECK(net, "layout: the network window, the same from the top right at every canvas size");
    CHECK(bar, "layout: the bottom bar's line, the same from the bottom (it was a share of the canvas: not known on very small or large ones)");
    CHECK(view, "layout: the Change View hint, the same from the bottom right");
    CHECK(view_right(C[0]) == 960 && view_baseline(C[0]) == 550.5f && below_bar_top(C[0], 483) && !below_bar_top(C[0], 482), "layout: the places measured at 1010x568");
    CHECK(!at_network(none, 5000, 20) && !at_bar(none, 500, 516), "layout: no canvas known yet, nothing is anywhere");
    CHECK(fabsf(title_stretch(4 / 3.0f) - 1) < 1e-6f && fabsf(title_stretch(16 / 9.0f) - 4 / 3.0f) < 1e-6f && fabsf(title_stretch(16 / 10.0f) - 1.2f) < 1e-6f && title_stretch(0) == 1, "layout: the title screen's stretch: none on a 4:3 screen, a third at 16:9");
    CHECK(far_edge(626, 600, 40) == 26 && far_edge(626, 500, 40) == 40 && far_edge(0, 600, 40) == 40, "layout: a viewport kept on the canvas");
}
int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IONBF, 0);       /* every line out before a crash */
    layout_test();
    if (argc < 4) { printf("usage: test.exe <dll> <sheet.bin> <glyphs.bin>\n"); return 2; }
    FILE *f = fopen(argv[2], "rb");
    if (!f) { printf("no sheet\n"); return 2; }
    fseek(f, -(long)sizeof ref, SEEK_END);
    fread(ref, 1, sizeof ref, f);
    fclose(f);

    HMODULE m = LoadLibraryA(argv[1]);
    if (!m) { printf("no dll\n"); return 2; }
    {   /* the build's window: started from a thread of the DLL's own, the caller not waiting (Ashita's /xh build ran
         * CreateProcessA from the addon's thread, under a lock the game's thread waited for, and the game froze) */
        int (*spawn)(const char *, const char *) = (void *)GetProcAddress(m, "xh_spawn");
        int (*spawned)(void) = (void *)GetProcAddress(m, "xh_spawned");
        void (*spawn_release)(void) = (void *)GetProcAddress(m, "xh_spawn_release");
        CHECK(spawn && spawned && spawn_release, "spawn: exported");
        if (spawn && spawned && spawn_release) {
            char sys[MAX_PATH], line[MAX_PATH + 64];
            GetSystemDirectoryA(sys, sizeof sys);
            snprintf(line, sizeof line, "\"%s\\cmd.exe\" /d /c exit 0", sys);
            CHECK(spawned() == -1, "spawn: none yet");
            DWORD t0 = GetTickCount();
            int r = spawn(line, sys);
            DWORD took = GetTickCount() - t0;
            CHECK(r == 1 && spawn(line, sys) == 0, "spawn: started, and not twice at once");
            CHECK(took < 50, "spawn: the caller does not wait for Windows (%lu ms)", took);
            int s = 0;
            for (int i = 0; i < 500 && (s = spawned()) == 0; i++) Sleep(10);
            CHECK(s == 1, "spawn: it ran and ended (%d)", s);
            CHECK(spawned() == -1, "spawn: forgotten once ended");
            snprintf(line, sizeof line, "\"%s\\no-such-program.exe\"", sys);
            CHECK(spawn(line, sys) == 1, "spawn: one Windows will not start is started from the thread too");
            for (int i = 0; i < 500 && (s = spawned()) == 0; i++) Sleep(10);
            CHECK(s == 2 && spawned() == -1, "spawn: told it could not be started, then forgotten (%d)", s);
            snprintf(line, sizeof line, "\"%s\\cmd.exe\" /d /c exit 0", sys);
            CHECK(spawn(line, sys) == 1, "spawn: started again");
            spawn_release();
            Sleep(300);
            CHECK(spawned() == -1 && spawn(line, sys) == 1, "spawn: let go of, another can be started");
            for (int i = 0; i < 500 && (s = spawned()) == 0; i++) Sleep(10);
            CHECK(s == 1, "spawn: that one ended (%d)", s);
        }
    }
    int (*install)(void *, const char *, const char *) = (void *)GetProcAddress(m, "xh_install");
    void (*layout)(int, int, float) = (void *)GetProcAddress(m, "xh_layout");
    void (*size)(float) = (void *)GetProcAddress(m, "xh_size");
    int (*uninstall)(void) = (void *)GetProcAddress(m, "xh_uninstall");
    void (*config)(int, int, int, float) = (void *)GetProcAddress(m, "xh_config");
    int (*logf)(const char *, int) = (void *)GetProcAddress(m, "xh_log");
    void (*stats)(double *) = (void *)GetProcAddress(m, "xh_stats");
    dbg_bound = (void *)GetProcAddress(m, "xh_debug_bound");

    WNDCLASSA wc = { 0 }; wc.lpfnWndProc = DefWindowProcA; wc.hInstance = GetModuleHandleA(NULL); wc.lpszClassName = "hdnt";
    RegisterClassA(&wc);
    HWND w = CreateWindowA("hdnt", "hdnt", WS_OVERLAPPEDWINDOW, 0, 0, 640, 360, NULL, NULL, wc.hInstance, NULL);
    IDirect3D8 *d3d = Direct3DCreate8(D3D_SDK_VERSION);
    D3DDISPLAYMODE dm; IDirect3D8_GetAdapterDisplayMode(d3d, 0, &dm);
    D3DPRESENT_PARAMETERS pp = { 0 };
    pp.BackBufferWidth = 1280; pp.BackBufferHeight = 720; pp.BackBufferFormat = dm.Format; pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.Windowed = TRUE; pp.hDeviceWindow = w; pp.EnableAutoDepthStencil = TRUE; pp.AutoDepthStencilFormat = D3DFMT_D16;
    pp.Flags = D3DPRESENTFLAG_LOCKABLE_BACKBUFFER;
    IDirect3DDevice8 *dev = NULL;
    HRESULT hr = IDirect3D8_CreateDevice(d3d, 0, D3DDEVTYPE_HAL, w, D3DCREATE_SOFTWARE_VERTEXPROCESSING, &pp, &dev);
    if (FAILED(hr)) { printf("CreateDevice failed %#lx\n", hr); return 2; }
    {   /* which Direct3D 8 runs the test: the d3d8.dll loaded (a wrapper beside the program wins the DLL search) and
         * what it draws with under it (tools\wrappers.ps1) */
        char p[MAX_PATH] = "?"; HMODULE m = GetModuleHandleA("d3d8.dll");
        if (m) GetModuleFileNameA(m, p, sizeof p);
        printf("d3d8.dll: %s; under it:%s%s%s%s\n", p, GetModuleHandleA("d3d9.dll") ? " d3d9" : "", GetModuleHandleA("d3d11.dll") ? " d3d11" : "",
               GetModuleHandleA("d3d12.dll") ? " d3d12" : "", GetModuleHandleA("vulkan-1.dll") ? " vulkan" : "");
    }

    /* the game's sheet as xiperf's no-compression leaves it: A8R8G8B8, alpha from DXT3 (4 bits x 17) */
    IDirect3DTexture8 *font = NULL, *other = NULL, *fdxt = NULL;
    IDirect3DDevice8_CreateTexture(dev, 256, 256, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &font);
    IDirect3DDevice8_CreateTexture(dev, 256, 256, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &other);
    D3DLOCKED_RECT lr;
    IDirect3DTexture8_LockRect(font, 0, &lr, NULL, 0);
    for (int y = 0; y < 256; y++) for (int x = 0; x < 256; x++) {
        const uint8_t *b = ref + ((y >> 2) * 64 + (x >> 2)) * 16; int i = (y & 3) * 4 + (x & 3);
        ((uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch))[x] = ((uint32_t)(((b[i >> 1] >> ((i & 1) * 4)) & 15) * 17) << 24) | 0xffffff;
    }
    IDirect3DTexture8_UnlockRect(font, 0);
    IDirect3DTexture8_LockRect(other, 0, &lr, NULL, 0);
    for (int y = 0; y < 256; y++) for (int x = 0; x < 256; x++) ((uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch))[x] = (uint32_t)(x * 7 + y * 13) << 24;
    IDirect3DTexture8_UnlockRect(other, 0);
    int have_dxt = SUCCEEDED(IDirect3DDevice8_CreateTexture(dev, 256, 256, 1, 0, D3DFMT_DXT3, D3DPOOL_MANAGED, &fdxt));
    if (have_dxt) {
        IDirect3DTexture8_LockRect(fdxt, 0, &lr, NULL, 0);
        for (int by = 0; by < 64; by++) memcpy((uint8_t *)lr.pBits + by * lr.Pitch, ref + by * 1024, 1024);
        IDirect3DTexture8_UnlockRect(fdxt, 0);
    }

    void **vt = *(void ***)dev;
    void *setTex = vt[61], *present = vt[15];
    CHECK(install(dev, argv[2], argv[3]) == 0, "install");
    CHECK(vt[61] != setTex, "SetTexture hooked");

    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    IDirect3DBaseTexture8 *hd = bound(dev);
    CHECK(hd && hd != (IDirect3DBaseTexture8 *)font, "font sheet swapped for the HD sheet on the back buffer");
    D3DSURFACE_DESC sd; IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)hd, 0, &sd);
    CHECK(sd.Width == 1024 && IDirect3DBaseTexture8_GetLevelCount(hd) == 11, "HD sheet 1024 px, %lu levels", IDirect3DBaseTexture8_GetLevelCount(hd));
    IDirect3DDevice8_SetTexture(dev, 1, (IDirect3DBaseTexture8 *)font);
    IDirect3DBaseTexture8 *t1 = NULL; IDirect3DDevice8_GetTexture(dev, 1, &t1); if (t1) IDirect3DBaseTexture8_Release(t1);
    CHECK(t1 == (IDirect3DBaseTexture8 *)font, "stage 1 untouched");
    IDirect3DDevice8_SetTexture(dev, 1, NULL);
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)other);
    CHECK(bound(dev) == (IDirect3DBaseTexture8 *)other, "other 256x256 texture not swapped");
    if (have_dxt) {
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)fdxt);
        CHECK(bound(dev) == hd, "DXT3 copy of the sheet recognised too");
        /* two sheets in turn, as with ximap's own copy of the game's (each was read again at every change, two full
         * reads a frame: 12 to 14 ms a frame on a Mac under VanaCore with its front end's thread) */
        double was[16], now[16]; int both = 1; stats(was);
        for (int i = 0; i < 20; i++) {
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)(i & 1 ? fdxt : font));
            both &= bound(dev) == hd;
        }
        stats(now);
        CHECK(both, "two font sheets in turn: both swapped");
        CHECK(now[3] - was[3] <= 1, "two font sheets in turn: not read again (%.0f reads in 20 changes)", now[3] - was[3]);
    }

    /* the menu canvas: a small render target */
    IDirect3DTexture8 *canvas = NULL; IDirect3DSurface8 *cs = NULL, *bb = NULL, *zs = NULL;
    IDirect3DDevice8_CreateTexture(dev, 1010, 568, 1, D3DUSAGE_RENDERTARGET, dm.Format, D3DPOOL_DEFAULT, &canvas);
    IDirect3DTexture8_GetSurfaceLevel(canvas, 0, &cs);
    IDirect3DDevice8_GetRenderTarget(dev, &bb); IDirect3DDevice8_GetDepthStencilSurface(dev, &zs);
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    IDirect3DDevice8_SetRenderTarget(dev, cs, NULL);
    CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "original sheet back when the menu canvas becomes the target");
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "original sheet bound on the menu canvas");
    IDirect3DDevice8_SetRenderTarget(dev, bb, zs);
    CHECK(bound(dev) == hd, "HD sheet again on the back buffer");

    /* a draw with names always on top: depth test off during the draw, restored after */
    config(1, 2, 1, -1);
    char logpath[MAX_PATH]; GetTempPathA(MAX_PATH, logpath); strcat(logpath, "xh_test.log");
    CHECK(logf(logpath, 2) == 0, "frame log armed");
    struct { float x, y, z, rhw; DWORD c; float u, v; } q[4] = {
        { 10, 10, 0.5f, 1, 0xffffffff, 0, 0 }, { 110, 10, 0.5f, 1, 0xffffffff, 0.1f, 0 },
        { 10, 60, 0.5f, 1, 0xffffffff, 0, 0.1f }, { 110, 60, 0.5f, 1, 0xffffffff, 0.1f, 0.1f } };
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ZENABLE, D3DZB_TRUE);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_MIPFILTER, D3DTEXF_NONE);
    IDirect3DDevice8_SetVertexShader(dev, D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1);
    IDirect3DDevice8_BeginScene(dev);
    hr = IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
    IDirect3DDevice8_EndScene(dev);
    CHECK(SUCCEEDED(hr), "draw with the HD sheet");
    DWORD z = 0, mip = 9;
    IDirect3DDevice8_GetRenderState(dev, D3DRS_ZENABLE, &z); IDirect3DDevice8_GetTextureStageState(dev, 0, D3DTSS_MIPFILTER, &mip);
    CHECK(z == D3DZB_TRUE && mip == D3DTEXF_NONE, "depth test and mip filter restored after the draw");
    IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
    IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
    f = fopen(logpath, "r");
    char line[512] = { 0 };
    if (f) { fgets(line, sizeof line, f); fclose(f); }
    CHECK(strstr(line, "DPUP") && strstr(line, "swapped 1"), "frame log: %.90s", line);

    /* the depth nudge: a perspective projection (near 1, far 100), a quad 10 units away, nudged 2 units */
    D3DMATRIX pm = { 0 };
    pm.m[0][0] = pm.m[1][1] = 1; pm.m[2][2] = 100.0f / 99; pm.m[3][2] = -100.0f / 99; pm.m[2][3] = 1;
    IDirect3DDevice8_SetTransform(dev, D3DTS_PROJECTION, &pm);
    for (int i = 0; i < 4; i++) q[i].z = pm.m[2][2] + pm.m[3][2] / 10;
    config(1, 1, 1, 2.0f);
    double s[11]; stats(s); double before = s[8];
    IDirect3DDevice8_BeginScene(dev);
    hr = IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
    IDirect3DDevice8_EndScene(dev);
    stats(s);
    CHECK(SUCCEEDED(hr) && s[8] == before + 1, "draw nudged toward the camera");
    CHECK(q[0].z == pm.m[2][2] + pm.m[3][2] / 10, "the game's vertex data left as it was");
    CHECK(s[0] == 1 && s[2] >= 1, "stats: found %g, swaps %g, draws %g, checked %g, rejected %g, rt full %g, bb %g, frames %g, nudged %g", s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8]);

    /* relayout: "Zof" drawn as the game does (one quad per glyph, cells side by side, 4 px per texel) */
    config(1, 0, 1, -1);
    layout(1, 0, 1.5f);
    struct gl { short cx, cy, cw, ch; unsigned short cp, kind; float base, adv; unsigned short fs[4], is[4]; float ox, oy, sq; unsigned short set, res; } __attribute__((packed)) gls[1024];
    unsigned hdr[5] = { 0 };
    f = fopen(argv[3], "rb");
    if (f) { fseek(f, 4, SEEK_SET); fread(hdr, 4, 5, f); fseek(f, 8, SEEK_CUR); fread(gls, sizeof gls[0], hdr[3] < 1024 ? hdr[3] : 1024, f); fclose(f); }
    {   /* one baseline for every nameplate cell of a row's height (the game's pixels put a few a texel higher) */
        float b1 = -1, b6 = -2;
        for (unsigned k = 0; k < hdr[3] && k < 1024; k++) if (gls[k].set == 0 && !gls[k].res && gls[k].kind == 0) {
            if (gls[k].cp == '1') b1 = gls[k].base;
            if (gls[k].cp == '6') b6 = gls[k].base;
        }
        CHECK(b1 == b6, "digits share a baseline (1: %.2f, 6: %.2f)", b1, b6);
    }
    const char *word = "Zof";
    struct { float x, y, z, rhw; DWORD c; float u, v; } gq[3][4];
    float x = 300, y = 200, S = 4;
    for (int i = 0; i < 3; i++) {
        struct gl *g = NULL;
        for (unsigned k = 0; k < hdr[3] && !g; k++) if (gls[k].cp == (unsigned char)word[i] && gls[k].set == 0 && !gls[k].res) g = &gls[k];
        if (!g) { CHECK(0, "glyph %c in the atlas", word[i]); break; }
        float x1 = x + g->cw * S, y1 = y + g->ch * S, u0 = g->cx / 256.0f, v0 = g->cy / 256.0f, u1 = (g->cx + g->cw) / 256.0f, v1 = (g->cy + g->ch) / 256.0f;
        float vv[4][4] = { { x, y, u0, v0 }, { x1, y, u1, v0 }, { x, y1, u0, v1 }, { x1, y1, u1, v1 } };
        for (int k = 0; k < 4; k++) { gq[i][k].x = vv[k][0]; gq[i][k].y = vv[k][1]; gq[i][k].z = 0.5f; gq[i][k].rhw = 1; gq[i][k].c = 0xff808080; gq[i][k].u = vv[k][2]; gq[i][k].v = vv[k][3]; }
        x = x1;
    }
    float left = gq[0][0].x, right = gq[2][1].x;
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ZENABLE, D3DZB_FALSE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, TRUE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_SRCBLEND, D3DBLEND_SRCALPHA);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_DESTBLEND, D3DBLEND_INVSRCALPHA);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLOROP, D3DTOP_MODULATE2X);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ALPHAOP, D3DTOP_MODULATE4X);
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    for (int pass = 0; pass < 2; pass++) {
        layout(1, pass, -1000);
        IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0, 1, 0);
        IDirect3DDevice8_BeginScene(dev);
        stats(s); double runs = s[9], glyphs = s[10];
        for (int i = 0; i < 3; i++) IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, gq[i], sizeof gq[i][0]);
        stats(s);
        CHECK(s[9] == runs, "%s: glyphs collected, nothing drawn yet", pass ? "sqex" : "font spacing");
        /* a state change only ends the name if it is still in effect at the next glyph; anything else drawn, or the
         * end of the scene, draws it (with the states it was collected under), and leaves the game's state set */
        DWORD aref0 = 0; IDirect3DDevice8_GetRenderState(dev, D3DRS_ALPHAREF, &aref0);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHAREF, 7 + pass);
        stats(s);
        CHECK(s[9] == runs, "%s: a state change alone does not end the name", pass ? "sqex" : "font spacing");
        IDirect3DDevice8_EndScene(dev);
        stats(s);
        CHECK(s[9] == runs + 1 && s[10] == glyphs + 3, "%s: drawn as one name of 3 glyphs (names %g, glyphs %g)", pass ? "sqex" : "font spacing", s[9], s[10]);
        DWORD aref1 = 0; IDirect3DDevice8_GetRenderState(dev, D3DRS_ALPHAREF, &aref1);
        CHECK(aref1 == (DWORD)(7 + pass) && aref0 != aref1, "%s: the game's state left as it set it (%lu)", pass ? "sqex" : "font spacing", (unsigned long)aref1);
        IDirect3DSurface8 *b2 = NULL; D3DLOCKED_RECT lb;
        int minx = 99999, maxx = -1, n = 0;
        if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &b2)) && SUCCEEDED(IDirect3DSurface8_LockRect(b2, &lb, NULL, D3DLOCK_READONLY))) {
            for (int yy = 150; yy < 330; yy++) for (int xx = 0; xx < 1280; xx++) {
                unsigned px = ((unsigned *)((char *)lb.pBits + yy * lb.Pitch))[xx] & 0xffffff;
                if (((px >> 8) & 255) > 24) { n++; if (xx < minx) minx = xx; if (xx > maxx) maxx = xx; }
            }
            IDirect3DSurface8_UnlockRect(b2);
        }
        if (b2) IDirect3DSurface8_Release(b2);
        float mid = (minx + maxx) / 2.0f, want = (left + right) / 2;
        CHECK(n > 2000 && fabsf(mid - want) < 12, "%s: %d pixels drawn, x %d..%d, centre %.0f (game's %.0f)", pass ? "sqex" : "font spacing", n, minx, maxx, mid, want);
        if (pass == 0) printf("      (the game's cells span %.0f..%.0f)\n", left, right);
    }
    IDirect3DDevice8_BeginScene(dev);
    stats(s); double runs = s[9];
    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, gq[0], sizeof gq[0][0]);
    IDirect3DDevice8_EndScene(dev);
    stats(s);
    CHECK(s[9] == runs + 1, "a name left collected is drawn by EndScene");

    /* the icon drawn just left of a name (another texture) moves with it; one that isn't next to a name draws as is */
    IDirect3DTexture8 *icon = NULL;
    IDirect3DDevice8_CreateTexture(dev, 64, 64, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &icon);
    IDirect3DTexture8_LockRect(icon, 0, &lr, NULL, 0);
    for (int yy = 0; yy < 64; yy++) for (int xx = 0; xx < 64; xx++) ((unsigned *)((char *)lr.pBits + yy * lr.Pitch))[xx] = 0xffff0000;
    IDirect3DTexture8_UnlockRect(icon, 0);
    struct { float x, y, z, rhw; DWORD c; float u, v; } iq[4];
    float ix1 = gq[0][0].x, ix0 = ix1 - 40, iy0 = gq[0][0].y + 10, iy1 = iy0 + 40;
    float iv[4][4] = { { ix0, iy0, 0, 0 }, { ix1, iy0, 1, 0 }, { ix0, iy1, 0, 1 }, { ix1, iy1, 1, 1 } };
    for (int k = 0; k < 4; k++) { iq[k].x = iv[k][0]; iq[k].y = iv[k][1]; iq[k].z = 0.5f; iq[k].rhw = 1; iq[k].c = 0xff808080; iq[k].u = iv[k][2]; iq[k].v = iv[k][3]; }
    layout(1, 0, 1.5f);
    for (int pass = 0; pass < 2; pass++) {
        IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0, 1, 0);
        IDirect3DDevice8_BeginScene(dev);
        stats(s); double runs0 = s[9];
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)icon);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHAREF, 96);       /* as the game draws the ? icon */
        IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, iq, sizeof iq[0]);
        if (pass == 0) {
            IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHAREF, 0);    /* ... and the name after it */
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            for (int i = 0; i < 3; i++) IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, gq[i], sizeof gq[i][0]);
        }
        IDirect3DDevice8_EndScene(dev);
        stats(s);
        IDirect3DSurface8 *b2 = NULL; D3DLOCKED_RECT lb;
        int rminx = 99999, rn = 0, gminx = 99999;
        if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &b2)) && SUCCEEDED(IDirect3DSurface8_LockRect(b2, &lb, NULL, D3DLOCK_READONLY))) {
            for (int yy = 150; yy < 330; yy++) for (int xx = 0; xx < 1280; xx++) {
                unsigned px = ((unsigned *)((char *)lb.pBits + yy * lb.Pitch))[xx] & 0xffffff;
                int r = (px >> 16) & 255, g = (px >> 8) & 255;
                if (r > 200 && g < 60) { rn++; if (xx < rminx) rminx = xx; }
                else if (g > 24 && xx < gminx) gminx = xx;
            }
            IDirect3DSurface8_UnlockRect(b2);
        }
        if (b2) IDirect3DSurface8_Release(b2);
        if (pass == 0)
            CHECK(s[9] == runs0 + 1 && rn > 1000 && rminx > ix0 + 10 && rminx < gminx,
                  "icon moved with the name: icon from x %d (game's %.0f), name from x %d", rminx, ix0, gminx);
        else
            CHECK(rn > 1000 && abs(rminx - (int)ix0) <= 1, "an icon with no name after it drawn where the game put it (x %d)", rminx);
    }
    IDirect3DTexture8_Release(icon);
    { DWORD ar = 0; IDirect3DDevice8_GetRenderState(dev, D3DRS_ALPHAREF, &ar); CHECK(ar == 96, "alpha-test reference left as the game set it (%lu)", ar); }

    /* a name's hyphen (the small font's cell, "Yurugu-Homurugu") in Square Enix's spacing: in the middle of the room
     * between the letters either side (0.14.33: it sat against the one after) */
    {
        struct gl *gu = NULL, *gh = NULL, *gH = NULL;
        for (unsigned k = 0; k < hdr[3] && k < 1024; k++) {
            if (gls[k].set == 0 && !gls[k].res && gls[k].kind == 0 && gls[k].cp == 'u') gu = &gls[k];
            if (gls[k].set == 0 && !gls[k].res && gls[k].kind == 0 && gls[k].cp == 'H') gH = &gls[k];
            if (gls[k].set == 0 && gls[k].kind == 1 && gls[k].cp == '-') gh = &gls[k];
        }
        CHECK(gu && gh && gH, "the names' u, hyphen and H in the atlas");
        void (*style)(int, int, float, float) = (void *)GetProcAddress(m, "xh_style");
        if (gu && gh && gH && style) {
            struct gl *seq[3] = { gu, gh, gH };
            struct { float x, y, z, rhw; DWORD c; float u, v; } nq[3][4];
            float x0 = 400, y0 = 400;
            for (int i = 0; i < 3; i++) {
                struct gl *g = seq[i];
                float x1 = x0 + g->cw * 4, yt = y0 + (gu->ch - g->ch) * 4 * (g == gh ? 0.5f : 1), y1 = yt + g->ch * 4;   /* (the hyphen's cell about mid-height) */
                float u0 = g->cx / 256.0f, v0 = g->cy / 256.0f, u1 = (g->cx + g->cw) / 256.0f, v1 = (g->cy + g->ch) / 256.0f;
                float vv[4][4] = { { x0, yt, u0, v0 }, { x1, yt, u1, v0 }, { x0, y1, u0, v1 }, { x1, y1, u1, v1 } };
                for (int k = 0; k < 4; k++) { nq[i][k].x = vv[k][0]; nq[i][k].y = vv[k][1]; nq[i][k].z = 0.5f; nq[i][k].rhw = 1; nq[i][k].c = 0xff808080; nq[i][k].u = vv[k][2]; nq[i][k].v = vv[k][3]; }
                x0 = x1;
            }
            style(0, 1, -1000, -1);
            IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0, 1, 0);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            IDirect3DDevice8_BeginScene(dev);
            for (int i = 0; i < 3; i++) IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, nq[i], sizeof nq[i][0]);
            IDirect3DDevice8_EndScene(dev);
            style(0, 0, 1.5f, -1);
            /* the columns with the letters' fill (light), left to right: u, the hyphen, H, and the room between */
            int col[1280] = { 0 };
            IDirect3DSurface8 *b3 = NULL; D3DLOCKED_RECT l3;
            if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &b3)) && SUCCEEDED(IDirect3DSurface8_LockRect(b3, &l3, NULL, D3DLOCK_READONLY))) {
                for (int yy = 330; yy < 560; yy++) for (int xx = 300; xx < 700; xx++)
                    if ((((unsigned *)((char *)l3.pBits + yy * l3.Pitch))[xx] >> 8 & 255) > 60) col[xx] = 1;
                IDirect3DSurface8_UnlockRect(b3);
            }
            if (b3) IDirect3DSurface8_Release(b3);
            int seg[8][2], ns = 0;
            for (int xx = 300; xx < 700; xx++) if (col[xx] && !col[xx - 1]) { if (ns < 8) seg[ns][0] = xx; } else if (!col[xx] && col[xx - 1] && ns < 8) seg[ns++][1] = xx;
            int before = ns == 3 ? seg[1][0] - seg[0][1] : -1, after = ns == 3 ? seg[2][0] - seg[1][1] : -1;
            CHECK(ns == 3 && before > 0 && after > 0 && abs(before - after) <= 2,
                  "a name's hyphen in Square Enix's spacing: centred between its letters (%d px before, %d after; %d pieces)", before, after, ns);
        }
        /* and the letters after it as those before: one name, each letter about the middle of the game's cell for it
         * ("Y u r u g u -Homurugu": the ones after it were laid out apart, tight, in 0.14.33 and before) */
        if (gu && gh && gH && style) {
            const char *word = "uHu-HuH";
            int nw = (int)strlen(word);
            struct { float x, y, z, rhw; DWORD c; float u, v; } wq[8][4];
            float cx[8], x0 = 340, y0 = 400;
            for (int i = 0; i < nw; i++) {
                struct gl *g = word[i] == '-' ? gh : word[i] == 'H' ? gH : gu;
                float x1 = x0 + g->cw * 3, yt = y0 + (gu->ch - g->ch) * 3 * (g == gh ? 0.5f : 1), y1 = yt + g->ch * 3;
                float u0 = g->cx / 256.0f, v0 = g->cy / 256.0f, u1 = (g->cx + g->cw) / 256.0f, v1 = (g->cy + g->ch) / 256.0f;
                float vv[4][4] = { { x0, yt, u0, v0 }, { x1, yt, u1, v0 }, { x0, y1, u0, v1 }, { x1, y1, u1, v1 } };
                for (int k = 0; k < 4; k++) { wq[i][k].x = vv[k][0]; wq[i][k].y = vv[k][1]; wq[i][k].z = 0.5f; wq[i][k].rhw = 1; wq[i][k].c = 0xff808080; wq[i][k].u = vv[k][2]; wq[i][k].v = vv[k][3]; }
                cx[i] = (x0 + x1) * 0.5f; x0 = x1;
            }
            style(0, 1, -1000, -1);
            IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0, 1, 0);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            IDirect3DDevice8_BeginScene(dev);
            stats(s); double r0 = s[9];
            for (int i = 0; i < nw; i++) IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, wq[i], sizeof wq[i][0]);
            IDirect3DDevice8_EndScene(dev);
            stats(s); double runs = s[9] - r0;
            style(0, 0, 1.5f, -1);
            int col[1280] = { 0 };
            IDirect3DSurface8 *b3 = NULL; D3DLOCKED_RECT l3;
            if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &b3)) && SUCCEEDED(IDirect3DSurface8_LockRect(b3, &l3, NULL, D3DLOCK_READONLY))) {
                for (int yy = 330; yy < 560; yy++) for (int xx = 200; xx < 900; xx++)
                    if ((((unsigned *)((char *)l3.pBits + yy * l3.Pitch))[xx] >> 8 & 255) > 60) col[xx] = 1;
                IDirect3DSurface8_UnlockRect(b3);
            }
            if (b3) IDirect3DSurface8_Release(b3);
            int seg[16][2], ns = 0;
            for (int xx = 200; xx < 900; xx++) if (col[xx] && !col[xx - 1]) { if (ns < 16) seg[ns][0] = xx; } else if (!col[xx] && col[xx - 1] && ns < 16) seg[ns++][1] = xx;
            float worst = 0; char off[128] = ""; int ok = ns == nw;
            for (int i = 0; ok && i < nw; i++) {
                if (word[i] == '-') continue;
                float d = (seg[i][0] + seg[i][1]) * 0.5f - cx[i];
                if (fabsf(d) > fabsf(worst)) worst = d;
                snprintf(off + strlen(off), sizeof off - strlen(off), " %c%+.0f", word[i], d);
            }
            CHECK(ok && runs == 1 && fabsf(worst) <= 6, "a name with a hyphen in Square Enix's spacing: one run (%g), every letter in its game cell, after the hyphen as before (ink centre from the cell's:%s; %d pieces)",
                  runs, off, ns);
        }
    }

    /* damage numbers (glyph set 1): "72" laid out as its own number, never joined to a name's glyph next to it */
    {
        struct gl *g7 = NULL, *g2 = NULL, *gz = NULL;
        for (unsigned k = 0; k < hdr[3]; k++) {
            if (gls[k].set == 1 && gls[k].cp == '7') g7 = &gls[k];
            if (gls[k].set == 1 && gls[k].cp == '2') g2 = &gls[k];
            if (gls[k].set == 0 && gls[k].cp == 'Z') gz = &gls[k];
        }
        CHECK(g7 && g2 && gz, "damage digits in the atlas (set 1)");
        if (g7 && g2 && gz) {
            struct gl *seq[3] = { gz, g7, g2 };
            struct { float x, y, z, rhw; DWORD c; float u, v; } dq[3][4];
            float dx0 = 300, dy0 = 200;
            for (int i = 0; i < 3; i++) {
                struct gl *g = seq[i];
                float x1 = dx0 + g->cw * 4, y1 = dy0 + g->ch * 4, u0 = g->cx / 256.0f, v0 = g->cy / 256.0f, u1 = (g->cx + g->cw) / 256.0f, v1 = (g->cy + g->ch) / 256.0f;
                float vv[4][4] = { { dx0, dy0, u0, v0 }, { x1, dy0, u1, v0 }, { dx0, y1, u0, v1 }, { x1, y1, u1, v1 } };
                for (int k = 0; k < 4; k++) { dq[i][k].x = vv[k][0]; dq[i][k].y = vv[k][1]; dq[i][k].z = 0.5f; dq[i][k].rhw = 1; dq[i][k].c = 0xff808080; dq[i][k].u = vv[k][2]; dq[i][k].v = vv[k][3]; }
                dx0 = x1;
            }
            void (*style)(int, int, float, float) = (void *)GetProcAddress(m, "xh_style");
            style(1, 0, 1.0f, 1.0f);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            IDirect3DDevice8_BeginScene(dev);
            stats(s); double runs0 = s[9], glyphs0 = s[10];
            for (int i = 0; i < 3; i++) IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, dq[i], sizeof dq[i][0]);
            IDirect3DDevice8_EndScene(dev);
            stats(s);
            CHECK(s[9] == runs0 + 2 && s[10] == glyphs0 + 3, "a name glyph and a damage number side by side: 2 runs (names %g, glyphs %g)", s[9] - runs0, s[10] - glyphs0);
            /* Names shown: a name the list hides is not drawn (no run laid out), one it does not is; "all" hides any */
            void (*hidenames)(int, const char *) = (void *)GetProcAddress(m, "xh_hidenames");
            CHECK(hidenames != NULL, "xh_hidenames exported");
            /* the crash recorder: its dump and report written (here: beside the atlas, in crashes\) */
            int (*crashtest)(void) = (void *)GetProcAddress(m, "xh_crashtest");
            int cw = crashtest ? crashtest() : 0;
            CHECK(cw == 3, "the crash recorder writes its minidump and its report (%d)", cw);
            if (hidenames) {
                const char *lists[3] = { "Shantotto\nZ", "Shantotto", "" };
                int all[3] = { 0, 0, 1 }, want[3] = { 0, 1, 0 };
                for (int k = 0; k < 3; k++) {
                    hidenames(all[k], lists[k]);
                    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
                    IDirect3DDevice8_BeginScene(dev);
                    stats(s); double r0 = s[9];
                    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, dq[0], sizeof dq[0][0]);
                    IDirect3DDevice8_EndScene(dev);
                    stats(s);
                    CHECK(s[9] == r0 + want[k], "names shown, list %d: the name \"Z\" %s (runs %g)", k, want[k] ? "drawn" : "hidden", s[9] - r0);
                }
                hidenames(0, "");
            }
            /* The distance row (xirange's text, from its shared block): drawn only in the Target window, so with names
             * alone on screen it is not drawn (never drawn: frames since, ~0) and no run is added (the window's own
             * replay check: replay_cap.exe ... targetrow=12.34). The retired title-row text: kept, never drawn. */
            void (*trowon)(int) = (void *)GetProcAddress(m, "xh_targetrowon");
            unsigned (*trow)(void) = (void *)GetProcAddress(m, "xh_targetrow");
            unsigned (*ttext)(const char *, unsigned, float, float, float) = (void *)GetProcAddress(m, "xh_targettext");
            CHECK(trowon && trow, "xh_targetrowon, xh_targetrow exported");
            /* whether xihdui shows the distance at all (xirange then never draws its own): with the row on, yes, a
             * Target window on screen or not; with it off (and the Network window's off), no */
            int (*dist_on)(void) = (void *)GetProcAddress(m, "xh_distance_on");
            if (trowon && dist_on) {
                trowon(1); int on1 = dist_on(); trowon(0); int on0 = dist_on();
                CHECK(on1 == 1 && on0 == 0, "xh_distance_on: %d with the row on, %d with it off", on1, on0);
            } else CHECK(0, "xh_distance_on exported");
            /* what xihdui gives its true shape (xiwide asks before doing its own): the letters by the shape setting; an
             * unknown name never */
            int (*shapes)(const char *) = (void *)GetProcAddress(m, "xh_shapes");
            void (*shape)(int) = (void *)GetProcAddress(m, "xh_shape");
            if (shapes && shape) {
                shape(1); int g1 = shapes("glyphs"); shape(0); int g0 = shapes("glyphs");
                CHECK(g1 == 1 && g0 == 0 && shapes("nothing") == 0 && shapes(NULL) == 0, "xh_shapes: glyphs %d with the true shape, %d without; unknown 0", g1, g0);
            } else CHECK(0, "xh_shapes exported");
            CHECK(ttext && ttext("12.34", 0xff50e050, 50, -2, 0.85f) == ~0u && GetProcAddress(m, "xh_targetside") != NULL,
                  "xh_targettext, xh_targetside kept for xirange 0.1 (never drawn)");
            if (trowon && trow) {
                trowon(1);
                IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
                IDirect3DDevice8_BeginScene(dev);
                stats(s); double r0 = s[9];
                IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, dq[0], sizeof dq[0][0]);
                IDirect3DDevice8_EndScene(dev);
                IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
                stats(s);
                unsigned since = trow();
                trowon(0);
                CHECK(s[9] == r0 + 1 && since == ~0u, "distance row with no Target window: not drawn (runs %g, frames since drawn %u)", s[9] - r0, since);
            }
        }
    }

    /* the 4x menu canvas: a 320x180 canvas composited full screen; once found, glyphs drawn on it are laid out in HD
     * (left-aligned), while on a plain small render target they are not */
    {
        IDirect3DTexture8 *cv = NULL; IDirect3DSurface8 *cvs = NULL, *bb2 = NULL, *zs2 = NULL;
        IDirect3DDevice8_CreateTexture(dev, 320, 180, 1, D3DUSAGE_RENDERTARGET, dm.Format, D3DPOOL_DEFAULT, &cv);
        IDirect3DTexture8_GetSurfaceLevel(cv, 0, &cvs);
        IDirect3DDevice8_GetRenderTarget(dev, &bb2); IDirect3DDevice8_GetDepthStencilSurface(dev, &zs2);
        struct { float x, y, z, rhw; DWORD c; float u, v; } comp[4] = {
            { 0, 0, 0, 1, 0xffffffff, 0, 0 }, { 1280, 0, 0, 1, 0xffffffff, 1, 0 }, { 0, 720, 0, 1, 0xffffffff, 0, 1 }, { 1280, 720, 0, 1, 0xffffffff, 1, 1 } };
        for (int fr = 0; fr < 2; fr++) {
            stats(s); double runs0 = s[9];
            IDirect3DDevice8_SetRenderTarget(dev, cvs, NULL);
            IDirect3DDevice8_BeginScene(dev);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            for (int i = 0; i < 3; i++) {
                typeof(gq[0][0]) q2[4];
                for (int k = 0; k < 4; k++) { q2[k] = gq[i][k]; q2[k].x = (gq[i][k].x - 300) / 4 + 20; q2[k].y = (gq[i][k].y - 200) / 4 + 20; }
                IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q2, sizeof q2[0]);
            }
            double glyphs_menu = s[10];
            if (fr == 1 && getenv("XH_TESTLOG")) logf(getenv("XH_TESTLOG"), 1);
            if (fr == 1) {
                /* numbers the game's way: drawn from the right, each cell overlapping the last by a pixel */
                const char *num = "1163";
                float xr = 200, sc = 9.0f / 19.0f;
                for (int i = 3; i >= 0; i--) {
                    struct gl *g = NULL;
                    for (unsigned k = 0; k < hdr[3] && !g; k++) if (gls[k].cp == (unsigned char)num[i] && gls[k].set == 0 && !gls[k].res && gls[k].kind == 0) g = &gls[k];
                    if (!g) { CHECK(0, "digit %c in the atlas", num[i]); break; }
                    float w = g->cw * sc, h = g->ch * sc, u0 = g->cx / 256.0f, v0 = g->cy / 256.0f, u1 = (g->cx + g->cw) / 256.0f, v1 = (g->cy + g->ch) / 256.0f;
                    float vv[4][4] = { { xr - w, 100, u0, v0 }, { xr, 100, u1, v0 }, { xr - w, 100 + h, u0, v1 }, { xr, 100 + h, u1, v1 } };
                    typeof(gq[0][0]) q2[4];
                    for (int k = 0; k < 4; k++) { q2[k] = gq[0][k]; q2[k].x = vv[k][0]; q2[k].y = vv[k][1]; q2[k].u = vv[k][2]; q2[k].v = vv[k][3]; }
                    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q2, sizeof q2[0]);
                    xr -= w - 1;
                }
                /* the small font: rectangles a texel taller than the glyph (the game's vary), one pixel per texel, on
                 * one baseline, and two pixels left for a space the game does not draw */
                const char *w2 = "Job Lv";
                float x2 = 20;
                for (int i = 0; w2[i]; i++) {
                    if (w2[i] == ' ') { x2 += 2; continue; }
                    /* as the game does around every menu glyph: blending off, then on again before the next */
                    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, FALSE);
                    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ADDRESSU, D3DTADDRESS_CLAMP);
                    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ADDRESSU, D3DTADDRESS_WRAP);
                    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, TRUE);
                    struct gl *g = NULL;
                    for (unsigned k = 0; k < hdr[3] && !g; k++) if (gls[k].cp == (unsigned char)w2[i] && gls[k].set == 2 && gls[k].kind == 3) g = &gls[k];
                    if (!g) { CHECK(0, "small-font %c in the atlas", w2[i]); break; }
                    float rx = g->cx, ry = g->cy - 1, rw = g->cw, rh = g->ch + 1;
                    float y0 = 150 - (g->cy - ry + g->base);
                    float vv[4][4] = { { x2, y0, rx / 256, ry / 256 }, { x2 + rw, y0, (rx + rw) / 256, ry / 256 },
                                       { x2, y0 + rh, rx / 256, (ry + rh) / 256 }, { x2 + rw, y0 + rh, (rx + rw) / 256, (ry + rh) / 256 } };
                    typeof(gq[0][0]) q2[4];
                    for (int k = 0; k < 4; k++) { q2[k] = gq[0][k]; q2[k].x = vv[k][0]; q2[k].y = vv[k][1]; q2[k].u = vv[k][2]; q2[k].v = vv[k][3]; }
                    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q2, sizeof q2[0]);
                    x2 += rw;
                }
            }
            if (fr == 1) {
                /* a word drawn out of order, as the game draws "Magic" (M, g, i, a, c): still one word */
                const char *mw = "Magic"; const int order[5] = { 0, 2, 3, 1, 4 };
                float xs[5], x3 = 20;
                struct gl *gg[5] = { 0 };
                for (int i = 0; i < 5; i++) {
                    for (unsigned k = 0; k < hdr[3] && !gg[i]; k++) if (gls[k].cp == (unsigned char)mw[i] && gls[k].set == 2 && gls[k].kind == 3) gg[i] = &gls[k];
                    if (!gg[i]) break;
                    xs[i] = x3; x3 += gg[i]->cw - 1;
                }
                for (int o = 0; o < 5 && gg[4]; o++) {
                    int i = order[o]; struct gl *g = gg[i];
                    float rx = g->cx, ry = g->cy - 1, rw = g->cw, rh = g->ch + 1, y0 = 175 - (g->cy - ry + g->base);
                    float vv[4][4] = { { xs[i], y0, rx / 256, ry / 256 }, { xs[i] + rw, y0, (rx + rw) / 256, ry / 256 },
                                       { xs[i], y0 + rh, rx / 256, (ry + rh) / 256 }, { xs[i] + rw, y0 + rh, (rx + rw) / 256, (ry + rh) / 256 } };
                    typeof(gq[0][0]) q2[4];
                    for (int k = 0; k < 4; k++) { q2[k] = gq[0][k]; q2[k].x = vv[k][0]; q2[k].y = vv[k][1]; q2[k].u = vv[k][2]; q2[k].v = vv[k][3]; }
                    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q2, sizeof q2[0]);
                }
            }
            IDirect3DDevice8_EndScene(dev);
            stats(s); double runs1 = s[9];
            if (fr == 1) CHECK(runs1 == runs0 + 4 && s[10] == glyphs_menu + 17,
                               "menus: a name, a number drawn from the right, small-font words with a gap, a word out of order: 4 runs, 17 glyphs (runs %g, glyphs %g)",
                               runs1 - runs0, s[10] - glyphs_menu);
            IDirect3DDevice8_SetRenderTarget(dev, bb2, zs2);
            IDirect3DDevice8_BeginScene(dev);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)cv);
            IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, comp, sizeof comp[0]);
            IDirect3DDevice8_SetTexture(dev, 0, NULL);
            IDirect3DDevice8_EndScene(dev);
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
            if (fr == 0) CHECK(runs1 == runs0, "glyphs on a small target before the canvas is known: left to the game");
            else {
                CHECK(runs1 >= runs0 + 1, "glyphs on the 4x menu canvas: laid out in HD (names %g)", runs1 - runs0);
                if (runs1 < runs0 + 1) {
                    void (*cstats)(double *) = (void *)GetProcAddress(m, "xh_canvas_stats");
                    double c[24]; cstats(c);
                    printf("      canvas: active %g on %g found %g %gx%g shadow %gx%g redirects %g failures %g; device %#lx\n",
                           c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[10], c[22], (unsigned long)IDirect3DDevice8_TestCooperativeLevel(dev));
                }
            }
        }
        IDirect3DSurface8_Release(cvs); IDirect3DTexture8_Release(cv);
        IDirect3DSurface8_Release(bb2); IDirect3DSurface8_Release(zs2);
    }

    /* size: twice as big around the baseline */
    size(2.0f);
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0, 1, 0);
    IDirect3DDevice8_BeginScene(dev);
    for (int i = 0; i < 3; i++) IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, gq[i], sizeof gq[i][0]);
    IDirect3DDevice8_EndScene(dev);
    {
        IDirect3DSurface8 *b2 = NULL; D3DLOCKED_RECT lb; int miny = 99999, maxy = -1;
        if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &b2)) && SUCCEEDED(IDirect3DSurface8_LockRect(b2, &lb, NULL, D3DLOCK_READONLY))) {
            for (int yy = 0; yy < 720; yy++) for (int xx = 0; xx < 1280; xx++)
                if (((((unsigned *)((char *)lb.pBits + yy * lb.Pitch))[xx]) >> 8 & 255) > 24) { if (yy < miny) miny = yy; if (yy > maxy) maxy = yy; }
            IDirect3DSurface8_UnlockRect(b2);
        }
        if (b2) IDirect3DSurface8_Release(b2);
        CHECK(miny < 200 - 40 && maxy < 200 + 23 * 4 + 20, "size 2: grows upward from the baseline (rows %d..%d, game's cells 200..%d)", miny, maxy, 200 + 23 * 4);
    }
    size(1.0f);

    /* GetTexture answers with what the game bound, not with our HD sheet */
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    CHECK(bound(dev) == hd && game_view(dev) == (IDirect3DBaseTexture8 *)font, "GetTexture gives the game its own sheet back while ours is bound");

    /* a long run of glyphs: more than one run's worth, no overrun */
    {
        stats(s); double runs0 = s[9], glyphs0 = s[10];
        IDirect3DDevice8_BeginScene(dev);
        typeof(gq[0][0]) q2[4];
        float w1 = gq[1][1].x - gq[1][0].x;            /* side by side, as the game draws them */
        for (int i = 0; i < 100; i++) {
            for (int k = 0; k < 4; k++) { q2[k] = gq[1][k]; q2[k].x = gq[1][k].x - gq[1][0].x + 10 + i * w1; }
            IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q2, sizeof q2[0]);
        }
        IDirect3DDevice8_EndScene(dev);
        stats(s);
        CHECK(s[9] == runs0 + 2 && s[10] == glyphs0 + 100, "100 glyphs in a row: 2 runs, 100 glyphs (runs %g, glyphs %g)", s[9] - runs0, s[10] - glyphs0);
    }

    /* the two switches: no art (the game's sheet bound), xihdui off (the game's sheet, nothing collected), and back */
    {
        void (*active)(int) = (void *)GetProcAddress(m, "xh_active");
        void (*hdart)(int) = (void *)GetProcAddress(m, "xh_hdart");
        CHECK(active && hdart, "the switches are exported");
        if (active && hdart) {
            hdart(0); IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "HD art off: the game's sheet bound");
            hdart(1); IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(bound(dev) != (IDirect3DBaseTexture8 *)font, "HD art on again: the HD sheet bound");
            active(0); IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "xihdui off: the game's sheet bound");
            double s0[24]; stats(s0); double runs0 = s0[9];
            IDirect3DDevice8_BeginScene(dev);
            IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, gq[1], sizeof gq[1][0]);
            IDirect3DDevice8_EndScene(dev);
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
            stats(s0);
            CHECK(s0[9] == runs0, "xihdui off: nothing laid out (runs %g)", s0[9] - runs0);
            active(1); IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(bound(dev) != (IDirect3DBaseTexture8 *)font, "xihdui on again: the HD sheet bound");
        }
    }

    {   /* Ashita: the unload asked for from a thread other than the one drawing, made by xihdui's own Present after the
         * next frame; an install (a reload's load) settles one still waiting first */
        int (*later)(void) = (void *)GetProcAddress(m, "xh_uninstall_later");
        CHECK(later != NULL, "unload later: exported");
        if (later) {
            CHECK(later() == 0 && vt[15] != present && vt[61] != setTex, "unload later: asked, still hooked till the next frame");
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(bound(dev) != (IDirect3DBaseTexture8 *)font, "unload later: still drawing in HD meanwhile");
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
            CHECK(vt[15] == present && vt[61] == setTex, "unload later: unhooked after the frame");
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "unload later: the game's own sheet after it");
            CHECK(later() == -1, "unload later: refused when not installed");
            CHECK(install(dev, argv[2], argv[3]) == 0, "unload later: installed again");
            CHECK(later() == 0 && install(dev, argv[2], argv[3]) == 0, "unload later: a load while one waits settles it and installs (not 'still running')");
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(vt[15] != present && bound(dev) != (IDirect3DBaseTexture8 *)font, "unload later: still on frames after (the settled unload not made again)");
        }
    }

    /* the same copy uninstalled and installed again (a same-version reload, /xh build), then a state block made and
     * captured before the game binds stage 0 again: the state block hooks bind back what they note as bound, which
     * must not be the old install's HD sheet (let go of: DXVK's d3d8 crashed on it). The old sheet is kept alive here,
     * so a fault shows as a failed check, not a crash */
    {
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        IDirect3DBaseTexture8 *old = bound(dev);
        if (old) IDirect3DBaseTexture8_AddRef(old);
        CHECK(old && old != (IDirect3DBaseTexture8 *)font && uninstall() == 0 && install(dev, argv[2], argv[3]) == 0,
              "reinstalled while the HD sheet was bound");
        DWORD sb = 0;
        IDirect3DDevice8_CreateStateBlock(dev, D3DSBT_ALL, &sb);
        CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "a state block made first: the game's sheet still bound, not the old HD sheet (%p, old %p)",
              (void *)bound(dev), (void *)old);
        if (sb) IDirect3DDevice8_CaptureStateBlock(dev, sb);
        CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "and one captured (%p)", (void *)bound(dev));
        if (sb) IDirect3DDevice8_DeleteStateBlock(dev, sb);
        if (old) IDirect3DBaseTexture8_Release(old);
    }

    /* another hook installed after xihdui: uninstall leaves it in place, and installing again must not loop */
    dummy_install(dev);
    int r = uninstall();
    CHECK(r == 1, "uninstall under another hook: left in its chain as a pass-through (returned %d)", r);
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "passed through: the game's sheet, not ours");
    d_calls = 0;
    CHECK(install(dev, argv[2], argv[3]) == 0, "install again while chained");
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
    CHECK(d_calls >= 2 && bound(dev) != (IDirect3DBaseTexture8 *)font && bound(dev) != NULL, "working again, no loop (other hook called %d times)", d_calls);
    hd = bound(dev);                     /* the reinstall made a new HD sheet */
    dummy_uninstall();

    /* left in under another hook (unloaded under it), then another copy installed: the old copy's canvas lets go of
     * what it held and only passes calls on (it went on finding the menus' canvas beside the new copy's); loaded again,
     * it works where its hooks still are, its own above its canvas's, and nothing calls itself */
    {
        void (*cstats)(double *) = (void *)GetProcAddress(m, "xh_canvas_stats");
        void (*active1)(int) = (void *)GetProcAddress(m, "xh_active");
        char tmp[MAX_PATH], two[MAX_PATH]; GetTempPathA(MAX_PATH, tmp);
        snprintf(two, sizeof two, "%sxihdui-test-soft.dll", tmp);
        double cs[24] = { 0 };
        dummy_install(dev);
        CHECK(uninstall() == 1, "soft copy: left in under another hook");
        HMODULE m2 = CopyFileA(argv[1], two, FALSE) ? LoadLibraryA(two) : NULL;
        CHECK(m2 && m2 != m && cstats && active1, "soft copy: another copy loaded");
        if (m2 && m2 != m && cstats && active1) {
            int (*install2)(void *, const char *, const char *) = (void *)GetProcAddress(m2, "xh_install");
            int (*uninstall2)(void) = (void *)GetProcAddress(m2, "xh_uninstall");
            void *(*bound2)(DWORD) = (void *)GetProcAddress(m2, "xh_debug_bound");
            cstats(cs);
            CHECK(cs[0] == 1, "soft copy: its canvas still in (only switched off) before (%g)", cs[0]);
            CHECK(install2(dev, argv[2], argv[3]) == 0, "soft copy: the other copy installed");
            cstats(cs);
            CHECK(cs[0] == 0 && cs[2] == 0, "soft copy: its canvas lets go once the other copy is in (active %g, canvas held %g)", cs[0], cs[2]);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(bound2 && bound2(0) != (void *)font && bound2(0) != NULL, "soft copy: the other copy swaps the sheet");
            CHECK(uninstall2() == 0, "soft copy: the other copy uninstalled");
            CHECK(install(dev, argv[2], argv[3]) == 0, "soft copy: loaded again");
            active1(1);                                  /* (the other copy switched it off as it installed) */
            cstats(cs);
            t_dev = dev;
            HANDLE th = CreateThread(NULL, 0, present_thread, NULL, 0, NULL);
            int done = WaitForSingleObject(th, 3000) == WAIT_OBJECT_0;
            CHECK(done, "soft copy: a frame presented, no hook calling itself");
            if (!done) { printf("hung: stopping here\n"); fflush(stdout); ExitProcess(2); }
            CloseHandle(th);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            CHECK(cs[0] == 1 && bound(dev) != (IDirect3DBaseTexture8 *)font && bound(dev) != NULL, "soft copy: its canvas in again (%g), and it swaps the sheet", cs[0]);
        }
        dummy_uninstall();
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        hd = bound(dev);
    }

    /* the same under a hook that speaks the chain protocol: xihdui leaves its chains altogether (both its own hooks and
     * the canvas's), the other hook then calls the device straight; installed again, xihdui works */
    {
        int ru = uninstall();
        CHECK(ru == 0, "uninstall before the protocol test (%d)", ru);
        CHECK(install(dev, argv[2], argv[3]) == 0, "install under the protocol test");
        pdummy_install(dev);
        ru = uninstall();
        CHECK(ru == 0, "unloaded under a hook that speaks the protocol: out of every chain (returned %d)", ru);
        CHECK(vt[61] == (void *)p_SetTexture && p_settex == setTex && vt[15] == (void *)p_Present && p_present == present,
              "the other hook now calls the device straight (SetTexture %s, Present %s)", p_settex == setTex ? "yes" : "no", p_present == present ? "yes" : "no");
        p_calls = 0;
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
        CHECK(p_calls == 2 && bound(dev) == (IDirect3DBaseTexture8 *)font, "and the game's sheet is bound, unswapped (%d calls)", p_calls);
        pdummy_uninstall();
        CHECK(vt[61] == setTex && vt[15] == present, "the other hook gone too: the device's own");
        CHECK(install(dev, argv[2], argv[3]) == 0, "installed again");
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        CHECK(bound(dev) != (IDirect3DBaseTexture8 *)font && bound(dev) != NULL, "working again");
        hd = bound(dev);
    }
    /* a hook that asks to be first (ximap): xihdui loaded after it goes in under it, every time, and leaves from there */
    {
        CHECK(uninstall() == 0, "uninstall before the first-in-chain test");
        pdummy_install(dev); p_first = 1;
        int kept = 1, works = 1, clean = 1;
        for (int k = 0; k < 40; k++) {
            if (install(dev, argv[2], argv[3]) != 0) { works = 0; break; }
            kept &= vt[61] == (void *)p_SetTexture && vt[15] == (void *)p_Present && p_settex != setTex && p_present != present;
            p_calls = 0;
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            works &= p_calls == 1 && bound(dev) != (IDirect3DBaseTexture8 *)font && bound(dev) != NULL;
            clean &= uninstall() == 0 && p_settex == setTex && p_present == present;
        }
        CHECK(kept, "40 loads under a hook that is to be first: it stays on top, xihdui under it");
        CHECK(works, "... seen by it first, and xihdui works");
        CHECK(clean, "... and leaves cleanly each time");
        CHECK(install(dev, argv[2], argv[3]) == 0, "installed under it once more");
        p_first = 0; pdummy_uninstall();            /* (it goes: the slots its, xihdui's hooks put back as it was told) */
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        CHECK(vt[61] != setTex && bound(dev) != (IDirect3DBaseTexture8 *)font && bound(dev) != NULL, "that hook gone: xihdui on top, working");
        hd = bound(dev);
    }
    /* unloaded under a hook that is to be first, which then would not let the canvas's hook out of its chain (it stays
     * there, passing calls through); loaded again: the canvas's hook works where it is, and nothing calls itself (it
     * was placed again under that hook and told to call itself: the game hung on its next frame) */
    {
        CHECK(uninstall() == 0, "uninstall before the left-in-chain test");
        pdummy_install(dev); p_first = 1;
        CHECK(install(dev, argv[2], argv[3]) == 0, "installed under a hook that is to be first");
        p_relinks = 2;                               /* (xihdui's own two hooks let out; the canvas's Present hook kept in) */
        uninstall();
        CHECK(p_present != present, "the canvas's Present hook left in the chain under it");
        p_relinks = -1;
        CHECK(install(dev, argv[2], argv[3]) == 0, "installed again");
        t_dev = dev;
        HANDLE th = CreateThread(NULL, 0, present_thread, NULL, 0, NULL);
        int done = WaitForSingleObject(th, 3000) == WAIT_OBJECT_0;
        CHECK(done, "a frame presented, no hook calling itself");
        if (!done) { printf("hung: stopping here\n"); fflush(stdout); ExitProcess(2); }
        CloseHandle(th);
        CHECK(uninstall() == 0 && p_present == present && p_settex == setTex, "and it leaves cleanly from there");
        p_first = 0; pdummy_uninstall();
        CHECK(install(dev, argv[2], argv[3]) == 0, "installed on top again");
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        hd = bound(dev);
    }

    /* a device Reset to another size: the back buffer is measured again, the sheet is still swapped */
    IDirect3DSurface8_Release(cs); IDirect3DTexture8_Release(canvas); cs = NULL; canvas = NULL;
    IDirect3DSurface8_Release(bb); IDirect3DSurface8_Release(zs); bb = zs = NULL;
    pp.BackBufferWidth = 960; pp.BackBufferHeight = 540;
    hr = IDirect3DDevice8_Reset(dev, &pp);
    CHECK(SUCCEEDED(hr), "Reset to 960x540 (%#lx)", (unsigned long)hr);
    {   /* (Reset cleared stage 0: a state block made and captured before the game binds it again binds nothing back,
         * not the HD sheet bound before the Reset, nor a texture freed with it) */
        DWORD sb = 0;
        IDirect3DDevice8_CreateStateBlock(dev, D3DSBT_ALL, &sb);
        if (sb) IDirect3DDevice8_CaptureStateBlock(dev, sb);
        CHECK(sb && bound(dev) == NULL, "after Reset: a state block made and captured first binds nothing on stage 0 (%p)", (void *)bound(dev));
        if (sb) IDirect3DDevice8_DeleteStateBlock(dev, sb);
    }
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
    CHECK(bound(dev) == hd, "after Reset: the sheet on the smaller back buffer is still swapped");
    if (bound(dev) != hd) { stats(s); printf("      bound %p hd %p font %p; found %g swaps %g checked %g rejected %g rt full %g bb %g\n", (void *)bound(dev), (void *)hd, (void *)font, s[0], s[1], s[3], s[4], s[5], s[6]); }

    r = uninstall();
    CHECK(r == 0, "uninstall (%d)", r);
    CHECK(vt[61] == setTex && vt[15] == present, "vtable restored");
    {   /* uninstalled (the DLL stays loaded): it gives nothing its true shape, so xiwide does it */
        int (*shapes)(const char *) = (void *)GetProcAddress(m, "xh_shapes");
        void (*shape)(int) = (void *)GetProcAddress(m, "xh_shape");
        if (shape) shape(1);
        CHECK(shapes && shapes("glyphs") == 0 && shapes("title") == 0, "xh_shapes once uninstalled: 0");
        if (shape) shape(0);
    }
    CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "game's sheet bound again after uninstall");
    CHECK(install(dev, argv[2], argv[3]) == 0 && uninstall() == 0, "install again and uninstall");

    /* state blocks never hold xihdui's textures: created and recorded while our sheet is bound, then xihdui uninstalled
     * (its sheet freed), they must bring back the game's (DXVK's d3d8 blocks keep plain pointers: ours would crash) */
    {
        /* (what this Direct3D 8 does by itself: dgVoodoo's created D3DSBT_ALL blocks keep no textures, so applying one
         * leaves stage 0 as it is; Windows', DXVK's and d3d8to9's bring the texture back) */
        DWORD probe = 0; int keeps;
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        IDirect3DDevice8_CreateStateBlock(dev, D3DSBT_ALL, &probe);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)other);
        IDirect3DDevice8_ApplyStateBlock(dev, probe);
        keeps = bound(dev) == (IDirect3DBaseTexture8 *)font;
        IDirect3DDevice8_DeleteStateBlock(dev, probe);
        if (!keeps) printf("      (this Direct3D 8's created blocks keep no textures: a created block leaves stage 0 as it is)\n");
        CHECK(install(dev, argv[2], argv[3]) == 0, "install for the state blocks");
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        IDirect3DBaseTexture8 *hdnow = bound(dev);
        DWORD sb_all = 0, sb_rec = 0;
        HRESULT h1 = IDirect3DDevice8_CreateStateBlock(dev, D3DSBT_ALL, &sb_all);
        IDirect3DDevice8_BeginStateBlock(dev);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        HRESULT h2 = IDirect3DDevice8_EndStateBlock(dev, &sb_rec);
        CHECK(SUCCEEDED(h1) && SUCCEEDED(h2) && hdnow && hdnow != (IDirect3DBaseTexture8 *)font && bound(dev) == hdnow,
              "state blocks made while the HD sheet is bound (it still is)");
        CHECK(uninstall() == 0, "uninstall (the HD sheet let go of)");
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)other);
        IDirect3DDevice8_ApplyStateBlock(dev, sb_all);
        CHECK(bound(dev) == (IDirect3DBaseTexture8 *)(keeps ? font : other) && bound(dev) != hdnow,
              "a created block brings back the game's sheet, not ours (or, keeping no textures, leaves the game's) (%p)", (void *)bound(dev));
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)other);
        IDirect3DDevice8_ApplyStateBlock(dev, sb_rec);
        CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "a recorded block brings back the game's sheet, not ours (%p)", (void *)bound(dev));
        IDirect3DDevice8_DeleteStateBlock(dev, sb_all); IDirect3DDevice8_DeleteStateBlock(dev, sb_rec);
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
    }

    /* the shared state other addons read: live while installed and on, not when off or uninstalled */
    {
        char name[64]; snprintf(name, sizeof name, "Local\\xh_state_%lu", (unsigned long)GetCurrentProcessId());
        void (*active1)(int) = (void *)GetProcAddress(m, "xh_active");
        void (*speed)(float) = (void *)GetProcAddress(m, "xh_winspeed");
        CHECK(install(dev, argv[2], argv[3]) == 0, "install for the shared state");
        speed(1.5f);
        IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
        HANDLE h = OpenFileMappingA(FILE_MAP_READ, FALSE, name);
        const uint32_t *st = h ? MapViewOfFile(h, FILE_MAP_READ, 0, 0, 4096) : NULL;
        CHECK(st && st[0] == 1 && st[1] >= 52 && (st[2] & 1) == 0 && st[3] == 1 && *(const float *)&st[5] == 1.5f,
              "shared state: abi 1, live, speed 1.5 (abi %u size %u seq %u live %u)", st ? st[0] : 0, st ? st[1] : 0, st ? st[2] : 0, st ? st[3] : 0);
        CHECK(st && strncmp((const char *)&st[9], "", 1) != 0, "shared state: version \"%.15s\"", st ? (const char *)&st[9] : "");
        active1(0);
        CHECK(st && st[3] == 0, "shared state: not live with xihdui off");
        active1(1);
        IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
        CHECK(st && st[3] == 1, "shared state: live again");
        speed(1);
        CHECK(uninstall() == 0 && st && st[3] == 0, "shared state: not live once uninstalled");
        if (st) UnmapViewOfFile(st);
        if (h) CloseHandle(h);
    }

    /* the Window Effect's steps by xihdui's clock: a second of frames takes 60 ticks of WFX_M (320) steps at any frame
     * rate, the fraction carried (whatever the game's own frame time holds: some loaders keep it at whole ticks); and
     * every frame takes at least one, far above any screen's rate */
    {
        float (*wfx)(int, double) = (void *)GetProcAddress(m, "xh_wfx_test");
        CHECK(wfx != NULL, "xh_wfx_test exported");
        if (wfx) {
            static const int fps[] = { 30, 60, 93, 144, 240, 360, 1000, 4000 };
            for (int i = 0; i < 8; i++) {
                float n = wfx(fps[i] * 10, 1000.0 / fps[i]);
                CHECK(n >= 191999 && n <= 192001, "Window Effect at %d fps: 192000 steps in ten seconds (%.0f)", fps[i], n);
                float least = 1e9f;
                for (int f = 0; f < 50; f++) { float d = wfx(1, 1000.0 / fps[i]); if (d < least) least = d; }
                CHECK(least >= 1, "Window Effect at %d fps: a step every frame (fewest %.0f)", fps[i], least);
            }
            float d = wfx(1, 1000.0 / 144);
            CHECK(d >= 133 && d <= 134, "Window Effect at 144 fps: 133 or 134 steps a frame (%.0f)", d);
        }
    }

    /* an addon reload to a new version: the old DLL stays loaded (still hooked here); the new one switches it off,
     * so only the new one draws */
    {
        char tmp[MAX_PATH], two[MAX_PATH]; GetTempPathA(MAX_PATH, tmp);
        snprintf(two, sizeof two, "%sxihdui-test-new.dll", tmp);
        CHECK(install(dev, argv[2], argv[3]) == 0, "the old copy installed");
        HMODULE m2 = CopyFileA(argv[1], two, FALSE) ? LoadLibraryA(two) : NULL;   /* (loaded after: as a reload) */
        CHECK(m2 && m2 != m, "a second copy loaded");
        if (m2 && m2 != m) {
            int (*install2)(void *, const char *, const char *) = (void *)GetProcAddress(m2, "xh_install");
            int (*uninstall2)(void) = (void *)GetProcAddress(m2, "xh_uninstall");
            int (*old2)(void) = (void *)GetProcAddress(m2, "xh_old_copies");
            void (*active1)(int) = (void *)GetProcAddress(m, "xh_active");
            CHECK(install2(dev, argv[2], argv[3]) == 0 && old2() == 0, "the new copy installed over it, the old one switched off");
            double a0[24], a1[24]; stats(a0);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
            stats(a1);
            CHECK(bound(dev) != (IDirect3DBaseTexture8 *)font && bound(dev) != NULL, "the new copy swaps the sheet");
            CHECK(a1[1] == a0[1] && a1[3] == a0[3], "the old copy does nothing (swaps %g, checked %g)", a1[1] - a0[1], a1[3] - a0[3]);
            CHECK(uninstall2() == 0 && uninstall() == 0, "both uninstall");
            CHECK(vt[61] == setTex && vt[15] == present, "vtable restored");
            CHECK(bound(dev) == (IDirect3DBaseTexture8 *)font, "the game's sheet bound");
            active1(1);
        }
    }
    /* an OLDER copy loaded after this one (a trial of an earlier version loaded beside it): it tries to turn this one off as
     * it installs; this one stays on and turns it off instead */
    {
        char tmp[MAX_PATH], old[MAX_PATH]; GetTempPathA(MAX_PATH, tmp);
        snprintf(old, sizeof old, "%sxihdui-0.0.1.dll", tmp);
        CHECK(install(dev, argv[2], argv[3]) == 0, "this copy installed");
        HMODULE m3 = CopyFileA(argv[1], old, FALSE) ? LoadLibraryA(old) : NULL;
        CHECK(m3 && m3 != m, "an older copy (xihdui-0.0.1.dll) loaded after it");
        if (m3 && m3 != m) {
            int (*install3)(void *, const char *, const char *) = (void *)GetProcAddress(m3, "xh_install");
            int (*uninstall3)(void) = (void *)GetProcAddress(m3, "xh_uninstall");
            int (*refused)(void) = (void *)GetProcAddress(m, "xh_older_refused");
            int r0 = refused ? refused() : -1;
            CHECK(install3(dev, argv[2], argv[3]) == 0, "the older copy installed over it");
            CHECK(refused && refused() == r0 + 1, "this copy refused to be turned off by it (%d)", refused ? refused() - r0 : -1);
            const char *(*which)(void) = (void *)GetProcAddress(m, "xh_older_path");
            CHECK(which && strstr(which(), "xihdui-0.0.1.dll"), "and says which it was (%s)", which ? which() : "-");
            double a0[24], a1[24]; stats(a0);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
            stats(a1);
            CHECK(bound(dev) != (IDirect3DBaseTexture8 *)font && bound(dev) != NULL && a1[1] > a0[1], "this copy still swaps the sheet");
            CHECK(uninstall3() == 0 && uninstall() == 0, "both uninstall");
            CHECK(vt[61] == setTex && vt[15] == present, "vtable restored");
        }
    }


    /* broken files are refused, and a good install still works after */
    {
        char tmp[MAX_PATH], bad[MAX_PATH]; GetTempPathA(MAX_PATH, tmp);
        snprintf(bad, sizeof bad, "%sxh_bad_glyphs.bin", tmp);
        float zero = 0;
        write_variant(argv[3], bad, 24, &zero, 4, 0);                   /* px_per_texel = 0 */
        CHECK(install(dev, argv[2], bad) == -13, "a glyph file with a zero scale is refused");
        write_variant(argv[3], bad, 0, NULL, 0, 4096);                  /* cut short */
        r = install(dev, argv[2], bad);
        CHECK(r == -13 || r == -16, "a glyph file cut short is refused (%d)", r);
        snprintf(bad, sizeof bad, "%sxh_bad_sheet.bin", tmp);
        write_variant(argv[2], bad, 0, NULL, 0, 100000);
        r = install(dev, bad, argv[3]);
        CHECK(r == -5 || r == -6, "a sheet cut short is refused (%d)", r);
        CHECK(install(dev, argv[2], argv[3]) == 0 && uninstall() == 0, "and the real files still install");
    }

    /* replacements (xh_textures.bin): a game texture named by size, format and the hash of its level 0 is bound
     * as its HD copy; another of the same size but other content is not; GetTexture still answers with the game's */
    {
        int (*textures)(const char *) = (void *)GetProcAddress(m, "xh_textures");
        IDirect3DTexture8 *g1 = NULL, *g2 = NULL;
        IDirect3DDevice8_CreateTexture(dev, 32, 32, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &g1);
        IDirect3DDevice8_CreateTexture(dev, 32, 32, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &g2);
        uint64_t h = 1469598103934665603ULL;
        for (int t = 0; t < 2; t++) {
            IDirect3DTexture8 *tx = t ? g2 : g1;
            IDirect3DTexture8_LockRect(tx, 0, &lr, NULL, 0);
            for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) {
                uint32_t v = t ? 0x80ff0000u : (0x80000000u | (uint32_t)(x * 8) << 8 | (uint32_t)(y * 8));
                ((uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch))[x] = v;
                if (!t) for (int b = 0; b < 4; b++) { h ^= (v >> (8 * b)) & 255; h *= 1099511628211ULL; }
            }
            IDirect3DTexture8_UnlockRect(tx, 0);
        }
        char path[MAX_PATH]; snprintf(path, sizeof path, "%s.repl.bin", argv[3]);
        FILE *rf = fopen(path, "wb");
        uint32_t n = 1, a[3] = { 32, 32, D3DFMT_A8R8G8B8 }, b[3] = { 64, 64, 1 };
        fwrite("HDR1", 1, 4, rf); fwrite(&n, 4, 1, rf); fwrite(a, 4, 3, rf); fwrite(&h, 8, 1, rf); fwrite(b, 4, 3, rf);
        for (int i = 0; i < 64 * 64; i++) { uint32_t v = 0x8000ff00u; fwrite(&v, 4, 1, rf); }
        fclose(rf);
        CHECK(install(dev, argv[2], argv[3]) == 0, "install for replacements");
        int nr = textures ? textures(path) : -100;
        CHECK(nr == 1, "one replacement loaded (%d)", nr);
        /* replacements are menu art: only on the 4x canvas (a 320x180 canvas composited onto the 960x540 back buffer) */
        IDirect3DTexture8 *cv = NULL; IDirect3DSurface8 *cvs = NULL, *bb3 = NULL, *zs3 = NULL;
        IDirect3DDevice8_CreateTexture(dev, 320, 180, 1, D3DUSAGE_RENDERTARGET, dm.Format, D3DPOOL_DEFAULT, &cv);
        IDirect3DTexture8_GetSurfaceLevel(cv, 0, &cvs);
        IDirect3DDevice8_GetRenderTarget(dev, &bb3); IDirect3DDevice8_GetDepthStencilSurface(dev, &zs3);
        struct { float x, y, z, rhw; DWORD c; float u, v; } comp[4] = {
            { 0, 0, 0, 1, 0xffffffff, 0, 0 }, { 960, 0, 0, 1, 0xffffffff, 1, 0 }, { 0, 540, 0, 1, 0xffffffff, 0, 1 }, { 960, 540, 0, 1, 0xffffffff, 1, 1 } };
        IDirect3DDevice8_SetVertexShader(dev, D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1);   /* the Reset above cleared it */
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)g1);
        CHECK(bound(dev) == (IDirect3DBaseTexture8 *)g1, "on the back buffer: left alone (replacements are menu art)");
        for (int fr = 0; fr < 2; fr++) {         /* the first frame finds the canvas, the second draws on it at 4x */
            IDirect3DDevice8_SetRenderTarget(dev, cvs, NULL);
            IDirect3DDevice8_BeginScene(dev);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)g1);
            if (fr == 1) {
                IDirect3DBaseTexture8 *got = bound(dev);
                CHECK(got && got != (IDirect3DBaseTexture8 *)g1, "on the menu canvas: the matching texture is replaced");
                CHECK(game_view(dev) == (IDirect3DBaseTexture8 *)g1, "GetTexture answers with the game's own");
                IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)g2);
                CHECK(bound(dev) == (IDirect3DBaseTexture8 *)g2, "same size, other content: left alone");
                /* xiperf's pool hands g2 back with g1's picture in it (the same address, size and format): once its
                 * count moves, xihdui looks at it afresh and replaces it */
                {
                    int (*xpgen)(void) = (void *)GetProcAddress(m, "xh_debug_xpgen");
                    D3DLOCKED_RECT a1, a2;
                    IDirect3DTexture8_LockRect(g1, 0, &a1, NULL, D3DLOCK_READONLY); IDirect3DTexture8_LockRect(g2, 0, &a2, NULL, 0);
                    for (int y = 0; y < 32; y++) memcpy((uint8_t *)a2.pBits + y * a2.Pitch, (uint8_t *)a1.pBits + y * a1.Pitch, 32 * 4);
                    IDirect3DTexture8_UnlockRect(g2, 0); IDirect3DTexture8_UnlockRect(g1, 0);
                    CHECK(xpgen && xpgen() == 1, "xiperf's count found (here, this program's)");
                    t_xpgen++;
                    if (xpgen) xpgen();
                    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)g2);
                    CHECK(bound(dev) != (IDirect3DBaseTexture8 *)g2 && bound(dev) != NULL, "a texture xiperf handed back with a replaced picture: replaced");
                }
                IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)g1);
                /* the pack loaded again while its replacement is bound: the game's own bound in its place first, so
                 * nothing is left noted as bound that was let go of (a state block made then binds it back) */
                IDirect3DBaseTexture8 *r1 = bound(dev);
                if (r1) IDirect3DBaseTexture8_AddRef(r1);   /* (kept alive here: a fault fails a check, not crashes) */
                int nr2 = textures(path);
                CHECK(nr2 == 1 && bound(dev) == (IDirect3DBaseTexture8 *)g1, "the pack loaded again: the game's texture bound while it was (%d, %p)", nr2, (void *)bound(dev));
                DWORD sb = 0;
                IDirect3DDevice8_CreateStateBlock(dev, D3DSBT_ALL, &sb);
                CHECK(bound(dev) != r1, "and a state block made then does not bind the old replacement back");
                if (sb) IDirect3DDevice8_DeleteStateBlock(dev, sb);
                if (r1) IDirect3DBaseTexture8_Release(r1);
                /* a pack read in part (its second entry missing): refused, and none of it kept */
                char part[MAX_PATH]; snprintf(part, sizeof part, "%s.part.bin", argv[3]);
                uint32_t two = 2;
                int np = write_variant(path, part, 4, &two, 4, 0) ? textures(part) : -100;
                IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)g1);
                CHECK(np < 0 && np != -100 && bound(dev) == (IDirect3DBaseTexture8 *)g1, "a pack read in part: refused (%d), none of it used", np);
                remove(part);
                CHECK(textures(path) == 1, "the whole pack loaded again");
                IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)g1);
                IDirect3DDevice8_EndScene(dev);
                break;                           /* g1 stays bound, replaced, for the lifetime check below */
            }
            IDirect3DDevice8_EndScene(dev);
            IDirect3DDevice8_SetRenderTarget(dev, bb3, zs3);
            IDirect3DDevice8_BeginScene(dev);
            IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)cv);
            IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, comp, sizeof comp[0]);
            IDirect3DDevice8_EndScene(dev);
            IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
        }
        /* the game lets go of its texture while the replacement is bound in its place: as with the device's own
         * reference, it must stay alive while it is bound, and uninstall binds it again */
        IDirect3DTexture8 *g1p = g1;
        IDirect3DTexture8_AddRef(g1); ULONG refs = IDirect3DTexture8_Release(g1);
        CHECK(refs >= 2, "a replaced texture is held while bound (%lu references)", refs);
        IDirect3DTexture8_Release(g1); g1 = NULL;
        CHECK(uninstall() == 0, "uninstall with replacements");
        IDirect3DBaseTexture8 *after = NULL; D3DSURFACE_DESC dd = { 0 };
        IDirect3DDevice8_GetTexture(dev, 0, &after);
        if (after) IDirect3DBaseTexture8_Release(after);
        CHECK(after == (IDirect3DBaseTexture8 *)g1p && SUCCEEDED(IDirect3DTexture8_GetLevelDesc(g1p, 0, &dd)) && dd.Width == 32,
              "after uninstall: the game's texture bound again, alive (%p, %ux%u)", (void *)after, dd.Width, dd.Height);
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
        IDirect3DDevice8_SetRenderTarget(dev, bb3, zs3);
        IDirect3DSurface8_Release(cvs); IDirect3DTexture8_Release(cv); IDirect3DSurface8_Release(bb3); IDirect3DSurface8_Release(zs3);
        remove(path);
        IDirect3DTexture8_Release(g2);
    }

    /* "Downloading data…"'s marks, four each side of the words (the right side's drawn mirrored): the game dims one
     * at a time, the same on both sides, for four of the frames it draws each, then none for four, so wherever it
     * draws more than its own 30 a second (TrueFPS; Windower at 60) they run faster. Drawn here as the game draws them
     * at 30, 60, 120 and 240 frames a second (a clock stepped by the frame, xh_fakeclock): xihdui passes them on dimmed
     * by the clock, each mark 133 ms in turn (four frames at 30), the two sides the same in every frame. (0.18.1: the
     * left side was left to the game's count, and ran apart from the right) */
    {
        void (*fakeclock)(double) = (void *)GetProcAddress(m, "xh_fakeclock");
        void **mv = *(void ***)dev; DWORD old;
        m_dpup = mv[72]; VirtualProtect(&mv[72], 4, PAGE_EXECUTE_READWRITE, &old); mv[72] = (void *)m_DPUP; VirtualProtect(&mv[72], 4, old, &old);
        CHECK(fakeclock && install(dev, argv[2], argv[3]) == 0, "marks: installed over a hook that notes them");
        IDirect3DTexture8 *cv = NULL, *sheet = NULL; IDirect3DSurface8 *cvs = NULL, *bb4 = NULL, *zs4 = NULL; D3DSURFACE_DESC bd;
        IDirect3DDevice8_CreateTexture(dev, 320, 180, 1, D3DUSAGE_RENDERTARGET, dm.Format, D3DPOOL_DEFAULT, &cv);
        IDirect3DTexture8_GetSurfaceLevel(cv, 0, &cvs);
        IDirect3DDevice8_CreateTexture(dev, 256, 256, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &sheet);
        IDirect3DDevice8_GetRenderTarget(dev, &bb4); IDirect3DDevice8_GetDepthStencilSurface(dev, &zs4);
        IDirect3DSurface8_GetDesc(bb4, &bd);
        IDirect3DDevice8_SetVertexShader(dev, D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1);
        typedef struct { float x, y, z, rhw; DWORD c; float u, v; } mv_t;
        float W = (float)bd.Width, H = (float)bd.Height;
        mv_t comp[4] = { { 0, 0, 0, 1, 0xffffffff, 0, 0 }, { W, 0, 0, 1, 0xffffffff, 1, 0 }, { 0, H, 0, 1, 0xffffffff, 0, 1 }, { W, H, 0, 1, 0xffffffff, 1, 1 } };
        static const float cell[4][2] = { { 73, 78 }, { 79, 86 }, { 87, 97 }, { 98, 113 } };   /* (the cells' edges, in texels) */
        const double rates[4] = { 1000 / 30.0, 1000 / 60.0, 1000 / 120.0, 1000 / 240.0 };
        int game = 0;                                /* the game's own count of the frames it drew */
        for (int r = 0; r < 4 && fakeclock; r++) {
            fakeclock(rates[r]);
            int frames = (int)(2000 / rates[r]) + 4, unseen = 0, apart = 0, order = 0, whole = 0, last = -1, len = 0, begun = 0;
            double worst = 0;
            for (int fr = 0; fr < frames; fr++, game++) {
                m_dim[0] = m_dim[1] = 4; m_drawn = 0;
                IDirect3DDevice8_SetRenderTarget(dev, cvs, NULL);
                IDirect3DDevice8_BeginScene(dev);
                IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)sheet);
                for (int side = 0; side < 2; side++) for (int i = 0; i < 4; i++) {
                    float x0 = side ? 280.0f - 20 * i : 20.0f + 20 * i, x1 = x0 + cell[i][1] - cell[i][0], a = cell[i][0] / 256, b = cell[i][1] / 256;
                    if (side) { float t = a; a = b; b = t; }        /* (mirrored: the cell's right edge on the left) */
                    DWORD c = (game / 4) % 5 == i ? 0xc0616161 : 0xc0808080;
                    mv_t mk[4] = { { x0, 10, 0, 1, c, a, 1 / 256.0f }, { x1, 10, 0, 1, c, b, 1 / 256.0f }, { x0, 25, 0, 1, c, a, 16 / 256.0f }, { x1, 25, 0, 1, c, b, 16 / 256.0f } };
                    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, mk, sizeof mk[0]);
                }
                IDirect3DDevice8_EndScene(dev);
                IDirect3DDevice8_SetRenderTarget(dev, bb4, zs4);
                IDirect3DDevice8_BeginScene(dev);
                IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)cv);
                IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, comp, sizeof comp[0]);
                IDirect3DDevice8_EndScene(dev);
                IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
                if (fr < 2) continue;                /* (the first frames find the canvas) */
                if (m_drawn != 8) unseen++;
                if (m_dim[0] != m_dim[1]) apart++;
                int d = m_dim[0];
                if (last < 0) { last = d; len = 1; continue; }
                if (d == last) { len++; continue; }
                if (d != (last + 1) % 5) order++;
                if (begun) { whole++; worst = fmax(worst, fabs(len * rates[r] - 400 / 3.0)); }   /* (the first run seen only in part) */
                begun = 1; last = d; len = 1;
            }
            CHECK(!unseen && !apart && !order && whole >= 10 && worst <= rates[r] + 0.01,
                  "marks at %.0f frames a second: both sides the same in every frame (%d apart, %d without all eight), each mark 133 ms in turn (%d whole, furthest off %.1f ms, %d out of turn)",
                  1000 / rates[r], apart, unseen, whole, worst, order);
        }
        if (fakeclock) fakeclock(0);
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
        CHECK(uninstall() == 0, "marks: uninstall");
        VirtualProtect(&mv[72], 4, PAGE_EXECUTE_READWRITE, &old); mv[72] = m_dpup; VirtualProtect(&mv[72], 4, old, &old);
        IDirect3DSurface8_Release(cvs); IDirect3DTexture8_Release(cv); IDirect3DTexture8_Release(sheet);
        IDirect3DSurface8_Release(bb4); if (zs4) IDirect3DSurface8_Release(zs4);
    }

    /* full macro names: every character's macro files read on a thread of their own, taken in at a frame's end (the
     * game's folder is FFXiMain.dll's: a copy of xihdui's DLL stands in for it, in a folder with USER\<two characters>,
     * last of all as it stays loaded) */
    {
        char tmp[MAX_PATH], gdir[MAX_PATH], p[MAX_PATH]; GetTempPathA(MAX_PATH, tmp);
        snprintf(gdir, sizeof gdir, "%sxihdui-macros", tmp); CreateDirectoryA(gdir, NULL);
        snprintf(p, sizeof p, "%s\\USER", gdir); CreateDirectoryA(p, NULL);
        static uint8_t mf[24 + 20 * 380];
        int files = 0;
        for (int c = 0; c < 2; c++) {
            snprintf(p, sizeof p, "%s\\USER\\%s", gdir, c ? "chr2" : "chr1"); CreateDirectoryA(p, NULL);
            for (int k = 0; k < 3 - c; k++) {
                memset(mf, 0, sizeof mf);
                snprintf((char *)mf + 24 + 370, 9, "Set%d%d", c, k);
                snprintf(p, sizeof p, "%s\\USER\\%s\\mcr%s.dat", gdir, c ? "chr2" : "chr1", k ? (k == 1 ? "1" : "2") : "");
                FILE *f = fopen(p, "wb"); if (f) { fwrite(mf, 1, sizeof mf, f); fclose(f); files++; }
            }
        }
        snprintf(p, sizeof p, "%s\\FFXiMain.dll", gdir);
        HMODULE ffx = CopyFileA(argv[1], p, FALSE) ? LoadLibraryA(p) : NULL;
        void (*macronames)(int) = (void *)GetProcAddress(m, "xh_macronames");
        int (*msets)(int *) = (void *)GetProcAddress(m, "xh_macro_sets");
        CHECK(ffx && macronames && msets && files == 5, "macros: a game folder with 5 macro files of two characters");
        if (ffx && macronames && msets && install(dev, argv[2], argv[3]) == 0) {
            int busy = 0, n0 = msets(&busy);
            macronames(1);
            int n = msets(&busy), during = n;
            for (int i = 0; i < 200 && (busy || n == n0); i++) {
                IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
                Sleep(5);
                n = msets(&busy);
            }
            CHECK(during == n0 && n == n0 + 5 && !busy, "macros: none read in the frame that turned it on (%d), all five after (%d)", during - n0, n - n0);
            macronames(0);
            uninstall();
        }
    }

    printf(fails ? "%d FAILED\n" : "all passed\n", fails);
    return fails != 0;
}
