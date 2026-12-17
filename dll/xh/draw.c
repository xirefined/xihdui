/* the game's draws, as they come (hk_DPUP and the other device hooks) (a piece of xh.c, included by it) */
/* a space the game left out before a letter of the big font: it does not draw every space, it jumps its pen (the Quests
 * window's "Sparks : 13850 Unity Accolades": nothing drawn between the 0 and the U). Set one after the other, those words
 * ran together ("13850Unity"). Its letters step 10 to 24 of a cell's 32 texels (m the widest, measured there), a left-out
 * space after a digit 34: a step past 0.95 of a cell is a space, set in the font's spacing (the learned advances
 * (g_hadv) hold too few letters to tell it from: m was taken for one) */
static float big_gap(int k, int code, float gx, float w) {
    const int pc = g_bt[k].code;
    if (gx - g_bt[k].gx <= 0.95f * w || pc == ' ' || code == ' ') return 0;
    return big_step(pc, ' ', w) - big_step(pc, code, w) + big_step(' ', code, w);
}
static HRESULT dpup(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT count, const void *data, UINT stride) {
    const void *game = data;                     /* (a capture records the game's quad, not the one moved or recoloured) */
    vtx_t tl[4];
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) && tsh_text(data, tl)) data = tl;
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data))
        data = dl_marks(list_bars(sel_box(target_grow(self, data))));
    /* a macro button's tile (the bars sheet's lower right 32x32 cell): where, for its name */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (fabsf(fminf(q[0].u, q[1].u) - 0.5f) < 0.002f && fabsf(fmaxf(q[0].u, q[1].u) - 1) < 0.002f &&
            fabsf(fminf(q[0].v, q[2].v) - 0.5f) < 0.002f && fabsf(fmaxf(q[0].v, q[2].v) - 1) < 0.002f && (q[0].c & 0xf0f0f0) != 0 && g_tex0) {
            D3DSURFACE_DESC td;
            if (IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE && SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) &&
                td.Width == 64 && td.Height == 64)
                note_mtile(q);
        }
    }
    cap_up(pt, count, game, stride, nverts(pt, count));
    if (!g_stars && !g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) &&
        is_quad((const vtx_t *)data) && star_quad((const vtx_t *)data)) return D3D_OK;
    vtx_t star[4];
    if (!g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) &&
        star_quad((const vtx_t *)data) && star_shape((const vtx_t *)data, star)) data = star;
    g_big_q = NULL;
    int bt_last = g_bt_last; g_bt_last = -1;
    log_draw(self, "DPUP", pt, count, data, stride, 0, 0);
    /* The big font (the Help line, the title screen's bottom line) has one double quote, an opening one (“): one
     * closing a quotation (straight after a letter: its pen where that letter's advance ends, "We are Vana'diel")
     * is drawn turned half round (”), moved back to where the opening one sits in its cell (ink: rows 6-13,
     * columns 3-11 of 32). */
    if (pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_tex0 && is_quad((const vtx_t *)data) &&
        IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE) {
        const vtx_t *q = data;
        float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
        D3DSURFACE_DESC td;
        if (w >= 6 && w <= 40 && h >= 6 && h <= 40 && fabsf(w - h) < 0.5f && SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) &&
            td.Width == 2048 && td.Height == 4096 && fabsf((q[1].u - q[0].u) * 2048 - 32) < 0.5f) {
            hglyph_t cur = { q[0].x, w, q[0].y, q[2].y, q[0].u, q[0].v, q[1].u, q[2].v, q[0].c };
            int code = help_code(&cur);
            /* (the space inside a name in the chat log, "Eschan Corse", is the game's 127, an empty cell: laid out as a space. With
             * no metrics for it, the letter before it and it took the game's own wider steps: "Eschan  Corse") */
            if (code == 127) code = ' ';
            if (g_canvas_pass && g_hdart && code >= 32 && code < 128 && macro_big_glyph(self, q, code)) return D3D_OK;
            g_big_hd = g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].w == 2048 && g_repl[g_bound_repl].h == 4096;
            /* (the game draws its spaces too, each letter at the one before's advance: after anything but a space,
             * on the same line, straight after it) */
            static hglyph_t prev; static unsigned prev_frame = ~0u; static int prev_code;
            int closing = code == '"' && prev_frame == g_frame && fabsf(prev.y0 - q[0].y) < 0.5f && prev.c == q[0].c &&
                          prev_code != ' ' && fabsf(q[0].x - (prev.off + help_adv(prev_code, prev.w))) < 0.3f * w;
            prev = cur; prev_code = code; prev_frame = g_frame;
            /* The font's spacing: a line's first letter where the game put it, each after it the font's step from
             * the one before (the game draws a line's letters, spaces too, left to right, each at the one before's
             * advance: a letter on the same row, straight after the last). */
            float shift = 0;
            if (big_font()) {
                int k = -1, same = 0;
                for (int i = 0; i < 8 && k < 0; i++)
                    if (g_bt[i].frame == g_frame && fabsf(g_bt[i].y0 - q[0].y) < 0.5f && fabsf(g_bt[i].w - w) < 0.01f &&
                        q[0].x > g_bt[i].gx - 0.01f && q[0].x - g_bt[i].gx < 1.6f * w) { k = i; same = q[0].x - g_bt[i].gx < 0.01f; }
                /* (after a bracket: the game's gap from it, as it does not change; where the last letter was, the text
                 * cursor's next: from the letter before the cursor, as the cursor takes no room) */
                float nx = k < 0 ? q[0].x : g_bt[k].code == BIG_ICON ? g_bt[k].nx + (q[0].x - g_bt[k].gx) :
                           same ? (g_bt[k].pcode > 0 && big_known(g_bt[k].pcode) && big_known(code) ? g_bt[k].pnx + big_step(g_bt[k].pcode, code, w) : g_bt[k].nx) :
                           big_known(g_bt[k].code) && big_known(code) ? g_bt[k].nx + big_step(g_bt[k].code, code, w) + big_gap(k, code, q[0].x, w) :
                           g_bt[k].nx + (q[0].x - g_bt[k].gx);   /* (a letter without the font's metrics: the game's gap) */
                /* (a number in a menu's column, after its wide colon or a space the game left out ("Unity Accolades :20333",
                 * "Number Completed :   78"), and each digit after one so set: where the game set it, never over what is
                 * before it. The game right-aligns them on its window's edge; set from the words before, they ended short
                 * of it. The chat log's numbers (after a space it draws) keep the font's spacing) */
                int dig = code >= '0' && code <= '9', atgame = dig && k < 0;
                if (dig && k >= 0 && !same && g_bt[k].code != BIG_ICON &&
                    (g_bt[k].code == 134 || (g_bt[k].atgame && g_bt[k].code >= '0' && g_bt[k].code <= '9') || q[0].x - g_bt[k].gx > 0.95f * w)) {
                    nx = fmaxf(nx, q[0].x); atgame = 1;
                }
                /* (an item's use line, "<1/1 0:00/[10:00, 0:08]>", light blue: the game ends it at its window's right; moved to end
                 * there in the font's spacing: as far as last frame's fell short) */
                static struct { unsigned frame; float y0, shift, due; } ul = { ~0u, 0, 0, 0 };
                int use = (q[0].c & 0xffffff) == USE_BLUE && g_canvas_pass && g_hdart;
                if (k < 0) big_placed(q[0].y, q[0].x, &nx);   /* (drawn where a letter on its row was placed: as that one) */
                if (use && k < 0 && code == '<') {
                    ul.shift = recent(ul.frame) && fabsf(ul.y0 - q[0].y) < 0.5f ? ul.due : 0;
                    nx = q[0].x + ul.shift; ul.y0 = q[0].y;
                } else if (use && k >= 0 && code == '>' && fabsf(ul.y0 - q[0].y) < 0.5f) { ul.due = q[0].x - (nx - ul.shift); ul.frame = g_frame; }
                g_bp[g_bpi % BIGPLACED].frame = g_frame; g_bp[g_bpi % BIGPLACED].y0 = q[0].y; g_bp[g_bpi % BIGPLACED].gx = q[0].x; g_bp[g_bpi % BIGPLACED].nx = nx; g_bpi++;
                if (k < 0) { k = g_bti++ & 7; g_bt[k].pcode = 0; }
                else if (!same) { g_bt[k].pnx = g_bt[k].nx; g_bt[k].pcode = g_bt[k].code; }
                g_bt[k].frame = g_frame; g_bt[k].y0 = q[0].y; g_bt[k].w = w; g_bt[k].gx = q[0].x; g_bt[k].nx = nx; g_bt[k].code = code; g_bt[k].atgame = atgame;
                g_bt_last = k;
                shift = nx - q[0].x;
                /* (the title screens' bottom line, when it fits: the game centres it, by its own widths; moved by
                 * half the difference, to be centred by the font's; every copy the game draws of it alike) */
                /* (the line made from last frame's letters before its first letter is placed, not after: else that
                 * letter went where the line before had it, "S elect a character...") */
                canvas_t cv = canvas();
                if (g_help_scroll && g_canvas_pass && bar_band(q)) bar_new_frame();
                if (g_help_scroll && g_nbl && cv.w > 0 && q[0].c == 0x80808080 && g_bl_w <= bar_room(cv) && fabsf(q[0].y - g_bl[0].y0) < 0.5f && below_bar_top(cv, q[0].y))
                    shift += (g_bl_gw - g_bl_w) * 0.5f;
            }
            g_big_q = q;
            float lift = big_lift(code, h);             /* (a letter raised in its HD cell for its tail: drawn lower) */
            /* The text cursor (a |, drawn where the next letter starts, taking no room): centred on the gap between
             * the two letters, not over the next one's edge (its pen there: half its advance left, in either spacing;
             * the pen chain is not moved, so nothing after it moves as it blinks) */
            if (g_hdart && g_big_hd && g_bfo && code == '|' && !isnan(g_bfo['|' - 32]))
                shift -= ((big_font() ? 0 : g_bfo['|' - 32]) + g_bfa['|' - 32] * 0.5f + 2.0f) * w / 32;   /* (2: clear of the next letter's ink, which starts a texel or so past its pen) */
            /* (each letter sampled half an HD texel inside its cell: a letter whose ink reaches its cell's edge, the
             * g's bowl, does not show at the edge of its neighbour's quad, now that quads land anywhere) */
            if (!g_hdart) goto big_done;              /* (no art: the game's letter, as it is) */
            /* a row the window's clip cuts into at its top (the chat log's top line as it scrolls away, or as its window
             * shrinks): faded out as it goes (big_fade), so the tails left when only its lower part shows, lower in the
             * HD sheet, never hang over the row below; a row with only its empty top clipped is the top visible line */
            D3DVIEWPORT8 vp; int have_vp = 0; float fade = 1;
            if (g_big_hd) {
                g_own++; have_vp = SUCCEEDED(IDirect3DDevice8_GetViewport(self, &vp)); g_own--;
                if (have_vp) fade = big_fade((float)vp.Y - q[0].y, h);
                if (fade <= 0) return D3D_OK;          /* (also one wholly above: drawn lower, its tails would show) */
            }
            /* a row inside the window's clip whose letter, drawn lower for its tail, reaches below it (the bottom row's
             * g, p, q): the clip opened down to the tail while it is drawn (a row the clip cuts into at its bottom
             * stays cut, as the game's) */
            if (have_vp && lift > 0 && q[2].y <= (float)(vp.Y + vp.Height) + 0.5f && q[2].y + lift > (float)(vp.Y + vp.Height)) {
                D3DVIEWPORT8 v2 = vp;
                v2.Height = far_edge(canvas().h, v2.Y, (DWORD)ceilf(q[2].y + lift) - vp.Y);
                g_own++;
                if (v2.Height > vp.Height && SUCCEEDED(IDirect3DDevice8_SetViewport(self, &v2))) { g_tail_vp = vp; g_tail_vp_set = 1; }
                g_own--;
            }
            static vtx_t c[4]; memcpy(c, q, sizeof c);
            float cu = (q[0].u + q[1].u) * 0.5f, cv = (q[0].v + q[2].v) * 0.5f;
            for (int i = 0; i < 4; i++) {
                if (g_big_hd) { c[i].u += c[i].u < cu ? 0.5f / 4096 : -0.5f / 4096; c[i].v += c[i].v < cv ? 0.5f / 8192 : -0.5f / 8192; }
                if (closing) {
                    float u = c[i].u; c[i].u = 2 * cu - u; c[i].v = 2 * cv - c[i].v;
                    c[i].x -= 17 * w / 32; c[i].y -= 12 * h / 32;
                }
                c[i].x += shift; c[i].y += lift;
                /* (the light blue of an item's use line: added to what is behind it, the HD letters' solid strokes came out nearly
                 * white where the game's, thin and seldom whole, are blue: as strong as its are) */
                if (g_big_hd && g_canvas_pass && (c[i].c & 0xffffff) == USE_BLUE) c[i].c = (c[i].c & 0xff000000) | USE_BLUE_HD;
                if (fade < 1) c[i].c = (c[i].c & 0xffffff) | (DWORD)((c[i].c >> 24) * fade) << 24;
            }
            data = c;
        big_done:;
        } else if (bt_last >= 0 && w <= 16.5f && h <= 16.5f && fabsf(q[0].y - g_bt[bt_last].y0) < 0.5f && g_bt[bt_last].frame == g_frame &&
                   q[0].x >= g_bt[bt_last].gx && q[0].x - g_bt[bt_last].gx < 1.6f * g_bt[bt_last].w && big_font()) {
            /* An auto-translate bracket (green before a phrase, red after it): drawn between the letters, as two
             * small pieces of its own picture (8x8 at the pen, a half pill 2 to its right; the next letter 8 on). In
             * the font's spacing it moves with the line: to where the font's pen is after the letter before it, and
             * the letters after it keep the game's gap from it. */
            int k = bt_last;
            float fade = 1;                             /* (in a row cut at its top, as the row's letters: faded) */
            if (g_big_hd) {
                D3DVIEWPORT8 vp;
                g_own++; int ok = SUCCEEDED(IDirect3DDevice8_GetViewport(self, &vp)); g_own--;
                if (ok) fade = big_fade((float)vp.Y - g_bt[k].y0, g_bt[k].w);
                if (fade <= 0) { g_bt_last = k; return D3D_OK; }
            }
            if (g_bt[k].code != BIG_ICON) {
                float pen = g_bt[k].nx + big_step(g_bt[k].code, ' ', g_bt[k].w);
                g_bt[k].nx = pen; g_bt[k].gx = q[0].x; g_bt[k].code = BIG_ICON;
            }
            float shift = g_bt[k].nx - g_bt[k].gx;
            g_bt_last = k;
            if (shift != 0 || fade < 1) {
                static vtx_t c[4]; memcpy(c, q, sizeof c);
                for (int i = 0; i < 4; i++) {
                    c[i].x += shift;
                    if (fade < 1) c[i].c = (c[i].c & 0xffffff) | (DWORD)((c[i].c >> 24) * fade) << 24;
                }
                data = c;
            }
        }
        /* an auto-translate bracket's half ball (an 8x8 ball, half of it drawn 4x16 from the top of its row): drawn
         * from just above the capitals to just below the baseline (rows 5-30 of the row's 32 texels), not the whole
         * row: as tall as the words it brackets */
        q = data;
        if (g_hdart && g_canvas_pass && is_quad(q) && fabsf(q[2].y - q[0].y - 16) < 0.6f && q[1].x - q[0].x < 6 &&
            fabsf(fabsf(q[1].u - q[0].u) - 0.5f) < 0.01f && SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) &&
            td.Width == 8 && td.Height == 8) {
            static vtx_t c2[4]; memcpy(c2, q, sizeof c2);
            float top = q[0].y, s = (q[2].y - q[0].y) / 32;
            for (int i = 0; i < 4; i++) c2[i].y = top + (i & 2 ? 30 : 5) * s;
            data = c2;
        }
    }
    /* the title screen's security token (its sheet's top half, about 54 by 21 pixels): where, for "Secured" beside it */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
        if (fabsf(q[0].u) < 0.001f && fabsf(q[1].u - 1) < 0.001f && fabsf(q[0].v) < 0.001f && fabsf(q[2].v - 0.5f) < 0.001f &&
            w > 45 && w < 65 && h > 17 && h < 26 && w > 2.2f * h) {
            /* (its middle: the token's rows in its half sheet, 1-30 of 32) */
            g_tok[0] = q[1].x; g_tok[1] = q[0].y + h * (15.5f / 32); g_tok[2] = q[0].y; g_tok[3] = q[2].y; g_tok_frame = g_frame;
        }
    }
    /* a round button (the title music's: fifteen texels at the top left of its sheet, drawn fifteen pixels across,
     * and its black shadow): where, for the number in it */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (fabsf(q[0].u) < 0.001f && fabsf(q[0].v) < 0.001f && fabsf(q[1].u * 64 - 15) < 0.1f && fabsf(q[2].v * 64 - 15) < 0.1f &&
            fabsf(q[1].x - q[0].x - 15) < 0.6f && fabsf(q[2].y - q[0].y - 15) < 0.6f) {
            float *b = g_rbtn[g_nrbtn & 31]; b[0] = (q[0].x + q[1].x) * 0.5f; b[1] = (q[0].y + q[2].y) * 0.5f;
            g_rbtn_frame[g_nrbtn & 31] = g_frame; g_nrbtn++;
        }
        /* (the software keyboard's key: sixteen texels of the same sheet drawn sixteen pixels across, over its
         * shadow, the round button's; its letter follows it) */
        if (fabsf(q[0].u) < 0.001f && fabsf(q[0].v) < 0.001f && fabsf(q[1].u * 64 - 16) < 0.1f && fabsf(q[2].v * 64 - 16) < 0.1f &&
            fabsf(q[1].x - q[0].x - 16) < 0.6f && fabsf(q[2].y - q[0].y - 16) < 0.6f) {
            float *b = g_kball[g_nkball % KBALLS]; b[0] = (q[0].x + q[1].x) * 0.5f; b[1] = (q[0].y + q[2].y) * 0.5f;
            g_kball_frame[g_nkball % KBALLS] = g_frame; g_nkball++;
        }
    }
    /* The title screen config's "random" title music: a ring of six dots, each one of the window title sheet's dots
     * (texels 79-86, 5-12) drawn three pixels across, on whole pixels (an uneven ring), without mipmaps (the HD
     * disc, sampled that small, looks square). Drawn with mipmaps, each moved onto an even ring round last
     * frame's ring's middle (a menu stays put). */
    if (g_canvas_pass && g_text_set == SET_TITLE && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float u0 = q[0].u * 256, v0 = q[0].v * 256, u1 = q[1].u * 256, v1 = q[2].v * 256, w = q[1].x - q[0].x;
        if (fabsf(u0 - 79) < 0.1f && fabsf(v0 - 5) < 0.1f && fabsf(u1 - 86) < 0.1f && fabsf(v1 - 12) < 0.1f && w > 2 && w < 5) {
            float cx = (q[0].x + q[1].x) * 0.5f, cy = (q[0].y + q[2].y) * 0.5f;
            ring_dot_t *rd = &g_rdots[g_nrdot++ & 31]; rd->x = cx; rd->y = cy; rd->c = q[0].c; rd->frame = g_frame;
            float mx = 0, my = 0; int m = 0;             /* last frame's ring of this colour, near this dot */
            for (int i = 0; i < 32; i++) {
                const ring_dot_t *o = &g_rdots[i];
                if (o->frame + 1 != g_frame || o->c != q[0].c || fabsf(o->x - cx) > 8 || fabsf(o->y - cy) > 8) continue;
                mx += o->x; my += o->y; m++;
            }
            vtx_t c[4]; memcpy(c, q, sizeof c);
            if (m == 6) {
                mx /= m; my /= m;
                float rr = 0;
                for (int i = 0; i < 32; i++) {
                    const ring_dot_t *o = &g_rdots[i];
                    if (o->frame + 1 != g_frame || o->c != q[0].c || fabsf(o->x - cx) > 8 || fabsf(o->y - cy) > 8) continue;
                    rr += hypotf(o->x - mx, o->y - my) / m;
                }
                /* (the game's: a dot straight up and one straight down; the rest a sixth of a turn apart) */
                float a = atan2f(cy - my, cx - mx), st = 3.14159265f / 3;
                a = roundf((a - st * 0.5f) / st) * st + st * 0.5f;
                float nx = mx + rr * RING_OPEN * cosf(a), ny = my + rr * RING_OPEN * sinf(a);
                for (int i = 0; i < 4; i++) { c[i].x += nx - cx; c[i].y += ny - cy; }
                cx = nx; cy = ny;
            }
            /* (each dot a little smaller, the ring a little wider: dots apart, not touching; and a texel more of the
             * sheet round it, the quad as much larger: the dot's dark rim reaches its cell's edge, so cut there it
             * was a square frame. The sheet's next dots are clear of it.) */
            float gx = (q[1].x - q[0].x) / 7, gy = (q[2].y - q[0].y) / 7;
            for (int i = 0; i < 4; i++) {
                int r = i & 1, b = i >> 1;
                c[i].x = cx + (c[i].x - cx + (r ? gx : -gx)) * RING_DOT; c[i].y = cy + (c[i].y - cy + (b ? gy : -gy)) * RING_DOT;
                c[i].u += (r ? 1.0f : -1.0f) / 256; c[i].v += (b ? 1.0f : -1.0f) / 256;
            }
            FLUSH(self);                                 /* (text held before the dot is drawn before it) */
            DWORD mip = tss(self, D3DTSS_MIPFILTER);
            g_own++; IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_MIPFILTER, D3DTEXF_LINEAR); g_own--;
            HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
            g_own++; IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_MIPFILTER, mip); g_own--;
            return hr;
        }
    }
    /* an item's box in a list (16 by 16, a whole 32x32 picture): noted, for the count drawn on it */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        /* (an equipment slot's square, 32 by 32, a whole picture drawn faint: noted, for its label) */
        if (fabsf(q[1].x - q[0].x - 32) < 0.1f && fabsf(q[2].y - q[0].y - 32) < 0.1f && fabsf(q[0].u) < 0.001f && fabsf(q[1].u - 1) < 0.001f &&
            fabsf(q[0].v) < 0.001f && fabsf(q[2].v - 1) < 0.001f && (q[0].c >> 24) < 0x80)
            g_slot[g_nslot++ % NSLOT] = (spot_t){ q[0].x, q[0].y, g_frame };
        if (fabsf(q[1].x - q[0].x - 16) < 0.1f && fabsf(q[2].y - q[0].y - 16) < 0.1f && fabsf(q[0].u) < 0.001f && fabsf(q[1].u - 1) < 0.001f && fabsf(q[0].v) < 0.001f && fabsf(q[2].v - 1) < 0.001f) {
            spot_t *b = &g_ibox[g_nibox++ % NIBOX]; *b = (spot_t){ q[0].x, q[0].y, g_frame };
            if (g_hdart && g_lit_frame != ~0u && g_lit_frame + 1 == g_frame && fabsf(b->x - g_lit_x) < 0.1f && fabsf(b->y - g_lit_y) < 0.1f) { g_lit_due = 1; g_lit_z = q[0].z; }
        }
    }
    /* the grey triangle of the word sheet (texels 243-253, 95-107): after "Storage Options", before "more..." in the search
     * results, ...: drawn as its own picture (below). After "Storage Options" with the words, where they are drawn (see
     * layout_menu; the words are last frame's) */
    vtx_t sotri[4]; int so_tri = 0;
    if (g_canvas_pass && g_hdart && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) &&
        g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].extra && g_repl[g_bound_repl].w == 256 && g_repl[g_bound_repl].h == 256) {
        const vtx_t *q = data;
        if (fabsf(fminf(q[0].u, q[1].u) * 256 - 243) < 0.1f && fabsf(fmaxf(q[0].u, q[1].u) * 256 - 253) < 0.1f && fabsf(q[0].v * 256 - 95) < 0.1f &&
            fabsf(q[2].v * 256 - 107) < 0.1f) {
            /* (not a submenu's triangle on a menu button: the game draws those with a faint shadow first, 2 right and down; they keep
             * their own look) */
            static float shx, shy; static unsigned shf = ~0u;
            int faint = (q[0].c >> 24) < 0x80, shadowed = shf == g_frame && fabsf(shx - q[0].x - 2) < 0.6f && fabsf(shy - q[0].y - 2) < 0.6f;
            if (faint) { shx = q[0].x; shy = q[0].y; shf = g_frame; }
            else if (!shadowed) { memcpy(sotri, q, sizeof sotri); so_tri = 1; }
        }
        if (so_tri) {
            const vtx_t *q = sotri;
            if (recent(g_so_frame) && q[0].x > g_so_x - 4 && q[0].x < g_so_x + 12 && g_so_bl > q[0].y && g_so_bl < q[2].y + 4)
                for (int v = 0; v < 4; v++) { sotri[v].x += g_so_dx; sotri[v].y -= 1; }
            data = sotri;
        }
    }
    /* a chat tab's number ("Window 1"), a picture on the titles' sheet: as far from its word's end as the game's */
    vtx_t tabnum[4];
    if (g_canvas_pass && g_text_set == SET_TITLE && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (fabsf(q[0].v * 256 - 101) < 0.1f && fabsf((q[2].v - q[0].v) * 256 - 9) < 0.1f) {
            if (tab_near(q[0].x, q[2].y, 5.4f)) FLUSH(self);   /* (its word, held, laid out first: its place is this frame's) */
            for (int j = 1; j <= NTAB; j++) {
                int i = (int)((g_ntabword - (unsigned)j) % NTAB);
                if ((g_tabword[i].frame != g_frame && g_tabword[i].frame + 1 != g_frame) || !g_tabword[i].frame) continue;
                float h = q[2].y - q[0].y, off = q[0].x - g_tabword[i].game_r;
                if (off < -0.4f * h || off > 1.2f * h || fabsf(g_tabword[i].base - q[2].y) > 0.5f * h) continue;
                memcpy(tabnum, q, sizeof tabnum);
                for (int v = 0; v < 4; v++) tabnum[v].x += g_tabword[i].our_r - g_tabword[i].game_r;
                data = tabnum; break;
            }
            /* and without its outline: outline and fill are one picture, so its brightness is taken as its alpha (a dot
             * product's result goes to all four channels): raised by 0.2 first, then 1.2 x (2c - 1): white (0.93) 1, the
             * outline (0.06) 0, halfway between still half */
            q = data;
            if (tab_near(q[0].x, q[2].y, 5.4f)) {
                static const D3DTEXTURESTAGESTATETYPE T[] = { D3DTSS_COLOROP, D3DTSS_COLORARG1, D3DTSS_COLORARG2, D3DTSS_ALPHAOP, D3DTSS_ALPHAARG1, D3DTSS_ALPHAARG2 };
                static const DWORD S[4][6] = {
                    { D3DTOP_ADDSIGNED, D3DTA_TEXTURE, D3DTA_TFACTOR, D3DTOP_SELECTARG1, D3DTA_TEXTURE, D3DTA_TFACTOR },
                    { D3DTOP_DOTPRODUCT3, D3DTA_CURRENT, D3DTA_TFACTOR, D3DTOP_SELECTARG1, D3DTA_CURRENT, D3DTA_TFACTOR },
                    { D3DTOP_MODULATE2X, D3DTA_CURRENT, D3DTA_DIFFUSE, D3DTOP_MODULATE, D3DTA_CURRENT, D3DTA_DIFFUSE },
                    { D3DTOP_DISABLE, D3DTA_TEXTURE, D3DTA_CURRENT, D3DTOP_DISABLE, D3DTA_TEXTURE, D3DTA_CURRENT } };
                DWORD was[4][6], tf = rs(self, D3DRS_TEXTUREFACTOR);
                struct saved st = before_draw(self);
                g_own++;
                for (int s = 0; s < 4; s++) for (int i = 0; i < 6; i++) { IDirect3DDevice8_GetTextureStageState(self, s, T[i], &was[s][i]); ORIG(SetTSS_t, V_SETTSS)(self, s, T[i], S[s][i]); }
                IDirect3DDevice8_SetRenderState(self, D3DRS_TEXTUREFACTOR, 0xffb3b3b3);
                vtx_t f[4]; memcpy(f, q, sizeof f);
                for (int v = 0; v < 4; v++) f[v].c = (f[v].c & 0xffffff) | ((DWORD)((f[v].c >> 24) * TAB_NUM) << 24);
                HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, f, stride);
                for (int s = 0; s < 4; s++) for (int i = 0; i < 6; i++) ORIG(SetTSS_t, V_SETTSS)(self, s, T[i], was[s][i]);
                IDirect3DDevice8_SetRenderState(self, D3DRS_TEXTUREFACTOR, tf);
                g_own--;
                after_draw(self, st);
                return hr;
            }
        }
    }
    DWORD fvf = 0;
    if (g_on_layout && g_atlas && !g_in_flush && g_rt_full && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) &&
        SUCCEEDED(IDirect3DDevice8_GetVertexShader(self, &fvf)) && fvf == (D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1)) {
        const vtx_t *q = data;
        if (g_bound_repl >= 0 && g_repl[g_bound_repl].bars == BARS_INFO && g_canvas_pass && is_quad(q)) info_letter(self, q);
        int titles = !g_swapped && g_canvas_pass && g_text_set >= 0 && g_text_set < 64;
        /* (a sheet of letters wider than 256 texels, the title screen's 512: its quad read in its own texels, as
         * rect_of reads 256 ones; the letters are drawn from the atlas, so its texture coordinates go no further. The
         * labels' letters are measured on the title screen's 512 sheet; the macro book's 256 one (set 7), the same
         * sheet at half size, is read in the 512's texels too.) */
        vtx_t qs[4];
        float ks = 1, kv = 1;
        if (titles && g_bound_repl >= 0) {
            if (g_text_set == SET_LABELS || g_text_set == SET_MACRO) ks = kv = 2;
            else { ks = g_repl[g_bound_repl].w / 256.0f; kv = g_repl[g_bound_repl].h / 256.0f; }
        }
        if (ks > 1 && is_quad(q)) {
            memcpy(qs, q, sizeof qs);
            for (int i = 0; i < 4; i++) { qs[i].u *= ks; qs[i].v *= kv; }
            q = qs;
        }
        /* (the small font's brackets: upright on the sheet, the game tilts them to go with the italic letters, the top
         * a pixel right of the bottom and the right side a pixel lower: read as the upright quad they are tilted
         * about; the HD font's own brackets lean already. As a glyph only: anything else so drawn stays the game's.) */
        if (g_swapped && q == data && !is_quad(q) && q[1].x > q[0].x && q[2].y > q[0].y &&
            fabsf((q[1].x - q[0].x) - (q[3].x - q[2].x)) < 0.01f && fabsf((q[1].y - q[0].y) - (q[3].y - q[2].y)) < 0.01f &&
            fabsf(q[0].x - q[2].x) <= 3 && fabsf(q[0].y - q[1].y) <= 3 &&
            q[0].u == q[2].u && q[1].u == q[3].u && q[0].v == q[1].v && q[2].v == q[3].v) {
            memcpy(qs, q, sizeof qs);
            float x0 = (q[0].x + q[2].x) * 0.5f, x1 = (q[1].x + q[3].x) * 0.5f, y0 = (q[0].y + q[1].y) * 0.5f, y1 = (q[2].y + q[3].y) * 0.5f;
            qs[0].x = qs[2].x = x0; qs[1].x = qs[3].x = x1; qs[0].y = qs[1].y = y0; qs[2].y = qs[3].y = y1;
            if (find_glyph(qs, g_canvas_pass) >= 0) q = qs;
        }
        if (is_quad(q) && (g_swapped || titles)) {
            int gi = titles ? find_title(q, g_text_set) : find_glyph(q, g_canvas_pass);
            if (titles && gi < 0 && g_text_set == SET_MACRO && g_nrun > 0 && g_ncomp < 64) {   /* an accent over the letter before it */
                const elem_t *l = &g_run[g_nrun - 1];
                int acc = accent_of(q), pre = acc >= 0 && l->g >= 0 ? composed(g_gl[l->g].cp, acc) : -1;
                float lx = (l->v[0].x + l->v[1].x) * 0.5f, ax = (q[0].x + q[1].x) * 0.5f;
                if (pre >= 0 && fabsf(lx - ax) < 4 && q[2].y <= l->v[2].y) {
                    g_comp[g_ncomp].x = l->v[0].x; g_comp[g_ncomp].y = l->v[0].y; g_comp[g_ncomp].gi = pre; g_ncomp++;
                    return D3D_OK;
                }
            }
            if (titles && gi < 0) goto game;          /* not a letter (a logo, an abbreviation): the HD sheet draws it */
            /* Without the art, the game draws its own letters (it changes states around each of them, which a run
             * drawn at once cannot repeat): all but the network window's (its options) and a hint's "+" (its button);
             * a colon on its own is noted, as a hint's is in flush */
            const float *nbb = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
            int title_band = titles && nbb && q[0].y >= nbb[1] - 8 && q[0].y <= nbb[1] + 8;   /* (the Help window's title's row) */
            if (!g_hdart && !(g_canvas_pass && net_area(q)) && !title_band) {
                int small = gi >= 0 && g_gl[gi].kind == K_SMALL;
                if (small && g_gl[gi].cp == ':' && g_canvas_pass) {
                    elem_t e = { gi, NULL, 0, baseline_of(gi, q) }; memcpy(e.v, q, sizeof e.v);
                    g_hint_colon_x = ink_left(&e); g_hint_colon_bl = e.bl; g_hint_colon_frame = g_frame;
                }
                if (!(small && g_gl[gi].cp == '+' && g_canvas_pass)) goto game;
            }
            /* states changed since the last glyph: set back, or the run ends (a space is never drawn: the states it
             * comes with do not matter) */
            if (g_npend && !(gi >= 0 && g_gl[gi].kind == K_SPACE)) {
                if (pend_settled(g_whybuf, sizeof g_whybuf)) g_npend = 0;
                else { g_why = g_whybuf; sync(self); }
            }
            float bl = baseline_of(gi, q);
            const elem_t *last = g_nrun ? &g_run[g_nrun - 1] : NULL;
            /* an apostrophe the game draws as a comma raised to the letters' height ("San d'Oria"): the font's own
             * apostrophe, on the word's baseline, and the word goes on */
            if (last && g_canvas_pass && gi >= 0 && g_gl[gi].kind == K_SMALL && g_gl[gi].cp == ',' && g_gl[gi].set < 8 &&
                g_apos[g_gl[gi].set] >= 0 && last->g >= 0 && g_gl[last->g].kind == K_SMALL && !isnan(bl) && !isnan(last->bl) &&
                q[0].c == last->v[0].c) {
                float h = last->v[2].y - last->v[0].y, up = last->bl - bl, dx = q[0].x - last->v[1].x;
                if (up > 0.2f * h && up < 0.7f * h && dx > -0.4f * h && dx < 0.45f * h) { gi = g_apos[g_gl[gi].set]; bl = last->bl; }
            }
            int dir = 0, cont = 0;
            if (last && g_canvas_pass) cont = (dir = menu_next(last, q, gi, bl)) != 0;
            else cont = last && fabsf(q[0].x - last->v[1].x) < 0.05f && q[0].c == last->v[0].c && fabsf(q[0].z - last->v[0].z) < 1e-5f &&
                        !(gi >= 0 && last->g >= 0 && g_gl[gi].set != g_gl[last->g].set);
            /* a letter the game draws out of order ("Magic": M, g, i, a, c): on the run's line and within its span,
             * it belongs to the run; the run is put back in order when it is drawn */
            if (last && g_canvas_pass && !cont && gi >= 0 && last->g >= 0 && family(gi) == family(last->g) &&
                q[0].c == last->v[0].c && !isnan(bl) && !isnan(last->bl) && fabsf(bl - last->bl) < 1.0f) {
                float lo = 1e9f, hi = -1e9f, h = q[2].y - q[0].y;
                for (int i = 0; i < g_nrun; i++) { lo = fminf(lo, g_run[i].v[0].x); hi = fmaxf(hi, g_run[i].v[1].x); }
                if (q[0].x >= lo - h && q[0].x <= hi + 1.2f * h && (g_gl[gi].set != SET_MACRO || same_mtile(g_run[0].v, q))) {
                    cont = 1; g_run_sort = 1;                /* up to a letter past its end (in its button, a macro's) */
                }
            }
            if (!g_nrun && gi >= 0 && g_have_cand && fabsf(g_cand[1].x - q[0].x) < 0.05f && fabsf(g_cand[0].z - q[0].z) < 1e-5f) {
                elem_t *e = &g_run[g_nrun++];               /* the icon just left of this name: part of the name */
                e->g = -1; e->tex = g_cand_tex; e->aref = g_cand_aref; memcpy(e->v, g_cand, sizeof e->v);
                g_have_cand = 0; g_cand_tex = NULL;
                cont = 1;
            }
            if (g_have_cand) emit_cand(self);
            if (g_textf && (g_cap || !g_textf_cap) && gi < 0 && !cont) {              /* drawn as the game's: nobody would see it in a run */
                int r[4]; rect_of(q, r);
                fprintf(g_textf, "f%-4u %-6s x %7.1f y %7.1f  not recognised: %s rectangle %d,%d %dx%d (drawn as the game's)\n", g_frame,
                        g_canvas_pass ? "menu" : "screen", q[0].x, q[0].y, titles ? "title-sheet" : "font-sheet", r[0], r[1], r[2], r[3]);
            }
            if (gi >= 0 || cont) {
                if ((!cont || g_nrun == MAXRUN) && g_nrun) {
                    const elem_t *l = &g_run[g_nrun - 1];
                    WHY("the next glyph (%s %d) at x %.1f y %.1f baseline %.1f is not next to the last (x %.1f..%.1f, baseline %.1f)",
                             gi >= 0 ? "cp" : "cell", gi >= 0 ? g_gl[gi].cp : -1, q[0].x, q[0].y, bl, l->v[0].x, l->v[1].x, l->bl);
                    g_why = g_nrun == MAXRUN ? "a full run" : g_whybuf;
                    sync(self);                     /* under the run's own states (a space may have come with others) */
                }
                if (gi >= 0 || g_nrun) {
                    if (g_nrun == 1 && dir) g_run_dir = dir;     /* the second glyph tells which way the text goes */
                    elem_t *e = &g_run[g_nrun++];
                    e->g = gi; e->tex = NULL; e->bl = bl;
                    /* (no art: a window title's letter, drawn from its own sheet if drawn as the game's) */
                    if (!g_hdart && titles && g_tex0) { e->tex = g_tex0; IDirect3DBaseTexture8_AddRef(e->tex); e->aref = rs(self, D3DRS_ALPHAREF); }
                    memcpy(e->v, q, sizeof e->v);
                    return D3D_OK;
                }
            }
        } else if (is_quad(q) && !g_canvas_pass && g_tex0 && !(g_font && g_tex0 == g_font) && (q[1].x - q[0].x) * 4 < g_bb_w) {
            /* a quad of another texture, perhaps the icon in front of a name: held until the next draw tells */
            FLUSH(self);
            memcpy(g_cand, q, sizeof g_cand);
            g_cand_tex = g_tex0; IDirect3DBaseTexture8_AddRef(g_cand_tex);
            g_cand_aref = rs(self, D3DRS_ALPHAREF);
            g_have_cand = 1;
            return D3D_OK;
        }
    }
