/* xihdui - the crash recorder.
 *
 * What xihdui did just before a crash, for finding one that leaves nothing else behind (a texture used after it was
 * freed, inside DXVK's d3d8.dll): a ring of the last CR_N events (textures bound, by the game and by xihdui; textures
 * xihdui released and their count after; state blocks begun, ended, captured, created and applied; render targets,
 * presents and resets), each a few stores. When the game raises an access violation in d3d8.dll, d3d9.dll or an
 * xihdui DLL, a vectored handler writes <dir>\crashes\<time>.dmp (a minidump: the threads, their stacks and the
 * memory they point at) and <time>.txt (where it happened, the registers, xihdui's own textures and the ring, oldest
 * first), and lets the exception go on as it would have (the game crashes as before). Nothing is written otherwise.
 * The handler sees an exception before anything that might handle it: when the game is still drawing a few frames
 * later, it was handled, the report says so, and the next one may be written (at most CR_MAX a session). dbghelp is
 * loaded when the recorder is installed, and the report written with no C library file (a crash may have left the
 * heap broken).
 */
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdarg.h>
#include "crashrec.h"

typedef struct { uint32_t frame, kind, b, c; const void *a; } cr_event_t;
#define CR_N 1024
static cr_event_t g_cr[CR_N];
static volatile uint32_t g_crn;              /* events noted (wraps: g_cr_wrapped then says the ring is full) */
static volatile int g_cr_wrapped;
static char g_cr_dir[MAX_PATH];
static void *g_cr_handler;
static volatile LONG g_cr_written;           /* a report written, and the game not seen drawing since */
static uint32_t g_cr_frame;
static uint32_t g_cr_at;                     /* the frame it was written in */
static int g_cr_count;                       /* reports written this session */
#define CR_MAX 5
static char g_cr_last[MAX_PATH];             /* its .txt */
static void cr_went_on(void);
static cr_state_fn g_cr_state;               /* xihdui's own textures, for the report */

void cr_note(int kind, const void *a, uint32_t b, uint32_t c) {
    if (kind == CR_PRESENT && ++g_cr_frame > g_cr_at + 2 && g_cr_written) cr_went_on();
    /* (a plain increment: the device's calls all come from the game's one render thread, and a locked one cost a tenth
     * of xihdui's time in a frame; at worst an event is overwritten) */
    uint32_t i = ++g_crn;
    if (i == 0) g_cr_wrapped = 1;
    cr_event_t *e = &g_cr[i % CR_N];
    e->frame = g_cr_frame; e->kind = kind; e->a = a; e->b = b; e->c = c;
}

static const char *cr_kind(uint32_t k) {
    static const char *n[] = { "?", "game SetTexture", "xihdui binds", "xihdui releases", "BeginStateBlock", "EndStateBlock",
                               "CaptureStateBlock", "CreateStateBlock", "ApplyStateBlock", "SetRenderTarget", "Present", "Reset",
                               "DeleteStateBlock", "xihdui holds" };
    return k < sizeof n / sizeof n[0] ? n[k] : "?";
}

/* the module an address is in, and its offset there */
static void cr_where(const void *p, char *mod, size_t n, uintptr_t *off) {
    HMODULE m = NULL; *off = (uintptr_t)p; snprintf(mod, n, "?");
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)p, &m) && m) {
        char path[MAX_PATH] = "";
        GetModuleFileNameA(m, path, sizeof path);
        const char *b = strrchr(path, '\\');
        snprintf(mod, n, "%s", b ? b + 1 : path);
        *off = (uintptr_t)p - (uintptr_t)m;
    }
}

typedef BOOL(WINAPI *MiniDumpWriteDump_t)(HANDLE, DWORD, HANDLE, int, const void *, const void *, const void *);
typedef struct { DWORD ThreadId; EXCEPTION_POINTERS *ExceptionPointers; BOOL ClientPointers; } cr_mei_t;   /* MINIDUMP_EXCEPTION_INFORMATION */
static MiniDumpWriteDump_t g_cr_mdw;         /* (dbghelp's, found at install: not loaded inside the handler) */

