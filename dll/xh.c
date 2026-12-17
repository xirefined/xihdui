/* xihdui - HD nameplates for FFXI without touching game files.
 *
 * The game draws nameplates and damage numbers from one 256x256 font sheet ("font    font" in ROM/119/51.DAT).
 * At the Direct3D level texture coordinates are 0..1, so a 4x copy of the sheet with the same layout lines up
 * exactly. This DLL patches the game device's vtable: when the game binds that sheet while drawing to a full-size
 * render target (the 3D scene: nameplates, damage numbers), it binds the HD copy instead, with mipmaps, so far
 * names stay smooth. Menus are drawn on the small menu canvas (e.g. 1010x568, then stretched) and keep the
 * original sheet: shrinking a 4x sheet there would only alias.
 * Names that clip into a wall they stand against are kept readable by moving them a little toward the camera in
 * depth (a world distance, through the game's projection), so a building or a character clearly in front still
 * hides them; or, if wanted, by no depth test at all for those draws.
 * Relayout: the game draws each glyph of a name as its own screen-space quad, exactly its cell on the sheet, side
 * by side. Those quads are collected per name, and the name is drawn again from our own atlas: Helvetica's advance
 * widths, its kerning and a tracking value, centred where the game put the name, all outlines first and then all
 * fills (so an outline never covers a neighbour and nothing is clipped at a cell edge). Any state change, other
 * draw, render target change or Present draws the collected name first, so it is drawn with the game's states.
 * A frame log records every draw that uses the sheet (render target, vertex format, states, first vertices).
 * The menu canvas (menus, chat, party list) is drawn at 4x by canvas.c, installed before these hooks; while it is,
 * the HD sheet and the relayout apply there too, with their own style (left-aligned, Square Enix spacing by default).
 *
 * Loaded by the xihdui addon through LuaJIT FFI. All state lives on the game's render thread.
 */
#define COBJMACROS
#include <windows.h>
#include <d3d8.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include "hdmath.h"
#include "layout.h"
#include "crashrec.h"
#include <stddef.h>
#include <ctype.h>
#include <stdarg.h>
#include <tlhelp32.h>
#include "xi_find.h"         /* the suite's code finder (shared: tools/suite.py) */
#include "render_call.h"     /* calls made on the render thread: Windower's (shared: tools/suite.py) */

#define EXPORT __declspec(dllexport)

/* IDirect3DDevice8 vtable slots (IUnknown first) */
enum { V_PRESENT = 15, V_SETRT = 31, V_ENDSCENE = 35, V_CLEAR = 36, V_SETXFORM = 37, V_SETVP = 40, V_SETRS = 50,
       V_APPLYSB = 54, V_CAPTURESB = 55, V_CREATESB = 57, V_GETTEX = 60, V_SETTEX = 61, V_SETTSS = 63, V_DP = 70, V_DIP = 71, V_DPUP = 72, V_DIPUP = 73,
       V_SETVS = 76, V_SETPS = 88, V_COUNT = 89 };
#define SLOTOF(m) (offsetof(IDirect3DDevice8Vtbl, m) / sizeof(void *))
_Static_assert(SLOTOF(Present) == V_PRESENT && SLOTOF(SetRenderTarget) == V_SETRT && SLOTOF(EndScene) == V_ENDSCENE &&
               SLOTOF(Clear) == V_CLEAR && SLOTOF(SetTransform) == V_SETXFORM && SLOTOF(SetViewport) == V_SETVP &&
               SLOTOF(SetRenderState) == V_SETRS && SLOTOF(ApplyStateBlock) == V_APPLYSB && SLOTOF(GetTexture) == V_GETTEX &&
               SLOTOF(SetTexture) == V_SETTEX && SLOTOF(SetTextureStageState) == V_SETTSS && SLOTOF(DrawPrimitive) == V_DP &&
               SLOTOF(DrawIndexedPrimitive) == V_DIP && SLOTOF(DrawPrimitiveUP) == V_DPUP &&
               SLOTOF(DrawIndexedPrimitiveUP) == V_DIPUP && SLOTOF(SetVertexShader) == V_SETVS &&
               SLOTOF(SetPixelShader) == V_SETPS && SLOTOF(CaptureStateBlock) == V_CAPTURESB && SLOTOF(CreateStateBlock) == V_CREATESB, "IDirect3DDevice8 vtable slots");

