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
/* (the walks themselves: xi_chain.c, the suite's shared copy; xihdui's own names for them, used by canvas.c too) */
int xh_chain_has(void **vtbl, int slot, void *mine) { return xi_chain_has(vtbl, slot, mine); }
void xh_chain_place(void **vtbl, int slot, void *mine, void **my_next) { xi_chain_place(vtbl, slot, mine, my_next); }
/* out of a chain it is below another hook in (0 when it is on top: the caller unpatches that itself) */
int xh_splice_out(void **vtbl, int slot, void *mine, void *my_next) {
    return vtbl[slot] != mine && xi_chain_unhook(vtbl, slot, mine, my_next);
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
    xi_chain_write(g_vtbl, i, g_orig[i]);
    g_left[i] = g_orig[i]; g_orig[i] = NULL;
}
