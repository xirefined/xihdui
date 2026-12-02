/* the Windows calls the addon makes, here for every loader: Ashita's Lua could make them itself (LuaJIT's ffi),
 * Windower's has no ffi (a piece of xh.c, included by it) */

/* this process: its id, and its program's file name (pol.exe for the retail game); for the remote files */
EXPORT int xh_pid(void) { return (int)GetCurrentProcessId(); }
EXPORT int xh_exe_name(char *out, int n) {
    if (!out || n <= 0) return 0;
    char p[MAX_PATH];
    DWORD k = GetModuleFileNameA(NULL, p, sizeof p);
    if (k == 0 || k >= sizeof p) { out[0] = 0; return 0; }
    const char *s = p + k;
    while (s > p && s[-1] != '\\' && s[-1] != '/') s--;
    snprintf(out, n, "%s", s);
    return (int)strlen(out);
}

/* a text value (REG_SZ) of HKEY_LOCAL_MACHINE\<sub>, as this 32-bit game sees it (the game's own settings, which its
 * config tool writes); 1 if read */
EXPORT int xh_reg_sz(const char *sub, const char *name, char *out, int n) {
    if (!sub || !name || !out || n <= 0) return 0;
    DWORD size = (DWORD)n, type = 0;
    out[0] = 0;
    if (RegGetValueA(HKEY_LOCAL_MACHINE, sub, name, RRF_RT_REG_SZ, &type, out, &size) != ERROR_SUCCESS) { out[0] = 0; return 0; }
    out[n - 1] = 0;
    return 1;
}

/* the game window's inside, in pixels: out[0] width, out[1] height (the window the device was made for); 1 if known */
EXPORT int xh_window_size(double *out) {
    if (!out) return 0;
    out[0] = out[1] = 0;
    if (!g_dev) return 0;
    D3DDEVICE_CREATION_PARAMETERS cp;
    RECT r;
    if (FAILED(IDirect3DDevice8_GetCreationParameters(g_dev, &cp)) || !cp.hFocusWindow || !GetClientRect(cp.hFocusWindow, &r)) return 0;
    out[0] = r.right - r.left; out[1] = r.bottom - r.top;
    return 1;
}

/* a program started in a console of its own, not waited for (the build: the game froze for good waiting on a
 * command that did not come back), and started from a thread of its own, one that holds nothing. On Ashita, called
 * from the addon's thread, the game froze for good, no process made (2026-11-30, twice; the dump): Ashita hooks
 * CreateProcessA, and its hook calls GetWindowTextA on the game's window, a message only the game's thread answers;
 * that thread was waiting in Ashita's drawing hook for a lock the addon's thread held while it ran the command. On a
 * thread of its own the call waits for nothing the game's thread waits for. xh_spawned says how it is. */
#define SPAWN_SLOW_MS 15000
static HANDLE g_spawned;                  /* the program, once started */
static volatile LONG g_spawn_state;       /* 0 none, 1 starting, 2 started, 3 could not be started, 4 let go of while starting */
static DWORD g_spawn_at;
static char *g_spawn_line, *g_spawn_dir;
static DWORD WINAPI spawn_thread(void *unused) {
    (void)unused;
    STARTUPINFOA si; PROCESS_INFORMATION pi;
    memset(&si, 0, sizeof si); si.cb = sizeof si;
    BOOL ok = CreateProcessA(NULL, g_spawn_line, NULL, NULL, FALSE, CREATE_NEW_CONSOLE, NULL, g_spawn_dir, &si, &pi);
    free(g_spawn_line); free(g_spawn_dir); g_spawn_line = g_spawn_dir = NULL;
    if (ok) { CloseHandle(pi.hThread); g_spawned = pi.hProcess; }
    /* (let go of while it was starting: the handle is not wanted, and another can be started) */
    if (InterlockedCompareExchange(&g_spawn_state, ok ? 2 : 3, 1) == 4) {
        if (ok) { CloseHandle(g_spawned); g_spawned = NULL; }
        InterlockedExchange(&g_spawn_state, 0);
    }
    return 0;
}
/* 1 if it is being started (xh_spawned then says whether it was) */
EXPORT int xh_spawn(const char *line, const char *dir) {
    if (!line || g_spawn_state != 0) return 0;
    g_spawn_line = _strdup(line); g_spawn_dir = dir ? _strdup(dir) : NULL;
    if (!g_spawn_line || (dir && !g_spawn_dir)) { free(g_spawn_line); free(g_spawn_dir); g_spawn_line = g_spawn_dir = NULL; return 0; }
    /* (pinned first, as an install pins it: the thread runs this DLL's code, and with no HD files built yet there is no
     * install, so an addon reload while Windows starts the build could unload the DLL under it) */
    HMODULE self;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN, (LPCSTR)xh_spawn, &self);
    g_spawn_at = GetTickCount();
    InterlockedExchange(&g_spawn_state, 1);
    HANDLE t = CreateThread(NULL, 0, spawn_thread, NULL, 0, NULL);
    if (!t) { free(g_spawn_line); free(g_spawn_dir); g_spawn_line = g_spawn_dir = NULL; InterlockedExchange(&g_spawn_state, 0); return 0; }
    CloseHandle(t);
    return 1;
}
/* -1: none started, 0: starting or running, 1: ended (and forgotten: another can be started), 2: Windows would not start
 * it (forgotten), 3: still being started after 15 s (Windows has not made it yet; asked again, it may still come) */