game:
    FLUSH(self);
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        if (net_area(q) && at_network_top(canvas(), q[0].y) && q[1].x - q[0].x > 60 && q[2].y - q[0].y > 20 && (!g_nbox_cur[2] || q[0].y < g_nbox_cur[1])) {
            g_nbox_cur[0] = q[0].x; g_nbox_cur[1] = q[0].y; g_nbox_cur[2] = q[1].x; g_nbox_cur[3] = q[2].y;
            g_nbox_a = q[0].c >> 24;
        }
        /* (the Help line and the bottom line learn the game's places, and lay themselves out) */
        const vtx_t *lq = g_big_q ? g_big_q : q;
        if (g_help_scroll && help_letter(self, lq)) return D3D_OK;   /* (the network window shown or hidden) */
        if (g_help_scroll && bar_letter(self, lq)) return D3D_OK;    /* (the title screens' bottom line) */
        {   /* the Ballista scoreboard's crests and Petra: noted; the right crest moved to the score's end */
            vtx_t w[4]; memcpy(w, q, sizeof w);
            if (ballista_piece(w)) {
                struct saved s2 = before_draw(self);
                HRESULT hr2 = ORIG(DPUP_t, V_DPUP)(self, pt, count, w, stride);
                after_draw(self, s2);
                return hr2;
            }
        }
        if (!g_net_window) {
            if (in_nbox(q, 4) || net_arrow_piece(q)) return D3D_OK;   /* (its arrows: also when its box is not drawn) */
            vtx_t w[4]; memcpy(w, q, sizeof w);
            if (help_widen(w, 4)) {
                /* (a corner the game fades, its vertex alpha differing across it: the corners' faded copy, without
                 * the upright edges, as in the draws below) */
                IDirect3DBaseTexture8 *fd = NULL;
                if (g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].faded && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd)
                    for (int i = 1; i < 4 && !fd; i++) if ((w[i].c >> 24) != (w[0].c >> 24)) fd = (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].faded;
                struct saved s2 = before_draw(self);
                if (fd) ORIG(SetTex_t, V_SETTEX)(self, 0, fd);
                HRESULT hr2 = ORIG(DPUP_t, V_DPUP)(self, pt, count, w, stride);
                if (fd) ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
                after_draw(self, s2);
                return hr2;
            }
        }
    }
    /* The network arrows, one piece each: the game draws each as a head and a shaft (whose picture changes while data
     * moves). With the HD sheet bound, the head is drawn as xihdui's whole arrow (ui/net_arrow.py, in the sheet's unused
     * bottom rows) over both pieces' place and the shaft not at all; the game's dark rings are drawn over its rod, moving
     * smoothly where the game's go two texels at a time */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 && g_tex0 &&
        IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE && is_quad((const vtx_t *)data) && net_area(data)) {
        const vtx_t *q = data;
        D3DSURFACE_DESC td;
        float tw = fabsf(q[1].u - q[0].u) * 32, th = fabsf(q[2].v - q[0].v) * 32;
        int left = q[1].u < q[0].u;                     /* (the lower arrow, pointing left: its picture mirrored) */
        int shaft = tw > 8.5f && tw < 11.5f && th > 3.5f && th < 4.5f, head = tw > 11.5f && tw < 12.5f && th > 7.5f && th < 8.5f;
        if ((shaft || head) && q[1].x - q[0].x <= 16 && q[2].y - q[0].y <= 16 && net_arrow_piece(q) &&
            SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width == 32 && td.Height == 32) {
            /* the game's four shaft pictures each have their rings 2 texels further along (toward the head) than the
             * last, repeating every 8. Each change moves where the rings should be on by that much, over the time the
             * last ones took; what is drawn (at) follows that with a short lag, so uneven changes never show as a jump, and
             * it rests when the game's do. At a quarter of the game's pace: the game goes a whole cycle in four frames
             * (seen in game, 2026-11-25), which only strobes */
            static float last_v[2], step_ms[2] = { 100, 100 }, groove[2] = { 7, 7 }, mid[2] = { 7, 7 }, at[2] = { 7, 7 };
            static DWORD moved[2]; static double drawn[2];
            double nowd = now_ms();                      /* (to the millisecond: GetTickCount steps in 16 ms) */
            DWORD now = (DWORD)nowd;
            if (shaft) {
                float v = fminf(q[0].v, q[2].v) * 32;
                if (fabsf(v - last_v[left]) > 0.1f) {
                    float dt = (float)(now - moved[left]);
                    if (dt > 2 && dt < 1000) step_ms[left] = step_ms[left] * 0.7f + dt * 0.3f;
                    int first = !moved[left];
                    last_v[left] = v; moved[left] = now;
                    int k = (int)floorf((v - 4) / 6 + 0.5f) & 3;   /* rows 4, 10, 16, 22: rings at 7, 1, 3, 5 */
                    static const float gc[4] = { 7, 1, 3, 5 };
                    static float seen[2];
                    if (first) groove[left] = gc[k];
                    else groove[left] += fmodf(gc[k] - seen[left] + 8, 8) * 0.25f;   /* (not wrapped: never backward) */
                    seen[left] = gc[k];
                    if (first) { mid[left] = at[left] = groove[left]; moved[left] = now - 1000; }   /* (found where it is, not moving) */
                    if (groove[left] > 8000) { groove[left] -= 8000; mid[left] -= 8000; at[left] -= 8000; }
                }
                return D3D_OK;
            }
            float fa = net_alpha();
            if (!net_shown() || !g_net_arrows || fa <= 0) return D3D_OK;
            float hw = q[1].x - q[0].x, X0 = left ? q[0].x : q[0].x - 0.75f * hw, X1 = left ? q[1].x + 0.75f * hw : q[1].x;
            float Y0 = q[0].y, Y1 = q[2].y, W = X1 - X0, H = Y1 - Y0;
            vtx_t c[12 + 18];
            vtx_t *hd = c + 12;                                      /* (the head: a strip of 8 pieces) */
            float tx = W / 21, ty = H / 8;                           /* (a texel of the game's, in its units) */
            /* (with a texel round it: its outline. The rod and the head meet at the head's back: the game has a darker head
             * too (0.71 as bright, its shaft the same) and, while data moves, goes between the two on nearly every frame,
             * which only flickers. Ours is as bright as the game's while that stays; while data moves, its light and dark
             * run along the head as a soft wave with the rings, dark where a ring would be) */
            static float bright[2], wave[2];
            float cut = 9.6f;
            for (int i = 0; i < 4; i++) {
                float along = (i & 1) ^ left ? cut : -1;
                c[i] = q[i];
                c[i].x = left ? X1 - along * tx : X0 + along * tx; c[i].y = i & 2 ? Y1 + ty : Y0 - ty;
                c[i].u = (1 + (along + 1) * 14 / 23) / 32; c[i].v = (i & 2 ? 31.5f : 26.5f) / 32;
            }
            int n = 4;
            float since = (float)(now - moved[left]), dt = (float)(nowd - drawn[left]), want = groove[left];
            drawn[left] = nowd;
            float lit = fminf(q[0].v, q[2].v) * 32 > 11 ? 0.71f : 1;
            if (dt > 500 || dt < 0 || !bright[left]) { bright[left] = lit; wave[left] = 0; }
            else {
                bright[left] += (lit - bright[left]) * (1 - expf(-dt / 150));
                wave[left] += ((since < step_ms[left] * 2.5f + 50 ? 1 : 0) - wave[left]) * (1 - expf(-dt / 150));
            }
            want -= 0.5f * fmaxf(1 - since / step_ms[left], 0);          /* (from the step before to this one: never ahead of the game, so never back) */
            if (dt > 500 || dt < 0 || fabsf(want - at[left]) > 12) mid[left] = at[left] = want;
            else {                                                   /* (twice: its speed never jumps either) */
                float k = 1 - expf(-dt / fmaxf(step_ms[left], 80));
                mid[left] += (want - mid[left]) * k; at[left] += (mid[left] - at[left]) * k;
            }
            for (int i = 0; i < 18; i++) {                           /* (left to right on the screen, its foot before its top) */
                float along = left ? 22 - (i >> 1) * (22 - cut) / 8 : cut + (i >> 1) * (22 - cut) / 8;
                float b = bright[left] + (0.855f - 0.145f * cosf((along - at[left]) * 0.785398f) - bright[left]) * wave[left];
                DWORD k = (DWORD)(b * 256 + 0.5f), top = i & 1;
                hd[i] = q[top ? 0 : 2];
                hd[i].x = left ? X1 - along * tx : X0 + along * tx; hd[i].y = top ? Y0 - ty : Y1 + ty;
                hd[i].u = (1 + (along + 1) * 14 / 23) / 32; hd[i].v = (top ? 26.5f : 31.5f) / 32;
                hd[i].c = (hd[i].c & 0xff000000) | ((hd[i].c >> 16 & 255) * k >> 8) << 16 | ((hd[i].c >> 8 & 255) * k >> 8) << 8 | (hd[i].c & 255) * k >> 8;
            }
            for (float p = fmodf(at[left] + 16, 8) - 8; p < 12 && n < 12; p += 8) {
                float a0 = fmaxf(p - 2, 0.35f), a1 = fminf(p + 2, 9.6f);   /* (along the rod: from its end to the head) */
                if (a1 - a0 < 0.05f) continue;
                for (int i = 0; i < 4; i++) {
                    vtx_t *r = &c[n + i];
                    float along = (i & 1) ^ left ? a1 : a0;
                    *r = q[i];
                    r->x = left ? X1 - along * tx : X0 + along * tx; r->y = Y0 + (i & 2 ? 6 : 2) * ty;
                    r->u = (along - p + 2.5f) / 32; r->v = (i & 2 ? 3.5f : 0.5f) / 32;
                    r->c = q[i].c & 0xff000000;
                }
                n += 4;
            }
            if (!net_shown() || net_moving()) {
                float ax, ay, wx, wy;
                net_seen(X0, X1, Y0, Y1);
                if (!net_place(&ax, &ay, &wx, &wy)) { ax = wx = X0; ay = wy = Y0; }
                for (int i = 0; i < 30; i++) if (i < n || i >= 12) { c[i].x = wx + (c[i].x - ax) * g_net_size; c[i].y = wy + (c[i].y - ay) * g_net_size; }
            }
            if (fa < 1) for (int i = 0; i < 30; i++) if (i < n || i >= 12) fade_c(&c[i].c, fa);
            HRESULT hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
            ORIG(DPUP_t, V_DPUP)(self, pt, 16, hd, stride);
            for (int i = 4; i < n; i += 4) ORIG(DPUP_t, V_DPUP)(self, pt, count, c + i, stride);
            return hr;
        }
    }
    /* The map's markers: the game turns the player's marker to where they face, its ball (the stem) with it. A ball
     * (the markers sheet's top row, the red one under it, the small red dot) is drawn upright, as big and where the
     * game's is, so its light is always from the upper left; the point still turns. */
    if (pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 && g_repl[g_bound_repl].bars == 4) {
        const vtx_t *q = data;
        float u0 = 64, u1 = 0, v0 = 64, v1 = 0;
        for (int i = 0; i < 4; i++) {
            u0 = fminf(u0, q[i].u * 64); u1 = fmaxf(u1, q[i].u * 64); v0 = fminf(v0, q[i].v * 64); v1 = fmaxf(v1, q[i].v * 64);
        }
        int ball = (v1 <= 16.01f) || (u0 >= 31.99f && v0 >= 15.99f && v1 <= 32.01f);
        if (ball && !is_quad(q)) {
            float cx = 0, cy = 0;
            for (int i = 0; i < 4; i++) { cx += q[i].x / 4; cy += q[i].y / 4; }
            float hw = hypotf(q[1].x - q[0].x, q[1].y - q[0].y) / 2, hh = hypotf(q[2].x - q[0].x, q[2].y - q[0].y) / 2;
            vtx_t c[4]; memcpy(c, q, sizeof c);
            for (int i = 0; i < 4; i++) {   /* (each corner where its texel corner is: left for the least u, top for the least v;
                                             * its texels a quarter texel in, or the next picture's edge shows along it) */
                int r = q[i].u * 64 > (u0 + u1) / 2, b = q[i].v * 64 > (v0 + v1) / 2;
                c[i].x = cx + (r ? hw : -hw); c[i].y = cy + (b ? hh : -hh);
                c[i].u = (r ? u1 - 0.25f : u0 + 0.25f) / 64; c[i].v = (b ? v1 - 0.25f : v0 + 0.25f) / 64;
            }
            return ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
        }
    }
    /* The Records of Eminence's yellow "!": the game draws the green "!" orb (the small
     * icon sheet's cell 49,1-63,15) tinted 0x806141, then the parts sheet's yellow day ball (16,16-30,30) at alpha 0x61
     * over the same spot (capture 20261208_092445). In HD the green glass orb showed through a gold ball. Drawn
     * instead: a yellow glass orb of its own (ui/blender_orb.py, piece yellow: the icon sheet's other picture, all
     * of it on the drawn ball), untinted, and the ball over it left out (only right after the orb, at its place) */
    if (pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 && g_bound_repl < g_nrepl && is_quad((const vtx_t *)data)) {
        static float yo[2]; static unsigned yo_frame = ~0u;
        const vtx_t *q = data; const repl_t *r = &g_repl[g_bound_repl];
        float u0 = fminf(q[0].u, q[1].u), u1 = fmaxf(q[0].u, q[1].u), v0 = fminf(q[0].v, q[2].v), v1 = fmaxf(q[0].v, q[2].v);
        if (r->extra && r->w == 128 && r->h == 64 && g_bound0 == (IDirect3DBaseTexture8 *)r->hd && q[0].c == 0xc0806141 &&
            fabsf(u0 * 128 - 49) < 0.01f && fabsf(u1 * 128 - 63) < 0.01f && fabsf(v0 * 64 - 1) < 0.01f && fabsf(v1 * 64 - 15) < 0.01f) {
            vtx_t c[4]; memcpy(c, q, sizeof c);
            for (int i = 0; i < 4; i++) {           /* (the whole picture on the game's 14 texels: its ball the drawn ball's size) */
                c[i].u = q[i].u > (u0 + u1) / 2 ? 1.0f : 0.0f; c[i].v = q[i].v > (v0 + v1) / 2 ? 1.0f : 0.0f;
                c[i].c = (q[i].c & 0xff000000) | 0x808080;
            }
            yo[0] = q[0].x; yo[1] = q[0].y; yo_frame = g_frame;
            return draw_track(self, pt, count, c, stride);
        }
        if (yo_frame == g_frame && r->w == 64 && r->h == 64 && q[0].c == 0x61808080 && fabsf(q[0].x - yo[0]) < 0.5f && fabsf(q[0].y - yo[1]) < 0.5f &&
            fabsf(u0 * 64 - 16) < 0.01f && fabsf(u1 * 64 - 30) < 0.01f && fabsf(v0 * 64 - 16) < 0.01f && fabsf(v1 * 64 - 30) < 0.01f) {
            yo_frame = ~0u;
            return D3D_OK;
        }
    }
    /* The Target window's side wedges: the parts sheet's shaded flag (texels 40-60, 50-61) drawn about 10 wide and 44
     * tall (56 with the distance row): the sheet's other picture, made for that shape (ui\wedge.py), in its place. The
     * flag drawn at its own shape is the sheet's */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 &&
        !g_repl[g_bound_repl].bars && g_repl[g_bound_repl].extra && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64, v0 = fminf(q[0].v, q[2].v) * 64, v1 = fmaxf(q[0].v, q[2].v) * 64;
        if (fabsf(u0 - 40) < 0.01f && fabsf(u1 - 60) < 0.01f && fabsf(v0 - 50) < 0.01f && fabsf(v1 - 61) < 0.01f &&
            fabsf(q[2].y - q[0].y) > 3 * fabsf(q[1].x - q[0].x)) {
            vtx_t c[4]; memcpy(c, q, sizeof c);
            for (int i = 0; i < 4; i++) {            /* (the wedge is the picture's middle: U0-U1, V0-V1 in ui\wedge.py) */
                c[i].u = (c[i].u * 64 - 40) / 20 * 0.75f + 0.125f;
                c[i].v = (c[i].v * 64 - 50) / 11 * 0.875f + 0.0625f;
            }
            return draw_track(self, pt, count, c, stride);
        }
    }
    /* The triangles beside "Locked": the title screen's letters' sheet's submenu triangles (texels 243-253), tinted red, drawn
     * 10 by 12 unblended. In HD, a picture of their own (ui\locktri.py: the first of two cells of 16 by 16 texels, the 10 by 12 at 3, 2 in it; the left
     * one is the right one mirrored), blended, so its edges are smooth. The menus' own are the sheet's */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 &&
        g_repl[g_bound_repl].text == SET_MACRO && g_repl[g_bound_repl].extra && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float u0 = fminf(q[0].u, q[1].u) * 256, u1 = fmaxf(q[0].u, q[1].u) * 256, v0 = fminf(q[0].v, q[2].v) * 256, v1 = fmaxf(q[0].v, q[2].v) * 256;
        int right = fabsf(v0 - 95) < 0.01f && fabsf(v1 - 107) < 0.01f, left = fabsf(v0 - 82) < 0.01f && fabsf(v1 - 94) < 0.01f;
        DWORD c = q[0].c;
        if ((right || left) && fabsf(u0 - 243) < 0.01f && fabsf(u1 - 253) < 0.01f && ((c >> 16) & 255) > 2 * ((c >> 8) & 255) && !rs(self, D3DRS_ALPHABLENDENABLE)) {
            vtx_t e[4]; memcpy(e, q, sizeof e);
            float kx = (q[1].x - q[0].x) / 10, ky = (q[2].y - q[0].y) / 12;
            for (int i = 0; i < 4; i++) {
                int r = i & 1, b = i >> 1;
                e[i].x += (r ? 3 : -3) * kx; e[i].y += (b ? 2 : -2) * ky;
                e[i].u = (r ^ left) ? 0.5f : 0.0f; e[i].v = b ? 1.0f : 0.0f;
            }
            blend_t was = blend_set(self, D3DBLEND_INVSRCALPHA);
            HRESULT hr = draw_track(self, pt, count, e, stride);
            blend_put(self, was);
            return hr;
        }
    }
    /* that triangle (moved above, after "Storage Options"): its own picture, as a letter of the words (ui\tabtri.py: the second of two
     * cells of 16x16 texels, the game's 10x12 at 3, 2), drawn blended, its edge soft (the game draws its own unblended) */
    if (so_tri && g_bound_repl >= 0 && g_repl[g_bound_repl].extra) {
        vtx_t e[4]; memcpy(e, sotri, sizeof e);
        float kx = (e[1].x - e[0].x) / 10, ky = (e[2].y - e[0].y) / 12;
        for (int i = 0; i < 4; i++) {
            int r = i & 1, b = i >> 1;
            e[i].x += (r ? 3 : -3) * kx; e[i].y += (b ? 2 : -2) * ky;
            e[i].u = r ? 1.0f : 0.5f; e[i].v = b ? 1.0f : 0;
        }
        blend_t was = blend_set(self, D3DBLEND_INVSRCALPHA);
        HRESULT hr = draw_track(self, pt, count, e, stride);
        blend_put(self, was);
        return hr;
    }
    /* The scroll bar (the scroll sheet): its ball and the thumb's ends HD; its track (texels 56-64, all its length) and
     * the thumb the game draws from it (58-64), the game's glass smoothed (the sheet's other picture) */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 &&
        g_repl[g_bound_repl].bars == 2 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64;
        /* its track and the thumb drawn from it: the game's glass, smoothed (as the bars') */
        if (fabsf(u1 - 64) < 0.01f && (fabsf(u0 - 56) < 0.01f || fabsf(u0 - 58) < 0.01f))
            return draw_track(self, pt, count, data, stride);
    }
    /* The bars' value fill: the game draws it shorter than its track (the dim full-height piece the caps end), and
     * not always in the same place against it: a texel inside it top and bottom in the party list, flush with its top
     * and a pixel left of it in battle, a pixel right of it on the party's MP bar. In HD the fill is a cylinder lit as
     * the caps are, drawn on its track from its left end (its length the game's), a texel inside the track top and
     * bottom, in the game's glass tube (its track, the game's rows smoothed along it).
     * The track is drawn after the fill, so it is last frame's (bars do not move between frames); a fill with no
     * track near it is drawn as the game draws it. */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound_repl >= 0 &&
        g_repl[g_bound_repl].bars == 1 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        float v0 = fminf(q[0].v, q[2].v) * 64, v1 = fmaxf(q[0].v, q[2].v) * 64;
        float u0 = fminf(q[0].u, q[1].u) * 64, u1 = fmaxf(q[0].u, q[1].u) * 64;
        /* the red "-" of a Cancel or Drop button (whole: an underline is drawn of its pieces): from the sheet's other picture */
        if (g_repl[g_bound_repl].extra && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd && fabsf(u0 - 9) < 0.01f && fabsf(u1 - 19) < 0.01f &&
            fabsf(v0 - 22) < 0.01f && fabsf(v1 - 25) < 0.01f && fabsf(q[1].x - q[0].x - 10) < 0.1f && fabsf(q[2].y - q[0].y - 3) < 0.1f)
            return draw_track(self, pt, count, data, stride);
        /* a square button (its face, 32 by 32): noted, for its label */
        if (fabsf(u0 - 32) < 0.01f && fabsf(u1 - 64) < 0.01f && fabsf(v0 - 32) < 0.01f && fabsf(v1 - 64) < 0.01f && fabsf(q[1].x - q[0].x - 32) < 0.1f && fabsf(q[2].y - q[0].y - 32) < 0.1f) {
            g_sqb[g_nsqb++ & 15] = (spot_t){ q[0].x, q[0].y, g_frame };
        }
        /* the gil coin (beside "Current Gil", in the trade box beside its amount, ...): the Gil item's icon, in its place on the
         * sheet's other picture, its edge soft (the game draws its coin unblended) */
        if (g_repl[g_bound_repl].extra && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd && fabsf(u0 - 32) < 0.01f && fabsf(u1 - 48) < 0.01f &&
            fabsf(v0 - 16) < 0.01f && fabsf(v1 - 32) < 0.01f) {
            blend_t was = blend_set(self, D3DBLEND_INVSRCALPHA);
            HRESULT hr2 = draw_track(self, pt, count, data, stride);
            blend_put(self, was);
            return hr2;
        }
        int main = fabsf(v0 - 1) < 0.01f && fabsf(v1 - 7) < 0.01f, mp = fabsf(v0 - 10) < 0.01f && fabsf(v1 - 14) < 0.01f;
        /* the caps: the game draws the big ones with blending off (their soft edge drawn hard) and the MP bar's added
         * onto what is behind (washed out, pale); drawn blended as the rest of the menus are, both are solid gold
         * with a smooth edge */
        int cap = (fabsf(v0 - 8) < 0.01f && fabsf(v1 - 16) < 0.01f && u1 <= 8.01f) ||
                  (fabsf(v0 - 9) < 0.01f && fabsf(v1 - 15) < 0.01f && (u1 <= 12.01f || u0 >= 59.99f));
        if (cap && fabsf(v0 - 8) < 0.01f && u0 >= 3.99f) {   /* (a right cap: where it starts, for the track after it) */
            g_rcaps[g_nrcap & 15][0] = fminf(q[0].x, q[1].x); g_rcaps[g_nrcap & 15][1] = q[0].y; g_rcap_frame[g_nrcap & 15] = g_frame; g_nrcap++;
        }
        if (cap) {
            /* (their alpha the picture's alone: the game draws them unblended, so their vertex alpha never showed (the
             * status window's EXP bar has 0x48: blended by it, its caps were mostly see-through) */
            DWORD aop = 0, aa1 = 0;
            IDirect3DDevice8_GetTextureStageState(self, 0, D3DTSS_ALPHAOP, &aop); IDirect3DDevice8_GetTextureStageState(self, 0, D3DTSS_ALPHAARG1, &aa1);
            int solo = !rs(self, D3DRS_ALPHABLENDENABLE);
            if (solo) { ORIG(SetTSS_t, V_SETTSS)(self, 0, D3DTSS_ALPHAOP, D3DTOP_SELECTARG1); ORIG(SetTSS_t, V_SETTSS)(self, 0, D3DTSS_ALPHAARG1, D3DTA_TEXTURE); }
            blend_t was = blend_set(self, D3DBLEND_INVSRCALPHA);
            struct saved s2 = before_draw(self);
            HRESULT hr2 = ORIG(DPUP_t, V_DPUP)(self, pt, count, data, stride);
            after_draw(self, s2);
            blend_put(self, was);
            if (solo) { ORIG(SetTSS_t, V_SETTSS)(self, 0, D3DTSS_ALPHAOP, aop); ORIG(SetTSS_t, V_SETTSS)(self, 0, D3DTSS_ALPHAARG1, aa1); }
            return hr2;
        }
        /* the character list's selected bar: its coloured highlight drawn from the track's rows, a pixel up and left
         * of the grey track drawn before it (the bar seemed to jump up when chosen): drawn on the track */
        if (fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f) {
            float x0 = fminf(q[0].x, q[1].x), y0 = q[0].y, w = fabsf(q[1].x - q[0].x), h = q[2].y - q[0].y;
            if ((q[0].c & 0xffffff) == 0x808080 && (q[0].c >> 24) < 0x60) {
                float *b = g_bbase[g_nbbase & 15]; b[0] = x0; b[1] = y0; b[2] = w; b[3] = h; g_bbase_frame[g_nbbase & 15] = g_frame; g_nbbase++;
            } else if ((q[0].c & 0xffffff) != 0x808080) {
                for (int i = 0; i < 16; i++) {
                    const float *b = g_bbase[i];
                    if (g_bbase_frame[i] != g_frame || fabsf(b[0] - (x0 + 1)) > 0.01f || fabsf(b[1] - (y0 + 1)) > 0.01f ||
                        fabsf(b[2] - w) > 0.01f || fabsf(b[3] - h) > 0.01f) continue;
                    static vtx_t c[4]; memcpy(c, q, sizeof c);
                    for (int j = 0; j < 4; j++) { c[j].x += 1; c[j].y += 1; }
                    data = c; q = c;
                    g_hl[0] = b[0]; g_hl[1] = b[1]; g_hl[2] = b[0] + b[2]; g_hl[3] = b[1] + b[3]; g_hl_frame = g_frame;
                    break;
                }
            }
        }
        /* the character list's bars: their track is added again after the caps, a pixel into the right one (a bright
         * sliver down the ball's left edge): ended where that cap begins */
        if (fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f && (q[0].c >> 24) < 0x60) {
            float x1 = fmaxf(q[0].x, q[1].x);
            for (int i = 0; i < 16; i++) {
                if (g_rcap_frame[i] != g_frame || fabsf(g_rcaps[i][1] - q[0].y) > 0.5f) continue;
                float cx = g_rcaps[i][0];
                if (x1 > cx + 0.01f && x1 - cx <= 1.5f) {
                    static vtx_t c[4]; memcpy(c, q, sizeof c);
                    float x0 = fminf(q[0].x, q[1].x);
                    for (int j = 0; j < 4; j++) if (c[j].x > cx) { c[j].u = c[j].u + (q[j ^ 1].u - c[j].u) * (c[j].x - cx) / (x1 - x0); c[j].x = cx; }
                    data = c; q = c;
                    break;
                }
            }
        }
        /* a track: the whole height of the fill (rows 0-8) or of the MP bar (9-15, its middle), remembered */
        /* (only the dim track, drawn at about 0x31: a selected slider has a highlight from the same rows over it, a
         * pixel up and left, and the fill taken to that one now and the track the next shimmered) */
        DWORD qa = q[0].c >> 24;
        int track = qa >= 0x10 && qa < 0x60 &&
                    ((fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f) || (fabsf(v0 - 9) < 0.01f && fabsf(v1 - 15) < 0.01f && u0 >= 11.99f && u1 <= 60.01f));
        if (track) {
            bar_track_t *k = &g_tracks[g_ntrack++ & (NTRACK - 1)];
            k->x0 = q[0].x; k->y0 = q[0].y; k->x1 = q[1].x; k->y1 = q[2].y; k->frame = g_frame; k->mp = v0 > 4;
        }
        /* the track's rows (the bars' glass tube, a selected slider's highlight over it, the character list's bars at
         * twice their height, the party's MP bar's middle): the game's glass, each row the game's all along the bar
         * (its texture's colour blotches, a haze and wavy edges at this size, smoothed away), from the sheet's other
         * picture (an HD tube, its walls stretched across the character list's bars as bands, was not the game's look) */
        if ((fabsf(v0) < 0.01f && fabsf(v1 - 8) < 0.01f) || (fabsf(v0 - 9) < 0.01f && fabsf(v1 - 15) < 0.01f && u0 >= 11.99f && u1 <= 60.01f))
            return draw_track(self, pt, count, data, stride);
        if (main || mp) {
            const bar_track_t *best = NULL; float bd = 1e9f;   /* (the nearest: the same every frame) */
            for (int i = 0; i < NTRACK; i++) {
                const bar_track_t *k = &g_tracks[i];
                if (k->frame + 1 < g_frame || k->frame > g_frame || k->mp != mp) continue;
                if (fabsf(k->x0 - q[0].x) <= 1.5f && q[0].y >= k->y0 - 0.5f && q[2].y <= k->y1 + 0.5f && q[1].x <= k->x1 + 1.5f) {
                    float dd = fabsf(k->x0 - q[0].x) + fabsf((k->y0 + k->y1) - (q[0].y + q[2].y)) * 0.5f;
                    if (dd < bd) { bd = dd; best = k; }
                }
            }
            if (best) {
                vtx_t c[4]; memcpy(c, q, sizeof c);
                float len = q[1].x - q[0].x;
                /* (a texel inside the track top and bottom, its rows the game's, so the track's glass wall shows round
                 * it as the game's does: the main bars' track is 8 texels, the party's MP bar's 6) */
                float in = (best->y1 - best->y0) / (main ? 8 : 6);
                for (int i = 0; i < 4; i++) {
                    int top = i < 2, right = i & 1;
                    c[i].x = right ? best->x0 + fminf(len, best->x1 - best->x0) : best->x0;
                    c[i].y = top ? best->y0 + in : best->y1 - in;
                    c[i].v = (top ? v0 : v1) / 64;
                }
                struct saved s2 = before_draw(self);
                HRESULT hr2 = ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
                after_draw(self, s2);
                return hr2;
            }
        }
    }
    if (g_canvas_pass && (!net_shown() || net_moving() || g_net_fade) && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) &&
        !g_swapped && g_tex0 && IDirect3DBaseTexture8_GetType(g_tex0) == D3DRTYPE_TEXTURE) {
        const vtx_t *q = data;
        D3DSURFACE_DESC td;
        float ax, ay, wx, wy;
        if (is_quad(q) && q[1].x - q[0].x <= 16 && q[2].y - q[0].y <= 16 && net_area(q) &&
            (net_inside(q[0].x, q[0].y, q[1].x, q[2].y, 5.5f) || net_arrow_piece(q)) &&
            SUCCEEDED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)g_tex0, 0, &td)) && td.Width <= 64 && td.Height <= 64) {
            if (!net_shown() || !g_net_arrows || net_alpha() <= 0) return D3D_OK;
            net_seen(q[0].x, q[1].x, q[0].y, q[2].y);    /* shown: part of what is centred */
            if (!net_moving() || !net_place(&ax, &ay, &wx, &wy)) { ax = wx = q[0].x; ay = wy = q[0].y; }   /* (at their own size: where the game put them) */
            vtx_t c[4];
            for (int i = 0; i < 4; i++) { c[i] = q[i]; c[i].x = wx + (q[i].x - ax) * g_net_size; c[i].y = wy + (q[i].y - ay) * g_net_size; }
            return ORIG(DPUP_t, V_DPUP)(self, pt, count, c, stride);
        }
    }
    struct saved s = before_draw(self);
    uint8_t copy[64 * 32];
    UINT nv = nverts(pt, count);
    fvf = 0;
    if (s.active && g_on_top == 1 && !g_canvas_pass && nv && nv <= 64 && stride >= 16 && stride <= 32 &&
        SUCCEEDED(IDirect3DDevice8_GetVertexShader(self, &fvf)) && (fvf & D3DFVF_POSITION_MASK) == D3DFVF_XYZRHW) {
        memcpy(copy, data, nv * stride);
        if (nudge(self, copy, nv, stride)) { data = copy; g_stats_nudged++; }
    }
    /* smoothed art whose texture coordinates stay inside the texture (pieces of a button, joined end to end) is
     * clamped: wrapped, the smoothing at its edge would take in the far side's transparent texels (a dark seam) */
    DWORD au = 0, av = 0; int clamp = 0;
    if (s.repl && stride == sizeof(vtx_t) && nv && nv <= 64 && SUCCEEDED(IDirect3DDevice8_GetVertexShader(self, &fvf)) && fvf == (D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1)) {
        const vtx_t *q = data; clamp = 1;
        for (UINT i = 0; i < nv && clamp; i++) if (q[i].u < -0.001f || q[i].u > 1.001f || q[i].v < -0.001f || q[i].v > 1.001f) clamp = 0;
        if (clamp) {
            au = tss(self, D3DTSS_ADDRESSU); av = tss(self, D3DTSS_ADDRESSV);
            g_own++;
            IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSU, D3DTADDRESS_CLAMP);
            IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSV, D3DTADDRESS_CLAMP);
            g_own--;
        }
    }
    if (s.repl && g_canvas_pass && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_TABS && pt == D3DPT_TRIANGLESTRIP &&
        count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) && ((const vtx_t *)data)[0].v < 0.01f) note_tab(data);
    /* a tab is drawn unblended, all of it that is not clear whole (alpha over 0): its picture's soft edge came out as dark
     * steps. Blended, its inside (opaque) the same and its edge smooth. */
    int tab_blend = s.repl && g_canvas_pass && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_TABS && !rs(self, D3DRS_ALPHABLENDENABLE);
    blend_t tb = { 0 };
    if (tab_blend) tb = blend_set(self, D3DBLEND_INVSRCALPHA);
    vtx_t lg[4];
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) && title_shape(data, lg)) data = lg;
    /* a square picture of 28 to 40 in the menus, not a letter (an icon: the Friend List's online status ...): noted, for a label under it */
    if (g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_tex0 && g_text_set < 0 && !g_nrun && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data; float w = q[1].x - q[0].x, h = q[2].y - q[0].y;
        if (w >= 28 && w <= 40 && fabsf(w - h) < 1) { float *ic = g_icon[g_nicon++ & 31]; ic[0] = (q[0].x + q[1].x) * 0.5f; ic[1] = q[2].y; ic[2] = w; ic[3] = (float)g_frame; }
    }
    vtx_t bm[4];
    if (g_canvas_pass && s.repl && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_BANNER && pt == D3DPT_TRIANGLESTRIP &&
        count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) && banner_move(data, bm)) data = bm;
    /* A button's body added onto its shadow (the title and character screens, Config, Yes and No): the game draws the pill
     * black, blended, a few pixels down and right, then the pill itself added (SRCALPHA, ONE). Over the shadow that is the
     * pill's colour; along its top and left edge, where the shadow is not, it is added to the scene behind: a light,
     * see-through rim, brighter over a bright background (the PS2's menu has none). With the shading even, such a body is
     * drawn blended instead: over the shadow (opaque black) the same, its edge as a disabled button's. As portfix does
     * (github.com/voetre/portfix, docs/TECHNICAL.md "Menu button rims"): a body is the shadow's size (a pixel and a half or
     * a tenth of its height less: the Config window's), from the same corner of its texture, the shadow down and right of
     * it by a quarter of its height at most. With portfix's own fix loaded too it is the same either way round: drawn
     * before it, portfix finds the body blended already and leaves it; after it, so does this. */
    int rim_body = 0, soft_sh = 0;
    if (g_pill_under && g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && g_bound0 && is_quad((const vtx_t *)data) &&
        rs(self, D3DRS_ALPHABLENDENABLE) && rs(self, D3DRS_SRCBLEND) == D3DBLEND_SRCALPHA) {
        const vtx_t *q = data; DWORD dst = rs(self, D3DRS_DESTBLEND), c = q[0].c;
        float x0 = fminf(q[0].x, q[1].x), x1 = fmaxf(q[0].x, q[1].x), y0 = fminf(q[0].y, q[2].y), y1 = fmaxf(q[0].y, q[2].y);
        float u0 = fminf(q[0].u, q[1].u), u1 = fmaxf(q[0].u, q[1].u), v0 = fminf(q[0].v, q[2].v), v1 = fmaxf(q[0].v, q[2].v);
        int black = ((c >> 16) & 255) <= 0x10 && ((c >> 8) & 255) <= 0x10 && (c & 255) <= 0x10;
        DWORD op = rs(self, D3DRS_BLENDOP);
        /* (a submenu triangle: the icon sheet's cells 243-253 by 95-107, or 82-94 for the one pointing left, untinted; the
         * software keyboard's icons (key_icon) are shadowed the same way. The quantity and price boxes' arrows
         * are those cells too, tinted pink (0x804141): they keep the game's look, muted and see-through) */
        int tri = g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].w == 256 && fabsf(u0 * 256 - 243) < 0.6f &&
                  fabsf(u1 * 256 - 253) < 0.6f && (fabsf(v0 * 256 - 95) < 0.6f || fabsf(v0 * 256 - 82) < 0.6f) && (c & 0xffffff) == 0x808080;
        tri = tri || (g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].text == SET_MACRO && (c & 0xffffff) == 0x808080 && key_icon(u0, v0, u1, v1));
        if ((dst == D3DBLEND_INVSRCALPHA && black) || (dst == D3DBLEND_ONE && op == D3DBLENDOP_REVSUBTRACT && tri)) {
            rimshadow_t *r = &g_rimsh[g_nrimsh++ & 31];
            *r = (rimshadow_t){ g_bound0, g_frame, x0, y0, x1, y1, u0, v0, u1, v1, op == D3DBLENDOP_REVSUBTRACT };
            soft_sh = op == D3DBLENDOP_REVSUBTRACT;   /* (a submenu triangle's shadow: soft, as the labels' are) */
        } else if (dst == D3DBLEND_ONE && !black && op != D3DBLENDOP_REVSUBTRACT) {
            float w = x1 - x0, h = y1 - y0, crop = fmaxf(1.5f, h * 0.1f);
            for (int i = 0; i < 32 && i < (int)g_nrimsh && !rim_body; i++) {
                const rimshadow_t *r = &g_rimsh[i];
                float dx = r->x0 - x0, dy = r->y0 - y0;
                rim_body = r->frame == g_frame && r->tex == g_bound0 && fabsf(r->x1 - r->x0 - w) <= crop && fabsf(r->y1 - r->y0 - h) <= crop &&
                           /* (its shadow 2 of the game's pixels right and down: a quarter of a full piece's height, more of a
                            * piece drawn a texel row shorter, the middle of "Back to Home Point" (15 of 16): 0.3;
                            * of a key's icon, 6 tall, a third) */
                           dx > 0 && dy > 0 && dx <= h * (r->sub ? 0.4f : 0.3f) && dy <= h * (r->sub ? 0.4f : 0.3f) && fabsf(r->u0 - u0) < 1e-3f && fabsf(r->v0 - v0) < 1e-3f &&
                           fabsf(r->u1 - u1) < 0.05f && fabsf(r->v1 - v1) < 0.05f;
                if (rim_body && r->sub) rim_body = 2;
            }
        }
    }
    blend_t rb = { 0 };
    if (rim_body) rb = blend_set(self, D3DBLEND_INVSRCALPHA);
    /* A submenu's triangle (the white one at a button's right end) is drawn the same way, but its shadow is taken away
     * from the scene (REVSUBTRACT) rather than drawn black, and the triangle added over it at three quarters: the shadow
     * shows through it. With the shading even it is drawn over its shadow, solid as the button's letters are (its alpha
     * scaled so the game's 0xC0 is whole: a fading menu still fades). */
    vtx_t tri[4];
    if (rim_body == 2) {
        memcpy(tri, data, sizeof tri);
        for (int i = 0; i < 4; i++) { DWORD a = (tri[i].c >> 24) * 4 / 3; tri[i].c = (tri[i].c & 0xffffff) | ((a > 255 ? 255 : a) << 24); }
        data = tri;
    }
    /* A button's drop shadow: the game draws the pill first nearly black, 2 pixels down and right, then the pill
     * itself over it, not quite opaque: where the shadow is not under it (its top 2 pixels, its left 2) the pill
     * shows lighter, a sharp band. In HD the shadow copy also reaches up and left under the whole pill (the piece
     * that ends a pill on the left only), so the pill sits evenly on it; below and right it still shows. */
    vtx_t sh[4];
    if (clamp && g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data; DWORD c = q[0].c;     /* (a pill's shadow: noted, the pill 2 pixels up and left of it) */
        if (((c >> 16) & 255) <= 0x10 && ((c >> 8) & 255) <= 0x10 && (c & 255) <= 0x10 && (c >> 24) >= 0x40) {
            float d = 2.0f * (q[2].y - q[0].y) / 16.0f;
            note_pill(q[0].x - d, q[0].y - d, q[1].x - d, q[2].y - d);
        }
    }
    /* the title and character screens' buttons, with the shading even: their shadows noted, each button moved onto its own
     * (tsh_body, title.c), its letters with it (tsh_text, at the top) */
    int tbtn = g_pill_under && g_canvas_pass && pt == D3DPT_TRIANGLESTRIP && count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data) &&
               g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_TITLEBTN && rs(self, D3DRS_ALPHABLENDENABLE);
    vtx_t tbq[4];
    if (tbtn) {
        const vtx_t *q = data; DWORD c = q[0].c;
        if (((c >> 16) & 255) <= 0x10 && ((c >> 8) & 255) <= 0x10 && (c & 255) <= 0x10) tsh_note(q);
        else if (tsh_body(q, tbq)) data = tbq;
    }
    if (clamp && g_pill_under && !tbtn && pt == D3DPT_TRIANGLESTRIP && count == 2 && is_quad((const vtx_t *)data)) {
        const vtx_t *q = data;
        DWORD c = q[0].c;
        if (((c >> 16) & 255) <= 0x10 && ((c >> 8) & 255) <= 0x10 && (c & 255) <= 0x10 && (c >> 24) >= 0x40) {
            memcpy(sh, q, sizeof sh);
            float dy = 2.0f * (q[2].y - q[0].y) / 16.0f;     /* 2 canvas pixels for a 16-pixel-tall piece */
            sh[0].y -= dy; sh[1].y -= dy;
            if (q[0].u > 0.001f) { sh[0].x -= dy; sh[2].x -= dy; }
            data = sh;
        }
    }
    /* a replacement with a faded copy, drawn with vertex colours whose alpha differs across the quad: the copy */
    IDirect3DBaseTexture8 *faded = NULL;
    if (s.repl && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].faded && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd &&
        stride == sizeof(vtx_t) && nv >= 3 && nv <= 64) {
        const vtx_t *q = data;
        for (UINT i = 1; i < nv && !faded; i++) if ((q[i].c >> 24) != (q[0].c >> 24)) faded = (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].faded;
        if (faded) ORIG(SetTex_t, V_SETTEX)(self, 0, faded);
    }
    /* the map's player point: the arrow sheet's bottom left cell (texels 1-21, 41-64) tinted red (0x803141). The same
     * cell is a frame of the Wide Scan arrow, tinted blue: drawn here from the sheet's other picture, the point in the
     * ball's red (ui/hud.py maparrow_player), so the sheet's own can be the frame it is in the animation */
    IDirect3DBaseTexture8 *pointpic = NULL;
    if (!faded && s.repl && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].extra && g_repl[g_bound_repl].w == 64 &&
        g_repl[g_bound_repl].h == 64 && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd && stride == sizeof(vtx_t) && nv >= 4 && nv <= 6) {
        const vtx_t *q = data; float u0 = q[0].u, v0 = q[0].v;
        for (UINT i = 1; i < nv; i++) { u0 = fminf(u0, q[i].u); v0 = fminf(v0, q[i].v); }
        if ((q[0].c & 0xffffff) == 0x803141 && fabsf(u0 * 64 - 1) < 0.6f && fabsf(v0 * 64 - 41) < 0.6f)
            ORIG(SetTex_t, V_SETTEX)(self, 0, pointpic = (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].extra);
    }
    /* the quantity and price boxes' arrows: the submenu triangles' cells (243-253 by 82-94 and 95-107), tinted pink
     * (0x804141). The triangles' HD picture is one solid white, made for the menus' triangles; tinted, the arrows came out
     * solid bright pink where the game's are muted and see-through. A tinted one is drawn from the game's own cell */
    IDirect3DBaseTexture8 *gametri = NULL;
    if (!faded && !pointpic && s.repl && g_tex0 && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].w == 256 &&
        g_repl[g_bound_repl].h == 256 && g_bound0 == (IDirect3DBaseTexture8 *)g_repl[g_bound_repl].hd && stride == sizeof(vtx_t) && nv == 4 &&
        ((const vtx_t *)data)[0].c & 0xffffff && (((const vtx_t *)data)[0].c & 0xffffff) != 0x808080) {
        const vtx_t *q = data; float u0 = q[0].u, u1 = q[0].u, v0 = q[0].v;
        for (UINT i = 1; i < nv; i++) { u0 = fminf(u0, q[i].u); u1 = fmaxf(u1, q[i].u); v0 = fminf(v0, q[i].v); }
        if (fabsf(u0 * 256 - 243) < 0.6f && fabsf(u1 * 256 - 253) < 0.6f && (fabsf(v0 * 256 - 95) < 0.6f || fabsf(v0 * 256 - 82) < 0.6f))
            ORIG(SetTex_t, V_SETTEX)(self, 0, gametri = g_tex0);
    }
    /* a submenu triangle's shadow drawn soft as the button labels' shadows are: where the game puts it (2 of its pixels
     * right and down: the labels' shadows too), as faint black copies over a disc round there, blended over the button
     * (the game takes it away from the scene instead: over a solid shape its copies all add up, nearly black and grey) */
    HRESULT hr = D3D_OK;                         /* (set by every pass; the first always runs) */
    vtx_t bars[LIST_MAX][4]; int nbars = soft_sh || rim_body == 2 ? list_icon(data, soft_sh, bars) : 0;   /* (the keyboard's list icon: bars, not its texture) */
    if (soft_sh) {
        const float TR = 1.2f, TA = 0.022f;              /* (a disc 1.2 of the game's pixels round; each copy 0.022 opaque: judged beside the labels) */
        const vtx_t *q0 = data; float px = fabsf(q0[2].y - q0[0].y) / 12.0f;   /* (its cell: 12 of the game's pixels tall) */
        if (key_icon(fminf(q0[0].u, q0[1].u), fminf(q0[0].v, q0[2].v), fmaxf(q0[0].u, q0[1].u), fmaxf(q0[0].v, q0[2].v)))
            px = fabsf(q0[1].x - q0[0].x) / (fabsf(q0[1].u - q0[0].u) * 256);   /* (a key's icon, each its own height: a texel a pixel across) */
        float r = TR * px;
        DWORD fade = q0[0].c >> 24, a = (DWORD)(TA * 255 * fade / 0x31 + 0.5f);   /* (the game's 0x31: a menu fading fades it) */
        if (a > 255) a = 255;
        blend_t was = blend_set(self, D3DBLEND_INVSRCALPHA);
        g_own++; IDirect3DDevice8_SetRenderState(self, D3DRS_BLENDOP, D3DBLENDOP_ADD); g_own--;
        vtx_t sc[4];
        for (int j = -3; j <= 3; j++) for (int k = -3; k <= 3; k++) {
            float dx = k / 3.0f, dy = j / 3.0f;
            if (dx * dx + dy * dy > 1.0001f) continue;
            for (int b = 0; b < (nbars ? nbars : 1); b++) {
                memcpy(sc, nbars ? bars[b] : data, sizeof sc);
                for (int i = 0; i < 4; i++) { sc[i].x += dx * r; sc[i].y += dy * r; sc[i].c = a << 24; }
                hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, sc, stride);
            }
        }
        g_own++; IDirect3DDevice8_SetRenderState(self, D3DRS_BLENDOP, D3DBLENDOP_REVSUBTRACT); g_own--;
        blend_put(self, was);
    } else if (nbars) for (int b = 0; b < nbars; b++) hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, bars[b], stride);
    else hr = ORIG(DPUP_t, V_DPUP)(self, pt, count, data, stride);
    if (tab_blend) blend_put(self, tb);
    if (rim_body) blend_put(self, rb);
    if (faded || pointpic || gametri) ORIG(SetTex_t, V_SETTEX)(self, 0, g_bound0);
    if (g_canvas_pass && s.repl && g_bound_repl >= 0 && g_bound_repl < g_nrepl && g_repl[g_bound_repl].bars == BARS_BANNER && pt == D3DPT_TRIANGLESTRIP &&
        count == 2 && stride == sizeof(vtx_t) && is_quad((const vtx_t *)data)) more_banners(self, data);
    if (clamp) {
        g_own++;
        IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSU, au);
        IDirect3DDevice8_SetTextureStageState(self, 0, D3DTSS_ADDRESSV, av);
        g_own--;
    }
    after_draw(self, s);
    return hr;
}
static HRESULT __stdcall hk_DIPUP(IDirect3DDevice8 *self, D3DPRIMITIVETYPE pt, UINT minIdx, UINT numV, UINT count, const void *idx, D3DFORMAT ifmt, const void *data, UINT stride) {
    if (!g_active || g_soft || g_gone) return ORIG(DIPUP_t, V_DIPUP)(self, pt, minIdx, numV, count, idx, ifmt, data, stride);
    cap("D\n");
    FLUSH(self);
    log_draw(self, "DIPUP", pt, count, data ? (const uint8_t *)data + (size_t)minIdx * stride : NULL, stride, minIdx, numV);
    struct saved s = before_draw(self);
    HRESULT hr = ORIG(DIPUP_t, V_DIPUP)(self, pt, minIdx, numV, count, idx, ifmt, data, stride);
    after_draw(self, s);
    return hr;
}

