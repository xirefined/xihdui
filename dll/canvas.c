/* xihdui canvas - FFXI's menu canvas rendered at K x its size, so menus, chat and the party list are drawn sharp
 * instead of at 1010x568 and stretched 3.8x onto a 4K back buffer.
 *
 * The game draws its whole UI into a small render-target texture (the canvas) and, once per frame, copies it onto
 * the back buffer with one full-screen quad (DrawPrimitiveUP, XYZRHW, UV 0..1). This DLL patches the game device's
 * vtable and
 *   - finds the canvas: the render-target texture that a full-screen screen-space quad samples onto the back buffer;
 *   - when the game sets the canvas as render target, sets its own shadow target K x larger instead (with a depth
 *     surface at least that big), and scales what is in pixels: viewports, Clear rectangles and every screen-space
 *     (XYZRHW) vertex, from user memory or from vertex buffers. Transformed geometry goes through the viewport, so it
 *     needs nothing more. Get* calls give the game back what it set (canvas surface, its depth surface, its viewport);
 *   - when the game binds the canvas texture (the composite), binds the shadow instead. UVs are normalised, so the
 *     composite maps it exactly; optionally the composite quad is moved by half a pixel so 1:1 sampling is exact.
 * Device Reset drops our D3DPOOL_DEFAULT surfaces first and forgets the canvas; it is found again afterwards.
 *
 * Chaining: every slot is patched by saving whatever pointer is in it (another hook, e.g. hdnames, or d3d8's own)
 * and calling that. Uninstall puts the saved pointer back only if the slot still points to us; otherwise something
 * hooked after us and we stay in its chain as a pass-through (g_active = 0). A later install re-activates that
 * pass-through instead of patching on top of it (which would loop).
 *
 * Part of xihdui (xh.c installs it before its own hooks, so xihdui's hooks run first and call through to these).
 * All state lives on the game's render thread.
 */
#define COBJMACROS
#include <windows.h>
#include <d3d8.h>
#include <stddef.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "hdmath.h"
#include "crashrec.h"

#define EXPORT __declspec(dllexport)
#define SLOT(m) (offsetof(IDirect3DDevice8Vtbl, m) / sizeof(void *))
#define NSLOT 80
#define NSTAGE 8

typedef HRESULT(__stdcall *Reset_t)(IDirect3DDevice8 *, D3DPRESENT_PARAMETERS *);
typedef HRESULT(__stdcall *Present_t)(IDirect3DDevice8 *, const RECT *, const RECT *, HWND, const RGNDATA *);
typedef HRESULT(__stdcall *CopyRects_t)(IDirect3DDevice8 *, IDirect3DSurface8 *, const RECT *, UINT, IDirect3DSurface8 *, const POINT *);
typedef HRESULT(__stdcall *SetRT_t)(IDirect3DDevice8 *, IDirect3DSurface8 *, IDirect3DSurface8 *);
typedef HRESULT(__stdcall *GetSurf_t)(IDirect3DDevice8 *, IDirect3DSurface8 **);
typedef HRESULT(__stdcall *Clear_t)(IDirect3DDevice8 *, DWORD, const D3DRECT *, DWORD, D3DCOLOR, float, DWORD);
typedef HRESULT(__stdcall *SetVP_t)(IDirect3DDevice8 *, const D3DVIEWPORT8 *);
typedef HRESULT(__stdcall *GetVP_t)(IDirect3DDevice8 *, D3DVIEWPORT8 *);
typedef HRESULT(__stdcall *ApplySB_t)(IDirect3DDevice8 *, DWORD);
typedef HRESULT(__stdcall *GetTex_t)(IDirect3DDevice8 *, DWORD, IDirect3DBaseTexture8 **);
typedef HRESULT(__stdcall *SetTex_t)(IDirect3DDevice8 *, DWORD, IDirect3DBaseTexture8 *);
typedef HRESULT(__stdcall *DP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, UINT);
typedef HRESULT(__stdcall *DIP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, UINT, UINT, UINT);
typedef HRESULT(__stdcall *DPUP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, const void *, UINT);
typedef HRESULT(__stdcall *DIPUP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, UINT, UINT, const void *, D3DFORMAT, const void *, UINT);

/* IID_IDirect3DTexture8, here so the DLL does not import d3d8.dll */
static const GUID xh_canvas_IID_Tex8 = { 0xe4cdd575, 0x2866, 0x4f01, { 0xb1, 0x2e, 0x7e, 0xec, 0xe1, 0xec, 0x93, 0x58 } };

static IDirect3DDevice8 *g_dev;
static void put(int i, void *fn);
static void **g_vtbl;
/* Per slot, a stack of "next" pointers, one per time we wrote our hook into the slot (normally one). Instance n of
 * our hook in a chain calls g_stack[slot][n]. When another hook was installed over ours and we were uninstalled, our
 * old instance stays in its chain as a pass-through; installing again puts a new instance on top. A call that comes
 * back into our hook while it is already running for that slot (g_depth > 0) is that older instance: it passes
 * through to its own next pointer, so the chain never loops. Only the outermost instance does any work.
 * A call that comes back deeper than we have instances was made by a hook below ours, from inside its own hook (it
 * draws something of its own through the vtable): that is a call of its own, done in full as a nested call
 * (g_nest: with its own scratch buffers, as the outer call's copy is still in use below). One level of it; deeper
 * than that is refused as before. With more than one instance, such a call cannot be told from an older instance's
 * and is passed through (drawn, not scaled). */
#define MAXI 8
static void *g_stack[NSLOT][MAXI];
static int g_top[NSLOT];          /* instances written into the slot and possibly still in a chain */
static void *g_last[NSLOT];       /* the next when the slot was given back (g_top 0): a caller still holding our hook passes to it */
static int g_asleep;               /* let go of where its hooks are (canvas_sleep): each slot with g_top is still in its chain */
static int g_depth[NSLOT];        /* our hook is running for this slot this many times (render thread only) */
static void *g_hook[NSLOT];
static volatile int g_active;     /* installed: hooks act; 0 = every hook passes straight through */
static int g_nest;                /* 1 while a nested call (above) runs */
/* call the next function in the chain from the outermost instance */
#define ORIG(T, m, ...) ({ int s_ = SLOT(m); g_depth[s_]++; HRESULT r_ = ((T)(g_top[s_] ? g_stack[s_][g_top[s_] - 1] : g_last[s_]))(__VA_ARGS__); g_depth[s_]--; r_; })
/* first line of every hook: an inner (older) instance passes straight through */
#define PASS(T, m, ...) do { int s_ = SLOT(m), d_ = g_depth[s_]; if (d_ > 0) { HRESULT r_; \
        if (d_ < g_top[s_]) { g_depth[s_]++; r_ = ((T)g_stack[s_][g_top[s_] - 1 - d_])(__VA_ARGS__); g_depth[s_]--; return r_; } \
        if (g_nest) return D3DERR_INVALIDCALL; \
        g_nest = 1; g_depth[s_] = 0; r_ = ((T)g_hook[s_])(__VA_ARGS__); g_depth[s_] = d_; g_nest = 0; return r_; } } while (0)

/* settings */
static int g_on = 1, g_on_req = 1;   /* redirect on (a change takes effect at the next Present) */
static int g_mode = 0;               /* 0 int: K = bb / canvas rounded up; 1 exact: shadow = back buffer size; 2 fixed K */
static int g_fixk = 4;
static int g_fixhalf = 1;            /* move the composite quad by -0.5 px when it is drawn from the shadow */

/* the device */
static UINT g_bb_w, g_bb_h, g_max_tw = 4096, g_max_th = 4096;
static int g_rt_bb = 1;              /* current render target is back-buffer sized */

/* the canvas: held (one reference) from when it is found. Where the game binds it, the shadow is bound in its place
 * and the device holds no reference of its own, so the game may release it meanwhile; ours is let go at Present or
 * when a stage stops standing in for it, once it is the only one left, and before Reset (forget_canvas) */
static IDirect3DTexture8 *g_canvas_tex;
static IDirect3DSurface8 *g_canvas_surf;
static UINT g_cw, g_ch;
static D3DFORMAT g_cfmt;

/* the shadow (ours) */
static IDirect3DTexture8 *g_shadow_tex;
static IDirect3DSurface8 *g_shadow_surf, *g_shadow_z;
static UINT g_sw, g_sh;
static float g_kx = 1, g_ky = 1;
static int g_ready;                  /* the shadow has been drawn into since it was created */
static int g_z_fresh;                /* our depth surface has never been cleared */

/* redirect state */
static int g_redir;                  /* the shadow is the render target on behalf of the canvas */
static IDirect3DSurface8 *g_game_z;  /* the depth surface the game set with the canvas (held while redirected: hold_z) */
static D3DVIEWPORT8 g_game_vp, g_set_vp;
static IDirect3DBaseTexture8 *g_game_tex[NSTAGE];   /* what the game bound (no refs) */
static int g_subst[NSTAGE];          /* the stage holds the shadow in place of the canvas */