/* the report's text, gathered in a buffer on the stack and written straight to the file (no FILE, no heap) */
typedef struct { HANDLE f; size_t n; char b[4096]; } cr_out_t;
static void cr_flush(cr_out_t *o) { DWORD w; if (o->n && o->f != INVALID_HANDLE_VALUE) WriteFile(o->f, o->b, (DWORD)o->n, &w, NULL); o->n = 0; }
static void cr_printf(cr_out_t *o, const char *fmt, ...) {
    char l[2400]; va_list ap; va_start(ap, fmt);
    int k = vsnprintf(l, sizeof l, fmt, ap); va_end(ap);
    if (k < 0) return;
    if ((size_t)k >= sizeof l) k = sizeof l - 1;
    if (o->n + k > sizeof o->b) cr_flush(o);
    memcpy(o->b + o->n, l, k); o->n += k;
}
/* the game drew frames after the last report: what it reported was handled, no crash. Said in it; the next may come */
static void cr_went_on(void) {
    HANDLE f = CreateFileA(g_cr_last, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f != INVALID_HANDLE_VALUE) {
        static const char l[] = "\nThe game went on drawing after this: the exception was handled where it was raised, and was no crash.\n";
        DWORD w; WriteFile(f, l, sizeof l - 1, &w, NULL); CloseHandle(f);
    }
    InterlockedExchange(&g_cr_written, 0);
}

/* write the dump and the report for this exception (ep: NULL for a test, with the context captured here) */
int cr_write(EXCEPTION_POINTERS *ep, const char *why) {
    if (!g_cr_dir[0]) return -1;
    char base[MAX_PATH], path[MAX_PATH];
    SYSTEMTIME st; GetLocalTime(&st);
    snprintf(base, sizeof base, "%s\\crashes", g_cr_dir);
    CreateDirectoryA(base, NULL);
    snprintf(base + strlen(base), sizeof base - strlen(base), "\\%04u%02u%02u_%02u%02u%02u", st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond);
    int ok = 0;
    DWORD dump_err = 0;
    /* the minidump: with the memory the stacks point at; if that cannot be written, a plain one (the threads and their
     * stacks) */
    MiniDumpWriteDump_t mdw = g_cr_mdw;
    if (mdw) {
        static const int types[2] = { 0x0040, 0x0000 };   /* MiniDumpWithIndirectlyReferencedMemory, MiniDumpNormal */
        snprintf(path, sizeof path, "%s.dmp", base);
        for (int k = 0; k < 2 && !(ok & 1); k++) {
            HANDLE f = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
            if (f == INVALID_HANDLE_VALUE) { dump_err = GetLastError(); break; }
            cr_mei_t mei = { GetCurrentThreadId(), ep, FALSE };
            if (mdw(GetCurrentProcess(), GetCurrentProcessId(), f, types[k], ep ? &mei : NULL, NULL, NULL)) ok |= 1;
            else dump_err = GetLastError();
            CloseHandle(f);
        }
    }
    snprintf(path, sizeof path, "%s.txt", base);
    cr_out_t out = { .n = 0 }, *t = &out;
    t->f = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (t->f != INVALID_HANDLE_VALUE) {
        snprintf(g_cr_last, sizeof g_cr_last, "%s", path);
        cr_printf(t, "xihdui crash report, %04u-%02u-%02u %02u:%02u:%02u, %s\n", st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond, why);
        if (!(ok & 1)) cr_printf(t, "(no minidump: %s, error %lu)\n", mdw ? "MiniDumpWriteDump failed" : "no dbghelp.dll", (unsigned long)dump_err);
        if (ep) {
            const EXCEPTION_RECORD *er = ep->ExceptionRecord; const CONTEXT *c = ep->ContextRecord;
            char mod[MAX_PATH]; uintptr_t off;
            cr_where(er->ExceptionAddress, mod, sizeof mod, &off);
            cr_printf(t, "exception %08lx at %p (%s+0x%lx)", (unsigned long)er->ExceptionCode, er->ExceptionAddress, mod, (unsigned long)off);
            if (er->ExceptionCode == EXCEPTION_ACCESS_VIOLATION && er->NumberParameters >= 2)
                cr_printf(t, ", %s %p", er->ExceptionInformation[0] == 0 ? "reading" : er->ExceptionInformation[0] == 1 ? "writing" : "executing", (void *)er->ExceptionInformation[1]);
            if (!strcmp(mod, "?")) cr_printf(t, " (in no module: a call through a pointer never filled in or cleared, or code made at run time)");
            cr_printf(t, "\neax %08lx ebx %08lx ecx %08lx edx %08lx esi %08lx edi %08lx ebp %08lx esp %08lx\n",
                    (unsigned long)c->Eax, (unsigned long)c->Ebx, (unsigned long)c->Ecx, (unsigned long)c->Edx, (unsigned long)c->Esi,
                    (unsigned long)c->Edi, (unsigned long)c->Ebp, (unsigned long)c->Esp);
            /* the return addresses on the stack (a rough call stack: anything that points into a module) */
            cr_printf(t, "stack:");
            const DWORD *sp = (const DWORD *)(uintptr_t)c->Esp; int shown = 0;
            MEMORY_BASIC_INFORMATION mi;
            if (VirtualQuery(sp, &mi, sizeof mi)) {
                const DWORD *end = (const DWORD *)((BYTE *)mi.BaseAddress + mi.RegionSize);
                for (int i = 0; i < 4096 && sp + i < end && shown < 24; i++) {
                    char m2[64]; uintptr_t o2; HMODULE hm = NULL;
                    if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)(uintptr_t)sp[i], &hm) || !hm) continue;
                    cr_where((const void *)(uintptr_t)sp[i], m2, sizeof m2, &o2);
                    cr_printf(t, " %s+0x%lx", m2, (unsigned long)o2); shown++;
                }
            }
            cr_printf(t, "\n");
        }
        if (g_cr_state) { char s[2048] = ""; g_cr_state(s, sizeof s); cr_printf(t, "xihdui: %s\n", s); }
        /* (counted unsigned: a long session passes 2^31 events, and the count wraps, which must not empty the list) */
        uint32_t n = g_crn, have = g_cr_wrapped || n >= CR_N ? CR_N : n;
        cr_printf(t, "the last %u events, oldest first (frame, what, texture or token, stage or count):\n", (unsigned)have);
        for (uint32_t k = 0; k < have; k++) {
            const cr_event_t *e = &g_cr[(n - have + 1 + k) % CR_N];
            cr_printf(t, "  f%-6u %-18s %p  %lu %lu\n", e->frame, cr_kind(e->kind), e->a, (unsigned long)e->b, (unsigned long)e->c);
        }
        cr_flush(t); CloseHandle(t->f); ok |= 2;
    }
    return ok;
}

