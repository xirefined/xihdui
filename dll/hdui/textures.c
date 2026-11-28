/* the game's textures recognised, and the HD ones in their place; the time hdui takes (a piece of hdui.c, included by it) */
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
    if (!lr.pBits) { IDirect3DTexture8_UnlockRect(t, 0); return 0; }   /* (locked, but no memory given: see tex_hash) */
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
#define TEXT_BANNER 112                    /* ... the title screen's expansion banners (the third sheet's extra picture: hdui's own two) */
#define BARS_BANNER 10
#define BANNER_BAR 69                      /* how far from the bottom the bottom line's bar starts, in the canvas's units (any size) */
#define TITLEBTN_END 1.584f                /* a button's end piece's width on a 4:3 screen, in its heights */
#define TITLEBTN_R 1.056f                  /* (and how much wider than tall an end's texels are there) */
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
#define MAXREPL 256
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
    /* (a lock that worked but gave no memory: seen in the game after a reload, xihdui read through null) */
    if (!lr.pBits || lr.Pitch < (INT)rb) { IDirect3DTexture8_UnlockRect(t, 0); return 0; }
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