static unsigned g_frame;
static double st_redirects, st_scaled, st_xformed, st_lines, st_vb, st_vbfail, st_clears, st_vps, st_composites,
              st_copyrects, st_resets, st_sbfix, st_fails;

/* frame log */
static FILE *g_log;
static int g_log_frames;
#define LOG(...) do { if (g_log) fprintf(g_log, __VA_ARGS__); } while (0)

/* scratch buffers: vertices (0) and indices or rects (1), one pair per nesting level (g_nest) */
static uint8_t *g_scr[2][2]; static size_t g_scrn[2][2];
static void *scratch(int which, size_t want) {
    uint8_t **b = &g_scr[g_nest][which]; size_t *n = &g_scrn[g_nest][which];
    if (want > *n) { void *p = realloc(*b, want + 4096); if (!p) return NULL; *b = p; *n = want + 4096; }
    return *b;
}

/* ---------------------------------------------------------------------------------------------------------------- */
static DWORD rs(IDirect3DDevice8 *d, D3DRENDERSTATETYPE s) { DWORD v = 0; IDirect3DDevice8_GetRenderState(d, s, &v); return v; }
static DWORD tss(IDirect3DDevice8 *d, D3DTEXTURESTAGESTATETYPE s) { DWORD v = 0; IDirect3DDevice8_GetTextureStageState(d, 0, s, &v); return v; }
static DWORD cur_fvf(IDirect3DDevice8 *d) { DWORD h = 0; IDirect3DDevice8_GetVertexShader(d, &h); return h; }
static int is_rhw(DWORD fvf) { return (fvf & D3DFVF_POSITION_MASK) == D3DFVF_XYZRHW; }
static UINT nverts(D3DPRIMITIVETYPE pt, UINT c) {
    switch (pt) {
    case D3DPT_POINTLIST: return c;
    case D3DPT_LINELIST: return c * 2;
    case D3DPT_LINESTRIP: return c + 1;
    case D3DPT_TRIANGLELIST: return c * 3;
    case D3DPT_TRIANGLESTRIP: case D3DPT_TRIANGLEFAN: return c + 2;
    default: return 0;
    }
}
static void tex_size(IDirect3DBaseTexture8 *t, UINT *w, UINT *h) {
    *w = *h = 0;
    D3DSURFACE_DESC d;
    if (t && IDirect3DBaseTexture8_GetType(t) == D3DRTYPE_TEXTURE && SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)t, 0, &d))) { *w = d.Width; *h = d.Height; }
}

/* pixel edges map by k; vertex positions follow the pixel-centre convention, edges at n - 0.5 */
static void scale_verts(uint8_t *v, UINT first, UINT n, UINT stride) {
    for (UINT i = 0; i < n; i++) {
        float *p = (float *)(v + (size_t)(first + i) * stride);
        p[0] = (p[0] + 0.5f) * g_kx - 0.5f;
        p[1] = (p[1] + 0.5f) * g_ky - 0.5f;
    }
}
static D3DVIEWPORT8 scale_vp(const D3DVIEWPORT8 *v) {
    D3DVIEWPORT8 o = *v;
    long x0 = lroundf(v->X * g_kx), y0 = lroundf(v->Y * g_ky);
    long x1 = lroundf((v->X + v->Width) * g_kx), y1 = lroundf((v->Y + v->Height) * g_ky);
    if (x1 > (long)g_sw) x1 = g_sw;
    if (y1 > (long)g_sh) y1 = g_sh;
    o.X = x0; o.Y = y0; o.Width = x1 > x0 ? x1 - x0 : 0; o.Height = y1 > y0 ? y1 - y0 : 0;
    return o;
}

static void log_states(IDirect3DDevice8 *d) {
    if (!g_log) return;
    UINT tw, th; tex_size(g_game_tex[0], &tw, &th);
    fprintf(g_log, " | tex %p %ux%u z %lu zw %lu blend %lu %lu/%lu atest %lu ref %lu func %lu | cop %lu aop %lu min %lu mag %lu\n",
            (void *)g_game_tex[0], tw, th, rs(d, D3DRS_ZENABLE), rs(d, D3DRS_ZWRITEENABLE), rs(d, D3DRS_ALPHABLENDENABLE),
            rs(d, D3DRS_SRCBLEND), rs(d, D3DRS_DESTBLEND), rs(d, D3DRS_ALPHATESTENABLE), rs(d, D3DRS_ALPHAREF), rs(d, D3DRS_ALPHAFUNC),
            tss(d, D3DTSS_COLOROP), tss(d, D3DTSS_ALPHAOP), tss(d, D3DTSS_MINFILTER), tss(d, D3DTSS_MAGFILTER));
}
static void log_v0(const uint8_t *before, const uint8_t *after, UINT stride) {
    if (!g_log || !before || stride < 16) return;
    const float *a = (const float *)before;
    fprintf(g_log, "   v0 %.2f,%.2f", a[0], a[1]);
    if (after) { const float *b = (const float *)after; fprintf(g_log, " -> %.2f,%.2f", b[0], b[1]); }
    fputc('\n', g_log);
}

/* ---------------------------------------------------------------------------------------------------------------- */
static void hold_z(IDirect3DSurface8 *z) {
    if (z) IDirect3DSurface8_AddRef(z);
    if (g_game_z) IDirect3DSurface8_Release(g_game_z);
    g_game_z = z;
}
static void forget_canvas(void) {
    if (g_canvas_tex) IDirect3DTexture8_Release(g_canvas_tex);
    g_canvas_tex = NULL; g_canvas_surf = NULL;
}
static int g_npc;                                 /* (the last frame's composites, below) */
static int comps_hold(IDirect3DBaseTexture8 *t);  /* (1: this frame's composites hold t, below) */
void uiscale_frame(void); void uiscale_flush(void);   /* uiscale.c */
/* let go of the canvas once ours is the only reference left (the game released it, and nothing stands in for it) */
static void canvas_tidy(void) {
    if (!g_canvas_tex || g_redir) return;
    for (DWORD s = 0; s < NSTAGE; s++) if (g_subst[s]) return;
    ULONG c = IDirect3DTexture8_AddRef(g_canvas_tex); IDirect3DTexture8_Release(g_canvas_tex);
    if (c <= 2 + (ULONG)comps_hold((IDirect3DBaseTexture8 *)g_canvas_tex)) { LOG("f%u canvas %p released by the game: let go\n", g_frame, (void *)g_canvas_tex); forget_canvas(); g_npc = 0; }   /* (its frames running too: a new texture may have the address of one freed with it) */
}
static void drop_shadow(void) {
    if (g_shadow_surf) { IDirect3DSurface8_Release(g_shadow_surf); g_shadow_surf = NULL; }
    if (g_shadow_tex) { IDirect3DTexture8_Release(g_shadow_tex); g_shadow_tex = NULL; }
    if (g_shadow_z) { IDirect3DSurface8_Release(g_shadow_z); g_shadow_z = NULL; }
    g_sw = g_sh = 0; g_ready = 0;
}

/* the shadow's size for the current canvas, back buffer and mode; 0 if there is nothing to gain */
static int shadow_size(UINT *w, UINT *h, float *kx, float *ky) {
    if (!g_cw || !g_ch) return 0;
    if (g_mode == 1) {
        *w = g_bb_w; *h = g_bb_h; *kx = (float)g_bb_w / g_cw; *ky = (float)g_bb_h / g_ch;
    } else {
        /* (the next whole multiple up, the screen's copy reduced from it: rounded down, as 2 for a scale of 2.3, it was
         * enlarged to the screen and every letter in the menus was soft) */
        int k = g_mode == 2 ? g_fixk : (int)ceilf((float)g_bb_w / g_cw - 0.02f);
        if (g_mode != 2 && k < 2) k = 2;         /* (a UI scale under 1.5: doubled all the same, and reduced when the game draws it on the screen) */
        /* (below 4K too, the canvas 4K has, 4x, where it is no wider than that one: at 2x and 3x the letters' edges came out
         * ragged, and specks of the letters beside them on the atlas showed; reduced when the game draws it on the screen) */
        if (g_mode != 2) while (k < 4 && g_cw * (k + 1) <= 4096) k++;
        if (k > 8) k = 8;
        while (k > 1 && (g_cw * k > g_max_tw || g_ch * k > g_max_th)) k--;
        *w = g_cw * k; *h = g_ch * k; *kx = *ky = (float)k;
    }
    if (*w > g_max_tw || *h > g_max_th) return 0;
    return *w > g_cw || *h > g_ch;
}