typedef HRESULT(__stdcall *Present_t)(IDirect3DDevice8 *, const RECT *, const RECT *, HWND, const RGNDATA *);
typedef HRESULT(__stdcall *SetRT_t)(IDirect3DDevice8 *, IDirect3DSurface8 *, IDirect3DSurface8 *);
typedef HRESULT(__stdcall *SetTex_t)(IDirect3DDevice8 *, DWORD, IDirect3DBaseTexture8 *);
typedef HRESULT(__stdcall *DP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, UINT);
typedef HRESULT(__stdcall *DIP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, UINT, UINT, UINT);
typedef HRESULT(__stdcall *DPUP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, const void *, UINT);
typedef HRESULT(__stdcall *DIPUP_t)(IDirect3DDevice8 *, D3DPRIMITIVETYPE, UINT, UINT, UINT, const void *, D3DFORMAT, const void *, UINT);
typedef HRESULT(__stdcall *Scene_t)(IDirect3DDevice8 *);
typedef HRESULT(__stdcall *Clear_t)(IDirect3DDevice8 *, DWORD, const D3DRECT *, DWORD, D3DCOLOR, float, DWORD);
typedef HRESULT(__stdcall *SetXform_t)(IDirect3DDevice8 *, D3DTRANSFORMSTATETYPE, const D3DMATRIX *);
typedef HRESULT(__stdcall *SetVP_t)(IDirect3DDevice8 *, const D3DVIEWPORT8 *);
typedef HRESULT(__stdcall *SetRS_t)(IDirect3DDevice8 *, D3DRENDERSTATETYPE, DWORD);
typedef HRESULT(__stdcall *SetTSS_t)(IDirect3DDevice8 *, DWORD, D3DTEXTURESTAGESTATETYPE, DWORD);
typedef HRESULT(__stdcall *SetVS_t)(IDirect3DDevice8 *, DWORD);
typedef HRESULT(__stdcall *ApplySB_t)(IDirect3DDevice8 *, DWORD);
typedef HRESULT(__stdcall *GetTex_t)(IDirect3DDevice8 *, DWORD, IDirect3DBaseTexture8 **);

static IDirect3DDevice8 *g_dev;
static void **g_vtbl;
static void *g_orig[V_COUNT];
/* each slot's next in its chain when this copy gave the slot back (g_orig is then NULL: not hooked): a caller that
 * still holds our hook (Windower runs an addon's reload from inside the game's own calls, with our hook on its way
 * out; another hook may have kept it) passes through to it instead of calling 0 */
static void *g_left[V_COUNT];
#define ORIG(T, i) ((T)(g_orig[i] ? g_orig[i] : g_left[i]))

static IDirect3DTexture8 *g_hd;            /* our HD sheet */
static uint8_t g_ref[0x10000];             /* the original sheet's DXT3 blocks, to recognise the game's texture */
static IDirect3DBaseTexture8 *g_font;      /* the game's sheet, once recognised (we hold a reference: while the HD
                                              * sheet is bound in its place, nothing else keeps it alive for the game) */
static IDirect3DBaseTexture8 *g_font2;     /* another texture that is the sheet too, held the same way: ximap makes its own
                                              * copy, and with one remembered, each was read in full again every frame */
