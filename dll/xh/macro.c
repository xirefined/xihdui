/* full macro names (a piece of xh.c, included by it) */
/* --- full macro names (the setting "Full macro names", off by default) --------------------------------------------
 * The game cuts a macro's name to what fits its button ("SoloPlay" shows as "SoloPl"). The whole names are in the
 * macro files, FINAL FANTASY XI\USER\<character>\mcr*.dat (each one set: a 24-byte header, then 20 macros of 380
 * bytes, the Ctrl ones then the Alt ones, each with its name, up to 8 characters, at 370), read here (and again
 * every few seconds: the game writes them as macros change). Which set and row the palette shows is found from what
 * it shows: at each frame's end, the set and row (Ctrl or Alt) whose names start with every name the buttons show.
 * The next frame, a button's name the game cut is drawn whole from that set, narrowed to fit its button. */
/* (each character has up to 200 sets, mcr.dat to mcr199.dat: room for about ten characters' on the PC; the files are
 * read on a thread of their own, never in a frame, and taken in at the next frame's end) */
#define MSETS 2048
typedef struct { char t[20][9]; } mset_t;
static mset_t g_msets[MSETS]; static int g_nmsets, g_nmsets_given;   /* (given: by xh_macro_file, kept first) */
static mset_t g_mread[MSETS]; static int g_nmread;   /* the reading thread's, taken in when it is done */
static volatile LONG g_mread_state;           /* 0 idle, 1 reading, 2 read (to take in) */
static char g_mread_dir[MAX_PATH];            /* the game's folder, for it */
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
/* one macro file's names into ms (0: not a macro file); b: a buffer of MFILE + 1 bytes */
#define MFILE (24 + 20 * 380)
static int macro_read(const char *path, mset_t *ms, uint8_t *b) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    size_t got = fread(b, 1, MFILE + 1, f);
    fclose(f);
    if (got != MFILE) return 0;
    for (int i = 0; i < 20; i++) {
        const uint8_t *t = b + 24 + i * 380 + 370;
        int k = 0;
        for (; k < 8 && t[k] >= 32 && t[k] < 127; k++) ms->t[i][k] = (char)t[k];
        ms->t[i][k] = 0;
    }
    return 1;
}
/* one macro file's names, as one more set (0: not a macro file) */
static int macro_load_file(const char *path) {
    static uint8_t b[MFILE + 1];
    if (g_nmsets >= MSETS || !macro_read(path, &g_msets[g_nmsets], b)) return 0;
    g_nmsets++;
    return 1;
}
/* every character's macro files (FINAL FANTASY XI\USER\*\mcr*.dat) into g_mread, then marked read */
static DWORD WINAPI macro_read_thread(void *unused) {
    (void)unused;
    static uint8_t b[MFILE + 1];
    char pat[MAX_PATH]; snprintf(pat, sizeof pat, "%sUSER\\*", g_mread_dir);
    WIN32_FIND_DATAA fd, ff;
    g_nmread = 0;
    HANDLE h = FindFirstFileA(pat, &fd);
    if (h != INVALID_HANDLE_VALUE) {
        do {
            if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || fd.cFileName[0] == '.') continue;
            char fp[MAX_PATH]; snprintf(fp, sizeof fp, "%sUSER\\%s\\mcr*.dat", g_mread_dir, fd.cFileName);
            HANDLE g = FindFirstFileA(fp, &ff);
            if (g == INVALID_HANDLE_VALUE) continue;
            do {
                if (ff.nFileSizeLow != MFILE || g_nmread >= MSETS) continue;
                char path[MAX_PATH]; snprintf(path, sizeof path, "%sUSER\\%s\\%s", g_mread_dir, fd.cFileName, ff.cFileName);
                if (macro_read(path, &g_mread[g_nmread], b)) g_nmread++;
            } while (FindNextFileA(g, &ff));
            FindClose(g);
        } while (FindNextFileA(h, &fd));
        FindClose(h);
    }
    InterlockedExchange(&g_mread_state, 2);
    return 0;
}
/* the files' signature now (their sizes and times: a listing, nothing read); a change starts the reading thread */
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
    do {
        if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || fd.cFileName[0] == '.') continue;
        char fp[MAX_PATH]; snprintf(fp, sizeof fp, "%sUSER\\%s\\mcr*.dat", dir, fd.cFileName);
        HANDLE g = FindFirstFileA(fp, &ff);
        if (g == INVALID_HANDLE_VALUE) continue;
        do sig = sig * 1099511628211ull + ff.ftLastWriteTime.dwLowDateTime + ((unsigned long long)ff.nFileSizeLow << 32); while (FindNextFileA(g, &ff));
        FindClose(g);
    } while (FindNextFileA(h, &fd));
    FindClose(h);
    if ((!force && sig == g_msig) || g_mread_state != 0) return;   /* (unchanged, or being read: looked at again later) */
    g_msig = sig;
    snprintf(g_mread_dir, sizeof g_mread_dir, "%s", dir);
    /* (the thread runs this DLL's code: pinned, as an install pins it) */
    HMODULE self;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN, (LPCSTR)macro_scan, &self);
    InterlockedExchange(&g_mread_state, 1);
    HANDLE t = CreateThread(NULL, 0, macro_read_thread, NULL, 0, NULL);
    if (t) CloseHandle(t);
    else { InterlockedExchange(&g_mread_state, 0); g_msig = 0; }
}
/* what the reading thread read, taken in (at a frame's end) */
static void macro_take(void) {
    if (g_mread_state != 2) return;
    int n = g_nmread < MSETS - g_nmsets_given ? g_nmread : MSETS - g_nmsets_given;
    memcpy(&g_msets[g_nmsets_given], g_mread, (size_t)n * sizeof g_mread[0]);
    g_nmsets = g_nmsets_given + n; g_mm_set = -1;
    InterlockedExchange(&g_mread_state, 0);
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
    macro_take();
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
EXPORT int xh_macro_file(const char *path) { int r = macro_load_file(path); g_nmsets_given = g_nmsets; return r; }
/* (tests) the sets read, and whether the reading thread is at work */
EXPORT int xh_macro_sets(int *reading) { if (reading) *reading = g_mread_state != 0; return g_nmsets; }
EXPORT void xh_macronames(int on) {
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