static int ensure_shadow(void) {
    UINT w, h; float kx, ky;
    if (!shadow_size(&w, &h, &kx, &ky)) return 0;
    if (g_shadow_tex && w == g_sw && h == g_sh) { g_kx = kx; g_ky = ky; return 1; }
    static UINT bad_w, bad_h; static unsigned bad_at;   /* (a size that could not be made: tried again some seconds on, not at every bind) */
    if (w == bad_w && h == bad_h && g_frame - bad_at < 600) return 0;
    drop_shadow();
    if (FAILED(IDirect3DDevice8_CreateTexture(g_dev, w, h, 1, D3DUSAGE_RENDERTARGET, g_cfmt, D3DPOOL_DEFAULT, &g_shadow_tex))) {
        g_shadow_tex = NULL; st_fails++; bad_w = w; bad_h = h; bad_at = g_frame; LOG("f%u could not create the shadow %ux%u fmt %d\n", g_frame, w, h, (int)g_cfmt); return 0;
    }
    IDirect3DTexture8_GetSurfaceLevel(g_shadow_tex, 0, &g_shadow_surf);
    g_sw = w; g_sh = h; g_kx = kx; g_ky = ky; g_ready = 0;
    LOG("f%u shadow %ux%u for canvas %ux%u, k %.4f x %.4f\n", g_frame, w, h, g_cw, g_ch, kx, ky);
    return 1;
}

/* the depth surface to use with the shadow: the game's if it is big enough, else ours in the same format */
static IDirect3DSurface8 *pick_z(IDirect3DSurface8 *gz) {
    if (!gz) return NULL;
    D3DSURFACE_DESC d;
    if (FAILED(IDirect3DSurface8_GetDesc(gz, &d))) return gz;
    if (d.Width >= g_sw && d.Height >= g_sh) return gz;
    if (g_shadow_z) {
        D3DSURFACE_DESC o;
        if (SUCCEEDED(IDirect3DSurface8_GetDesc(g_shadow_z, &o)) && o.Format == d.Format) return g_shadow_z;
        IDirect3DSurface8_Release(g_shadow_z); g_shadow_z = NULL;
    }
    if (FAILED(IDirect3DDevice8_CreateDepthStencilSurface(g_dev, g_sw, g_sh, d.Format, D3DMULTISAMPLE_NONE, &g_shadow_z))) {
        g_shadow_z = NULL; st_fails++; LOG("f%u could not create a depth surface %ux%u fmt %d\n", g_frame, g_sw, g_sh, (int)d.Format); return NULL;
    }
    g_z_fresh = 1;
    return g_shadow_z;
}
static void clear_fresh_z(IDirect3DDevice8 *self, IDirect3DSurface8 *z) {
    if (!z || z != g_shadow_z || !g_z_fresh) return;
    D3DSURFACE_DESC d; DWORD fl = D3DCLEAR_ZBUFFER;
    if (SUCCEEDED(IDirect3DSurface8_GetDesc(z, &d)) && (d.Format == D3DFMT_D24S8 || d.Format == D3DFMT_D15S1 || d.Format == D3DFMT_D24X4S4)) fl |= D3DCLEAR_STENCIL;
    ORIG(Clear_t, Clear, self, 0, NULL, fl, 0, 1.0f, 0);
    g_z_fresh = 0;
}

static int is_canvas_surf(IDirect3DSurface8 *rt) {
    if (!g_canvas_tex || !rt) return 0;
    D3DSURFACE_DESC d;
    if (FAILED(IDirect3DSurface8_GetDesc(rt, &d)) || d.Width != g_cw || d.Height != g_ch) return 0;
    if (rt == g_canvas_surf) return 1;
    IDirect3DTexture8 *c = NULL;   /* only for canvas-sized surfaces: DXVK logs a warning for every failed query */
    if (FAILED(IDirect3DSurface8_GetContainer(rt, &xh_canvas_IID_Tex8, (void **)&c)) || !c) return 0;
    IDirect3DTexture8_Release(c);
    if (c != g_canvas_tex) return 0;
    g_canvas_surf = rt;
    return 1;
}

/* the composite: a full-screen screen-space quad onto the back buffer, sampling a smaller render-target texture */
static int covers_screen(const uint8_t *v, UINT n, UINT stride) {
    float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
    for (UINT i = 0; i < n; i++) {
        const float *p = (const float *)(v + (size_t)i * stride);
        x0 = fminf(x0, p[0]); x1 = fmaxf(x1, p[0]);
        y0 = fminf(y0, p[1]); y1 = fmaxf(y1, p[1]);
    }
    return x0 <= 1 && y0 <= 1 && x1 >= g_bb_w - 1.5f && y1 >= g_bb_h - 1.5f;
}
/* Textures found unable to be the canvas (not a render target, or the wrong size) are remembered by address and
 * what they are: an address is reused when a texture is freed, so one that comes back as something else (the game's
 * new canvas, after a reset) is looked at again. A draw that does not cover the screen rules out nothing: the same
 * texture may be the composite in the next draw. */
static struct { IDirect3DBaseTexture8 *t; UINT w, h; DWORD usage; } neg[16];   /* (cleared at Reset: the sizes are the back buffer's) */
static int negi;
/* The canvas: the render target the game draws over the whole screen LAST in a frame (its menus go over everything,
 * scene effects included), and EVERY frame. A full-screen effect drawn from a target before the menus, square
 * (256x256 in Port Bastok) or not (1920x1080, seen after a login), is never it; nor is one drawn over the screen
 * only now and then (after the menus on some frames: found in a reload, which saw the canvas never again): the
 * canvas is the last drawn of the targets composited in each of the last three frames (with none yet, the first
 * frame's last, put right three frames later if it was not). */
#define NCOMP 6
typedef struct { IDirect3DBaseTexture8 *t; D3DSURFACE_DESC d; int run; } comp_t;
static comp_t g_fc[NCOMP]; static int g_nfc;      /* this frame's composites, in the order last drawn: each held until the frame ends (the game may free one it has drawn) */
static comp_t g_pc[NCOMP];                        /* the last frame's (g_npc), each with its frames running */
static int comps_hold(IDirect3DBaseTexture8 *t) { for (int i = 0; i < g_nfc; i++) if (g_fc[i].t == t) return 1; return 0; }
static void comps_release(void) { for (int i = 0; i < g_nfc; i++) IDirect3DBaseTexture8_Release(g_fc[i].t); g_nfc = 0; }
static void comps_clear(void) { comps_release(); g_npc = 0; }
static void comp_note(IDirect3DBaseTexture8 *t, const D3DSURFACE_DESC *d) {
    int i = 0;
    while (i < g_nfc && g_fc[i].t != t) i++;
    if (i < g_nfc) { comp_t c = g_fc[i]; memmove(&g_fc[i], &g_fc[i + 1], (g_nfc - i - 1) * sizeof *g_fc); g_fc[g_nfc - 1] = c; return; }
    if (g_nfc == NCOMP) { IDirect3DBaseTexture8_Release(g_fc[0].t); memmove(&g_fc[0], &g_fc[1], (NCOMP - 1) * sizeof *g_fc); g_nfc--; }
    IDirect3DBaseTexture8_AddRef(t);
    g_fc[g_nfc].t = t; g_fc[g_nfc].d = *d; g_fc[g_nfc].run = 0; g_nfc++;
}
static void adopt(IDirect3DDevice8 *self, IDirect3DBaseTexture8 *t, const D3DSURFACE_DESC *d) {
    /* (in place of another: the stages still showing its shadow get what the game bound) */
    for (DWORD s = 0; s < NSTAGE; s++) if (g_subst[s]) { ORIG(SetTex_t, SetTexture, self, s, g_game_tex[s]); g_subst[s] = 0; }
    forget_canvas();
    g_canvas_tex = (IDirect3DTexture8 *)t; IDirect3DTexture8_AddRef(g_canvas_tex);
    g_cw = d->Width; g_ch = d->Height; g_cfmt = d->Format;
    memset(neg, 0, sizeof neg);
    LOG("f%u canvas found: tex %p %ux%u fmt %d\n", g_frame, (void *)t, d->Width, d->Height, (int)d->Format);
}
/* a full-screen draw from texture t onto the back buffer: noted as one of this frame's composites if t could be
 * the canvas (a render target, smaller than the screen, not square) */
static void detect(IDirect3DDevice8 *self, IDirect3DBaseTexture8 *t, const uint8_t *v, UINT n, UINT stride) {
    if (!covers_screen(v, n, stride)) return;    /* (first: it is cheap, and most draws here are names' letters) */
    D3DSURFACE_DESC d;
    if (t == (IDirect3DBaseTexture8 *)g_canvas_tex) {
        d.Width = g_cw; d.Height = g_ch; d.Format = g_cfmt;
        comp_note(t, &d); return;
    }
    if (IDirect3DBaseTexture8_GetType(t) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)t, 0, &d))) return;
    for (int i = 0; i < 16; i++) if (neg[i].t == t && neg[i].w == d.Width && neg[i].h == d.Height && neg[i].usage == d.Usage) return;
    if (!(d.Usage & D3DUSAGE_RENDERTARGET) || d.Width < 64 || d.Height < 64 || d.Width > g_bb_w || d.Height > g_bb_h ||
        (d.Width == g_bb_w && d.Height == g_bb_h) || d.Width == d.Height) {
        int k = negi++ & 15;
        neg[k].t = t; neg[k].w = d.Width; neg[k].h = d.Height; neg[k].usage = d.Usage;
        return;
    }
    comp_note(t, &d);
}
/* at Present: the last drawn of the targets composited three frames running is the canvas (none yet: this frame's
 * last) */
