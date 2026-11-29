/* xihdui canvas test: Windows' own d3d8.dll in a hidden window, a 3840x2160 lockable back buffer and a 1010x568
 * render-target texture as the menu canvas. Each frame draws into the canvas (clears with and without rects, a
 * 1-pixel line, a viewport-clipped quad, fine stripes minified onto 8x8 canvas px, quads from a vertex buffer, an
 * indexed vertex buffer and indexed user memory), then composites it to the back buffer with one full-screen quad,
 * as FFXI does. The back buffer is read back and compared with xihdui canvas off and on.
 * usage: test.exe <xihdui canvas dll> */
#define COBJMACROS
#include <windows.h>
#include <d3d8.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>

static int fails;
#define CHECK(c, ...) do { if (c) printf("ok    "); else { printf("FAIL  "); fails++; } printf(__VA_ARGS__); printf("\n"); } while (0)

#define BW 3840
#define BH 2160
#define CW 1010
#define CH 568
typedef struct { float x, y, z, rhw; DWORD c; float u, v; } vtx_t;
#define FVF (D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1)

static IDirect3DDevice8 *dev;
static IDirect3DTexture8 *canvas, *stripes;
/* render targets the game draws full-screen effects from before the menus, every frame: a square one (Port Bastok's
 * 256x256) and a larger one (1920x1080, after a login); neither is the canvas, which is composited last */
static IDirect3DTexture8 *effect, *effect2;
static IDirect3DTexture8 *late; static int late_on;   /* a target drawn over the screen after the menus, now and then */
static IDirect3DSurface8 *cs, *bb, *bbz;
static IDirect3DVertexBuffer8 *vb;
static IDirect3DIndexBuffer8 *ib;
static uint32_t *img;              /* the last frame read back */
static D3DVIEWPORT8 seen_vp;       /* GetViewport after the game's SetViewport, on the canvas */
static IDirect3DSurface8 *seen_rt; /* GetRenderTarget on the canvas */
static D3DFORMAT fmt;
static D3DPRESENT_PARAMETERS pp;

static void quad(vtx_t *q, float x0, float y0, float x1, float y1, DWORD c) {
    float v[4][4] = { { x0, y0, 0, 0 }, { x1, y0, 1, 0 }, { x0, y1, 0, 1 }, { x1, y1, 1, 1 } };
    for (int i = 0; i < 4; i++) { q[i].x = v[i][0]; q[i].y = v[i][1]; q[i].z = 0; q[i].rhw = 1; q[i].c = c; q[i].u = v[i][2]; q[i].v = v[i][3]; }
}
/* a canvas-pixel rectangle [x0,x1) x [y0,y1) as the game draws it: edges at n - 0.5 */
static void pquad(vtx_t *q, int x0, int y0, int x1, int y1, DWORD c) { quad(q, x0 - 0.5f, y0 - 0.5f, x1 - 0.5f, y1 - 0.5f, c); }

static void make_canvas(void) {
    IDirect3DDevice8_CreateTexture(dev, CW, CH, 1, D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &canvas);
    IDirect3DTexture8_GetSurfaceLevel(canvas, 0, &cs);
    IDirect3DDevice8_CreateTexture(dev, 256, 256, 1, D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &effect);
    IDirect3DDevice8_CreateTexture(dev, 1920, 1080, 1, D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &effect2);
}
static void free_canvas(void) {
    IDirect3DDevice8_SetTexture(dev, 0, NULL);
    IDirect3DSurface8_Release(cs); IDirect3DTexture8_Release(canvas); cs = NULL; canvas = NULL;
    if (effect) { IDirect3DTexture8_Release(effect); effect = NULL; }
    if (effect2) { IDirect3DTexture8_Release(effect2); effect2 = NULL; }
}

