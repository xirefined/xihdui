/* The menus' size (the UI scale) changed while the game runs.
 *
 * The game takes its menu resolution once, as it starts (settings 0037 and 0038): it makes the menu canvas that size (a
 * render texture and a depth surface, in its graphics manager) and sets its menus' layout rectangle (left, top, right,
 * bottom, in its menu manager), which the windows, the mouse and the text clipping read every time they need it. So at a
 * frame's end, with nothing of the canvas bound, a new canvas is made with the game's own two functions, put in place of
 * the old one, and the rectangle and the app's menu size set. A window opened after that is laid out for the new size by
 * itself; those open already are put back where they were against the edges they are anchored to (their resource says
 * which), with the game's own move; the Help line's window keeps filling its row, and the chat log is laid out by its own
 * function, for its new width.
 *
 * All of it is found by its code's bytes (hdui_code_find in hdui.c): not all found, or any of it there twice, and nothing
 * is done. The old canvas is let go half a second later: whatever still holds it as this frame's is done with it. */
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <math.h>

#define EXPORT __declspec(dllexport)
uint8_t *hdui_code_find(const char *pat);          /* hdui.c */

typedef void *(__thiscall *make_rt_t)(void *gfx, uint32_t w, uint32_t h, void **surf, uint32_t levels, uint32_t z);
typedef void *(__thiscall *make_ds_t)(void *gfx, uint32_t w, uint32_t h);
typedef void(__thiscall *move_t)(void *win, int x, int y, int w, int h, int a, int b, int c);
typedef void(__thiscall *relay_t)(void *log);
typedef ULONG(__stdcall *release_t)(void *self);

static struct {
    int looked;                                     /* 0 not yet, 1 all found, -1 not */
    uint16_t *rect;                                 /* left, top, right, bottom */
    uint8_t **gfx, **app;                           /* pointers to the graphics manager and the app object */
    make_rt_t rt; make_ds_t ds; move_t move; relay_t relay;
} C;
enum { GFX_TEX = 0x1E0, GFX_SURF = 0x1E4, GFX_DEPTH = 0x1E8, APP_W = 0x14, APP_H = 0x16 };

static int found_count;
static void *site(const char *pat, int at) {       /* where the pattern is, or the address at +at of it */
    uint8_t *p = hdui_code_find(pat);
    if (!p) return NULL;
    found_count++;
    return at < 0 ? (void *)p : *(void **)(p + at);
}
#define SITES 7
static int look(void) {
    if (C.looked) return C.looked > 0;
    found_count = 0;
    C.rect = site("66 89 1D ?? ?? ?? ?? 66 89 1D ?? ?? ?? ?? 66 A3 ?? ?? ?? ?? 66 89 35 ?? ?? ?? ??", 3);   /* (the menus' set-up: 0, 0, w, h stored) */
    C.gfx = site("A1 ?? ?? ?? ?? 8B B8 E0 01 00 00 8B A8 E8 01 00 00", 1);                                  /* (the canvas taken to be bound) */
    C.app = site("A1 ?? ?? ?? ?? 66 8B 40 14 C3", 1);                                                        /* (the menu width's getter) */
    C.rt = site("8B 44 24 0C 83 EC 20 85 C0 53 55 56 57 8B D9 74", -1);
    C.ds = site("83 EC 24 8D 54 24 04 56 8B F1 52 8B 86 94 00 00 00 50 8B 08 FF 51 20", -1);
    C.move = site("83 EC 08 56 8B F1 8D 4E 14 E8 ?? ?? ?? ?? 85 C0 89 44 24 08 C7 44 24 04 00 00 00 00 0F 84", -1);
    C.relay = site("A1 ?? ?? ?? ?? 56 57 8B 3D ?? ?? ?? ?? 8B F1 2B C7 05 60 FF FF FF 66 8B 4E 52", -1);
    C.looked = found_count == SITES ? 1 : -1;
    return C.looked > 0;
}
static int readable(const void *p, size_t n) { return p && !IsBadReadPtr(p, n); }
static uint8_t *gfx(void) { return readable(C.gfx, 4) ? *C.gfx : NULL; }
static uint8_t *app(void) { return readable(C.app, 4) ? *C.app : NULL; }
/* the game is up and draws its menus in a canvas of the rectangle's size */
static int ready(void) {
    if (!look()) return 0;
    uint8_t *g = gfx(), *a = app();
    if (!readable(g, 0x1EC) || !readable(a, 0x1C) || !readable(C.rect, 8)) return 0;
    if (!*(void **)(g + GFX_TEX) || !*(void **)(g + GFX_DEPTH)) return 0;
    return C.rect[2] && C.rect[2] == *(uint16_t *)(a + APP_W) && C.rect[3] == *(uint16_t *)(a + APP_H) && !C.rect[0] && !C.rect[1];
}

static void let_go(void *p) { if (p) (*(release_t **)p)[2](p); }
#define NOLD 64
static struct { int frames; void *p[3]; } old[NOLD];
static void old_tick(int all) {
    for (int i = 0; i < NOLD; i++) {
        if (!old[i].frames || (!all && --old[i].frames)) continue;
        for (int k = 0; k < 3; k++) let_go(old[i].p[k]);
        memset(&old[i], 0, sizeof old[i]);
    }
}

/* The chat log's widest, as a share of the room past 512 (its setting): kept, so that many changes do not round it away;
 * read again when the game has set another. There are two logs (the manager's +0x104 and +0x108, +0x88 and +0x8C from
 * the rectangle), the second without a window when it is not used. */