static void detect_frame(IDirect3DDevice8 *self) {
    for (int i = 0; i < g_nfc; i++) {              /* (one only we hold now, the game freed after drawing it: not the canvas any more) */
        ULONG c = IDirect3DBaseTexture8_AddRef(g_fc[i].t); IDirect3DBaseTexture8_Release(g_fc[i].t);
        if (c > 2 + (ULONG)(g_fc[i].t == (IDirect3DBaseTexture8 *)g_canvas_tex)) continue;
        IDirect3DBaseTexture8_Release(g_fc[i].t);
        memmove(&g_fc[i], &g_fc[i + 1], (g_nfc - i - 1) * sizeof *g_fc); g_nfc--; i--;
    }
    for (int i = 0; i < g_nfc; i++) {
        g_fc[i].run = 1;
        for (int j = 0; j < g_npc; j++) if (g_pc[j].t == g_fc[i].t) { g_fc[i].run = g_pc[j].run + 1; break; }
    }
    const comp_t *pick = NULL;
    for (int i = g_nfc - 1; i >= 0 && !pick; i--) if (g_fc[i].run >= 3) pick = &g_fc[i];
    if (!pick && !g_canvas_tex && g_nfc) pick = &g_fc[g_nfc - 1];
    if (pick && pick->t != (IDirect3DBaseTexture8 *)g_canvas_tex) adopt(self, pick->t, &pick->d);
    memcpy(g_pc, g_fc, sizeof g_fc); g_npc = g_nfc; comps_release();   /* (g_pc: addresses only, never used as textures) */
}

/* --- hooks ------------------------------------------------------------------------------------------------------- */
static HRESULT __stdcall hk_SetRenderTarget(IDirect3DDevice8 *self, IDirect3DSurface8 *rt, IDirect3DSurface8 *z) {
    PASS(SetRT_t, SetRenderTarget, self, rt, z);
    if (!g_active) return ORIG(SetRT_t, SetRenderTarget, self, rt, z);
    if (!rt) {                                   /* the render target stays; only the depth surface changes */
        if (!g_redir) return ORIG(SetRT_t, SetRenderTarget, self, rt, z);
        IDirect3DSurface8 *zz = pick_z(z);
        HRESULT hr = ORIG(SetRT_t, SetRenderTarget, self, NULL, zz);
        if (SUCCEEDED(hr)) { hold_z(z); clear_fresh_z(self, zz); }
        return hr;
    }
    if (g_on && is_canvas_surf(rt) && ensure_shadow()) {
        IDirect3DSurface8 *zz = pick_z(z);
        HRESULT hr = ORIG(SetRT_t, SetRenderTarget, self, g_shadow_surf, zz);
        if (SUCCEEDED(hr)) {
            g_redir = 1; g_rt_bb = 0; hold_z(z); g_ready = 1; st_redirects++;
            D3DVIEWPORT8 full = { 0, 0, g_cw, g_ch, 0.0f, 1.0f }, sfull = { 0, 0, g_sw, g_sh, 0.0f, 1.0f };
            g_game_vp = full; g_set_vp = sfull;
            clear_fresh_z(self, zz);
            if (g_log) {
                D3DSURFACE_DESC zd = { 0 }; if (z) IDirect3DSurface8_GetDesc(z, &zd);
                fprintf(g_log, "f%u SetRT canvas %ux%u -> shadow %ux%u; game z %p %ux%u fmt %d -> %s\n", g_frame, g_cw, g_ch, g_sw, g_sh,
                        (void *)z, zd.Width, zd.Height, (int)zd.Format, !zz ? "none" : zz == z ? "game's" : "ours");
            }
            return hr;
        }
        st_fails++;
        LOG("f%u SetRT to the shadow failed %#lx: canvas used as is\n", g_frame, (unsigned long)hr);
    }
    HRESULT hr = ORIG(SetRT_t, SetRenderTarget, self, rt, z);
    if (SUCCEEDED(hr)) {
        D3DSURFACE_DESC d = { 0 };
        IDirect3DSurface8_GetDesc(rt, &d);
        g_redir = 0; hold_z(NULL);
        g_rt_bb = d.Width == g_bb_w && d.Height == g_bb_h;
        LOG("f%u SetRT %ux%u%s\n", g_frame, d.Width, d.Height, g_rt_bb ? " (back buffer)" : "");
    }
    return hr;
}

static HRESULT __stdcall hk_GetRenderTarget(IDirect3DDevice8 *self, IDirect3DSurface8 **out) {
    PASS(GetSurf_t, GetRenderTarget, self, out);
    if (g_active && g_redir && g_canvas_surf && out) { *out = g_canvas_surf; IDirect3DSurface8_AddRef(g_canvas_surf); return D3D_OK; }
    return ORIG(GetSurf_t, GetRenderTarget, self, out);
}
static HRESULT __stdcall hk_GetDepthStencilSurface(IDirect3DDevice8 *self, IDirect3DSurface8 **out) {
    PASS(GetSurf_t, GetDepthStencilSurface, self, out);
    if (g_active && g_redir && out) {
        *out = g_game_z;
        if (!g_game_z) return D3DERR_NOTFOUND;
        IDirect3DSurface8_AddRef(g_game_z);
        return D3D_OK;
    }
    return ORIG(GetSurf_t, GetDepthStencilSurface, self, out);
}

static HRESULT __stdcall hk_SetViewport(IDirect3DDevice8 *self, const D3DVIEWPORT8 *vp) {
    PASS(SetVP_t, SetViewport, self, vp);
    if (!g_active || !g_redir || !vp) return ORIG(SetVP_t, SetViewport, self, vp);
    D3DVIEWPORT8 s = scale_vp(vp);
    HRESULT hr = ORIG(SetVP_t, SetViewport, self, &s);
    if (SUCCEEDED(hr)) { g_game_vp = *vp; g_set_vp = s; }
    st_vps++;
    LOG("f%u SetViewport %lu,%lu %lux%lu -> %lu,%lu %lux%lu\n", g_frame, vp->X, vp->Y, vp->Width, vp->Height, s.X, s.Y, s.Width, s.Height);
    return hr;
}
static HRESULT __stdcall hk_GetViewport(IDirect3DDevice8 *self, D3DVIEWPORT8 *vp) {
    PASS(GetVP_t, GetViewport, self, vp);
    if (g_active && g_redir && vp) { *vp = g_game_vp; return D3D_OK; }
    return ORIG(GetVP_t, GetViewport, self, vp);
}

static HRESULT __stdcall hk_Clear(IDirect3DDevice8 *self, DWORD n, const D3DRECT *r, DWORD f, D3DCOLOR c, float z, DWORD st) {
    PASS(Clear_t, Clear, self, n, r, f, c, z, st);
    if (!g_active || !g_redir) return ORIG(Clear_t, Clear, self, n, r, f, c, z, st);
    st_clears++;
    LOG("f%u Clear n %lu flags %#lx color %08lx z %.2f%s\n", g_frame, n, f, (unsigned long)c, z, n && r ? "" : " (viewport)");
    if (!n || !r) return ORIG(Clear_t, Clear, self, n, r, f, c, z, st);
    D3DRECT *s = (D3DRECT *)scratch(1, n * sizeof(D3DRECT));
    if (!s) return ORIG(Clear_t, Clear, self, n, r, f, c, z, st);
    for (DWORD i = 0; i < n; i++) {
        s[i].x1 = lroundf(r[i].x1 * g_kx); s[i].y1 = lroundf(r[i].y1 * g_ky);
        s[i].x2 = lroundf(r[i].x2 * g_kx); s[i].y2 = lroundf(r[i].y2 * g_ky);
        LOG("   rect %ld,%ld-%ld,%ld -> %ld,%ld-%ld,%ld\n", r[i].x1, r[i].y1, r[i].x2, r[i].y2, s[i].x1, s[i].y1, s[i].x2, s[i].y2);
    }
    return ORIG(Clear_t, Clear, self, n, s, f, c, z, st);
}

/* A state block must never hold a texture of xihdui's: DXVK's d3d8 state blocks keep plain pointers (no reference),
 * and the shadow is let go of whenever no stage needs it (canvas_tidy), so a block applied later would bind freed
 * memory (a crash at login, 2026-10-26). While the game records one, its SetTexture calls go to the recorder as the
 * game made them (the canvas, not the shadow: ApplyStateBlock substitutes after); a capture of the device's state
 * (CaptureStateBlock, CreateStateBlock) sees the game's textures, ours put back after. */