static int free_late;                            /* this frame: the canvas freed between its composite and Present */
static void frame(void) {
    vtx_t q[4];
    IDirect3DDevice8_SetRenderTarget(dev, bb, bbz);
    IDirect3DDevice8_BeginScene(dev);
    IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET | D3DCLEAR_ZBUFFER, 0xff202020, 1, 0);
    /* the effects: each drawn over the whole screen, adding nothing (its target is cleared black, drawn added) */
    IDirect3DTexture8 *fx[2] = { effect2, effect };
    for (int i = 0; i < 2; i++) if (fx[i]) {
        IDirect3DSurface8 *es = NULL; IDirect3DTexture8_GetSurfaceLevel(fx[i], 0, &es);
        IDirect3DDevice8_SetRenderTarget(dev, es, NULL);
        IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0x00000000, 1, 0);
        IDirect3DSurface8_Release(es);
        IDirect3DDevice8_SetRenderTarget(dev, bb, bbz);
        IDirect3DDevice8_SetVertexShader(dev, FVF);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ZENABLE, D3DZB_FALSE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, TRUE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_SRCBLEND, D3DBLEND_ONE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_DESTBLEND, D3DBLEND_ONE);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)fx[i]);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLOROP, D3DTOP_SELECTARG1);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLORARG1, D3DTA_TEXTURE);
        quad(q, -0.5f, -0.5f, BW - 0.5f, BH - 0.5f, 0xffffffff);
        IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
    }
    /* the canvas */
    IDirect3DDevice8_SetRenderTarget(dev, cs, bbz);
    IDirect3DSurface8 *r = NULL; IDirect3DDevice8_GetRenderTarget(dev, &r); seen_rt = r; if (r) IDirect3DSurface8_Release(r);
    IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET | D3DCLEAR_ZBUFFER, 0x00000000, 1, 0);
    D3DRECT red = { 100, 100, 200, 150 };
    IDirect3DDevice8_Clear(dev, 1, &red, D3DCLEAR_TARGET, 0xffff0000, 1, 0);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ZENABLE, D3DZB_TRUE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ZFUNC, D3DCMP_LESSEQUAL);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_LIGHTING, FALSE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_CULLMODE, D3DCULL_NONE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, FALSE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHATESTENABLE, FALSE);
    IDirect3DDevice8_SetVertexShader(dev, FVF);
    IDirect3DDevice8_SetTexture(dev, 0, NULL);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLOROP, D3DTOP_SELECTARG1);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLORARG1, D3DTA_DIFFUSE);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ALPHAOP, D3DTOP_SELECTARG1);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ALPHAARG1, D3DTA_DIFFUSE);
    /* a 1-pixel line: column 500, rows 200..299 */
    pquad(q, 500, 200, 501, 300, 0xffffffff);
    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
    /* a quad clipped by a viewport to 300..499 x 400..499 */
    D3DVIEWPORT8 vp = { 300, 400, 200, 100, 0, 1 };
    IDirect3DDevice8_SetViewport(dev, &vp);
    IDirect3DDevice8_GetViewport(dev, &seen_vp);
    pquad(q, 250, 350, 550, 550, 0xff00ff00);
    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
    D3DVIEWPORT8 full = { 0, 0, CW, CH, 0, 1 };
    IDirect3DDevice8_SetViewport(dev, &full);
    /* vertex buffer (blue, 700..759 x 100..139) and indexed vertex buffer (yellow, 800..859 x 100..139) */
    IDirect3DDevice8_SetStreamSource(dev, 0, vb, sizeof(vtx_t));
    IDirect3DDevice8_DrawPrimitive(dev, D3DPT_TRIANGLESTRIP, 0, 2);
    IDirect3DDevice8_SetIndices(dev, ib, 0);
    IDirect3DDevice8_DrawIndexedPrimitive(dev, D3DPT_TRIANGLELIST, 4, 4, 0, 2);
    /* indexed user memory (magenta, 700..759 x 300..339) */
    vtx_t m[6]; pquad(m + 2, 700, 300, 760, 340, 0xffff00ff);
    WORD mi[6] = { 2, 3, 4, 3, 5, 4 };
    IDirect3DDevice8_DrawIndexedPrimitiveUP(dev, D3DPT_TRIANGLELIST, 2, 4, 2, mi, D3DFMT_INDEX16, m, sizeof m[0]);
    /* stripes: 16 one-texel columns drawn onto 8x8 canvas px at 600..607 x 200..207, point sampled */
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)stripes);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLORARG1, D3DTA_TEXTURE);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_MINFILTER, D3DTEXF_POINT);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_MAGFILTER, D3DTEXF_POINT);
    pquad(q, 600, 200, 608, 208, 0xffffffff);
    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
    /* the composite, as FFXI does it: no blending, alpha test, linear, vertices on whole pixels */
    IDirect3DDevice8_SetRenderTarget(dev, bb, bbz);
    IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)canvas);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ZENABLE, D3DZB_FALSE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHATESTENABLE, TRUE);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHAREF, 0);
    IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHAFUNC, D3DCMP_GREATER);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ALPHAARG1, D3DTA_TEXTURE);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_MINFILTER, D3DTEXF_LINEAR);
    IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_MAGFILTER, D3DTEXF_LINEAR);
    quad(q, 0, 0, BW, BH, 0x80808080); for (int i = 0; i < 4; i++) q[i].z = 1;
    IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
    if (late && late_on) {                       /* (cleared black, added: it changes nothing on screen) */
        IDirect3DSurface8 *ls = NULL; IDirect3DTexture8_GetSurfaceLevel(late, 0, &ls);
        IDirect3DDevice8_SetRenderTarget(dev, ls, NULL);
        IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0x00000000, 1, 0);
        IDirect3DSurface8_Release(ls);
        IDirect3DDevice8_SetRenderTarget(dev, bb, bbz);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHATESTENABLE, FALSE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, TRUE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_SRCBLEND, D3DBLEND_ONE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_DESTBLEND, D3DBLEND_ONE);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)late);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLORARG1, D3DTA_TEXTURE);
        quad(q, -0.5f, -0.5f, BW - 0.5f, BH - 0.5f, 0xffffffff);
        IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, FALSE);
    }
    IDirect3DDevice8_EndScene(dev);
    D3DLOCKED_RECT lr;
    if (SUCCEEDED(IDirect3DSurface8_LockRect(bb, &lr, NULL, D3DLOCK_READONLY))) {
        for (int y = 0; y < BH; y++) memcpy(img + (size_t)y * BW, (uint8_t *)lr.pBits + (size_t)y * lr.Pitch, BW * 4);
        IDirect3DSurface8_UnlockRect(bb);
    } else memset(img, 0, (size_t)BW * BH * 4);
    if (free_late) {                             /* (the canvas freed after this frame drew it, a new one in its place) */
        free_late = 0;
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
        IDirect3DSurface8_Release(cs); IDirect3DTexture8_Release(canvas); canvas = NULL; cs = NULL;
    }
    IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
    if (!canvas) {
        IDirect3DDevice8_CreateTexture(dev, CW, CH, 1, D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &canvas);
        IDirect3DTexture8_GetSurfaceLevel(canvas, 0, &cs);
    }
}

