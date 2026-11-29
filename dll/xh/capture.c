/* captures: every call the game makes written down, for replay_cap.exe (a piece of xh.c, included by it) */
/* --- capture: every call the game makes, in order, for replay_cap.exe to make again --------------------------------
 * One line per call (xihdui's own are left out):
 *   T stage texture w h format sheet   R state value        S stage type value     V fvf     P shader
 *   X type m00..m33                     W x y w h minz maxz  C count flags colour z stencil
 *   G w h z (render target)             B (state block)      D (a draw from a vertex buffer)
 *   U prim count stride fvf n, then the n*stride/4 dwords of the vertices (hex)     E (EndScene)   F (Present)
 *   # comments: what ended each run of glyphs */
static FILE *g_cap, *g_cap_next;             /* recording; opened, waiting for the frame to start */
static int g_cap_frames, g_own;              /* g_own: xihdui's own calls are being made (not recorded) */
/* text.txt beside a capture (or xh_textlog's file): one line per run of text, what it says (UTF-8; ? for a glyph
 * xihdui did not recognise), where (the first glyph's top left and the baseline, on the target it is drawn to) and in
 * which glyph set; and every quad of a font sheet xihdui did not recognise outside a run, drawn as the game's */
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
    if (!lr.pBits) { IDirect3DTexture8_UnlockRect(tx, 0); return -1; }   /* (locked, but no memory given: see tex_hash) */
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
