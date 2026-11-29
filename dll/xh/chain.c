/* the hook chain: first, last, spliced out (a piece of xh.c, included by it) */
/* --- leaving a chain cleanly ----------------------------------------------------------------------------------
 * When another hook was put into a slot after ours (ximap's, say), the vtable points at it and it calls ours:
 * unpatching would cut it out, so xihdui used to stay in its chain as a pass-through until the game restarted (each
 * reload left one more: a hop on every call). Our own addons (xihdui, ximap, xiperf) share a small protocol
 * instead, two exports each DLL answers for its own hook functions:
 *   int xi_chain_next(void *hook, void **next)    1 and the function that hook calls next, or 0 (not one of ours)
 *   int xi_chain_relink(void *hook, void *next)   1 once that hook calls next instead, or 0
 * Leaving a slot it is not on top of, xihdui walks the chain from the vtable down, asking each hook's DLL what it calls
 * next; the one that calls xihdui's hook is told to call what xihdui calls instead, and xihdui is out of the chain. A hook
 * of a DLL without the protocol ends the walk: xihdui then stays as a pass-through, as before.
 * Going in is as polite. ximap reads the game's own draws (the letters under the compass), which xihdui keeps and draws its
 * own way: it has to see them first, whichever loads last. A DLL may say so of a hook of its own:
 *   int xi_chain_first(void *hook)                1 while that hook should be called before others
 * and xihdui goes in under the hooks on top that do, telling the lowest of them to call it. (ximap used to write itself
 * into the vtable again above a xihdui loaded after it, a limited number of times.) */
typedef int (*chain_next_t)(void *, void **);
typedef int (*chain_relink_t)(void *, void *);
typedef int (*chain_first_t)(void *);
/* 1 while mine is somewhere in slot's chain: on top, or under hooks that say what they call (a reloaded copy is the
 * same DLL, pinned, so a hook it left as a pass-through below another is its own hook function) */
int xh_chain_has(void **vtbl, int slot, void *mine) {
    void *cur = vtbl[slot];
    for (int step = 0; step < 32 && cur; step++) {
        if (cur == mine) return 1;
        HMODULE m = NULL;
        if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)cur, &m) || !m) return 0;
        chain_next_t nf = (chain_next_t)(void *)GetProcAddress(m, "xi_chain_next");
        void *nx = NULL;
        if (!nf || !nf(cur, &nx) || !nx) return 0;
        cur = nx;
    }
    return 0;
}
/* mine into slot: at the top of the vtable, or under those that are to be first; *my_next: what it calls (set before
 * anything calls mine). Not where mine is in the chain already: nothing is changed, *my_next left as it is (placed
 * again under a hook that is to be first, mine was told to call itself, and the game hung) */
void xh_chain_place(void **vtbl, int slot, void *mine, void **my_next) {
    if (xh_chain_has(vtbl, slot, mine)) return;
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
int xh_splice_out(void **vtbl, int slot, void *mine, void *my_next) {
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
    g_left[i] = g_orig[i]; g_orig[i] = NULL;
}