/* bounding box of pixels of one colour (r, g, b each > 160 or < 60 as given by mask bits r4 g2 b1) */
typedef struct { int x0, y0, x1, y1, n; } box_t;
static box_t bbox(int mask) {
    box_t b = { 99999, 99999, -1, -1, 0 };
    for (int y = 0; y < BH; y++) for (int x = 0; x < BW; x++) {
        uint32_t p = img[(size_t)y * BW + x];
        int r = p >> 16 & 255, g = p >> 8 & 255, bl = p & 255;
        int want = ((r > 160) << 2) | ((g > 160) << 1) | (bl > 160);
        int dark = ((r < 60) << 2) | ((g < 60) << 1) | (bl < 60);
        if (want == mask && (dark | mask) == 7) { b.n++; if (x < b.x0) b.x0 = x; if (x > b.x1) b.x1 = x; if (y < b.y0) b.y0 = y; if (y > b.y1) b.y1 = y; }
    }
    return b;
}
static int box_close(box_t a, box_t b, int tol) {
    return abs(a.x0 - b.x0) <= tol && abs(a.x1 - b.x1) <= tol && abs(a.y0 - b.y0) <= tol && abs(a.y1 - b.y1) <= tol;
}
/* the line's profile across row y: pixels at full intensity and pixels in between */
static void profile(int y, int x0, int x1, int *full, int *part) {
    *full = *part = 0;
    for (int x = x0; x < x1; x++) { int g = img[(size_t)y * BW + x] >> 8 & 255; if (g > 230) ++*full; else if (g > 0x30) ++*part; }
}
/* light/dark changes across the stripes' row */
static int transitions(int y, int x0, int x1) {
    int n = 0, state = -1;
    for (int x = x0; x < x1; x++) {
        int g = img[(size_t)y * BW + x] >> 8 & 255;
        int s = g > 150 ? 1 : g < 90 ? 0 : state;
        if (state >= 0 && s != state) n++;
        state = s;
    }
    return n;
}

typedef struct { box_t red, green, blue, yellow, mag; int full, part, trans; } meas_t;
static meas_t measure(void) {
    meas_t m;
    m.red = bbox(4); m.green = bbox(2); m.blue = bbox(1); m.yellow = bbox(6); m.mag = bbox(5);
    profile((int)(250 * BW / (float)CW), 1880, 1925, &m.full, &m.part);
    m.trans = transitions((int)(204 * BH / (float)CH), 2270, 2320);
    return m;
}
static void show(const char *name, meas_t m) {
    printf("      %-8s red %d,%d-%d,%d green %d,%d-%d,%d blue %d,%d-%d,%d yellow %d,%d-%d,%d magenta %d,%d-%d,%d | line full %d partial %d | stripes %d\n", name,
           m.red.x0, m.red.y0, m.red.x1, m.red.y1, m.green.x0, m.green.y0, m.green.x1, m.green.y1, m.blue.x0, m.blue.y0, m.blue.x1, m.blue.y1,
           m.yellow.x0, m.yellow.y0, m.yellow.x1, m.yellow.y1, m.mag.x0, m.mag.y0, m.mag.x1, m.mag.y1, m.full, m.part, m.trans);
}
static int same_layout(meas_t a, meas_t b, int tol) {
    return box_close(a.red, b.red, tol) && box_close(a.green, b.green, tol) && box_close(a.blue, b.blue, tol) &&
           box_close(a.yellow, b.yellow, tol) && box_close(a.mag, b.mag, tol) && a.red.n && a.green.n && a.blue.n && a.yellow.n && a.mag.n;
}