EXPORT int xh_spawned(void) {
    LONG s = g_spawn_state;
    if (s == 0 || s == 4) return -1;
    if (s == 1) return GetTickCount() - g_spawn_at > SPAWN_SLOW_MS ? 3 : 0;
    if (s == 3) { InterlockedExchange(&g_spawn_state, 0); return 2; }
    if (WaitForSingleObject(g_spawned, 0) != WAIT_OBJECT_0) return 0;
    CloseHandle(g_spawned); g_spawned = NULL; InterlockedExchange(&g_spawn_state, 0);
    return 1;
}
/* let go of it, ended or not (its window may stay open after it says it is done) */
EXPORT void xh_spawn_release(void) {
    if (InterlockedCompareExchange(&g_spawn_state, 4, 1) == 1) return;   /* (still starting: let go of when it is) */
    if (g_spawn_state == 2 && g_spawned) { CloseHandle(g_spawned); g_spawned = NULL; }
    if (g_spawn_state != 4) InterlockedExchange(&g_spawn_state, 0);
}
/* --- a call run on the game's render thread. Windower runs its addons' Lua on a thread of its own, and the game's
 * device is not made for two threads: xihdui's textures made and filled from Windower's thread left DXVK's list of
 * mapped textures broken, and the game crashed a few frames later (D3D9DeviceEx::UnmapTextures). Windower's module
 * (dll/windower/lua_module.c) hands every call here: it is run at the next Present, on the thread that draws, and the
 * caller waits for it. Before xihdui's own hooks are in (its install), a hook of Present of its own runs it. */
typedef struct { void (*run)(void *); void *ctx; volatile LONG state; } rjob_t;   /* state: 0 waiting, 1 running, 2 done, 3 taken back */
static rjob_t *volatile g_rjob;
static volatile DWORD g_render_tid, g_present_at;
static void run_job(void) {
    g_render_tid = GetCurrentThreadId(); g_present_at = GetTickCount();
    rjob_t *j = (rjob_t *)InterlockedExchangePointer((PVOID volatile *)&g_rjob, NULL);
    if (!j || InterlockedCompareExchange(&j->state, 1, 0) != 0) return;
    j->run(j->ctx);
    InterlockedExchange(&j->state, 2);
}
static void **g_boot_vtbl; static void *g_boot_orig;
static void boot_put(void *fn);
static HRESULT __stdcall boot_present(IDirect3DDevice8 *self, const RECT *a, const RECT *b, HWND w, const RGNDATA *r) {
    /* (out of the slot first, while it is still on top: what runs now (xihdui's install) then sees the chain as it is,
     * and puts its hook where it belongs, under ximap's (xi_chain_first); left on top, xihdui went above it) */
    if (g_boot_vtbl[V_PRESENT] == (void *)boot_present) boot_put(g_boot_orig);
    run_job();
    return ((Present_t)g_boot_orig)(self, a, b, w, r);
}
static void boot_put(void *fn) {
    DWORD old;
    VirtualProtect(&g_boot_vtbl[V_PRESENT], sizeof(void *), PAGE_EXECUTE_READWRITE, &old);
    g_boot_vtbl[V_PRESENT] = fn;
    VirtualProtect(&g_boot_vtbl[V_PRESENT], sizeof(void *), old, &old);
}
/* 1 if run (on the render thread), 0 if the game drew no frame in timeout_ms (then not run at all) */
EXPORT int xh_render_call(void *dev, void (*run)(void *), void *ctx, int timeout_ms) {
    if (GetCurrentThreadId() == g_render_tid) { run(ctx); return 1; }
    rjob_t j = { run, ctx, 0 };
    int boot = 0;
    /* (our hook of Present not running lately: one of its own, on top, for this call; left as a pass-through if
     * another was put over it meanwhile, as xihdui's install does) */
    if (dev && (!g_present_at || GetTickCount() - g_present_at > 250)) {
        void **vt = *(void ***)dev;
        if (vt[V_PRESENT] != (void *)boot_present) {
            if (!g_boot_vtbl || g_boot_vtbl != vt || vt[V_PRESENT] != (void *)boot_present) { g_boot_vtbl = vt; g_boot_orig = vt[V_PRESENT]; }
            boot_put((void *)boot_present); boot = 1;
        }
    }
    InterlockedExchangePointer((PVOID volatile *)&g_rjob, &j);
    DWORD t0 = GetTickCount();
    while (j.state != 2) {
        if (GetTickCount() - t0 > (DWORD)timeout_ms && InterlockedCompareExchange(&j.state, 3, 0) == 0) {
            InterlockedCompareExchangePointer((PVOID volatile *)&g_rjob, NULL, &j);
            if (boot && g_boot_vtbl[V_PRESENT] == (void *)boot_present) boot_put(g_boot_orig);
            return 0;
        }
        Sleep(1);
    }
    if (boot && g_boot_vtbl[V_PRESENT] == (void *)boot_present) boot_put(g_boot_orig);
    return 1;
}