static int g_sb_rec;
int xh_canvas_recording(void) { return g_sb_rec; }
static HRESULT __stdcall hk_SetTexture(IDirect3DDevice8 *self, DWORD stage, IDirect3DBaseTexture8 *tex) {
    PASS(SetTex_t, SetTexture, self, stage, tex);
    if (!g_active || stage >= NSTAGE || g_sb_rec) return ORIG(SetTex_t, SetTexture, self, stage, tex);
    g_game_tex[stage] = tex;
    if (tex && tex == (IDirect3DBaseTexture8 *)g_canvas_tex && g_on && g_ready && g_shadow_tex) {
        g_subst[stage] = 1;
        return ORIG(SetTex_t, SetTexture, self, stage, (IDirect3DBaseTexture8 *)g_shadow_tex);
    }
    int was = g_subst[stage];
    g_subst[stage] = 0;
    HRESULT hr = ORIG(SetTex_t, SetTexture, self, stage, tex);
    if (was) canvas_tidy();
    return hr;
}
static HRESULT __stdcall hk_GetTexture(IDirect3DDevice8 *self, DWORD stage, IDirect3DBaseTexture8 **out) {
    PASS(GetTex_t, GetTexture, self, stage, out);
    if (g_active && stage < NSTAGE && g_subst[stage] && out && g_canvas_tex) {
        *out = (IDirect3DBaseTexture8 *)g_canvas_tex; IDirect3DTexture8_AddRef(g_canvas_tex); return D3D_OK;
    }
    return ORIG(GetTex_t, GetTexture, self, stage, out);
}

/* a state block may bring back a texture or viewport without going through the setters */
static HRESULT __stdcall hk_ApplyStateBlock(IDirect3DDevice8 *self, DWORD token) {
    PASS(ApplySB_t, ApplyStateBlock, self, token);
    HRESULT hr = ORIG(ApplySB_t, ApplyStateBlock, self, token);
    if (!g_active || FAILED(hr)) return hr;
    for (DWORD s = 0; s < NSTAGE; s++) {
        IDirect3DBaseTexture8 *t = NULL;
        if (FAILED(ORIG(GetTex_t, GetTexture, self, s, &t))) continue;
        if (t) IDirect3DBaseTexture8_Release(t);
        if (t == (IDirect3DBaseTexture8 *)g_shadow_tex && t) {          /* captured while substituted: still right, */
            g_subst[s] = 1; g_game_tex[s] = (IDirect3DBaseTexture8 *)g_canvas_tex;   /* and on our books again */
            continue;
        }
        g_game_tex[s] = t; g_subst[s] = 0;
        if (t && t == (IDirect3DBaseTexture8 *)g_canvas_tex && g_on && g_ready && g_shadow_tex) {
            ORIG(SetTex_t, SetTexture, self, s, (IDirect3DBaseTexture8 *)g_shadow_tex); g_subst[s] = 1; st_sbfix++;
        }
    }
    if (g_redir) {
        D3DVIEWPORT8 v;
        if (SUCCEEDED(ORIG(GetVP_t, GetViewport, self, &v)) && memcmp(&v, &g_set_vp, sizeof v)) {
            D3DVIEWPORT8 s = scale_vp(&v);
            if (SUCCEEDED(ORIG(SetVP_t, SetViewport, self, &s))) { g_game_vp = v; g_set_vp = s; st_sbfix++; }
        }
    }
    LOG("f%u ApplyStateBlock\n", g_frame);
    return hr;
}

static HRESULT __stdcall hk_CopyRects(IDirect3DDevice8 *self, IDirect3DSurface8 *src, const RECT *r, UINT n, IDirect3DSurface8 *dst, const POINT *p) {
    PASS(CopyRects_t, CopyRects, self, src, r, n, dst, p);
    if (g_active && g_canvas_surf && (src == g_canvas_surf || dst == g_canvas_surf)) {
        st_copyrects++;   /* not translated: the canvas surface itself is not drawn into while redirected */
        LOG("f%u CopyRects %s the canvas (not translated)\n", g_frame, src == g_canvas_surf ? "from" : "to");
    }
    return ORIG(CopyRects_t, CopyRects, self, src, r, n, dst, p);
}

/* user-memory draws */
static HRESULT __stdcall hk_DPUP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride) {
    PASS(DPUP_t, DrawPrimitiveUP, self, pt, count, data, stride);
    if (!g_active || !data) return ORIG(DPUP_t, DrawPrimitiveUP, self, pt, count, data, stride);
    UINT nv = nverts(pt, count);
    if (g_redir) {
        DWORD fvf = cur_fvf(self);
        LOG("f%u DPUP prim %d count %u stride %u fvf %#lx%s", g_frame, (int)pt, count, stride, (unsigned long)fvf, is_rhw(fvf) ? "" : " (transformed: viewport)");
        log_states(self);
        if (pt == D3DPT_POINTLIST || pt == D3DPT_LINELIST || pt == D3DPT_LINESTRIP) st_lines++;
        if (!is_rhw(fvf)) { st_xformed++; return ORIG(DPUP_t, DrawPrimitiveUP, self, pt, count, data, stride); }
        uint8_t *b = stride >= 16 && nv ? scratch(0, (size_t)nv * stride) : NULL;
        if (!b) { st_fails++; return ORIG(DPUP_t, DrawPrimitiveUP, self, pt, count, data, stride); }
        memcpy(b, data, (size_t)nv * stride);
        scale_verts(b, 0, nv, stride);
        log_v0(data, b, stride);
        st_scaled++;
        return ORIG(DPUP_t, DrawPrimitiveUP, self, pt, count, b, stride);
    }
    /* not on the canvas: is this the composite? */
    if (g_rt_bb && g_game_tex[0] && nv && nv <= 6 && stride >= 16 && pt != D3DPT_POINTLIST && pt != D3DPT_LINELIST && pt != D3DPT_LINESTRIP) {
        DWORD fvf = cur_fvf(self);
        if (is_rhw(fvf)) {
            detect(self, g_game_tex[0], data, nv, stride);   /* (this frame's last composite: see detect) */
            if (g_game_tex[0] == (IDirect3DBaseTexture8 *)g_canvas_tex) {
                st_composites++;
                LOG("f%u composite from the %s prim %d count %u", g_frame, g_subst[0] ? "shadow" : "canvas", (int)pt, count);
                log_states(self);
                log_v0(data, NULL, stride);
                if (g_subst[0] && g_fixhalf && covers_screen(data, nv, stride)) {
                    uint8_t *b = scratch(0, (size_t)nv * stride);
                    int whole = 1;
                    for (UINT i = 0; i < nv && b; i++) { const float *p = (const float *)((const uint8_t *)data + (size_t)i * stride); if (p[0] != (float)(int)p[0] || p[1] != (float)(int)p[1]) whole = 0; }   /* (whole: a truncating cast, not floorf, a call per vertex) */
                    if (b && whole) {
                        memcpy(b, data, (size_t)nv * stride);
                        for (UINT i = 0; i < nv; i++) { float *p = (float *)(b + (size_t)i * stride); p[0] -= 0.5f; p[1] -= 0.5f; }
                        return ORIG(DPUP_t, DrawPrimitiveUP, self, pt, count, b, stride);
                    }
                }
            }
        }
    }
    return ORIG(DPUP_t, DrawPrimitiveUP, self, pt, count, data, stride);
}

static HRESULT __stdcall hk_DIPUP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT minIdx, UINT numV, UINT count, const void *idx, D3DFORMAT ifmt, const void *data, UINT stride) {
    PASS(DIPUP_t, DrawIndexedPrimitiveUP, self, pt, minIdx, numV, count, idx, ifmt, data, stride);
    if (!g_active || !g_redir || !data) return ORIG(DIPUP_t, DrawIndexedPrimitiveUP, self, pt, minIdx, numV, count, idx, ifmt, data, stride);
    DWORD fvf = cur_fvf(self);
    LOG("f%u DIPUP prim %d count %u verts %u+%u stride %u fvf %#lx%s", g_frame, (int)pt, count, minIdx, numV, stride, (unsigned long)fvf, is_rhw(fvf) ? "" : " (transformed: viewport)");
    log_states(self);
    if (pt == D3DPT_POINTLIST || pt == D3DPT_LINELIST || pt == D3DPT_LINESTRIP) st_lines++;
    if (!is_rhw(fvf)) { st_xformed++; return ORIG(DIPUP_t, DrawIndexedPrimitiveUP, self, pt, minIdx, numV, count, idx, ifmt, data, stride); }
    uint8_t *b = stride >= 16 ? scratch(0, (size_t)(minIdx + numV) * stride) : NULL;
    if (!b) { st_fails++; return ORIG(DIPUP_t, DrawIndexedPrimitiveUP, self, pt, minIdx, numV, count, idx, ifmt, data, stride); }
    memcpy(b + (size_t)minIdx * stride, (const uint8_t *)data + (size_t)minIdx * stride, (size_t)numV * stride);
    scale_verts(b, minIdx, numV, stride);
    st_scaled++;
    return ORIG(DIPUP_t, DrawIndexedPrimitiveUP, self, pt, minIdx, numV, count, idx, ifmt, b, stride);
}