/* a second hook, written the simple way hdnames does it: save the slot, put ours, put the saved one back */
typedef HRESULT(__stdcall *SetTex_t)(IDirect3DDevice8 *, DWORD, IDirect3DBaseTexture8 *);
typedef HRESULT(__stdcall *DPUP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, const void *, UINT);
typedef HRESULT(__stdcall *SetRT_t)(IDirect3DDevice8 *, IDirect3DSurface8 *, IDirect3DSurface8 *);
typedef HRESULT(__stdcall *Present_t)(IDirect3DDevice8 *, const RECT *, const RECT *, HWND, const RGNDATA *);
static void **vt;
static void *d_orig[80]; static int d_calls, d_on;
static HRESULT __stdcall d_SetTexture(IDirect3DDevice8 *s, DWORD st, IDirect3DBaseTexture8 *t) { d_calls++; return ((SetTex_t)d_orig[61])(s, st, t); }
static HRESULT __stdcall d_DPUP(IDirect3DDevice8 *s, D3DPRIMITIVETYPE p, UINT c, const void *d, UINT st) { d_calls++; return ((DPUP_t)d_orig[72])(s, p, c, d, st); }
static HRESULT __stdcall d_SetRT(IDirect3DDevice8 *s, IDirect3DSurface8 *r, IDirect3DSurface8 *z) { d_calls++; return ((SetRT_t)d_orig[31])(s, r, z); }
static HRESULT __stdcall d_Present(IDirect3DDevice8 *s, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) { d_calls++; return ((Present_t)d_orig[15])(s, a, b, w, r); }
static void vput(int i, void *f) { DWORD o; VirtualProtect(&vt[i], 4, PAGE_EXECUTE_READWRITE, &o); vt[i] = f; VirtualProtect(&vt[i], 4, o, &o); }
static const int d_slots[4] = { 61, 72, 31, 15 };
static void dummy_install(void) {
    void *f[4] = { (void *)d_SetTexture, (void *)d_DPUP, (void *)d_SetRT, (void *)d_Present };
    for (int i = 0; i < 4; i++) { d_orig[d_slots[i]] = vt[d_slots[i]]; vput(d_slots[i], f[i]); }
    d_on = 1;
}
static void dummy_uninstall(void) { for (int i = 0; i < 4; i++) vput(d_slots[i], d_orig[d_slots[i]]); d_on = 0; }

/* a hook that draws something of its own through the vtable from inside its DrawPrimitiveUP: a cyan canvas-pixel
 * square at 900..919 x 450..469, once per frame, at the first draw on the canvas (its own flag stops it re-entering) */
static void *e_orig; static int e_busy, e_armed, e_drawn;
static HRESULT __stdcall e_DPUP(IDirect3DDevice8 *s, D3DPRIMITIVETYPE p, UINT c, const void *d, UINT st) {
    if (e_armed && !e_busy) {
        IDirect3DSurface8 *r = NULL; IDirect3DDevice8_GetRenderTarget(s, &r);
        if (r) IDirect3DSurface8_Release(r);
        if (r == cs) {
            vtx_t q[4]; pquad(q, 900, 450, 920, 470, 0xff00ffff);
            e_busy = 1; e_armed = 0;
            e_drawn = SUCCEEDED(IDirect3DDevice8_DrawPrimitiveUP(s, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]));
            e_busy = 0;
        }
    }
    return ((DPUP_t)e_orig)(s, p, c, d, st);
}

