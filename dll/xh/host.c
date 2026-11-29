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
 * command that did not come back); xh_spawned says how it is */
static HANDLE g_spawned;
EXPORT int xh_spawn(const char *line, const char *dir) {
    if (!line || g_spawned) return 0;
    STARTUPINFOA si; PROCESS_INFORMATION pi;
    memset(&si, 0, sizeof si); si.cb = sizeof si;
    char *buf = _strdup(line);
    if (!buf) return 0;
    BOOL ok = CreateProcessA(NULL, buf, NULL, NULL, FALSE, CREATE_NEW_CONSOLE, NULL, dir, &si, &pi);
    free(buf);
    if (!ok) return 0;
    CloseHandle(pi.hThread);
    g_spawned = pi.hProcess;
    return 1;
}
/* -1: none started, 0: still running, 1: ended (and forgotten: another can be started) */
EXPORT int xh_spawned(void) {
    if (!g_spawned) return -1;
    if (WaitForSingleObject(g_spawned, 0) != WAIT_OBJECT_0) return 0;
    CloseHandle(g_spawned); g_spawned = NULL;
    return 1;
}
/* let go of it, ended or not (its window may stay open after it says it is done) */
EXPORT void xh_spawn_release(void) { if (g_spawned) { CloseHandle(g_spawned); g_spawned = NULL; } }