static IDirect3DBaseTexture8 *g_tex0;      /* what the game bound on stage 0 (held: set_tex0) */
static IDirect3DTexture8 *g_atlas;          /* our glyph atlas (below) */
static void defer_draw(IDirect3DDevice8 *d); static int defer_leaving(IDirect3DDevice8 *d, IDirect3DSurface8 *rt);   /* the scene's damage numbers, drawn after its names */
static int g_swapped;                      /* stage 0 holds g_hd in place of g_font */
static int g_rt_full = 1;                  /* the target is full size: the 3D scene, or the menu canvas drawn at 4x */
static int g_canvas_pass;                  /* the target is the menu canvas, drawn at 4x (canvas.c) */
static int g_canvas_on = 1;                /* draw the menu canvas at 4x */
int xh_canvas_install(void *dev);
int xh_canvas_uninstall(void);
void xh_canvas_enable(int on);
int xh_canvas_redirecting(void);
float xh_canvas_k(void);
float xh_canvas_screen(void);
void xh_canvas_size(UINT *w, UINT *h);
float xh_canvas_stretch(void);
float xh_screen_aspect(void);
static canvas_t canvas(void) { UINT w = 0, h = 0; xh_canvas_size(&w, &h); canvas_t c = { (float)w, (float)h }; return c; }   /* (places on it: layout.h) */
static float g_net_size = 1.0f;              /* the network panel's numbers: size, and 0 to hide them */
static int g_net_show = 1, g_net_arrows = 1;     /* the numbers shown; the green arrows shown */
static int g_net_fade;                           /* the numbers and arrows only with the window: fading as it fades */
/* "Replace with distance": the window titled "Distance", xirange's distance in place of its numbers and arrows, while
 * xirange shares one (g_xr_text: its text, "" for none; read at each Present, see trow_frame) */
static int g_net_dist; static char g_xr_text[24]; static DWORD g_xr_c;
static int g_xr_live;                            /* xirange running, "Controlled by xihdui" (a target or not) */
static int g_net_dist_run;                       /* drawing the distance in it now */
static unsigned g_net_dist_frame = ~0u;          /* the frame it was drawn in */
static float g_netnum[4]; static unsigned g_netnum_frame = ~0u;   /* where the game drew the numbers (left, top, right,
                                                                   * bottom), the frame: the window not drawn, the
                                                                   * distance goes there */
static float g_netnum_prev[4]; static unsigned g_netnum_prev_frame = ~0u;   /* the whole of last frame's (all three
                                                                             * runs: this frame's is whole only after
                                                                             * the last) */
static int g_run_centre_dot;                     /* the run being drawn is a distance: its period centred */
static int g_net_window = 1;                     /* 0: hidden */
static int net_dist(void) { return g_net_dist && g_net_window && g_xr_live; }   /* (no target: titled Distance, empty; the window
                                                                                 * hidden: the Target window's row) */
static int net_shown(void) { return g_net_show && !net_dist(); }   /* the game's numbers and arrows */

/* The rest, by feature: pieces of this one file, in this order (each uses what is above it, and shares its statics), not
 * compiled on their own. */
#include "xh/tune.c"        /* look constants changed without a build (tune.txt, /xh tune) */
#include "xh/net.c"         /* the network window and panel */
#include "xh/textures.c"    /* the game's textures recognised, and the HD ones in their place; the time xihdui takes */
#include "xh/capture.c"     /* captures: every call the game makes written down, for replay_cap.exe */
#include "xh/states.c"      /* the textures bound, the state blocks, the state around a draw, the frame log */
#include "xh/help.c"        /* the Help line, and the window widened */
#include "xh/glyphs.c"      /* which letter a quad is; kerning; the buttons and tabs text is placed by */
#include "xh/batch.c"       /* quads drawn together, and the damage numbers drawn last; the states held back while a run is collected */
#include "xh/runs.c"        /* a run of letters laid out: names in the scene, text on the menus */
#include "xh/macro.c"       /* full macro names */
#include "xh/target.c"      /* window titles as other words; the Target window's distance */
#include "xh/flush.c"       /* a collected run drawn */
#include "xh/title.c"       /* the title and character screens: pictures, the Change View hint, the bottom line */
#include "xh/rows.c"        /* the big font's lines, the Target window's row, the stars, the selection boxes */
#include "xh/draw.c"        /* the game's draws, as they come (hk_DPUP and the other device hooks) */
#include "xh/gamecode.c"    /* the Window Effect, and finding the game's code */
#include "xh/present.c"     /* the shared state other addons read; Present */
#include "xi_chain.c"        /* the suite's hook chain (shared: tools/suite.py) */
#include "xh/chain.c"       /* the hook chain: first, last, spliced out */
#include "xh/install.c"     /* loading the files, installing, other copies of the DLL */
#include "xh/settings.c"    /* what the addon calls */
#include "xh/host.c"        /* the Windows calls the addon makes (Windower's Lua has no ffi) */

BOOL WINAPI DllMain(HINSTANCE h, DWORD r, LPVOID p) { (void)h; (void)r; (void)p; return TRUE; }