/* vertex-buffer draws on the canvas: read the vertices back, scale, draw them from user memory, restore the streams */
static HRESULT __stdcall hk_DP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT start, UINT count) {
    PASS(DP_t, DrawPrimitive, self, pt, start, count);
    if (!g_active || !g_redir) return ORIG(DP_t, DrawPrimitive, self, pt, start, count);
    DWORD fvf = cur_fvf(self);
    LOG("f%u DP prim %d start %u count %u fvf %#lx%s", g_frame, (int)pt, start, count, (unsigned long)fvf, is_rhw(fvf) ? "" : " (transformed: viewport)");
    log_states(self);
    if (pt == D3DPT_POINTLIST || pt == D3DPT_LINELIST || pt == D3DPT_LINESTRIP) st_lines++;
    if (!is_rhw(fvf)) { st_xformed++; return ORIG(DP_t, DrawPrimitive, self, pt, start, count); }
    IDirect3DVertexBuffer8 *vb = NULL; UINT stride = 0;
    IDirect3DDevice8_GetStreamSource(self, 0, &vb, &stride);
    UINT nv = nverts(pt, count);
    BYTE *p = NULL;
    uint8_t *b = vb && stride >= 16 && nv ? scratch(0, (size_t)nv * stride) : NULL;
    if (!b || FAILED(IDirect3DVertexBuffer8_Lock(vb, start * stride, nv * stride, &p, D3DLOCK_READONLY)) || !p) {
        st_vbfail++; LOG("   vertex buffer not readable: drawn unscaled\n");
        if (vb) IDirect3DVertexBuffer8_Release(vb);
        return ORIG(DP_t, DrawPrimitive, self, pt, start, count);
    }
    memcpy(b, p, (size_t)nv * stride);
    IDirect3DVertexBuffer8_Unlock(vb);
    log_v0(b, NULL, stride);
    scale_verts(b, 0, nv, stride);
    HRESULT hr = ORIG(DPUP_t, DrawPrimitiveUP, self, pt, count, b, stride);
    IDirect3DDevice8_SetStreamSource(self, 0, vb, stride);   /* DrawPrimitiveUP unset stream 0 */
    IDirect3DVertexBuffer8_Release(vb);
    st_vb++; st_scaled++;
    return hr;
}

static HRESULT __stdcall hk_DIP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT minIdx, UINT numV, UINT startIdx, UINT count) {
    PASS(DIP_t, DrawIndexedPrimitive, self, pt, minIdx, numV, startIdx, count);
    if (!g_active || !g_redir) return ORIG(DIP_t, DrawIndexedPrimitive, self, pt, minIdx, numV, startIdx, count);
    DWORD fvf = cur_fvf(self);
    LOG("f%u DIP prim %d count %u verts %u+%u start %u fvf %#lx%s", g_frame, (int)pt, count, minIdx, numV, startIdx, (unsigned long)fvf, is_rhw(fvf) ? "" : " (transformed: viewport)");
    log_states(self);
    if (pt == D3DPT_POINTLIST || pt == D3DPT_LINELIST || pt == D3DPT_LINESTRIP) st_lines++;
    if (!is_rhw(fvf)) { st_xformed++; return ORIG(DIP_t, DrawIndexedPrimitive, self, pt, minIdx, numV, startIdx, count); }
    IDirect3DVertexBuffer8 *vb = NULL; IDirect3DIndexBuffer8 *ib = NULL; UINT stride = 0, base = 0;
    IDirect3DDevice8_GetStreamSource(self, 0, &vb, &stride);
    IDirect3DDevice8_GetIndices(self, &ib, &base);
    UINT ni = nverts(pt, count);
    D3DINDEXBUFFER_DESC id = { 0 };
    if (ib) IDirect3DIndexBuffer8_GetDesc(ib, &id);
    UINT isz = id.Format == D3DFMT_INDEX32 ? 4 : 2;
    BYTE *pv = NULL, *pi = NULL;
    uint8_t *b = vb && ib && stride >= 16 && numV && ni ? scratch(0, (size_t)numV * stride) : NULL;
    uint8_t *ix = b ? scratch(1, (size_t)ni * isz) : NULL;
    int ok = ix && SUCCEEDED(IDirect3DVertexBuffer8_Lock(vb, (base + minIdx) * stride, numV * stride, &pv, D3DLOCK_READONLY)) && pv;
    if (ok) { memcpy(b, pv, (size_t)numV * stride); IDirect3DVertexBuffer8_Unlock(vb); }
    if (ok) {
        ok = SUCCEEDED(IDirect3DIndexBuffer8_Lock(ib, startIdx * isz, ni * isz, &pi, D3DLOCK_READONLY)) && pi;
        if (ok) {                                    /* indices made relative to our copy, which starts at minIdx */
            for (UINT i = 0; i < ni; i++) {
                if (isz == 4) ((uint32_t *)ix)[i] = ((const uint32_t *)pi)[i] - minIdx;
                else ((uint16_t *)ix)[i] = (uint16_t)(((const uint16_t *)pi)[i] - minIdx);
            }
            IDirect3DIndexBuffer8_Unlock(ib);
        }
    }
    HRESULT hr;
    if (!ok) {
        st_vbfail++; LOG("   buffers not readable: drawn unscaled\n");
        hr = ORIG(DIP_t, DrawIndexedPrimitive, self, pt, minIdx, numV, startIdx, count);
    } else {
        scale_verts(b, 0, numV, stride);
        hr = ORIG(DIPUP_t, DrawIndexedPrimitiveUP, self, pt, 0, numV, count, ix, isz == 4 ? D3DFMT_INDEX32 : D3DFMT_INDEX16, b, stride);
        IDirect3DDevice8_SetStreamSource(self, 0, vb, stride);   /* DrawIndexedPrimitiveUP unset both */
        IDirect3DDevice8_SetIndices(self, ib, base);
        st_vb++; st_scaled++;
    }
    if (vb) IDirect3DVertexBuffer8_Release(vb);
    if (ib) IDirect3DIndexBuffer8_Release(ib);
    return hr;
}

/* unbind our surfaces from the device (back to what the game set), so they can be released */
static void unbind_ours(IDirect3DDevice8 *self, int to_canvas) {
    for (DWORD s = 0; s < NSTAGE; s++) if (g_subst[s]) {
        ORIG(SetTex_t, SetTexture, self, s, to_canvas ? (IDirect3DBaseTexture8 *)g_canvas_tex : NULL);
        g_subst[s] = 0;
    }
    if (g_redir) {
        if (to_canvas && g_canvas_surf) {
            ORIG(SetRT_t, SetRenderTarget, self, g_canvas_surf, g_game_z);
            ORIG(SetVP_t, SetViewport, self, &g_game_vp);
        } else {
            IDirect3DSurface8 *bb = NULL;
            if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(self, 0, D3DBACKBUFFER_TYPE_MONO, &bb)) && bb) {
                ORIG(SetRT_t, SetRenderTarget, self, bb, NULL);
                IDirect3DSurface8_Release(bb);
            }
        }
        g_redir = 0; hold_z(NULL);
    }
}

static void read_bb(IDirect3DDevice8 *d) {
    IDirect3DSurface8 *s = NULL; D3DSURFACE_DESC sd;
    if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(d, 0, D3DBACKBUFFER_TYPE_MONO, &s)) && s) {
        if (SUCCEEDED(IDirect3DSurface8_GetDesc(s, &sd))) { g_bb_w = sd.Width; g_bb_h = sd.Height; }
        IDirect3DSurface8_Release(s);
    }
}

