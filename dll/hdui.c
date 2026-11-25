/* hdui - HD nameplates for FFXI without touching game files.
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
 * Loaded by the hdui addon through LuaJIT FFI. All state lives on the game's render thread.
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
#define ORIG(T, i) ((T)g_orig[i])

static IDirect3DTexture8 *g_hd;            /* our HD sheet */
static uint8_t g_ref[0x10000];             /* the original sheet's DXT3 blocks, to recognise the game's texture */
static IDirect3DBaseTexture8 *g_font;      /* the game's sheet, once recognised (we hold a reference: while the HD
                                              * sheet is bound in its place, nothing else keeps it alive for the game) */
static IDirect3DBaseTexture8 *g_tex0;      /* what the game bound on stage 0 (held: set_tex0) */
static IDirect3DTexture8 *g_atlas;          /* our glyph atlas (below) */
static void defer_draw(IDirect3DDevice8 *d);   /* the scene's damage numbers, drawn after its names */
static int g_swapped;                      /* stage 0 holds g_hd in place of g_font */
static int g_rt_full = 1;                  /* the target is full size: the 3D scene, or the menu canvas drawn at 4x */
static int g_canvas_pass;                  /* the target is the menu canvas, drawn at 4x (canvas.c) */
static int g_canvas_on = 1;                /* draw the menu canvas at 4x */
int hdui_canvas_install(void *dev);
int hdui_canvas_uninstall(void);
void hdui_canvas_enable(int on);
int hdui_canvas_redirecting(void);
float hdui_canvas_k(void);
void hdui_canvas_size(UINT *w, UINT *h);
float hdui_canvas_stretch(void);
float hdui_screen_aspect(void);
static canvas_t canvas(void) { UINT w = 0, h = 0; hdui_canvas_size(&w, &h); canvas_t c = { (float)w, (float)h }; return c; }   /* (places on it: layout.h) */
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
/* The network panel (top right of the menu canvas): its numbers (S, R, the %) and the green arrows beside them are
 * scaled about the middle of the two together, and put in the middle of the window below its title line, so they
 * shrink together and stay centred; hidden, both go. All from this frame's window (the game draws its background
 * before what is in it), so nothing jumps while the window fades in or out: the middle of the contents is last
 * frame's while the window has not moved, else the window's own. The numbers are the text in the window below its
 * title; the arrows the small pieces there (the frame's pieces are at its edges, or larger). */
static float g_net_l = 1e9f, g_net_r, g_net_t = 1e9f, g_net_b, g_net_ax, g_net_ay;
static float g_nbox[4], g_nbox_cur[4];          /* the network window's box (its background): last frame and this one */
static DWORD g_nbox_a;                           /* its background's alpha this frame (0: not drawn) */
static float g_seen_box[4], g_abox[4];          /* the box the contents were seen in: this frame, and with the anchor */
static float g_net_prev[4];                     /* where the contents were last frame (the game's places), or 0s */
static int net_area(const void *v) {
    const float *q = v;                          /* x0, y0 of the first vertex; x1 and y1 of the last */
    return at_network(canvas(), q[0], q[1]);
}
static const float *nbox(void) { return g_nbox_cur[2] > g_nbox_cur[0] ? g_nbox_cur : g_nbox[2] > g_nbox[0] ? g_nbox : g_abox[2] > g_abox[0] ? g_abox : NULL; }
static void net_seen(float l, float r, float t, float b) { const float *x = nbox(); if (x) memcpy(g_seen_box, x, sizeof g_seen_box); if (l < g_net_l) g_net_l = l; if (r > g_net_r) g_net_r = r; if (t < g_net_t) g_net_t = t; if (b > g_net_b) g_net_b = b; }
/* (ax, ay): the point the contents are scaled about; (wx, wy): where it goes */
static int net_place(float *ax, float *ay, float *wx, float *wy) {
    const float *b = nbox();
    if (!b) return 0;
    /* below the title line (5.5: its three rows); 1.2 higher, as the numbers' cells have more room above their digits
     * than below (measured: so the contents' ink sits in the middle, as the game's does at their own size) */
    *wx = (b[0] + b[2]) * 0.5f; *wy = (b[1] + 5.5f + b[3]) * 0.5f - 1.2f;
    int same = fabsf(g_abox[0] - b[0]) < 0.5f && fabsf(g_abox[1] - b[1]) < 0.5f && fabsf(g_abox[2] - b[2]) < 0.5f && fabsf(g_abox[3] - b[3]) < 0.5f;
    if (same && g_net_ax > 0) { *ax = g_net_ax; *ay = g_net_ay; } else { *ax = *wx; *ay = *wy; }
    return 1;
}
/* inside the window, below its title line (top: how far below the window's top) and above its bottom line */
static int net_inside(float x0, float y0, float x1, float y1, float top) {
    const float *b = nbox();
    if (b && x0 >= b[0] && x1 <= b[2] && y0 >= b[1] + top && y1 <= b[3] - 3.0f) return 1;
    /* or where the contents were last frame: fading out, the game draws the window's background differently, or not
     * at all, while still drawing what is in it */
    const float *p = g_net_prev;
    return p[2] > p[0] && x0 >= p[0] - 3.0f && x1 <= p[2] + 3.0f && y0 >= p[1] - 3.0f && y1 <= p[3] + 3.0f;
}
static int net_moving(void) { return g_net_size != 1.0f || !g_net_arrows; }
/* with netfade on, how opaque the contents are: as the window's background is this frame (drawn before them), against
 * its alpha while shown (0x31), so they fade in and out with the window; 0 when it is not drawn */
static float net_alpha(void) { return !g_net_fade ? 1.0f : fminf(1.0f, g_nbox_a / (float)0x31); }
static void fade_c(DWORD *c, float f) { *c = (*c & 0xffffff) | (DWORD)((*c >> 24) * f + 0.5f) << 24; }
/* The network window can be hidden, the Help window to its left widened into its place, and given another title.
 * Its box is its background quad (the top one in the top right: the window below it starts lower), seen last frame. */
static char g_net_title[32];                     /* its title, or "" for the game's */
static int g_retitled; static float g_title_cx, g_title_extra;   /* the run being drawn is the title retitled: centred
                                                                      * here, the game's tightening of each gap */
static unsigned g_nbox_age;                      /* frames since the window's background was last drawn */
/* The distance row ("Distance in the Target window"): xirange's text (its shared block, Local\xirange_<pid>) in a row
 * of its own under the target's name, above its HP bar, in the names' letters (set 0) at their size. The Target
 * window grows a row to hold it, upward (what sits below it, "Locked" and the window under it, stays put): what the
 * game draws in it above the HP bar goes up a row, its background, wedges and side pieces reach up a row further. */
#define TROW_H 12                                /* the row: a little more than the game's menu line (10: the party window's HP, MP, TP) */
static int g_trow_on;                            /* the setting (hdui_targetrowon) */
static char g_tt_text[48]; static DWORD g_tt_c = 0xffffffff;   /* this frame's text ("": none) and colour */
static unsigned g_tt_frame = ~0u;                /* the frame the row was last drawn in */
/* the window (its background: left, top, right, bottom, as the game draws it) as the title "Target" was last seen
 * in, the frame; the latest background-sized quad this frame, the frame; growing it now, from its background on */
static float g_tw[4]; static unsigned g_tw_frame = ~0u;
static float g_twc[4]; static unsigned g_twc_frame = ~0u;
static int g_tw_live;
static int g_ta_live; static float g_ta[4];        /* the window above it being moved up */
static float g_tw_ny, g_tw_ny_prev;               /* the name's lowest letter top, below the window's top (0: none) */
static float g_twc_ny; static int g_twc_target;   /* the same for the window being drawn; its title was "Target" */
static void help_frame(void);
static void trow_frame(void);
static void net_frame(void) {                    /* at Present: this frame's extent is next frame's anchor */
    help_frame();
    trow_frame();
    /* the window kept for a second after its background was last seen: fading out, the game stops drawing it before
     * the numbers in it, which would otherwise go back to their own size */
    if (g_nbox_cur[2] > g_nbox_cur[0]) { memcpy(g_nbox, g_nbox_cur, sizeof g_nbox); g_nbox_age = 0; }
    else if (++g_nbox_age > 120) memset(g_nbox, 0, sizeof g_nbox);
    memset(g_nbox_cur, 0, sizeof g_nbox_cur); g_nbox_a = 0;
    if (g_net_r > 0) {
        g_net_ax = (g_net_l + g_net_r) * 0.5f; g_net_ay = (g_net_t + g_net_b) * 0.5f; memcpy(g_abox, g_seen_box, sizeof g_abox);
        g_net_prev[0] = g_net_l; g_net_prev[1] = g_net_t; g_net_prev[2] = g_net_r; g_net_prev[3] = g_net_b;
    } else { g_net_ax = g_net_ay = 0; memset(g_abox, 0, sizeof g_abox); memset(g_net_prev, 0, sizeof g_net_prev); }
    g_net_l = 1e9f; g_net_r = 0; g_net_t = 1e9f; g_net_b = -1e9f;
}
static UINT g_bb_w;                        /* back buffer width */
static int g_on_swap = 1, g_on_top = 1, g_on_mips = 1;   /* top: 0 normal depth test, 1 nudge by g_nudge, 2 always on top
                                                          * (1, as the addon's default "2": a replay with no settings is the addon's) */
/* g_active 0: hdui does nothing (every hook straight through to the game's device, the canvas off): the game as if
 * hdui were not loaded. g_hdart 0: none of hdui's art (no replacement textures, no HD letters: the game's own text,
 * where the game puts it, its big font untouched); what is not art stays (the menu canvas, the Help line's scroll,
 * the network window's options and numbers, the hint buttons) */
static int g_active = 1, g_hdart = 1;
static int g_soft;                          /* uninstalled while another hook sat on top of ours (an addon reload with
                                             * another addon loaded after hdui): every hook passes straight through, as
                                             * with g_active 0, until hdui is installed again */
static float g_nudge = 2.0f;                 /* world units (about yalms) a name may sit inside a wall and still show */
static float g_nudge_extra;                  /* more, for what is being drawn now (damage numbers) */
static int g_pill_under = 1;                 /* buttons: their shadow under the whole pill (1) or the game's offset (0) */
static int g_smooth_art = 1;                 /* menu art on the canvas filtered smoothly (as the game's stretch did) */
static unsigned g_frame;
static double g_stats_swaps, g_stats_draws, g_stats_checked, g_stats_rejected, g_stats_nudged;

/* a texture hdui lets go of, noted for the crash recorder (with the count left) */
static ULONG rel(void *t) { ULONG n = IDirect3DBaseTexture8_Release((IDirect3DBaseTexture8 *)t); cr_note(CR_RELEASE, t, n, 0); return n; }
static ULONG hold(void *t) { ULONG n = IDirect3DBaseTexture8_AddRef((IDirect3DBaseTexture8 *)t); cr_note(CR_HOLD, t, n, 0); return n; }

/* textures already found not to be the sheet (pointer cache, cleared now and then since pointers get reused) */
#define NEG 4096
static void *g_neg[NEG];
static void neg_clear(void) { memset(g_neg, 0, sizeof g_neg); }
static int neg_has(void *p) { unsigned h = ((uintptr_t)p >> 4) & (NEG - 1); for (int i = 0; i < 8; i++) { void *q = g_neg[(h + i) & (NEG - 1)]; if (q == p) return 1; if (!q) return 0; } return 0; }
static void neg_add(void *p) { unsigned h = ((uintptr_t)p >> 4) & (NEG - 1); for (int i = 0; i < 8; i++) { void **q = &g_neg[(h + i) & (NEG - 1)]; if (!*q || *q == p) { *q = p; return; } } g_neg[h] = p; }

/* frame log */
static FILE *g_log;
static int g_log_frames;
static char g_log_path[MAX_PATH];

/* Is this the game's font sheet? 256x256, and its content matches 51.DAT: DXT3 blocks byte for byte, or (when
 * fastdxt's no-compression made it A8R8G8B8) the alpha of every texel, which DXT3 decoding gives exactly. */
static int is_font(IDirect3DBaseTexture8 *b) {
    if (IDirect3DBaseTexture8_GetType(b) != D3DRTYPE_TEXTURE) return 0;
    IDirect3DTexture8 *t = (IDirect3DTexture8 *)b;
    D3DSURFACE_DESC d;
    if (FAILED(IDirect3DTexture8_GetLevelDesc(t, 0, &d)) || d.Width != 256 || d.Height != 256) return 0;
    if (d.Format != D3DFMT_DXT3 && d.Format != D3DFMT_A8R8G8B8) return 0;
    g_stats_checked++;
    D3DLOCKED_RECT lr;
    if (FAILED(IDirect3DTexture8_LockRect(t, 0, &lr, NULL, D3DLOCK_READONLY))) return 0;
    int ok = 1;
    if (d.Format == D3DFMT_DXT3) {
        for (int by = 0; by < 64 && ok; by++)
            if (memcmp((uint8_t *)lr.pBits + by * lr.Pitch, g_ref + by * 1024, 1024)) ok = 0;
    } else {
        int bad = 0, limit = 256 * 256 / 100;
        for (int y = 0; y < 256 && bad < limit; y++) {
            const uint8_t *row = (const uint8_t *)lr.pBits + y * lr.Pitch;
            for (int x = 0; x < 256; x++) {
                const uint8_t *blk = g_ref + ((y >> 2) * 64 + (x >> 2)) * 16;
                int i = (y & 3) * 4 + (x & 3);
                int a = ((blk[i >> 1] >> ((i & 1) * 4)) & 15) * 17;
                if (row[x * 4 + 3] != a) bad++;
            }
        }
        ok = bad < limit;
    }
    IDirect3DTexture8_UnlockRect(t, 0);
    if (!ok) g_stats_rejected++;
    return ok;
}

static int recognise(IDirect3DBaseTexture8 *b) {
    if (!b) return 0;
    if (b == g_font) return 1;
    if (neg_has(b)) return 0;
    if (is_font(b)) {
        if (g_font) rel(g_font);   /* the game made a new one */
        g_font = b; hold(g_font);
        return 1;
    }
    neg_add(b);
    return 0;
}

static UINT surface_width(IDirect3DSurface8 *s) {
    D3DSURFACE_DESC d;
    return SUCCEEDED(IDirect3DSurface8_GetDesc(s, &d)) ? d.Width : 0;
}

/* bind stage 0 the way it should be for what the game asked (g_tex0) and the current render target */
/* --- HD replacements for other game textures (hdui_textures.bin): window title letters, buttons, backgrounds ---
 * A replacement names the game's texture by its size, format and a hash of its level 0 as it is in memory, and
 * carries an HD copy (any size: UVs are 0..1) that is bound in its place where the HD sheet would be (full-size
 * targets and the 4x menu canvas). A texture found to match is held (AddRef) so its address cannot be reused while
 * we remember it; one found not to match is remembered with its description, and forgotten now and then. */
/* faded: another HD copy, for draws whose vertex colours fade across the quad (a window's corner piece, which the
 * game fades out down the window's sides; the same piece drawn evenly is the box around a status icon) */
typedef struct { uint32_t w, h, fmt; uint64_t hash; IDirect3DTexture8 *hd, *faded, *extra; int text, bars; } repl_t;   /* text: glyph set, or -1 */
#define TEXT_FADED 101                     /* in hdui_textures.bin: this entry is the faded copy of the one before */
#define TEXT_EXTRA 102                     /* ... or another picture hdui draws with in its place (the arrows' cursor) */
#define TEXT_BARS 103                      /* this entry is the HP/MP/TP bars' sheet */
#define TEXT_SCROLL 104                    /* ... the scroll bars' sheet */
#define TEXT_CURSOR 105                    /* ... the menu cursor's sheet (its extra picture: the other style) */
#define TEXT_TABS 108                      /* ... the chat window's tabs */
#define TEXT_MARKERS 106                   /* ... the map markers' sheet (its balls drawn upright) */
#define TEXT_INFO 107                      /* ... the character information's, with no font for it: the game's own letters, read for the Change View hint */
#define BARS_INFO 5
#define BARS_TABS 6
#define TEXT_LOGO 109                      /* ... the title screen's logo */
#define BARS_LOGO 7
#define TEXT_TITLEBTN 110                  /* ... the title screen's buttons */
#define BARS_TITLEBTN 8
#define TEXT_TOKEN 111                     /* ... the security token */
#define BARS_TOKEN 9
#define TITLEBTN_END 1.584f                /* a button's end piece's width on a 4:3 screen, in its heights */
static int g_cursor_style;                 /* the menu cursor: 0 its HD picture (crystal), 1 its extra one (faithful) */
static int g_true_shape;                   /* names and damage numbers: 0 the game's proportions, 1 their own */
/* the bars' tracks drawn lately (where their fill goes: see the bars in hk_DPUP) */
typedef struct { float x0, y0, x1, y1; unsigned frame; int mp; } bar_track_t;
#define NTRACK 64
static bar_track_t g_tracks[NTRACK];
static float g_rcaps[16][2]; static unsigned g_rcap_frame[16], g_nrcap;   /* right caps drawn: their left x and top y */
static float g_bbase[16][4]; static unsigned g_bbase_frame[16], g_nbbase;  /* grey tracks drawn: x, y, width, height */
static float g_hl[4]; static unsigned g_hl_frame = ~0u;   /* a selected bar put back on its track this frame: its box */
static float g_rbtn[32][2]; static unsigned g_rbtn_frame[32], g_nrbtn;   /* round buttons drawn: their middles */
#define KBALLS 128
static float g_kball[KBALLS][2]; static unsigned g_kball_frame[KBALLS], g_nkball;   /* the software keyboard's keys: their middles */
static float g_tok[4]; static unsigned g_tok_frame = ~0u;   /* the security token drawn: right, middle, top, bottom */
#define RING_DOT 0.8f                      /* the "random" music's dots: their size, and the ring's, against the game's */
#define RING_OPEN 1.15f
typedef struct { float x, y; DWORD c; unsigned frame; } ring_dot_t;   /* the "random" music's dots drawn: middles */
static ring_dot_t g_rdots[32]; static unsigned g_nrdot;
static unsigned g_ntrack;
static int g_text_set = -1;                /* stage 0 holds a sheet of letters hdui draws itself (set), or -1 */
#define TITLE_SET 4                         /* (SET_TITLE, the window titles' letters: for bind0, above the enum) */
static int g_bound_repl = -1;              /* stage 0 holds this replacement, or -1 */
#define MAXREPL 64
static repl_t g_repl[MAXREPL];
static int g_nrepl;
typedef struct { IDirect3DBaseTexture8 *t; uint32_t w, h, fmt; int idx; } rcache_t;
#define RCACHE 512
static rcache_t g_rcache[RCACHE];
static int g_nrcache, g_rcache_next;
/* where each texture's entry last was, by its address (0 none, else the entry + 1; checked, so a stale one only
 * costs the scan it saves) */
static int16_t g_rslot[1024];
#define RSLOT(b) ((((uintptr_t)(b) >> 5) ^ ((uintptr_t)(b) >> 15)) & 1023)
static IDirect3DBaseTexture8 *g_bound0;    /* what stage 0 really holds (ours or the game's) */
static double g_stats_repl, g_stats_repl_checked, g_stats_repl_drawn;
static uint64_t g_repl_last_hash;

static int dxt_fmt(D3DFORMAT f) { return f == D3DFMT_DXT1 || f == D3DFMT_DXT2 || f == D3DFMT_DXT3 || f == D3DFMT_DXT4 || f == D3DFMT_DXT5; }
/* bytes of one row of level 0 (a row of 4x4 blocks for DXT) and how many rows, without the pitch's padding */
static int level0_rows(const D3DSURFACE_DESC *d, uint32_t *rowbytes, uint32_t *rows) {
    if (dxt_fmt(d->Format)) { *rowbytes = ((d->Width + 3) / 4) * (d->Format == D3DFMT_DXT1 ? 8 : 16); *rows = (d->Height + 3) / 4; return 1; }
    int bpp = d->Format == D3DFMT_A8R8G8B8 || d->Format == D3DFMT_X8R8G8B8 ? 4 :
              d->Format == D3DFMT_A1R5G5B5 || d->Format == D3DFMT_X1R5G5B5 || d->Format == D3DFMT_R5G6B5 || d->Format == D3DFMT_A4R4G4B4 ? 2 :
              d->Format == D3DFMT_A8 || d->Format == D3DFMT_P8 || d->Format == D3DFMT_L8 ? 1 : 0;
    if (!bpp) return 0;
    *rowbytes = d->Width * bpp; *rows = d->Height;
    return 1;
}
/* FNV-1a over level 0 (the same as tools\build_textures.py), 0 when it cannot be read */
static uint64_t tex_hash(IDirect3DTexture8 *t, const D3DSURFACE_DESC *d) {
    uint32_t rb, rows;
    if (!level0_rows(d, &rb, &rows)) return 0;
    D3DLOCKED_RECT lr;
    if (FAILED(IDirect3DTexture8_LockRect(t, 0, &lr, NULL, D3DLOCK_READONLY))) return 0;
    uint64_t h = 1469598103934665603ULL;
    for (uint32_t y = 0; y < rows; y++) {
        const uint8_t *p = (const uint8_t *)lr.pBits + y * lr.Pitch;
        for (uint32_t i = 0; i < rb; i++) { h ^= p[i]; h *= 1099511628211ULL; }
    }
    IDirect3DTexture8_UnlockRect(t, 0);
    return h;
}
static int g_repl_idx = -1;                /* the replacement replacement() last found, or -1 */
/* --- performance: time hdui spends on its own work, per frame (QueryPerformanceCounter ticks) ---------------- */
static LARGE_INTEGER g_qpf;
static double g_t_layout, g_t_lookup, g_t_repl;      /* this frame: ms relaying out and drawing text; glyphs looked up;
                                                       * textures matched (counted, not timed: a timer costs as much
                                                       * as a lookup) */
static double g_p_layout, g_p_lookup, g_p_repl, g_p_frame;   /* averaged over recent frames */
static double g_last_present = -1;                  /* now_ms() at the last Present */
/* milliseconds since hdui first asked. (Direct3D 8 sets the FPU to single precision for the whole process unless the
 * game asks it not to: a double is rounded to 24 bits there, and milliseconds since the PC started, some hundreds of
 * millions, would only step in 32 ms; counted from hdui's start, and from an integer difference, they stay fine.) */
static LARGE_INTEGER g_q0;
/* a replay's clock (replay_cap clock=<ms>): each frame that many ms after the last, whatever the PC's time (a video
 * of the Help line's scroll at the game's frame rate); 0 in the game */
static double g_fake_ms;
EXPORT void hdui_fakeclock(double ms) { g_fake_ms = ms > 0 ? ms : 0; }
static void counter(LARGE_INTEGER *t) {
    QueryPerformanceCounter(t);
    if (!g_qpf.QuadPart) { QueryPerformanceFrequency(&g_qpf); g_q0 = *t; }
    if (g_fake_ms > 0) t->QuadPart = g_q0.QuadPart + (int64_t)((double)g_frame * g_fake_ms * (double)g_qpf.QuadPart / 1000.0);
}
static double now_ms(void) {
    LARGE_INTEGER t; counter(&t);
    return (double)(t.QuadPart - g_q0.QuadPart) * 1000.0 / (double)g_qpf.QuadPart;
}
/* the counter now, for times measured from a moment kept as a counter value (help_since) */
static int64_t now_ticks(void) { LARGE_INTEGER t; counter(&t); return t.QuadPart; }

/* the textures to save for the next build when the game binds them (hdui_harvest.txt, tools\game_refs.py: those
 * only in the game's memory, as the big font's sheet), each saved once to <dir>\<name>.tex */
typedef struct { uint32_t w, h, fmt; uint64_t hash; char name[32]; int done; } want_t;
static want_t g_want[32];
static int g_nwant;
static char g_want_dir[MAX_PATH];
static int save_tex(IDirect3DTexture8 *tx, const char *path);
static void harvest(IDirect3DTexture8 *t, const D3DSURFACE_DESC *d, uint64_t h) {
    for (int i = 0; i < g_nwant; i++) {
        want_t *w = &g_want[i];
        if (w->done || w->w != d->Width || w->h != d->Height || w->fmt != (uint32_t)d->Format || w->hash != h) continue;
        char path[MAX_PATH];
        CreateDirectoryA(g_want_dir, NULL);
        snprintf(path, sizeof path, "%s\\%s.tex", g_want_dir, w->name);
        w->done = save_tex(t, path) == 0 ? 1 : 2;      /* (tried once either way) */
    }
}
static IDirect3DBaseTexture8 *replacement_impl(IDirect3DBaseTexture8 *b);
static IDirect3DBaseTexture8 *replacement(IDirect3DBaseTexture8 *b) { g_t_repl++; return replacement_impl(b); }
static IDirect3DBaseTexture8 *replacement_impl(IDirect3DBaseTexture8 *b) {
    g_repl_idx = -1;
    if ((!g_nrepl && !g_nwant) || !b || IDirect3DBaseTexture8_GetType(b) != D3DRTYPE_TEXTURE) return NULL;
    D3DSURFACE_DESC d;
    if (FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)b, 0, &d))) return NULL;
    int slot = RSLOT(b), at = g_rslot[slot] - 1;
    if (at < 0 || at >= g_nrcache || g_rcache[at].t != b)
        for (at = 0; at < g_nrcache && g_rcache[at].t != b; at++) ;
    if (at < g_nrcache && g_rcache[at].w == d.Width && g_rcache[at].h == d.Height && g_rcache[at].fmt == (uint32_t)d.Format) {
        g_rslot[slot] = (int16_t)(at + 1);
        g_repl_idx = g_rcache[at].idx; return g_rcache[at].idx >= 0 ? (IDirect3DBaseTexture8 *)g_repl[g_rcache[at].idx].hd : NULL;
    }
    for (int i = at + 1; i < g_nrcache; i++)        /* (the same address again, another texture now: a later entry) */
        if (g_rcache[i].t == b && g_rcache[i].w == d.Width && g_rcache[i].h == d.Height && g_rcache[i].fmt == (uint32_t)d.Format)
            { g_repl_idx = g_rcache[i].idx; return g_rcache[i].idx >= 0 ? (IDirect3DBaseTexture8 *)g_repl[g_rcache[i].idx].hd : NULL; }
    int idx = -1, cand = 0, wanted = 0;
    for (int i = 0; i < g_nrepl; i++) if (g_repl[i].w == d.Width && g_repl[i].h == d.Height && g_repl[i].fmt == (uint32_t)d.Format) cand = 1;
    for (int i = 0; i < g_nwant; i++) if (!g_want[i].done && g_want[i].w == d.Width && g_want[i].h == d.Height && g_want[i].fmt == (uint32_t)d.Format) wanted = 1;
    if ((cand || wanted) && d.Pool != D3DPOOL_DEFAULT) {
        uint64_t h = tex_hash((IDirect3DTexture8 *)b, &d);
        g_stats_repl_checked++; g_repl_last_hash = h;
        if (wanted) harvest((IDirect3DTexture8 *)b, &d, h);
        for (int i = 0; i < g_nrepl && idx < 0; i++)
            if (g_repl[i].w == d.Width && g_repl[i].h == d.Height && g_repl[i].fmt == (uint32_t)d.Format && g_repl[i].hash == h) idx = i;
    }
    int k;
    if (g_nrcache < RCACHE) k = g_nrcache++;
    else {                                          /* full: reuse a slot that holds no reference */
        k = g_rcache_next++ % RCACHE;
        for (int n = 0; n < RCACHE && g_rcache[k].idx >= 0; n++) k = g_rcache_next++ % RCACHE;
        if (g_rcache[k].idx >= 0) { g_repl_idx = idx; return idx >= 0 ? (IDirect3DBaseTexture8 *)g_repl[idx].hd : NULL; }
    }
    g_rcache[k].t = b; g_rcache[k].w = d.Width; g_rcache[k].h = d.Height; g_rcache[k].fmt = d.Format; g_rcache[k].idx = idx;
    g_rslot[slot] = (int16_t)(k + 1);
    if (idx >= 0) hold(b);
    g_repl_idx = idx;
    return idx >= 0 ? (IDirect3DBaseTexture8 *)g_repl[idx].hd : NULL;
}
/* forget the textures found not to match (addresses get reused); let go of matched ones the game has released */
static void rcache_tidy(void) {
    int n = 0;
    for (int i = 0; i < g_nrcache; i++) {
        if (g_rcache[i].idx >= 0) {
            ULONG c = IDirect3DBaseTexture8_AddRef(g_rcache[i].t); IDirect3DBaseTexture8_Release(g_rcache[i].t);
            if (c <= 2 && g_rcache[i].t != g_tex0) { rel(g_rcache[i].t); continue; }
            g_rcache[n++] = g_rcache[i];
        }
    }
    g_nrcache = n;
}
static void rcache_release(void) {
    for (int i = 0; i < g_nrcache; i++) if (g_rcache[i].idx >= 0) rel(g_rcache[i].t);
    g_nrcache = 0;
}

/* bind stage 0 the way it should be for what the game asked (g_tex0) and the current render target */
static HRESULT bind0(IDirect3DDevice8 *self) {
    int want = g_on_swap && g_hd && g_rt_full && g_tex0 && recognise(g_tex0);
    g_swapped = want;
    if (want) g_stats_swaps++;
    IDirect3DBaseTexture8 *t = want && g_hdart ? (IDirect3DBaseTexture8 *)g_hd : g_tex0;   /* (no art: the game's sheet) */
    g_text_set = -1; g_bound_repl = -1;
    if (!want && g_on_swap && g_canvas_pass && g_tex0) {   /* every replacement is menu art: only the canvas is looked at */
        IDirect3DBaseTexture8 *r = replacement(g_tex0);
        /* (no art: none bound; the window titles' sheet still read, for the network window's title and the Help
         * window's, moved when the network window is hidden) */
        if (r && !g_hdart) { if (g_repl_idx >= 0 && g_repl[g_repl_idx].text == TITLE_SET) g_text_set = TITLE_SET; r = NULL; }
        if (r) { t = r; g_stats_repl++; if (g_repl_idx >= 0) { g_text_set = g_repl[g_repl_idx].text; g_bound_repl = g_repl_idx; } }
        if (r && g_repl_idx >= 0 && g_repl[g_repl_idx].extra && g_repl[g_repl_idx].bars == 3 && g_cursor_style)   /* (the cursor's other style) */
            t = (IDirect3DBaseTexture8 *)g_repl[g_repl_idx].extra;
    }
    g_bound0 = t;
    cr_note(CR_BIND, t, 0, 0);
    return ORIG(SetTex_t, V_SETTEX)(self, 0, t);
}

static int g_nrun, g_in_flush;              /* glyphs of a name collected for relayout; drawing them now */
static int g_have_cand;                     /* a quad of another texture held back: the icon before a name? */
static void sync(IDirect3DDevice8 *d);      /* draws whatever is held back (the icon, or the collected name) */
static void flush(IDirect3DDevice8 *d);
static int g_run_bigmacro;                  /* the held run is a macro name taken over from the big font (macro_big_glyph) */
static DWORD g_mname_c;                      /* the colour the game draws its own macros' names in (0: not seen yet) */
/* what ended the run being drawn (written to the frame log and the capture) */
static const char *g_why = "";
static char g_whybuf[160];
/* the reason, written out only while a log or capture can show it (formatting it costs more than the rest of a hook) */
#define WHY(...) do { if (g_log || g_cap) snprintf(g_whybuf, sizeof g_whybuf, __VA_ARGS__); else strcpy(g_whybuf, "a change of state"); } while (0)
#define HELD() (g_nrun || g_have_cand)
#define FLUSH(d) do { if (HELD() && !g_in_flush) { g_why = __func__; sync(d); } } while (0)

/* --- capture: every call the game makes, in order, for replay_cap.exe to make again --------------------------------
 * One line per call (hdui's own are left out):
 *   T stage texture w h format sheet   R state value        S stage type value     V fvf     P shader
 *   X type m00..m33                     W x y w h minz maxz  C count flags colour z stencil
 *   G w h z (render target)             B (state block)      D (a draw from a vertex buffer)
 *   U prim count stride fvf n, then the n*stride/4 dwords of the vertices (hex)     E (EndScene)   F (Present)
 *   # comments: what ended each run of glyphs */
static FILE *g_cap, *g_cap_next;             /* recording; opened, waiting for the frame to start */
static int g_cap_frames, g_own;              /* g_own: hdui's own calls are being made (not recorded) */
/* text.txt beside a capture (or hdui_textlog's file): one line per run of text, what it says (UTF-8; ? for a glyph
 * hdui did not recognise), where (the first glyph's top left and the baseline, on the target it is drawn to) and in
 * which glyph set; and every quad of a font sheet hdui did not recognise outside a run, drawn as the game's */
static FILE *g_textf;
static int g_textf_cap;                      /* opened by a capture: closed when it ends */
static void put_utf8(FILE *f, unsigned cp) {
    if (cp >= 0xe000 && cp < 0xf900) fprintf(f, "{U+%04X}", cp);          /* (private: the game's own symbols) */
    else if (cp < 0x80) fputc(cp >= 32 ? (int)cp : '?', f);
    else if (cp < 0x800) { fputc(0xc0 | cp >> 6, f); fputc(0x80 | (cp & 63), f); }
    else { fputc(0xe0 | cp >> 12, f); fputc(0x80 | ((cp >> 6) & 63), f); fputc(0x80 | (cp & 63), f); }
}
static void cap_impl(const char *fmt, ...) {
    va_list a; va_start(a, fmt); vfprintf(g_cap, fmt, a); va_end(a);
}
#define cap(...) do { if (g_cap && !g_own) cap_impl(__VA_ARGS__); } while (0)   /* (no call when not capturing) */
static int recognise(IDirect3DBaseTexture8 *b);
/* Each texture the game binds during a capture is saved once, next to it: tex\<address>.tex = 'HDTX', u32 width,
 * height, format, pitch, rows, then level 0 as it is in memory (rows of pitch bytes; for DXT formats a row is a row
 * of 4x4 blocks). Render targets and others that cannot be read are left out. */
static char g_cap_dir[MAX_PATH];
static void *g_dumped[2048];
static int g_ndumped;
static void dump_tex(IDirect3DBaseTexture8 *t) {
    if (!t || !g_cap_dir[0] || IDirect3DBaseTexture8_GetType(t) != D3DRTYPE_TEXTURE) return;
    for (int i = 0; i < g_ndumped; i++) if (g_dumped[i] == t) return;
    if (g_ndumped == 2048) return;
    g_dumped[g_ndumped++] = t;
    char path[MAX_PATH];
    snprintf(path, sizeof path, "%s\\tex\\%p.tex", g_cap_dir, (void *)t);
    save_tex((IDirect3DTexture8 *)t, path);
}
/* one texture's level 0 to a .tex (as dump_tex's): 0 when written */
static int save_tex(IDirect3DTexture8 *tx, const char *path) {
    D3DSURFACE_DESC d;
    if (FAILED(IDirect3DTexture8_GetLevelDesc(tx, 0, &d)) || d.Pool == D3DPOOL_DEFAULT || d.Width > 4096 || d.Height > 4096) return -1;
    D3DLOCKED_RECT lr;
    if (FAILED(IDirect3DTexture8_LockRect(tx, 0, &lr, NULL, D3DLOCK_READONLY))) return -1;
    int dxt = d.Format == D3DFMT_DXT1 || d.Format == D3DFMT_DXT2 || d.Format == D3DFMT_DXT3 || d.Format == D3DFMT_DXT4 || d.Format == D3DFMT_DXT5;
    uint32_t rows = dxt ? (d.Height + 3) / 4 : d.Height, hdr[5] = { d.Width, d.Height, (uint32_t)d.Format, (uint32_t)lr.Pitch, rows };
    FILE *f = fopen(path, "wb");
    if (f) {
        fwrite("HDTX", 1, 4, f); fwrite(hdr, 4, 5, f);
        for (uint32_t y = 0; y < rows; y++) fwrite((const uint8_t *)lr.pBits + y * lr.Pitch, 1, lr.Pitch, f);
        fclose(f);
    }
    IDirect3DTexture8_UnlockRect(tx, 0);
    return f ? 0 : -1;
}
static void cap_tex(DWORD stage, IDirect3DBaseTexture8 *t) {
    if (!g_cap || g_own) return;
    dump_tex(t);
    UINT w = 0, h = 0; DWORD fmt = 0;
    if (t && IDirect3DBaseTexture8_GetType(t) == D3DRTYPE_TEXTURE) {
        D3DSURFACE_DESC d;
        if (SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)t, 0, &d))) { w = d.Width; h = d.Height; fmt = d.Format; }
    }
    fprintf(g_cap, "T %lu %p %u %u %lu %d\n", (unsigned long)stage, (void *)t, w, h, (unsigned long)fmt, t ? recognise(t) : 0);
}
/* "# from" after a draw: the game's code that made it, as offsets into FFXiMain.dll: values on the stack above
 * this call that point just past a call instruction there (return addresses, the nearest first). For finding the
 * game's own routines (which one draws a string): it does not change what is drawn, and only runs in a capture. */
static void cap_callers(void) {
    static uintptr_t lo, hi;
    if (!lo) {
        HMODULE m = GetModuleHandleA("FFXiMain.dll");
        if (!m) return;
        const IMAGE_NT_HEADERS *nh = (const IMAGE_NT_HEADERS *)((const uint8_t *)m + ((const IMAGE_DOS_HEADER *)m)->e_lfanew);
        lo = (uintptr_t)m; hi = lo + nh->OptionalHeader.SizeOfImage;
    }
    const uint32_t *sp = (const uint32_t *)__builtin_frame_address(0);
    int n = 0;
    fputs("# from", g_cap);
    for (int i = 0; i < 1024 && n < 10; i++) {           /* (2 KB up the stack: the callers' frames, all in use) */
        uintptr_t v = sp[i];
        if (v < lo + 0x1000 + 7 || v >= hi) continue;
        const uint8_t *c = (const uint8_t *)v;
        int call = c[-5] == 0xE8 || (c[-6] == 0xFF && (c[-5] & 0x38) == 0x10) || (c[-3] == 0xFF && (c[-2] & 0x38) == 0x10) ||
                   (c[-2] == 0xFF && (c[-1] & 0x38) == 0x10) || (c[-7] == 0xFF && (c[-6] & 0x38) == 0x10);
        if (call) { fprintf(g_cap, " %lx", (unsigned long)(v - lo)); n++; }
    }
    fputc('\n', g_cap);
}
static void cap_up(D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride, UINT nv) {
    if (!g_cap) return;
    DWORD fvf = 0; IDirect3DDevice8_GetVertexShader(g_dev, &fvf);
    fprintf(g_cap, "U %d %u %u %lu %u", (int)pt, count, stride, (unsigned long)fvf, nv);
    const DWORD *w = data;
    for (UINT i = 0; data && i < nv * stride / 4; i++) fprintf(g_cap, " %lx", (unsigned long)w[i]);
    fputc('\n', g_cap);
    cap_callers();
}

/* What the game bound on stage 0 is held (AddRef) while it is: the device would hold it, but where hdui binds
 * something in its place nothing else does, and the game may release its own reference meanwhile (stage 0 is bound
 * again, the GetTexture hook hands it back, and uninstall rebinds it). */
static void set_tex0(IDirect3DBaseTexture8 *t) {
    if (t) hold(t);
    if (g_tex0) rel(g_tex0);
    g_tex0 = t;
}

int hdui_canvas_recording(void);                    /* canvas.c: the game is recording a state block */
static HRESULT __stdcall hk_SetTexture(IDirect3DDevice8 *self, DWORD stage, IDirect3DBaseTexture8 *tex) {
    /* (recording a state block: the game's texture as it is, never our sheet; see canvas.c's hk_SetTexture) */
    cr_note(CR_SETTEX, tex, stage, 0);
    if (!g_active || g_soft || hdui_canvas_recording()) return ORIG(SetTex_t, V_SETTEX)(self, stage, tex);
    cap_tex(stage, tex);
    /* the held icon survives the switch to the font sheet: the name's first glyph decides whether it is the name's */
    int keep = stage == 0 && g_have_cand && !g_nrun && tex && recognise(tex);
    if (!keep && (stage != 0 || tex != g_tex0) && HELD() && !g_in_flush) {
        WHY("texture on stage %lu: %p -> %p", (unsigned long)stage, (void *)g_tex0, (void *)tex);
        g_why = g_whybuf; sync(self);
    }
    if (stage != 0) return ORIG(SetTex_t, V_SETTEX)(self, stage, tex);
    set_tex0(tex);
    return bind0(self);
}

/* the game gets back what it bound, not our HD sheet (code that saves and restores stage 0 would rebind ours) */
static HRESULT __stdcall hk_GetTexture(IDirect3DDevice8 *self, DWORD stage, IDirect3DBaseTexture8 **out) {
    if (!g_active || g_soft) return ORIG(GetTex_t, V_GETTEX)(self, stage, out);
    if (stage == 0 && out && g_tex0 && g_bound0 != g_tex0) { *out = g_tex0; IDirect3DBaseTexture8_AddRef(g_tex0); return D3D_OK; }
    return ORIG(GetTex_t, V_GETTEX)(self, stage, out);
}

/* a capture of the device's state into a state block: the game's own texture on stage 0, not our sheet, for the
 * capture only (DXVK's d3d8 blocks hold no reference: one holding ours would bind freed memory once we let it go) */
typedef HRESULT(__stdcall *CaptureSB_t)(IDirect3DDevice8 *, DWORD);
typedef HRESULT(__stdcall *CreateSB_t)(IDirect3DDevice8 *, D3DSTATEBLOCKTYPE, DWORD *);
static HRESULT __stdcall hk_CaptureStateBlock(IDirect3DDevice8 *self, DWORD tok) {
    cr_note(CR_CAPTURESB, g_bound0, tok, 0);
    if (!g_active || g_soft || g_bound0 == g_tex0) return ORIG(CaptureSB_t, V_CAPTURESB)(self, tok);
    FLUSH(self);
    ORIG(SetTex_t, V_SETTEX)(self, 0, g_tex0);
    HRESULT hr = ORIG(CaptureSB_t, V_CAPTURESB)(self, tok);
    ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
    return hr;
}
static HRESULT __stdcall hk_CreateStateBlock(IDirect3DDevice8 *self, D3DSTATEBLOCKTYPE type, DWORD *tok) {
    cr_note(CR_CREATESB, g_bound0, type, 0);
    if (!g_active || g_soft || g_bound0 == g_tex0) return ORIG(CreateSB_t, V_CREATESB)(self, type, tok);
    FLUSH(self);
    ORIG(SetTex_t, V_SETTEX)(self, 0, g_tex0);
    HRESULT hr = ORIG(CreateSB_t, V_CREATESB)(self, type, tok);
    ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
    return hr;
}

/* a state block sets states and textures without going through the setters: draw what is held first, then see what
 * stage 0 holds now (a block recorded while swapped holds our sheet: the game's is still the one it meant) */
static HRESULT __stdcall hk_ApplyStateBlock(IDirect3DDevice8 *self, DWORD token) {
    cr_note(CR_APPLYSB, NULL, token, 0);
    if (!g_active || g_soft) return ORIG(ApplySB_t, V_APPLYSB)(self, token);
    cap("B %lu\n", (unsigned long)token);
    FLUSH(self);
    HRESULT hr = ORIG(ApplySB_t, V_APPLYSB)(self, token);
    if (SUCCEEDED(hr)) {
        IDirect3DBaseTexture8 *t = NULL;
        if (SUCCEEDED(ORIG(GetTex_t, V_GETTEX)(self, 0, &t))) {
            if (t) IDirect3DBaseTexture8_Release(t);
            int ours = t == (IDirect3DBaseTexture8 *)g_hd || (t && t == (IDirect3DBaseTexture8 *)g_atlas);
            for (int i = 0; i < g_nrepl && !ours; i++)
                ours = t && (t == (IDirect3DBaseTexture8 *)g_repl[i].hd || t == (IDirect3DBaseTexture8 *)g_repl[i].faded || t == (IDirect3DBaseTexture8 *)g_repl[i].extra);
            if (!ours) set_tex0(t);
            bind0(self);
        }
    }
    return hr;
}

static HRESULT __stdcall hk_SetRenderTarget(IDirect3DDevice8 *self, IDirect3DSurface8 *rt, IDirect3DSurface8 *z) {
    cr_note(CR_SETRT, rt, 0, 0);
    if (!g_active || g_soft) return ORIG(SetRT_t, V_SETRT)(self, rt, z);
    if (g_cap) { D3DSURFACE_DESC sd = { 0 }; if (rt) IDirect3DSurface8_GetDesc(rt, &sd); cap("G %u %u %d\n", sd.Width, sd.Height, z != NULL); }
    FLUSH(self);
    defer_draw(self);                              /* the scene's damage numbers, before it is left */
    HRESULT hr = ORIG(SetRT_t, V_SETRT)(self, rt, z);
    if (SUCCEEDED(hr) && rt) {
        g_canvas_pass = hdui_canvas_redirecting() && hdui_canvas_k() >= 2;   /* (the canvas at least doubled, as it always is: canvas.c) */
        g_rt_full = surface_width(rt) >= g_bb_w || g_canvas_pass;
        if (g_tex0) bind0(self);                   /* the sheet or a replacement, or the game's own, for this target */
    }
    return hr;
}

/* --- per-draw state: depth test off / trilinear filtering while the HD sheet is bound; the frame log ------------ */
static DWORD rs(IDirect3DDevice8 *d, D3DRENDERSTATETYPE s) { DWORD v = 0; IDirect3DDevice8_GetRenderState(d, s, &v); return v; }
static DWORD tss(IDirect3DDevice8 *d, D3DTEXTURESTAGESTATETYPE s) { DWORD v = 0; IDirect3DDevice8_GetTextureStageState(d, 0, s, &v); return v; }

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

/* nvx: the vertex count when the primitive count does not give it (indexed draws), else 0 */
static void log_draw(IDirect3DDevice8 *d, const char *kind, D3DPRIMITIVETYPE pt, UINT count, const void *up, UINT stride, UINT start, UINT nvx) {
    if (!g_log) return;
    DWORD fvf = 0; IDirect3DDevice8_GetVertexShader(d, &fvf);
    /* the sheet's draws, and every other screen-space draw in the 3D pass (icons drawn beside names) */
    int sheet = g_font && g_tex0 == g_font;
    if (!sheet && !(g_rt_full && (fvf & D3DFVF_POSITION_MASK) == D3DFVF_XYZRHW)) return;
    IDirect3DSurface8 *rt = NULL; UINT rw = 0, rh = 0;
    if (SUCCEEDED(IDirect3DDevice8_GetRenderTarget(d, &rt)) && rt) { D3DSURFACE_DESC sd; if (SUCCEEDED(IDirect3DSurface8_GetDesc(rt, &sd))) { rw = sd.Width; rh = sd.Height; } IDirect3DSurface8_Release(rt); }
    IDirect3DVertexBuffer8 *vb = NULL; UINT vstride = 0;
    if (!up) { IDirect3DDevice8_GetStreamSource(d, 0, &vb, &vstride); stride = vstride; }
    UINT tw = 0, th = 0;
    if (g_tex0 && IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE) {
        D3DSURFACE_DESC td;
        if (SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td))) { tw = td.Width; th = td.Height; }
    }
    fprintf(g_log, "f%u %s rt %ux%u tex %p %ux%u%s swapped %d fvf %#lx prim %d count %u stride %u start %u | z %lu zwrite %lu zfunc %lu blend %lu src %lu dst %lu atest %lu aref %lu | cop %lu aop %lu min %lu mag %lu mip %lu\n",
            g_frame, kind, rw, rh, (void *)g_tex0, tw, th, sheet ? " (sheet)" : "", g_swapped, (unsigned long)fvf, (int)pt, count, stride, start,
            rs(d, D3DRS_ZENABLE), rs(d, D3DRS_ZWRITEENABLE), rs(d, D3DRS_ZFUNC), rs(d, D3DRS_ALPHABLENDENABLE), rs(d, D3DRS_SRCBLEND), rs(d, D3DRS_DESTBLEND),
            rs(d, D3DRS_ALPHATESTENABLE), rs(d, D3DRS_ALPHAREF), tss(d, D3DTSS_COLOROP), tss(d, D3DTSS_ALPHAOP), tss(d, D3DTSS_MINFILTER), tss(d, D3DTSS_MAGFILTER), tss(d, D3DTSS_MIPFILTER));
    const uint8_t *v = up;
    BYTE *locked = NULL;
    UINT nv = nvx ? nvx : nverts(pt, count);
    if (nv > 24) nv = 24;
    if (!v && vb && stride) {
        if (SUCCEEDED(IDirect3DVertexBuffer8_Lock(vb, start * stride, nv * stride, &locked, D3DLOCK_READONLY))) v = locked;
    }
    if (v && stride) {
        for (UINT i = 0; i < nv; i++) {
            const float *f = (const float *)(v + i * stride);
            fprintf(g_log, "   v%u:", i);
            for (UINT k = 0; k < stride / 4 && k < 10; k++) {
                if ((fvf & D3DFVF_DIFFUSE) && k == ((fvf & D3DFVF_XYZRHW) ? 4 : 3) + ((fvf & D3DFVF_NORMAL) ? 3 : 0)) fprintf(g_log, " #%08lx", (unsigned long)((const DWORD *)f)[k]);
                else fprintf(g_log, " %.4f", f[k]);
            }
            fputc('\n', g_log);
        }
    }
    if (locked) IDirect3DVertexBuffer8_Unlock(vb);
    if (vb) IDirect3DVertexBuffer8_Release(vb);
    static unsigned tf_frame = ~0u;   /* the transforms, once per frame (for untransformed vertices) */
    if (tf_frame != g_frame && !(fvf & D3DFVF_XYZRHW)) {
        tf_frame = g_frame;
        static const D3DTRANSFORMSTATETYPE ts[3] = { D3DTS_WORLD, D3DTS_VIEW, D3DTS_PROJECTION };
        static const char *tn[3] = { "world", "view", "proj" };
        for (int k = 0; k < 3; k++) {
            D3DMATRIX m;
            if (FAILED(IDirect3DDevice8_GetTransform(d, ts[k], &m))) continue;
            fprintf(g_log, "   %s:", tn[k]);
            for (int r = 0; r < 4; r++) fprintf(g_log, " [%.4f %.4f %.4f %.4f]", m.m[r][0], m.m[r][1], m.m[r][2], m.m[r][3]);
            fputc('\n', g_log);
        }
    }
}

struct saved { int active, top, repl; DWORD z, mip, mn, mg; };
static struct saved before_draw(IDirect3DDevice8 *d) {
    struct saved s = { 0 };
    /* A replacement is filtered smoothly, from its mips. So is all menu art on the 4x canvas: the game magnifies it
     * with point filtering, counting on the stretch of its small canvas to smooth it (dithered shading included);
     * drawn at 4x, it would show every texel and the dither. */
    if (!g_swapped && g_bound0 && (g_bound0 != g_tex0 || (g_canvas_pass && g_smooth_art && g_hdart))) {
        s.repl = 1; g_stats_repl_drawn++;
        s.mn = tss(d, D3DTSS_MINFILTER); s.mg = tss(d, D3DTSS_MAGFILTER); s.mip = tss(d, D3DTSS_MIPFILTER);
        g_own++;
        IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MINFILTER, D3DTEXF_LINEAR);
        IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MAGFILTER, D3DTEXF_LINEAR);
        IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MIPFILTER, D3DTEXF_LINEAR);
        g_own--;
        return s;
    }
    if (!g_swapped) return s;
    s.active = 1;
    g_stats_draws++;
    s.top = g_on_top == 2 && !g_canvas_pass;
    g_own++;                                     /* our own calls: not the game's (not captured) */
    if (s.top) { s.z = rs(d, D3DRS_ZENABLE); IDirect3DDevice8_SetRenderState(d, D3DRS_ZENABLE, D3DZB_FALSE); }
    if (g_on_mips) { s.mip = tss(d, D3DTSS_MIPFILTER); IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MIPFILTER, D3DTEXF_LINEAR); }
    g_own--;
    return s;
}
static void after_draw(IDirect3DDevice8 *d, struct saved s) {
    if (s.repl) {
        g_own++;
        IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MINFILTER, s.mn);
        IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MAGFILTER, s.mg);
        IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MIPFILTER, s.mip);
        g_own--;
        return;
    }
    if (!s.active) return;
    g_own++;
    if (s.top) IDirect3DDevice8_SetRenderState(d, D3DRS_ZENABLE, s.z);
    if (g_on_mips) IDirect3DDevice8_SetTextureStageState(d, 0, D3DTSS_MIPFILTER, s.mip);
    g_own--;
}

/* a draw with the bound replacement's other picture on stage 0 (the bars' and scroll bars' track: the game's glass,
 * smoothed; the Target window's wedges), or the game's own where it has none (smoothed as all menu art on the canvas) */
static HRESULT draw_track(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride) {
    IDirect3DBaseTexture8 *t = g_bound_repl >= 0 && g_repl[g_bound_repl].extra ? (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].extra : g_tex0;
    struct saved s = before_draw(self);
    ORIG(SetTex_t, V_SETTEX)(self, 0, t);
    HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, data, stride);
    ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
    after_draw(self, s);
    return hr;
}

static HRESULT __stdcall hk_DP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT start, UINT count) {
    if (!g_active || g_soft) return ORIG(DP_t, V_DP)(self, pt, start, count);
    cap("D\n");
    FLUSH(self);
    log_draw(self, "DP", pt, count, NULL, 0, start, 0);
    struct saved s = before_draw(self);
    HRESULT hr = ORIG(DP_t, V_DP)(self, pt, start, count);
    after_draw(self, s);
    return hr;
}
static HRESULT __stdcall hk_DIP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT minIndex, UINT numV, UINT startIndex, UINT count) {
    if (!g_active || g_soft) return ORIG(DIP_t, V_DIP)(self, pt, minIndex, numV, startIndex, count);
    cap("D\n");
    FLUSH(self);
    log_draw(self, "DIP", pt, count, NULL, 0, minIndex, numV);
    struct saved s = before_draw(self);
    HRESULT hr = ORIG(DIP_t, V_DIP)(self, pt, minIndex, numV, startIndex, count);
    after_draw(self, s);
    return hr;
}
/* Screen-space depth z of a perspective projection: z = m22 + m32 / d (d = view depth). Move the vertex g_nudge
 * world units toward the camera (never in front of the near plane). Returns 0 if the projection isn't perspective. */
static int nudge(IDirect3DDevice8 *d, uint8_t *v, UINT nv, UINT stride) {
    D3DMATRIX m;
    if (FAILED(IDirect3DDevice8_GetTransform(d, D3DTS_PROJECTION, &m)) || m.m[2][3] != 1.0f || m.m[3][3] != 0.0f) return 0;
    float a = m.m[2][2], b = m.m[3][2];
    if (a <= 0 || b >= 0) return 0;
    float znear = -b / a;
    for (UINT i = 0; i < nv; i++) {
        float *z = (float *)(v + i * stride + 8);
        if (*z <= 0 || *z >= a) continue;                   /* at the near plane or not a perspective depth */
        float dist = b / (*z - a), nd = dist - g_nudge - g_nudge_extra;
        if (nd < znear * 1.01f) nd = znear * 1.01f;
        *z = a + b / nd;
    }
    return 1;
}

/* --- relayout ---------------------------------------------------------------------------------------------------- */
typedef struct { float x, y, z, rhw; DWORD c; float u, v; } vtx_t;          /* the game's glyph quads: fvf 0x144 */
static int in_nbox(const vtx_t *q, int nv) {     /* a draw of the network window (its pieces, title and numbers) */
    const float *b = nbox();
    if (!b) return 0;
    float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f;
    for (int i = 0; i < nv; i++) { x0 = fminf(x0, q[i].x); x1 = fmaxf(x1, q[i].x); y0 = fminf(y0, q[i].y); y1 = fmaxf(y1, q[i].y); }
    return x0 >= b[0] - 2 && x1 <= b[2] + 14 && y0 >= b[1] - 8 && y0 < b[3] - 1 && y1 <= b[3] + 3;
}
/* a piece of the network window's arrows (a head or a shaft of the 32x32 arrow sheet, in the top right), known by what
 * it is, so also when the window's box is not drawn (the menus closed: the game still draws them) */
static int net_arrow_piece(const vtx_t *q) {
    if (!net_area(q) || !g_tex0 || IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE) return 0;
    if (q[1].x - q[0].x > 16 || q[2].y - q[0].y > 16) return 0;
    D3DSURFACE_DESC td;
    if (FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) || td.Width != 32 || td.Height != 32) return 0;
    float tw = fabsf(q[1].u - q[0].u) * 32, th = fabsf(q[2].v - q[0].v) * 32;
    return (tw > 8.5f && tw < 11.5f && th > 3.5f && th < 4.5f) || (tw > 11.5f && tw < 12.5f && th > 7.5f && th < 8.5f);
}
/* the Help window's pieces at its right edge (just left of the network window, in its band): moved right (a corner,
 * a side) or widened (the background, the lines along the top and bottom) by the network window's width */
static int help_widen(vtx_t *q, int nv) {
    const float *b = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;   /* (last frame's: the Help window is drawn before it) */
    if (!b || nv != 4) return 0;
    float l = b[0], x0 = fminf(q[0].x, q[2].x), x1 = fmaxf(q[1].x, q[3].x), y0 = fminf(q[0].y, q[1].y), y1 = fmaxf(q[2].y, q[3].y);
    float d = b[2] - (l - 2);
    /* the gap in the top line the title sits in (three short pieces over the line, under the title): moved with the
     * title (see layout_menu) */
    if (fabsf(y0 - b[1]) < 1.5f && y1 - y0 <= 6 && x1 - x0 < 60 && x0 >= l - 160 && x1 < l - 30) {
        for (int i = 0; i < 4; i++) q[i].x += d;
        return 1;
    }
    if (!(x1 >= l - 30 && x1 <= l + 0.5f && y0 >= b[1] - 8 && y0 < b[3] - 1 && y1 <= b[3] + 3)) return 0;
    if (x0 >= l - 30) { for (int i = 0; i < 4; i++) q[i].x += d; return 1; }
    float dudx = (q[1].u - q[0].u) / fmaxf(q[1].x - q[0].x, 1e-3f);
    q[1].x += d; q[3].x += d; q[1].u += d * dudx; q[3].u += d * dudx;
    return 1;
}
/* --- the Help line, when the network window is hidden --------------------------------------------------------------
 * The game draws the Help window's line of text (in the big font) letter by letter, only the letters inside its own
 * window, and scrolls a long line in whole-pixel steps (2, 2, 1 ...: uneven, and no smoother at a higher frame rate).
 * With the window widened into the network window's place, hdui draws the line itself:
 *   it learns the whole line as the game shows it (each letter's place in the line, its picture and colour; a new
 *   line when the letters no longer match), from the letters the game draws each frame (lined up at Present);
 *   once it knows the whole line (one of the game's help lines, hdui_help.bin), it draws every letter of it across
 *   the widened window, clipped at both edges, and none of the game's, scrolled by its own clock (help_letter): held
 *   at its start, gliding at an even speed until its end reaches the window's right edge, held, faded out and in
 *   again; a line that fits does not move. */
#define HMAX 256
/* a big-font letter's corner sampled half an HD texel (of 64 a cell) inside its cell: no neighbour shows at its edge */
#define BIG_INSET(vx, g) do { float cu_ = ((g)->u0 + (g)->u1) * 0.5f, cv_ = ((g)->v0 + (g)->v1) * 0.5f; \
    (vx).u = cu_ + ((vx).u - cu_) * (31.5f / 32); (vx).v = cv_ + ((vx).v - cv_) * (31.5f / 32); } while (0)
typedef struct { float off, w, y0, y1, u0, v0, u1, v1; DWORD c; } hglyph_t;
static hglyph_t g_hs[HMAX]; static int g_nhs;   /* the line as learned, by place in it */
static hglyph_t g_hf[HMAX]; static int g_nhf;   /* the letters the game drew this frame (off: their x) */
static unsigned g_hdrawn = ~0u;                  /* the frame the line was drawn by hdui */
static float g_hpos = NAN;                        /* the game's line position (its first letter's x) */
static int g_hleftjump;                          /* frames in a row the line seemed to jump left (believed at 3) */
static float g_relabel_fit;                      /* a reworded label: the right edge it must end inside (0 none) */
static int g_wordspace = 0;                      /* labels: a space where a capital follows a small letter (off, as
                                                  * the setting's default: a replay without settings is the addon's) */
static int g_help_scroll = 1;                    /* the Help line: 1 hdui's own scroll (revamped), 0 the game's (classic) */
static int64_t g_hline_q;                        /* when the line now shown appeared (a counter value: hdui's scroll runs from it) */
static double help_since(void) { return (double)(now_ticks() - g_hline_q) * 1000.0 / (double)g_qpf.QuadPart; }   /* ms since then */
static FILE *g_hlog;                             /* hdui_helplog: what the Help line does, frame by frame */
#define HLOG(...) do { if (g_hlog) { fprintf(g_hlog, "f%u %.1f ", g_frame, now_ms()); fprintf(g_hlog, __VA_ARGS__); fputc('\n', g_hlog); fflush(g_hlog); } } while (0)
static float g_hstart = NAN;                     /* its position at its start */
static int g_habsent;                            /* frames without the line */
/* the game's help lines and the big font's advances (hdui_help.bin, see tools\help_index.py): a line is made whole
 * from the letters the game shows of it (its sheet's cells are in character order: a cell's number + 32 is its code) */
static uint8_t g_hadv[96];                       /* advance of each code 32-127, sheet texels (a cell is 32) */
static char *g_hblob; static const char **g_hline; static uint16_t *g_hlinelen; static int g_nhline;
static int g_hfull;                              /* the line learned is whole (from the help lines) */
static float g_hs_adj[HMAX];                     /* a whole line: each letter's shift from its pen (a turned quote's) */
static int g_hs_bf = -1; static float g_hs_trk;  /* the spacing it was laid out in (big_font(), the extra space) */
static int g_hline_idx = -1;                     /* which of the help lines it is */
static float g_hleft = NAN;                      /* where a line's first letter is when the game shows its start */

static int help_key(const hglyph_t *a, const hglyph_t *b) { return fabsf(a->u0 - b->u0) < 1e-5f && fabsf(a->v0 - b->v0) < 1e-5f && fabsf(a->u1 - b->u1) < 1e-5f; }
/* where the frame's letters sit in the learned line: the line's position (d) and how many letters agree */
static int help_align(float *d) {
    int best = 0; float bd = 0;
    for (int i = 0; i < g_nhs; i++) {
        if (!help_key(&g_hs[i], &g_hf[0])) continue;
        float dd = g_hf[0].off - g_hs[i].off;
        int ok = 0;
        for (int j = 0; j < g_nhf; j++)
            for (int k = 0; k < g_nhs; k++)
                if (fabsf(g_hs[k].off - (g_hf[j].off - dd)) < 0.6f) { ok += help_key(&g_hs[k], &g_hf[j]); break; }
        if (ok > best) { best = ok; bd = dd; }
    }
    *d = bd;
    return best;
}
static void help_learn_at(float d) {
    for (int j = 0; j < g_nhf; j++) {
        float off = g_hf[j].off - d;
        int k = 0, have = 0;
        while (k < g_nhs && g_hs[k].off < off - 0.6f) k++;
        if (k < g_nhs && fabsf(g_hs[k].off - off) < 0.6f) have = 1;
        if (have || g_nhs == HMAX) continue;
        memmove(&g_hs[k + 1], &g_hs[k], (g_nhs - k) * sizeof *g_hs);
        g_hs[k] = g_hf[j]; g_hs[k].off = off; g_nhs++;
    }
}
static int help_code(const hglyph_t *g) {
    int cx = (int)(fminf(g->u0, g->u1) * 64 + 0.5f), cy = (int)(fminf(g->v0, g->v1) * 128 + 0.5f);   /* (2048 x 4096, 32-texel cells; never negative) */
    return cy * 64 + cx + 32;
}
static void help_glyph_for(hglyph_t *g, int code, const hglyph_t *like, float off) {
    int cell = code - 32;
    *g = *like; g->off = off;
    g->u0 = (cell % 64) * 32 / 2048.0f; g->u1 = g->u0 + 32 / 2048.0f;
    g->v0 = (cell / 64) * 32 / 4096.0f; g->v1 = g->v0 + 32 / 4096.0f;
}
static float help_adv(int code, float w) { int a = code >= 32 && code < 128 ? g_hadv[code - 32] : 0; return (a ? a : 14) * w / 32; }
static float big_step(int code, int next, float w);   /* (below: the big font's spacing, the game's or the font's) */
static int big_font(void);
static float big_tracking(void);                 /* (below: chatspacing's extra space) */
/* a whole line's letters placed from its first, each where the spacing in use (chatspacing: the game's or the
 * font's) puts it after the one before; again whenever that spacing changes (help_letter), as a line stays whole
 * while the game shows it */
static void help_relayout(void) {
    float off = 0;
    for (int i = 0; i < g_nhs; i++) {
        g_hs[i].off = off + g_hs_adj[i];
        off += big_step(help_code(&g_hs[i]), i + 1 < g_nhs ? help_code(&g_hs[i + 1]) : ' ', g_hs[i].w);
    }
    g_hs_bf = big_font(); g_hs_trk = big_tracking();
}
/* the line made whole, from the letters the game draws this frame: read (the big font's cells are in character
 * order), found in one of the game's help lines (as a loop, spaces left out: the game's line runs on past its end
 * into its start, so it may show its end and then its start), and that line laid out whole from its first letter,
 * each letter where the font's advances put it, starting where the game starts its lines (hdui's scroll starts over) */
static void help_complete(void) {
    if (g_hfull || !g_nhline || g_nhf < 3) return;
    char seen[HMAX]; int n = 0, first = -1;
    for (int j = 0; j < g_nhf; j++) {             /* (the game draws them left to right) */
        int c = help_code(&g_hf[j]);
        if (c < 32 || c > 126) return;
        if (c == ' ') continue;
        if (first < 0) first = j;
        seen[n++] = (char)c;
    }
    if (n < 3) return;
    static char ns[2 * HMAX]; static int16_t at[2 * HMAX];
    for (int l = 0; l < g_nhline; l++) {
        const char *L = g_hline[l]; int len = g_hlinelen[l], m = 0;
        if (len > HMAX) continue;
        for (int i = 0; i < len; i++) if (L[i] != ' ') { ns[m] = L[i]; at[m] = (int16_t)i; m++; }
        if (n > m || (n < 8 && n != m)) continue;   /* (a few letters could be in many lines: at least 8, or all) */
        for (int i = 0; i < m; i++) { ns[m + i] = ns[i]; at[m + i] = at[i]; }
        int k = -1;
        for (int i = 0; i + n <= 2 * m && k < 0; i++) if (!memcmp(ns + i, seen, n)) k = i;
        if (k < 0) continue;
        const hglyph_t *like = &g_hf[first];
        for (int i = 0; i < len; i++) {
            help_glyph_for(&g_hs[i], (unsigned char)L[i], like, 0);
            g_hs_adj[i] = 0;
            /* the font has one double quote, an opening one (“): one closing a quotation (after a letter, "We are
             * Vana'diel") is that turned half round (”), moved back to where the opening one sits in its cell (its
             * ink: rows 6-13, columns 3-11 of 32) */
            if (L[i] == '"' && i && L[i - 1] != ' ') {
                hglyph_t *g = &g_hs[i]; float t;
                t = g->u0; g->u0 = g->u1; g->u1 = t; t = g->v0; g->v0 = g->v1; g->v1 = t;
                float sy = (g->y1 - g->y0) / 32;
                g_hs_adj[i] = -17 * g->w / 32; g->y0 -= 12 * sy; g->y1 -= 12 * sy;
            }
        }
        g_nhs = len; g_hfull = 1; g_hline_idx = l;
        help_relayout();
        g_hstart = !isnan(g_hleft) ? g_hleft : 135.5f;   /* (where the game starts its lines: 135.5 in its Help window) */
        g_hline_q = now_ticks();
        HLOG("whole: help line %d, %d letters (seen %d, from its letter %d)", l, len, n, at[k]);
        return;
    }
}
/* at Present: line up the frame's letters with the line, learn new ones, note the line's movement */
static void help_frame(void) {
    static unsigned frames, drawn;               /* (how often the line is drawn by hdui: in the log) */
    frames++; if (g_hdrawn == g_frame) drawn++;
    if (frames >= 600) { HLOG("the line drawn by hdui in %u of the last %u frames", drawn, frames); frames = drawn = 0; }
    if (!g_nhf) {
        if (++g_habsent > 30 && g_nhs) { g_nhs = 0; g_hpos = g_hstart = NAN; g_hfull = 0; g_hline_idx = -1; }
        return;
    }
    g_habsent = 0;
    float d = 0;
    /* a whole line: still the same while the letters the game draws are part of its text (where the game puts them
     * does not matter: hdui scrolls it itself; nothing more is learned) */
    if (g_hfull && g_hline_idx >= 0) {
        /* (the game's line is a loop: past its end it runs on into its start, so the letters shown may be its end
         * then its start: matched against the line written twice, spaces left out) */
        char seen[HMAX + 1], line[2 * HMAX + 2]; int n = 0, m = 0;
        for (int j = 0; j < g_nhf && n < HMAX; j++) {   /* (the game draws them left to right) */
            int c = help_code(&g_hf[j]);
            if (c != ' ') seen[n++] = c >= 32 && c < 127 ? (char)c : 1;
        }
        const char *L = g_hline[g_hline_idx]; int len = g_hlinelen[g_hline_idx], same = 0;
        for (int r = 0; r < 2; r++) for (int i = 0; i < len && m < 2 * HMAX; i++) if (L[i] != ' ') line[m++] = L[i];
        for (int k = 0; k + n <= m && !same; k++) same = !memcmp(line + k, seen, n);
        if (same) { g_nhf = 0; return; }
        HLOG("the line's text changed");
    }
    if (g_nhs && !g_hfull && help_align(&d) >= (g_nhf * 3 + 4) / 5) help_learn_at(d);
    else {                                       /* a new line: one learned before, or from scratch */
        HLOG("new line (%d letters this frame; %d known before)", g_nhf, g_nhs);
        g_hline_q = now_ticks();
        g_nhs = 0; g_hpos = g_hstart = NAN; g_hfull = 0; g_hline_idx = -1;
        d = g_hf[0].off;
        help_learn_at(d);
    }
    if (isnan(g_hpos)) {
        g_hpos = d;
        if (isnan(g_hstart)) g_hstart = d;
        HLOG("line at %.1f, %d letters known, start %.1f", d, g_nhs, g_hstart);
    }
    else if (d < g_hpos - 30 && ++g_hleftjump < 3) {
        HLOG("left jump %.1f -> %.1f not yet believed", g_hpos, d);   /* (a frame lined up wrongly: wait and see) */
    }
    else if (fabsf(d - g_hpos) > 0.01f) {         /* the game's line moved (its start: the furthest right it has been) */
        g_hleftjump = 0;
        if (fabsf(d - g_hpos) > 30) HLOG("jump %.1f -> %.1f (start %.1f)", g_hpos, d, g_hstart);
        g_hpos = d;
        if (d > g_hstart) g_hstart = d;
    } else g_hleftjump = 0;
    /* a line shown from its start (the game holds it there a while): where lines start */
    if (g_nhs && fabsf(d - g_hstart) < 0.01f && (isnan(g_hleft) || fabsf(d + g_hs[0].off - g_hleft) < 8)) g_hleft = d + g_hs[0].off;
    help_complete();
    g_nhf = 0;
}
#pragma pack(push, 1)
typedef struct { int16_t cx, cy, cw, ch; uint16_t cp, kind; float base, adv; uint16_t fs[4], is[4]; float ox, oy, sq; uint16_t set, res; } glyph_t;
typedef struct { uint16_t a, b; float v; } kpair_t;
#pragma pack(pop)
/* kinds: a nameplate cell (matched by its exact rectangle), punctuation, a space, a glyph of the small menu font
 * (matched by the rectangle the game draws containing its fill: the game's rectangles vary around a glyph).
 * res flags: 1 match by containment (small font), 2 no cell (punctuation found by codepoint, set 0) */
enum { K_CELL = 0, K_PUNCT = 1, K_SPACE = 2, K_SMALL = 3 };
/* the small font's sets: SET_SMALL + shapes (0 Square Enix's where they are their own, like the tall +; 1 the font's
 * throughout) */
enum { SET_SMALL = 2, SET_TITLE = 4, SET_LABELS = 5, SET_INFO = 6, SET_MACRO = 7 };   /* (4: the window titles' letters, after the two small-font
                                                          * sets; 5: the title screen's button letters; 6: the character list's information) */
#define OWN_SHEET(set) ((set) == SET_LABELS || (set) == SET_INFO || (set) == SET_MACRO)   /* (5, 6, 7: a sheet of their own) */
/* (7: the macro book's buttons, on the labels' sheet at half size, in the menus' own font) */
#define SMALL_SHAPES_GAME(set) ((set) == SET_SMALL)
static glyph_t g_gl[1024]; static int g_ngl;
/* each glyph's ink in its letter layer, in the bottom band of its letters (its baseline up a quarter of the way to its
 * top, where a period sits: italic letters lean, so their ink higher up says little about the gap to one): the first
 * column and one past the last (atlas pixels from its left; l >= r: none), measured as the atlas is loaded */
static int16_t g_inkl[sizeof g_gl / sizeof g_gl[0]], g_inkr[sizeof g_gl / sizeof g_gl[0]];
/* by character (ASCII), for text hdui writes itself (the distance, a window's new title): set 0's cells and its
 * punctuation, and the window titles' letters; -1 none (filled as the glyphs are loaded) */
static int16_t g_s0cell[128], g_s0punct[128], g_titlecp[128];
static int16_t g_cp0[128];                  /* set 0's glyph for an ASCII codepoint (natural punctuation), -1 none */
static int g_cp0_ellipsis = -1;             /* and its ellipsis */
/* controller face buttons in the menu font (make_glyph_atlas.py PROMPTS: codepoint 0xF7A0 + button: A, B, X, Y,
 * cross, circle, square, triangle), in both small-font sets; and which to draw in place of a menu hint's "+" ("+ : Sort",
 * the key for the window's options): its place on the pad (0 bottom, 1 right, 2 left, 3 top; -1 none: the keyboard's),
 * the style (0 Xbox, 1 PlayStation, 2 Switch: Nintendo's letters, placed as on its pad) */
#define PROMPT_CP 0xF7A0
static int16_t g_prompt_gl[2][9];                 /* (8: the Numpad + keycap) */
#define PROMPT_KEY_CP 0xF7B0
static int g_prompt = -1, g_prompt_style, g_prompt_key = 1;   /* key: the keycap for the "+", else the game's "+" */
/* the character creator's "Change View" hint, as the PS2 version drew it (the PC version has none): the camera's
 * button, the right stick pressed (make_glyph_atlas.py VIEW_PROMPTS: 0xF7C0 + style: Xbox's, PlayStation's R3, Switch's),
 * else the keyboard's Numpad 5 (0xF7C8), in both small-font sets [set][style; 3 the key]; on, the controller in use
 * (hdui_viewhint), the frame drawn; and while the key's run is drawn */
#define VIEW_CP 0xF7C0
#define VIEW_KEY_CP 0xF7C8
#define VIEW_KEY_K 1.5f                   /* (the key's size: a hint's times this, as tall as the script's capitals) */
static int16_t g_view_gl[2][4];
static unsigned g_name_frame = ~0u;        /* the character creator's name screen seen ("Press the + Key") */
static int recent(unsigned f) { return f != ~0u && g_frame - f <= 2; }
static int g_view_on = 1, g_view_pad; static unsigned g_view_frame = ~0u; static int g_view_key_run;
static int16_t g_info_cp[128];                    /* set 6's letters by character (the hint's words), -1 none */
static int g_s3plus = -1;                         /* the menu font's "+" (set 3: a cell to stand the key in) */
static int16_t g_smallcp[2][128];                /* the menu font's letters by character (sets 2, 3), -1 none */
/* the colon of a menu hint (drawn after its key): where its ink starts, its baseline, and when (the key is drawn
 * against it, as the frame before) */
static float g_hint_colon_x, g_hint_colon_bl; static unsigned g_hint_colon_frame = ~0u;
/* and its key (drawn before its colon): where it ends and its baseline */
static float g_hint_key_x, g_hint_key_bl; static unsigned g_hint_key_frame = ~0u;
/* the character creator's "Press the + Key to generate a random name.": drawn "Press <key> to ...", the key as a menu
 * hint's. The game draws "+Key" first, then "Press the", then "to": the "+Key" run where the game put it (its left and
 * right, its baseline, the game's space before it), where "Press" ends as drawn and where the key ends (each the frame
 * before, for the runs drawn ahead of it) */
static float g_kp_x0, g_kp_x1, g_kp_bl, g_kp_gap = 4; static unsigned g_kp_frame = ~0u;
static float g_kp_press, g_kp_press_base; static unsigned g_kp_press_frame = ~0u;   /* (and the line's baseline as drawn) */
static float g_kp_end; static unsigned g_kp_end_frame = ~0u;
/* the menus' labels as drawn (this frame and the last): where the game starts each, its baseline and ours, for a
 * hint's key and colon to sit on the middle of the capitals of the label after them ("+ : Sort") */
typedef struct { float x, bl, base; unsigned frame; } hint_label_t;
static hint_label_t g_hlabels[16]; static unsigned g_nhlabel;
static int hint_label_base(float after_x, float bl, float *base) {
    const hint_label_t *best = NULL;
    for (int i = 0; i < 16; i++) {
        const hint_label_t *L = &g_hlabels[i];
        if ((L->frame != g_frame && L->frame + 1 != g_frame) || L->x < after_x - 6 || L->x > after_x + 20 || fabsf(L->bl - bl) > 3) continue;
        if (!best || L->x < best->x || (L->x == best->x && L->frame > best->frame)) best = L;
    }
    if (best) *base = best->base;
    return best != NULL;
}
static const int8_t PROMPT_BUTTON[3][4] = { { 0, 1, 2, 3 }, { 4, 5, 6, 7 }, { 1, 0, 3, 2 } };   /* (style, place) -> button */
static int g_cp0_fslash = -1;               /* and its fraction slash (as bold as its digits) */
static int g_natural;                       /* small font: 0 Square Enix's shapes, 1 the font's own */
static int g_apos[8];                       /* each small-font set's apostrophe, or -1 */
static float g_flat_desc[8];                /* how far below the baseline a flat-bottomed letter's ink goes (h), atlas px */
static kpair_t g_kp[4096]; static int g_nkp;
static IDirect3DTexture8 *g_atlas;          /* our glyph atlas (A8L8): an outline and a fill slot per glyph */
static IDirect3DTexture8 *g_prev;           /* the settings window's damage number preview (hdui_preview) */
#define MAXRUN 96
static float g_aw, g_ah, g_R, g_space;      /* atlas size, atlas px per sheet texel, space advance (texels) */
static int g_on_layout = 1;
/* per glyph set (0 names, 1 damage numbers): spacing 0 the font's (advances, kerning, tracking) or 1 Square Enix's
 * cells; tracking: extra space after every glyph, in sheet texels; size: scale around the baseline */
#define NSETS 5                             /* 2: nameplate text on the menu canvas (party list...), 3: its labels, */
#define STYLE_MENU 2                        /* 4: the big font (the chat log, the Help line: only spacing) */
#define STYLE_LABEL 3
#define STYLE_BIG 4
static int g_sqex[NSETS] = { 0, 0, 1, 1, 1 };
static float g_tracking[NSETS] = { 1.5f, 1.0f, 1.0f, 1.0f, 0.0f };
static float g_size[NSETS] = { 1.0f, 1.0f, 1.0f, 1.0f, 1.0f };
/* The big font's letters as the HD sheet draws them (hdui_bigfont.bin, fonts\bigfont_hd.py), for its own spacing:
 * each cell's pen origin (texels from the cell's left; NAN: not the font's letter) and advance, and its kerning
 * pairs (sorted by cell, then next cell). */
#define BIGCELLS 8192
static float *g_bfo, *g_bfa;                /* origins, advances (NULL: not loaded) */
static float *g_bfl;                        /* lifts: how far each cell's letter is drawn above its place (texels), so a
                                             * tail fits in its cell; its quad is drawn that much lower (NULL: none) */
/* how far a big-font cell (code: its cell + 32) is drawn lower, in the quad's units (h: its height, 32 texels) */
static int g_big_hd;                        /* the big-font letter being drawn is drawn from its HD sheet */
static float big_lift(int code, float h) { int c = code - 32; return g_hdart && g_big_hd && g_bfl && c >= 0 && c < BIGCELLS ? g_bfl[c] * h / 32 : 0; }
typedef struct { uint16_t a, b; float k; } bkern_t;
static bkern_t *g_bfk; static uint32_t g_nbfk;
static int big_font(void) { return g_hdart && g_big_hd && g_bfo && !g_sqex[STYLE_BIG]; }
static float big_tracking(void) { return g_tracking[STYLE_BIG]; }
/* the font's metrics for a cell (code: its cell + 32) */
static int big_known(int code) { int c = code - 32; return g_bfo && c >= 0 && c < BIGCELLS && !isnan(g_bfo[c]); }
static float big_kern(int a, int b) {
    uint32_t lo = 0, hi = g_nbfk, key = (uint32_t)a << 16 | (uint32_t)b;
    while (lo < hi) {
        uint32_t m = (lo + hi) / 2, k = (uint32_t)g_bfk[m].a << 16 | g_bfk[m].b;
        if (k == key) return g_bfk[m].k;
        if (k < key) lo = m + 1; else hi = m;
    }
    return 0;
}
/* from a big-font letter's quad (code: its cell + 32, as help_code) to the next one's, w the quad's width (32
 * texels): the game's advance, or the font's (from the first's pen to the next's, kerning and the extra space
 * included); the game's where either is not the font's letter */
static float big_step(int code, int next, float w) {
    int a = code - 32, b = next - 32;
    if (!big_font() || a < 0 || b < 0 || a >= BIGCELLS || b >= BIGCELLS || isnan(g_bfo[a]) || isnan(g_bfo[b])) return help_adv(code, w);
    return (g_bfo[a] + g_bfa[a] + big_kern(a, b) + g_tracking[STYLE_BIG] - g_bfo[b]) * w / 32;
}
static double g_stats_runs, g_stats_glyphs;

typedef struct { int g; IDirect3DBaseTexture8 *tex; DWORD aref; float bl; vtx_t v[4]; } elem_t;
/* g: glyph index, or -1 for anything else: from the sheet (tex NULL), or an icon with its own texture (held a ref);
 * bl: the glyph's baseline on screen (NAN for spaces and anything without one) */
static elem_t g_run[MAXRUN];
/* the menu buttons (pills) drawn this frame and the last, from their shadows (each piece's nearly black copy, 2 pixels
 * down and right of it): left, top, right, bottom of each pill, its pieces joined; so a label never runs past the end
 * of its button ("MasterLevels" in the font's spacing did) */
#define NPILL 64
static float g_pill[2][NPILL][4]; static int g_npill[2]; static unsigned g_pill_frame[2] = { ~0u, ~0u };
static void note_pill(float x0, float y0, float x1, float y1) {
    int k = g_frame & 1;
    if (g_pill_frame[k] != g_frame) { g_pill_frame[k] = g_frame; g_npill[k] = 0; }
    for (int i = 0; i < g_npill[k]; i++) {
        float *p = g_pill[k][i];
        if (fabsf(p[1] - y0) < 1 && fabsf(p[3] - y1) < 1 && x0 <= p[2] + 1 && x1 >= p[0] - 1) {
            p[0] = fminf(p[0], x0); p[2] = fmaxf(p[2], x1); return;
        }
    }
    if (g_npill[k] < NPILL) { float *p = g_pill[k][g_npill[k]++]; p[0] = x0; p[1] = y0; p[2] = x1; p[3] = y1; }
}
/* the right end of the pill a label at (x, its baseline bl) sits in, for its letters (inside the pill's rounded end),
 * or 0: none */
static float pill_right(float x, float bl) {
    for (int f = 0; f < 2; f++) {
        int k = (g_frame - f) & 1;
        if (g_pill_frame[k] != g_frame - f) continue;
        for (int i = 0; i < g_npill[k]; i++) {
            const float *p = g_pill[k][i];
            if (x >= p[0] - 1 && x <= p[2] && bl >= p[1] && bl <= p[3] + 2) return p[2] - 0.3f * (p[3] - p[1]);
        }
    }
    return 0;
}
/* the chat window's tabs drawn this frame and the last (the body piece of each): left, top, bottom. Their words are the
 * window titles' letters; a word on a tab takes the labels' spacing, from where the game starts it (a title keeps the
 * game's width). The last such words (a tab's number, drawn as a picture, moves with its word's end): */
#define NTAB 32
#define TAB_CLOSE 0.8f
#define TAB_LEAST 2.0f
#define TAB_NUM 0.8f                        /* a tab's number: taken off that much less (the tab darkens to its right: it came out darker than its word) */
#define TAB_OUTLINE 0.15f                   /* the titles' dark outline, on a tab: hardly there (whole, it was a haze round the letters: the words are taken off the tab) */
static float g_tab[2][NTAB][3]; static int g_ntab[2]; static unsigned g_tab_frame[2] = { ~0u, ~0u };
static struct { unsigned frame; float base, game_r, our_r; } g_tabword[NTAB]; static unsigned g_ntabword;
static void note_tab(const vtx_t *q) {
    int k = g_frame & 1;
    if (g_tab_frame[k] != g_frame) { g_tab_frame[k] = g_frame; g_ntab[k] = 0; }
    if (g_ntab[k] < NTAB) { float *p = g_tab[k][g_ntab[k]++]; p[0] = q[0].x; p[1] = q[0].y; p[2] = q[2].y; }
}
static int tab_near(float x, float bl, float reach) {   /* reach: how far from a tab's left, in its heights */
    for (int f = 0; f < 2; f++) {
        int k = (g_frame - f) & 1;
        if (g_tab_frame[k] != g_frame - f) continue;
        for (int i = 0; i < g_ntab[k]; i++) {
            const float *p = g_tab[k][i], h = p[2] - p[1];
            if (x >= p[0] - 1 && x <= p[0] + reach * h && bl >= p[1] && bl <= p[2] + 2) return 1;
        }
    }
    return 0;
}
static int tab_at(float x, float bl) { return tab_near(x, bl, 2); }
/* a menu run's letters are s (spaces aside) */
static int run_says(int n, const char *s) {
    for (int i = 0; i < n; i++, s++) if (!*s || g_run[i].g < 0 || g_gl[g_run[i].g].cp != (unsigned char)*s) return 0;
    return !*s;
}
static int g_run_dir;   /* menus: 1 drawn left to right, -1 right to left (numbers), 0 not known */
static int g_run_sort;                     /* menus: a letter came out of order; sort the run by position */
static vtx_t g_cand[4];                     /* the held quad and its texture (a ref) */
static IDirect3DBaseTexture8 *g_cand_tex;
static DWORD g_cand_aref;                   /* its alpha-test reference: the game sets another one for the font */


static int is_quad(const vtx_t *q) {
    return q[0].y == q[1].y && q[2].y == q[3].y && q[0].x == q[2].x && q[1].x == q[3].x && q[1].x > q[0].x && q[2].y > q[0].y;
}
static int min_i(int a, int b) { return a < b ? a : b; }
static int max_i(int a, int b) { return a > b ? a : b; }
/* the quad's texture rectangle on the sheet, in texels */
static void rect_of(const vtx_t *q, int r[4]) {
    r[0] = (int)lroundf(q[0].u * 256); r[1] = (int)lroundf(q[0].v * 256);
    r[2] = (int)lroundf((q[1].u - q[0].u) * 256); r[3] = (int)lroundf((q[2].v - q[0].v) * 256);
}
/* The game draws the same rectangles frame after frame: what each was found to be is remembered (direct-mapped by
 * rectangle and what was looked for; cleared when the glyph table is loaded) */
typedef struct { int16_t r[4], mode, gi; } gmemo_t;
#define GMEMO 2048
static gmemo_t g_gmemo[GMEMO];
static void gmemo_clear(void) { for (int i = 0; i < GMEMO; i++) g_gmemo[i].mode = -1; }
static gmemo_t *gmemo_slot(const int r[4], int mode) {
    uint32_t h = (uint32_t)r[0] * 73856093u ^ (uint32_t)r[1] * 19349663u ^ (uint32_t)r[2] * 83492791u ^ (uint32_t)r[3] * 2654435761u ^ (uint32_t)mode * 40503u;
    return &g_gmemo[(h ^ (h >> 15)) & (GMEMO - 1)];
}
static int gmemo_hit(const gmemo_t *m, const int r[4], int mode) {
    return m->mode == mode && m->r[0] == r[0] && m->r[1] == r[1] && m->r[2] == r[2] && m->r[3] == r[3];
}
static void gmemo_put(gmemo_t *m, const int r[4], int mode, int gi) {
    for (int i = 0; i < 4; i++) m->r[i] = (int16_t)r[i];
    m->mode = (int16_t)mode; m->gi = (int16_t)gi;
}
/* small: also look for small-font glyphs (menus only) */
static int find_glyph_impl(const int r[4], int small);
static int find_glyph(const vtx_t *q, int small) {
    g_t_lookup++;
    int r[4]; rect_of(q, r);
    int mode = small ? 1 + g_natural : 0;
    gmemo_t *m = gmemo_slot(r, mode);
    if (!gmemo_hit(m, r, mode)) gmemo_put(m, r, mode, find_glyph_impl(r, small));
    return m->gi;
}
static int find_glyph_impl(const int r[4], int small) {
    for (int i = 0; i < g_ngl; i++)                 /* in menus, the period and comma are the small font's */
        if (!g_gl[i].res && !(small && g_gl[i].kind == K_PUNCT) &&
            g_gl[i].cx == r[0] && g_gl[i].cy == r[1] && g_gl[i].cw == r[2] && g_gl[i].ch == r[3]) return i;
    if (!small || r[2] <= 0 || r[3] <= 0) return -1;
    int want = SET_SMALL + g_natural, best = -1, besta = 0;
    for (int i = 0; i < g_ngl; i++) {
        const glyph_t *g = &g_gl[i];
        if (g->kind != K_SMALL || g->set != want) continue;
        int fx = g->cx + 1, fy = g->cy + 1, fw = g->cw - 2, fh = g->ch - 2;   /* the fill: the ink box less its outline */
        /* (and the rectangle about the glyph's width: a letter the game cuts short at a window's edge, a part of its
         * cell, must not be taken for another letter that happens to lie inside it; its height may be the line's,
         * as the comma's is in "3,215"). Of those inside, the largest: an l's rectangle also holds the I beside it
         * on the sheet ("SeIect"), an I's never the taller l. */
        if (r[0] <= fx && r[1] <= fy && fx + fw <= r[0] + r[2] && fy + fh <= r[1] + r[3] && r[2] <= g->cw + 4 && r[3] <= 16 && fw * fh > besta) {
            best = i; besta = fw * fh;
        }
    }
    return best;
}
/* A letter of a title sheet (glyph set set): the game's rectangle covers most of the letter's fill (it often
 * leaves the outline out, and varies from window to window); the one it covers best. */
static int find_title_impl(const int r[4], int set);
static int find_title(const vtx_t *q, int set) {
    g_t_lookup++;
    int r[4]; rect_of(q, r);
    int mode = 8 + set;
    gmemo_t *m = gmemo_slot(r, mode);
    if (!gmemo_hit(m, r, mode)) gmemo_put(m, r, mode, find_title_impl(r, set));
    return m->gi;
}
static int find_title_impl(const int r[4], int set) {
    int best = -1, bestc = 0;
    for (int i = 0; i < g_ngl; i++) {
        const glyph_t *g = &g_gl[i];
        if (g->kind != K_SMALL || g->set != set) continue;
        int fx = g->cx + 1, fy = g->cy + 1, fw = g->cw - 2, fh = g->ch - 2;
        int ox = min_i(r[0] + r[2], fx + fw) - max_i(r[0], fx), oy = min_i(r[1] + r[3], fy + fh) - max_i(r[1], fy);
        if (ox >= fw - 2 && oy >= fh - 2 && ox > 0 && oy > 0 && ox * oy > bestc) { bestc = ox * oy; best = i; }
    }
    return best;
}
/* where a glyph's baseline is on screen, from its quad (cells and small-font glyphs; NAN for anything else) */
static float baseline_of(int gi, const vtx_t *q) {
    if (gi < 0 || (g_gl[gi].kind != K_CELL && g_gl[gi].kind != K_SMALL)) return NAN;
    int r[4]; rect_of(q, r);
    return q[0].y + (g_gl[gi].cy - r[1] + g_gl[gi].base) * (q[2].y - q[0].y) / r[3];
}
/* names and menu text one family, damage numbers another: a run never mixes them */
static int family(int gi) { return g_gl[gi].set == 1; }
/* Does this glyph quad continue the menu text collected so far? The game draws menu text with cells overlapping a
 * pixel, leaves a few pixels for a space it does not draw, and draws numbers from the right. Returns 1 (to the
 * right of the last glyph), -1 (to its left: drawn right to left), 0 (not the same text). */
/* The macro palette's buttons (and the macro book's): each a tile, the bars sheet's 32x32 cell at its lower right
 * drawn stretched, its name and "Alt 1" inside it. Noted as the game draws them (this frame's, else the last's), so
 * a name's letters are one run per button (the gap between two buttons' names is about a space: they read as one
 * line, and laid out as one their letters drift across buttons) and fit inside their own tile. */
#define MTILES 128
static float g_mtile[MTILES][4]; static unsigned g_mtile_frame[MTILES]; static int g_nmtile;
static void note_mtile(const vtx_t *q) {
    float *t = g_mtile[g_nmtile % MTILES];
    t[0] = fminf(q[0].x, q[1].x); t[1] = fminf(q[0].y, q[2].y); t[2] = fmaxf(q[0].x, q[1].x); t[3] = fmaxf(q[0].y, q[2].y);
    g_mtile_frame[g_nmtile % MTILES] = g_frame; g_nmtile++;
}
/* the tile a point is in, or -1 */
static int mtile_at(float x, float y) {
    for (int i = 0; i < MTILES && i < g_nmtile; i++)
        if (g_mtile_frame[i] + 1 >= g_frame && x >= g_mtile[i][0] && x < g_mtile[i][2] && y >= g_mtile[i][1] && y < g_mtile[i][3]) return i;
    return -1;
}
static int same_mtile(const vtx_t *a, const vtx_t *b) {
    int ta = mtile_at(a[0].x + 0.5f, (a[0].y + a[2].y) * 0.5f), tb = mtile_at(b[0].x + 0.5f, (b[0].y + b[2].y) * 0.5f);
    return ta < 0 || tb < 0 || ta == tb;
}

static int menu_next(const elem_t *last, const vtx_t *q, int gi, float bl) {
    if (q[0].c != last->v[0].c || fabsf(q[0].z - last->v[0].z) > 1e-5f) return 0;
    if (gi >= 0 && g_gl[gi].set == SET_MACRO && !same_mtile(last->v, q)) return 0;   /* (another button's name) */
    if (gi < 0 || last->g < 0)                              /* something not in the tables: only exactly after */
        return g_run_dir >= 0 && fabsf(q[0].x - last->v[1].x) < 0.05f && fabsf(q[0].y - last->v[0].y) < 0.05f;
    if (family(gi) != family(last->g)) return 0;
    /* the same baseline, give or take the pixel the game's rectangles vary by (lines are a glyph height apart) */
    float h = fmaxf(q[2].y - q[0].y, last->v[2].y - last->v[0].y);
    /* (between two of the names' cells, which agree to half a pixel on a line, a smaller step is another field: the
     * auction house's date, 2 pixels lower, and the seller's name straight after it) */
    float tol = g_gl[gi].kind == K_CELL && g_gl[last->g].kind == K_CELL ? fminf(0.25f * h, 1.5f) : 0.25f * h;
    if (!isnan(bl) && !isnan(last->bl)) { if (fabsf(bl - last->bl) > tol) return 0; }
    else if (q[0].y > last->v[2].y || q[2].y < last->v[0].y) return 0;   /* a space: on the same line at least */
    /* long button labels are squeezed: letters overlap by up to a third of their height */
    float lo = -0.4f * h, hi = 0.45f * h;
    float fwd = q[0].x - last->v[1].x, rev = last->v[0].x - q[1].x;
    if (g_run_dir >= 0 && fwd >= lo && fwd <= hi) return 1;
    if (g_run_dir <= 0 && rev >= lo && rev <= hi) return -1;
    return 0;
}
static float kern(uint16_t a, uint16_t b) {
    for (int i = 0; i < g_nkp; i++) if (g_kp[i].a == a && g_kp[i].b == b) return g_kp[i].v;
    return 0;
}
/* quads as triangle lists, so a whole layer of a name is one draw */
typedef struct { vtx_t v[MAXRUN * 6]; int n; } batch_t;
static batch_t g_batch;
static float g_skew;                        /* glyphs leaned further: the top moved right by this much of the height */
static void add_quad(batch_t *b, float x0, float y0, float x1, float y1, float u0, float v0, float u1, float v1, const vtx_t *src) {
    if (b->n + 6 > MAXRUN * 6) return;
    float sk = g_skew * (y1 - y0) * 0.5f;
    vtx_t tl = { x0 + sk, y0, src->z, src->rhw, src->c, u0, v0 }, tr = { x1 + sk, y0, src->z, src->rhw, src->c, u1, v0 };
    vtx_t bl = { x0 - sk, y1, src->z, src->rhw, src->c, u0, v1 }, br = { x1 - sk, y1, src->z, src->rhw, src->c, u1, v1 };
    vtx_t *o = &b->v[b->n];
    o[0] = tl; o[1] = tr; o[2] = bl; o[3] = tr; o[4] = br; o[5] = bl;
    b->n += 6;
}
/* --- damage numbers drawn last in the scene ---------------------------------------------------------------------
 * The game draws the damage numbers before the names, so a name drawn after a number covers it where they meet. A
 * damage number's draws are kept (their vertices and the states they are drawn with) and made when the scene ends:
 * at the next render-target change, EndScene or Present. */
static const D3DRENDERSTATETYPE DEF_RS[] = { D3DRS_ZENABLE, D3DRS_ZWRITEENABLE, D3DRS_ZFUNC, D3DRS_ALPHABLENDENABLE, D3DRS_SRCBLEND,
    D3DRS_DESTBLEND, D3DRS_ALPHATESTENABLE, D3DRS_ALPHAREF, D3DRS_ALPHAFUNC, D3DRS_CULLMODE, D3DRS_FOGENABLE };
static const D3DTEXTURESTAGESTATETYPE DEF_TSS[] = { D3DTSS_COLOROP, D3DTSS_COLORARG1, D3DTSS_COLORARG2, D3DTSS_ALPHAOP, D3DTSS_ALPHAARG1,
    D3DTSS_ALPHAARG2, D3DTSS_MINFILTER, D3DTSS_MAGFILTER, D3DTSS_MIPFILTER, D3DTSS_ADDRESSU, D3DTSS_ADDRESSV };
#define NDEF_RS (sizeof DEF_RS / sizeof DEF_RS[0])
#define NDEF_TSS (sizeof DEF_TSS / sizeof DEF_TSS[0])
typedef struct { int first, n; DWORD rs[NDEF_RS], tss[NDEF_TSS], tss1[2], fvf; } dgroup_t;
#define DEF_V 6144
static vtx_t g_dv[DEF_V];
static dgroup_t g_dg[96];
static int g_ndv, g_ndg, g_defer;           /* g_defer: the run being drawn is a damage number */
static void states_get(IDirect3DDevice8 *d, dgroup_t *g) {
    for (unsigned i = 0; i < NDEF_RS; i++) IDirect3DDevice8_GetRenderState(d, DEF_RS[i], &g->rs[i]);
    for (unsigned i = 0; i < NDEF_TSS; i++) IDirect3DDevice8_GetTextureStageState(d, 0, DEF_TSS[i], &g->tss[i]);
    IDirect3DDevice8_GetTextureStageState(d, 1, D3DTSS_COLOROP, &g->tss1[0]);
    IDirect3DDevice8_GetTextureStageState(d, 1, D3DTSS_ALPHAOP, &g->tss1[1]);
    IDirect3DDevice8_GetVertexShader(d, &g->fvf);
}
static void states_set(IDirect3DDevice8 *d, const dgroup_t *g) {
    for (unsigned i = 0; i < NDEF_RS; i++) ORIG(SetRS_t, V_SETRS)(d, DEF_RS[i], g->rs[i]);
    for (unsigned i = 0; i < NDEF_TSS; i++) ORIG(SetTSS_t, V_SETTSS)(d, 0, DEF_TSS[i], g->tss[i]);
    ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_COLOROP, g->tss1[0]);
    ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_ALPHAOP, g->tss1[1]);
    ORIG(SetVS_t, V_SETVS)(d, g->fvf);
}
static int defer_batch(IDirect3DDevice8 *d, const batch_t *b) {
    if (g_ndg == (int)(sizeof g_dg / sizeof g_dg[0]) || g_ndv + b->n > DEF_V) return 0;   /* full: drawn now */
    dgroup_t *g = &g_dg[g_ndg++];
    g->first = g_ndv; g->n = b->n;
    memcpy(&g_dv[g_ndv], b->v, b->n * sizeof(vtx_t)); g_ndv += b->n;
    states_get(d, g);
    return 1;
}
static void defer_draw(IDirect3DDevice8 *d) {
    if (!g_ndg) return;
    dgroup_t now; states_get(d, &now);
    ORIG(SetTex_t, V_SETTEX)(d, 0, (IDirect3DBaseTexture8 *)g_atlas);
    /* (drawn after the names, a number is still behind a name nearer the camera than its target: the names write
     * depth. So it is drawn over everything, unless names are kept behind walls as in the game (top 0), where it
     * keeps the game's depth test) */
    for (int i = 0; i < g_ndg; i++) {
        states_set(d, &g_dg[i]);
        ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_COLOROP, D3DTOP_DISABLE);   /* (stage 1 off, as in flush) */
        ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_ALPHAOP, D3DTOP_DISABLE);
        if (g_on_top) ORIG(SetRS_t, V_SETRS)(d, D3DRS_ZFUNC, D3DCMP_ALWAYS);
        ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLELIST, g_dg[i].n / 3, &g_dv[g_dg[i].first], sizeof(vtx_t));
    }
    states_set(d, &now);
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    g_ndg = g_ndv = 0;
}
static void draw_batch(IDirect3DDevice8 *d, batch_t *b) {
    if (!b->n) return;
    if (g_on_top == 1 && !g_canvas_pass && nudge(d, (uint8_t *)b->v, b->n, sizeof(vtx_t))) g_stats_nudged++;
    if (!(g_defer && g_atlas && defer_batch(d, b))) ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLELIST, b->n / 3, b->v, sizeof(vtx_t));
    b->n = 0;
}
static void draw_quad(IDirect3DDevice8 *d, float x0, float y0, float x1, float y1, float u0, float v0, float u1, float v1, const vtx_t *src) {
    batch_t *b = &g_batch;                              /* (never called with a batch pending) */
    b->n = 0;
    add_quad(b, x0, y0, x1, y1, u0, v0, u1, v1, src);
    draw_batch(d, b);
}

/* draw a quad of another texture with the alpha-test reference it was drawn with */
static void draw_icon(IDirect3DDevice8 *d, IDirect3DBaseTexture8 *tex, DWORD aref, const vtx_t *q, float dx, int nudged) {
    DWORD cur = rs(d, D3DRS_ALPHAREF);
    if (cur != aref) ORIG(SetRS_t, V_SETRS)(d, D3DRS_ALPHAREF, aref);
    /* (in the scene, beside a name: its HD picture, smoothly filtered; a sheet of letters is not one) */
    IDirect3DBaseTexture8 *hd = g_on_swap && g_hdart && !g_canvas_pass ? replacement(tex) : NULL;
    if (hd && g_repl_idx >= 0 && g_repl[g_repl_idx].text >= 0) hd = NULL;
    static const D3DTEXTURESTAGESTATETYPE ft[3] = { D3DTSS_MINFILTER, D3DTSS_MAGFILTER, D3DTSS_MIPFILTER };
    DWORD was[3] = { 0 };
    if (hd) for (int i = 0; i < 3; i++) { was[i] = tss(d, ft[i]); ORIG(SetTSS_t, V_SETTSS)(d, 0, ft[i], D3DTEXF_LINEAR); }
    ORIG(SetTex_t, V_SETTEX)(d, 0, hd ? hd : tex);
    if (nudged) draw_quad(d, q[0].x + dx, q[0].y, q[1].x + dx, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q);
    else ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, q, sizeof(vtx_t));
    if (hd) for (int i = 0; i < 3; i++) ORIG(SetTSS_t, V_SETTSS)(d, 0, ft[i], was[i]);
    if (cur != aref) ORIG(SetRS_t, V_SETRS)(d, D3DRS_ALPHAREF, cur);
}

static void emit_cand(IDirect3DDevice8 *d) {
    g_have_cand = 0; g_in_flush = 1;
    draw_icon(d, g_cand_tex, g_cand_aref, g_cand, 0, 0);
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    rel(g_cand_tex); g_cand_tex = NULL;
    g_in_flush = 0;
}
/* States the game changes while a run of glyphs is held. Around every menu glyph the game turns alpha blending off
 * and on again and changes the texture addressing, then sets them back before the next glyph; so a change only
 * ends a run if the state is still different when the next glyph comes. Until then it is noted, and a run is
 * always drawn under the states it was collected with (they are put back for the draw, then the game's again). */
typedef struct { char kind; DWORD a, b, old, now; } pend_t;
#define MAXPEND 48
static pend_t g_pend[MAXPEND];
static int g_npend;
static void pend_apply(IDirect3DDevice8 *d, int now) {
    for (int i = 0; i < g_npend; i++) {
        const pend_t *p = &g_pend[i];
        DWORD v = now ? p->now : p->old;
        if (p->kind == 'R') ORIG(SetRS_t, V_SETRS)(d, (D3DRENDERSTATETYPE)p->a, v);
        else if (p->kind == 'S') ORIG(SetTSS_t, V_SETTSS)(d, p->a, (D3DTEXTURESTAGESTATETYPE)p->b, v);
        else ORIG(SetVS_t, V_SETVS)(d, v);
    }
}
/* note a change; 0 when there is no room (then the run is drawn now) */
static int pend_note(char kind, DWORD a, DWORD b, DWORD old, DWORD v) {
    for (int i = 0; i < g_npend; i++)
        if (g_pend[i].kind == kind && g_pend[i].a == a && g_pend[i].b == b) { g_pend[i].now = v; return 1; }
    if (g_npend == MAXPEND) return 0;
    g_pend[g_npend++] = (pend_t){ kind, a, b, old, v };
    return 1;
}
/* every noted state is back to what it was: the run goes on */
static int pend_settled(char *why, size_t n) {
    for (int i = 0; i < g_npend; i++)
        if (g_pend[i].old != g_pend[i].now) {
            if (!(g_log || g_cap)) { snprintf(why, n, "a change of state"); return 0; }   /* (written out only to be shown) */
            snprintf(why, n, "%s %lu%s: %lu -> %lu (since the last glyph)", g_pend[i].kind == 'R' ? "render state" : g_pend[i].kind == 'S' ? "stage state" : "vertex format",
                     (unsigned long)(g_pend[i].kind == 'S' ? g_pend[i].b : g_pend[i].a), g_pend[i].kind == 'S' ? " (stage 0)" : "", (unsigned long)g_pend[i].old, (unsigned long)g_pend[i].now);
            return 0;
        }
    return 1;
}
static void sync(IDirect3DDevice8 *d) {
    char tmp[8];
    int restore = g_npend && !pend_settled(tmp, sizeof tmp);
    if (restore) pend_apply(d, 0);              /* the held run's own states */
    if (g_have_cand) emit_cand(d);
    if (g_nrun) flush(d);
    if (restore) pend_apply(d, 1);              /* and the game's again */
    g_npend = 0;
}
static void release_run(int n) {
    for (int i = 0; i < n; i++) if (g_run[i].tex) { rel(g_run[i].tex); g_run[i].tex = NULL; }
}

/* The names the settings hide (Names shown: the addon sends the names of the players or NPCs to hide, or all), by
 * their text: a hash set of up to NHIDE / 2 names (a longer list: the rest shown) */
#define NHIDE 4096
static char g_hide[NHIDE][32];
static int g_hide_n, g_hide_all;
static uint32_t name_hash(const char *s) { uint32_t h = 2166136261u; while (*s) h = (h ^ (uint8_t)*s++) * 16777619u; return h; }
static int name_hidden(const char *s) {
    if (g_hide_all) return 1;
    if (!g_hide_n || !*s) return 0;
    for (uint32_t i = name_hash(s) & (NHIDE - 1); g_hide[i][0]; i = (i + 1) & (NHIDE - 1)) if (!strcmp(g_hide[i], s)) return 1;
    return 0;
}

/* An icon beside a name, its size: the name's (hdui_style) times its own (1: the game's beside the game's name) */
static float g_icon_size = 1.0f;
EXPORT void hdui_iconsize(float size) { if (size > 0.1f && size < 10) g_icon_size = size; }

/* A name or number in the scene: cells side by side, one scale; laid out again centred where the game put it.
 * Fills px (pens on screen), es/ey (scale, screen px per texel) and gd (glyph to draw); returns the baseline. */
static float layout_scene(int n, int ref, float *px, float *es, float *ey, int *gd) {
    const glyph_t *rg = &g_gl[g_run[ref].g];
    const vtx_t *rq = g_run[ref].v;
    int set = rg->set < STYLE_MENU ? rg->set : 0;
    int sqex = g_sqex[set];
    float tracking = g_tracking[set];
    float sx = (rq[1].x - rq[0].x) / rg->cw, sy = (rq[2].y - rq[0].y) / rg->ch;
    float base = rq[0].y + rg->base * sy;     /* the game's baseline stays; a bigger name grows upward */
    if (g_true_shape) sx = sy;                /* (the game draws them a little narrow: about 6% at 16:9) */
    sx *= g_size[set]; sy *= g_size[set];
    float pen = 0, trail = 0, pens[MAXRUN];
    int prev = -1;
    for (int i = 0; i < n; i++) {
        const elem_t *e = &g_run[i];
        gd[i] = e->g; es[i] = sx; ey[i] = sy;
        if (e->g < 0) { pens[i] = pen; pen += (e->v[1].x - e->v[0].x) * (e->tex ? g_size[set] * g_icon_size : 1) / sx; prev = -1; trail = 0; continue; }
        const glyph_t *g = &g_gl[e->g];
        if (sqex) {                         /* Square Enix's cell widths, punctuation's too (centred in its cell) */
            if (g->kind == K_CELL) { pens[i] = pen + g->sq; pen += g->cw; }
            /* (a period, comma, apostrophe or hyphen from the small font: the game's cell, as wide as it draws it;
             * with the font's width and room either side, a name with one was wider than the game's, and centred,
             * its letters before it left of their cells and those after right: "Y u r u g u -Homurugu") */
            else if (g->kind == K_PUNCT) { pens[i] = pen + (g->cw - g->adv) * 0.5f; pen += g->cw; }
            else { pens[i] = pen; pen += g->cw; }
            continue;
        }
        if (g->kind == K_SPACE) { pens[i] = pen; pen += g_space + tracking; prev = -1; trail = tracking; continue; }
        if (prev >= 0) pen += kern((uint16_t)prev, g->cp);
        pens[i] = pen; pen += g->adv + tracking; prev = g->cp; trail = tracking;
    }
    float total = pen - trail;
    float start = (g_run[0].v[0].x + g_run[n - 1].v[1].x) * 0.5f - total * sx * 0.5f;
    for (int i = 0; i < n; i++) px[i] = start + pens[i] * sx;
    /* in Square Enix's spacing a hyphen between two letters ("Yurugu-Homurugu") sits in the middle of the room
     * between their ink, as the game's long dash fills it (placed as punctuation, it sat against the letter after) */
    const float k = 1.0f / g_R;
    for (int i = 1; sqex && i + 1 < n; i++) {
        if (gd[i] < 0 || gd[i - 1] < 0 || gd[i + 1] < 0 || g_gl[gd[i]].kind != K_PUNCT || g_gl[gd[i]].cp != '-') continue;
        const glyph_t *A = &g_gl[gd[i - 1]], *G = &g_gl[gd[i]], *B = &g_gl[gd[i + 1]];
        if (A->kind == K_SPACE || B->kind == K_SPACE) continue;
        float ar = px[i - 1] - A->ox * k * es[i - 1] + A->fs[2] * k * es[i - 1];      /* right of the one before */
        float bl = px[i + 1] - B->ox * k * es[i + 1];                                 /* left of the one after */
        px[i] = (ar + bl) * 0.5f - G->fs[2] * k * es[i] * 0.5f + G->ox * k * es[i];
    }
    return base;
}

/* the small font's own glyph for the + / and dash in Square Enix's shapes (kept even beside nameplate digits) */
static int game_symbol(const glyph_t *g) {
    return g->kind == K_SMALL && SMALL_SHAPES_GAME(g->set) && (g->cp == '+' || g->cp == '-' || g->cp == '/');
}
/* the screen x of a small-font glyph's ink box left edge (its pen), from its quad */
static float ink_left(const elem_t *e) {
    int r[4]; rect_of(e->v, r);
    return e->v[0].x + (g_gl[e->g].cx - r[0]) * (e->v[1].x - e->v[0].x) / r[2];
}

/* a set's capital H (its capitals' middle, for what is centred on a line of it), or -1 */
static int cap_glyph(int set) {
    for (int j = 0; j < g_ngl; j++) if (g_gl[j].set == set && g_gl[j].kind == K_SMALL && g_gl[j].cp == 'H') return j;
    return -1;
}
/* set 0's stand-in for a small-font punctuation mark beside nameplate text (its own font), or -1 */
static int stand_in(const glyph_t *g) {
    if (g->kind != K_SMALL || game_symbol(g)) return -1;
    if (g->cp < 128) return ispunct(g->cp) ? g_cp0[g->cp] : -1;
    return g->cp == 0x2026 ? g_cp0_ellipsis : -1;
}

/* Text on the menu canvas: each glyph at its own scale (the game draws the small font at one screen pixel per
 * texel, nameplate cells at about half), on the line's baseline. A line is made of stretches of the bold label font
 * (the small font) and stretches of nameplate text (cells, and the punctuation drawn beside them in the nameplate
 * font); each follows its own setting (labelspacing, menuspacing):
 *   Square Enix's spacing: nameplate glyphs stay where the game put them (numbers line up in their columns); a word
 *   of the label font is laid out by the font (advances, kerning) and fitted into exactly the width the game gave it.
 *   The font's spacing: laid out by the font from where the game started the stretch, plus the extra space; a
 *   stretch never runs into the one before it; a number the game drew from the right keeps its right edge; a label
 *   grows at most a tenth past its room (so it stays in its button).
 * The gaps the game left for spaces it does not draw are kept. */
/* A label the game draws in two runs ("Linkshell", then "2" a few pixels after it, each with its shadow): the second
 * moves with the first's right edge as laid out, keeping the game's gap. The last few label runs of this frame, by
 * colour (a shadow follows a shadow): */
typedef struct { DWORD c; unsigned frame; float base, game_l, game_r, our_r; } follow_t;
#define NFOLLOW 64
static follow_t g_follow[NFOLLOW];
static unsigned g_followi;
/* The software keyboard's accented letters: the game draws the letter, then its accent from a cell of its own, over
 * it. Drawn here as the one precomposed character instead (à, é, ñ: the font's own, found by codepoint in set 7): the
 * accent's quad is dropped and the letter before it noted (where it is), so its layout draws the precomposed glyph in
 * the letter's place and at its scale. */
static struct { float x, y; int gi; } g_comp[64]; static int g_ncomp;   /* (each key twice: its shadow and itself) */
static int composed(int base_cp, int accent) {          /* accent: 0 grave, 1 acute, 2 circumflex, 3 diaeresis, 4 tilde */
    static const char *bases = "aeiounc";
    static const uint16_t table[7][5] = {
        { 0xE0, 0xE1, 0xE2, 0xE4, 0xE3 }, { 0xE8, 0xE9, 0xEA, 0xEB, 0 }, { 0xEC, 0xED, 0xEE, 0xEF, 0 },
        { 0xF2, 0xF3, 0xF4, 0xF6, 0xF5 }, { 0xF9, 0xFA, 0xFB, 0xFC, 0 }, { 0, 0, 0, 0, 0xF1 }, { 0, 0, 0, 0, 0 } };
    if (base_cp == 0x131) base_cp = 'i';                    /* (the dotless i under ì í î ï) */
    const char *p = base_cp > 0 && base_cp < 128 ? strchr(bases, base_cp) : NULL;
    if (!p || accent < 0 || accent > 4) return -1;
    int cp = table[p - bases][accent];
    if (!cp) return -1;
    static int16_t cache[0x100]; static int filled;
    if (!filled) { for (int i = 0; i < 0x100; i++) cache[i] = -1; filled = 1; }
    if (cache[cp] == -1) {
        cache[cp] = -2;
        for (int i = 0; i < g_ngl; i++) if (g_gl[i].set == SET_MACRO && g_gl[i].cp == cp) { cache[cp] = (int16_t)i; break; }
    }
    return cache[cp] >= 0 ? cache[cp] : -1;
}
/* an accent's quad on the keyboard sheet (texels 212-244, rows 207-210): which accent, or -1. (Its coordinates may be
 * in the label sheet's texels, twice the keyboard sheet's: set 7 is measured there) */
static int accent_of(const vtx_t *q) {
    float u0 = fminf(q[0].u, q[1].u) * 256, v0 = fminf(q[0].v, q[2].v) * 256, v1 = fmaxf(q[0].v, q[2].v) * 256;
    if (v0 > 300) { u0 *= 0.5f; v0 *= 0.5f; v1 *= 0.5f; }
    if (fabsf(v0 - 207) > 0.05f || v1 > 210.05f) return -1;
    if (fabsf(u0 - 212) < 0.05f) return q[0].u > q[1].u ? 0 : 1;   /* (the grave: the acute's cell, mirrored) */
    if (fabsf(u0 - 219) < 0.05f) return 2;
    if (fabsf(u0 - 229) < 0.05f) return 3;
    if (fabsf(u0 - 238) < 0.05f) return 4;
    return -1;
}

static float layout_menu(int n, int ref, float *px, float *es, float *ey, int *gd) {
    float size = g_size[STYLE_MENU];
    const elem_t *re = &g_run[ref];
    int rr[4]; rect_of(re->v, rr);
    float rsx = (re->v[1].x - re->v[0].x) / rr[2], rsy = (re->v[2].y - re->v[0].y) / rr[3];
    float base = re->bl, k = 1.0f / g_R;
    int named = 0;
    for (int i = 0; i < n; i++) if (g_run[i].g >= 0 && g_gl[g_run[i].g].kind == K_CELL) named = 1;
    float adv[MAXRUN], kn[MAXRUN], gap[MAXRUN], tpx[MAXRUN];
    float ell_shift = 0;                     /* (an ellipsis's gap closed: the run centred again, see the end) */
    int small[MAXRUN] = { 0 };                                  /* a label-font glyph drawn as itself */
    for (int i = 0; i < n; i++) {
        const elem_t *e = &g_run[i];
        const vtx_t *q = e->v;
        gap[i] = i && q[0].x - g_run[i - 1].v[1].x > 1.0f ? q[0].x - g_run[i - 1].v[1].x : 0;   /* an undrawn space */
        kn[i] = 0; small[i] = 0; tpx[i] = 0;
        if (e->g < 0) { gd[i] = -1; es[i] = ey[i] = 1; adv[i] = q[1].x - q[0].x; continue; }
        const glyph_t *g = &g_gl[e->g];
        int r[4]; rect_of(q, r);
        float sx = (q[1].x - q[0].x) / r[2], sy = (q[2].y - q[0].y) / r[3];
        int dg = e->g, si = named ? stand_in(g) : -1;
        if (si >= 0) dg = si;
        for (int c = 0; c < g_ncomp; c++)               /* (a keyboard letter with its accent: the precomposed one) */
            if (fabsf(g_comp[c].x - q[0].x) < 0.01f && fabsf(g_comp[c].y - q[0].y) < 0.01f) dg = g_comp[c].gi;
        /* a capital I between small letters ("SeIect Character" in the title screen's config): the game's own I
         * and l look alike, so it draws one for the other; in the font they do not: the l */
        if (g->cp == 'I' && i && i + 1 < n && g_run[i - 1].g >= 0 && g_run[i + 1].g >= 0 &&
            g_gl[g_run[i - 1].g].cp < 128 && islower(g_gl[g_run[i - 1].g].cp) && g_gl[g_run[i + 1].g].cp < 128 && islower(g_gl[g_run[i + 1].g].cp))
            for (int k2 = 0; k2 < g_ngl; k2++) if (g_gl[k2].set == g->set && g_gl[k2].cp == 'l' && g_gl[k2].kind == g->kind) { dg = k2; break; }
        if (si >= 0 && g->cp == 0x2026) gap[i] = 0;      /* a shortened name's ellipsis meets its last letter */
        /* and in the menus' text ("Downloading data…"): the game leaves its narrow word gap (2 pixels) before it,
         * which in HD letters reads as a space ("data …"); against the letter, as the ellipsis is set in type */
        if (si < 0 && g->cp == 0x2026 && gap[i] > 0 && gap[i] <= 3.0f * sx && i && g_run[i - 1].g >= 0 &&
            g_gl[g_run[i - 1].g].cp < 128 && isalnum(g_gl[g_run[i - 1].g].cp)) { ell_shift += gap[i]; gap[i] = 0; }
        const glyph_t *G = &g_gl[dg];
        float s = si < 0 ? sx : rsx, t = si < 0 ? sy : rsy;   /* a stand-in from set 0: the cells' scale */
        gd[i] = dg; es[i] = s * size; ey[i] = t * size;
        if (OWN_SHEET(G->set)) es[i] = ey[i];        /* (the title screen's letters: the game squeezes each its own
                                                         * amount across, never down; ours at their height's scale) */
        small[i] = si < 0 && g->kind == K_SMALL;
        adv[i] = G->kind == K_SPACE ? g_space * rsx : G->adv * es[i];
        /* extra space, in nameplate texels; a small-font texel is about twice one on screen */
        int st = small[i] ? STYLE_LABEL : STYLE_MENU;
        tpx[i] = g_sqex[st] || G->set == SET_TITLE ? 0 : g_tracking[st] * (small[i] ? 0.5f * sx : rsx);   /* (titles: no label spacing) */
        /* a long label squeezed to fit its button has no gap between words ("MasterLevels"): the game's pixel
         * letters only look apart. A capital after a small letter starts a word: give it a space (unless turned
         * off: /hdui wordspace off) */
        if (g_wordspace && small[i] && i && small[i - 1] && !gap[i] && G->cp < 128 && isupper(G->cp) && g_gl[gd[i - 1]].cp < 128 && islower(g_gl[gd[i - 1]].cp))
            gap[i] = 0.3f * (g->ch - 2) * sx;
        /* a letter straight before a digit in the names' font ("S183" in the network window: the game's S cell has
         * room after it): a small space, so it reads as the game's "S 183" */
        if (!small[i] && i && !gap[i] && g->kind == K_CELL && g_run[i - 1].g >= 0 && g_gl[gd[i - 1]].kind == K_CELL &&
            G->cp < 128 && isdigit(G->cp) && g_gl[gd[i - 1]].cp < 128 && isalpha(g_gl[gd[i - 1]].cp))
            gap[i] = 0.32f * g->ch * sy;
        /* a digit straight after a period ("ver.30261006" on the title screen): the leaning digit's foot met the
         * period; a little room */
        if (i && !gap[i] && g_run[i - 1].g >= 0 && gd[i - 1] >= 0 && g_gl[gd[i - 1]].cp == '.' && G->cp < 128 && isdigit(G->cp) && G->set == 0)
            gap[i] = 0.2f * (q[2].y - q[0].y);
        /* a word after one in capitals, run together by the game ("NEXTLevel"): a capital after two capitals and
         * before a small letter starts it */
        if (!small[i] && i >= 2 && i + 1 < n && !gap[i] && g->kind == K_CELL && G->cp < 128 && isupper(G->cp) &&
            g_run[i - 1].g >= 0 && g_run[i - 2].g >= 0 && g_run[i + 1].g >= 0) {
            int a = g_gl[g_run[i - 2].g].cp, b = g_gl[g_run[i - 1].g].cp, c = g_gl[g_run[i + 1].g].cp;
            if (a < 128 && b < 128 && c < 128 && isupper(a) && isupper(b) && islower(c)) gap[i] = 0.32f * g->ch * sy;
        }
        if (i && g_run[i - 1].g >= 0 && !gap[i]) {        /* kerning (the nameplate font's, for both fonts) */
            const glyph_t *P = &g_gl[gd[i - 1]];
            if (P->kind != K_SPACE && G->kind != K_SPACE)
                kn[i] = kern(P->cp, G->cp) * (small[i] ? 0.47f * sx : rsx);
        }
    }
    /* A label reworded: the character list's "+ : Settings Management" (too long for its window: it was squeezed
     * and stuck out) reads "Manage Settings". Its letters are the run's own, rewritten (the font's glyphs for the new
     * text), a word's space before the second word, the letters left over not drawn. */
    {
        static const struct { const char *from, *to; } RELABEL[] = { { "SettingsManagement", "Manage Settings" } };
        char t[MAXRUN + 1]; int k = 0, at = -1;
        for (int i = 0; i < n; i++) { int c = gd[i] >= 0 && g_gl[gd[i]].cp < 128 ? g_gl[gd[i]].cp : '?'; t[k++] = (char)c; }
        t[k] = 0;
        for (int r = 0; r < (int)(sizeof RELABEL / sizeof RELABEL[0]); r++) {
            const char *p = strstr(t, RELABEL[r].from);
            if (!p) continue;
            at = (int)(p - t);
            int len = (int)strlen(RELABEL[r].from), set = g_gl[gd[at]].set, kind = g_gl[gd[at]].kind, hide = -1;
            for (int j = 0; j < g_ngl && hide < 0; j++) if (g_gl[j].kind == K_SPACE) hide = j;
            float space = 0.45f * g_space * rsx;        /* (a label's word space: the names' space is wider; one after the colon too: ": Manage") */
            int m = at, word = at > 0 && gd[at - 1] >= 0 && g_gl[gd[at - 1]].cp == ':';
            g_relabel_fit = g_run[n - 1].v[1].x - 8;    /* (ends inside its window: the game's own text stuck out) */
            for (const char *c = RELABEL[r].to; *c && m < at + len; c++) {
                if (*c == ' ') { word = 1; continue; }
                int gi = -1;
                for (int j = 0; j < g_ngl && gi < 0; j++) if (g_gl[j].set == set && g_gl[j].kind == kind && g_gl[j].cp == (unsigned char)*c) gi = j;
                if (gi < 0) break;
                float s = es[m];
                gd[m] = gi; adv[m] = g_gl[gi].adv * s; gap[m] = word ? space : 0; kn[m] = 0; word = 0; m++;
            }
            for (; m < at + len && hide >= 0; m++) { gd[m] = hide; adv[m] = 0; tpx[m] = 0; gap[m] = 0; kn[m] = 0; }
            /* (the whole hint in the font's own proportions: the game draws it squeezed across; made to fit by
             * size instead, as much both ways, below) */
            for (int i = 0; i < n; i++) {
                if (gd[i] < 0 || g_gl[gd[i]].kind == K_SPACE) continue;
                adv[i] *= ey[i] / es[i]; es[i] = ey[i];
            }
            break;
        }
    }
    /* The title screen's letters: the game draws each at its own height (an e a little larger than a C, a t smaller)
     * and leaves two pixels either side of a narrow one (l, i), where a space is six: one size for them all (the
     * median), and only a gap of a quarter of their height a space */
    {
        float sc[MAXRUN]; int ns = 0;
        for (int i = 0; i < n; i++) if (gd[i] >= 0 && OWN_SHEET(g_gl[gd[i]].set)) sc[ns++] = ey[i];
        if (ns) {
            for (int a = 1; a < ns; a++) { float t = sc[a]; int b = a - 1; while (b >= 0 && sc[b] > t) { sc[b + 1] = sc[b]; b--; } sc[b + 1] = t; }
            float med = sc[ns / 2];
            for (int i = 0; i < n; i++) {
                if (gd[i] < 0 || !OWN_SHEET(g_gl[gd[i]].set)) continue;
                const glyph_t *G = &g_gl[gd[i]];
                es[i] = ey[i] = med; adv[i] = G->kind == K_SPACE ? adv[i] : G->adv * med;
                if (gap[i] > 0 && gap[i] < 0.25f * (g_run[i].v[2].y - g_run[i].v[0].y)) gap[i] = 0;
            }
        }
    }
    /* The game draws narrow letters of the label font (i, t, l) narrower than their cells allow, so their own
     * scale would squeeze them: a stretch of the label font takes its widest scale for all its letters. */
    for (int i = 0; i < n; ) {
        int j = i; float smax = 0;
        while (j < n && small[j] == small[i]) {   /* (of its letters and digits: a + or a colon may be drawn wider) */
            if (small[j] && gd[j] >= 0 && g_gl[gd[j]].cp < 128 && isalnum(g_gl[gd[j]].cp)) smax = fmaxf(smax, es[j]);
            j++;
        }
        if (small[i] && g_gl[gd[i]].set != SET_TITLE && !OWN_SHEET(g_gl[gd[i]].set))
            for (int m = i; m < j; m++) if (es[m] < smax) { adv[m] *= smax / es[m]; es[m] = smax; }
        i = j;
    }
    float prev_end = -1e9f, prev_game_end = 0;            /* where the last stretch ended: ours, and the game's */
    float first_gl = 0, last_game_r = 0, last_our_r = 0; int last_lab = 0;
    for (int i = 0; i < n; ) {
        int j = i;
        while (j < n && small[j] == small[i]) j++;        /* a stretch: i..j-1 */
        int lab = small[i], sqex = g_sqex[lab ? STYLE_LABEL : STYLE_MENU];
        int title = lab && g_gl[g_run[i].g].set == SET_TITLE;
        float gl = lab ? ink_left(&g_run[i]) : g_run[i].v[0].x;                   /* the game's left and right */
        float gr = lab ? ink_left(&g_run[j - 1]) + g_gl[g_run[j - 1].g].cw * es[j - 1] / size : g_run[j - 1].v[1].x;
        float rel[MAXRUN], pen = 0, trail = 0;
        for (int m = i; m < j; m++) { if (m > i) pen += gap[m] + kn[m]; rel[m] = pen; pen += adv[m] + tpx[m]; trail = tpx[m]; }
        float total = pen - trail;
        if (sqex && !lab) {                               /* nameplate glyphs where the game put them */
            for (int m = i; m < j; m++) {
                const elem_t *e = &g_run[m];
                if (e->g < 0) { px[m] = e->v[0].x; continue; }
                const glyph_t *g = &g_gl[e->g], *G = &g_gl[gd[m]];
                int r[4]; rect_of(e->v, r);
                float sx = (e->v[1].x - e->v[0].x) / r[2];
                px[m] = gd[m] != e->g ? e->v[0].x + (g->cx - r[0] + g->cw * 0.5f) * sx - G->adv * es[m] * 0.5f   /* centred */
                                      : e->v[0].x + g->sq * sx;
            }
        } else if (title) {
            /* a window title: the whole word as the font sets it (its advances and kerning), centred on the game's */
            const glyph_t *G0 = &g_gl[gd[i]], *G1 = &g_gl[gd[j - 1]];
            int tab = !g_retitled && !g_sqex[STYLE_LABEL] && tab_at(gl, base);
            if (tab && j - i > 1) {                       /* on a chat tab: the labels' spacing, from a texel of which TAB_CLOSE is taken (the
                                                           * font's own sets a word that much looser than the game's); up to a fifth wider than the game's */
                float sx = (g_run[i].v[1].x - g_run[i].v[0].x) / rr[2], tr = (g_tracking[STYLE_LABEL] * 0.5f - TAB_CLOSE) * sx;
                float w0 = rel[j - 1] + G0->ox * k * es[i] + (G1->is[2] - G1->ox) * k * es[j - 1];
                float most = ((gr - gl) * 1.2f - w0) / (j - i - 1);
                if (tr > most) tr = most;
                if (tr < -TAB_LEAST * sx) tr = -TAB_LEAST * sx;   /* (closer, letters meet, dark where they do) */
                for (int m = i; m < j; m++) rel[m] += tr * (m - i);
            }
            float il = rel[i] - G0->ox * k * es[i], ir = rel[j - 1] - G1->ox * k * es[j - 1] + G1->is[2] * k * es[j - 1];
            if (!tab && j - i > 1) {                              /* the font's spacing, evenly tightened (or loosened) to the game's width */
                float extra = g_retitled ? g_title_extra : ((gr - gl) - (ir - il)) / (j - i - 1);
                for (int m = i; m < j; m++) rel[m] += extra * (m - i);
                ir += extra * (j - 1 - i);
            }
            float start = tab ? gl - il : (g_retitled ? g_title_cx : (gl + gr) * 0.5f) - (il + ir) * 0.5f;   /* (another word: on the game's middle) */
            if (tab) {
                int w = g_ntabword++ % NTAB;
                g_tabword[w].frame = g_frame; g_tabword[w].base = base; g_tabword[w].game_r = gr; g_tabword[w].our_r = start + ir;
            }
            /* the Help window's title, the network window hidden: moved right as far as its window grew (so it sits
             * where the network window's title was, as far from the window's right end as before) */
            const float *nb = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
            if (!g_net_window && g_canvas_pass && nb && gr <= nb[0] + 0.5f && gr >= nb[0] - 200 &&
                g_run[i].v[0].y >= nb[1] - 8 && g_run[i].v[0].y <= nb[1] + 8)
                start += nb[2] - (nb[0] - 2);
            for (int m = i; m < j; m++) px[m] = start + rel[m];
        } else if (lab) {
            /* A label (a word or a line of the bold font) covers exactly the ink the game's covers, or less: our
             * first letter's ink starts where the game's starts, and in Square Enix's spacing our last letter's ink
             * ends where the game's ends (the letters spread or close up between); in the font's spacing it ends
             * where the font puts it, but never past the game's. If the font's letters are wider than the room,
             * the whole label is narrowed to fit. */
            const glyph_t *G0 = &g_gl[gd[i]], *G1 = &g_gl[gd[j - 1]];
            float a = G0->ox * k * es[i], b = (G1->is[2] - G1->ox) * k * es[j - 1];
            if (g_relabel_fit > 0) {                     /* a reworded label: smaller (as much both ways) if it would not fit */
                float nat = rel[j - 1] + a + b;
                if (gl + nat > g_relabel_fit && nat > 0) {
                    float f = (g_relabel_fit - gl) / nat;
                    for (int m = i; m < j; m++) { rel[m] *= f; es[m] *= f; ey[m] *= f; }
                    a *= f; b *= f;
                }
                g_relabel_fit = 0;
            }
            /* a macro button's name: inside its tile, 2 of its 40 pixels in from either edge (the game starts a name on
             * the tile's very edge, and the HD letters, bolder, crossed it); narrowed if it has to be */
            float edge = 0;
            if (G0->set == SET_MACRO) {
                const vtx_t *v0 = g_run[i].v;
                int t = mtile_at(v0[0].x + 0.5f, (v0[0].y + v0[2].y) * 0.5f);
                if (t >= 0) {
                    float pad = (g_mtile[t][2] - g_mtile[t][0]) * (2.0f / 40);
                    gl = fmaxf(gl, g_mtile[t][0] + pad); edge = g_mtile[t][2] - pad;
                }
            }
            float room = gr - gl, natural = rel[j - 1] + a + b;
            if (!sqex && G0->set != SET_INFO) room *= 1.15f;   /* the font's spacing may grow a label a little (not the
                                                          * character list's information: as wide as the game's) */
            if (edge > 0 && gl + room > edge) room = fmaxf(edge - gl, 1);
            /* (and in a button, never past its end: the 15% may only go as far as the pill does) */
            float pr = !sqex && g_canvas_pass && G0->set != SET_TITLE ? pill_right(gl, base) : 0;
            if (pr > gl + 4 && gl + room > pr) room = fmaxf(pr - gl, gr - gl);
            /* (a macro button's tile last: a full name, wider than the game's cut one, must not take the pill's room
             * past it, as it did in the font's own spacing) */
            if (edge > 0 && gl + room > edge) room = fmaxf(edge - gl, 1);
            if (natural > room && natural > 0) {
                /* too wide for its room: the added space between letters gives way first (letters keep their
                 * shape); only if the font's own spacing does not fit are the letters narrowed */
                float tr = 0;
                for (int m = i; m < j - 1; m++) tr += tpx[m];
                float over = natural - room, take = fminf(over, fmaxf(tr, 0));
                if (j - i > 1) for (int m = i; m < j; m++) rel[m] -= take * (m - i) / (j - i - 1);
                natural -= take;
                if (natural > room) {
                    float f = room / natural;
                    for (int m = i; m < j; m++) { rel[m] *= f; es[m] *= f; }
                    a *= f; b *= f;
                }
            } else if (sqex && j - i > 1 && rel[j - 1] > 0) {   /* the letters spread to the game's width: the room
                 * left over shared evenly between them (scaling the pens would leave more after a wide letter) */
                float extra = (room - a - b - rel[j - 1]) / (j - i - 1);
                for (int m = i; m < j; m++) rel[m] += extra * (m - i);
            } else if (sqex) {                            /* one letter: centred on the game's */
                rel[i] = (room - a - b) * 0.5f;
            }
            float c0 = 0;                                 /* the title screen's (in their buttons): on the game's middle */
            /* (and a label of one character, a number in a round button: on the game's character's middle) */
            if (G0->set == SET_LABELS || (n == 1 && j - i == 1)) c0 = ((gr - gl) - (rel[j - 1] + a + b)) * 0.5f;
            for (int m = i; m < j; m++) px[m] = gl + a + rel[m] + c0;
            last_our_r = px[j - 1] + b;                   /* its ink's right edge, as laid out */
        } else {
            /* from where the game's first glyph sits in its cell (its sqex pen), not the cell's edge: a cell has room
             * either side of its glyph, so starting at the edge closes the gap after what comes before ("S 183") */
            float gl0 = gl;
            if (g_run[i].g >= 0 && gd[i] == g_run[i].g && g_gl[gd[i]].kind == K_CELL) {
                int r0[4]; rect_of(g_run[i].v, r0);
                gl0 = g_run[i].v[0].x + g_gl[gd[i]].sq * (g_run[i].v[1].x - g_run[i].v[0].x) / r0[2];
            }
            float start = g_run_dir < 0 && i == 0 && j == n ? gr - total : gl0;   /* a number drawn from the right */
            if (i > 0 && start < prev_end + (gl - prev_game_end)) start = prev_end + (gl - prev_game_end);
            for (int m = i; m < j; m++) px[m] = start + rel[m];
        }
        prev_end = px[j - 1] + adv[j - 1]; prev_game_end = gr;
        if (i == 0) first_gl = gl;
        last_lab = lab && !title; last_game_r = gr;
        i = j;
    }
    /* the second run of a label ("Setting" and "s" of "Gamepad Settings", each drawn on its own): moved as far as
     * the run before it moved its right edge, that run ending up to a space before it. The game may draw the later
     * run first ("Setting", then "Gamepad"): last frame's then (a menu stays put from frame to frame). */
    if (small[0] && g_gl[g_run[0].g].set != SET_TITLE && g_gl[g_run[0].g].set != SET_MACRO) {   /* (a macro button's name is
         * whole in its button: the next button's would follow it, and each would take on the shifts of those before) */
        float h = re->v[2].y - re->v[0].y;
        const follow_t *best = NULL;
        for (unsigned f = 1; f <= NFOLLOW; f++) {        /* the nearest before it; this frame's before last frame's */
            const follow_t *F = &g_follow[(g_followi - f) & (NFOLLOW - 1)];
            if ((F->frame != g_frame && F->frame + 1 != g_frame) || F->c != g_run[0].v[0].c || fabsf(F->base - base) > 1.0f) continue;
            if (F->game_l >= first_gl - 0.5f || first_gl < F->game_r - 0.4f * h || first_gl > F->game_r + 1.6f * h) continue;   /* (letters overlap: up to 0.4 of their height) */
            if (!best || F->game_r > best->game_r + 0.5f || (fabsf(F->game_r - best->game_r) <= 0.5f && F->frame > best->frame)) best = F;
        }
        if (best) {
            float shift = best->our_r - best->game_r;
            for (int m = 0; m < n; m++) px[m] += shift;
            last_our_r += shift;
        }
    }
    if (last_lab && !g_view_key_run) {                    /* remembered, for a run that may follow it (not the Change
                                                          * View hint's key: drawn after its words) */
        follow_t *F = &g_follow[g_followi++ & (NFOLLOW - 1)];
        F->c = g_run[n - 1].v[0].c; F->frame = g_frame; F->base = base; F->game_l = first_gl; F->game_r = last_game_r; F->our_r = last_our_r;
    }
    /* punctuation in the nameplate font between two glyphs (the colon in 21:30): centred between their ink */
    for (int i = 1; i + 1 < n; i++) {
        if (g_run[i].g < 0 || gd[i] == g_run[i].g || g_gl[gd[i]].set == g_gl[g_run[i].g].set || g_run[i - 1].g < 0 || g_run[i + 1].g < 0) continue;
        const glyph_t *A = &g_gl[gd[i - 1]], *G = &g_gl[gd[i]], *B = &g_gl[gd[i + 1]];
        if (A->kind == K_SPACE || B->kind == K_SPACE || gap[i] || gap[i + 1]) continue;
        float ar = px[i - 1] - A->ox * k * es[i - 1] + A->fs[2] * k * es[i - 1];      /* right of the one before */
        float bl = px[i + 1] - B->ox * k * es[i + 1];                                 /* left of the one after */
        float w = G->fs[2] * k * es[i];
        px[i] = (ar + bl) * 0.5f - w * 0.5f + G->ox * k * es[i];
    }
    /* (an ellipsis's gap closed: the run's ink centred on the game's run, so it stays evenly between what the game
     * drew either side, the loading line's circles. Not moved right by the gap: in Square Enix's spacing the letters
     * already fill the game's width, and the ellipsis ran into the big circle after it) */
    if (ell_shift != 0) {
        float L = 1e9f, R = -1e9f;
        for (int i = 0; i < n; i++) {
            if (gd[i] < 0 || g_gl[gd[i]].kind == K_SPACE) continue;
            const glyph_t *G = &g_gl[gd[i]];
            float l = px[i] - G->ox * k * es[i];
            if (l < L) L = l;
            if (l + G->fs[2] * k * es[i] > R) R = l + G->fs[2] * k * es[i];
        }
        float shift = R > L ? ((g_run[0].v[0].x + g_run[n - 1].v[1].x) - (L + R)) * 0.5f : 0;
        for (int i = 0; i < n; i++) px[i] += shift;
    }
    return base;
}

/* --- full macro names (the setting "Full macro names", off by default) --------------------------------------------
 * The game cuts a macro's name to what fits its button ("SoloPlay" shows as "SoloPl"). The whole names are in the
 * macro files, FINAL FANTASY XI\USER\<character>\mcr*.dat (each one set: a 24-byte header, then 20 macros of 380
 * bytes, the Ctrl ones then the Alt ones, each with its name, up to 8 characters, at 370), read here (and again
 * every few seconds: the game writes them as macros change). Which set and row the palette shows is found from what
 * it shows: at each frame's end, the set and row (Ctrl or Alt) whose names start with every name the buttons show.
 * The next frame, a button's name the game cut is drawn whole from that set, narrowed to fit its button. */
#define MSETS 256
typedef struct { char t[20][9]; } mset_t;
static mset_t g_msets[MSETS]; static int g_nmsets, g_nmsets_given;   /* (given: by hdui_macro_file, kept first) */
static int g_macronames;
static unsigned long long g_msig;             /* the files' sizes and times: read again when they change */
typedef struct { float x, y; char text[16]; } mvis_t;
static mvis_t g_mvis[32]; static int g_nmvis;   /* the names the buttons showed this frame */
static int g_mm_set = -1, g_mm_half;          /* the set and row they are, or -1 */
static int16_t g_m7[128];                     /* set 7's glyph for a character (the label sheet's letters) */
static void macro_strip(char *d, const char *s, size_t n) {   /* without its spaces */
    size_t k = 0;
    for (; *s && k + 1 < n; s++) if (*s != ' ') d[k++] = *s;
    d[k] = 0;
}
/* one macro file's names, as one more set (0: not a macro file) */
static int macro_load_file(const char *path) {
    if (g_nmsets >= MSETS) return 0;
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    static uint8_t b[24 + 20 * 380 + 1];
    size_t got = fread(b, 1, sizeof b, f);
    fclose(f);
    if (got != 24 + 20 * 380) return 0;
    mset_t *ms = &g_msets[g_nmsets++];
    for (int i = 0; i < 20; i++) {
        const uint8_t *t = b + 24 + i * 380 + 370;
        int k = 0;
        for (; k < 8 && t[k] >= 32 && t[k] < 127; k++) ms->t[i][k] = (char)t[k];
        ms->t[i][k] = 0;
    }
    return 1;
}
static void macro_scan(int force) {
    char dir[MAX_PATH]; HMODULE m = GetModuleHandleA("FFXiMain.dll");
    if (!m || !GetModuleFileNameA(m, dir, sizeof dir)) return;
    char *sl = strrchr(dir, '\\'); if (!sl) return;
    sl[1] = 0;
    char pat[MAX_PATH]; snprintf(pat, sizeof pat, "%sUSER\\*", dir);
    WIN32_FIND_DATAA fd, ff;
    unsigned long long sig = 0;
    HANDLE h = FindFirstFileA(pat, &fd);
    if (h == INVALID_HANDLE_VALUE) return;
    /* (first the signature: nothing read if nothing changed) */
    do {
        if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || fd.cFileName[0] == '.') continue;
        char fp[MAX_PATH]; snprintf(fp, sizeof fp, "%sUSER\\%s\\mcr*.dat", dir, fd.cFileName);
        HANDLE g = FindFirstFileA(fp, &ff);
        if (g == INVALID_HANDLE_VALUE) continue;
        do sig = sig * 1099511628211ull + ff.ftLastWriteTime.dwLowDateTime + ((unsigned long long)ff.nFileSizeLow << 32); while (FindNextFileA(g, &ff));
        FindClose(g);
    } while (FindNextFileA(h, &fd));
    FindClose(h);
    if (!force && sig == g_msig) return;
    g_msig = sig; g_nmsets = g_nmsets_given; g_mm_set = -1;
    h = FindFirstFileA(pat, &fd);
    if (h == INVALID_HANDLE_VALUE) return;
    do {
        if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || fd.cFileName[0] == '.') continue;
        char fp[MAX_PATH]; snprintf(fp, sizeof fp, "%sUSER\\%s\\mcr*.dat", dir, fd.cFileName);
        HANDLE g = FindFirstFileA(fp, &ff);
        if (g == INVALID_HANDLE_VALUE) continue;
        do {
            if (ff.nFileSizeLow != 24 + 20 * 380) continue;
            char path[MAX_PATH]; snprintf(path, sizeof path, "%sUSER\\%s\\%s", dir, fd.cFileName, ff.cFileName);
            macro_load_file(path);
        } while (FindNextFileA(g, &ff));
        FindClose(g);
    } while (FindNextFileA(h, &fd));
    FindClose(h);
}
/* a tile's place in its row (0 at the left), from this frame's tiles and the last's; a place found once is
 * remembered by where the tile is (a frame where not all of its row's tiles were noted yet keeps it) */
typedef struct { float x, y; int r; } mrank_t;
static mrank_t g_mranks[32]; static int g_nmranks;
static int macro_rank_now(float x, float y);
static int macro_rank(float x, float y) {
    int r = macro_rank_now(x, y), at = -1;
    for (int i = 0; i < g_nmranks; i++) if (fabsf(g_mranks[i].x - x) < 10 && fabsf(g_mranks[i].y - y) < 6) at = i;
    if (r >= 0) {
        if (at < 0 && g_nmranks < 32) at = g_nmranks++;
        if (at >= 0) { g_mranks[at].x = x; g_mranks[at].y = y; g_mranks[at].r = r; }
        return r;
    }
    return at >= 0 ? g_mranks[at].r : -1;
}
/* (the button the cursor is on is drawn a couple of pixels up and left of its place, and this frame's tiles and the
 * last's are both counted: a tile within 10 pixels of another is the same button, the buttons 48 apart) */
static int macro_rank_now(float x, float y) {
    float xs[MTILES]; int n = 0;
    for (int i = 0; i < MTILES && i < g_nmtile; i++) {
        if (g_mtile_frame[i] + 1 < g_frame || fabsf(g_mtile[i][1] - y) > 6) continue;
        int dup = 0;
        for (int j = 0; j < n; j++) if (fabsf(xs[j] - g_mtile[i][0]) < 10) dup = 1;
        if (!dup) xs[n++] = g_mtile[i][0];
    }
    int r = 0;
    for (int j = 0; j < n; j++) if (xs[j] < x - 10) r++;
    return r < 10 ? r : -1;
}
/* whether the names shown agree with one set's row (each a start of its name there; -1 none against, 0 one against) */
static int macro_agrees(int s, int hf) {
    for (int v = 0; v < g_nmvis; v++) {
        int r = macro_rank(g_mvis[v].x, g_mvis[v].y);
        if (r < 0) continue;
        char full[16]; macro_strip(full, g_msets[s].t[hf * 10 + r], sizeof full);
        if (strncmp(full, g_mvis[v].text, strlen(g_mvis[v].text))) return 0;
    }
    return 1;
}
/* at each frame's end: which set and row the names shown are (the one most of them start, none against it). The one
 * found is kept while what is shown agrees with it: a frame that cannot tell does not undo it (the names would switch
 * between cut and whole). */
static void macro_frame(void) {
    if (!g_macronames) { g_nmvis = 0; return; }
    if (g_frame % 600 == 0) macro_scan(0);
    if (g_nmvis && g_mm_set >= 0 && g_mm_set < g_nmsets && macro_agrees(g_mm_set, g_mm_half)) { g_nmvis = 0; return; }
    int best = -1, besth = 0, bestn = 0;
    for (int s = 0; s < g_nmsets && g_nmvis; s++)
        for (int hf = 0; hf < 2; hf++) {
            int ok = 1, n = 0;
            for (int v = 0; v < g_nmvis && ok; v++) {
                int r = macro_rank(g_mvis[v].x, g_mvis[v].y);
                if (r < 0) continue;
                char full[16]; macro_strip(full, g_msets[s].t[hf * 10 + r], sizeof full);
                if (!strncmp(full, g_mvis[v].text, strlen(g_mvis[v].text))) n++;
                else ok = 0;
            }
            if (ok && n > bestn) { best = s; besth = hf; bestn = n; }
        }
    if (best >= 0) { g_mm_set = best; g_mm_half = besth; }
    else if (g_nmvis && g_mm_set >= 0) g_mm_set = -1;   /* (what is shown is against the one kept: another set now) */
    g_nmvis = 0;
}
/* (tests and replays: one macro file's names, read as the game folder's would be) */
EXPORT int hdui_macro_file(const char *path) { int r = macro_load_file(path); g_nmsets_given = g_nmsets; return r; }
EXPORT void hdui_macronames(int on) {
    g_macronames = on ? 1 : 0;
    if (g_macronames) macro_scan(1); else g_mm_set = -1;
}
/* A macro of your own making ("Trd GC"): the game letters its name in the big font (the chat log's), not from the
 * text-input sheet as the game's own macros' names. On a macro button's name line, each such letter is taken over
 * as the text-input sheet's (set 7): one run per button, as the other buttons' names, in their font, on their line
 * (14 of the tile's 32 pixels down, as theirs), and full macro names apply to it too. Returns 1 when taken. */
static int macro_big_glyph(IDirect3DDevice8 *self, const vtx_t *q, int code) {
    int t = mtile_at(q[0].x + 0.5f, (q[0].y + q[2].y) * 0.5f);
    if (t < 0) return 0;
    float ty = g_mtile[t][1], th = g_mtile[t][3] - g_mtile[t][1];
    if (q[0].y > ty + 0.45f * th) return 0;     /* (not its name's line) */
    if (code == ' ') return 1;                   /* (a space: the next letter's place says it) */
    int gi = code > 32 && code < 128 ? g_m7[code] : -1;
    if (gi < 0) return 0;
    if (g_nrun) {                                /* another run held: drawn first, unless it is this button's name */
        const elem_t *l = &g_run[g_nrun - 1];
        int same = l->g >= 0 && g_gl[l->g].set == SET_MACRO && mtile_at(l->v[0].x + 0.5f, (l->v[0].y + l->v[2].y) * 0.5f) == t && g_nrun < MAXRUN;
        if (!same) { g_why = "a macro name in the big font"; sync(self); }
    }
    const glyph_t *G = &g_gl[gi];
    g_run_bigmacro = 1;
    float k = th / 64, bl = ty + 14 * th / 32, x0 = q[0].x;   /* (set 7's cells are in the 512 sheet's texels: half a pixel each) */
    elem_t *e = &g_run[g_nrun++];
    e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
    float x1 = x0 + G->cw * k, y0 = bl - G->base * k, y1 = y0 + G->ch * k;
    float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, w0 = G->cy / 256.0f, w1 = (G->cy + G->ch) / 256.0f;
    for (int i = 0; i < 4; i++) { e->v[i] = q[0]; if (g_mname_c) e->v[i].c = g_mname_c; }
    e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = w0;
    e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = w0;
    e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = w1;
    e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = w1;
    return 1;
}
/* A macro button's name: noted (for the match), and drawn whole when the game cut it. Returns the run's new length. */
static int macro_fullname(int n) {
    if (!g_macronames || n < 1) return n;
    char txt[16]; int k = 0;
    for (int i = 0; i < n; i++) {
        int g = g_run[i].g;
        if (g < 0 || g_gl[g].set != SET_MACRO || g_gl[g].cp < 32 || g_gl[g].cp > 126) return n;
        if (g_gl[g].cp != ' ' && k < 15) txt[k++] = (char)g_gl[g].cp;
    }
    txt[k] = 0;
    if (!k) return n;
    const vtx_t *v0 = g_run[0].v;
    int t = mtile_at(v0[0].x + 0.5f, (v0[0].y + v0[2].y) * 0.5f);
    if (t < 0) return n;
    float tx = g_mtile[t][0], ty = g_mtile[t][1], th = g_mtile[t][3] - g_mtile[t][1];
    if (v0[0].y > ty + 0.45f * th) return n;    /* (the "Alt 1" line, not the name) */
    if (g_nmvis < 32) { mvis_t *mv = &g_mvis[g_nmvis++]; mv->x = tx; mv->y = ty; memcpy(mv->text, txt, sizeof txt); }
    if (!g_run_bigmacro) g_mname_c = v0[0].c;   /* (the game's own macros' names: their colour, for those taken over) */
    if (g_mm_set < 0 || g_mm_set >= g_nmsets) return n;
    int r = macro_rank(tx, ty);
    if (r < 0) return n;
    const char *full = g_msets[g_mm_set].t[g_mm_half * 10 + r];
    char fs[16]; macro_strip(fs, full, sizeof fs);
    if (strncmp(fs, txt, k) || (int)strlen(fs) <= k) return n;   /* (not this one, or not cut) */
    const elem_t *f = &g_run[0];
    int r0[4]; rect_of(f->v, r0);
    if (r0[2] <= 0 || r0[3] <= 0) return n;
    float sx = (f->v[1].x - f->v[0].x) / r0[2], sy = (f->v[2].y - f->v[0].y) / r0[3], bl = f->bl, pen = f->v[0].x;
    vtx_t tm = f->v[0];
    int gn = g_m7['n'];
    float space = gn >= 0 ? g_gl[gn].cw * sx * 0.55f : 3.0f;
    release_run(n);
    int m = 0;
    for (const char *c = full; *c && m < MAXRUN; c++) {
        if (*c == ' ') { pen += space; continue; }
        int gi = (unsigned char)*c < 128 ? g_m7[(unsigned char)*c] : -1;
        if (gi < 0) continue;
        const glyph_t *G = &g_gl[gi];
        elem_t *e = &g_run[m++];
        e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
        float x0 = pen, x1 = pen + G->cw * sx, y0 = bl - G->base * sy, y1 = y0 + G->ch * sy;
        float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, w0 = G->cy / 256.0f, w1 = (G->cy + G->ch) / 256.0f;
        e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = w0;
        e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = w0;
        e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = w1;
        e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = w1;
        pen = x1;
    }
    return m > 0 ? m : n;
}

/* The network window's title ("Network", its letters from the title sheet) as another word: the word's letters, in
 * the font's own spacing, centred where the game centred its own. Returns the run's new length. */
static int g_net_retitled;                       /* the run being drawn is the network window's title, retitled */
static int net_retitle(int n) {
    static const char game[] = "Network";
    g_net_retitled = 0;
    if (n != 7 || !net_area(g_run[0].v)) return n;
    for (int i = 0; i < n; i++) if (g_run[i].g < 0 || g_gl[g_run[i].g].set != SET_TITLE || g_gl[g_run[i].g].cp != (unsigned char)game[i]) return n;
    const elem_t *f = &g_run[0], *l = &g_run[n - 1];
    int r0[4]; rect_of(f->v, r0);
    float sx = (f->v[1].x - f->v[0].x) / r0[2], sy = (f->v[2].y - f->v[0].y) / r0[3];
    float gl = ink_left(f), gr = ink_left(l) + g_gl[l->g].cw * sx, bl = f->bl;
    /* how much the game's word is closer set than the font sets it, per gap: the new word is set as close */
    float es = sx * g_size[STYLE_MENU], k = 1.0f / g_R, nat = 0;
    for (int i = 0; i + 1 < n; i++) nat += g_gl[g_run[i].g].adv * es;
    nat += (g_gl[l->g].is[2] - g_gl[l->g].ox) * k * es + g_gl[f->g].ox * k * es;
    g_title_extra = ((gr - gl) - nat) / (n - 1);
    vtx_t tm = f->v[0];
    release_run(n);
    int m = 0; float pen = 0;
    int gn = g_titlecp['n'];                     /* the title's 'n': a space is half its width */
    float space = gn >= 0 ? g_gl[gn].cw * sx * 0.55f : 0;
    for (const char *c = net_dist() ? "Distance" : g_net_title; *c && m < MAXRUN; c++) {
        if (*c == ' ') { pen += space > 0 ? space : 3.0f; continue; }
        int gi = (unsigned char)*c < 128 ? g_titlecp[(unsigned char)*c] : -1;
        if (gi < 0) continue;
        const glyph_t *G = &g_gl[gi];
        if (G->cw <= 0 && gn >= 0) G = &g_gl[gn];   /* (no cell of the game's: placed as an 'n' would be) */
        elem_t *e = &g_run[m++];
        e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
        float x0 = pen, x1 = pen + G->cw * sx, y0 = bl - G->base * sy, y1 = y0 + G->ch * sy;
        float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, v0 = G->cy / 256.0f, v1 = (G->cy + G->ch) / 256.0f;
        e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = v0;
        e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = v0;
        e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = v1;
        e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = v1;
        pen = x1;
    }
    g_retitled = m > 0; g_title_cx = (gl + gr) * 0.5f; g_net_retitled = m > 0;
    return m;
}

/* the Target window's title ("Target", the title sheet's letters) */
static int target_title(int n) {
    static const char game[] = "Target";
    if (n != 6) return 0;
    for (int i = 0; i < n; i++) if (g_run[i].g < 0 || g_gl[g_run[i].g].set != SET_TITLE || g_gl[g_run[i].g].cp != (unsigned char)game[i]) return 0;
    return 1;
}
/* The text for the distance row (g_tt_text) as a run of set 0's letters, as the game draws them in its
 * menus (each cell at half its size on the sheet, rounded down: a 19 by 23 cell drawn 9 by 11, each letter's a
 * pixel over the one before), size s: its cells end at right, on baseline bl, from the title's vertex tm (its colour
 * the text's). Built right to left, as the game draws a menu's numbers, so it is laid out from its right end.
 * Returns the run's length; *start: its left end. */
static int target_text_build(const char *text, float s, float right, float bl, vtx_t tm, float *start) {
    float pen = right;
    int m = 0, g0 = g_s0cell['0'];               /* (set 0's '0': a space is half its width) */
    for (int c = (int)strlen(text) - 1; c >= 0 && m < MAXRUN; c--) {
        unsigned ch = (unsigned char)text[c];
        if (ch == ' ') { pen -= g0 >= 0 ? (g_gl[g0].cw / 2) * s * 0.5f : 2 * s; continue; }
        if (ch >= 128) continue;                 /* (a letter's cell; else a punctuation mark's: the period) */
        int gi = g_s0cell[ch] >= 0 ? g_s0cell[ch] : g_s0punct[ch];
        if (gi < 0) continue;
        const glyph_t *G = &g_gl[gi];
        elem_t *e = &g_run[m++];
        e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
        float sx = (float)(G->cw / 2) / G->cw * s, sy = (float)(G->ch / 2) / G->ch * s;
        float x1 = pen, x0 = pen - G->cw * sx, y0 = bl - G->base * sy, y1 = y0 + G->ch * sy;
        float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, v0 = G->cy / 256.0f, v1 = (G->cy + G->ch) / 256.0f;
        e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = v0;
        e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = v0;
        e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = v1;
        e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = v1;
        *start = x0;
        pen = x0 + (G->kind == K_CELL ? s : 0);  /* (the game's cells overlap by a pixel: "Olden" in the same window;
                                                  * a period's narrow cell does not; it is centred when laid out) */
    }
    return m;
}
/* that run at the names' size from `left` (where the name starts), or smaller if it would reach past `right` (a long
 * text, the 12 decimals of xirange's test mode, stays inside the window) */
static int target_text_run(float left, float right, float bl, vtx_t tm) {
    DWORD a = g_tt_c >> 24, r = (g_tt_c >> 16) & 255, gg = (g_tt_c >> 8) & 255, b = g_tt_c & 255;
    tm.c = a << 24 | (r >> 1) << 16 | (gg >> 1) << 8 | b >> 1;   /* (the game's text colours: 0x80 is full) */
    float start = right;
    int m = target_text_build(g_tt_text, 1, right, bl, tm, &start);
    if (m && start < left && right > left) m = target_text_build(g_tt_text, (right - left) / (right - start), right, bl, tm, &start);
    for (int i = 0; i < m; i++) for (int k = 0; k < 4; k++) g_run[i].v[k].x += left - start;
    return m;
}
/* "Replace with distance": xirange's distance in the network window, where its numbers were (net_place: the middle
 * below its title line), a size and a half of the names' letters times the numbers' size setting, narrower if it
 * would not fit; fading with the window as the numbers would (netfade) */
static int net_dist_run(vtx_t tm) {
    float ax, ay, wx, wy, room;
    const float *b = nbox();
    if (b && net_place(&ax, &ay, &wx, &wy)) room = b[2] - b[0] - 12;
    else if (g_netnum_frame == g_frame) {          /* (the window not drawn for a while: where the game's numbers are) */
        const float *nb = g_netnum_prev_frame + 1 == g_frame ? g_netnum_prev : g_netnum;
        wx = (nb[0] + nb[2]) * 0.5f; wy = (nb[1] + nb[3]) * 0.5f - 1.2f; room = nb[2] - nb[0] + 24;
    } else return 0;
    DWORD a = (DWORD)((g_xr_c >> 24) * net_alpha()), r = (g_xr_c >> 16) & 255, gg = (g_xr_c >> 8) & 255, bb = g_xr_c & 255;
    tm.c = a << 24 | (r >> 1) << 16 | (gg >> 1) << 8 | bb >> 1;
    float s = 1.5f * g_net_size, start = 0;
    int m = target_text_build(g_xr_text, s, 0, wy + 4.5f * s, tm, &start);
    if (m && -start > room && room > 0) { s *= room / -start; m = target_text_build(g_xr_text, s, 0, wy + 4.5f * s, tm, &start); }
    for (int i = 0; i < m; i++) for (int k = 0; k < 4; k++) g_run[i].v[k].x += wx + start * 0.5f - start;
    return m;
}

/* draw the collected name: laid out with the font's metrics, centred on the game's layout */
static void flush_impl(IDirect3DDevice8 *d);
static void view_hint(IDirect3DDevice8 *d, vtx_t tm);
static void info_letter(IDirect3DDevice8 *d, const vtx_t *q);
/* (not on the name screen for the keyboard: the game does not change the view while a name is typed) */
static int view_wanted(void) { return g_hdart && g_view_on && (g_view_pad || !recent(g_name_frame)); }
static void flush(IDirect3DDevice8 *d) {
    double t = now_ms();
    /* (a macro name taken over from the big font: drawn as the game draws its own macros' names, added by their alpha
     * (SRCALPHA onto ONE); the big font's own states add them whole, and hdui's passes, shadow and letters, add up white) */
    DWORD ab = 0, sb = 0, db = 0; int over = g_run_bigmacro;
    if (over) {
        ab = rs(d, D3DRS_ALPHABLENDENABLE); sb = rs(d, D3DRS_SRCBLEND); db = rs(d, D3DRS_DESTBLEND);
        g_own++;
        IDirect3DDevice8_SetRenderState(d, D3DRS_ALPHABLENDENABLE, TRUE);
        IDirect3DDevice8_SetRenderState(d, D3DRS_SRCBLEND, D3DBLEND_SRCALPHA);
        IDirect3DDevice8_SetRenderState(d, D3DRS_DESTBLEND, D3DBLEND_ONE);
        g_own--;
    }
    /* stage 1 off while our letters are drawn: the game's text is one texture, but it does not always turn off the
     * second stage a draw before it used (seen left at MODULATE4X with no texture, under damage numbers), and our
     * letters then came out at random brightness and colour */
    DWORD c1 = D3DTOP_DISABLE, a1 = D3DTOP_DISABLE;
    IDirect3DDevice8_GetTextureStageState(d, 1, D3DTSS_COLOROP, &c1); IDirect3DDevice8_GetTextureStageState(d, 1, D3DTSS_ALPHAOP, &a1);
    int s1 = c1 != D3DTOP_DISABLE || a1 != D3DTOP_DISABLE;
    if (s1) { ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_COLOROP, D3DTOP_DISABLE); ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_ALPHAOP, D3DTOP_DISABLE); }
    flush_impl(d);
    if (s1) { ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_COLOROP, c1); ORIG(SetTSS_t, V_SETTSS)(d, 1, D3DTSS_ALPHAOP, a1); }
    g_run_bigmacro = 0;
    if (over) {
        g_own++;
        IDirect3DDevice8_SetRenderState(d, D3DRS_ALPHABLENDENABLE, ab);
        IDirect3DDevice8_SetRenderState(d, D3DRS_SRCBLEND, sb);
        IDirect3DDevice8_SetRenderState(d, D3DRS_DESTBLEND, db);
        g_own--;
    }
    g_t_layout += now_ms() - t;
}
static void flush_impl(IDirect3DDevice8 *d) {
    int n = g_nrun;
    if (!n || g_in_flush) return;
    g_in_flush = 1; g_nrun = 0;
    if (g_log || g_cap) {                       /* the run's text and what ended it */
        char text[MAXRUN + 1]; int k = 0;
        for (int i = 0; i < n; i++) { int g = g_run[g_run_dir < 0 ? n - 1 - i : i].g; text[k++] = g >= 0 && g_gl[g].cp > 31 && g_gl[g].cp < 127 ? (char)g_gl[g].cp : '?'; }
        text[k] = 0;
        if (g_log) fprintf(g_log, "   run \"%s\" (%d) ended by %s\n", text, n, g_why);
        cap("# run \"%s\" (%d) ended by %s\n", text, n, g_why);
    }
    int sorted = g_run_sort;
    if (g_run_sort) {                           /* out of order: by position (insertion sort, runs are short) */
        for (int i = 1; i < n; i++) { elem_t t = g_run[i]; int j = i - 1; while (j >= 0 && g_run[j].v[0].x > t.v[0].x) { g_run[j + 1] = g_run[j]; j--; } g_run[j + 1] = t; }
        g_run_sort = 0;
    }
    if (g_textf && (g_cap || !g_textf_cap)) {        /* (a capture's: from its first frame) */
        int set = -1, unknown = 0;
        float x = 1e9f, y = 1e9f, bl = NAN;
        for (int i = 0; i < n; i++) {
            const elem_t *e = &g_run[i];
            if (e->g >= 0 && set < 0) set = g_gl[e->g].set;
            if (e->g >= 0 && isnan(bl)) bl = e->bl;
            if (e->g < 0 && !e->tex) unknown++;
            x = fminf(x, e->v[0].x); y = fminf(y, e->v[0].y);
        }
        fprintf(g_textf, "f%-4u %-6s x %7.1f y %7.1f baseline %7.1f set %2d  \"", g_frame, g_canvas_pass ? "menu" : "screen", x, y, bl, set);
        for (int i = 0; i < n; i++) {
            const elem_t *e = &g_run[g_run_dir < 0 ? n - 1 - i : i];
            if (e->tex) fputs("[icon]", g_textf);
            else if (e->g < 0) fputc('?', g_textf);
            else put_utf8(g_textf, g_gl[e->g].kind == K_SPACE ? ' ' : (unsigned)g_gl[e->g].cp);
        }
        fputc('"', g_textf);
        if (unknown) {                               /* each ? with its rectangle on the font sheet */
            fputs("   <- ? not recognised:", g_textf);
            for (int i = 0; i < n; i++) {
                const elem_t *e = &g_run[i];
                if (e->g >= 0 || e->tex) continue;
                int r[4]; rect_of(e->v, r);
                fprintf(g_textf, " %d,%d %dx%d", r[0], r[1], r[2], r[3]);
            }
        }
        fputc('\n', g_textf);
    }
    g_why = "";
    if (g_run_dir < 0 && !sorted)               /* menus: drawn right to left; laid out left to right */
        for (int i = 0, j = n - 1; i < j; i++, j--) { elem_t t = g_run[i]; g_run[i] = g_run[j]; g_run[j] = t; }
    /* the hidden network window's title and numbers: in its box, or (the box not drawn: the menus closed, when the game
     * still draws the numbers) the numbers known by their alpha (0x90: no other menu text) in the top right */
    if (g_canvas_pass && !g_net_window && (in_nbox(g_run[0].v, 4) || (net_area(g_run[0].v) && (g_run[0].v[0].c >> 24) == 0x90))) {
        release_run(n); g_run_dir = 0; g_run_sort = 0; g_in_flush = 0; return;
    }
    /* a name the settings hide (in the scene; its icon too): not drawn, neither the game's nor ours */
    if (!g_canvas_pass && (g_hide_all || g_hide_n)) {
        char t[64]; int k = 0, set = -1;
        for (int i = 0; i < n; i++) {
            const elem_t *e = &g_run[i];
            if (e->tex || e->g < 0) continue;
            if (set < 0) set = g_gl[e->g].set;
            unsigned cp = g_gl[e->g].kind == K_SPACE ? ' ' : g_gl[e->g].cp;
            if (k < 63 && cp >= 32 && cp < 127) t[k++] = (char)cp;
        }
        while (k && t[k - 1] == ' ') k--;
        t[k] = 0;
        const char *name = t; while (*name == ' ') name++;
        if (set == 0 && name_hidden(name)) { release_run(n); g_run_dir = 0; g_run_sort = 0; g_in_flush = 0; return; }
    }
    /* the Target window's title: the window it is in (the background drawn just before it, round its middle) noted
     * for the next frame; with the window grown, the distance row drawn after the title, under where the name is */
    int tt = 0; vtx_t tt_v = g_run[0].v[0];
    /* the character creator's "Face 7 Hair B Size M" (set 6): the Change View hint drawn after it, once a frame */
    int vh = g_canvas_pass && n >= 4 && g_run[0].g >= 0 && g_gl[g_run[0].g].set == SET_INFO;
    for (int i = 0; vh && i < 4; i++) vh = g_run[i].g >= 0 && g_gl[g_run[i].g].cp == (unsigned char)"Face"[i];
    vh = vh && view_wanted();
    if (g_canvas_pass && target_title(n)) {
        float cx = (g_run[0].v[0].x + g_run[n - 1].v[1].x) * 0.5f, ty = g_run[0].bl + (g_tw_live ? TROW_H : 0);
        if (g_twc_frame == g_frame && cx > g_twc[0] && cx < g_twc[2] && ty > g_twc[1] - 4 && ty < g_twc[1] + 12) {
            memcpy(g_tw, g_twc, sizeof g_tw); g_tw_frame = g_frame; g_twc_target = 1;
        }
        tt = g_tw_live && g_tt_text[0];
    }
    int netd = 0;                                /* (the network window's title, the distance to draw after it) */
    if (g_canvas_pass && (g_net_title[0] || net_dist())) { n = net_retitle(n); netd = g_net_retitled && net_dist(); }
    if (g_canvas_pass) n = macro_fullname(n);
    int ref = -1;                               /* a sheet cell to measure the name's scale and baseline by */
    for (int i = 0; i < n && ref < 0; i++) if (g_run[i].g >= 0 && g_gl[g_run[i].g].kind == K_CELL) ref = i;
    for (int i = 0; i < n && ref < 0; i++) if (g_run[i].g >= 0 && g_gl[g_run[i].g].kind == K_SMALL) ref = i;
    struct saved s = before_draw(d);
    if (ref < 0) {                              /* only punctuation or spaces: draw them as the game would */
        for (int i = 0; i < n; i++) {
            const vtx_t *q = g_run[i].v;
            if (g_run[i].tex) { draw_icon(d, g_run[i].tex, g_run[i].aref, q, 0, 1); continue; }
            ORIG(SetTex_t, V_SETTEX)(d, 0, g_hdart || !g_font ? (IDirect3DBaseTexture8 *)g_hd : g_font);
            draw_quad(d, q[0].x, q[0].y, q[1].x, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q);
        }
    } else {
        float px[MAXRUN], es[MAXRUN], ey[MAXRUN];        /* each element's pen on screen, and its scale */
        int gd[MAXRUN], foreign = 0;                       /* the glyph drawn for each element */
        unsigned char hid[MAXRUN] = { 0 };                 /* (left out: "the + Key", see g_kp_x0) */
        float base = g_canvas_pass ? layout_menu(n, ref, px, es, ey, gd) : layout_scene(n, ref, px, es, ey, gd);
        /* the distance's period: a pixel of space either side of its ink, the digits after it drawn in to it (the
         * letter spacing, set for words, left it standing apart; and a 1's ink starts well into its advance) */
        for (int i = 0; g_run_centre_dot && i < n; i++) {
            if (gd[i] < 0 || g_gl[gd[i]].cp != '.') continue;
            int l = -1, r = -1;
            for (int j = 0; j < n; j++) {
                if (j == i || gd[j] < 0) continue;
                if (px[j] < px[i] && (l < 0 || px[j] > px[l])) l = j;
                if (px[j] > px[i] && (r < 0 || px[j] < px[r])) r = j;
            }
            if (l < 0 || r < 0 || g_inkl[gd[i]] >= g_inkr[gd[i]] || g_inkl[gd[l]] >= g_inkr[gd[l]] || g_inkl[gd[r]] >= g_inkr[gd[r]]) continue;
            #define INK_L(j) (px[j] + (g_inkl[gd[j]] - g_gl[gd[j]].ox) / g_R * es[j])   /* (the letter's own ink) */
            #define INK_R(j) (px[j] + (g_inkr[gd[j]] - g_gl[gd[j]].ox) / g_R * es[j])
            float out = (INK_L(i) - INK_R(l)) - 1;
            px[i] -= out;
            float in = (INK_L(r) - INK_R(i)) - 1;
            for (int j = 0; j < n; j++) if (j != i && gd[j] >= 0 && px[j] > px[i]) px[j] -= in;
            if (g_net_dist_run) for (int j = 0; j < n; j++) px[j] += (out + in) * 0.5f;   /* (centred as it was) */
            #undef INK_L
            #undef INK_R
        }
        /* (without the art: the game's letters where the game put them, but for the network window's (its options:
         * hidden, renamed, scaled, which hdui draws) and a hint's button, below) */
        int art_run = g_hdart || (g_canvas_pass && net_area(g_run[0].v));
        /* a number on its own in a round button (the title music's 1-6): its ink on the button's middle (the game's
         * sits left of it, and a little high) */
        /* a key of the software keyboard: its letter's ink on the key's middle (the game's sit where each letter's
         * cell puts them, some well left or right); its shadow (drawn first, a quarter as opaque) two pixels down and
         * right of it, as the game's. The period, comma and quotes stay as high as they sit in a letter: on the
         * middle of a capital there. */
        int keyed = 0;
        if (g_canvas_pass && n == 1 && gd[0] >= 0 && g_gl[g_run[0].g].set == SET_MACRO) {
            const vtx_t *q = g_run[0].v;
            float qx = (q[0].x + q[1].x) * 0.5f, qy = (q[0].y + q[2].y) * 0.5f, bd = 1e9f; const float *bb = NULL;
            for (unsigned i = 0; i < KBALLS && i < g_nkball; i++) {
                if (g_kball_frame[i] != g_frame) continue;
                float d = hypotf(g_kball[i][0] - qx, g_kball[i][1] - qy);
                if (d < 8.0f && d < bd) { bd = d; bb = g_kball[i]; }
            }
            if (bb) {
                const glyph_t *G = &g_gl[gd[0]]; float k = 1.0f / g_R;
                float sh = (q[0].c >> 24) < 0x50 ? 2.0f : 0;
                int cp = G->cp, low = cp == '.' || cp == ',' || cp == '\'' || cp == '"';
                int hg = low ? cap_glyph(G->set) : -1;
                px[0] = bb[0] + sh - (G->is[2] * 0.5f - G->ox) * k * es[0];
                if (hg < 0) base = bb[1] + sh + (G->oy - G->is[3] * 0.5f) * k * ey[0];
                else { const glyph_t *H = &g_gl[hg]; base = bb[1] + sh + (H->oy - H->is[3] * 0.5f) * k * ey[0]; }
                keyed = 1;
            }
        }
        if (!keyed && g_canvas_pass && n == 1 && gd[0] >= 0 && g_gl[gd[0]].kind == K_SMALL) {
            const vtx_t *q = g_run[0].v;
            float qx = (q[0].x + q[1].x) * 0.5f, qy = (q[0].y + q[2].y) * 0.5f, bd = 1e9f; const float *bb = NULL;
            for (int i = 0; i < 32; i++) {
                if (g_rbtn_frame[i] != g_frame) continue;
                float d = hypotf(g_rbtn[i][0] - qx, g_rbtn[i][1] - qy);
                if (d < 6.0f && d < bd) { bd = d; bb = g_rbtn[i]; }
            }
            if (bb) {
                const glyph_t *G = &g_gl[gd[0]]; float k = 1.0f / g_R;
                px[0] = bb[0] - (G->is[2] * 0.5f - G->ox) * k * es[0];
                base = bb[1] + (G->oy - G->is[3] * 0.5f) * k * ey[0];
            }
        }
        /* "Secured" beside the title screen's security token: its capitals' middle on the token's (it sat low) */
        if (g_canvas_pass && g_tok_frame == g_frame && gd[0] >= 0 && g_gl[gd[0]].kind == K_SMALL && g_run[0].v[0].x >= g_tok[0] - 2 &&
            g_run[0].v[0].x <= g_tok[0] + 30 && g_run[0].v[0].y < g_tok[3] && g_run[0].v[2].y > g_tok[2]) {
            int hg = cap_glyph(g_gl[gd[0]].set);
            if (hg >= 0) {
                const glyph_t *H = &g_gl[hg]; float k = 1.0f / g_R;
                float mid = base - (H->oy - H->is[3] * 0.5f) * k * ey[0];
                base += g_tok[1] - mid;
            }
        }
        if (g_canvas_pass && n > 1 && gd[0] >= 0 && g_gl[gd[0]].kind == K_SMALL) {
            hint_label_t *L = &g_hlabels[g_nhlabel++ & 15];
            L->x = g_run[0].v[0].x; L->bl = g_run[0].bl; L->base = base; L->frame = g_frame;
        }
        /* the name in a selected bar of the character list: raised with it by the game, so put back down with it */
        if (g_canvas_pass && g_hl_frame == g_frame && g_run[0].v[0].x >= g_hl[0] - 1 && g_run[0].v[0].x <= g_hl[2] &&
            g_run[0].v[0].y >= g_hl[1] - 1.5f && g_run[0].v[2].y <= g_hl[3] + 0.5f) {
            for (int i = 0; i < n; i++) px[i] += 1;
            base += 1;
        }
        /* a slash on its own, between the numbers of a count the game draws as a fraction (33/50 in the item list's
         * title, the 33 raised, the 50 lowered): in the font's own characters, the numbers' font's slash (outlined as
         * they are), at their size (the game's slash is as tall as their cells), centred on the game's, leaning more */
        int fs = g_cp0_fslash >= 0 ? g_cp0_fslash : g_cp0['/'];
        if (g_canvas_pass && g_natural && n == 1 && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL && g_gl[g_run[0].g].cp == '/' && fs >= 0) {
            const vtx_t *q = g_run[0].v; const glyph_t *G = &g_gl[fs], *gs = &g_gl[g_run[0].g];
            float kk = 1.0f / g_R;
            /* where the game's slash is inside its rectangle (its glyph's ink box), and how tall: ours there */
            int rr[4]; rect_of(q, rr);
            float sxq = (q[1].x - q[0].x) / rr[2], syq = (q[2].y - q[0].y) / rr[3];
            float cx = q[0].x + (gs->cx + gs->cw * 0.5f - rr[0]) * sxq, cy = q[0].y + (gs->cy + gs->ch * 0.5f - rr[1]) * syq;
            gd[0] = fs;
            es[0] = ey[0] = (q[2].y - q[0].y) / 23.0f * 1.2f;   /* about the digits' scale: their cells are 23 texels tall */
            /* (a little right of the game's: its numbers, in the font's spacing, sit further right below than above) */
            px[0] = cx + (G->ox - G->is[2] * 0.5f) * kk * es[0] + 0.2f * G->is[3] * kk * ey[0];
            base = cy + (G->oy - G->is[3] * 0.5f) * kk * ey[0];
            g_skew = 0;
        }
        /* a colon on its own in a menu: perhaps a hint's (after its key): noted, for the key next frame */
        if (g_canvas_pass && n == 1 && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL && g_gl[g_run[0].g].cp == ':') {
            g_hint_colon_x = ink_left(&g_run[0]); g_hint_colon_bl = g_run[0].bl; g_hint_colon_frame = g_frame;
            /* (a hint's: its key drawn just left of it this frame; then on the middle of its label's capitals, as
             * the key is: the label the game draws a pixel lower than the two) */
            float tb;
            if (g_hint_key_frame == g_frame && g_run[0].v[0].x > g_hint_key_x && g_run[0].v[0].x - g_hint_key_x < 40 &&
                fabsf(g_run[0].bl - g_hint_key_bl) < 3 && hint_label_base(g_run[0].v[1].x, g_run[0].bl, &tb)) {
                int hg = cap_glyph(g_gl[g_run[0].g].set);
                if (hg >= 0 && gd[0] >= 0) {
                    const glyph_t *H = &g_gl[hg], *C = &g_gl[gd[0]]; float k = 1.0f / g_R;
                    float target = tb - (H->oy - H->is[3] * 0.5f) * k * ey[0], mid = base - (C->oy - C->is[3] * 0.5f) * k * ey[0];
                    base += target - mid;
                }
            }
        }
        /* a menu hint's key: a "+" on its own ("+ : Sort", its colon drawn apart), or starting a run with its colon
         * ("+:Settings Management" on the character list). The controller button bound to the same thing (the
         * window's options), as the PS2 version drew it, when one is chosen, centred where the game's "+" is, not
         * leaning; it, or the "+", centred on the colon's middle (the game's "+" sits low) */
        float dy0 = 0, dy1 = 0;                         /* (the key's own move up or down, and its colon's: the rest stay on the line) */
        int with_colon = n >= 2 && g_run[1].g >= 0 && g_gl[g_run[1].g].cp == ':';
        /* (a "+" on its own is a hint's key only with its colon just right of it, on its line, noted last frame: not
         * the quantity's + and - above and below a number in the sell menu, a plus and nothing more) */
        int lone_hint = n == 1 && g_hint_colon_frame + 1 >= g_frame && g_hint_colon_x > g_run[0].v[0].x &&
                        g_hint_colon_x - g_run[0].v[1].x < 40 && fabsf(g_hint_colon_bl - g_run[0].bl) < 3;
        if (g_canvas_pass && !g_view_key_run && (lone_hint || with_colon) && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL && g_gl[g_run[0].g].cp == '+' &&
            (g_gl[g_run[0].g].set == SET_SMALL || g_gl[g_run[0].g].set == SET_SMALL + 1)) {
            int si = g_gl[g_run[0].g].set - SET_SMALL;
            /* (the controller's button; else the keyboard's key, Numpad +, as a keycap; else the game's "+") */
            int pg = g_prompt >= 0 ? g_prompt_gl[si][PROMPT_BUTTON[g_prompt_style][g_prompt]] : g_prompt_key ? g_prompt_gl[si][8] : -1;
            float k = 1.0f / g_R;
            if (pg >= 0) {
                const vtx_t *q = g_run[0].v; const glyph_t *G = &g_gl[pg], *gs = &g_gl[g_run[0].g];
                int rr[4]; rect_of(q, rr);
                float sxq = (q[1].x - q[0].x) / rr[2], cx = q[0].x + (gs->cx + gs->cw * 0.5f - rr[0]) * sxq;
                gd[0] = pg;
                es[0] = ey[0];                          /* (its own shape: never narrowed with a label that is) */
                px[0] = cx + (G->ox - G->is[2] * 0.5f) * k * es[0];
                /* snug against its colon ("(Y): Sort", not "(Y) : Sort"): its outline meeting the colon's, the colon
                 * and the label where the game puts them */
                if (with_colon && gd[1] >= 0)           /* (its colon in the run: where that is drawn) */
                    px[0] = px[1] - g_gl[gd[1]].ox * k * es[1] - (G->is[2] - G->ox) * k * es[0];
                else if (g_hint_colon_frame + 1 >= g_frame && g_hint_colon_x > cx && g_hint_colon_x - cx < 40 && fabsf(g_hint_colon_bl - g_run[0].bl) < 3)
                    px[0] = g_hint_colon_x - (G->is[2] - G->ox) * k * es[0];
                g_skew = 0;
            }
            /* on the middle of the text's capitals (an H of the same font; a glyph's middle is its bitmap's: its
             * outline is even round it), and its colon with it, when drawn in the same run */
            int hg = cap_glyph(g_gl[g_run[0].g].set);
            if (hg >= 0) {
                const glyph_t *H = &g_gl[hg], *G = &g_gl[gd[0]];
                float hm = (H->oy - H->is[3] * 0.5f) * k;
                /* (its colon apart, "+ : Sort": the label's own baseline, which the game puts a pixel lower) */
                float tb;
                float lift = !with_colon && hint_label_base(g_hint_colon_x + 4, g_run[0].bl, &tb) ? tb - base : 0;
                dy0 = ((G->oy - G->is[3] * 0.5f) * k - hm) * ey[0] + lift;
                if (with_colon && gd[1] >= 0) { const glyph_t *C = &g_gl[gd[1]]; dy1 = ((C->oy - C->is[3] * 0.5f) * k - hm) * ey[1]; }
            }
            g_hint_key_x = g_run[0].v[1].x; g_hint_key_bl = g_run[0].bl; g_hint_key_frame = g_frame;
            if (pg >= 0) art_run = 1;
        }
        /* the Change View hint's key (view_hint): the camera's button or key in the "+"'s place, centred on its cell,
         * a little larger than a hint's (beside the creator's larger script) */
        if (g_view_key_run && gd[0] >= 0) {
            int si = g_gl[g_run[0].g].set - SET_SMALL;
            int vg = si >= 0 && si < 2 ? g_view_gl[si][g_view_pad ? g_prompt_style : 3] : -1;
            if (vg >= 0) {
                const glyph_t *G = &g_gl[vg]; const vtx_t *q = g_run[0].v; float k = 1.0f / g_R;
                gd[0] = vg; ey[0] *= VIEW_KEY_K; es[0] = ey[0];
                float cx = (q[0].x + q[1].x) * 0.5f, cy = (q[0].y + q[2].y) * 0.5f;
                px[0] = cx + (G->ox - G->is[2] * 0.5f) * k * es[0];
                dy0 = cy - (base - (G->oy - G->is[3] * 0.5f) * k * ey[0]);
                g_skew = 0; art_run = 1;
            } else hid[0] = 1;
        }
        /* the character creator's "Press the + Key to": the key in place of "the + Key" (see g_kp_x0) */
        int small_run = g_canvas_pass && g_run[0].g >= 0 && g_gl[g_run[0].g].kind == K_SMALL &&
                        (g_gl[g_run[0].g].set == SET_SMALL || g_gl[g_run[0].g].set == SET_SMALL + 1);
        int kp_recent = g_kp_frame != ~0u && g_kp_frame + 1 >= g_frame;
        if (small_run && n == 4 && run_says(n, "+Key")) g_name_frame = g_frame;
        if (small_run && g_hdart && n == 4 && run_says(n, "+Key")) {
            int si = g_gl[g_run[0].g].set - SET_SMALL;
            int pg = g_prompt >= 0 ? g_prompt_gl[si][PROMPT_BUTTON[g_prompt_style][g_prompt]] : g_prompt_key ? g_prompt_gl[si][8] : -1;
            g_kp_x0 = g_run[0].v[0].x; g_kp_x1 = g_run[n - 1].v[1].x; g_kp_bl = g_run[0].bl; g_kp_frame = g_frame;
            if (pg >= 0) {
                const glyph_t *G = &g_gl[pg]; float k = 1.0f / g_R;
                /* the letters' spacing as laid out ("Key"), for the word after the key */
                float sp = gd[1] >= 0 && gd[2] >= 0 ? (px[2] - px[1]) - g_gl[gd[1]].adv * es[1] : 0;
                gd[0] = pg; es[0] = ey[0];
                /* after "Press" as drawn, a space of the game's; else where the game's "+" is */
                /* (and on the line's baseline: the game draws "+Key" a pixel above "Press the") */
                if (g_kp_press_frame != ~0u && g_kp_press_frame + 1 >= g_frame) { px[0] = g_kp_press + g_kp_gap + G->ox * k * es[0]; base = g_kp_press_base; }
                int hg = cap_glyph(g_gl[g_run[0].g].set);   /* (on the middle of the text's capitals, as a hint's key) */
                if (hg >= 0) { const glyph_t *H = &g_gl[hg]; dy0 = ((G->oy - G->is[3] * 0.5f) - (H->oy - H->is[3] * 0.5f)) * k * ey[0]; }
                /* then the word: the keyboard's "Key" (the game's), a controller's "button" (letters of the same set,
                 * in the run's place), a space after the key */
                float pen = px[0] + (G->is[2] - G->ox) * k * es[0] + g_kp_gap;
                const char *word = g_prompt >= 0 ? "button" : "key";
                int nw = (int)strlen(word), ok = 1;
                for (int j = 0; j < nw && ok; j++) ok = g_smallcp[si][(unsigned char)word[j]] >= 0;
                if (!ok) { for (int i = 1; i < n; i++) hid[i] = 1; pen -= g_kp_gap; }
                else {
                    float s1 = es[1], y1 = ey[1];
                    for (int j = 0; j < nw; j++) {
                        int i = 1 + j;
                        if (i >= n) { g_run[i] = g_run[n - 1]; hid[i] = 0; }
                        g_run[i].g = gd[i] = g_smallcp[si][(unsigned char)word[j]]; es[i] = s1; ey[i] = y1;
                        px[i] = pen; pen += g_gl[gd[i]].adv * es[i] + sp;
                    }
                    for (int i = 1 + nw; i < n; i++) hid[i] = 1;
                    if (1 + nw > n) n = 1 + nw;
                    pen -= sp;
                }
                /* (the game's colour for the key's words is a yellowish one: the rest of the hint's, white) */
                for (int i = 0; i < n; i++) for (int v = 0; v < 4; v++) g_run[i].v[v].c = (g_run[i].v[v].c & 0xff000000) | 0x808080;
                g_kp_end = pen; g_kp_end_frame = g_frame;
                g_skew = 0; art_run = 1;
            }
        } else if (small_run && g_hdart && kp_recent && n > 3 && gd[n - 4] >= 0 && gd[n - 1] >= 0 && gd[n - 2] >= 0 && gd[n - 3] >= 0 &&
                   g_gl[gd[n - 1]].cp == 'e' && g_gl[gd[n - 2]].cp == 'h' && g_gl[gd[n - 3]].cp == 't' && fabsf(g_run[0].bl - g_kp_bl) < 3 &&
                   g_run[n - 1].v[1].x <= g_kp_x0 + 0.5f && g_run[n - 1].v[1].x > g_kp_x0 - 12) {
            /* "Press the": without "the"; where "Press" ends as drawn, for the key */
            float k = 1.0f / g_R;
            g_kp_gap = fmaxf(2.0f, g_kp_x0 - g_run[n - 1].v[1].x);
            for (int i = n - 3; i < n; i++) hid[i] = 1;
            const glyph_t *L = &g_gl[gd[n - 4]];
            g_kp_press = px[n - 4] + (L->is[2] - L->ox) * k * es[n - 4]; g_kp_press_base = base; g_kp_press_frame = g_frame;
        } else if (small_run && g_hdart && kp_recent && g_kp_end_frame != ~0u && g_kp_end_frame + 1 >= g_frame && gd[0] >= 0 &&
                   fabsf(g_run[0].bl - g_kp_bl) < 3 && g_run[0].v[0].x >= g_kp_x1 - 0.5f && g_run[0].v[0].x < g_kp_x1 + 12) {
            /* "to" after it: as far from the key as the game's from its "Key" */
            float k = 1.0f / g_R; const glyph_t *F = &g_gl[gd[0]];
            float sh = g_kp_end + (g_run[0].v[0].x - g_kp_x1) - (px[0] - F->ox * k * es[0]);
            for (int i = 0; i < n; i++) px[i] += sh;
        }
        if (!art_run) {                               /* (as the game drew them: its vertices, its states) */
            after_draw(d, s); memset(&s, 0, sizeof s);
            /* (the Help window's title, the network window hidden: moved as far as its window grew, as in layout_menu) */
            float dx = 0;
            const float *nb = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
            float gr = g_run[n - 1].v[1].x;
            if (!g_net_window && g_canvas_pass && nb && g_run[0].g >= 0 && g_gl[g_run[0].g].set == SET_TITLE && gr <= nb[0] + 0.5f &&
                gr >= nb[0] - 200 && g_run[0].v[0].y >= nb[1] - 8 && g_run[0].v[0].y <= nb[1] + 8)
                dx = nb[2] - (nb[0] - 2);
            for (int i = 0; i < n; i++) {
                vtx_t q[4]; memcpy(q, g_run[i].v, sizeof q);
                for (int k = 0; k < 4; k++) q[k].x += dx;
                if (g_run[i].tex) { draw_icon(d, g_run[i].tex, g_run[i].aref, q, 0, 0); continue; }
                ORIG(SetTex_t, V_SETTEX)(d, 0, g_font ? g_font : g_tex0);   /* (the game's font sheet) */
                ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, q, sizeof(vtx_t));
            }
            goto done;
        }
        /* the network panel's numbers (S, R, the %): the only menu text the game draws at alpha 0x90, in the top
         * right of the canvas. They can be made smaller (toward their right edge, on their baseline) or hidden. */
        float nl = 1e9f, nr = 0, nt = 1e9f, nb = -1e9f;
        for (int i = 0; i < n; i++) { nl = fminf(nl, g_run[i].v[0].x); nr = fmaxf(nr, g_run[i].v[1].x); nt = fminf(nt, g_run[i].v[0].y); nb = fmaxf(nb, g_run[i].v[2].y); }
        /* (in the window below its title, or, the window not drawn, known by their alpha) */
        if (g_canvas_pass && !g_net_dist_run && net_area(g_run[0].v) && g_gl[g_run[ref].g].set != SET_TITLE &&
            (net_inside(nl, nt, nr, nb, 0.5f) || (g_run[0].v[0].c >> 24) == 0x90))   /* (its title is the title sheet's; the
                                                                                     * distance xihdui draws in it is not a number) */ {
            net_seen(nl, nr, nt, nb);
            float fa = net_alpha();
            if (g_netnum_frame != g_frame) { g_netnum[0] = nl; g_netnum[1] = nt; g_netnum[2] = nr; g_netnum[3] = nb; g_netnum_frame = g_frame; }
            else { g_netnum[0] = fminf(g_netnum[0], nl); g_netnum[1] = fminf(g_netnum[1], nt); g_netnum[2] = fmaxf(g_netnum[2], nr); g_netnum[3] = fmaxf(g_netnum[3], nb); }
            if (net_dist()) netd = 1;                /* (the numbers come every frame, the window shown or not: the
                                                      * distance in their place) */
            if (!net_shown() || fa <= 0) goto done;
            if (fa < 1) for (int i = 0; i < n; i++) for (int v = 0; v < 4; v++) fade_c(&g_run[i].v[v].c, fa);
            float ax, ay, wx, wy;
            if (net_moving() && net_place(&ax, &ay, &wx, &wy)) {
                for (int i = 0; i < n; i++) { px[i] = wx + (px[i] - ax) * g_net_size; es[i] *= g_net_size; ey[i] *= g_net_size; }
                base = wy + (base - ay) * g_net_size;
            }
        }
        for (int i = 0; i < n; i++) if (g_run[i].g < 0) foreign = 1;
        float k = 1.0f / g_R;
        /* A faint pass of menu text (31: a third) is the shadow under a button label: drawn soft (several faint copies
         * around it), as it was when the whole menu was drawn small and stretched, so the label sits in its button.
         * Text a little less faint (40-5f) is text of its own, shown faint: the equipment menu's empty slots ("Head",
         * 49): drawn sharp, its fill alone (its dark outline, that faint, only smeared it). */
        DWORD a0 = g_run[0].v[0].c >> 24;
        int small = g_run[ref].g >= 0 && g_gl[g_run[ref].g].kind == K_SMALL;
        int on_tab = g_canvas_pass && small && g_gl[g_run[ref].g].set == SET_TITLE && tab_at(ink_left(&g_run[0]), g_run[ref].bl);
        int soft = g_canvas_pass && a0 < 0x40 && small, passes = soft ? 9 : 1;
        int faint = g_canvas_pass && a0 >= 0x40 && a0 < 0x60 && small;
        /* The macro book's buttons: the game draws no shadow under their labels, as it does under the command menu's
         * (a faint copy, 31808080, two pixels right and down): drawn here the same, softly, before the label */
        int shadowed = !soft && g_canvas_pass && g_run[ref].g >= 0 && g_gl[g_run[ref].g].set == SET_MACRO;
        if (shadowed) passes = 10;
        /* damage numbers a little nearer than names, so a name never covers the number popping up below it */
        g_nudge_extra = !g_canvas_pass && g_run[ref].g >= 0 && g_gl[g_run[ref].g].set == 1 ? 1.5f : 0.0f;
        g_defer = g_nudge_extra > 0 && !foreign;   /* (drawn after the names: see defer_draw) */
        ORIG(SetTex_t, V_SETTEX)(d, 0, (IDirect3DBaseTexture8 *)g_atlas);
        for (int p = 0; p < passes; p++) {
            int sh = shadowed && p < 9;              /* (the macro book's shadow passes, then its label) */
            float sx0 = soft || sh ? (p % 3 - 1) * 0.7f + (sh ? 2 : 0) : 0, sy0 = soft || sh ? (p / 3 - 1) * 0.7f + (sh ? 2 : 0) : 0;
            for (int layer = faint ? 1 : 0; layer < 2; layer++) {    /* all outlines in one draw, then all fills in another */
                for (int i = 0; i < n; i++) {
                    const elem_t *e = &g_run[i];
                    if (e->g < 0 || hid[i]) continue;
                    const glyph_t *g = &g_gl[gd[i]];
                    if (g->kind == K_SPACE) continue;
                    const uint16_t *sl = layer ? g->fs : g->is;
                    float x0 = px[i] - g->ox * k * es[i] + sx0, y0 = base - g->oy * k * ey[i] + sy0 + (i == 0 ? dy0 : i == 1 ? dy1 : 0);
                    if (g_canvas_pass && g->cp == '+' && g->set == 0) {   /* a plus beside digits ("54 +4"): on their middle */
                        int j = i + 1 < n && gd[i + 1] >= 0 && g_gl[gd[i + 1]].cp < 128 && isdigit(g_gl[gd[i + 1]].cp) ? i + 1 : i && gd[i - 1] >= 0 && g_gl[gd[i - 1]].cp < 128 && isdigit(g_gl[gd[i - 1]].cp) ? i - 1 : -1;
                        if (j >= 0) {
                            const glyph_t *D = &g_gl[gd[j]];
                            y0 += (D->is[3] * 0.5f - D->oy) * k * ey[j] - (g->is[3] * 0.5f - g->oy) * k * ey[i];
                        }
                    }
                    if (g_canvas_pass && g->kind == K_SMALL && g->set < 8 && g_flat_desc[g->set] > 0) {
                        float over = (g->is[3] - g->oy) - g_flat_desc[g->set];   /* a round letter's dip below the baseline */
                        if (over > 0 && over <= 4) y0 -= 0.5f * over * k * ey[i];
                    }
                    vtx_t src = e->v[0];
                    if (soft) src.c = (src.c & 0xffffff) | ((a0 / 10) << 24);   /* together, lighter than the game's */
                    if (sh) src.c = 0x00808080 | ((0x31 / 10) << 24);
                    if (on_tab && !layer) src.c = (src.c & 0xffffff) | ((DWORD)(a0 * TAB_OUTLINE) << 24);
                    add_quad(&g_batch, x0, y0, x0 + sl[2] * k * es[i], y0 + sl[3] * k * ey[i],
                             sl[0] / g_aw, sl[1] / g_ah, (sl[0] + sl[2]) / g_aw, (sl[1] + sl[3]) / g_ah, &src);
                    if (layer && p == passes - 1) g_stats_glyphs++;
                }
                draw_batch(d, &g_batch);
            }
        }
        g_nudge_extra = 0; g_skew = 0; g_defer = 0; g_retitled = 0;
        if (foreign) {                                    /* icons: moved with the name, at its size and their own */
            int nset = g_gl[g_run[ref].g].set < STYLE_MENU ? g_gl[g_run[ref].g].set : 0;
            float isz = g_canvas_pass ? 1 : g_size[nset] * g_icon_size;
            for (int i = 0; i < n; i++) {
                const vtx_t *q = g_run[i].v;
                if (g_run[i].g >= 0) continue;
                float dx = px[i] - q[0].x;
                if (g_run[i].tex && isz != 1) {           /* (its middle as far over the baseline as the name's size puts it) */
                    vtx_t z[4]; memcpy(z, q, sizeof z);
                    float w = (q[1].x - q[0].x) * isz, h = (q[2].y - q[0].y) * isz, my = base + ((q[0].y + q[2].y) * 0.5f - base) * g_size[nset];
                    z[0].x = z[2].x = px[i]; z[1].x = z[3].x = px[i] + w; z[0].y = z[1].y = my - h * 0.5f; z[2].y = z[3].y = my + h * 0.5f;
                    draw_icon(d, g_run[i].tex, g_run[i].aref, z, 0, 1); continue;
                }
                if (g_run[i].tex) { draw_icon(d, g_run[i].tex, g_run[i].aref, q, dx, 1); continue; }
                ORIG(SetTex_t, V_SETTEX)(d, 0, (IDirect3DBaseTexture8 *)g_hd);
                draw_quad(d, q[0].x + dx, q[0].y, q[1].x + dx, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q);
            }
        }
        g_stats_runs++;
    }
done:
    cr_note(CR_BIND, g_bound0, 0, 1);
    ORIG(SetTex_t, V_SETTEX)(d, 0, g_bound0);
    after_draw(d, s);
    release_run(n);
    g_run_dir = 0;
    g_in_flush = 0;
    /* the distance row: a run of its own, from where the name starts (5 in from the window's left), on the name's
     * last line's baseline as the game drew it (its letters' tops 12 below the window's top, the baseline 10 below
     * that; a long name's second line 18) before it went up a row, and a pixel lower */
    float tt_bl = g_tw[1] + (g_tw_ny_prev > 0 ? g_tw_ny_prev : 12) + 11;
    if (tt && (g_nrun = target_text_run(g_tw[0] + 5, g_tw[2] - 5, tt_bl, tt_v)) > 0) {
        g_run_dir = -1; g_why = "distance row";
        g_run_centre_dot = 1; flush_impl(d); g_run_centre_dot = 0;
        g_tt_frame = g_frame;
    }
    /* the distance in the network window, once a frame (after its title, or in place of its numbers, which the game
     * draws every frame, the window shown or not): faded with the window as the numbers are (netfade), else always
     * shown; either way it is xihdui's, so xirange draws none of its own */
    if (netd && g_net_dist_frame != g_frame) {
        g_net_dist_frame = g_frame; g_tt_frame = g_frame;
        if (net_alpha() > 0 && (g_nrun = net_dist_run(tt_v)) > 0) {
            g_run_dir = -1; g_why = "distance (network window)";
            g_net_dist_run = g_run_centre_dot = 1; flush_impl(d); g_net_dist_run = g_run_centre_dot = 0;
        }
    }
    if (vh && g_view_frame != g_frame) { g_view_frame = g_frame; view_hint(d, tt_v); }
}

/* The title screen: the game lays it out for a 4:3 screen and stretches that across any other, its pictures with it (the logo a
 * third too wide at 16:9). Its pictures are drawn as they are on a 4:3 screen: as much narrower as the screen is wider, the
 * logo and the words under it about the logo's middle (the menu's), the expansions' banners and the small icons keeping their
 * right edges, a button as wide as before with its ends round. On a 4:3 screen nothing changes. Its letters are xihdui's own,
 * in their font's proportions already. (The same sheet on the character list is drawn as it is: not stretched.) */
static unsigned g_title_frame = ~0u; static float g_logo_cx;
static int title_shape(const vtx_t *q, vtx_t *o) {
    float f = title_stretch(hdui_screen_aspect());
    if (fabsf(f - 1) < 0.01f || !g_hdart || !g_tex0) return 0;
    int b = g_bound_repl >= 0 && g_bound_repl < g_nrepl ? g_repl[g_bound_repl].bars : 0, up = recent(g_title_frame);
    float x0 = q[0].x, x1 = q[1].x, w = x1 - x0, h = q[2].y - q[0].y;
    if (b != BARS_LOGO && !up) return 0;
    D3DSURFACE_DESC td;
    if (IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td))) return 0;
    float u = q[0].u * td.Width, tu = (q[1].u - q[0].u) * td.Width, tv = (q[2].v - q[0].v) * td.Height;
    if (tu < 8 || tv < 8 || w < 4 || h < 4) return 0;
    float r = (w / tu) / (h / tv) * hdui_canvas_stretch();     /* (how much wider than tall its texels are on the screen) */
    if (b == BARS_LOGO) {
        if (tu > 512 && tv > 256) {
            if (fabsf(r / f - 1) > 0.05f) return 0;          /* (the character list's: not stretched) */
            g_title_frame = g_frame; g_logo_cx = (x0 + x1) * 0.5f;
        } else if (!up || r < 0.5f * (1 + f)) return 0;
        x0 = g_logo_cx + (x0 - g_logo_cx) / f; x1 = g_logo_cx + (x1 - g_logo_cx) / f;
    } else if (b == BARS_TITLEBTN) {                         /* (three pieces: an end, the middle, stretched, an end) */
        if (tu > 90 && u < 1) x1 = x0 + w / f;
        else if (tu > 90) x0 = x1 - w / f;
        else { float d = TITLEBTN_END * h * (f - 1) / hdui_canvas_stretch(); x0 -= d; x1 += d; }
    } else if ((td.Width == 256 && fabsf(tu - 240) < 1 && fabsf(tv - 48) < 1) ||      /* (a banner: its sheet 256 or 64 tall) */
               (td.Width == 32 && td.Height == 32 && tu > 31 && tv > 31 && fabsf(r / f - 0.945f) < 0.08f) ||    /* (an icon) */
               (b == BARS_TOKEN && fabsf(r / f - 0.945f) < 0.08f))
        x0 = x1 - w / f;
    else return 0;
    memcpy(o, q, 4 * sizeof *o);
    o[0].x = o[2].x = x0; o[1].x = o[3].x = x1;
    return 1;
}

/* The Change View hint (see g_view_gl), where the PS2 version drew it: below the help line's band, toward the right,
 * "Change View" in the creator's own script (set 6, the colour and opacity of its stats, tm) and the camera's button before it. Two runs of
 * their own: the words, then the key (a "+" of the menu font, drawn as the button, see the run's key) */
/* the character creator's "Face 7 ..." drawn by the game (no font for its letters: the atlas's set 6 is then the game's own,
 * enlarged): the Change View hint drawn at its first four, once a frame */
static void info_letter(IDirect3DDevice8 *d, const vtx_t *q) {
    static int at; static float lx, ly;
    int gi = find_title(q, SET_INFO);
    if (gi < 0) { at = 0; return; }
    if (at && (fabsf(q[2].y - ly) > 12 || q[0].x < lx - 8 || q[0].x > lx + 8)) at = 0;
    at = g_gl[gi].cp == (unsigned char)"Face"[at] ? at + 1 : g_gl[gi].cp == 'F';
    lx = q[1].x; ly = q[2].y;
    if (at < 4) return;
    at = 0;
    if (g_view_frame == g_frame || !view_wanted()) return;
    g_view_frame = g_frame;
    vtx_t tm = q[0];
    sync(d);
    g_t_layout -= now_ms();
    view_hint(d, tm);
    g_t_layout += now_ms();
}
static void view_hint(IDirect3DDevice8 *d, vtx_t tm) {
    static const char text[] = "Change View";
    int gc = g_info_cp['C'];
    if (gc < 0 || g_s3plus < 0) return;
    canvas_t cv = canvas();
    if (cv.w <= 0) return;
    const float right = view_right(cv), bl = view_baseline(cv);
    float w = 0;
    for (const char *c = text; *c; c++) {
        int gi = *c == ' ' ? -1 : g_info_cp[(unsigned char)*c];
        w += gi < 0 ? 6 : g_gl[gi].cw - 1;
    }
    float pen = right - w, start = pen; int m = 0;
    for (const char *c = text; *c && m < MAXRUN; c++) {
        int gi = *c == ' ' ? -1 : g_info_cp[(unsigned char)*c];
        if (gi < 0) { pen += 6; continue; }
        const glyph_t *G = &g_gl[gi];
        elem_t *e = &g_run[m++];
        e->g = gi; e->tex = NULL; e->aref = 0; e->bl = bl;
        float x0 = pen, x1 = pen + G->cw, y0 = bl - G->base, y1 = y0 + G->ch;
        float u0 = G->cx / 256.0f, u1 = (G->cx + G->cw) / 256.0f, v0 = G->cy / 256.0f, v1 = (G->cy + G->ch) / 256.0f;
        e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0; e->v[0].u = u0; e->v[0].v = v0;
        e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0; e->v[1].u = u1; e->v[1].v = v0;
        e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1; e->v[2].u = u0; e->v[2].v = v1;
        e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1; e->v[3].u = u1; e->v[3].v = v1;
        pen = x1 - 1;
    }
    if (!m) return;
    /* (the game draws the line it follows in its panel's viewport: the whole canvas while the hint is drawn) */
    D3DVIEWPORT8 vp0, vp; IDirect3DDevice8_GetViewport(d, &vp0);
    D3DSURFACE_DESC rd; IDirect3DSurface8 *rt = NULL;
    vp = vp0;
    if (SUCCEEDED(IDirect3DDevice8_GetRenderTarget(d, &rt)) && rt) {
        if (SUCCEEDED(IDirect3DSurface8_GetDesc(rt, &rd))) { vp.X = 0; vp.Y = 0; vp.Width = rd.Width; vp.Height = rd.Height; }
        IDirect3DSurface8_Release(rt);
    }
    g_own++; IDirect3DDevice8_SetViewport(d, &vp); g_own--;
    g_nrun = m; g_run_dir = 0; g_why = "change view hint"; flush_impl(d);
    /* the key: centred on the capitals' middle, its outline 4 left of the words */
    const glyph_t *P = &g_gl[g_s3plus], *C = &g_gl[gc];
    float cy = bl - (C->base - 1) * 0.5f, kw = P->cw * VIEW_KEY_K;
    elem_t *e = &g_run[0];
    e->g = g_s3plus; e->tex = NULL; e->aref = 0;
    float x1 = start - 4, x0 = x1 - kw, y0 = cy - P->ch * 0.5f, y1 = cy + P->ch * 0.5f;
    e->bl = y1;
    e->v[0] = tm; e->v[0].x = x0; e->v[0].y = y0;
    e->v[1] = tm; e->v[1].x = x1; e->v[1].y = y0;
    e->v[2] = tm; e->v[2].x = x0; e->v[2].y = y1;
    e->v[3] = tm; e->v[3].x = x1; e->v[3].y = y1;
    /* (the "+"'s own cell on its sheet: a run is measured by its cells, and the next run on the line follows it) */
    float u0 = P->cx / 256.0f, u1 = (P->cx + P->cw) / 256.0f, v0 = P->cy / 256.0f, v1 = (P->cy + P->ch) / 256.0f;
    e->v[0].u = u0; e->v[0].v = v0; e->v[1].u = u1; e->v[1].v = v0; e->v[2].u = u0; e->v[2].v = v1; e->v[3].u = u1; e->v[3].v = v1;
    g_nrun = 1; g_run_dir = 0; g_why = "change view key";
    g_view_key_run = 1; flush_impl(d); g_view_key_run = 0;
    g_own++; IDirect3DDevice8_SetViewport(d, &vp0); g_own--;
}

/* a letter of the Help line (the big font, in the Help window's band, left of the network window): noted, and the
 * line drawn by hdui at the first of them each frame (returns 1: the game's letter is not drawn) */
static int help_letter(IDirect3DDevice8 *self, const vtx_t *q) {
    const float *b = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
    if (!b || !g_tex0 || IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE) return 0;
    float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
    if (w < 8 || w > 24 || h < 8 || h > 24 || q[0].y < b[1] - 8 || q[2].y > b[3] + 3 || q[0].x < 120 || q[1].x > b[0] + 14) return 0;
    D3DSURFACE_DESC td;
    if (FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) || td.Width < 1024) return 0;   /* (the big font's sheet) */
    if (g_nhf < HMAX) {
        hglyph_t *g = &g_hf[g_nhf++];
        g->off = q[0].x; g->w = w; g->y0 = q[0].y; g->y1 = q[2].y; g->u0 = q[0].u; g->v0 = q[0].v; g->u1 = q[1].u; g->v1 = q[2].v; g->c = q[0].c;
    }
    if (g_hdrawn == g_frame) return 1;
    if (!g_nhs || !g_hfull || isnan(g_hstart)) return 0;   /* (a line not whole yet: the game's, as it draws it) */
    if (big_font() != g_hs_bf || (g_hs_bf && g_tracking[STYLE_BIG] != g_hs_trk)) help_relayout();   /* (the spacing changed) */
    /* The whole line is known: hdui draws all of it now, under the states the game set for its letters, and scrolls
     * it itself, by the clock (not following the game's own scroll, which is for its narrower window and moves in
     * uneven steps): it holds at its start, glides left at an even speed (55 pixels a second) until its end reaches the window's right
     * edge, holds there, fades out, and starts again, fading in; a line that fits does not move. */
    /* the Help window's right edge: the network window's right edge when the Help window is widened into its place,
     * else its own (just left of the network window) */
    float wr = g_net_window ? b[0] - 2 : b[2];
    /* the line shows where the game's would: from the left edge of the viewport the game clips it to (x 136 in a
     * window from 129.5), to as far in from the window's (widened) right edge */
    D3DVIEWPORT8 vp0, vp1;
    g_own++;
    int have_vp = SUCCEEDED(IDirect3DDevice8_GetViewport(self, &vp0)) && vp0.Width > 100 && vp0.Width < 1000;
    g_own--;
    /* (the game's right edge is a pixel nearer its window's edge than its left: here the right mirrors the left, 6.5
     * in, and half a pixel more for the first letter's ink sitting inside its cell: measured, 27 pixels a side at 4K) */
    float L = have_vp ? (float)vp0.X : g_hstart + g_hs[0].off - 4, R = wr - 7.0f;
    /* its end: the last letter's ink (to the right of its last column: its advance less 4 texels) a pixel inside the
     * right edge, so it is not clipped */
    const hglyph_t *last = &g_hs[g_nhs - 1];
    float ink_r = last->off + big_step(help_code(last), ' ', last->w) - 4.0f * last->w / 32;
    float need = fmaxf(0, g_hstart + ink_r - (R - 1.0f)), d = g_hstart, fade = 1;
    if (need > 0) {
        const double HOLD = 2000, SPEED = 0.055, FADE = 300;  /* ms; canvas pixels a ms (55 a second); ms */
        double since = help_since(), run = need / SPEED, cycle = HOLD + run + HOLD + FADE, tt = fmod(fmax(0, since), cycle);
        d = g_hstart - (float)fmin(need, fmax(0, tt - HOLD) * SPEED);
        if (tt > cycle - FADE) fade = (float)((cycle - tt) / FADE);                       /* fading out */
        else if (since > cycle && tt < FADE) fade = (float)(tt / FADE);                   /* back at the start, fading in */
    }
    HLOG("draw at %.2f, fade %.2f (window %.1f-%.1f)", d, fade, L, R);
    /* the game's viewport, widened to the window's new right edge while the line is drawn (clipped at R below) */
    int vp_set = 0;
    g_own++;
    if (have_vp && vp0.X + vp0.Width < (DWORD)ceilf(R)) {
        vp1 = vp0; vp1.Width = (DWORD)ceilf(R) + 1 - vp0.X;
        vp1.Width = far_edge(canvas().w, vp1.X, vp1.Width);
        vp_set = SUCCEEDED(IDirect3DDevice8_SetViewport(self, &vp1));
    }
    g_own--;
    vtx_t c[4];
    for (int i = 0; i < g_nhs; i++) {
        const hglyph_t *g = &g_hs[i];
        float x0 = d + g->off, x1 = x0 + g->w;
        if (x1 <= L || x0 >= R) continue;
        float cx0 = fmaxf(x0, L), cx1 = fminf(x1, R), du = (g->u1 - g->u0) / g->w;
        for (int k = 0; k < 4; k++) {
            c[k] = q[k];
            c[k].x = k & 1 ? cx1 : cx0; c[k].y = (k & 2 ? g->y1 : g->y0) + big_lift(help_code(g), g->y1 - g->y0); c[k].c = g->c;
            if (fade < 1) {                               /* (the game adds the line onto what is behind: fainter is darker) */
                DWORD cc = c[k].c;
                c[k].c = (cc & 0xff000000) | (DWORD)(((cc >> 16) & 255) * fade) << 16 | (DWORD)(((cc >> 8) & 255) * fade) << 8 | (DWORD)((cc & 255) * fade);
            }
            c[k].u = g->u0 + ((k & 1 ? cx1 : cx0) - x0) * du; c[k].v = k & 2 ? g->v1 : g->v0;
            BIG_INSET(c[k], g);                       /* (half an HD texel inside its cell, as in hk_DPUP) */
        }
        ORIG(DPUP_t, V_DPUP)(self, D3DPT_TRIANGLESTRIP, 2, c, sizeof(vtx_t));
    }
    if (vp_set) { g_own++; IDirect3DDevice8_SetViewport(self, &vp0); g_own--; }
    g_hdrawn = g_frame;
    return 1;
}

/* The title and character screens' bottom line (the big font, along the bar at the bottom): the game draws all of
 * a long line every frame and moves it two pixels a frame as a ticker, looping (made for 30 frames a second: at
 * 120 it races, in whole-pixel steps). With the revamped Help scroll it is drawn as the Help line is: by hdui, by
 * the clock, from last frame's letters (their text and the game's spacing): from as far in from the bar's left as
 * it ends from its right, holding, gliding at 55 pixels a second, holding at its end, fading out and in again. A
 * line that fits is the game's (it centres it). Returns 1: the game's letter is not drawn. */
#define BAR_MAX 512
static hglyph_t g_bf[2][BAR_MAX]; static int g_nbf[2]; static unsigned g_bf_frame = ~0u; static int g_bfi;
static hglyph_t g_bl[BAR_MAX]; static int g_nbl; static char g_bl_text[BAR_MAX + 1]; static float g_bl_w;
static float g_bl_x0, g_bl_gw;                   /* the line's first letter and its width, as the game laid it out */
static int64_t g_bl_q; static unsigned g_bl_drawn = ~0u;
static const vtx_t *g_big_q;                    /* the big-font letter being drawn, as the game gave it (or NULL) */
/* a big-font letter of the bottom line: in the bar's band, the line's colour, the big font's sheet, out of the game */
static int bar_band(const vtx_t *q) {
    float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
    if (w < 8 || w > 24 || fabsf(w - h) > 0.5f || !at_bar(canvas(), q[0].y, q[2].y)) return 0;
    /* (its letters are grey at half alpha, 80808080, as the menus' titles; the chat log's, whose last rows reach this
     * band too, are at 7f: without this, with the network window not drawn, a chat row was taken for the line) */
    if (q[0].c != 0x80808080) return 0;
    if (g_nbox[2] > g_nbox[0] || !g_tex0 || IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE) return 0;   /* (no network window: not in the game) */
    D3DSURFACE_DESC td;
    return SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width == 2048 && td.Height == 4096;
}
/* at a frame's first letter of the line (before it is placed: hk_DPUP centres a line that fits by it), the line
 * made from last frame's letters */
static void bar_new_frame(void) {
    if (g_bf_frame != g_frame) {                        /* a new frame: last frame's letters make the line */
        g_bfi ^= 1; g_nbf[g_bfi] = 0; g_bf_frame = g_frame;
        const hglyph_t *L = g_bf[g_bfi ^ 1]; int n = g_nbf[g_bfi ^ 1];
        if (n >= 2) {
            static hglyph_t s[BAR_MAX]; memcpy(s, L, n * sizeof *s);
            for (int i = 1; i < n; i++) { hglyph_t t = s[i]; int j = i - 1; while (j >= 0 && s[j].off > t.off) { s[j + 1] = s[j]; j--; } s[j + 1] = t; }
            int m = n;                                  /* (two copies, the loop wrapping: one) */
            if (!(n & 1)) {
                int same = 1;
                for (int i = 0; i < n / 2 && same; i++) same = help_code(&s[i]) == help_code(&s[i + n / 2]);
                if (same) m = n / 2;
            }
            char text[BAR_MAX + 1];                     /* ('?': the empty cells the game puts between copies) */
            for (int i = 0; i < m; i++) { int c = help_code(&s[i]); text[i] = (char)(c >= 32 && c < 127 ? c : '?'); }
            text[m] = 0;
            /* (a copy starts anywhere in the loop: the line's first letter is the one after the empty cells) */
            int st = 0;
            for (int i = 0; i < m; i++) if (text[i] != '?' && text[(i + m - 1) % m] == '?') { st = i; break; }
            char rot[BAR_MAX + 1]; for (int i = 0; i < m; i++) rot[i] = text[(i + st) % m]; rot[m] = 0;
            int e = m; while (e > 0 && (rot[e - 1] == '?' || rot[e - 1] == ' ')) e--;   /* (the gap before the next copy) */
            rot[e] = 0;
            if (strcmp(rot, g_bl_text)) { memcpy(g_bl_text, rot, e + 1); g_bl_q = now_ticks(); }
            /* (its letters in a row: from the second copy where the loop wraps; with one copy drawn, what wraps is
             * only the empty cells, left off) */
            float x0 = s[st].off;
            g_nbl = 0;
            for (int i = 0; i < e; i++) {
                hglyph_t g = m < n ? s[st + i] : s[(st + i) % m]; g.off -= x0;
                g_bl[g_nbl++] = g;
            }
            g_bl_x0 = x0; g_bl_gw = g_nbl ? g_bl[g_nbl - 1].off + help_adv(help_code(&g_bl[g_nbl - 1]), g_bl[g_nbl - 1].w) : 0;
            if (big_font())                             /* (the font's spacing: each from the one before) */
                for (int i = 1; i < g_nbl; i++) g_bl[i].off = g_bl[i - 1].off + big_step(help_code(&g_bl[i - 1]), help_code(&g_bl[i]), g_bl[i - 1].w);
            g_bl_w = g_nbl ? g_bl[g_nbl - 1].off + big_step(help_code(&g_bl[g_nbl - 1]), ' ', g_bl[g_nbl - 1].w) : 0;
        } else g_nbl = 0;
    }
}
static int bar_letter(IDirect3DDevice8 *self, const vtx_t *q) {
    if (!bar_band(q)) return 0;
    canvas_t cv = canvas();
    float w = q[1].x - q[0].x;
    bar_new_frame();
    if (g_nbf[g_bfi] < BAR_MAX) {
        hglyph_t *g = &g_bf[g_bfi][g_nbf[g_bfi]++];
        g->off = q[0].x; g->w = w; g->y0 = q[0].y; g->y1 = q[2].y; g->u0 = q[0].u; g->v0 = q[0].v; g->u1 = q[1].u; g->v1 = q[2].v; g->c = q[0].c;
    }
    float L = BAR_PAD, room = bar_room(cv), R = L + room;
    /* (a line that fits: the game's, centred; in the font's spacing, moved to the game's centre in hk_DPUP) */
    if (!g_nbl || g_bl_w <= room) return 0;
    if (g_bl_drawn == g_frame) return 1;
    g_bl_drawn = g_frame;
    float d = L, fade = 1;
    {
        float need = g_bl_w - (room - 2.0f);             /* (its last letter's ink a little inside the right end, not cut) */
        const double HOLD = 2000, SPEED = 0.055, FADE = 300;   /* as the Help line's */
        double since = (double)(now_ticks() - g_bl_q) * 1000.0 / (double)g_qpf.QuadPart;
        double run = need / SPEED, cycle = HOLD + run + HOLD + FADE, tt = fmod(fmax(0, since), cycle);
        d = L - (float)fmin(need, fmax(0, tt - HOLD) * SPEED);
        if (tt > cycle - FADE) fade = (float)((cycle - tt) / FADE);
        else if (since > cycle && tt < FADE) fade = (float)(tt / FADE);
    }
    int add = rs(self, D3DRS_SRCBLEND) == D3DBLEND_ONE;  /* (added: fainter is darker; else by its alpha) */
    vtx_t c[4];
    for (int i = 0; i < g_nbl; i++) {
        const hglyph_t *g = &g_bl[i];
        float x0 = d + g->off, x1 = x0 + g->w;
        if (x1 <= L || x0 >= R) continue;
        float cx0 = fmaxf(x0, L), cx1 = fminf(x1, R), du = (g->u1 - g->u0) / g->w;
        for (int k = 0; k < 4; k++) {
            c[k] = q[k];
            c[k].x = k & 1 ? cx1 : cx0; c[k].y = (k & 2 ? g->y1 : g->y0) + big_lift(help_code(g), g->y1 - g->y0);
            DWORD cc = g->c;
            if (fade < 1) cc = add ? (cc & 0xff000000) | (DWORD)(((cc >> 16) & 255) * fade) << 16 | (DWORD)(((cc >> 8) & 255) * fade) << 8 | (DWORD)((cc & 255) * fade)
                                   : (cc & 0xffffff) | (DWORD)((cc >> 24) * fade) << 24;
            c[k].c = cc;
            c[k].u = g->u0 + ((k & 1 ? cx1 : cx0) - x0) * du; c[k].v = k & 2 ? g->v1 : g->v0;
            BIG_INSET(c[k], g);                       /* (half an HD texel inside its cell, as in hk_DPUP) */
        }
        ORIG(DPUP_t, V_DPUP)(self, D3DPT_TRIANGLESTRIP, 2, c, sizeof(vtx_t));
    }
    return 1;
}

/* the big font's lines being laid out in the font's spacing (see hk_DPUP), one a row: the last letter's place, the
 * game's (gx) and hdui's (nx), and its code (BIG_ICON: an auto-translate bracket's piece, drawn between letters) */
#define BIG_ICON -1
static struct { unsigned frame; float y0, w, gx, nx; int code; float pnx; int pcode; } g_bt[8]; static unsigned g_bti;
/* (pnx, pcode: the letter before the last: a letter the game draws where the last was, the text cursor's next (the
 * cursor takes no room), goes from it) */
static int g_bt_last = -1;                       /* the line the last draw was part of, for the next draw only */
/* where the big font's letters were placed this frame (a ring): a letter drawn on a row out of its line's order, at
 * a place a letter of the row was drawn at, goes where that one went */
#define BIGPLACED 2048
static struct { unsigned frame; float y0, gx, nx; } g_bp[BIGPLACED]; static unsigned g_bpi;
static int big_placed(float y0, float gx, float *nx) {
    int best = -1; float bx = -1e9f;
    for (int i = 0; i < BIGPLACED; i++) {
        unsigned f = g_bp[i].frame;
        if (f != g_frame || fabsf(g_bp[i].y0 - y0) > 0.5f || fabsf(g_bp[i].gx - gx) > 0.01f) continue;
        if (g_bp[i].gx > bx) { bx = g_bp[i].gx; best = i; }   /* (at its place exactly: a line start elsewhere is its own) */
    }
    if (best < 0) return 0;
    *nx = g_bp[best].nx + (gx - g_bp[best].gx);
    return 1;
}

/* How much of a big-font row cut at its top by its window's clip is drawn (clip: how far, in screen px, the clip's top
 * is below the row's; h: the row's height): whole while only the empty texels above its capitals are cut, then
 * fading evenly as more of it goes, gone once two thirds are (only its tails would be left). Faded, not cut off at
 * once: the chat log's top line, scrolling away a pixel at a time, popped out and back (it flickered). */
static float big_fade(float clip, float h) {
    float f = 1 - (clip / h - 0.15f) / (0.67f - 0.15f);
    return f >= 1 ? 1 : f <= 0 ? 0 : f;
}

/* a big-font letter's tail below its window's clip (the bottom row): the viewport opened down while it is drawn,
 * put back after (g_tail_vp_set) */
static D3DVIEWPORT8 g_tail_vp; static int g_tail_vp_set;
static HRESULT dpup(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride);
/* The Target window grown a row upward for the distance row (a menu quad q, as the game draws it; returns what to draw
 * instead). The window is the one its title was in last frame: from its background (the first of its pieces, the
 * size of the window, 112 by 44), each piece drawn after it inside it is moved until one is drawn outside it.
 * Pieces from its top: the background and the wedges either side, the window's height, reach up a row (the
 * background's texels kept a pixel each: its texture is tiled); the rest from its top down to above the HP bar (the
 * borders, corners, the shading at the sides, the title, the name) go up a row, and the corners and the shading, which
 * meet the bottom's, have the row they leave filled with their own bottom row stretched (the window's sides). The
 * name's letters go up wherever they start (a long name's second line starts lower, a door's third lower still, where a
 * monster's HP bar is; its lowest top is noted for the next frame's distance row, under it). The windows stacked right above it in its column last frame (the spell's
 * MP cost and recast, 2 above its top, drawn before it or after it), and any stacked above those, go up a row whole. */
#define MAXCOL 8
static float g_col[MAXCOL][4]; static int g_ncol;        /* this frame's windows in its column (their backgrounds) */
static float g_above[MAXCOL][4]; static int g_nabove;    /* last frame's stacked above it */
static const void *target_grow(IDirect3DDevice8 *d, const vtx_t *q) {
    float x0 = q[0].x, y0 = q[0].y, x1 = q[1].x, y1 = q[2].y, w = x1 - x0, h = y1 - y0;
    if (w > 100 && w < 130 && h > 38 && h < 50) {
        if (g_twc_target) g_tw_ny = g_twc_ny;      /* (the window before it was the Target window: its name kept) */
        g_twc[0] = x0; g_twc[1] = y0; g_twc[2] = x1; g_twc[3] = y1; g_twc_frame = g_frame; g_twc_ny = 0; g_twc_target = 0;
    }
    const float *b = g_tw;
    static vtx_t c[4]; memcpy(c, q, sizeof c);
    /* the game's letters in this window (kept if its title is "Target"): their lowest top, from the window's top (a
     * name's third line, a door's, starts 30 below it, where a monster's HP bar is) */
    int name = g_tex0 && g_tex0 == g_font && g_twc_frame == g_frame && x0 > g_twc[0] && x1 < g_twc[2] && y0 > g_twc[1] && y0 < g_twc[1] + 33;
    if (name) g_twc_ny = fmaxf(g_twc_ny, y0 - g_twc[1]);
    int grows = g_tt_text[0] && g_tw_frame != ~0u && g_frame - g_tw_frame <= 1;
    if (!g_tw_live) {
        /* a window in its column (a background as wide as it, not its own): noted; one stacked above it last frame
         * goes up a row, each piece drawn from its background on inside it */
        int col = grows && fabsf(x0 - b[0]) < 0.6f && fabsf(x1 - b[2]) < 0.6f && h > 16 && fabsf(y0 - b[1]) > 0.6f;
        if (col && g_ncol < MAXCOL) { g_col[g_ncol][0] = x0; g_col[g_ncol][1] = y0; g_col[g_ncol][2] = x1; g_col[g_ncol][3] = y1; g_ncol++; }
        if (g_ta_live && (x0 < g_ta[0] - 14 || x1 > g_ta[2] + 14 || y0 < g_ta[1] - 20 || y1 > g_ta[3] + 4 || y0 > g_ta[3] + 1 || !(y0 == y0)))
            g_ta_live = 0;
        for (int i = 0; col && !g_ta_live && i < g_nabove; i++)
            if (fabsf(y0 - g_above[i][1]) < 0.6f && fabsf(y1 - g_above[i][3]) < 0.6f) { memcpy(g_ta, g_above[i], sizeof g_ta); g_ta_live = 1; }
        if (g_ta_live) { for (int i = 0; i < 4; i++) c[i].y -= TROW_H; return c; }
        if (!grows || fabsf(x0 - b[0]) > 0.6f || fabsf(y0 - b[1]) > 0.6f || fabsf(x1 - b[2]) > 0.6f || fabsf(y1 - b[3]) > 0.6f) return q;
        g_tw_live = 1;
    } else if (x0 < b[0] - 14 || x1 > b[2] + 14 || y0 < b[1] - 20 || y1 > b[3] + 4 || y0 > b[3] + 1) {
        g_tw_live = 0;                            /* (an icon in the title row starts 10 above the top: a player's
                                                   * "?"; the window under it starts 2 below the bottom) */
        return target_grow(d, q);                 /* (perhaps the window above's background) */
    }
    int top = fabsf(y0 - b[1]) < 0.6f;
    if (top && fabsf(y1 - b[3]) < 0.6f) {        /* the background, the wedges */
        float dv = x0 > b[0] - 0.6f && x1 < b[2] + 0.6f ? (q[2].v - q[0].v) / h * TROW_H : 0;
        for (int i = 0; i < 2; i++) { c[i].y -= TROW_H; c[i].v -= dv; }
    } else if (y1 <= b[1] + 27 || name) {         /* (the HP bar starts 29 below the top; the name's cells end 25 below) */
        for (int i = 0; i < 4; i++) c[i].y -= TROW_H;
        if (top && h >= 16) {
            vtx_t f[4]; memcpy(f, q, sizeof f);
            float v = q[0].v + (q[2].v - q[0].v) * (h - 1.5f) / h;   /* (a pixel and a half up from its bottom) */
            for (int i = 0; i < 4; i++) { f[i].v = v; f[i].c = q[2 + (i & 1)].c; f[i].y = i < 2 ? y1 - TROW_H : y1; }
            ORIG(DPUP_t, V_DPUP)(d, D3DPT_TRIANGLESTRIP, 2, f, sizeof(vtx_t));
        }
    } else return q;
    return c;
}

/* xirange's shared block, Local\xirange_<pid> (its TECHNICAL.md, "The shared block"): read at each Present for the
 * next frame's distance row. A seqlock: seq odd while xirange writes; read, copy, read again: equal and even. Its frame
 * unchanged for half a second: xirange stopped. Drawn only with flags bit 0 ("Controlled by xihdui") and a target. */
typedef struct {
    uint32_t magic, version, seq, frame;
    uint32_t t_index; float t_dist; uint32_t t_argb; char t_text[24];
    uint32_t track_req, track_index; float track_dist; uint32_t track_argb; char track_text[24];
    uint32_t flags;
} xr_block_t;
static void trow_frame(void) {
    static HANDLE map; static const volatile xr_block_t *blk; static unsigned tries;
    static uint32_t last; static double changed;
    g_tw_live = 0; g_ta_live = 0; g_tt_text[0] = 0; g_xr_text[0] = 0; g_xr_live = 0;
    /* the windows stacked above the Target window this frame, each 2 above the one below, for the next */
    g_nabove = 0;
    for (float top = g_tw[1]; g_nabove < MAXCOL; ) {
        int k = -1;
        for (int i = 0; i < g_ncol && k < 0; i++) if (fabsf(g_col[i][3] + 2 - top) < 2.5f) k = i;
        if (k < 0) break;
        memcpy(g_above[g_nabove++], g_col[k], sizeof g_col[k]); top = g_col[k][1];
    }
    g_ncol = 0;
    if (g_twc_target) g_tw_ny = g_twc_ny;
    g_tw_ny_prev = g_tw_ny; g_tw_ny = 0; g_twc_target = 0; g_twc_ny = 0;
    if (!g_trow_on && !g_net_dist) return;
    if (!blk) {                                  /* (xirange not loaded yet: looked for again every second or so) */
        if (tries++ % 60) return;
        char name[48]; snprintf(name, sizeof name, "Local\\xirange_%lu", GetCurrentProcessId());
        map = OpenFileMappingA(FILE_MAP_READ, FALSE, name);
        if (!map) return;
        blk = MapViewOfFile(map, FILE_MAP_READ, 0, 0, sizeof(xr_block_t));
        if (!blk) { CloseHandle(map); map = NULL; return; }
    }
    if (blk->magic != 0x474E5258 || blk->version != 1) return;
    xr_block_t b; int ok = 0;
    for (int i = 0; i < 4 && !ok; i++) {
        uint32_t s = blk->seq;
        if (s & 1) continue;
        memcpy(&b, (const void *)blk, sizeof b);
        ok = blk->seq == s;
    }
    if (!ok) return;
    double t = now_ms();
    if (b.frame != last) { last = b.frame; changed = t; }
    if (t - changed > 500 || !(b.flags & 1)) return;
    g_xr_live = 1;
    if (!b.t_index) return;
    b.t_text[23] = 0;
    snprintf(g_xr_text, sizeof g_xr_text, "%s", b.t_text); g_xr_c = b.t_argb;
    if (g_trow_on && !(g_net_dist && g_net_window)) { snprintf(g_tt_text, sizeof g_tt_text, "%s", b.t_text); g_tt_c = b.t_argb; }   /* (the network window's overrides it) */
}

/* A Job Mastery star over a name: in the 3D pass, a screen-space quad of the game's 256x256 icon sheet (ROM/119/51
 * "keytop"), its star cell (texels 192,64 to 224,96). The game draws one big and up to two small. */
static int g_stars = 1;
static int star_quad(const vtx_t *q) {
    if (fabsf(fminf(q[0].u, q[1].u) - 0.75f) > 0.002f || fabsf(fmaxf(q[0].u, q[1].u) - 0.875f) > 0.002f ||
        fabsf(fminf(q[0].v, q[2].v) - 0.25f) > 0.002f || fabsf(fmaxf(q[0].v, q[2].v) - 0.375f) > 0.002f || !g_tex0) return 0;
    D3DSURFACE_DESC td;
    return IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE &&
           SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width == 256 && td.Height == 256;
}

static HRESULT __stdcall hk_DPUP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride) {
    if (!g_active || g_soft) return ORIG(DPUP_t, V_DPUP)(self, pt, count, data, stride);
    HRESULT hr = dpup(self, pt, count, data, stride);
    if (g_tail_vp_set) { g_tail_vp_set = 0; g_own++; IDirect3DDevice8_SetViewport(self, &g_tail_vp); g_own--; }
    return hr;
}
/* A selection box round a 32-unit tile (the equipment menu's chosen slot): four 17x17 quarters of the gauge sheet's
 * corner (texels 1,32 to 18,49, mirrored), a 34-unit box the game puts flush with the tile's top left, two units over
 * at its right and bottom. Moved up and left by one: one unit over on every side, centred on the tile. */
static const vtx_t *sel_box(const vtx_t *q) {
    static vtx_t moved[4];
    float w = fabsf(q[1].x - q[0].x), h = fabsf(q[2].y - q[0].y);
    if (fabsf(w - 17) > 0.01f || fabsf(h - 17) > 0.01f || !g_tex0) return q;
    float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64, v0 = fminf(q[0].v, q[2].v) * 64, v1 = fmaxf(q[0].v, q[2].v) * 64;
    if (fabsf(u0 - 1) > 0.05f || fabsf(u1 - 18) > 0.05f || fabsf(v0 - 32) > 0.05f || fabsf(v1 - 49) > 0.05f) return q;
    D3DSURFACE_DESC td;
    if (IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) ||
        td.Width != 64 || td.Height != 64) return q;
    memcpy(moved, q, sizeof moved);
    for (int i = 0; i < 4; i++) { moved[i].x -= 1; moved[i].y -= 1; }
    return moved;
}

/* "Downloading data…"'s four marks (the title sheet's texels 73-113, rows 1-16, drawn mirrored, widest first): the
 * game dims the last for four frames, then the one before it for four, then none for twelve, counting its own frames,
 * so at TrueFPS's 120 a second they ran twice as fast as at the game's 60. Dimmed here by the clock instead: the same
 * twenty-step cycle at 60 steps a second. */
static int g_paced = 1;                     /* 0: the game's own dimming, as captured (replays: the same picture each run) */
EXPORT void hdui_paced(int on) { g_paced = on ? 1 : 0; }
static const vtx_t *dl_marks(const vtx_t *q) {
    static vtx_t paced[4];
    if (!g_paced) return q;
    float u0 = fminf(q[0].u, q[1].u) * 256, u1 = fmaxf(q[0].u, q[1].u) * 256, v0 = fminf(q[0].v, q[2].v) * 256, v1 = fmaxf(q[0].v, q[2].v) * 256;
    if (q[0].u <= q[1].u || fabsf(v0 - 1) > 0.05f || fabsf(v1 - 16) > 0.05f || u0 < 72.5f || u1 > 113.5f || !g_tex0) return q;
    static const float starts[4] = { 73, 79, 87, 98 };         /* (the marks by their cells: the last drawn first) */
    int mark = -1;
    for (int i = 0; i < 4; i++) if (fabsf(u0 - starts[i]) < 0.05f) mark = i;
    if (mark < 0) return q;
    D3DSURFACE_DESC td;
    if (IDirect3DBaseTexture8_GetType(g_tex0) != D3DRTYPE_TEXTURE || FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) ||
        td.Width != 256 || td.Height != 256) return q;
    int step = (int)((int64_t)(now_ms() * 60 / 1000) % 20);
    DWORD rgb = step / 4 == mark ? 0x616161 : 0x808080;
    memcpy(paced, q, sizeof paced);
    for (int i = 0; i < 4; i++) paced[i].c = (paced[i].c & 0xff000000) | rgb;
    return paced;
}

static HRESULT dpup(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride) {
    const void *game = data;                     /* (a capture records the game's quad, not the one moved or recoloured) */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data))
        data = dl_marks(sel_box(target_grow(self, data)));
    /* a macro button's tile (the bars sheet's lower right 32x32 cell): where, for its name */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (fabsf(fminf(q[0].u, q[1].u) - 0.5f) < 0.002f && fabsf(fmaxf(q[0].u, q[1].u) - 1) < 0.002f &&
            fabsf(fminf(q[0].v, q[2].v) - 0.5f) < 0.002f && fabsf(fmaxf(q[0].v, q[2].v) - 1) < 0.002f && (q[0].c & 0xf0f0f0) != 0 && g_tex0) {
            D3DSURFACE_DESC td;
            if (IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE && SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) &&
                td.Width == 64 && td.Height == 64)
                note_mtile(q);
        }
    }
    cap_up(pt, count, game, stride, nverts(pt, count));
    if (!g_stars && !g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) &&
        is_quad((const vtx_t *)data) && star_quad((const vtx_t *)data)) return D3D_OK;
    g_big_q = NULL;
    int bt_last = g_bt_last; g_bt_last = -1;
    log_draw(self, "DPUP", pt, count, data, stride, 0, 0);
    /* The big font (the Help line, the title screen's bottom line) has one double quote, an opening one (“): one
     * closing a quotation (straight after a letter: its pen where that letter's advance ends, "We are Vana'diel")
     * is drawn turned half round (”), moved back to where the opening one sits in its cell (ink: rows 6-13,
     * columns 3-11 of 32). */
    if (pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_tex0 && is_quad((const vtx_t *)data) &&
        IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE) {
        const vtx_t *q = data;
        float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
        D3DSURFACE_DESC td;
        if (w >= 6 && w <= 40 && h >= 6 && h <= 40 && fabsf(w - h) < 0.5f && SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) &&
            td.Width == 2048 && td.Height == 4096 && fabsf((q[1].u - q[0].u) * 2048 - 32) < 0.5f) {
            hglyph_t cur = { q[0].x, w, q[0].y, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q[0].c };
            int code = help_code(&cur);
            if (g_canvas_pass && g_hdart && code >= 32 && code < 128 && macro_big_glyph(self, q, code)) return D3D_OK;
            g_big_hd = g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].w == 2048 && g_repl[g_bound_repl].h == 4096;
            /* (the game draws its spaces too, each letter at the one before's advance: after anything but a space,
             * on the same line, straight after it) */
            static hglyph_t prev; static unsigned prev_frame = ~0u; static int prev_code;
            int closing = code == '"' && prev_frame == g_frame && fabsf(prev.y0 - q[0].y) < 0.5f && prev.c == q[0].c &&
                          prev_code != ' ' && fabsf(q[0].x - (prev.off + help_adv(prev_code, prev.w))) < 0.3f * w;
            prev = cur; prev_code = code; prev_frame = g_frame;
            /* The font's spacing: a line's first letter where the game put it, each after it the font's step from
             * the one before (the game draws a line's letters, spaces too, left to right, each at the one before's
             * advance: a letter on the same row, straight after the last). */
            float shift = 0;
            if (big_font()) {
                int k = -1, same = 0;
                for (int i = 0; i < 8 && k < 0; i++)
                    if (g_bt[i].frame == g_frame && fabsf(g_bt[i].y0 - q[0].y) < 0.5f && fabsf(g_bt[i].w - w) < 0.01f &&
                        q[0].x > g_bt[i].gx - 0.01f && q[0].x - g_bt[i].gx < 1.6f * w) { k = i; same = q[0].x - g_bt[i].gx < 0.01f; }
                /* (after a bracket: the game's gap from it, as it does not change; where the last letter was, the text
                 * cursor's next: from the letter before the cursor, as the cursor takes no room) */
                float nx = k < 0 ? q[0].x : g_bt[k].code == BIG_ICON ? g_bt[k].nx + (q[0].x - g_bt[k].gx) :
                           same ? (g_bt[k].pcode > 0 && big_known(g_bt[k].pcode) && big_known(code) ? g_bt[k].pnx + big_step(g_bt[k].pcode, code, w) : g_bt[k].nx) :
                           big_known(g_bt[k].code) && big_known(code) ? g_bt[k].nx + big_step(g_bt[k].code, code, w) :
                           g_bt[k].nx + (q[0].x - g_bt[k].gx);   /* (a letter without the font's metrics: the game's gap) */
                if (k < 0) big_placed(q[0].y, q[0].x, &nx);   /* (drawn where a letter on its row was placed: as that one) */
                g_bp[g_bpi % BIGPLACED].frame = g_frame; g_bp[g_bpi % BIGPLACED].y0 = q[0].y; g_bp[g_bpi % BIGPLACED].gx = q[0].x; g_bp[g_bpi % BIGPLACED].nx = nx; g_bpi++;
                if (k < 0) { k = g_bti++ & 7; g_bt[k].pcode = 0; }
                else if (!same) { g_bt[k].pnx = g_bt[k].nx; g_bt[k].pcode = g_bt[k].code; }
                g_bt[k].frame = g_frame; g_bt[k].y0 = q[0].y; g_bt[k].w = w; g_bt[k].gx = q[0].x; g_bt[k].nx = nx; g_bt[k].code = code;
                g_bt_last = k;
                shift = nx - q[0].x;
                /* (the title screens' bottom line, when it fits: the game centres it, by its own widths; moved by
                 * half the difference, to be centred by the font's; every copy the game draws of it alike) */
                /* (the line made from last frame's letters before its first letter is placed, not after: else that
                 * letter went where the line before had it, "S elect a character...") */
                canvas_t cv = canvas();
                if (g_help_scroll && g_canvas_pass && bar_band(q)) bar_new_frame();
                if (g_help_scroll && g_nbl && cv.w > 0 && q[0].c == 0x80808080 && g_bl_w <= bar_room(cv) && fabsf(q[0].y - g_bl[0].y0) < 0.5f && below_bar_top(cv, q[0].y))
                    shift += (g_bl_gw - g_bl_w) * 0.5f;
            }
            g_big_q = q;
            float lift = big_lift(code, h);             /* (a letter raised in its HD cell for its tail: drawn lower) */
            /* The text cursor (a |, drawn where the next letter starts, taking no room): centred on the gap between
             * the two letters, not over the next one's edge (its pen there: half its advance left, in either spacing;
             * the pen chain is not moved, so nothing after it moves as it blinks) */
            if (g_hdart && g_big_hd && g_bfo && code == '|' && !isnan(g_bfo['|' - 32]))
                shift -= ((big_font() ? 0 : g_bfo['|' - 32]) + g_bfa['|' - 32] * 0.5f + 2.0f) * w / 32;   /* (2: clear of the next letter's ink, which starts a texel or so past its pen) */
            /* (each letter sampled half an HD texel inside its cell: a letter whose ink reaches its cell's edge, the
             * g's bowl, does not show at the edge of its neighbour's quad, now that quads land anywhere) */
            if (!g_hdart) goto big_done;              /* (no art: the game's letter, as it is) */
            /* a row the window's clip cuts into at its top (the chat log's top line as it scrolls away, or as its window
             * shrinks): faded out as it goes (big_fade), so the tails left when only its lower part shows, lower in the
             * HD sheet, never hang over the row below; a row with only its empty top clipped is the top visible line */
            D3DVIEWPORT8 vp; int have_vp = 0; float fade = 1;
            if (g_big_hd) {
                g_own++; have_vp = SUCCEEDED(IDirect3DDevice8_GetViewport(self, &vp)); g_own--;
                if (have_vp) fade = big_fade((float)vp.Y - q[0].y, h);
                if (fade <= 0) return D3D_OK;          /* (also one wholly above: drawn lower, its tails would show) */
            }
            /* a row inside the window's clip whose letter, drawn lower for its tail, reaches below it (the bottom row's
             * g, p, q): the clip opened down to the tail while it is drawn (a row the clip cuts into at its bottom
             * stays cut, as the game's) */
            if (have_vp && lift > 0 && q[2].y <= (float)(vp.Y + vp.Height) + 0.5f && q[2].y + lift > (float)(vp.Y + vp.Height)) {
                D3DVIEWPORT8 v2 = vp;
                v2.Height = far_edge(canvas().h, v2.Y, (DWORD)ceilf(q[2].y + lift) - vp.Y);
                g_own++;
                if (v2.Height > vp.Height && SUCCEEDED(IDirect3DDevice8_SetViewport(self, &v2))) { g_tail_vp = vp; g_tail_vp_set = 1; }
                g_own--;
            }
            static vtx_t c[4]; memcpy(c, q, sizeof c);
            float cu = (q[0].u + q[1].u) * 0.5f, cv = (q[0].v + q[2].v) * 0.5f;
            for (int i = 0; i < 4; i++) {
                if (g_big_hd) { c[i].u += c[i].u < cu ? 0.5f / 4096 : -0.5f / 4096; c[i].v += c[i].v < cv ? 0.5f / 8192 : -0.5f / 8192; }
                if (closing) {
                    float u = c[i].u; c[i].u = 2 * cu - u; c[i].v = 2 * cv - c[i].v;
                    c[i].x -= 17 * w / 32; c[i].y -= 12 * h / 32;
                }
                c[i].x += shift; c[i].y += lift;
                if (fade < 1) c[i].c = (c[i].c & 0xffffff) | (DWORD)((c[i].c >> 24) * fade) << 24;
            }
            data = c;
        big_done:;
        } else if (bt_last >= 0 && w <= 16.5f && h <= 16.5f && fabsf(q[0].y - g_bt[bt_last].y0) < 0.5f && g_bt[bt_last].frame == g_frame &&
                   q[0].x >= g_bt[bt_last].gx && q[0].x - g_bt[bt_last].gx < 1.6f * g_bt[bt_last].w && big_font()) {
            /* An auto-translate bracket (green before a phrase, red after it): drawn between the letters, as two
             * small pieces of its own picture (8x8 at the pen, a half pill 2 to its right; the next letter 8 on). In
             * the font's spacing it moves with the line: to where the font's pen is after the letter before it, and
             * the letters after it keep the game's gap from it. */
            int k = bt_last;
            float fade = 1;                             /* (in a row cut at its top, as the row's letters: faded) */
            if (g_big_hd) {
                D3DVIEWPORT8 vp;
                g_own++; int ok = SUCCEEDED(IDirect3DDevice8_GetViewport(self, &vp)); g_own--;
                if (ok) fade = big_fade((float)vp.Y - g_bt[k].y0, g_bt[k].w);
                if (fade <= 0) { g_bt_last = k; return D3D_OK; }
            }
            if (g_bt[k].code != BIG_ICON) {
                float pen = g_bt[k].nx + big_step(g_bt[k].code, ' ', g_bt[k].w);
                g_bt[k].nx = pen; g_bt[k].gx = q[0].x; g_bt[k].code = BIG_ICON;
            }
            float shift = g_bt[k].nx - g_bt[k].gx;
            g_bt_last = k;
            if (shift != 0 || fade < 1) {
                static vtx_t c[4]; memcpy(c, q, sizeof c);
                for (int i = 0; i < 4; i++) {
                    c[i].x += shift;
                    if (fade < 1) c[i].c = (c[i].c & 0xffffff) | (DWORD)((c[i].c >> 24) * fade) << 24;
                }
                data = c;
            }
        }
        /* an auto-translate bracket's half ball (an 8x8 ball, half of it drawn 4x16 from the top of its row): drawn
         * from just above the capitals to just below the baseline (rows 5-30 of the row's 32 texels), not the whole
         * row: as tall as the words it brackets */
        q = data;
        if (g_hdart && g_canvas_pass && is_quad(q) && fabsf(q[2].y - q[0].y - 16) < 0.6f && q[1].x - q[0].x < 6 &&
            fabsf(fabsf(q[1].u - q[0].u) - 0.5f) < 0.01f && SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) &&
            td.Width == 8 && td.Height == 8) {
            static vtx_t c2[4]; memcpy(c2, q, sizeof c2);
            float top = q[0].y, s = (q[2].y - q[0].y) / 32;
            for (int i = 0; i < 4; i++) c2[i].y = top + (i & 2 ? 30 : 5) * s;
            data = c2;
        }
    }
    /* the title screen's security token (its sheet's top half, about 54 by 21 pixels): where, for "Secured" beside it */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
        if (fabsf(q[0].u) < 0.001f && fabsf(q[1].u - 1) < 0.001f && fabsf(q[0].v) < 0.001f && fabsf(q[2].v - 0.5f) < 0.001f &&
            w > 45 && w < 65 && h > 17 && h < 26 && w > 2.2f * h) {
            /* (its middle: the token's rows in its half sheet, 1-30 of 32) */
            g_tok[0] = q[1].x; g_tok[1] = q[0].y + h * (15.5f / 32); g_tok[2] = q[0].y; g_tok[3] = q[2].y; g_tok_frame = g_frame;
        }
    }
    /* a round button (the title music's: fifteen texels at the top left of its sheet, drawn fifteen pixels across,
     * and its black shadow): where, for the number in it */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (fabsf(q[0].u) < 0.001f && fabsf(q[0].v) < 0.001f && fabsf(q[1].u * 64 - 15) < 0.1f && fabsf(q[2].v * 64 - 15) < 0.1f &&
            fabsf(q[1].x - q[0].x - 15) < 0.6f && fabsf(q[2].y - q[0].y - 15) < 0.6f) {
            float *b = g_rbtn[g_nrbtn & 31]; b[0] = (q[0].x + q[1].x) * 0.5f; b[1] = (q[0].y + q[2].y) * 0.5f;
            g_rbtn_frame[g_nrbtn & 31] = g_frame; g_nrbtn++;
        }
        /* (the software keyboard's key: sixteen texels of the same sheet drawn sixteen pixels across, over its
         * shadow, the round button's; its letter follows it) */
        if (fabsf(q[0].u) < 0.001f && fabsf(q[0].v) < 0.001f && fabsf(q[1].u * 64 - 16) < 0.1f && fabsf(q[2].v * 64 - 16) < 0.1f &&
            fabsf(q[1].x - q[0].x - 16) < 0.6f && fabsf(q[2].y - q[0].y - 16) < 0.6f) {
            float *b = g_kball[g_nkball % KBALLS]; b[0] = (q[0].x + q[1].x) * 0.5f; b[1] = (q[0].y + q[2].y) * 0.5f;
            g_kball_frame[g_nkball % KBALLS] = g_frame; g_nkball++;
        }
    }
    /* The title screen config's "random" title music: a ring of six dots, each one of the window title sheet's dots
     * (texels 79-86, 5-12) drawn three pixels across, on whole pixels (an uneven ring), without mipmaps (the HD
     * disc, sampled that small, looks square). Drawn with mipmaps, each moved onto an even ring round last
     * frame's ring's middle (a menu stays put). */
    if (g_canvas_pass && g_text_set == SET_TITLE && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float u0 = q[0].u * 256, v0 = q[0].v * 256, u1 = q[1].u * 256, v1 = q[2].v * 256, w = q[1].x - q[0].x;
        if (fabsf(u0 - 79) < 0.1f && fabsf(v0 - 5) < 0.1f && fabsf(u1 - 86) < 0.1f && fabsf(v1 - 12) < 0.1f && w > 2 && w < 5) {
            float cx = (q[0].x + q[1].x) * 0.5f, cy = (q[0].y + q[2].y) * 0.5f;
            ring_dot_t *rd = &g_rdots[g_nrdot++ & 31]; rd->x = cx; rd->y = cy; rd->c = q[0].c; rd->frame = g_frame;
            float mx = 0, my = 0; int m = 0;             /* last frame's ring of this colour, near this dot */
            for (int i = 0; i < 32; i++) {
                const ring_dot_t *o = &g_rdots[i];
                if (o->frame + 1 != g_frame || o->c != q[0].c || fabsf(o->x - cx) > 8 || fabsf(o->y - cy) > 8) continue;
                mx += o->x; my += o->y; m++;
            }
            vtx_t c[4]; memcpy(c, q, sizeof c);
            if (m == 6) {
                mx /= m; my /= m;
                float rr = 0;
                for (int i = 0; i < 32; i++) {
                    const ring_dot_t *o = &g_rdots[i];
                    if (o->frame + 1 != g_frame || o->c != q[0].c || fabsf(o->x - cx) > 8 || fabsf(o->y - cy) > 8) continue;
                    rr += hypotf(o->x - mx, o->y - my) / m;
                }
                /* (the game's: a dot straight up and one straight down; the rest a sixth of a turn apart) */
                float a = atan2f(cy - my, cx - mx), st = 3.14159265f / 3;
                a = roundf((a - st * 0.5f) / st) * st + st * 0.5f;
                float nx = mx + rr * RING_OPEN * cosf(a), ny = my + rr * RING_OPEN * sinf(a);
                for (int i = 0; i < 4; i++) { c[i].x += nx - cx; c[i].y += ny - cy; }
                cx = nx; cy = ny;
            }
            /* (each dot a little smaller, the ring a little wider: dots apart, not touching; and a texel more of the
             * sheet round it, the quad as much larger: the dot's dark rim reaches its cell's edge, so cut there it
             * was a square frame. The sheet's next dots are clear of it.) */
            float gx = (q[1].x - q[0].x) / 7, gy = (q[2].y - q[0].y) / 7;
            for (int i = 0; i < 4; i++) {
                int r = i & 1, b = i >> 1;
                c[i].x = cx + (c[i].x - cx + (r ? gx : -gx)) * RING_DOT; c[i].y = cy + (c[i].y - cy + (b ? gy : -gy)) * RING_DOT;
                c[i].u += (r ? 1.0f : -1.0f) / 256; c[i].v += (b ? 1.0f : -1.0f) / 256;
            }
            FLUSH(self);                                 /* (text held before the dot is drawn before it) */
            DWORD mip = tss(self, D3DTSS_MIPFILTER);
            g_own++; IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_MIPFILTER, D3DTEXF_LINEAR); g_own--;
            HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
            g_own++; IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_MIPFILTER, mip); g_own--;
            return hr;
        }
    }
    /* a chat tab's number ("Window 1"), a picture on the titles' sheet: as far from its word's end as the game's */
    vtx_t tabnum[4];
    if (g_canvas_pass && g_text_set == SET_TITLE && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (fabsf(q[0].v * 256 - 101) < 0.1f && fabsf((q[2].v - q[0].v) * 256 - 9) < 0.1f) {
            if (tab_near(q[0].x, q[2].y, 5.4f)) FLUSH(self);   /* (its word, held, laid out first: its place is this frame's) */
            for (int j = 1; j <= NTAB; j++) {
                int i = (int)((g_ntabword - (unsigned)j) % NTAB);
                if ((g_tabword[i].frame != g_frame && g_tabword[i].frame + 1 != g_frame) || !g_tabword[i].frame) continue;
                float h = q[2].y - q[0].y, off = q[0].x - g_tabword[i].game_r;
                if (off < -0.4f * h || off > 1.2f * h || fabsf(g_tabword[i].base - q[2].y) > 0.5f * h) continue;
                memcpy(tabnum, q, sizeof tabnum);
                for (int v = 0; v < 4; v++) tabnum[v].x += g_tabword[i].our_r - g_tabword[i].game_r;
                data = tabnum; break;
            }
            /* and without its outline: outline and fill are one picture, so its brightness is taken as its alpha (a dot
             * product's result goes to all four channels): raised by 0.2 first, then 1.2 x (2c - 1): white (0.93) 1, the
             * outline (0.06) 0, halfway between still half */
            q = data;
            if (tab_near(q[0].x, q[2].y, 5.4f)) {
                static const D3DTEXTURESTAGESTATETYPE T[] = { D3DTSS_COLOROP, D3DTSS_COLORARG1, D3DTSS_COLORARG2, D3DTSS_ALPHAOP, D3DTSS_ALPHAARG1, D3DTSS_ALPHAARG2 };
                static const DWORD S[4][6] = {
                    { D3DTOP_ADDSIGNED, D3DTA_TEXTURE, D3DTA_TFACTOR, D3DTOP_SELECTARG1, D3DTA_TEXTURE, D3DTA_TFACTOR },
                    { D3DTOP_DOTPRODUCT3, D3DTA_CURRENT, D3DTA_TFACTOR, D3DTOP_SELECTARG1, D3DTA_CURRENT, D3DTA_TFACTOR },
                    { D3DTOP_MODULATE2X, D3DTA_CURRENT, D3DTA_DIFFUSE, D3DTOP_MODULATE, D3DTA_CURRENT, D3DTA_DIFFUSE },
                    { D3DTOP_DISABLE, D3DTA_TEXTURE, D3DTA_CURRENT, D3DTOP_DISABLE, D3DTA_TEXTURE, D3DTA_CURRENT } };
                DWORD was[4][6], tf = rs(self, D3DRS_TEXTUREFACTOR);
                struct saved st = before_draw(self);
                g_own++;
                for (int s = 0; s < 4; s++) for (int i = 0; i < 6; i++) { IDirect3DDevice8_GetTextureStageState(self, s, T[i], &was[s][i]); ORIG(SetTSS_t, V_SETTSS)(self, s, T[i], S[s][i]); }
                IDirect3DDevice8_SetRenderState(self, D3DRS_TEXTUREFACTOR, 0xffb3b3b3);
                vtx_t f[4]; memcpy(f, q, sizeof f);
                for (int v = 0; v < 4; v++) f[v].c = (f[v].c & 0xffffff) | ((DWORD)((f[v].c >> 24) * TAB_NUM) << 24);
                HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, f, stride);
                for (int s = 0; s < 4; s++) for (int i = 0; i < 6; i++) ORIG(SetTSS_t, V_SETTSS)(self, s, T[i], was[s][i]);
                IDirect3DDevice8_SetRenderState(self, D3DRS_TEXTUREFACTOR, tf);
                g_own--;
                after_draw(self, st);
                return hr;
            }
        }
    }
    DWORD fvf = 0;
    if (g_on_layout && g_atlas && !g_in_flush && g_rt_full && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) &&
        SUCCEEDED(IDirect3DDevice8_GetVertexShader(self, &fvf)) && fvf == (D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1)) {
        const vtx_t *q = data;
        if (g_bound_repl >= 0 && g_repl[g_bound_repl].bars == BARS_INFO && g_canvas_pass && is_quad(q)) info_letter(self, q);
        int titles = !g_swapped && g_canvas_pass && g_text_set >= 0 && g_text_set < 64;
        /* (a sheet of letters wider than 256 texels, the title screen's 512: its quad read in its own texels, as
         * rect_of reads 256 ones; the letters are drawn from the atlas, so its texture coordinates go no further. The
         * labels' letters are measured on the title screen's 512 sheet; the macro book's 256 one (set 7), the same
         * sheet at half size, is read in the 512's texels too.) */
        vtx_t qs[4];
        float ks = 1, kv = 1;
        if (titles && g_bound_repl >= 0) {
            if (g_text_set == SET_LABELS || g_text_set == SET_MACRO) ks = kv = 2;
            else { ks = g_repl[g_bound_repl].w / 256.0f; kv = g_repl[g_bound_repl].h / 256.0f; }
        }
        if (ks > 1 && is_quad(q)) {
            memcpy(qs, q, sizeof qs);
            for (int i = 0; i < 4; i++) { qs[i].u *= ks; qs[i].v *= kv; }
            q = qs;
        }
        /* (the small font's brackets: upright on the sheet, the game tilts them to go with the italic letters, the top
         * a pixel right of the bottom and the right side a pixel lower: read as the upright quad they are tilted
         * about; the HD font's own brackets lean already. As a glyph only: anything else so drawn stays the game's.) */
        if (g_swapped && q == data && !is_quad(q) && q[1].x > q[0].x && q[2].y > q[0].y &&
            fabsf((q[1].x - q[0].x) - (q[3].x - q[2].x)) < 0.01f && fabsf((q[1].y - q[0].y) - (q[3].y - q[2].y)) < 0.01f &&
            fabsf(q[0].x - q[2].x) <= 3 && fabsf(q[0].y - q[1].y) <= 3 &&
            q[0].u == q[2].u && q[1].u == q[3].u && q[0].v == q[1].v && q[2].v == q[3].v) {
            memcpy(qs, q, sizeof qs);
            float x0 = (q[0].x + q[2].x) * 0.5f, x1 = (q[1].x + q[3].x) * 0.5f, y0 = (q[0].y + q[1].y) * 0.5f, y1 = (q[2].y + q[3].y) * 0.5f;
            qs[0].x = qs[2].x = x0; qs[1].x = qs[3].x = x1; qs[0].y = qs[1].y = y0; qs[2].y = qs[3].y = y1;
            if (find_glyph(qs, g_canvas_pass) >= 0) q = qs;
        }
        if (is_quad(q) && (g_swapped || titles)) {
            int gi = titles ? find_title(q, g_text_set) : find_glyph(q, g_canvas_pass);
            if (titles && gi < 0 && g_text_set == SET_MACRO && g_nrun > 0 && g_ncomp < 64) {   /* an accent over the letter before it */
                const elem_t *l = &g_run[g_nrun - 1];
                int acc = accent_of(q), pre = acc >= 0 && l->g >= 0 ? composed(g_gl[l->g].cp, acc) : -1;
                float lx = (l->v[0].x + l->v[1].x) * 0.5f, ax = (q[0].x + q[1].x) * 0.5f;
                if (pre >= 0 && fabsf(lx - ax) < 4 && q[2].y <= l->v[2].y) {
                    g_comp[g_ncomp].x = l->v[0].x; g_comp[g_ncomp].y = l->v[0].y; g_comp[g_ncomp].gi = pre; g_ncomp++;
                    return D3D_OK;
                }
            }
            if (titles && gi < 0) goto game;          /* not a letter (a logo, an abbreviation): the HD sheet draws it */
            /* Without the art, the game draws its own letters (it changes states around each of them, which a run
             * drawn at once cannot repeat): all but the network window's (its options) and a hint's "+" (its button);
             * a colon on its own is noted, as a hint's is in flush */
            const float *nbb = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
            int title_band = titles && nbb && q[0].y >= nbb[1] - 8 && q[0].y <= nbb[1] + 8;   /* (the Help window's title's row) */
            if (!g_hdart && !(g_canvas_pass && net_area(q)) && !title_band) {
                int small = gi >= 0 && g_gl[gi].kind == K_SMALL;
                if (small && g_gl[gi].cp == ':' && g_canvas_pass) {
                    elem_t e = { gi, NULL, 0, baseline_of(gi, q) }; memcpy(e.v, q, sizeof e.v);
                    g_hint_colon_x = ink_left(&e); g_hint_colon_bl = e.bl; g_hint_colon_frame = g_frame;
                }
                if (!(small && g_gl[gi].cp == '+' && g_canvas_pass)) goto game;
            }
            /* states changed since the last glyph: set back, or the run ends (a space is never drawn: the states it
             * comes with do not matter) */
            if (g_npend && !(gi >= 0 && g_gl[gi].kind == K_SPACE)) {
                if (pend_settled(g_whybuf, sizeof g_whybuf)) g_npend = 0;
                else { g_why = g_whybuf; sync(self); }
            }
            float bl = baseline_of(gi, q);
            const elem_t *last = g_nrun ? &g_run[g_nrun - 1] : NULL;
            /* an apostrophe the game draws as a comma raised to the letters' height ("San d'Oria"): the font's own
             * apostrophe, on the word's baseline, and the word goes on */
            if (last && g_canvas_pass && gi >= 0 && g_gl[gi].kind == K_SMALL && g_gl[gi].cp == ',' && g_gl[gi].set < 8 &&
                g_apos[g_gl[gi].set] >= 0 && last->g >= 0 && g_gl[last->g].kind == K_SMALL && !isnan(bl) && !isnan(last->bl) &&
                q[0].c == last->v[0].c) {
                float h = last->v[2].y - last->v[0].y, up = last->bl - bl, dx = q[0].x - last->v[1].x;
                if (up > 0.2f * h && up < 0.7f * h && dx > -0.4f * h && dx < 0.45f * h) { gi = g_apos[g_gl[gi].set]; bl = last->bl; }
            }
            int dir = 0, cont = 0;
            if (last && g_canvas_pass) cont = (dir = menu_next(last, q, gi, bl)) != 0;
            else cont = last && fabsf(q[0].x - last->v[1].x) < 0.05f && q[0].c == last->v[0].c && fabsf(q[0].z - last->v[0].z) < 1e-5f &&
                        !(gi >= 0 && last->g >= 0 && g_gl[gi].set != g_gl[last->g].set);
            /* a letter the game draws out of order ("Magic": M, g, i, a, c): on the run's line and within its span,
             * it belongs to the run; the run is put back in order when it is drawn */
            if (last && g_canvas_pass && !cont && gi >= 0 && last->g >= 0 && family(gi) == family(last->g) &&
                q[0].c == last->v[0].c && !isnan(bl) && !isnan(last->bl) && fabsf(bl - last->bl) < 1.0f) {
                float lo = 1e9f, hi = -1e9f, h = q[2].y - q[0].y;
                for (int i = 0; i < g_nrun; i++) { lo = fminf(lo, g_run[i].v[0].x); hi = fmaxf(hi, g_run[i].v[1].x); }
                if (q[0].x >= lo - h && q[0].x <= hi + 1.2f * h && (g_gl[gi].set != SET_MACRO || same_mtile(g_run[0].v, q))) {
                    cont = 1; g_run_sort = 1;                /* up to a letter past its end (in its button, a macro's) */
                }
            }
            if (!g_nrun && gi >= 0 && g_have_cand && fabsf(g_cand[1].x - q[0].x) < 0.05f && fabsf(g_cand[0].z - q[0].z) < 1e-5f) {
                elem_t *e = &g_run[g_nrun++];               /* the icon just left of this name: part of the name */
                e->g = -1; e->tex = g_cand_tex; e->aref = g_cand_aref; memcpy(e->v, g_cand, sizeof e->v);
                g_have_cand = 0; g_cand_tex = NULL;
                cont = 1;
            }
            if (g_have_cand) emit_cand(self);
            if (g_textf && (g_cap || !g_textf_cap) && gi < 0 && !cont) {              /* drawn as the game's: nobody would see it in a run */
                int r[4]; rect_of(q, r);
                fprintf(g_textf, "f%-4u %-6s x %7.1f y %7.1f  not recognised: %s rectangle %d,%d %dx%d (drawn as the game's)\n", g_frame,
                        g_canvas_pass ? "menu" : "screen", q[0].x, q[0].y, titles ? "title-sheet" : "font-sheet", r[0], r[1], r[2], r[3]);
            }
            if (gi >= 0 || cont) {
                if ((!cont || g_nrun == MAXRUN) && g_nrun) {
                    const elem_t *l = &g_run[g_nrun - 1];
                    WHY("the next glyph (%s %d) at x %.1f y %.1f baseline %.1f is not next to the last (x %.1f..%.1f, baseline %.1f)",
                             gi >= 0 ? "cp" : "cell", gi >= 0 ? g_gl[gi].cp : -1, q[0].x, q[0].y, bl, l->v[0].x, l->v[1].x, l->bl);
                    g_why = g_nrun == MAXRUN ? "a full run" : g_whybuf;
                    sync(self);                     /* under the run's own states (a space may have come with others) */
                }
                if (gi >= 0 || g_nrun) {
                    if (g_nrun == 1 && dir) g_run_dir = dir;     /* the second glyph tells which way the text goes */
                    elem_t *e = &g_run[g_nrun++];
                    e->g = gi; e->tex = NULL; e->bl = bl;
                    /* (no art: a window title's letter, drawn from its own sheet if drawn as the game's) */
                    if (!g_hdart && titles && g_tex0) { e->tex = g_tex0; IDirect3DBaseTexture8_AddRef(e->tex); e->aref = rs(self, D3DRS_ALPHAREF); }
                    memcpy(e->v, q, sizeof e->v);
                    return D3D_OK;
                }
            }
        } else if (is_quad(q) && !g_canvas_pass && g_tex0 && !(g_font && g_tex0 == g_font) && (q[1].x - q[0].x) * 4 < g_bb_w) {
            /* a quad of another texture, perhaps the icon in front of a name: held until the next draw tells */
            FLUSH(self);
            memcpy(g_cand, q, sizeof g_cand);
            g_cand_tex = g_tex0; IDirect3DBaseTexture8_AddRef(g_cand_tex);
            g_cand_aref = rs(self, D3DRS_ALPHAREF);
            g_have_cand = 1;
            return D3D_OK;
        }
    }
game:
    FLUSH(self);
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (net_area(q) && at_network_top(canvas(), q[0].y) && q[1].x - q[0].x > 60 && q[2].y - q[0].y > 20 && (!g_nbox_cur[2] || q[0].y < g_nbox_cur[1])) {
            g_nbox_cur[0] = q[0].x; g_nbox_cur[1] = q[0].y; g_nbox_cur[2] = q[1].x; g_nbox_cur[3] = q[2].y;
            g_nbox_a = q[0].c >> 24;
        }
        /* (the Help line and the bottom line learn the game's places, and lay themselves out) */
        const vtx_t *lq = g_big_q ? g_big_q : q;
        if (g_help_scroll && help_letter(self, lq)) return D3D_OK;   /* (the network window shown or hidden) */
        if (g_help_scroll && bar_letter(self, lq)) return D3D_OK;    /* (the title screens' bottom line) */
        if (!g_net_window) {
            if (in_nbox(q, 4) || net_arrow_piece(q)) return D3D_OK;   /* (its arrows: also when its box is not drawn) */
            vtx_t w[4]; memcpy(w, q, sizeof w);
            if (help_widen(w, 4)) {
                /* (a corner the game fades, its vertex alpha differing across it: the corners' faded copy, without
                 * the upright edges, as in the draws below) */
                IDirect3DBaseTexture8 *fd = NULL;
                if (g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].faded && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd)
                    for (int i = 1; i < 4 && !fd; i++) if ((w[i].c >> 24) != (w[0].c >> 24)) fd = (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].faded;
                struct saved s2 = before_draw(self);
                if (fd) ORIG(SetTex_t, V_SETTEX)(self, 0, fd);
                HRESULT hr2 = ORIG(DPUP_t, V_DPUP)(self, pt, count, w, stride);
                if (fd) ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
                after_draw(self, s2);
                return hr2;
            }
        }
    }
    /* The network arrows, one piece each: the game draws each as a head and a shaft (whose picture changes while data
     * moves). With the HD sheet bound, the head is drawn as hdui's whole glass arrow (rod and head, from the sheet's
     * unused bottom rows) over both pieces' place and the shaft not at all; while the game's shaft moves, a soft light
     * slides along the rod toward the head */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 && g_tex0 &&
        IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE && is_quad((const vtx_t *)data) && net_area(data)) {
        const vtx_t *q = data;
        D3DSURFACE_DESC td;
        float tw = fabsf(q[1].u - q[0].u) * 32, th = fabsf(q[2].v - q[0].v) * 32;
        int left = q[1].u < q[0].u;                     /* (the lower arrow, pointing left: its picture mirrored) */
        int shaft = tw > 8.5f && tw < 11.5f && th > 3.5f && th < 4.5f, head = tw > 11.5f && tw < 12.5f && th > 7.5f && th < 8.5f;
        if ((shaft || head) && q[1].x - q[0].x <= 16 && q[2].y - q[0].y <= 16 && net_arrow_piece(q) &&
            SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width == 32 && td.Height == 32) {
            /* the game's four shaft pictures each have a groove 2 texels further along (toward the head) than the last,
             * repeating every 8: the glint is at the groove's place, moving smoothly over each step's time, so it goes
             * at the game's speed and stops when the game's does */
            static float last_v[2], step_ms[2] = { 100, 100 }, groove[2]; static DWORD moved[2];
            DWORD now = (DWORD)now_ms();                 /* (to the millisecond: GetTickCount steps in 16 ms) */
            if (shaft) {
                float v = fminf(q[0].v, q[2].v) * 32;
                if (fabsf(v - last_v[left]) > 0.1f) {
                    float dt = (float)(now - moved[left]);
                    if (dt > 15 && dt < 1000) step_ms[left] = step_ms[left] * 0.7f + dt * 0.3f;
                    last_v[left] = v; moved[left] = now;
                    int k = (int)floorf((v - 4) / 6 + 0.5f) & 3;   /* rows 4, 10, 16, 22: grooves at 6.5, 0.5, 2.5, 4.5 */
                    static const float gc[4] = { 6.5f, 0.5f, 2.5f, 4.5f };
                    groove[left] = gc[k];
                }
                return D3D_OK;
            }
            float fa = net_alpha();
            if (!net_shown() || !g_net_arrows || fa <= 0) return D3D_OK;
            float hw = q[1].x - q[0].x, X0 = left ? q[0].x : q[0].x - 0.75f * hw, X1 = left ? q[1].x + 0.75f * hw : q[1].x;
            float Y0 = q[0].y, Y1 = q[2].y, W = X1 - X0, H = Y1 - Y0;
            vtx_t c[8];
            float u0 = 1.0f / 32, u1 = 14.1f / 32;
            for (int i = 0; i < 4; i++) {
                c[i] = q[i];
                c[i].x = i & 1 ? X1 : X0; c[i].y = i & 2 ? Y1 : Y0;
                c[i].u = (i & 1) ^ left ? u1 : u0; c[i].v = i & 2 ? 31.6f / 32 : 26.6f / 32;
            }
            int n = 4;
            float since = (float)(now - moved[left]);
            if (since < step_ms[left] * 2.5f + 50) {
                float ph = fmodf(groove[left] + 2.0f * fminf(since / step_ms[left], 1.0f), 8.0f) / 8.0f;
                float f = 0.04f + ph * 0.5f;                     /* along the rod, from its end to the head's notch */
                float gx = left ? X1 - f * W : X0 + f * W, gy = Y0 + 0.5f * H, gw = W * 5.0f / 13.1f, gh = H * 3.5f / 5.0f;
                DWORD a = (DWORD)((q[0].c >> 24) * sinf(ph * 3.14159f));
                DWORD r = (q[0].c >> 16) & 255, gg = (q[0].c >> 8) & 255, bl = q[0].c & 255;   /* paler than the arrow: a glint */
                DWORD pale = (r + (255 - r) * 6 / 10) << 16 | (gg + (255 - gg) * 6 / 10) << 8 | (bl + (255 - bl) * 6 / 10);
                for (int i = 0; i < 4; i++) {
                    c[4 + i] = q[i];
                    c[4 + i].x = gx + (i & 1 ? 0.5f : -0.5f) * gw; c[4 + i].y = gy + (i & 2 ? 0.5f : -0.5f) * gh;
                    c[4 + i].u = i & 1 ? 5.0f / 32 : 0; c[4 + i].v = i & 2 ? 3.5f / 32 : 0;
                    c[4 + i].c = pale | a << 24;
                }
                n = 8;
            }
            if (!net_shown() || net_moving()) {
                float ax, ay, wx, wy;
                net_seen(X0, X1, Y0, Y1);
                if (!net_place(&ax, &ay, &wx, &wy)) { ax = wx = X0; ay = wy = Y0; }
                for (int i = 0; i < n; i++) { c[i].x = wx + (c[i].x - ax) * g_net_size; c[i].y = wy + (c[i].y - ay) * g_net_size; }
            }
            if (fa < 1) for (int i = 0; i < n; i++) fade_c(&c[i].c, fa);
            HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
            if (n == 8) ORIG(DPUP_t, V_DPUP)(self, pt, count, c + 4, stride);
            return hr;
        }
    }
    /* The map's markers: the game turns the player's marker to where they face, its ball (the stem) with it. A ball
     * (the markers sheet's top row, the red one under it, the small red dot) is drawn upright, as big and where the
     * game's is, so its light is always from the upper left; the point still turns. */
    if (pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 && g_repl[g_bound_repl].bars == 4) {
        const vtx_t *q = data;
        float u0 = 64, u1 = 0, v0 = 64, v1 = 0;
        for (int i = 0; i < 4; i++) {
            u0 = fminf(u0, q[i].u * 64); u1 = fmaxf(u1, q[i].u * 64); v0 = fminf(v0, q[i].v * 64); v1 = fmaxf(v1, q[i].v * 64);
        }
        int ball = (v1 <= 16.01f) || (u0 >= 31.99f && v0 >= 15.99f && v1 <= 32.01f);
        if (ball && !is_quad(q)) {
            float cx = 0, cy = 0;
            for (int i = 0; i < 4; i++) { cx += q[i].x / 4; cy += q[i].y / 4; }
            float hw = hypotf(q[1].x - q[0].x, q[1].y - q[0].y) / 2, hh = hypotf(q[2].x - q[0].x, q[2].y - q[0].y) / 2;
            vtx_t c[4]; memcpy(c, q, sizeof c);
            for (int i = 0; i < 4; i++) {   /* (each corner where its texel corner is: left for the least u, top for the least v;
                                             * its texels a quarter texel in, or the next picture's edge shows along it) */
                int r = q[i].u * 64 > (u0 + u1) / 2, b = q[i].v * 64 > (v0 + v1) / 2;
                c[i].x = cx + (r ? hw : -hw); c[i].y = cy + (b ? hh : -hh);
                c[i].u = (r ? u1 - 0.25f : u0 + 0.25f) / 64; c[i].v = (b ? v1 - 0.25f : v0 + 0.25f) / 64;
            }
            return ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
        }
    }
    /* The Target window's side wedges: the parts sheet's shaded flag (texels 40-60, 50-61) drawn about 10 wide and 44
     * tall (56 with the distance row): the sheet's other picture, made for that shape (ui\wedge.py), in its place. The
     * flag drawn at its own shape is the sheet's */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 &&
        !g_repl[g_bound_repl].bars && g_repl[g_bound_repl].extra && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64, v0 = fminf(q[0].v, q[2].v) * 64, v1 = fmaxf(q[0].v, q[2].v) * 64;
        if (fabsf(u0 - 40) < 0.01f && fabsf(u1 - 60) < 0.01f && fabsf(v0 - 50) < 0.01f && fabsf(v1 - 61) < 0.01f &&
            fabsf(q[2].y - q[0].y) > 3 * fabsf(q[1].x - q[0].x)) {
            vtx_t c[4]; memcpy(c, q, sizeof c);
            for (int i = 0; i < 4; i++) {            /* (the wedge is the picture's middle: U0-U1, V0-V1 in ui\wedge.py) */
                c[i].u = (c[i].u * 64 - 40) / 20 * 0.75f + 0.125f;
                c[i].v = (c[i].v * 64 - 50) / 11 * 0.875f + 0.0625f;
            }
            return draw_track(self, pt, count, c, stride);
        }
    }
    /* The scroll bar (the scroll sheet): its ball and the thumb's ends HD; its track (texels 56-64, all its length) and
     * the thumb the game draws from it (58-64), the game's glass smoothed (the sheet's other picture) */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 &&
        g_repl[g_bound_repl].bars == 2 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64;
        /* its track and the thumb drawn from it: the game's glass, smoothed (as the bars') */
        if (fabsf(u1 - 64) < 0.01f && (fabsf(u0 - 56) < 0.01f || fabsf(u0 - 58) < 0.01f))
            return draw_track(self, pt, count, data, stride);
    }
    /* The bars' value fill: the game draws it shorter than its track (the dim full-height piece the caps end), and
     * not always in the same place against it: a texel inside it top and bottom in the party list, flush with its top
     * and a pixel left of it in battle, a pixel right of it on the party's MP bar. In HD the fill is a cylinder lit as
     * the caps are, drawn on its track from its left end (its length the game's), a texel inside the track top and
     * bottom, in the game's glass tube (its track, the game's rows smoothed along it).
     * The track is drawn after the fill, so it is last frame's (bars do not move between frames); a fill with no
     * track near it is drawn as the game draws it. */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 &&
        g_repl[g_bound_repl].bars == 1 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float v0 = fminf(q[0].v, q[2].v) * 64, v1 = fmaxf(q[0].v, q[2].v) * 64;
        float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64;
        int main = fabsf(v0 - 1) < 0.01f && fabsf(v1 - 7) < 0.01f, mp = fabsf(v0 - 10) < 0.01f && fabsf(v1 - 14) < 0.01f;
        /* the caps: the game draws the big ones with blending off (their soft edge drawn hard) and the MP bar's added
         * onto what is behind (washed out, pale); drawn blended as the rest of the menus are, both are solid gold
         * with a smooth edge */
        int cap = (fabsf(v0 - 8) < 0.01f && fabsf(v1 - 16) < 0.01f && u1 <= 8.01f) ||
                  (fabsf(v0 - 9) < 0.01f && fabsf(v1 - 15) < 0.01f && (u1 <= 12.01f || u0 >= 59.99f));
        if (cap && fabsf(v0 - 8) < 0.01f && u0 >= 3.99f) {   /* (a right cap: where it starts, for the track after it) */
            g_rcaps[g_nrcap & 15][0] = fminf(q[0].x, q[1].x); g_rcaps[g_nrcap & 15][1] = q[0].y; g_rcap_frame[g_nrcap & 15] = g_frame; g_nrcap++;
        }
        if (cap) {
            DWORD ab = rs(self, D3DRS_ALPHABLENDENABLE), sb = rs(self, D3DRS_SRCBLEND), db = rs(self, D3DRS_DESTBLEND);
            g_own++;
            IDirect3DDevice8_SetRenderState(self, D3DRS_ALPHABLENDENABLE, TRUE);
            IDirect3DDevice8_SetRenderState(self, D3DRS_SRCBLEND, D3DBLEND_SRCALPHA);
            IDirect3DDevice8_SetRenderState(self, D3DRS_DESTBLEND, D3DBLEND_INVSRCALPHA);
            g_own--;
            struct saved s2 = before_draw(self);
            HRESULT hr2 = ORIG(DPUP_t, V_DPUP)(self, pt, count, data, stride);
            after_draw(self, s2);
            g_own++;
            IDirect3DDevice8_SetRenderState(self, D3DRS_ALPHABLENDENABLE, ab);
            IDirect3DDevice8_SetRenderState(self, D3DRS_SRCBLEND, sb);
            IDirect3DDevice8_SetRenderState(self, D3DRS_DESTBLEND, db);
            g_own--;
            return hr2;
        }
        /* the character list's selected bar: its coloured highlight drawn from the track's rows, a pixel up and left
         * of the grey track drawn before it (the bar seemed to jump up when chosen): drawn on the track */
        if (fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f) {
            float x0 = fminf(q[0].x, q[1].x), y0 = q[0].y, w = fabsf(q[1].x - q[0].x), h = q[2].y - q[0].y;
            if ((q[0].c & 0xffffff) == 0x808080 && (q[0].c >> 24) < 0x60) {
                float *b = g_bbase[g_nbbase & 15]; b[0] = x0; b[1] = y0; b[2] = w; b[3] = h; g_bbase_frame[g_nbbase & 15] = g_frame; g_nbbase++;
            } else if ((q[0].c & 0xffffff) != 0x808080) {
                for (int i = 0; i < 16; i++) {
                    const float *b = g_bbase[i];
                    if (g_bbase_frame[i] != g_frame || fabsf(b[0] - (x0 + 1)) > 0.01f || fabsf(b[1] - (y0 + 1)) > 0.01f ||
                        fabsf(b[2] - w) > 0.01f || fabsf(b[3] - h) > 0.01f) continue;
                    static vtx_t c[4]; memcpy(c, q, sizeof c);
                    for (int j = 0; j < 4; j++) { c[j].x += 1; c[j].y += 1; }
                    data = c; q = c;
                    g_hl[0] = b[0]; g_hl[1] = b[1]; g_hl[2] = b[0] + b[2]; g_hl[3] = b[1] + b[3]; g_hl_frame = g_frame;
                    break;
                }
            }
        }
        /* the character list's bars: their track is added again after the caps, a pixel into the right one (a bright
         * sliver down the ball's left edge): ended where that cap begins */
        if (fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f && (q[0].c >> 24) < 0x60) {
            float x1 = fmaxf(q[0].x, q[1].x);
            for (int i = 0; i < 16; i++) {
                if (g_rcap_frame[i] != g_frame || fabsf(g_rcaps[i][1] - q[0].y) > 0.5f) continue;
                float cx = g_rcaps[i][0];
                if (x1 > cx + 0.01f && x1 - cx <= 1.5f) {
                    static vtx_t c[4]; memcpy(c, q, sizeof c);
                    float x0 = fminf(q[0].x, q[1].x);
                    for (int j = 0; j < 4; j++) if (c[j].x > cx) { c[j].u = c[j].u + (q[j ^ 1].u - c[j].u) * (c[j].x - cx) / (x1 - x0); c[j].x = cx; }
                    data = c; q = c;
                    break;
                }
            }
        }
        /* a track: the whole height of the fill (rows 0-8) or of the MP bar (9-15, its middle), remembered */
        /* (only the dim track, drawn at about 0x31: a selected slider has a highlight from the same rows over it, a
         * pixel up and left, and the fill taken to that one now and the track the next shimmered) */
        DWORD qa = q[0].c >> 24;
        int track = qa >= 0x10 && qa < 0x60 &&
                    ((fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f) || (fabsf(v0 - 9) < 0.01f && fabsf(v1 - 15) < 0.01f && u0 >= 11.99f && u1 <= 60.01f));
        if (track) {
            bar_track_t *k = &g_tracks[g_ntrack++ & (NTRACK - 1)];
            k->x0 = q[0].x; k->y0 = q[0].y; k->x1 = q[1].x; k->y1 = q[2].y; k->frame = g_frame; k->mp = v0 > 4;
        }
        /* the track's rows (the bars' glass tube, a selected slider's highlight over it, the character list's bars at
         * twice their height, the party's MP bar's middle): the game's glass, each row the game's all along the bar
         * (its texture's colour blotches, a haze and wavy edges at this size, smoothed away), from the sheet's other
         * picture (an HD tube, its walls stretched across the character list's bars as bands, was not the game's look) */
        if ((fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f) || (fabsf(v0 - 9) < 0.01f && fabsf(v1 - 15) < 0.01f && u0 >= 11.99f && u1 <= 60.01f))
            return draw_track(self, pt, count, data, stride);
        if (main || mp) {
            const bar_track_t *best = NULL; float bd = 1e9f;   /* (the nearest: the same every frame) */
            for (int i = 0; i < NTRACK; i++) {
                const bar_track_t *k = &g_tracks[i];
                if (k->frame + 1 < g_frame || k->frame > g_frame || k->mp != mp) continue;
                if (fabsf(k->x0 - q[0].x) <= 1.5f && q[0].y >= k->y0 - 0.5f && q[2].y <= k->y1 + 0.5f && q[1].x <= k->x1 + 1.5f) {
                    float dd = fabsf(k->x0 - q[0].x) + fabsf((k->y0 + k->y1) - (q[0].y + q[2].y)) * 0.5f;
                    if (dd < bd) { bd = dd; best = k; }
                }
            }
            if (best) {
                vtx_t c[4]; memcpy(c, q, sizeof c);
                float len = q[1].x - q[0].x;
                /* (a texel inside the track top and bottom, its rows the game's, so the track's glass wall shows round
                 * it as the game's does: the main bars' track is 8 texels, the party's MP bar's 6) */
                float in = (best->y1 - best->y0) / (main ? 8 : 6);
                for (int i = 0; i < 4; i++) {
                    int top = i < 2, right = i & 1;
                    c[i].x = right ? best->x0 + fminf(len, best->x1 - best->x0) : best->x0;
                    c[i].y = top ? best->y0 + in : best->y1 - in;
                    c[i].v = (top ? v0 : v1) / 64;
                }
                struct saved s2 = before_draw(self);
                HRESULT hr2 = ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
                after_draw(self, s2);
                return hr2;
            }
        }
    }
    if (g_canvas_pass && (!net_shown() || net_moving() || g_net_fade) && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) &&
        !g_swapped && g_tex0 && IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE) {
        const vtx_t *q = data;
        D3DSURFACE_DESC td;
        float ax, ay, wx, wy;
        if (is_quad(q) && q[1].x - q[0].x <= 16 && q[2].y - q[0].y <= 16 && net_area(q) &&
            (net_inside(q[0].x, q[0].y, q[1].x, q[2].y, 5.5f) || net_arrow_piece(q)) &&
            SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width <= 64 && td.Height <= 64) {
            if (!net_shown() || !g_net_arrows || net_alpha() <= 0) return D3D_OK;
            net_seen(q[0].x, q[1].x, q[0].y, q[2].y);    /* shown: part of what is centred */
            if (!net_moving() || !net_place(&ax, &ay, &wx, &wy)) { ax = wx = q[0].x; ay = wy = q[0].y; }   /* (at their own size: where the game put them) */
            vtx_t c[4];
            for (int i = 0; i < 4; i++) { c[i] = q[i]; c[i].x = wx + (q[i].x - ax) * g_net_size; c[i].y = wy + (q[i].y - ay) * g_net_size; }
            return ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
        }
    }
    struct saved s = before_draw(self);
    uint8_t copy[64 * 32];
    UINT nv = nverts(pt, count);
    fvf = 0;
    if (s.active && g_on_top == 1 && !g_canvas_pass && nv && nv <= 64 && stride >= 16 && stride <= 32 &&
        SUCCEEDED(IDirect3DDevice8_GetVertexShader(self, &fvf)) && (fvf & D3DFVF_POSITION_MASK) == D3DFVF_XYZRHW) {
        memcpy(copy, data, nv * stride);
        if (nudge(self, copy, nv, stride)) { data = copy; g_stats_nudged++; }
    }
    /* smoothed art whose texture coordinates stay inside the texture (pieces of a button, joined end to end) is
     * clamped: wrapped, the smoothing at its edge would take in the far side's transparent texels (a dark seam) */
    DWORD au = 0, av = 0; int clamp = 0;
    if (s.repl && stride == sizeof(vtx_t) && nv && nv <= 64 && SUCCEEDED(IDirect3DDevice8_GetVertexShader(self, &fvf)) && fvf == (D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1)) {
        const vtx_t *q = data; clamp = 1;
        for (UINT i = 0; i < nv && clamp; i++) if (q[i].u < -0.001f || q[i].u > 1.001f || q[i].v < -0.001f || q[i].v > 1.001f) clamp = 0;
        if (clamp) {
            au = tss(self, D3DTSS_ADDRESSU); av = tss(self, D3DTSS_ADDRESSV);
            g_own++;
            IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSU, D3DTADDRESS_CLAMP);
            IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSV, D3DTADDRESS_CLAMP);
            g_own--;
        }
    }
    /* A button's drop shadow: the game draws the pill first nearly black, 2 pixels down and right, then the pill
     * itself over it, not quite opaque: where the shadow is not under it (its top 2 pixels, its left 2) the pill
     * shows lighter, a sharp band. In HD the shadow copy also reaches up and left under the whole pill (the piece
     * that ends a pill on the left only), so the pill sits evenly on it; below and right it still shows. */
    if (s.repl && g_canvas_pass && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_TABS && pt == D3DPT_TRIANGLESTRIP &&
        count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) && ((const vtx_t *)data)[0].v < 0.01f) note_tab(data);
    /* a tab is drawn unblended, all of it that is not clear whole (alpha over 0): its picture's soft edge came out as dark
     * steps. Blended, its inside (opaque) the same and its edge smooth. */
    int tab_blend = s.repl && g_canvas_pass && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_TABS;
    DWORD tb[3] = { 0, 0, 0 };
    if (tab_blend) {
        IDirect3DDevice8_GetRenderState(self, D3DRS_ALPHABLENDENABLE, &tb[0]);
        if (tb[0]) tab_blend = 0;
        else {
            IDirect3DDevice8_GetRenderState(self, D3DRS_SRCBLEND, &tb[1]); IDirect3DDevice8_GetRenderState(self, D3DRS_DESTBLEND, &tb[2]);
            g_own++;
            IDirect3DDevice8_SetRenderState(self, D3DRS_ALPHABLENDENABLE, TRUE);
            IDirect3DDevice8_SetRenderState(self, D3DRS_SRCBLEND, D3DBLEND_SRCALPHA); IDirect3DDevice8_SetRenderState(self, D3DRS_DESTBLEND, D3DBLEND_INVSRCALPHA);
            g_own--;
        }
    }
    vtx_t lg[4];
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) && title_shape(data, lg)) data = lg;
    vtx_t sh[4];
    if (clamp && g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data; DWORD c = q[0].c;     /* (a pill's shadow: noted, the pill 2 pixels up and left of it) */
        if (((c >> 16) & 255) <= 0x10 && ((c >> 8) & 255) <= 0x10 && (c & 255) <= 0x10 && (c >> 24) >= 0x40) {
            float d = 2.0f * (q[2].y - q[0].y) / 16.0f;
            note_pill(q[0].x - d, q[0].y - d, q[1].x - d, q[2].y - d);
        }
    }
    if (clamp && g_pill_under && pt == D3DPT_TRIANGLESTRIP && count == 2 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        DWORD c = q[0].c;
        if (((c >> 16) & 255) <= 0x10 && ((c >> 8) & 255) <= 0x10 && (c & 255) <= 0x10 && (c >> 24) >= 0x40) {
            memcpy(sh, q, sizeof sh);
            float dy = 2.0f * (q[2].y - q[0].y) / 16.0f;     /* 2 canvas pixels for a 16-pixel-tall piece */
            sh[0].y -= dy; sh[1].y -= dy;
            if (q[0].u > 0.001f) { sh[0].x -= dy; sh[2].x -= dy; }
            data = sh;
        }
    }
    /* a replacement with a faded copy, drawn with vertex colours whose alpha differs across the quad: the copy */
    IDirect3DBaseTexture8 *faded = NULL;
    if (s.repl && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].faded && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd &&
        stride == sizeof(vtx_t) && nv >= 3 && nv <= 64) {
        const vtx_t *q = data;
        for (UINT i = 1; i < nv && !faded; i++) if ((q[i].c >> 24) != (q[0].c >> 24)) faded = (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].faded;
        if (faded) ORIG(SetTex_t, V_SETTEX)(self, 0, faded);
    }
    HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, data, stride);
    if (tab_blend) {
        g_own++;
        IDirect3DDevice8_SetRenderState(self, D3DRS_ALPHABLENDENABLE, tb[0]);
        IDirect3DDevice8_SetRenderState(self, D3DRS_SRCBLEND, tb[1]); IDirect3DDevice8_SetRenderState(self, D3DRS_DESTBLEND, tb[2]);
        g_own--;
    }
    if (faded) ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
    if (clamp) {
        g_own++;
        IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSU, au);
        IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSV, av);
        g_own--;
    }
    after_draw(self, s);
    return hr;
}
static HRESULT __stdcall hk_DIPUP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT minIdx, UINT numV, UINT count, const void *idx, D3DFORMAT ifmt, const void *data, UINT stride) {
    if (!g_active || g_soft) return ORIG(DIPUP_t, V_DIPUP)(self, pt, minIdx, numV, count, idx, ifmt, data, stride);
    cap("D\n");
    FLUSH(self);
    log_draw(self, "DIPUP", pt, count, data ? (const uint8_t *)data + (size_t)minIdx * stride : NULL, stride, minIdx, numV);
    struct saved s = before_draw(self);
    HRESULT hr = ORIG(DIPUP_t, V_DIPUP)(self, pt, minIdx, numV, count, idx, ifmt, data, stride);
    after_draw(self, s);
    return hr;
}

static HRESULT __stdcall hk_EndScene(IDirect3DDevice8 *self) {
    if (!g_active || g_soft) return ORIG(Scene_t, V_ENDSCENE)(self);
    cap("E\n"); FLUSH(self); defer_draw(self); return ORIG(Scene_t, V_ENDSCENE)(self);
}
static HRESULT __stdcall hk_Clear(IDirect3DDevice8 *self, DWORD n, const D3DRECT *r, DWORD f, D3DCOLOR c, float z, DWORD st) {
    if (!g_active || g_soft) return ORIG(Clear_t, V_CLEAR)(self, n, r, f, c, z, st);
    cap("C %lu %lu %08lx %g %lu\n", (unsigned long)n, (unsigned long)f, (unsigned long)c, z, (unsigned long)st);
    FLUSH(self); return ORIG(Clear_t, V_CLEAR)(self, n, r, f, c, z, st);
}
static HRESULT __stdcall hk_SetTransform(IDirect3DDevice8 *self, D3DTRANSFORMSTATETYPE t, const D3DMATRIX *m) {
    if (!g_active || g_soft) return ORIG(SetXform_t, V_SETXFORM)(self, t, m);
    if (g_cap && m) { cap("X %d", (int)t); for (int i = 0; i < 16; i++) cap(" %g", ((const float *)m)[i]); cap("\n"); }
    FLUSH(self); return ORIG(SetXform_t, V_SETXFORM)(self, t, m);
}
static HRESULT __stdcall hk_SetViewport(IDirect3DDevice8 *self, const D3DVIEWPORT8 *vp) {
    if (!g_active || g_soft) return ORIG(SetVP_t, V_SETVP)(self, vp);
    if (vp) cap("W %lu %lu %lu %lu %g %g\n", vp->X, vp->Y, vp->Width, vp->Height, vp->MinZ, vp->MaxZ);
    FLUSH(self); return ORIG(SetVP_t, V_SETVP)(self, vp); }
/* state changes draw the collected name first, unless they set what is already set */
static HRESULT __stdcall hk_SetRenderState(IDirect3DDevice8 *self, D3DRENDERSTATETYPE st, DWORD v) {
    if (!g_active || g_soft) return ORIG(SetRS_t, V_SETRS)(self, st, v);
    cap("R %d %lu\n", (int)st, (unsigned long)v);
    /* a held icon survives the font's alpha-test reference (it is drawn with its own later) */
    int keep = st == D3DRS_ALPHAREF && g_have_cand && !g_nrun;
    if (!keep && HELD() && !g_in_flush) {
        DWORD cur = rs(self, st);
        if (cur != v && !(g_nrun && pend_note('R', st, 0, cur, v))) {
            WHY("render state %d: %lu -> %lu", (int)st, (unsigned long)cur, (unsigned long)v);
            g_why = g_whybuf; sync(self);
        }
    }
    return ORIG(SetRS_t, V_SETRS)(self, st, v);
}
static HRESULT __stdcall hk_SetTextureStageState(IDirect3DDevice8 *self, DWORD stage, D3DTEXTURESTAGESTATETYPE t, DWORD v) {
    if (!g_active || g_soft) return ORIG(SetTSS_t, V_SETTSS)(self, stage, t, v);
    cap("S %lu %d %lu\n", (unsigned long)stage, (int)t, (unsigned long)v);
    if (HELD() && !g_in_flush) {
        DWORD cur = 0; IDirect3DDevice8_GetTextureStageState(self, stage, t, &cur);
        if (cur != v && !(g_nrun && stage == 0 && pend_note('S', stage, t, cur, v))) {
            WHY("stage %lu state %d: %lu -> %lu", (unsigned long)stage, (int)t, (unsigned long)cur, (unsigned long)v); g_why = g_whybuf; sync(self);
        }
    }
    return ORIG(SetTSS_t, V_SETTSS)(self, stage, t, v);
}
typedef HRESULT(__stdcall *SetPS_t)(IDirect3DDevice8 *, DWORD);
static HRESULT __stdcall hk_SetPixelShader(IDirect3DDevice8 *self, DWORD h) {
    if (!g_active || g_soft) return ORIG(SetPS_t, V_SETPS)(self, h);
    cap("P %lu\n", (unsigned long)h); FLUSH(self); return ORIG(SetPS_t, V_SETPS)(self, h);
}
static HRESULT __stdcall hk_SetVertexShader(IDirect3DDevice8 *self, DWORD h) {
    if (!g_active || g_soft) return ORIG(SetVS_t, V_SETVS)(self, h);
    cap("V %lu\n", (unsigned long)h);
    if (HELD() && !g_in_flush) {
        DWORD cur = 0; IDirect3DDevice8_GetVertexShader(self, &cur);
        if (cur != h && !(g_nrun && pend_note('V', 0, 0, cur, h))) {
            WHY("vertex format %#lx -> %#lx", (unsigned long)cur, (unsigned long)h); g_why = g_whybuf; sync(self);
        }
    }
    return ORIG(SetVS_t, V_SETVS)(self, h);
}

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
/* --- leaving a chain cleanly ----------------------------------------------------------------------------------
 * When another hook was put into a slot after ours (ximap's, say), the vtable points at it and it calls ours:
 * unpatching would cut it out, so hdui used to stay in its chain as a pass-through until the game restarted (each
 * reload left one more: a hop on every call). Our own addons (xihdui, ximap, xiperf) share a small protocol
 * instead, two exports each DLL answers for its own hook functions:
 *   int xi_chain_next(void *hook, void **next)    1 and the function that hook calls next, or 0 (not one of ours)
 *   int xi_chain_relink(void *hook, void *next)   1 once that hook calls next instead, or 0
 * Leaving a slot it is not on top of, hdui walks the chain from the vtable down, asking each hook's DLL what it calls
 * next; the one that calls hdui's hook is told to call what hdui calls instead, and hdui is out of the chain. A hook
 * of a DLL without the protocol ends the walk: hdui then stays as a pass-through, as before.
 * Going in is as polite. ximap reads the game's own draws (the letters under the compass), which hdui keeps and draws its
 * own way: it has to see them first, whichever loads last. A DLL may say so of a hook of its own:
 *   int xi_chain_first(void *hook)                1 while that hook should be called before others
 * and hdui goes in under the hooks on top that do, telling the lowest of them to call it. (ximap used to write itself
 * into the vtable again above a hdui loaded after it, a limited number of times.) */
typedef int (*chain_next_t)(void *, void **);
typedef int (*chain_relink_t)(void *, void *);
typedef int (*chain_first_t)(void *);
/* mine into slot: at the top of the vtable, or under those that are to be first; *my_next: what it calls (set before
 * anything calls mine) */
void hdui_chain_place(void **vtbl, int slot, void *mine, void **my_next) {
    void *cur = vtbl[slot], *over = NULL; chain_relink_t over_relink = NULL;
    for (int step = 0; step < 32 && cur; step++) {
        HMODULE m = NULL;
        if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)cur, &m) || !m) break;
        chain_first_t ff = (chain_first_t)(void *)GetProcAddress(m, "xi_chain_first");
        chain_next_t nf = (chain_next_t)(void *)GetProcAddress(m, "xi_chain_next");
        chain_relink_t rf = (chain_relink_t)(void *)GetProcAddress(m, "xi_chain_relink");
        void *nx = NULL;
        if (!ff || !nf || !rf || ff(cur) != 1 || !nf(cur, &nx) || !nx) break;
        over = cur; over_relink = rf; cur = nx;
    }
    *my_next = cur;
    if (over && over_relink(over, mine) == 1) return;
    *my_next = vtbl[slot];
    DWORD old;
    VirtualProtect(&vtbl[slot], sizeof(void *), PAGE_EXECUTE_READWRITE, &old);
    vtbl[slot] = mine;
    VirtualProtect(&vtbl[slot], sizeof(void *), old, &old);
}
int hdui_splice_out(void **vtbl, int slot, void *mine, void *my_next) {
    void *cur = vtbl[slot];
    for (int step = 0; step < 32 && cur && cur != mine; step++) {
        HMODULE m = NULL;
        if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)cur, &m) || !m) return 0;
        chain_next_t nf = (chain_next_t)(void *)GetProcAddress(m, "xi_chain_next");
        chain_relink_t rf = (chain_relink_t)(void *)GetProcAddress(m, "xi_chain_relink");
        void *nx = NULL;
        if (!nf || !rf || !nf(cur, &nx) || !nx) return 0;
        if (nx == mine) return rf(cur, my_next);
        cur = nx;
    }
    return 0;
}
int canvas_chain(void *fn, void **next, void *relink);   /* canvas.c: the same, for its own hooks */
EXPORT int xi_chain_next(void *hook, void **next) {
    for (int i = 0; i < V_COUNT; i++) if (g_orig[i] && g_hookfn[i] == hook) { *next = g_orig[i]; return 1; }
    return canvas_chain(hook, next, NULL);
}
EXPORT int xi_chain_relink(void *hook, void *next) {
    for (int i = 0; i < V_COUNT; i++) if (g_orig[i] && g_hookfn[i] == hook) { g_orig[i] = next; return 1; }
    return canvas_chain(hook, NULL, next);
}

static void unpatch(int i) {
    if (!g_orig[i]) return;
    DWORD old;
    VirtualProtect(&g_vtbl[i], sizeof(void *), PAGE_EXECUTE_READWRITE, &old);
    g_vtbl[i] = g_orig[i];
    VirtualProtect(&g_vtbl[i], sizeof(void *), old, &old);
    g_orig[i] = NULL;
}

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

/* hdui_glyphs.bin: the relayout's glyph table, kerning and A8L8 atlas (see tools/fonts/make_glyph_atlas.py) */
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
}
static void release_textures(void) {
    rcache_release();
    free_repl();
    if (g_hd) { IDirect3DTexture8_Release(g_hd); g_hd = NULL; }
    if (g_atlas) { IDirect3DTexture8_Release(g_atlas); g_atlas = NULL; }
    if (g_prev) { IDirect3DTexture8_Release(g_prev); g_prev = NULL; }
    g_ngl = g_nkp = 0;
}

/* Other hdui copies in the game: an addon reload that loads a new version leaves the old DLL loaded (pinned: a vtable
 * may still point into it). Each is switched off (hdui_active(0), from 0.11.0 on: everything passes straight through,
 * the Window Effect's code given back), so only this copy draws and a reload is as good as a restart. g_old_stuck:
 * how many could not be (from before 0.11.0). */
static int g_old_stuck;
static void retire_others(void) {
    HMODULE self = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)retire_others, &self);
    g_old_stuck = 0;
    HANDLE sn = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, 0);
    if (sn == INVALID_HANDLE_VALUE) return;
    MODULEENTRY32 me = { .dwSize = sizeof me };
    for (BOOL ok = Module32First(sn, &me); ok; ok = Module32Next(sn, &me)) {
        if (me.hModule == self || !GetProcAddress(me.hModule, "hdui_install")) continue;
        void (__cdecl *act)(int) = (void (__cdecl *)(int))(void *)GetProcAddress(me.hModule, "hdui_active");
        if (act) act(0); else g_old_stuck++;
    }
    CloseHandle(sn);
}
/* this copy, left in a chain as a pass-through when it was unloaded: out of it now where the hooks above can be
 * asked (a newer copy calls it on the old ones once it is installed: then the hook above is often the newer copy's).
 * Returns how many slots still pass through here. */
int canvas_resplice(void);
EXPORT int hdui_resplice(void) {
    if (!g_vtbl || !g_soft) return 0;
    int left = 0;
    for (int i = 0; i < V_COUNT; i++) {
        if (!g_orig[i]) continue;
        if (hdui_splice_out(g_vtbl, i, g_hookfn[i], g_orig[i])) g_orig[i] = NULL; else left++;
    }
    return left + canvas_resplice();
}
/* every other hdui copy asked to leave the chains it was left in (those from 0.12.8 on: older ones cannot be) */
static void resplice_others(void) {
    HMODULE self = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)resplice_others, &self);
    HANDLE sn = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, 0);
    if (sn == INVALID_HANDLE_VALUE) return;
    MODULEENTRY32 me = { .dwSize = sizeof me };
    for (BOOL ok = Module32First(sn, &me); ok; ok = Module32Next(sn, &me)) {
        if (me.hModule == self) continue;
        int (__cdecl *rs)(void) = (int (__cdecl *)(void))(void *)GetProcAddress(me.hModule, "hdui_resplice");
        if (rs) rs();
    }
    CloseHandle(sn);
}
/* how many older hdui copies are still drawing (from before 0.11.0: only a restart stops them) */
EXPORT int hdui_old_copies(void) { return g_old_stuck; }

/* dev: the game's IDirect3DDevice8; atlas: hdui_sheet.bin; glyphs: hdui_glyphs.bin (NULL: no relayout).
 * Returns 0, or a negative error. */
/* the crash report's line on hdui's own textures */
static void cr_state(char *o, size_t n) {
    int k = snprintf(o, n, "frame %u, stage 0: the game's %p, bound %p; sheet %p, HD sheet %p, atlas %p, preview %p; %d replacements, %d cached:",
                     g_frame, (void *)g_tex0, (void *)g_bound0, (void *)g_font, (void *)g_hd, (void *)g_atlas, (void *)g_prev, g_nrepl, g_nrcache);
    for (int i = 0; i < g_nrcache && k > 0 && (size_t)k < n - 32; i++)
        if (g_rcache[i].idx >= 0) k += snprintf(o + k, n - k, " %p=%d", (void *)g_rcache[i].t, g_rcache[i].idx);
}
/* the crash recorder's files, written now (0 none; 1 the dump, 2 the report): a test */
EXPORT int hdui_crashtest(void) { return cr_write(NULL, "test"); }

EXPORT int hdui_install(void *dev, const char *atlas, const char *glyphs) {
    {                                            /* the crash recorder, its files beside the atlas (the addon's folder) */
        char dir[MAX_PATH]; snprintf(dir, sizeof dir, "%s", atlas ? atlas : "");
        char *sl = strrchr(dir, '\\'); if (sl) *sl = 0; else dir[0] = 0;
        cr_install(dir, cr_state);
    }
    if (g_dev) return -1;
    /* stay loaded for the life of the game: a vtable may still point here if something hooked it after us */
    HMODULE self;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN, (LPCSTR)hdui_install, &self);
    g_dev = dev;
    int e = load_atlas(atlas);
    if (!e && glyphs) e = load_glyphs(glyphs);
    if (e) { release_textures(); g_dev = NULL; return e; }
    retire_others();                               /* (only now: files that fail to load leave the older copy running) */
    IDirect3DSurface8 *s = NULL;
    if (SUCCEEDED(IDirect3DDevice8_GetBackBuffer(g_dev, 0, D3DBACKBUFFER_TYPE_MONO, &s)) && s) { g_bb_w = surface_width(s); IDirect3DSurface8_Release(s); }
    if (SUCCEEDED(IDirect3DDevice8_GetRenderTarget(g_dev, &s)) && s) { g_rt_full = surface_width(s) >= g_bb_w; IDirect3DSurface8_Release(s); }
    neg_clear();
    set_tex0(NULL); g_font = NULL; g_swapped = 0;
    /* After a soft uninstall our hooks are still in the chain (under another hook): patching again would loop
     * (ours -> theirs -> ours ...). They just start working again. */
    if (g_soft && *(void ***)g_dev == g_vtbl) {
        g_soft = 0;
        /* (the slots it left cleanly, spliced out, get its hooks again, on top; the rest are still in their chains) */
        for (int i = 0; i < V_COUNT; i++) if (g_hookfn[i] && !g_orig[i]) patch(i, g_hookfn[i]);
        resplice_others();
        hdui_canvas_enable(g_active && g_canvas_on);   /* (hdui off across a reload: the canvas stays off) */
        wfx_apply(g_active);
        return 0;
    }
    g_vtbl = *(void ***)g_dev;
    /* the 4x menu canvas first, so our hooks sit on top of its own and call through to them */
    /* (its Reset hook lets hdui drop what it holds before a Reset: without it, a held DEFAULT-pool texture would make
     * Reset fail and leave the device lost, so hdui does not run without it) */
    int ce = hdui_canvas_install(g_dev);
    if (ce && ce != -1) { release_textures(); g_dev = NULL; return -8; }
    hdui_canvas_enable(g_active && g_canvas_on);   /* (hdui off across a reload: the canvas stays off) */
    g_soft = 0;
    patch(V_GETTEX, hk_GetTexture); patch(V_APPLYSB, hk_ApplyStateBlock); patch(V_CAPTURESB, hk_CaptureStateBlock); patch(V_CREATESB, hk_CreateStateBlock); patch(V_SETPS, hk_SetPixelShader);
    patch(V_PRESENT, hk_Present); patch(V_SETRT, hk_SetRenderTarget); patch(V_SETTEX, hk_SetTexture);
    patch(V_DP, hk_DP); patch(V_DIP, hk_DIP); patch(V_DPUP, hk_DPUP); patch(V_DIPUP, hk_DIPUP);
    patch(V_ENDSCENE, hk_EndScene); patch(V_CLEAR, hk_Clear); patch(V_SETXFORM, hk_SetTransform); patch(V_SETVP, hk_SetViewport);
    patch(V_SETRS, hk_SetRenderState); patch(V_SETTSS, hk_SetTextureStageState); patch(V_SETVS, hk_SetVertexShader);
    wfx_apply(g_active);
    resplice_others();
    return 0;
}

/* Returns 0, or 1 when another hook had been installed on top of ours: then nothing is unhooked (that would cut it
 * out); our hooks and the canvas just pass everything through until the next install. */
EXPORT int hdui_uninstall(void) {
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
        else if (hdui_splice_out(g_vtbl, i, g_hookfn[i], g_orig[i])) g_orig[i] = NULL;
        else ours = 0;
    }
    /* the canvas's hooks sit below ours: given back once ours all are (else only switched off, as it stays in the
     * chains ours stay in, to be switched on again by the next install) */
    if (ours) hdui_canvas_uninstall();
    else { g_soft = 1; hdui_canvas_enable(0); }
    g_canvas_pass = 0; g_ndg = g_ndv = 0;
    release_run(g_nrun); g_nrun = 0;
    if (g_have_cand) { IDirect3DBaseTexture8_Release(g_cand_tex); g_cand_tex = NULL; g_have_cand = 0; }
    release_textures();                  /* first: a rebind through our own (still chained) hook must not swap again */
    g_swapped = 0;
    if (rebind) IDirect3DDevice8_SetTexture(g_dev, 0, g_tex0);   /* still held (set_tex0), so still alive */
    set_tex0(NULL);
    if (g_font) { IDirect3DBaseTexture8_Release(g_font); g_font = NULL; }
    if (g_log) { fclose(g_log); g_log = NULL; }
    if (g_cap) { fclose(g_cap); g_cap = NULL; }
    if (g_cap_next) { fclose(g_cap_next); g_cap_next = NULL; }
    if (g_hlog) { fclose(g_hlog); g_hlog = NULL; }
    if (g_textf) { fclose(g_textf); g_textf = NULL; g_textf_cap = 0; }
    g_dev = NULL; g_swapped = 0;
    return ours ? 0 : 1;
}

/* hdui_textures.bin (tools\build_textures.py): 'HDR1', u32 count; each: u32 width, height, format, u64 hash (of
 * the game's texture, see tex_hash), u32 HD width, height, levels, then each level's BGRA rows (or,
 * with levels' 0x100 set, one level of DXT5 blocks). Returns the number
 * loaded, or a negative error. Optional: without it nothing else is replaced. */
EXPORT int hdui_textures(const char *path) {
    if (!g_dev) return -1;
    rcache_release();
    free_repl();
    FILE *f = fopen(path, "rb");
    if (!f) return -2;
    char magic[4]; uint32_t n;
    if (fread(magic, 1, 4, f) != 4 || (memcmp(magic, "HDR1", 4) && memcmp(magic, "HDR2", 4)) || fread(&n, 4, 1, f) != 1 || n > MAXREPL) { fclose(f); return -3; }
    int v2 = !memcmp(magic, "HDR2", 4);
    for (uint32_t i = 0; i < n; i++) {
        uint32_t a[3], b[3]; uint64_t h; int32_t text = -1;
        /* (levels with 0x100 set: one level of DXT5 blocks, a large picture that would not fit uncompressed, the big
         * font's sheet at 2x) */
        if (fread(a, 4, 3, f) != 3 || fread(&h, 8, 1, f) != 1 || (v2 && fread(&text, 4, 1, f) != 1) || fread(b, 4, 3, f) != 3) { fclose(f); return -3; }
        int dxt = (b[2] & 0x100) != 0;
        if (dxt) b[2] = 1;
        if (!b[0] || !b[1] || b[0] > 8192 || b[1] > 8192 || !b[2] || b[2] > 14 || (dxt && ((b[0] | b[1]) & 3))) { fclose(f); return -3; }
        IDirect3DTexture8 *t = NULL;
        if (FAILED(IDirect3DDevice8_CreateTexture(g_dev, b[0], b[1], b[2], 0, dxt ? D3DFMT_DXT5 : D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &t))) { fclose(f); return -4; }
        for (uint32_t l = 0; l < b[2]; l++) {
            uint32_t lw = b[0] >> l ? b[0] >> l : 1, lh = b[1] >> l ? b[1] >> l : 1;
            D3DLOCKED_RECT lr; size_t got = 0, want = dxt ? (size_t)(lw / 4) * (lh / 4) : (size_t)lw * lh;
            if (FAILED(IDirect3DTexture8_LockRect(t, l, &lr, NULL, 0))) { IDirect3DTexture8_Release(t); fclose(f); return -5; }
            if (dxt) for (uint32_t y = 0; y < lh / 4; y++) got += fread((uint8_t *)lr.pBits + y * lr.Pitch, 16, lw / 4, f);   /* (rows of blocks) */
            else for (uint32_t y = 0; y < lh; y++) got += fread((uint8_t *)lr.pBits + y * lr.Pitch, 4, lw, f);
            IDirect3DTexture8_UnlockRect(t, l);
            if (got != want) { IDirect3DTexture8_Release(t); fclose(f); return -6; }
        }
        if (text == TEXT_FADED || text == TEXT_EXTRA) {   /* the faded copy (or other picture) of the entry with the same key before it */
            int j = g_nrepl - 1;
            while (j >= 0 && !(g_repl[j].w == a[0] && g_repl[j].h == a[1] && g_repl[j].fmt == a[2] && g_repl[j].hash == h)) j--;
            IDirect3DTexture8 **slot = j < 0 ? NULL : text == TEXT_FADED ? &g_repl[j].faded : &g_repl[j].extra;
            if (slot && !*slot) *slot = t; else IDirect3DTexture8_Release(t);
            continue;
        }
        g_repl[g_nrepl++] = (repl_t){ a[0], a[1], a[2], h, t, NULL, NULL, text >= 0 && text < 64 ? text : -1, text == TEXT_BARS ? 1 : text == TEXT_SCROLL ? 2 : text == TEXT_CURSOR ? 3 : text == TEXT_MARKERS ? 4 : text == TEXT_INFO ? BARS_INFO : text == TEXT_TABS ? BARS_TABS : text == TEXT_LOGO ? BARS_LOGO : text == TEXT_TITLEBTN ? BARS_TITLEBTN : text == TEXT_TOKEN ? BARS_TOKEN : 0 };
    }
    fclose(f);
    return g_nrepl;
}

/* hdui_harvest.txt (tools\game_refs.py): the game's textures to save for the next build, '<name> <width> <height>
 * <format> <hash in hex>' a line, each to <dir>\<name>.tex the first time the game binds it (one already there is
 * left out). Returns how many are waited for; path NULL stops it. */
EXPORT int hdui_harvest(const char *path, const char *dir) {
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
/* how many textures hdui_harvest has saved since it was given its list */
EXPORT int hdui_harvested(void) { int n = 0; for (int i = 0; i < g_nwant; i++) n += g_want[i].done == 1; return n; }

/* for the tests: out[3] = replacements bound, textures checked against them, the last hash computed (low 32 bits) */
EXPORT void hdui_debug_repl(double *out) { out[0] = g_stats_repl; out[1] = g_stats_repl_checked; out[2] = (double)(uint32_t)g_repl_last_hash; out[3] = g_stats_repl_drawn; }

/* for the tests: the texture really bound on a stage (GetTexture answers with what the game bound) */
EXPORT void *hdui_debug_bound(DWORD stage) {
    IDirect3DBaseTexture8 *t = NULL;
    if (!g_dev || FAILED(g_orig[V_GETTEX] ? ORIG(GetTex_t, V_GETTEX)(g_dev, stage, &t) : IDirect3DDevice8_GetTexture(g_dev, stage, &t))) return NULL;
    if (t) IDirect3DBaseTexture8_Release(t);
    return t;
}

/* the menu canvas at 4x on / off (takes effect at the next Present) */
EXPORT void hdui_canvas(int on) { g_canvas_on = on ? 1 : 0; if (g_active) hdui_canvas_enable(g_canvas_on); }

/* a copy's version from its file name (xihdui-<v>.dll, or hdui-<v>.dll before 0.13): 1 if read */
static int mod_version(HMODULE m, int v[3]) {
    char p[MAX_PATH];
    if (!m || !GetModuleFileNameA(m, p, sizeof p)) return 0;
    const char *n = strrchr(p, '\\'); n = n ? n + 1 : p;
    if (!_strnicmp(n, "xi", 2)) n += 2;
    return sscanf(n, "hdui-%d.%d.%d", &v[0], &v[1], &v[2]) == 3 || sscanf(n, "HDUI-%d.%d.%d", &v[0], &v[1], &v[2]) == 3;
}
static int g_older_refused;                      /* an older copy loaded later tried to turn this one off (times) */
static char g_older_path[MAX_PATH];              /* and which: its DLL */
/* An older copy loaded after this one (the old hdui addon, loaded beside xihdui) turns every other copy off as it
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
    void (__cdecl *act)(int) = (void (__cdecl *)(int))(void *)GetProcAddress(caller, "hdui_active");
    if (act) act(0);
    if (!GetModuleFileNameA(caller, g_older_path, sizeof g_older_path)) g_older_path[0] = 0;
    g_older_refused++;
    return 1;
}
/* times an older copy, loaded later, was turned off for trying to turn this one off (the addon says so) */
EXPORT int hdui_older_refused(void) { return g_older_refused; }
EXPORT const char *hdui_older_path(void) { return g_older_path; }

/* hdui on (1) or doing nothing (0: every hook straight through, the canvas off, the game's own texture back on stage
 * 0: the game as if hdui were not loaded). Called between frames (from the addon). */
EXPORT void hdui_active(int on) {
    if (!on && g_dev && refuse_older(__builtin_return_address(0))) return;
    on = on ? 1 : 0;
    if (on == g_active) return;
    if (!on) {
        if (g_dev && (g_nrun || g_have_cand) && !g_in_flush) { g_why = "hdui turned off"; sync(g_dev); }
        g_ndg = g_ndv = 0;                         /* (deferred damage numbers: not drawn) */
        if (g_dev && g_tex0 && g_bound0 != g_tex0) ORIG(SetTex_t, V_SETTEX)(g_dev, 0, g_tex0);
        g_bound0 = g_tex0; g_swapped = 0; g_text_set = -1; g_bound_repl = -1;
        hdui_canvas_enable(0);
        wfx_apply(0);
        g_active = 0;
        g_tt_frame = ~0u;                          /* (the distance: not drawn, for xirange) */
        if (g_dev) state_write(0);
    } else {
        g_nhf = 0; g_nbf[0] = g_nbf[1] = 0; g_bf_frame = ~0u;   /* (the Help line's and the bottom line's letters) */
        for (int i = 0; i < 8; i++) g_bt[i].frame = 0;
        g_frame += 2;                              /* (nothing noted before reads as this frame's or the last's) */
        if (g_dev) {
            IDirect3DBaseTexture8 *t = NULL;
            ORIG(GetTex_t, V_GETTEX)(g_dev, 0, &t);
            set_tex0(t); g_bound0 = t;
            if (t) IDirect3DBaseTexture8_Release(t);
        }
        g_active = 1;
        hdui_canvas_enable(g_canvas_on);
        wfx_apply(1);
    }
}
/* hdui's art (1), or none of it (0): see g_hdart */
EXPORT void hdui_hdart(int on) {
    on = on ? 1 : 0;
    if (on == g_hdart) return;
    if (g_dev && g_active && !g_soft) {
        if (g_nrun && !g_in_flush) { g_why = "HD art switched"; sync(g_dev); }
        g_hdart = on;
        if (g_tex0) bind0(g_dev);                 /* (the game's texture, or its replacement, bound now) */
    } else g_hdart = on;
}

/* swap: use the HD sheet; top: 0 normal depth test, 1 nudge names `nudge` world units toward the camera, 2 always
 * on top; mips: trilinear filtering of the HD sheet. -1 (or a negative nudge) = unchanged */
EXPORT void hdui_config(int swap, int top, int mips, float nudge) {
    if (swap >= 0) g_on_swap = swap;
    if (top >= 0) g_on_top = top;
    if (mips >= 0) g_on_mips = mips;
    if (nudge >= 0) g_nudge = nudge;
}

/* relayout on/off; sqex: 1 Square Enix's spacing, 0 the font's; tracking: extra space after each glyph in sheet
 * texels for the font's spacing. Negative (tracking <= -100) = unchanged. Names (set 0). */
EXPORT void hdui_layout(int on, int sqex, float tracking) {
    if (on >= 0) g_on_layout = on;
    if (sqex >= 0) g_sqex[0] = sqex;
    if (tracking > -100) g_tracking[0] = tracking;
}

/* one glyph set's style (0 names, 1 damage numbers): sqex 1/0 (negative = unchanged), tracking (<= -100 =
 * unchanged), size (<= 0 = unchanged) */
EXPORT void hdui_style(int set, int sqex, float tracking, float size) {
    if (set < 0 || set >= NSETS) return;
    if (sqex >= 0) g_sqex[set] = sqex;
    if (tracking > -100) g_tracking[set] = tracking;
    if (size > 0.1f && size < 10) g_size[set] = size;
}

/* the small menu font: 0 Square Enix's glyph shapes in HD (the tall +), 1 the font's own (and punctuation beside
 * nameplate digits in the nameplate font) */
EXPORT void hdui_glyphs(int natural) { g_natural = natural ? 1 : 0; }

/* menu art on the 4x canvas: 1 smooth (the game's look), 0 as the game filters it (every texel shows) */
EXPORT void hdui_smooth(int on) { g_smooth_art = on ? 1 : 0; }

/* buttons: 1 the shadow under the whole pill (even), 0 the game's (offset, the pill's top shows lighter through it) */
EXPORT void hdui_pills(int under) { g_pill_under = under ? 1 : 0; }

/* out[4], per frame, averaged: ms of hdui's text relayout and drawing (its glyph lookups included), glyphs looked up,
 * textures matched, and ms of the whole frame */
EXPORT void hdui_perf(double *out) { out[0] = g_p_layout; out[1] = g_p_lookup; out[2] = g_p_repl; out[3] = g_p_frame; }

/* the network panel's numbers (top right): size (1 the game's; <= 0 unchanged), show (0 hidden; < 0 unchanged) */
EXPORT void hdui_net(float size, int show) { if (size > 0.1f && size <= 3) g_net_size = size; if (show >= 0) g_net_show = show; }
/* the network panel's green arrows: 1 shown, 0 hidden (the numbers are then centred alone) */
EXPORT void hdui_netarrows(int show) { g_net_arrows = show ? 1 : 0; }
EXPORT void hdui_netfade(int on) { g_net_fade = on ? 1 : 0; }
/* a space before a capital straight after a small letter in a label ("MasterLevels", "PortBastok"): 1 on */
EXPORT void hdui_wordspace(int on) { g_wordspace = on ? 1 : 0; }
/* the menu cursor's style: 0 crystal, 1 faithful (the game's facets, no glass) */
EXPORT void hdui_cursorstyle(int style) { g_cursor_style = style == 1; }
/* A damage number drawn for the settings window's preview (hdui_preview): laid out as one in the scene is (the size,
 * spacing and shape settings), then drawn here, in memory, from the atlas, as the game's two passes are drawn: its glow
 * added (the game's 0x..962626, SRCALPHA onto ONE) and the number over it (0x..c08080, SRCALPHA over), each colour the
 * atlas's times the vertex's (MODULATE) and its alpha four times theirs (MODULATE4X), texels under the game's alpha
 * reference (96) left out; the outline layer first, then the fill. At the game's size for this screen (2.83 screen
 * pixels per sheet texel at 3840 wide, from captures), on a dark ground. Into a managed texture (it survives a
 * Reset), redrawn only when the text or a setting changes. */
static int g_prev_w, g_prev_h; static uint32_t g_prev_key;
static int set1_glyph(unsigned cp) {
    for (int i = 0; i < g_ngl; i++) if (g_gl[i].set == 1 && g_gl[i].kind == K_CELL && g_gl[i].cp == cp && g_gl[i].res != 2) return i;
    return -1;
}
static void prev_draw(float *img, int W, int H, const uint8_t *at, int ap, float x0, float y0, float dw, float dh,
                      const uint16_t *sl, const float *col, int add) {
    int ix0 = (int)floorf(x0), iy0 = (int)floorf(y0), ix1 = (int)ceilf(x0 + dw), iy1 = (int)ceilf(y0 + dh);
    for (int y = iy0 < 0 ? 0 : iy0; y < iy1 && y < H; y++)
        for (int x = ix0 < 0 ? 0 : ix0; x < ix1 && x < W; x++) {
            float u = sl[0] + ((x + 0.5f - x0) / dw) * sl[2] - 0.5f, v = sl[1] + ((y + 0.5f - y0) / dh) * sl[3] - 0.5f;
            int ui = (int)floorf(u), vi = (int)floorf(v); float fu = u - ui, fv = v - vi, L = 0, A = 0;
            for (int k = 0; k < 4; k++) {                  /* bilinear, inside the glyph's own rectangle */
                int uu = ui + (k & 1), vv = vi + (k >> 1);
                if (uu < sl[0] || vv < sl[1] || uu >= sl[0] + sl[2] || vv >= sl[1] + sl[3]) continue;
                float w = ((k & 1) ? fu : 1 - fu) * ((k >> 1) ? fv : 1 - fv);
                const uint8_t *t = at + vv * ap + uu * 2;   /* (A8L8: luminance, then alpha) */
                L += w * t[0]; A += w * t[1];
            }
            float a = A / 255 * col[3] * 4; if (a > 1) a = 1;
            if (a * 255 < 96) continue;
            float *d = img + (y * W + x) * 3;
            for (int c = 0; c < 3; c++) {
                float src = L / 255 * col[c];
                d[c] = add ? d[c] + src * a : src * a + d[c] * (1 - a);
            }
        }
}
EXPORT void *hdui_preview(const char *text, int W, int H) {
    if (!g_dev || !g_atlas || !text || W < 8 || H < 8 || W > 2048 || H > 512) return NULL;
    uint32_t key = name_hash(text) ^ (uint32_t)(W * 7919 + H) ^ (uint32_t)(g_size[1] * 1000) * 31 ^ (uint32_t)(g_tracking[1] * 1000) * 131 ^
                   (uint32_t)(g_sqex[1] * 7 + g_true_shape * 13) ^ g_bb_w;
    if (g_prev && key == g_prev_key && W == g_prev_w && H == g_prev_h) return g_prev;
    if (g_prev && (W != g_prev_w || H != g_prev_h)) { IDirect3DTexture8_Release(g_prev); g_prev = NULL; }
    if (!g_prev && FAILED(IDirect3DDevice8_CreateTexture(g_dev, W, H, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &g_prev))) { g_prev = NULL; return NULL; }
    g_prev_w = W; g_prev_h = H;
    float *img = malloc(sizeof(float) * 3 * W * H);
    if (!img) return g_prev;                       /* (the key not taken: drawn when there is memory) */
    g_prev_key = key;
    for (int i = 0; i < W * H; i++) { img[i * 3] = 0.13f; img[i * 3 + 1] = 0.13f; img[i * 3 + 2] = 0.16f; }
    /* the number as a run of the game's cells, at the game's size, its baseline near the bottom */
    float sc = 2.83f * (g_bb_w ? g_bb_w : 3840) / 3840.0f;
    static elem_t saved[MAXRUN]; int nsaved = g_nrun;
    memcpy(saved, g_run, sizeof(elem_t) * (nsaved < MAXRUN ? nsaved : MAXRUN));
    int n = 0; float x = 0, top = H * 0.5f;
    for (const char *c = text; *c && n < MAXRUN; c++) {
        int gi = set1_glyph((unsigned char)*c);
        if (gi < 0) continue;
        const glyph_t *g = &g_gl[gi];
        elem_t *e = &g_run[n++];
        memset(e, 0, sizeof *e); e->g = gi; e->bl = NAN;
        float w = g->cw * sc, h = g->ch * sc, y = top - g->base * sc;
        for (int k = 0; k < 4; k++) { e->v[k].x = x + (k & 1 ? w : 0); e->v[k].y = y + (k & 2 ? h : 0); e->v[k].rhw = 1; }
        x += w;
    }
    if (n) {
        float px[MAXRUN], es[MAXRUN], ey[MAXRUN]; int gd[MAXRUN];
        int cv = g_canvas_pass; g_canvas_pass = 0;
        float base = layout_scene(n, 0, px, es, ey, gd);
        g_canvas_pass = cv;
        float lo = 1e9f, hi = -1e9f;                       /* (centred across the picture) */
        for (int i = 0; i < n; i++) { const glyph_t *g = &g_gl[gd[i]]; lo = fminf(lo, px[i] - g->ox / g_R * es[i]); hi = fmaxf(hi, px[i] - g->ox / g_R * es[i] + g->is[2] / g_R * es[i]); }
        float dx = W * 0.5f - (lo + hi) * 0.5f, dy = H * 0.72f - base;
        D3DLOCKED_RECT lr;
        if (SUCCEEDED(IDirect3DTexture8_LockRect(g_atlas, 0, &lr, NULL, D3DLOCK_READONLY))) {
            static const float glow[4] = { 0x96 / 255.0f, 0x26 / 255.0f, 0x26 / 255.0f, 0x23 / 255.0f };
            static const float fill[4] = { 0xc0 / 255.0f, 0x80 / 255.0f, 0x80 / 255.0f, 0x7f / 255.0f };
            for (int pass = 0; pass < 2; pass++)
                for (int layer = 0; layer < 2; layer++)
                    for (int i = 0; i < n; i++) {
                        const glyph_t *g = &g_gl[gd[i]]; const uint16_t *sl = layer ? g->fs : g->is;
                        float k = 1.0f / g_R;
                        prev_draw(img, W, H, lr.pBits, lr.Pitch, px[i] - g->ox * k * es[i] + dx, base - g->oy * k * ey[i] + dy,
                                  sl[2] * k * es[i], sl[3] * k * ey[i], sl, pass ? fill : glow, !pass);
                    }
            IDirect3DTexture8_UnlockRect(g_atlas, 0);
        }
    }
    memcpy(g_run, saved, sizeof(elem_t) * (nsaved < MAXRUN ? nsaved : MAXRUN)); g_nrun = nsaved;
    D3DLOCKED_RECT pr;
    if (SUCCEEDED(IDirect3DTexture8_LockRect(g_prev, 0, &pr, NULL, 0))) {
        for (int y = 0; y < H; y++) {
            uint32_t *row = (uint32_t *)((uint8_t *)pr.pBits + y * pr.Pitch);
            for (int x2 = 0; x2 < W; x2++) {
                const float *c = img + (y * W + x2) * 3; uint32_t r = c[0] >= 1 ? 255 : (uint32_t)(c[0] * 255), gg = c[1] >= 1 ? 255 : (uint32_t)(c[1] * 255), b = c[2] >= 1 ? 255 : (uint32_t)(c[2] * 255);
                row[x2] = 0xff000000u | r << 16 | gg << 8 | b;
            }
        }
        IDirect3DTexture8_UnlockRect(g_prev, 0);
    }
    free(img);
    return g_prev;
}
/* names and damage numbers: 1 their letters' own proportions, 0 the game's (a little narrow) */
EXPORT void hdui_shape(int on) { g_true_shape = on ? 1 : 0; }
/* the Job Mastery stars over names: shown (1, the game's) or not drawn (0) */
EXPORT void hdui_stars(int on) { g_stars = on ? 1 : 0; }
/* the names in the scene to hide: all (1), or those in list (one per line; 0 and an empty list: none) */
EXPORT void hdui_hidenames(int all, const char *list) {
    memset(g_hide, 0, sizeof g_hide); g_hide_n = 0; g_hide_all = all ? 1 : 0;
    for (const char *p = list; p && *p && g_hide_n < NHIDE / 2; ) {
        const char *e = strchr(p, '\n'); size_t len = e ? (size_t)(e - p) : strlen(p);
        if (len && len < 32) {
            char s[32]; memcpy(s, p, len); s[len] = 0;
            uint32_t i = name_hash(s) & (NHIDE - 1);
            while (g_hide[i][0] && strcmp(g_hide[i], s)) i = (i + 1) & (NHIDE - 1);
            if (!g_hide[i][0]) { memcpy(g_hide[i], s, len + 1); g_hide_n++; }
        }
        if (!e) break;
        p = e + 1;
    }
}
/* the HP/MP bars and the scroll bars: 0 a glass tube (as the game's bars), 1 clean (the fill the track's whole height) */
EXPORT void hdui_helpscroll(int revamped) { g_help_scroll = revamped ? 1 : 0; }
/* the button drawn for a menu hint's "+": its place on the pad (0 bottom, 1 right, 2 left, 3 top), -1 the keyboard's;
 * style 0 Xbox, 1 PlayStation, 2 Switch; keycap: the keyboard's as a Numpad + keycap, else the game's "+" */
EXPORT void hdui_prompt(int place, int style, int keycap) {
    g_prompt = place >= 0 && place < 4 ? place : -1; g_prompt_style = style >= 0 && style < 3 ? style : 0;
    g_prompt_key = keycap ? 1 : 0;
}
/* the character creator's Change View hint: on; the controller's button (1) or the keyboard's key (0) */
EXPORT void hdui_viewhint(int on, int pad) { g_view_on = on ? 1 : 0; g_view_pad = pad ? 1 : 0; }
/* the network window: shown (1), or hidden with the Help window widened into its place (0) */
EXPORT void hdui_netwindow(int on) {
    if ((on ? 1 : 0) != g_net_window) g_hline_q = now_ticks();   /* (the Help window's width changes: its line starts again) */
    g_net_window = on ? 1 : 0;
}
/* its title: any text (up to 31 characters: letters, digits, punctuation, spaces), or "" for the game's "Network" */
EXPORT void hdui_nettitle(const char *s) { snprintf(g_net_title, sizeof g_net_title, "%s", s ? s : ""); }

/* "Distance in the Target window" (the distance row, see g_trow_on): on or off */
EXPORT void hdui_targetrowon(int on) { g_trow_on = on != 0; }

/* "Replace with distance" in the network window (see g_net_dist): on or off */
EXPORT void hdui_netdist(int on) { g_net_dist = on != 0; }

/* 1 while xihdui shows xirange's distance (installed, on, with the Target window's row or the Network window's
 * Distance on): xirange then draws none of its own, whether or not a window that shows it is on screen; 0 else */
EXPORT int hdui_distance_on(void) { return g_dev && g_active && !g_soft && (g_trow_on || (g_net_dist && g_net_window)); }

/* frames since the distance was last drawn, in its row or the network window (0 or 1: drawn; more: not, so
 * xirange draws its own) */
EXPORT unsigned hdui_targetrow(void) { return g_tt_frame == ~0u ? ~0u : g_frame - g_tt_frame; }

/* retired (xirange 0.1's text in the title row, now the distance row): kept so an older xirange still loads; never
 * drawn, so it draws its own */
EXPORT unsigned hdui_targettext(const char *s, unsigned argb, float dx, float dy, float size) {
    (void)s; (void)argb; (void)dx; (void)dy; (void)size; return ~0u;
}
EXPORT void hdui_targetside(int side) { (void)side; }

/* names scaled by `size` around their baseline (1 = the game's size) */
EXPORT void hdui_size(float size) { if (size > 0.1f && size < 10) g_size[0] = size; }

/* record every call the game makes for the next `frames` frames, from the next Present (replay_cap.exe makes
 * them again through hdui) */
EXPORT int hdui_capture(const char *path, int frames) {
    if (g_cap_next) fclose(g_cap_next);
    snprintf(g_cap_dir, sizeof g_cap_dir, "%s", path);           /* textures go to <capture's folder>\tex */
    char *slash = strrchr(g_cap_dir, '\\');
    if (slash) *slash = 0; else g_cap_dir[0] = 0;
    for (char *s = strchr(g_cap_dir, '\\'); g_cap_dir[0]; s = strchr(s + 1, '\\')) {   /* its folders, made as needed */
        if (s) *s = 0;
        CreateDirectoryA(g_cap_dir, NULL);
        if (!s) break;
        *s = '\\';
    }
    if (g_cap_dir[0]) { char t[MAX_PATH]; snprintf(t, sizeof t, "%s\\tex", g_cap_dir); CreateDirectoryA(t, NULL); }
    g_cap_next = fopen(path, "w");
    g_ndumped = 0;
    if (g_cap_next && g_cap_dir[0] && !g_textf) {         /* its text, beside it */
        char t[MAX_PATH]; snprintf(t, sizeof t, "%s\\text.txt", g_cap_dir);
        if ((g_textf = fopen(t, "w")) != NULL) g_textf_cap = 1;
    }
    g_cap_frames = frames > 0 ? frames : 1;
    if (g_cap_next) fprintf(g_cap_next, "# hdui capture, back buffer %u wide\n", g_bb_w);
    return g_cap_next ? 0 : -1;
}

/* what the Help line does (new lines, completion, its position each time it moves) to a file, until called with NULL */
EXPORT int hdui_helplog(const char *path) {
    if (g_hlog) { fclose(g_hlog); g_hlog = NULL; }
    if (path && path[0]) g_hlog = fopen(path, "w");
    return path && path[0] && !g_hlog ? -1 : 0;
}

/* the game's help lines and the big font's advances (hdui_help.bin, tools\help_index.py): returns how many lines */
EXPORT int hdui_helptext(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    fseek(f, 0, SEEK_END); long size = ftell(f); fseek(f, 0, SEEK_SET);
    if (size < 108) { fclose(f); return -2; }
    char *b = malloc(size);
    if (!b || fread(b, 1, size, f) != (size_t)size || memcmp(b, "HDHL", 4)) { fclose(f); free(b); return -2; }
    fclose(f);
    uint32_t na, n; memcpy(&na, b + 4, 4);
    if (na != 96) { free(b); return -3; }
    memcpy(g_hadv, b + 8, 96); memcpy(&n, b + 104, 4);
    if (n > (uint32_t)(size - 108) / 2) n = (uint32_t)(size - 108) / 2;   /* (each line takes 2 bytes at least) */
    /* the line being learned or followed indexes the old lines: start over */
    g_nhs = 0; g_hpos = g_hstart = NAN; g_hfull = 0; g_hline_idx = -1;
    const char **lines = malloc(n * sizeof *lines); uint16_t *lens = malloc(n * sizeof *lens);
    if (!lines || !lens) { free(b); free(lines); free(lens); return -4; }
    long at = 108; uint32_t k = 0;
    for (; k < n && at + 2 <= size; k++) {
        uint16_t len; memcpy(&len, b + at, 2); at += 2;
        if (at + len > size) break;
        lines[k] = b + at; lens[k] = len; at += len;
    }
    free(g_hblob); free((void *)g_hline); free(g_hlinelen);
    g_hblob = b; g_hline = lines; g_hlinelen = lens; g_nhline = (int)k;
    return g_nhline;
}

/* the big font's letters' metrics (hdui_bigfont.bin, fonts\bigfont_hd.py), for its own spacing: returns the kerning
 * pairs read, or a negative error (then the game's spacing, whatever the setting) */
EXPORT int hdui_bigfont(const char *path) {
    free(g_bfo); free(g_bfa); free(g_bfl); free(g_bfk); g_bfo = g_bfa = g_bfl = NULL; g_bfk = NULL; g_nbfk = 0;
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    char magic[4]; uint32_t n, np;
    float *of = malloc(BIGCELLS * sizeof *of), *af = malloc(BIGCELLS * sizeof *af), *lf = calloc(BIGCELLS, sizeof *lf);
    int ok = of && af && lf && fread(magic, 1, 4, f) == 4 && (!memcmp(magic, "HDBF", 4) || !memcmp(magic, "HDB2", 4)) && fread(&n, 4, 1, f) == 1 && n == BIGCELLS;
    int v2 = ok && !memcmp(magic, "HDB2", 4);   /* (HDB2: each cell's lift too) */
    for (uint32_t i = 0; ok && i < n; i++) ok = fread(&of[i], 4, 1, f) == 1 && fread(&af[i], 4, 1, f) == 1 && (!v2 || fread(&lf[i], 4, 1, f) == 1);
    ok = ok && fread(&np, 4, 1, f) == 1 && np < 1u << 20;
    bkern_t *k = ok ? malloc((np ? np : 1) * sizeof *k) : NULL;
    for (uint32_t i = 0; ok && k && i < np; i++) ok = fread(&k[i].a, 2, 1, f) == 1 && fread(&k[i].b, 2, 1, f) == 1 && fread(&k[i].k, 4, 1, f) == 1;
    fclose(f);
    if (!ok || !k) { free(of); free(af); free(lf); free(k); return -2; }
    g_bfo = of; g_bfa = af; g_bfl = lf; g_bfk = k; g_nbfk = np;
    return (int)np;
}

/* the text hdui reads, run by run, to a file (see g_textf), until called again with NULL */
/* (research, for the game's own text layout) the game's fonts as they are in memory, to a file: FFXiMain keeps 18
 * font pointers in a table (2026-10-05: at 0x10662e50; its getter, found by its bytes, at 0x101c8c30); a font's first word points to its shapes, one per
 * character from 0x20 (140, two-byte specials in 95 and 96); a shape's box is four shorts at +0x20 (x0 x1 y0 y1)
 * and its parts a list at +0x4 (node: next, ..., part at +0x10, skip flag at +0x14). For each shape: its box, and
 * its first part's bytes from +0x40 to +0xd0. Read with ReadProcessMemory, so a wrong guess fails, not crashes.
 * Returns the shapes written, or -1. Changes nothing. */
static int rd(uintptr_t at, void *out, size_t n) { SIZE_T got = 0; return at && ReadProcessMemory(GetCurrentProcess(), (LPCVOID)at, out, n, &got) && got == n; }
EXPORT int hdui_fontdump(const char *path) {
    /* (the table through its getter: "mov eax, [esp+4]; test eax, eax; jl; cmp eax, 18; jge; mov eax, [eax*4+table];
     * ret; xor eax, eax; ret") */
    const uint8_t *get = ffx_find("8B 44 24 04 85 C0 7C 0D 83 F8 12 7D 08 8B 04 85 ?? ?? ?? ?? C3 33 C0 C3");
    FILE *f = get ? fopen(path, "w") : NULL;
    if (!f) return -1;
    uintptr_t base = (uintptr_t)ffx_image(), fonts = *(const uint32_t *)(get + 16);
    fprintf(f, "# FFXiMain at %p, fonts at %p\n", (void *)base, (void *)fonts);
    int n = 0;
    for (int fi = 0; fi < 18; fi++) {
        uint32_t font = 0, arr = 0;
        if (!rd(fonts + fi * 4, &font, 4) || !font || !rd(font, &arr, 4) || !arr) { fprintf(f, "font %d none\n", fi); continue; }
        fprintf(f, "font %d at %08lx shapes %08lx\n", fi, (unsigned long)font, (unsigned long)arr);
        for (int i = 0; i < 140; i++) {
            uint32_t s = 0; int16_t box[4]; uint32_t head = 0, cnt = 0;
            if (!rd(arr + i * 4, &s, 4) || !s || !rd(s + 0x20, box, 8)) continue;
            rd(s + 0x14, &cnt, 4); rd(s + 0x4, &head, 4);
            fprintf(f, "  c %02x shape %08lx box %d %d %d %d parts %lu", 0x20 + i, (unsigned long)s, box[0], box[1], box[2], box[3], (unsigned long)cnt);
            uint32_t node = head, part = 0; uint8_t skip = 0, pb[0x90]; char name[17] = { 0 };
            for (int pi = 0; pi < 4 && node; pi++) {           /* (the list's node: next at +0, the part at +0x10) */
                if (!rd(node + 0x10, &part, 4) || !rd(node + 0x14, &skip, 1) || !part || !rd(part + 0x40, pb, sizeof pb)) break;
                rd(part + 0x32, name, 16);
                for (int k = 0; k < 16; k++) if (name[k] && (name[k] < 32 || name[k] > 126)) name[k] = '.';
                const float *v = (const float *)(pb + 0x10);   /* (+0x50: four vertices of 7 floats; u, v at 5 and 6) */
                fprintf(f, " | part %08lx skip %d tex \"%s\" uv %.4f %.4f %.4f %.4f offs %d %d %d %d", (unsigned long)part, skip, name,
                        v[5], v[6], v[3 * 7 + 5], v[3 * 7 + 6], ((const int16_t *)(pb + 0x80))[0], ((const int16_t *)(pb + 0x80))[1],
                        ((const int16_t *)(pb + 0x80))[2], ((const int16_t *)(pb + 0x80))[3]);
                if (!rd(node, &node, 4)) break;
            }
            fputc('\n', f); n++;
        }
    }
    fclose(f);
    return n;
}
EXPORT int hdui_textlog(const char *path) {
    if (g_textf) { fclose(g_textf); g_textf = NULL; g_textf_cap = 0; }
    if (path && path[0]) g_textf = fopen(path, "w");
    return path && path[0] && !g_textf ? -1 : 0;
}

/* for replay_cap.exe: a draw it does not make again (from a vertex buffer, or untransformed) still ends a run */
EXPORT void hdui_debug_other(void) { if (g_dev) FLUSH(g_dev); }

/* log every draw that uses the sheet for the next `frames` frames */
EXPORT int hdui_log(const char *path, int frames) {
    if (g_log) fclose(g_log);
    snprintf(g_log_path, sizeof g_log_path, "%s", path);
    g_log = fopen(g_log_path, "w");
    g_log_frames = frames;
    return g_log ? 0 : -1;
}

/* out[11]: sheet found, swaps, draws with the HD sheet, textures checked, rejected, render target full, back buffer
 * width, frames, draws nudged, names laid out, glyphs laid out */
EXPORT void hdui_stats(double *out) {
    out[0] = g_font != NULL; out[1] = g_stats_swaps; out[2] = g_stats_draws; out[3] = g_stats_checked;
    out[4] = g_stats_rejected; out[5] = g_rt_full; out[6] = g_bb_w; out[7] = g_frame; out[8] = g_stats_nudged;
    out[9] = g_stats_runs; out[10] = g_stats_glyphs;
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD r, LPVOID p) { (void)h; (void)r; (void)p; return TRUE; }