/* the handler: an access violation in d3d8.dll, d3d9.dll or an xihdui DLL, the first one only; it is not handled */
static LONG CALLBACK cr_handler(EXCEPTION_POINTERS *ep) {
    if (ep->ExceptionRecord->ExceptionCode != EXCEPTION_ACCESS_VIOLATION) return EXCEPTION_CONTINUE_SEARCH;
    char mod[MAX_PATH]; uintptr_t off;
    cr_where(ep->ExceptionRecord->ExceptionAddress, mod, sizeof mod, &off);
    /* (also a jump to where no module is, 0 most often: a call through a pointer that was never filled in or was
     * cleared; the stack says whose) */
    if (_stricmp(mod, "d3d8.dll") && _stricmp(mod, "d3d9.dll") && _strnicmp(mod, "xihdui", 6) && strcmp(mod, "?"))
        return EXCEPTION_CONTINUE_SEARCH;         /* (xihdui-<v>.dll) */
    if (g_cr_count >= CR_MAX || InterlockedExchange(&g_cr_written, 1)) return EXCEPTION_CONTINUE_SEARCH;
    g_cr_count++; g_cr_at = g_cr_frame;
    cr_write(ep, "access violation (seen first: if the game went on, it was handled)");
    return EXCEPTION_CONTINUE_SEARCH;
}

void cr_install(const char *dir, cr_state_fn state) {
    snprintf(g_cr_dir, sizeof g_cr_dir, "%s", dir ? dir : "");
    g_cr_state = state;
    if (!g_cr_mdw) {
        HMODULE dh = LoadLibraryA("dbghelp.dll");
        g_cr_mdw = dh ? (MiniDumpWriteDump_t)(void *)GetProcAddress(dh, "MiniDumpWriteDump") : NULL;
    }
    if (!g_cr_handler && g_cr_dir[0]) g_cr_handler = AddVectoredExceptionHandler(1, cr_handler);
}
void cr_uninstall(void) {
    if (g_cr_handler) { RemoveVectoredExceptionHandler(g_cr_handler); g_cr_handler = NULL; }
}