void xh_before_reset(void);              /* xh.c: drop what it holds; the device's state is about to be cleared */
void xh_after_reset(UINT bb_w);          /* xh.c: the new back buffer width */
static HRESULT __stdcall hk_Reset(IDirect3DDevice8 *self, D3DPRESENT_PARAMETERS *pp) {
    cr_note(CR_RESET, NULL, 0, 0);
    PASS(Reset_t, Reset, self, pp);
    if (!g_active) return ORIG(Reset_t, Reset, self, pp);
    xh_before_reset();
    uiscale_flush();                    /* (a canvas a UI scale change left: D3D8 refuses Reset while one is there) */
    unbind_ours(self, 0);
    drop_shadow();
    forget_canvas(); g_cw = g_ch = 0;   /* before Reset: it is the game's to release */
    memset(g_game_tex, 0, sizeof g_game_tex);
    memset(neg, 0, sizeof neg); comps_clear();
    hold_z(NULL); g_rt_bb = 1;
    st_resets++;
    static void *snap[sizeof(IDirect3DDevice8Vtbl) / sizeof(void *)];
    memcpy(snap, g_vtbl, sizeof snap);
    HRESULT hr = ORIG(Reset_t, Reset, self, pp);
    int rewritten = 0;   /* Windows' own d3d8 rewrites the device's vtable on Reset: put every hook back as it was */
    for (unsigned i = 0; i < sizeof snap / sizeof snap[0]; i++) if (g_vtbl[i] != snap[i]) { put(i, snap[i]); rewritten++; }
    if (rewritten) LOG("f%u Reset rewrote %d vtable slots: restored\n", g_frame, rewritten);
    if (SUCCEEDED(hr)) { read_bb(self); xh_after_reset(g_bb_w); }
    LOG("f%u Reset %#lx, back buffer %ux%u\n", g_frame, (unsigned long)hr, g_bb_w, g_bb_h);
    return hr;
}

/* Windows' own d3d8 records a state block by putting recorders in some setter slots (SetMaterial, SetRenderState,
 * ApplyStateBlock, SetTexture, SetTextureStageState) and, at the end, its own setters back over whatever was there:
 * our hooks and xihdui's would be gone. Every slot as it was before the recording is put back after it (during it, the
 * recorders take the calls: nothing reaches the device then, so there is nothing for the hooks to do). */
typedef HRESULT(__stdcall *BeginSB_t)(IDirect3DDevice8 *);
typedef HRESULT(__stdcall *EndSB_t)(IDirect3DDevice8 *, DWORD *);
static void *g_sb_snap[sizeof(IDirect3DDevice8Vtbl) / sizeof(void *)];
static int g_sb_snapped;
static HRESULT __stdcall hk_BeginStateBlock(IDirect3DDevice8 *self) {
    cr_note(CR_BEGINSB, NULL, 0, 0);
    PASS(BeginSB_t, BeginStateBlock, self);
    if (g_active) { memcpy(g_sb_snap, g_vtbl, sizeof g_sb_snap); g_sb_snapped = 1; }
    HRESULT hr = ORIG(BeginSB_t, BeginStateBlock, self);
    if (SUCCEEDED(hr)) g_sb_rec = 1;
    return hr;
}
static HRESULT __stdcall hk_EndStateBlock(IDirect3DDevice8 *self, DWORD *tok) {
    cr_note(CR_ENDSB, NULL, 0, 0);
    PASS(EndSB_t, EndStateBlock, self, tok);
    g_sb_rec = 0;
    HRESULT hr = ORIG(EndSB_t, EndStateBlock, self, tok);
    if (g_active && g_sb_snapped) {
        int rewritten = 0;
        for (unsigned i = 0; i < sizeof g_sb_snap / sizeof g_sb_snap[0]; i++) if (g_vtbl[i] != g_sb_snap[i]) { put(i, g_sb_snap[i]); rewritten++; }
        if (rewritten) LOG("f%u EndStateBlock rewrote %d vtable slots: restored\n", g_frame, rewritten);
    }
    g_sb_snapped = 0;
    return hr;
}

/* a capture of the device's state: the game's own textures where the shadow stands in, for the capture only */
typedef HRESULT(__stdcall *CaptureSB_t)(IDirect3DDevice8 *, DWORD);
typedef HRESULT(__stdcall *CreateSB_t)(IDirect3DDevice8 *, D3DSTATEBLOCKTYPE, DWORD *);
static int unswap_all(IDirect3DDevice8 *self) {
    int n = 0;
    for (DWORD s = 0; s < NSTAGE; s++) if (g_subst[s]) { ORIG(SetTex_t, SetTexture, self, s, g_game_tex[s]); n |= 1 << s; }
    return n;
}
static void reswap(IDirect3DDevice8 *self, int n) {
    for (DWORD s = 0; s < NSTAGE; s++) if (n & 1 << s) ORIG(SetTex_t, SetTexture, self, s, (IDirect3DBaseTexture8 *)g_shadow_tex);
}
static HRESULT __stdcall hk_CaptureStateBlock(IDirect3DDevice8 *self, DWORD tok) {
    PASS(CaptureSB_t, CaptureStateBlock, self, tok);
    int n = g_active ? unswap_all(self) : 0;
    HRESULT hr = ORIG(CaptureSB_t, CaptureStateBlock, self, tok);
    reswap(self, n);
    return hr;
}
static HRESULT __stdcall hk_CreateStateBlock(IDirect3DDevice8 *self, D3DSTATEBLOCKTYPE type, DWORD *tok) {
    PASS(CreateSB_t, CreateStateBlock, self, type, tok);
    int n = g_active ? unswap_all(self) : 0;
    HRESULT hr = ORIG(CreateSB_t, CreateStateBlock, self, type, tok);
    reswap(self, n);
    return hr;
}

static HRESULT __stdcall hk_Present(IDirect3DDevice8 *self, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) {
    PASS(Present_t, Present, self, a, b, w, r);
    if (g_active) {
        g_frame++;
        if (g_on_req != g_on) {
            if (!g_on_req) { unbind_ours(self, 1); g_ready = 0; }
            g_on = g_on_req;
        }
        canvas_tidy();                           /* (first: a canvas the game freed is no canvas, and what was drawn with it no history) */
        detect_frame(self);
        uiscale_frame();                         /* (the menus' size changed, if asked: after this frame's canvas is done with) */
        if (g_log && --g_log_frames <= 0) { fclose(g_log); g_log = NULL; }
        else LOG("---- f%u Present\n", g_frame);
    }
    /* (passed on with the game's textures where the shadow stands in, the shadow bound again after: a save of the
     * device's state below our hooks never holds it; see xh/present.c's hk_Present) */
    int n = g_active ? unswap_all(self) : 0;
    HRESULT hr = ORIG(Present_t, Present, self, a, b, w, r);
    if (n && g_active && g_shadow_tex) reswap(self, n);
    return hr;
}

/* ---------------------------------------------------------------------------------------------------------------- */
static void put(int i, void *fn) {
    DWORD old;
    VirtualProtect(&g_vtbl[i], sizeof(void *), PAGE_EXECUTE_READWRITE, &old);
    g_vtbl[i] = fn;
    VirtualProtect(&g_vtbl[i], sizeof(void *), old, &old);
}

static void set_hooks(void) {
    memset(g_hook, 0, sizeof g_hook);
#define H(m, f) g_hook[SLOT(m)] = (void *)f
    H(Reset, hk_Reset); H(Present, hk_Present); H(CopyRects, hk_CopyRects); H(SetRenderTarget, hk_SetRenderTarget);
    H(GetRenderTarget, hk_GetRenderTarget); H(GetDepthStencilSurface, hk_GetDepthStencilSurface); H(Clear, hk_Clear);
    H(SetViewport, hk_SetViewport); H(GetViewport, hk_GetViewport); H(ApplyStateBlock, hk_ApplyStateBlock);
    H(GetTexture, hk_GetTexture); H(SetTexture, hk_SetTexture); H(DrawPrimitive, hk_DP); H(DrawIndexedPrimitive, hk_DIP);
    H(DrawPrimitiveUP, hk_DPUP); H(DrawIndexedPrimitiveUP, hk_DIPUP);
    H(BeginStateBlock, hk_BeginStateBlock); H(EndStateBlock, hk_EndStateBlock);
    H(CaptureStateBlock, hk_CaptureStateBlock); H(CreateStateBlock, hk_CreateStateBlock);
#undef H
}

/* dev: the game's IDirect3DDevice8. Returns 0, -1 if already installed, -2 if dev is NULL, -3 if installed and
 * cut out of other hooks' chains too many times. */
/* the chain protocol (xh.c's xi_chain_next and xi_chain_relink) for the canvas's hooks: what one calls next, or
 * call another instead. Only a slot with one instance of ours in a chain (the usual) can answer: with more, which
 * instance a pointer stands for cannot be told. */
int xh_splice_out(void **vtbl, int slot, void *mine, void *my_next);
void xh_chain_place(void **vtbl, int slot, void *mine, void **my_next);
int xh_chain_has(void **vtbl, int slot, void *mine);
int canvas_chain(void *fn, void **next, void *relink) {
    for (int i = 0; i < NSLOT; i++) {
        if (!g_hook[i] || g_hook[i] != fn || g_top[i] != 1) continue;
        if (next) *next = g_stack[i][0];
        if (relink) g_stack[i][0] = relink;
        return 1;
    }
    return 0;
}
/* slots this copy was left in below another hook: out of them where it can be asked to; how many are still in.
 * held(slot): xh.c's own hook for that slot is still in its chain (above this one): the canvas's stays under it, so a
 * later install of this copy finds both in their order (taken out and placed again, the canvas's would go on top) */