static struct { uint8_t *log; float share; int16_t set; } L[2];
static void logs(int ow, int w) {
    for (int i = 0; i < 2; i++) {
        uint8_t *log = *(uint8_t **)((uint8_t *)C.rect + 0x88 + 4 * i);
        if (!readable(log, 0x60)) continue;
        int16_t *widest = (int16_t *)(log + 0x52);
        if (L[i].log != log || L[i].set != *widest) {
            if (ow <= 512) continue;
            L[i].log = log; L[i].share = (float)(*widest - 352) / (ow - 512);
        }
        *widest = L[i].set = (int16_t)lroundf(352 + (w > 512 ? w - 512 : 0) * L[i].share);
        C.relay(log);
    }
}
static void windows(int ow, int oh, int w, int h) {
    uint8_t *mgr = (uint8_t *)C.rect - 0x7C;
    uint8_t *log0 = *(uint8_t **)((uint8_t *)C.rect + 0x88), *log1 = *(uint8_t **)((uint8_t *)C.rect + 0x8C);
    uint8_t *lw = readable(log0, 0x0C) ? *(uint8_t **)(log0 + 8) : NULL, *lw2 = readable(log1, 0x0C) ? *(uint8_t **)(log1 + 8) : NULL;
    int n = 0;
    for (uint8_t *node = *(uint8_t **)mgr; readable(node, 0x18) && n < 512; node = *(uint8_t **)node, n++) {
        uint8_t *win = node[0x14] ? NULL : *(uint8_t **)(node + 0x10);
        if (!readable(win, 0xA0)) continue;
        uint8_t *def = *(uint8_t **)(win + 4);
        uint8_t *info = readable(def, 0x58) ? *(uint8_t **)(def + 8) : NULL;
        uint8_t *head = readable(info, 4) ? *(uint8_t **)info : NULL;
        if (!readable(head, 0x18)) continue;
        const int16_t *r = (const int16_t *)(win + 0x3A);     /* (left, top, right, bottom) */
        int anchor = head[0x13];                              /* (1 right, 2 bottom, 3 both, 0 the top left) */
        int dx = anchor == 1 || anchor == 3 ? w - ow : 0, dy = anchor == 2 || anchor == 3 ? h - oh : 0;
        int dw = !memcmp(def + 0x46, "menu    helpwind", 16) ? w - ow : 0;   /* (as wide as the room there is) */
        if (win == lw && !lw2) dy = h - 16 - r[3];            /* (the log slides as its lines come and go: from the bottom edge) */
        if (dx || dy || dw) C.move(win, r[0] + dx, r[1] + dy, r[2] - r[0] + dw, r[3] - r[1], 1, 0, 0);
    }
}

static int want_w, want_h, start_w, start_h, changes; static DWORD last;
static void change(int w, int h) {
    uint8_t *g = gfx(), *a = app();
    int ow = C.rect[2], oh = C.rect[3], slot = -1;
    for (int i = 0; i < NOLD && slot < 0; i++) if (!old[i].frames) slot = i;
    if (slot < 0 || (w == ow && h == oh)) return;
    void *surf = NULL, *tex = C.rt(g, w, h, &surf, 1, 0), *depth = tex ? C.ds(g, w, h) : NULL;
    if (!tex || !depth) { let_go(tex); let_go(surf); let_go(depth); return; }
    if (!start_w) { start_w = ow; start_h = oh; }
    old[slot].frames = 30;
    for (int k = 0; k < 3; k++) old[slot].p[k] = *(void **)(g + GFX_TEX + 4 * k);
    *(void **)(g + GFX_TEX) = tex; *(void **)(g + GFX_SURF) = surf; *(void **)(g + GFX_DEPTH) = depth;
    *(uint16_t *)(a + APP_W) = (uint16_t)w; *(uint16_t *)(a + APP_H) = (uint16_t)h;
    C.rect[2] = (uint16_t)w; C.rect[3] = (uint16_t)h;
    logs(ow, w); windows(ow, oh, w, h);
    changes++;
}
/* at a frame's end (canvas.c's Present): a change asked for, 60 ms after the last at the soonest (a slider dragged) */
void uiscale_frame(void) {
    old_tick(0);
    if (!want_w || GetTickCount() - last < 60) return;
    int kept = 0;                                   /* (no more than three old canvases kept at once: each is large, dragged at a low scale) */
    for (int i = 0; i < NOLD; i++) kept += old[i].frames > 0;
    if (kept >= 3) return;
    if (ready()) { change(want_w, want_h); last = GetTickCount(); }
    want_w = 0;
}
void uiscale_flush(void) { old_tick(1); want_w = 0; }

/* the menus' size from the next frame on; 1 when it will be, 0 when the game's code was not found or its menus are not up */
EXPORT int hdui_uiscale(int w, int h) {
    if (w < 512 || h < 360 || w > 4096 || h > 4096 || !ready()) return 0;
    want_w = w; want_h = h;
    return 1;
}
/* out: whether it can be changed now, the menus' size, the size the game started with (0 until changed), changes made */
EXPORT void hdui_uiscale_info(double *o) {
    int ok = ready();
    o[0] = ok; o[1] = ok ? C.rect[2] : 0; o[2] = ok ? C.rect[3] : 0; o[3] = start_w; o[4] = start_h; o[5] = changes; o[6] = C.looked;
}
/* (tests) the code looked for again, in the image hdui_code_image gave: how many of its SITES are found, each once */
EXPORT int hdui_uiscale_sites(void) { memset(&C, 0, sizeof C); look(); int n = found_count; memset(&C, 0, sizeof C); return n; }
