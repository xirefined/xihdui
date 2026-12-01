/* the textures bound, the state blocks, the state around a draw, the frame log (a piece of xh.c, included by it) */
/* What the game bound on stage 0 is held (AddRef) while it is: the device would hold it, but where xihdui binds
 * something in its place nothing else does, and the game may release its own reference meanwhile (stage 0 is bound
 * again, the GetTexture hook hands it back, and uninstall rebinds it). */
static void set_tex0(IDirect3DBaseTexture8 *t) {
    if (t) hold(t);
    if (g_tex0) rel(g_tex0);
    g_tex0 = t;
}
/* Stage 0 noted as holding the game's own texture (g_tex0), nothing of xihdui's; with a device, the game's really bound
 * there again first. Every path that lets go of a texture xihdui binds, or after which stage 0 no longer holds what was
 * noted (an unhook, a Reset), comes through here: the state block hooks and the draws that bind another texture for a
 * moment bind g_bound0 again after, and a g_bound0 left pointing at a texture let go of bound freed memory there (an
 * uninstall and install, as a same-version reload makes, or a Reset, then a state block captured: DXVK's d3d8 crashed
 * on it). d NULL: the device's stage 0 is not touched (already given back, or cleared by a Reset). */
static void stage0_reset(IDirect3DDevice8 *d) {
    if (d && g_bound0 != g_tex0 && (g_orig[V_SETTEX] || g_left[V_SETTEX])) ORIG(SetTex_t, V_SETTEX)(d, 0, g_tex0);
    g_bound0 = g_tex0; g_swapped = 0; g_text_set = g_bound_repl = -1;
}

int xh_canvas_recording(void);                    /* canvas.c: the game is recording a state block */
static HRESULT __stdcall hk_SetTexture(IDirect3DDevice8 *self, DWORD stage, IDirect3DBaseTexture8 *tex) {
    /* (recording a state block: the game's texture as it is, never our sheet; see canvas.c's hk_SetTexture) */
    cr_note(CR_SETTEX, tex, stage, 0);
    if (!g_active || g_soft || g_gone || xh_canvas_recording()) return ORIG(SetTex_t, V_SETTEX)(self, stage, tex);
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
    if (!g_active || g_soft || g_gone) return ORIG(GetTex_t, V_GETTEX)(self, stage, out);
    if (stage == 0 && out && g_tex0 && g_bound0 != g_tex0) { *out = g_tex0; IDirect3DBaseTexture8_AddRef(g_tex0); return D3D_OK; }
    return ORIG(GetTex_t, V_GETTEX)(self, stage, out);
}

/* a capture of the device's state into a state block: the game's own texture on stage 0, not our sheet, for the
 * capture only (DXVK's d3d8 blocks hold no reference: one holding ours would bind freed memory once we let it go) */
typedef HRESULT(__stdcall *CaptureSB_t)(IDirect3DDevice8 *, DWORD);
typedef HRESULT(__stdcall *CreateSB_t)(IDirect3DDevice8 *, D3DSTATEBLOCKTYPE, DWORD *);
static HRESULT __stdcall hk_CaptureStateBlock(IDirect3DDevice8 *self, DWORD tok) {
    cr_note(CR_CAPTURESB, g_bound0, tok, 0);
    if (!g_active || g_soft || g_gone || g_bound0 == g_tex0) return ORIG(CaptureSB_t, V_CAPTURESB)(self, tok);
    FLUSH(self);
    ORIG(SetTex_t, V_SETTEX)(self, 0, g_tex0);
    HRESULT hr = ORIG(CaptureSB_t, V_CAPTURESB)(self, tok);
    ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
    return hr;
}
static HRESULT __stdcall hk_CreateStateBlock(IDirect3DDevice8 *self, D3DSTATEBLOCKTYPE type, DWORD *tok) {
    cr_note(CR_CREATESB, g_bound0, type, 0);
    if (!g_active || g_soft || g_gone || g_bound0 == g_tex0) return ORIG(CreateSB_t, V_CREATESB)(self, type, tok);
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
    if (!g_active || g_soft || g_gone) return ORIG(ApplySB_t, V_APPLYSB)(self, token);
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
    if (!g_active || g_soft || g_gone) return ORIG(SetRT_t, V_SETRT)(self, rt, z);
    if (g_cap) { D3DSURFACE_DESC sd = { 0 }; if (rt) IDirect3DSurface8_GetDesc(rt, &sd); cap("G %u %u %d\n", sd.Width, sd.Height, z != NULL); }
    FLUSH(self);
    if (defer_leaving(self, rt)) defer_draw(self); /* the scene's damage numbers, before it is left */
    HRESULT hr = ORIG(SetRT_t, V_SETRT)(self, rt, z);
    if (SUCCEEDED(hr) && rt) {
        g_canvas_pass = xh_canvas_redirecting() && xh_canvas_k() >= 2;   /* (the canvas at least doubled, as it always is: canvas.c) */
        g_rt_full = surface_width(rt) >= g_bb_w || g_canvas_pass;
        if (g_tex0) bind0(self);                   /* the sheet or a replacement, or the game's own, for this target */
    }
    return hr;
}