int canvas_resplice(int (*held)(int slot)) {
    if (g_active || !g_vtbl) return 0;
    int left = 0;
    for (int i = 0; i < NSLOT; i++) {
        if (!g_hook[i] || !g_top[i]) continue;
        if (held && held(i)) { left++; continue; }
        if (g_top[i] == 1 && g_vtbl[i] != g_hook[i] && xh_splice_out(g_vtbl, i, g_hook[i], g_stack[i][0])) { g_last[i] = g_stack[i][0]; g_top[i] = 0; }
        else left++;
    }
    return left;
}

EXPORT int xh_canvas_install(void *dev) {
    if (g_active) return -1;
    if (!dev) return -2;
    HMODULE self;   /* stay loaded for the life of the game: a vtable or another hook may still point here */
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN, (LPCSTR)xh_canvas_install, &self);
    g_dev = dev;
    void **vt = *(void ***)g_dev;
    if (g_vtbl && vt != g_vtbl) memset(g_top, 0, sizeof g_top);   /* another vtable: start over */
    g_vtbl = vt;
    D3DCAPS8 caps;
    if (SUCCEEDED(IDirect3DDevice8_GetDeviceCaps(g_dev, &caps))) { g_max_tw = caps.MaxTextureWidth; g_max_th = caps.MaxTextureHeight; }
    if (g_max_tw > 8192) g_max_tw = 8192;
    if (g_max_th > 8192) g_max_th = 8192;
    read_bb(g_dev);
    IDirect3DSurface8 *s = NULL; D3DSURFACE_DESC sd;
    g_rt_bb = 1;
    if (SUCCEEDED(IDirect3DDevice8_GetRenderTarget(g_dev, &s)) && s) {
        if (SUCCEEDED(IDirect3DSurface8_GetDesc(s, &sd))) g_rt_bb = sd.Width == g_bb_w && sd.Height == g_bb_h;
        IDirect3DSurface8_Release(s);
    }
    for (DWORD st = 0; st < NSTAGE; st++) {
        IDirect3DBaseTexture8 *t = NULL;
        IDirect3DDevice8_GetTexture(g_dev, st, &t);
        if (t) IDirect3DBaseTexture8_Release(t);
        g_game_tex[st] = t; g_subst[st] = 0;
    }
    forget_canvas(); hold_z(NULL); g_cw = g_ch = 0; g_redir = 0; g_ready = 0;
    memset(neg, 0, sizeof neg); comps_clear();   /* (what an earlier install of this copy saw: looked at afresh) */
    g_on = g_on_req;
    set_hooks();
    for (int i = 0; i < NSLOT; i++)
        if (g_hook[i] && g_vtbl[i] != g_hook[i] && g_top[i] >= MAXI) return -3;   /* installed and cut out too often */
    for (int i = 0; i < NSLOT; i++) {
        if (!g_hook[i] || g_vtbl[i] == g_hook[i]) continue;   /* our pass-through is on top already: it becomes active */
        /* (still in the chain below another hook, left there by an unload: it becomes active where it is. Placed again
         * under a hook that is to be first, it was told to call itself. Asleep, it is in every chain it was left in,
         * found or not: a hook that cannot be asked hides the rest of a chain) */
        if (g_top[i] && (g_asleep || xh_chain_has(g_vtbl, i, g_hook[i]))) continue;
        g_top[i]++;
        xh_chain_place(g_vtbl, i, g_hook[i], &g_stack[i][g_top[i] - 1]);   /* (under a hook that is to be first: xh.c) */
    }
    g_active = 1; g_asleep = 0;
    return 0;
}

/* Returns 0 if every slot was given back, 1 if an instance of ours may remain in another hook's chain (it passes
 * calls through; the DLL stays loaded), -1 if not installed. */
static int canvas_let_go(int unhook);
EXPORT int xh_canvas_uninstall(void) { return canvas_let_go(1); }
/* the canvas of a copy left in its chains (xihdui unloaded under another hook), once a newer copy is installed: every
 * hook passes straight through where it is and what it held is let go of (it went on finding and holding the menus'
 * canvas, its shadow and a UI scale beside the new copy's, which may even have taken the new copy's shadow for the
 * game's canvas). Its hooks keep their places: an install of this copy again makes them work where they are. */
int canvas_sleep(void) { return canvas_let_go(0); }
static int canvas_let_go(int unhook) {
    if (!g_active) return -1;
    unbind_ours(g_dev, 1);
    uiscale_flush();
    g_active = 0; g_asleep = !unhook;
    int stale = 0;
    for (int i = 0; i < NSLOT && unhook; i++) {
        if (!g_hook[i] || !g_top[i]) continue;
        if (g_vtbl[i] == g_hook[i]) { g_last[i] = g_stack[i][g_top[i] - 1]; put(i, g_stack[i][--g_top[i]]); }
        else if (g_top[i] == 1 && xh_splice_out(g_vtbl, i, g_hook[i], g_stack[i][0])) { g_last[i] = g_stack[i][0]; g_top[i] = 0; }   /* (out of the chain below another hook) */
        if (g_top[i]) stale = 1;   /* an instance may still sit in another hook's chain, as a pass-through */
    }
    drop_shadow();
    comps_clear();
    forget_canvas(); hold_z(NULL);
    if (g_log) { fclose(g_log); g_log = NULL; }
    g_dev = NULL;
    return stale;
}

/* on: redirect the canvas (1) or not (0); takes effect at the next Present */
EXPORT void xh_canvas_enable(int on) { g_on_req = on ? 1 : 0; if (!g_active) g_on = g_on_req; }

/* mode: 0 int (K = back buffer / canvas rounded up, at least 2, up to 4 below 4096 wide), 1 exact (shadow = back buffer size), 2 fixed K = k;
 * fixhalf: 1 = move the composite quad by half a pixel when drawing from the shadow. -1 = unchanged. A new size
 * applies the next time the game sets the canvas as render target. */
EXPORT void xh_canvas_config(int mode, int k, int fixhalf) {
    if (mode >= 0 && mode <= 2) g_mode = mode;
    if (k >= 1 && k <= 8) g_fixk = k;
    if (fixhalf >= 0) g_fixhalf = fixhalf;
}

/* log the canvas draws, its render-target changes and the composite for the next `frames` frames */
EXPORT int xh_canvas_log(const char *path, int frames) {
    if (g_log) fclose(g_log);
    g_log = fopen(path, "w");
    g_log_frames = frames;
    if (g_log) fprintf(g_log, "xihdui canvas log: back buffer %ux%u, canvas %ux%u (%s), shadow %ux%u, k %.4f x %.4f, mode %d, on %d\n",
                       g_bb_w, g_bb_h, g_cw, g_ch, g_canvas_tex ? "found" : "not found yet", g_sw, g_sh, g_kx, g_ky, g_mode, g_on);
    return g_log ? 0 : -1;
}

/* out[24]: out[0..19] active, on, canvas found, canvas w, h, shadow w, h, kx, ky, frames, redirects, scaled draws,
 * transformed draws (viewport-scaled), line/point draws, vertex-buffer draws converted, vertex buffers unreadable,
 * clears, viewports, composites, copyrects on the canvas; out[20..23]: resets, state-block fixes, failures, redirecting now */
EXPORT void xh_canvas_stats(double *o) {
    o[0] = g_active; o[1] = g_on; o[2] = g_canvas_tex != NULL; o[3] = g_cw; o[4] = g_ch; o[5] = g_sw; o[6] = g_sh;
    o[7] = g_kx; o[8] = g_ky; o[9] = g_frame; o[10] = st_redirects; o[11] = st_scaled; o[12] = st_xformed; o[13] = st_lines;
    o[14] = st_vb; o[15] = st_vbfail; o[16] = st_clears; o[17] = st_vps; o[18] = st_composites; o[19] = st_copyrects;
    o[20] = st_resets; o[21] = st_sbfix; o[22] = st_fails; o[23] = g_redir;
}

/* for xh.c: the canvas is being drawn into the shadow right now (so the UI is drawn at kx times its size) */
int xh_canvas_redirecting(void) { return g_active && g_redir; }
float xh_canvas_k(void) { return g_kx; }
/* a pixel of the game's canvas on the screen (the canvas k times it, reduced to the screen); 0: not known yet */
float xh_canvas_screen(void) { return g_cw ? (float)g_bb_w / g_cw : 0; }
/* how much wider than tall a canvas pixel is on the screen (1: square; the canvas fills the screen, whatever its shape) */
float xh_canvas_stretch(void) { return g_cw && g_ch && g_bb_w && g_bb_h ? ((float)g_bb_w / g_cw) / ((float)g_bb_h / g_ch) : 1; }
float xh_screen_aspect(void) { return g_bb_w && g_bb_h ? (float)g_bb_w / g_bb_h : 16 / 9.0f; }
/* the game's menu canvas size (0 before it is found) */
void xh_canvas_size(UINT *w, UINT *h) { *w = g_cw; *h = g_ch; }