static HRESULT __stdcall hk_EndScene(IDirect3DDevice8 *self) {
    if (!g_active || g_soft || g_gone) return ORIG(Scene_t, V_ENDSCENE)(self);
    cap("E\n"); FLUSH(self);
    if (defer_leaving(self, NULL)) defer_draw(self);      /* (in a small picture meanwhile: the scene goes on) */
    return ORIG(Scene_t, V_ENDSCENE)(self);
}
static HRESULT __stdcall hk_Clear(IDirect3DDevice8 *self, DWORD n, const D3DRECT *r, DWORD f, D3DCOLOR c, float z, DWORD st) {
    if (!g_active || g_soft || g_gone) return ORIG(Clear_t, V_CLEAR)(self, n, r, f, c, z, st);
    cap("C %lu %lu %08lx %g %lu\n", (unsigned long)n, (unsigned long)f, (unsigned long)c, z, (unsigned long)st);
    FLUSH(self); return ORIG(Clear_t, V_CLEAR)(self, n, r, f, c, z, st);
}
static HRESULT __stdcall hk_SetTransform(IDirect3DDevice8 *self, D3DTRANSFORMSTATETYPE t, const D3DMATRIX *m) {
    if (!g_active || g_soft || g_gone) return ORIG(SetXform_t, V_SETXFORM)(self, t, m);
    if (g_cap && m) { cap("X %d", (int)t); for (int i = 0; i < 16; i++) cap(" %g", ((const float *)m)[i]); cap("\n"); }
    FLUSH(self); return ORIG(SetXform_t, V_SETXFORM)(self, t, m);
}
static HRESULT __stdcall hk_SetViewport(IDirect3DDevice8 *self, const D3DVIEWPORT8 *vp) {
    if (!g_active || g_soft || g_gone) return ORIG(SetVP_t, V_SETVP)(self, vp);
    if (vp) cap("W %lu %lu %lu %lu %g %g\n", vp->X, vp->Y, vp->Width, vp->Height, vp->MinZ, vp->MaxZ);
    D3DVIEWPORT8 now;                                        /* (set to what it is already: the text goes on) */
    if (!(g_nrun && vp && SUCCEEDED(IDirect3DDevice8_GetViewport(self, &now)) && !memcmp(&now, vp, sizeof now))) FLUSH(self);
    return ORIG(SetVP_t, V_SETVP)(self, vp); }