int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IONBF, 0);            /* (each line out at once: a crash keeps what came before) */
    if (argc < 2) { printf("usage: test.exe <xihdui canvas dll>\n"); return 2; }
    HMODULE lib = LoadLibraryA(argv[1]);
    if (!lib) { printf("no dll\n"); return 2; }
    int (*install)(void *) = (void *)GetProcAddress(lib, "xh_canvas_install");
    int (*uninstall)(void) = (void *)GetProcAddress(lib, "xh_canvas_uninstall");
    void (*enable)(int) = (void *)GetProcAddress(lib, "xh_canvas_enable");
    void (*config)(int, int, int) = (void *)GetProcAddress(lib, "xh_canvas_config");
    int (*logf)(const char *, int) = (void *)GetProcAddress(lib, "xh_canvas_log");
    void (*stats)(double *) = (void *)GetProcAddress(lib, "xh_canvas_stats");
    if (!install || !uninstall || !enable || !config || !logf || !stats) { printf("missing exports\n"); return 2; }

    WNDCLASSA wc = { 0 }; wc.lpfnWndProc = DefWindowProcA; wc.hInstance = GetModuleHandleA(NULL); wc.lpszClassName = "hdct";
    RegisterClassA(&wc);
    HWND w = CreateWindowA("hdct", "hdct", WS_OVERLAPPEDWINDOW, 0, 0, 640, 360, NULL, NULL, wc.hInstance, NULL);
    IDirect3D8 *d3d = Direct3DCreate8(D3D_SDK_VERSION);
    D3DDISPLAYMODE dm; IDirect3D8_GetAdapterDisplayMode(d3d, 0, &dm);
    fmt = dm.Format;
    pp.BackBufferWidth = BW; pp.BackBufferHeight = BH; pp.BackBufferFormat = fmt; pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.Windowed = TRUE; pp.hDeviceWindow = w; pp.EnableAutoDepthStencil = TRUE; pp.AutoDepthStencilFormat = D3DFMT_D16;
    pp.Flags = D3DPRESENTFLAG_LOCKABLE_BACKBUFFER;
    D3DPRESENT_PARAMETERS pp0 = pp;
    HRESULT hr = IDirect3D8_CreateDevice(d3d, 0, D3DDEVTYPE_HAL, w, D3DCREATE_SOFTWARE_VERTEXPROCESSING, &pp, &dev);
    if (FAILED(hr)) { printf("CreateDevice failed %#lx\n", hr); return 2; }
    {   /* which Direct3D 8 runs the test (as test.c) */
        char p[MAX_PATH] = "?"; HMODULE m = GetModuleHandleA("d3d8.dll");
        if (m) GetModuleFileNameA(m, p, sizeof p);
        printf("d3d8.dll: %s; under it:%s%s%s%s\n", p, GetModuleHandleA("d3d9.dll") ? " d3d9" : "", GetModuleHandleA("d3d11.dll") ? " d3d11" : "",
               GetModuleHandleA("d3d12.dll") ? " d3d12" : "", GetModuleHandleA("vulkan-1.dll") ? " vulkan" : "");
    }
    img = malloc((size_t)BW * BH * 4);

    make_canvas();
    IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &bb);
    IDirect3DDevice8_GetDepthStencilSurface(dev, &bbz);
    IDirect3DDevice8_CreateTexture(dev, 16, 16, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &stripes);
    D3DLOCKED_RECT lr;
    IDirect3DTexture8_LockRect(stripes, 0, &lr, NULL, 0);
    for (int y = 0; y < 16; y++) for (int x = 0; x < 16; x++) ((uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch))[x] = (x & 1) ? 0xffffffff : 0xff000000;
    IDirect3DTexture8_UnlockRect(stripes, 0);
    IDirect3DDevice8_CreateVertexBuffer(dev, 8 * sizeof(vtx_t), D3DUSAGE_WRITEONLY, FVF, D3DPOOL_MANAGED, &vb);
    BYTE *p;
    IDirect3DVertexBuffer8_Lock(vb, 0, 0, &p, 0);
    pquad((vtx_t *)p, 700, 100, 760, 140, 0xff0000ff);
    pquad((vtx_t *)p + 4, 800, 100, 860, 140, 0xffffff00);
    IDirect3DVertexBuffer8_Unlock(vb);
    IDirect3DDevice8_CreateIndexBuffer(dev, 6 * 2, D3DUSAGE_WRITEONLY, D3DFMT_INDEX16, D3DPOOL_MANAGED, &ib);
    IDirect3DIndexBuffer8_Lock(ib, 0, 0, &p, 0);
    WORD idx[6] = { 4, 5, 6, 5, 7, 6 }; memcpy(p, idx, sizeof idx);
    IDirect3DIndexBuffer8_Unlock(ib);

    vt = *(void ***)dev;
    void *vt0[80]; memcpy(vt0, vt, sizeof vt0);
    double s[24];

    /* --- baseline: the game as it is ---------------------------------------------------------------------------- */
    frame(); frame();
    meas_t base = measure();
    uint32_t *base_img = malloc((size_t)BW * BH * 4); memcpy(base_img, img, (size_t)BW * BH * 4);
    show("vanilla", base);
    CHECK(base.red.n && base.green.n && base.blue.n && base.yellow.n && base.mag.n, "baseline draws everything");

    /* --- chaining D: a hook under xihdui canvas draws through the vtable from inside its own hook ------------------------- */
    e_orig = vt[72]; vput(72, (void *)e_DPUP);
    e_armed = 1; frame();
    box_t ev = bbox(3);
    CHECK(e_drawn && ev.n, "D: vanilla, the hook's own square drawn (%d,%d-%d,%d)", ev.x0, ev.y0, ev.x1, ev.y1);
    CHECK(install(dev) == 0, "D: install over it");
    frame(); e_armed = 1; frame();
    box_t eh = bbox(3);
    CHECK(e_drawn && eh.n && box_close(ev, eh, 4) && same_layout(base, measure(), 4), "D: its square drawn too, scaled with the canvas (%d,%d-%d,%d)", eh.x0, eh.y0, eh.x1, eh.y1);
    CHECK(uninstall() == 0, "D: uninstall");
    vput(72, e_orig);
    CHECK(memcmp(vt, vt0, sizeof vt0) == 0, "D: vtable as before");


    /* --- xihdui canvas on, int mode ----------------------------------------------------------------------------------- */
    CHECK(install(dev) == 0, "install");
    char logpath[MAX_PATH]; GetTempPathA(MAX_PATH, logpath); strcat(logpath, "xihdui canvas_test.log");
    frame();                                          /* the canvas is found at this frame's composite */
    stats(s);
    CHECK(s[2] == 1 && s[3] == CW && s[4] == CH, "canvas found: %gx%g", s[3], s[4]);
    CHECK(logf(logpath, 1) == 0, "frame log armed");
    frame();
    meas_t hd = measure();
    show("xihdui canvas", hd);
    stats(s);
    CHECK(s[5] == CW * 4 && s[6] == CH * 4 && s[7] == 4 && s[8] == 4, "shadow %gx%g, k %g x %g", s[5], s[6], s[7], s[8]);
    CHECK(s[10] >= 1 && s[14] >= 2 && s[16] >= 2 && s[17] >= 2 && s[18] >= 2 && s[15] == 0 && s[22] == 0,
          "stats: redirects %g, scaled %g, vb draws %g (unreadable %g), clears %g, viewports %g, composites %g, failures %g", s[10], s[11], s[14], s[15], s[16], s[17], s[18], s[22]);
    CHECK(same_layout(base, hd, 4), "same layout as vanilla (clear rect, viewport clip, vb, indexed vb, indexed up, within 4 px)");
    CHECK(seen_rt == cs, "GetRenderTarget on the canvas gives the game its canvas surface");
    CHECK(seen_vp.X == 300 && seen_vp.Y == 400 && seen_vp.Width == 200 && seen_vp.Height == 100, "GetViewport gives the game its own viewport (%lu,%lu %lux%lu)", seen_vp.X, seen_vp.Y, seen_vp.Width, seen_vp.Height);
    CHECK(hd.full >= 3 && hd.full > base.full && hd.part < base.part, "1 px line: %d full + %d partial px (vanilla %d full + %d partial): sharp, not a blurry stretch", hd.full, hd.part, base.full, base.part);
    CHECK(hd.trans >= 12 && base.trans <= 4, "stripes minified onto 8 canvas px: %d light/dark changes at 4x (vanilla %d)", hd.trans, base.trans);
    {
        FILE *f = fopen(logpath, "r"); char line[512]; int rt = 0, comp = 0, dp = 0;
        if (f) { while (fgets(line, sizeof line, f)) { if (strstr(line, "SetRT canvas 1010x568 -> shadow 4040x2272")) rt = 1; if (strstr(line, "composite from the shadow")) comp = 1; if (strstr(line, " DP prim")) dp = 1; } fclose(f); }
        CHECK(rt && comp && dp, "frame log has the redirect, a vertex-buffer draw and the composite (%s)", logpath);
    }

    /* off: takes effect at Present */
    enable(0); frame(); frame();
    CHECK(memcmp(img, base_img, (size_t)BW * BH * 4) == 0, "xh_canvas_enable(0): identical to vanilla");
    enable(1); frame(); frame();
    CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "xh_canvas_enable(1): upscaled again");

    /* exact mode: shadow = back buffer */
    config(1, -1, -1); frame(); frame();
    meas_t ex = measure(); show("exact", ex); stats(s);
    CHECK(s[5] == BW && s[6] == BH && same_layout(base, ex, 4) && ex.trans >= 12, "exact mode: shadow %gx%g, same layout, stripes %d", s[5], s[6], ex.trans);
    config(2, 2, -1); frame(); frame(); stats(s);
    CHECK(s[5] == CW * 2 && same_layout(base, measure(), 4), "fixed k 2: shadow %gx%g", s[5], s[6]);
    config(0, -1, -1); frame(); frame();

    /* Reset: our DEFAULT-pool surfaces must not block it; the canvas is found again afterwards */
    free_canvas();
    IDirect3DSurface8_Release(bb); IDirect3DSurface8_Release(bbz);
    pp = pp0;
    hr = IDirect3DDevice8_Reset(dev, &pp);
    CHECK(SUCCEEDED(hr), "Reset with xihdui canvas active (%#lx)", hr);
    IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &bb);
    IDirect3DDevice8_GetDepthStencilSurface(dev, &bbz);
    make_canvas();
    frame(); frame();
    stats(s);
    CHECK(s[20] == 1 && s[2] == 1 && s[5] == CW * 4 && same_layout(base, measure(), 4) && measure().trans >= 12, "after Reset: canvas found again and upscaled");

    /* recording a state block: Windows' d3d8 puts its own setters back over ours at the end; ours must be back */
    {
        void *pre[80]; memcpy(pre, vt, sizeof pre);
        DWORD tok = 0;
        IDirect3DDevice8_BeginStateBlock(dev);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)canvas);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHAREF, 1);
        IDirect3DDevice8_EndStateBlock(dev, &tok);
        CHECK(memcmp(vt, pre, sizeof pre) == 0, "recording a state block leaves the hooks in place");
        IDirect3DDevice8_ApplyStateBlock(dev, tok);     /* the canvas: the shadow stands in for it */
        frame(); frame();
        CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "after recording and applying it: still upscaled");
        IDirect3DDevice8_DeleteStateBlock(dev, tok);
    }
    /* a state block captured while the shadow stood in for the canvas, applied after something else was bound: the
     * shadow is bound again and must be on our books, so Reset (which needs our DEFAULT-pool shadow unbound) works */
    {
        DWORD tok = 0;
        /* (what this Direct3D 8 does by itself, with two plain textures: dgVoodoo's created D3DSBT_ALL blocks keep no
         * textures, so applying one leaves stage 0 as it is) */
        IDirect3DTexture8 *plain = NULL; IDirect3DBaseTexture8 *pt = NULL;
        IDirect3DDevice8_CreateTexture(dev, 8, 8, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &plain);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)plain);
        IDirect3DDevice8_CreateStateBlock(dev, D3DSBT_ALL, &tok);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)stripes);
        IDirect3DDevice8_ApplyStateBlock(dev, tok);
        IDirect3DDevice8_GetTexture(dev, 0, &pt); if (pt) IDirect3DBaseTexture8_Release(pt);
        int keeps = pt == (IDirect3DBaseTexture8 *)plain;
        IDirect3DDevice8_DeleteStateBlock(dev, tok); IDirect3DDevice8_SetTexture(dev, 0, NULL); IDirect3DTexture8_Release(plain);
        if (!keeps) printf("      (this Direct3D 8's created blocks keep no textures: a created block leaves stage 0 as it is)\n");
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)canvas);          /* the shadow, in its place */
        IDirect3DDevice8_CreateStateBlock(dev, D3DSBT_ALL, &tok);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)stripes);
        IDirect3DDevice8_ApplyStateBlock(dev, tok);
        IDirect3DBaseTexture8 *t = NULL; IDirect3DDevice8_GetTexture(dev, 0, &t); if (t) IDirect3DBaseTexture8_Release(t);
        CHECK(t == (IDirect3DBaseTexture8 *)(keeps ? canvas : stripes), "state block captured with the shadow, applied: GetTexture gives the game its canvas (or, keeping no textures, what it bound)");
        IDirect3DDevice8_DeleteStateBlock(dev, tok);
        IDirect3DSurface8_Release(cs); IDirect3DTexture8_Release(canvas); cs = NULL; canvas = NULL;   /* (no unbind first) */
        if (effect) { IDirect3DTexture8_Release(effect); effect = NULL; }
        if (effect2) { IDirect3DTexture8_Release(effect2); effect2 = NULL; }
        IDirect3DSurface8_Release(bb); IDirect3DSurface8_Release(bbz);
        pp = pp0;
        hr = IDirect3DDevice8_Reset(dev, &pp);
        CHECK(SUCCEEDED(hr), "Reset after that state block (%#lx)", hr);
        IDirect3DDevice8_GetBackBuffer(dev, 0, D3DBACKBUFFER_TYPE_MONO, &bb);
        IDirect3DDevice8_GetDepthStencilSurface(dev, &bbz);
        make_canvas();
        frame(); frame();
        CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "after it: upscaled again");
    }

    /* the canvas freed and made again without a Reset: found again (ours is let go once only we hold it) */
    free_canvas(); make_canvas();
    frame(); frame(); frame();
    CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "canvas made again without Reset: found and upscaled");
    /* freed between its composite and Present (as the menus' size changing does), a few times over */
    for (int i = 0; i < 12; i++) { free_late = 1; frame(); if (i & 1) frame(); }
    frame(); frame(); frame(); frame();
    CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "canvas freed between its composite and Present, 12 times: found and upscaled");

    /* a texture ruled out as the canvas (no render-target use), freed, and a canvas made in its place: looked at again */
    {
        free_canvas(); frame();                            /* (canvas gone: ours is let go at Present) */
        IDirect3DTexture8 *plain = NULL;
        IDirect3DDevice8_CreateTexture(dev, CW, CH, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &plain);
        vtx_t q[4]; quad(q, 0, 0, BW, BH, 0xffffffff);
        IDirect3DDevice8_SetRenderTarget(dev, bb, bbz);
        IDirect3DDevice8_BeginScene(dev);
        IDirect3DDevice8_SetVertexShader(dev, FVF);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)plain);
        IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, q, sizeof q[0]);   /* a full-screen quad from it */
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
        IDirect3DDevice8_EndScene(dev);
        IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
        void *was = plain;
        IDirect3DTexture8_Release(plain);
        make_canvas();
        frame(); frame();
        CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "a canvas made after a ruled-out texture was freed: found (%s address)",
              (void *)canvas == was ? "same" : "another");
    }

    /* uninstall */
    CHECK(uninstall() == 0, "uninstall (all slots restored)");
    CHECK(memcmp(vt, vt0, sizeof vt0) == 0, "vtable exactly as before");
    frame(); frame();
    CHECK(memcmp(img, base_img, (size_t)BW * BH * 4) == 0, "after uninstall: identical to vanilla");

    /* --- chaining A: another hook first, xihdui canvas over it ------------------------------------------------------- */
    dummy_install(); void *vt_d[80]; memcpy(vt_d, vt, sizeof vt_d);
    CHECK(install(dev) == 0, "A: install over another hook");
    d_calls = 0; frame(); frame();
    CHECK(d_calls > 0 && same_layout(base, measure(), 4) && measure().trans >= 12, "A: upscaled, the other hook still called (%d calls)", d_calls);
    CHECK(uninstall() == 0 && memcmp(vt, vt_d, sizeof vt_d) == 0, "A: uninstall gives the slots back to the other hook");
    dummy_uninstall();
    CHECK(memcmp(vt, vt0, sizeof vt0) == 0, "A: vtable as before");

    /* --- chaining B: xihdui canvas first, another hook over it, xihdui canvas removed first ------------------------------- */
    CHECK(install(dev) == 0, "B: install");
    dummy_install();
    d_calls = 0; frame(); frame();
    CHECK(d_calls > 0 && same_layout(base, measure(), 4) && measure().trans >= 12, "B: upscaled under the other hook (%d calls)", d_calls);
    CHECK(uninstall() == 1, "B: uninstall reports slots hooked after us (left as pass-through)");
    frame(); frame();
    CHECK(memcmp(img, base_img, (size_t)BW * BH * 4) == 0, "B: pass-through: identical to vanilla");
    CHECK(install(dev) == 0, "B: install again while still in the other hook's chain");
    frame(); frame();
    CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "B: upscaled again (no loop)");
    CHECK(uninstall() == 1, "B: uninstall again (pass-through)");
    dummy_uninstall();                               /* puts our (pass-through) hooks back in the slots */
    frame(); frame();
    CHECK(memcmp(img, base_img, (size_t)BW * BH * 4) == 0, "B: other hook gone, our pass-through left: identical to vanilla");
    CHECK(install(dev) == 0, "B: install with our pass-through in the slots");
    frame(); frame();
    CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "B: upscaled");
    CHECK(uninstall() == 0 && memcmp(vt, vt0, sizeof vt0) == 0, "B: uninstall: vtable exactly as before");

    /* --- chaining C: xihdui canvas over a hook that is then removed naively under it ---------------------------------- */
    dummy_install();
    CHECK(install(dev) == 0, "C: install over another hook");
    dummy_uninstall();                               /* writes d3d8's pointers back: xihdui canvas is cut out */
    CHECK(install(dev) == -1, "C: still installed");
    CHECK(uninstall() == 1, "C: uninstall when cut out: slots left alone");
    CHECK(memcmp(vt, vt0, sizeof vt0) == 0, "C: vtable as before");
    CHECK(install(dev) == 0, "C: install again patches afresh");
    frame(); frame();
    CHECK(same_layout(base, measure(), 4) && measure().trans >= 12, "C: upscaled");
    CHECK(uninstall() >= 0 && memcmp(vt, vt0, sizeof vt0) == 0, "C: uninstall: vtable exactly as before");

    /* --- a reload: installed while the game runs, in a frame where another target is drawn over the screen after the
     * menus (as one is only now and then): taken for the canvas at first, the canvas (drawn every frame) is found
     * within a few frames (0.14.33: before, it was never found again, and the menus stayed stretched) ---------------- */
    IDirect3DDevice8_CreateTexture(dev, 1600, 900, 1, D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &late);
    CHECK(install(dev) == 0, "reload: install");
    late_on = 1; frame();
    stats(s);
    printf("      (first frame: %gx%g taken for the canvas)\n", s[3], s[4]);
    for (int i = 0; i < 8; i++) { late_on = i & 1; frame(); }
    late_on = 0; frame();
    stats(s);
    CHECK(s[2] == 1 && s[3] == CW && s[4] == CH && s[5] == CW * 4 && same_layout(base, measure(), 4) && measure().trans >= 12,
          "reload: the canvas found again (%gx%g, shadow %gx%g) and upscaled, a target drawn after it every other frame", s[3], s[4], s[5], s[6]);
    CHECK(uninstall() >= 0 && memcmp(vt, vt0, sizeof vt0) == 0, "reload: uninstall: vtable exactly as before");
    IDirect3DTexture8_Release(late); late = NULL;

    printf(fails ? "%d FAILED\n" : "all passed\n", fails);
    return fails != 0;
}