/* --- per-draw state: depth test off / trilinear filtering while the HD sheet is bound; the frame log ------------ */
static DWORD rs(IDirect3DDevice8 *d, D3DRENDERSTATETYPE s) { DWORD v = 0; IDirect3DDevice8_GetRenderState(d, s, &v); return v; }
static DWORD tss(IDirect3DDevice8 *d, D3DTEXTURESTAGESTATETYPE s) { DWORD v = 0; IDirect3DDevice8_GetTextureStageState(d, 0, s, &v); return v; }

/* blending by alpha (dst: over, or added), and as it was before */
typedef struct { DWORD on, src, dst; } blend_t;
static void blend_put(IDirect3DDevice8 *d, blend_t b) {
    g_own++;
    IDirect3DDevice8_SetRenderState(d, D3DRS_ALPHABLENDENABLE, b.on);
    IDirect3DDevice8_SetRenderState(d, D3DRS_SRCBLEND, b.src); IDirect3DDevice8_SetRenderState(d, D3DRS_DESTBLEND, b.dst);
    g_own--;
}
static blend_t blend_set(IDirect3DDevice8 *d, DWORD dst) {
    blend_t was = { rs(d, D3DRS_ALPHABLENDENABLE), rs(d, D3DRS_SRCBLEND), rs(d, D3DRS_DESTBLEND) };
    blend_put(d, (blend_t){ TRUE, D3DBLEND_SRCALPHA, dst });
    return was;
}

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

#define EDGE_CUT 12
struct saved { int active, top, repl, cut; DWORD z, mip, mn, mg, aref; };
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
        /* The small icons (spells, trusts) are drawn over the window, not blended with it (times their alpha, plus none of
         * what is there), the canvas's alpha too: squared. Smoothed, an icon's edge has pixels of alpha under 12, whose
         * square is 0, and the game's copy of the canvas leaves out a pixel of alpha 0: light specks of the scene along the
         * edge. Those are not drawn (the faintest texel there is 17: its edge stays about where the game has it). */
        if (g_bound0 == g_tex0 && g_canvas_pass && rs(d, D3DRS_ALPHABLENDENABLE) && rs(d, D3DRS_SRCBLEND) == D3DBLEND_SRCALPHA && rs(d, D3DRS_DESTBLEND) == D3DBLEND_ZERO &&
            rs(d, D3DRS_ALPHATESTENABLE) && rs(d, D3DRS_ALPHAFUNC) == D3DCMP_GREATER && (s.aref = rs(d, D3DRS_ALPHAREF)) < EDGE_CUT) {
            s.cut = 1;
            IDirect3DDevice8_SetRenderState(d, D3DRS_ALPHAREF, EDGE_CUT);
        }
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
        if (s.cut) IDirect3DDevice8_SetRenderState(d, D3DRS_ALPHAREF, s.aref);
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
    if (!g_active || g_soft || g_gone) return ORIG(DP_t, V_DP)(self, pt, start, count);
    cap("D\n");
    FLUSH(self);
    log_draw(self, "DP", pt, count, NULL, 0, start, 0);
    struct saved s = before_draw(self);
    HRESULT hr = ORIG(DP_t, V_DP)(self, pt, start, count);
    after_draw(self, s);
    return hr;
}
static HRESULT __stdcall hk_DIP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT minIndex, UINT numV, UINT startIndex, UINT count) {
    if (!g_active || g_soft || g_gone) return ORIG(DIP_t, V_DIP)(self, pt, minIndex, numV, startIndex, count);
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