/* state changes draw the collected name first, unless they set what is already set */
static HRESULT __stdcall hk_SetRenderState(IDirect3DDevice8 *self, D3DRENDERSTATETYPE st, DWORD v) {
    if (!g_active || g_soft || g_gone) return ORIG(SetRS_t, V_SETRS)(self, st, v);
    cap("R %d %lu\n", (int)st, (unsigned long)v);
    /* a held icon survives the font's alpha-test reference (it is drawn with its own later) */
    int keep = st == D3DRS_ALPHAREF && g_have_cand && !g_nrun;
    if (!keep && HELD() && !g_in_flush) {
        DWORD cur = rs(self, st);
        if (cur != v && !(g_nrun && pend_note('R', st, 0, cur, v))) {
            WHY("render state %d: %lu -> %lu", (int)st, (unsigned long)cur, (unsigned long)v);
            g_why = g_whybuf; sync(self);
        }
    }
    return ORIG(SetRS_t, V_SETRS)(self, st, v);
}
static HRESULT __stdcall hk_SetTextureStageState(IDirect3DDevice8 *self, DWORD stage, D3DTEXTURESTAGESTATETYPE t, DWORD v) {
    if (!g_active || g_soft || g_gone) return ORIG(SetTSS_t, V_SETTSS)(self, stage, t, v);
    cap("S %lu %d %lu\n", (unsigned long)stage, (int)t, (unsigned long)v);
    if (HELD() && !g_in_flush) {
        DWORD cur = 0; IDirect3DDevice8_GetTextureStageState(self, stage, t, &cur);
        if (cur != v && !(g_nrun && stage == 0 && pend_note('S', stage, t, cur, v))) {
            WHY("stage %lu state %d: %lu -> %lu", (unsigned long)stage, (int)t, (unsigned long)cur, (unsigned long)v); g_why = g_whybuf; sync(self);
        }
    }
    return ORIG(SetTSS_t, V_SETTSS)(self, stage, t, v);
}
typedef HRESULT(__stdcall *SetPS_t)(IDirect3DDevice8 *, DWORD);
static HRESULT __stdcall hk_SetPixelShader(IDirect3DDevice8 *self, DWORD h) {
    if (!g_active || g_soft || g_gone) return ORIG(SetPS_t, V_SETPS)(self, h);
    cap("P %lu\n", (unsigned long)h);
    DWORD now = ~0u;                                         /* (the same: VanaCore's damage numbers "always on top" set every state again
                                                              * before each digit, and a number came apart) */
    if (!(g_nrun && SUCCEEDED(IDirect3DDevice8_GetPixelShader(self, &now)) && now == h)) FLUSH(self);
    return ORIG(SetPS_t, V_SETPS)(self, h);
}
static HRESULT __stdcall hk_SetVertexShader(IDirect3DDevice8 *self, DWORD h) {
    if (!g_active || g_soft || g_gone) return ORIG(SetVS_t, V_SETVS)(self, h);
    cap("V %lu\n", (unsigned long)h);
    if (HELD() && !g_in_flush) {
        DWORD cur = 0; IDirect3DDevice8_GetVertexShader(self, &cur);
        if (cur != h && !(g_nrun && pend_note('V', 0, 0, cur, h))) {
            WHY("vertex format %#lx -> %#lx", (unsigned long)cur, (unsigned long)h); g_why = g_whybuf; sync(self);
        }
    }
    return ORIG(SetVS_t, V_SETVS)(self, h);
}
