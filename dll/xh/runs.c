/* a run of letters laid out: names in the scene, text on the menus (a piece of xh.c, included by it) */
/* The names the settings hide (Names shown: the addon sends the names of the players or NPCs to hide, or all), by
 * their text: a hash set of up to NHIDE / 2 names (a longer list: the rest shown) */
#define NHIDE 4096
static char g_hide[NHIDE][32];
static int g_hide_n, g_hide_all;
static uint32_t name_hash(const char *s) { uint32_t h = 2166136261u; while (*s) h = (h ^ (uint8_t)*s++) * 16777619u; return h; }
static int name_hidden(const char *s) {
    if (g_hide_all) return 1;
    if (!g_hide_n || !*s) return 0;
    for (uint32_t i = name_hash(s) & (NHIDE - 1); g_hide[i][0]; i = (i + 1) & (NHIDE - 1)) if (!strcmp(g_hide[i], s)) return 1;
    return 0;
}

/* An icon beside a name, its size: the name's (xh_style) times its own (1: the game's beside the game's name) */
static float g_icon_size = 1.0f;
/* An icon beside a name, as wide as its picture is for the height the game draws it at: its cell's width over its
 * height in its texture. With Ashita's Nameplate plugin the game draws them so already (the "?": its 32x32 cell at
 * 98x98); without it (Windower) the game stretches nameplates to the screen's 16:9, the "?" a third wider. The
 * width it is drawn at, or the game's when its texture cannot be measured. */
static float icon_width(IDirect3DBaseTexture8 *t, const vtx_t *q) {
    float gw = q[1].x - q[0].x, h = q[2].y - q[0].y;
    if (!t || IDirect3DBaseTexture8_GetType(t) != D3DRTYPE_TEXTURE || h <= 0) return gw;
    D3DSURFACE_DESC d;
    if (FAILED(IDirect3DTexture8_GetLevelDesc((IDirect3DTexture8 *)t, 0, &d))) return gw;
    float du = (q[1].u - q[0].u) * d.Width, dv = (q[2].v - q[0].v) * d.Height;
    if (du <= 0 || dv <= 0) return gw;
    return h * du / dv;
}
EXPORT void xh_iconsize(float size) { if (size > 0.1f && size < 10) g_icon_size = size; }

/* the run's glyph i a space between two words: a letter either side (not an icon beside a name, nor the spaces the game
 * pads numbers with: " 2", "155 ,000") */
static int word_letter(int i) {
    if (g_run[i].g < 0) return 0;
    unsigned cp = g_gl[g_run[i].g].cp;
    return g_gl[g_run[i].g].kind != K_SPACE && (cp >= 0xC0 || (cp < 128 && isalpha(cp)));
}
static int word_space(int i, int n) { return i > 0 && i + 1 < n && word_letter(i - 1) && word_letter(i + 1); }

/* A name or number in the scene: cells side by side, one scale; laid out again centred where the game put it.
 * Fills px (pens on screen), es/ey (scale, screen px per texel) and gd (glyph to draw); returns the baseline. */
static float layout_scene(int n, int ref, float *px, float *es, float *ey, int *gd) {
    const glyph_t *rg = &g_gl[g_run[ref].g];
    const vtx_t *rq = g_run[ref].v;
    int set = rg->set < STYLE_MENU ? rg->set : 0;
    int sqex = g_sqex[set];
    float tracking = g_tracking[set];
    int rr[4]; rect_of(rq, rr);               /* (its rectangle: the cell, or a row off it for a damage digit) */
    float sx = (rq[1].x - rq[0].x) / rr[2], sy = (rq[2].y - rq[0].y) / rr[3];
    float base = rq[0].y + (rg->cy - rr[1] + rg->base) * sy;     /* the game's baseline stays; a bigger name grows upward */
    if (g_true_shape) sx = sy;                /* (the game draws them a little narrow: about 6% at 16:9) */
    sx *= g_size[set]; sy *= g_size[set];
    float pen = 0, trail = 0, pens[MAXRUN];
    int prev = -1;
    for (int i = 0; i < n; i++) {
        const elem_t *e = &g_run[i];
        gd[i] = e->g; es[i] = sx; ey[i] = sy;
        if (e->g < 0) { pens[i] = pen; pen += (e->tex ? icon_width(e->tex, e->v) * g_size[set] * g_icon_size : e->v[1].x - e->v[0].x) / sx; prev = -1; trail = 0; continue; }
        const glyph_t *g = &g_gl[e->g];
        if (sqex) {                         /* Square Enix's cell widths, punctuation's too (centred in its cell) */
            if (g->kind == K_CELL) { pens[i] = pen + g->sq; pen += g->cw; }
            /* (a period, comma, apostrophe or hyphen from the small font: the game's cell, as wide as it draws it;
             * with the font's width and room either side, a name with one was wider than the game's, and centred,
             * its letters before it left of their cells and those after right: "Y u r u g u -Homurugu") */
            else if (g->kind == K_PUNCT) { pens[i] = pen + (g->cw - g->adv) * 0.5f; pen += g->cw; }
            else { pens[i] = pen; pen += g->cw; }
            continue;
        }
        /* (a space between two words takes no letter spacing of its own: with it, each step of spacing widened the gap twice as much as
         * the letters' (the letter before it has its own), "Eschan  Corse") */
        if (g->kind == K_SPACE) {
            int w = word_space(i, n); float t = w ? 0 : tracking;   /* (beside an icon, or among digits: kept) */
            pens[i] = pen; pen += g_space * (w ? WORD_SPACE : 1) + t; prev = -1; trail = t; continue;
        }
        if (prev >= 0) pen += kern((uint16_t)prev, g->cp);
        pens[i] = pen; pen += g->adv + tracking; prev = g->cp; trail = tracking;
    }
    float total = pen - trail;
    float start = (g_run[0].v[0].x + g_run[n - 1].v[1].x) * 0.5f - total * sx * 0.5f;
    for (int i = 0; i < n; i++) px[i] = start + pens[i] * sx;
    /* in Square Enix's spacing a hyphen between two letters ("Yurugu-Homurugu") sits in the middle of the room
     * between their ink, as the game's long dash fills it (placed as punctuation, it sat against the letter after) */
    const float k = 1.0f / g_R;
    for (int i = 1; sqex && i + 1 < n; i++) {
        if (gd[i] < 0 || gd[i - 1] < 0 || gd[i + 1] < 0 || g_gl[gd[i]].kind != K_PUNCT || g_gl[gd[i]].cp != '-') continue;
        const glyph_t *A = &g_gl[gd[i - 1]], *G = &g_gl[gd[i]], *B = &g_gl[gd[i + 1]];
        if (A->kind == K_SPACE || B->kind == K_SPACE) continue;
        float ar = px[i - 1] - A->ox * k * es[i - 1] + A->fs[2] * k * es[i - 1];      /* right of the one before */
        float bl = px[i + 1] - B->ox * k * es[i + 1];                                 /* left of the one after */
        px[i] = (ar + bl) * 0.5f - G->fs[2] * k * es[i] * 0.5f + G->ox * k * es[i];
    }
    return base;
}

/* the small font's own glyph for the + / and dash in Square Enix's shapes (kept even beside nameplate digits) */
static int game_symbol(const glyph_t *g) {
    return g->kind == K_SMALL && SMALL_SHAPES_GAME(g->set) && (g->cp == '+' || g->cp == '-' || g->cp == '/');
}
/* glyph i of the run, a digit of the names' font (its cells) */
static int run_digit(int i, int n) {
    return i >= 0 && i < n && g_run[i].g >= 0 && g_gl[g_run[i].g].kind == K_CELL && g_gl[g_run[i].g].cp < 128 && isdigit(g_gl[g_run[i].g].cp);
}
/* the glyph nearest i, before it (step -1) or after it (+1), that is not a space: its index, or -1 */
static int run_beside(int i, int n, int step) {
    for (int j = i + step; j >= 0 && j < n; j += step) if (g_run[j].g >= 0 && g_gl[g_run[j].g].kind != K_SPACE) return j;
    return -1;
}
/* a small-font dash between two digits of the names' font ("0 -0", the Ballista score) */
static int score_dash(int i, int n) {
    const elem_t *e = &g_run[i];
    return e->g >= 0 && g_gl[e->g].kind == K_SMALL && g_gl[e->g].cp == '-' && run_digit(run_beside(i, n, -1), n) && run_digit(run_beside(i, n, 1), n);
}
/* the screen x of a small-font glyph's ink box left edge (its pen), from its quad */
static float ink_left(const elem_t *e) {
    int r[4]; rect_of(e->v, r);
    return e->v[0].x + (g_gl[e->g].cx - r[0]) * (e->v[1].x - e->v[0].x) / r[2];
}

/* a set's capital H (its capitals' middle, for what is centred on a line of it), or -1 */
static int cap_glyph(int set) {
    for (int j = 0; j < g_ngl; j++) if (g_gl[j].set == set && g_gl[j].kind == K_SMALL && g_gl[j].cp == 'H') return j;
    return -1;
}
/* set 0's stand-in for a small-font punctuation mark beside nameplate text (its own font), or -1 */
static int stand_in(const glyph_t *g) {
    if (g->kind != K_SMALL || game_symbol(g)) return -1;
    if (g->cp < 128) return ispunct(g->cp) ? g_cp0[g->cp] : -1;
    return g->cp == 0x2026 ? g_cp0_ellipsis : -1;
}

/* Text on the menu canvas: each glyph at its own scale (the game draws the small font at one screen pixel per
 * texel, nameplate cells at about half), on the line's baseline. A line is made of stretches of the bold label font
 * (the small font) and stretches of nameplate text (cells, and the punctuation drawn beside them in the nameplate
 * font); each follows its own setting (labelspacing, menuspacing):
 *   Square Enix's spacing: nameplate glyphs stay where the game put them (numbers line up in their columns); a word
 *   of the label font is laid out by the font (advances, kerning) and fitted into exactly the width the game gave it.
 *   The font's spacing: laid out by the font from where the game started the stretch, plus the extra space; a
 *   stretch never runs into the one before it; a number the game drew from the right keeps its right edge; a label
 *   grows at most a tenth past its room (so it stays in its button).
 * The gaps the game left for spaces it does not draw are kept. */
/* A label the game draws in two runs ("Linkshell", then "2" a few pixels after it, each with its shadow): the second
 * moves with the first's right edge as laid out, keeping the game's gap. The last few label runs of this frame, by
 * colour (a shadow follows a shadow): */
typedef struct { DWORD c; unsigned frame; float base, game_l, game_r, our_r; } follow_t;
#define NFOLLOW 64
static follow_t g_follow[NFOLLOW];
static unsigned g_followi;
/* A number the game draws in pieces that meet, the auction's price around its cursor ("15", the orange "5", then
 * ",000  G", each starting where the one before it ends: the game's digits are all as wide): in the font's spacing
 * each piece was laid out from where the game started it, and the font's digits are not as wide, so a piece ran into
 * the next (the orange digit over the 5 before it) or stopped short of it (a gap after it), moving as the cursor did.
 * The pieces are joined as one number is: each laid out to end where the piece after it starts as laid out, or (that
 * one not drawn yet) to start where the piece before it ends. The game draws the price's from the right, so in one
 * frame each finds the one after it. The last pieces of nameplate-font text, this frame's and last frame's: */
typedef struct { unsigned frame; float base, game_l, game_r, our_l, our_next, ink_l, gap1, ink_r; } piece_t;
/* (ink_l, ink_r: its first glyph's ink's left, its last one's right; gap1: a piece starting with a comma or a full stop
 * (",000"), the room between that mark's ink and the next glyph's, which the piece before it then leaves before the mark
 * too; else -1) */
#define NPIECE 32
static piece_t g_piece[NPIECE];
static unsigned g_piecei;
static const piece_t *piece_at(float base, float game_x, int right) {   /* right: one starting at game_x; else one ending there */
    const piece_t *best = NULL;
    for (unsigned f = 1; f <= NPIECE; f++) {
        const piece_t *P = &g_piece[(g_piecei - f) & (NPIECE - 1)];
        if ((P->frame != g_frame && P->frame + 1 != g_frame) || fabsf(P->base - base) > 0.5f) continue;
        /* (the game's cells overlap by a pixel: the 5 ends at 214.5 where ",000" starts at 213.5; asked to meet exactly, no
         * piece ever found the next and the price was set as before (measured: the auction's capture)) */
        if (fabsf((right ? P->game_l : P->game_r) - game_x) > 1.1f) continue;
        if (!best || P->frame > best->frame) best = P;      /* (this frame's first) */
    }
    return best;
}
/* The software keyboard's accented letters: the game draws the letter, then its accent from a cell of its own, over
 * it. Drawn here as the one precomposed character instead (à, é, ñ: the font's own, found by codepoint in set 7): the
 * accent's quad is dropped and the letter before it noted (where it is), so its layout draws the precomposed glyph in
 * the letter's place and at its scale. */
static struct { float x, y; int gi; } g_comp[64]; static int g_ncomp;   /* (each key twice: its shadow and itself) */
static int composed(int base_cp, int accent) {          /* accent: 0 grave, 1 acute, 2 circumflex, 3 diaeresis, 4 tilde */
    static const char *bases = "aeiounc";
    static const uint16_t table[7][5] = {
        { 0xE0, 0xE1, 0xE2, 0xE4, 0xE3 }, { 0xE8, 0xE9, 0xEA, 0xEB, 0 }, { 0xEC, 0xED, 0xEE, 0xEF, 0 },
        { 0xF2, 0xF3, 0xF4, 0xF6, 0xF5 }, { 0xF9, 0xFA, 0xFB, 0xFC, 0 }, { 0, 0, 0, 0, 0xF1 }, { 0, 0, 0, 0, 0 } };
    if (base_cp == 0x131) base_cp = 'i';                    /* (the dotless i under ì í î ï) */
    const char *p = base_cp > 0 && base_cp < 128 ? strchr(bases, base_cp) : NULL;
    if (!p || accent < 0 || accent > 4) return -1;
    int cp = table[p - bases][accent];
    if (!cp) return -1;
    static int16_t cache[0x100]; static int filled;
    if (!filled) { for (int i = 0; i < 0x100; i++) cache[i] = -1; filled = 1; }
    if (cache[cp] == -1) {
        cache[cp] = -2;
        for (int i = 0; i < g_ngl; i++) if (g_gl[i].set == SET_MACRO && g_gl[i].cp == cp) { cache[cp] = (int16_t)i; break; }
    }
    return cache[cp] >= 0 ? cache[cp] : -1;
}
/* an accent's quad on the keyboard sheet (texels 212-244, rows 207-210): which accent, or -1. (Its coordinates may be
 * in the label sheet's texels, twice the keyboard sheet's: set 7 is measured there) */
static int accent_of(const vtx_t *q) {
    float u0 = fminf(q[0].u, q[1].u) * 256, v0 = fminf(q[0].v, q[2].v) * 256, v1 = fmaxf(q[0].v, q[2].v) * 256;
    if (v0 > 300) { u0 *= 0.5f; v0 *= 0.5f; v1 *= 0.5f; }
    if (fabsf(v0 - 207) > 0.05f || v1 > 210.05f) return -1;
    if (fabsf(u0 - 212) < 0.05f) return q[0].u > q[1].u ? 0 : 1;   /* (the grave: the acute's cell, mirrored) */
    if (fabsf(u0 - 219) < 0.05f) return 2;
    if (fabsf(u0 - 229) < 0.05f) return 3;
    if (fabsf(u0 - 238) < 0.05f) return 4;
    return -1;
}

static float layout_menu(int n, int ref, float *px, float *es, float *ey, int *gd) {
    float size = g_size[STYLE_MENU];
    const elem_t *re = &g_run[ref];
    int rr[4]; rect_of(re->v, rr);
    float rsx = (re->v[1].x - re->v[0].x) / rr[2], rsy = (re->v[2].y - re->v[0].y) / rr[3];
    float base = re->bl, k = 1.0f / g_R;
    int named = 0;
    for (int i = 0; i < n; i++) if (g_run[i].g >= 0 && g_gl[g_run[i].g].kind == K_CELL) named = 1;
    float adv[MAXRUN], kn[MAXRUN], gap[MAXRUN], tpx[MAXRUN];
    float ell_shift = 0;                     /* (an ellipsis's gap closed: the run centred again, see the end) */
    int small[MAXRUN] = { 0 };                                  /* a label-font glyph drawn as itself */
    for (int i = 0; i < n; i++) {
        const elem_t *e = &g_run[i];
        const vtx_t *q = e->v;
        gap[i] = i && q[0].x - g_run[i - 1].v[1].x > 1.0f ? q[0].x - g_run[i - 1].v[1].x : 0;   /* an undrawn space */
        kn[i] = 0; small[i] = 0; tpx[i] = 0;
        if (e->g < 0) { gd[i] = -1; es[i] = ey[i] = 1; adv[i] = q[1].x - q[0].x; continue; }
        const glyph_t *g = &g_gl[e->g];
        int r[4]; rect_of(q, r);
        float sx = (q[1].x - q[0].x) / r[2], sy = (q[2].y - q[0].y) / r[3];
        int dg = e->g, si = named ? stand_in(g) : -1;
        /* (a dash between two of the names' digits, the Ballista score's: the names' font's dash, outlined as the digits
         * are, where the small font's, darker, stood out; centred between them when drawn, see flush_impl) */
        if (named && si < 0 && g_cp0['-'] >= 0 && score_dash(i, n)) si = g_cp0['-'];
        if (si >= 0) dg = si;
        for (int c = 0; c < g_ncomp; c++)               /* (a keyboard letter with its accent: the precomposed one) */
            if (fabsf(g_comp[c].x - q[0].x) < 0.01f && fabsf(g_comp[c].y - q[0].y) < 0.01f) dg = g_comp[c].gi;
        /* a capital I between small letters ("SeIect Character" in the title screen's config): the game's own I
         * and l look alike, so it draws one for the other; in the font they do not: the l */
        if (g->cp == 'I' && i && i + 1 < n && g_run[i - 1].g >= 0 && g_run[i + 1].g >= 0 &&
            g_gl[g_run[i - 1].g].cp < 128 && islower(g_gl[g_run[i - 1].g].cp) && g_gl[g_run[i + 1].g].cp < 128 && islower(g_gl[g_run[i + 1].g].cp))
            for (int k2 = 0; k2 < g_ngl; k2++) if (g_gl[k2].set == g->set && g_gl[k2].cp == 'l' && g_gl[k2].kind == g->kind) { dg = k2; break; }
        if (si >= 0 && g->cp == 0x2026) gap[i] = 0;      /* a shortened name's ellipsis meets its last letter */
        /* and in the menus' text ("Downloading data…"): the game leaves its narrow word gap (2 pixels) before it,
         * which in HD letters reads as a space ("data …"); against the letter, as the ellipsis is set in type */
        if (si < 0 && g->cp == 0x2026 && gap[i] > 0 && gap[i] <= 3.0f * sx && i && g_run[i - 1].g >= 0 &&
            g_gl[g_run[i - 1].g].cp < 128 && isalnum(g_gl[g_run[i - 1].g].cp)) { ell_shift += gap[i]; gap[i] = 0; }
        const glyph_t *G = &g_gl[dg];
        float s = si < 0 ? sx : rsx, t = si < 0 ? sy : rsy;   /* a stand-in from set 0: the cells' scale */
        gd[i] = dg; es[i] = s * size; ey[i] = t * size;
        if (OWN_SHEET(G->set)) es[i] = ey[i];        /* (the title screen's letters: the game squeezes each its own
                                                         * amount across, never down; ours at their height's scale) */
        small[i] = si < 0 && g->kind == K_SMALL;
        adv[i] = G->kind == K_SPACE ? g_space * rsx : G->adv * es[i];
        /* extra space, in nameplate texels; a small-font texel is about twice one on screen */
        int st = small[i] ? STYLE_LABEL : STYLE_MENU;
        tpx[i] = g_sqex[st] || G->set == SET_TITLE ? 0 : g_tracking[st] * (small[i] ? 0.5f * sx : rsx);   /* (titles: no label spacing) */
        if (G->kind == K_SPACE && word_space(i, n))
            tpx[i] = 0, adv[i] *= WORD_SPACE;         /* (none for a space between words: the gap would grow twice as fast as the letters', layout_scene) */
        /* a long label squeezed to fit its button has no gap between words ("MasterLevels"): the game's pixel
         * letters only look apart. A capital after a small letter starts a word: give it a space (unless turned
         * off: /xh wordspace off) */
        if (g_wordspace && small[i] && i && small[i - 1] && !gap[i] && G->cp < 128 && isupper(G->cp) && g_gl[gd[i - 1]].cp < 128 && islower(g_gl[gd[i - 1]].cp))
            gap[i] = 0.3f * (g->ch - 2) * sx;
        /* a letter straight before a digit in the names' font ("S183" in the network window: the game's S cell has
         * room after it): a small space, so it reads as the game's "S 183" */
        if (!small[i] && i && !gap[i] && g->kind == K_CELL && g_run[i - 1].g >= 0 && g_gl[gd[i - 1]].kind == K_CELL &&
            G->cp < 128 && isdigit(G->cp) && g_gl[gd[i - 1]].cp < 128 && isalpha(g_gl[gd[i - 1]].cp))
            gap[i] = 0.32f * g->ch * sy;
        /* a digit straight after a period ("ver.30261006" on the title screen): the leaning digit's foot met the
         * period; a little room */
        if (i && !gap[i] && g_run[i - 1].g >= 0 && gd[i - 1] >= 0 && g_gl[gd[i - 1]].cp == '.' && G->cp < 128 && isdigit(G->cp) && G->set == 0)
            gap[i] = 0.2f * (q[2].y - q[0].y);
        /* a word after one in capitals, run together by the game ("NEXTLevel"): a capital after two capitals and
         * before a small letter starts it */
        if (!small[i] && i >= 2 && i + 1 < n && !gap[i] && g->kind == K_CELL && G->cp < 128 && isupper(G->cp) &&
            g_run[i - 1].g >= 0 && g_run[i - 2].g >= 0 && g_run[i + 1].g >= 0) {
            int a = g_gl[g_run[i - 2].g].cp, b = g_gl[g_run[i - 1].g].cp, c = g_gl[g_run[i + 1].g].cp;
            if (a < 128 && b < 128 && c < 128 && isupper(a) && isupper(b) && islower(c)) gap[i] = 0.32f * g->ch * sy;
        }
        if (i && g_run[i - 1].g >= 0 && !gap[i]) {        /* kerning (the nameplate font's, for both fonts) */
            const glyph_t *P = &g_gl[gd[i - 1]];
            if (P->kind != K_SPACE && G->kind != K_SPACE)
                kn[i] = kern(P->cp, G->cp) * (small[i] ? 0.47f * sx : rsx);
        }
    }
    /* A label reworded: the character list's "+ : Settings Management" (too long for its window: it was squeezed
     * and stuck out) reads "Manage Settings". Its letters are the run's own, rewritten (the font's glyphs for the new
     * text), a word's space before the second word, the letters left over not drawn. */
    {
        static const struct { const char *from, *to; } RELABEL[] = { { "SettingsManagement", "Manage Settings" } };
        char t[MAXRUN + 1]; int k = 0, at = -1;
        for (int i = 0; i < n; i++) { int c = gd[i] >= 0 && g_gl[gd[i]].cp < 128 ? g_gl[gd[i]].cp : '?'; t[k++] = (char)c; }
        t[k] = 0;
        for (int r = 0; r < (int)(sizeof RELABEL / sizeof RELABEL[0]); r++) {
            const char *p = strstr(t, RELABEL[r].from);
            if (!p) continue;
            at = (int)(p - t);
            int len = (int)strlen(RELABEL[r].from), set = g_gl[gd[at]].set, kind = g_gl[gd[at]].kind, hide = -1;
            for (int j = 0; j < g_ngl && hide < 0; j++) if (g_gl[j].kind == K_SPACE) hide = j;
            float space = 0.45f * g_space * rsx;        /* (a label's word space: the names' space is wider; one after the colon too: ": Manage") */
            int m = at, word = at > 0 && gd[at - 1] >= 0 && g_gl[gd[at - 1]].cp == ':';
            g_relabel_fit = g_run[n - 1].v[1].x - 8;    /* (ends inside its window: the game's own text stuck out) */
            for (const char *c = RELABEL[r].to; *c && m < at + len; c++) {
                if (*c == ' ') { word = 1; continue; }
                int gi = -1;
                for (int j = 0; j < g_ngl && gi < 0; j++) if (g_gl[j].set == set && g_gl[j].kind == kind && g_gl[j].cp == (unsigned char)*c) gi = j;
                if (gi < 0) break;
                float s = es[m];
                gd[m] = gi; adv[m] = g_gl[gi].adv * s; gap[m] = word ? space : 0; kn[m] = 0; word = 0; m++;
            }
            for (; m < at + len && hide >= 0; m++) { gd[m] = hide; adv[m] = 0; tpx[m] = 0; gap[m] = 0; kn[m] = 0; }
            /* (the whole hint in the font's own proportions: the game draws it squeezed across; made to fit by
             * size instead, as much both ways, below) */
            for (int i = 0; i < n; i++) {
                if (gd[i] < 0 || g_gl[gd[i]].kind == K_SPACE) continue;
                adv[i] *= ey[i] / es[i]; es[i] = ey[i];
            }
            break;
        }
    }
    /* The title screen's letters: the game draws each at its own height (an e a little larger than a C, a t smaller)
     * and leaves two pixels either side of a narrow one (l, i), where a space is six: one size for them all (the
     * median), and only a gap of a quarter of their height a space */
    {
        float sc[MAXRUN]; int ns = 0;
        for (int i = 0; i < n; i++) if (gd[i] >= 0 && OWN_SHEET(g_gl[gd[i]].set)) sc[ns++] = ey[i];
        if (ns) {
            for (int a = 1; a < ns; a++) { float t = sc[a]; int b = a - 1; while (b >= 0 && sc[b] > t) { sc[b + 1] = sc[b]; b--; } sc[b + 1] = t; }
            float med = sc[ns / 2];
            for (int i = 0; i < n; i++) {
                if (gd[i] < 0 || !OWN_SHEET(g_gl[gd[i]].set)) continue;
                const glyph_t *G = &g_gl[gd[i]];
                es[i] = ey[i] = med; adv[i] = G->kind == K_SPACE ? adv[i] : G->adv * med;
                if (gap[i] > 0 && gap[i] < 0.25f * (g_run[i].v[2].y - g_run[i].v[0].y)) gap[i] = 0;
            }
        }
    }
    /* The game draws narrow letters of the label font (i, t, l) narrower than their cells allow, so their own
     * scale would squeeze them: a stretch of the label font takes its widest scale for all its letters. */
    for (int i = 0; i < n; ) {
        int j = i; float smax = 0;
        while (j < n && small[j] == small[i]) {   /* (of its letters and digits: a + or a colon may be drawn wider) */
            if (small[j] && gd[j] >= 0 && g_gl[gd[j]].cp < 128 && isalnum(g_gl[gd[j]].cp)) smax = fmaxf(smax, es[j]);
            j++;
        }
        if (small[i] && g_gl[gd[i]].set != SET_TITLE && !OWN_SHEET(g_gl[gd[i]].set))
            for (int m = i; m < j; m++) if (es[m] < smax) { adv[m] *= smax / es[m]; es[m] = smax; }
        i = j;
    }
    float prev_end = -1e9f, prev_game_end = 0;            /* where the last stretch ended: ours, and the game's */
    float first_gl = 0, last_game_r = 0, last_our_r = 0; int last_lab = 0;
    for (int i = 0; i < n; ) {
        int j = i;
        while (j < n && small[j] == small[i]) j++;        /* a stretch: i..j-1 */
        int lab = small[i], sqex = g_sqex[lab ? STYLE_LABEL : STYLE_MENU];
        int title = lab && g_gl[g_run[i].g].set == SET_TITLE;
        float gl = lab ? ink_left(&g_run[i]) : g_run[i].v[0].x;                   /* the game's left and right */
        float gr = lab ? ink_left(&g_run[j - 1]) + g_gl[g_run[j - 1].g].cw * es[j - 1] / size : g_run[j - 1].v[1].x;
        float rel[MAXRUN], pen = 0, trail = 0;
        for (int m = i; m < j; m++) { if (m > i) pen += gap[m] + kn[m]; rel[m] = pen; pen += adv[m] + tpx[m]; trail = tpx[m]; }
        float total = pen - trail;
        if (sqex && !lab) {                               /* nameplate glyphs where the game put them */
            for (int m = i; m < j; m++) {
                const elem_t *e = &g_run[m];
                if (e->g < 0) { px[m] = e->v[0].x; continue; }
                const glyph_t *g = &g_gl[e->g], *G = &g_gl[gd[m]];
                int r[4]; rect_of(e->v, r);
                float sx = (e->v[1].x - e->v[0].x) / r[2];
                px[m] = gd[m] != e->g ? e->v[0].x + (g->cx - r[0] + g->cw * 0.5f) * sx - G->adv * es[m] * 0.5f   /* centred */
                                      : e->v[0].x + g->sq * sx;
            }
        } else if (title) {
            /* a window title: the whole word as the font sets it (its advances and kerning), centred on the game's */
            const glyph_t *G0 = &g_gl[gd[i]], *G1 = &g_gl[gd[j - 1]];
            int tab = !g_retitled && !g_sqex[STYLE_LABEL] && tab_at(gl, base);
            if (tab && j - i > 1) {                       /* on a chat tab: the labels' spacing, from a texel of which TAB_CLOSE is taken (the
                                                           * font's own sets a word that much looser than the game's); up to a fifth wider than the game's */
                float sx = (g_run[i].v[1].x - g_run[i].v[0].x) / rr[2], tr = (g_tracking[STYLE_LABEL] * 0.5f - TAB_CLOSE) * sx;
                float w0 = rel[j - 1] + G0->ox * k * es[i] + (G1->is[2] - G1->ox) * k * es[j - 1];
                float most = ((gr - gl) * 1.2f - w0) / (j - i - 1);
                if (tr > most) tr = most;
                if (tr < -TAB_LEAST * sx) tr = -TAB_LEAST * sx;   /* (closer, letters meet, dark where they do) */
                for (int m = i; m < j; m++) rel[m] += tr * (m - i);
            }
            float il = rel[i] - G0->ox * k * es[i], ir = rel[j - 1] - G1->ox * k * es[j - 1] + G1->is[2] * k * es[j - 1];
            /* an equipment slot's label ("Ammo", "Ring 1"): all of them in one size and one spacing (the font's, its letters SLOT_CLOSE
             * closer), as large as lets the longest fit its square, each in the middle of its square across (at the game's height); "Ear" and "Ring" with
             * the game's number after them, the two together in the middle (the number moved with it: the end of layout_menu) */
            const spot_t *slot = NULL;
            if (g_canvas_pass && !tab && !g_retitled && i == 0 && j == n)
                for (int b = 0; b < NSLOT && !slot; b++) {
                    const spot_t *S = &g_slot[b];
                    if (recent(S->frame) && gl >= S->x - 1 && gl < S->x + 24 && base > S->y + 8 && base < S->y + 32) slot = S;
                }
            if (slot) {
                int num = run_says(n, "Ear") || run_says(n, "Ring");
                float game_r = gr, close = SLOT_CLOSE * rsx;
                for (int m = i; m < j; m++) rel[m] -= close * (m - i);
                ir -= close * (j - 1 - i);
                float w = ir - il, room = 32 - 2 * SLOT_PAD - (num ? SLOT_NUM : 0), need = w > room ? room / w : 1;
                if (g_slotf_frame != g_frame) { g_slotf = g_slotf_frame + 1 == g_frame ? g_slotf_now : need; g_slotf_now = 1; g_slotf_frame = g_frame; }
                if (need < g_slotf_now) g_slotf_now = need;
                float f = fminf(g_slotf, need);
                for (int m = i; m < j; m++) { rel[m] = rel[i] + (rel[m] - rel[i]) * f; es[m] *= f; ey[m] *= f; }
                il = rel[i] - G0->ox * k * es[i]; ir = rel[j - 1] - G1->ox * k * es[j - 1] + G1->is[2] * k * es[j - 1];
                float unit = (ir - il) + (num ? SLOT_NUM * f : 0);
                gl = slot->x + 16 - unit * 0.5f; gr = gl + (ir - il);
                if (num) { slotnum_t *N = &g_slotnum[g_nslotnum++ & 7]; *N = (slotnum_t){ g_frame, game_r, base, gr + (SLOT_NUM - 4.5f) * f - game_r, f }; }
} else if (!tab && j - i > 1) {                       /* the font's spacing, evenly tightened (or loosened) to the game's width */
                float extra = g_retitled ? g_title_extra : ((gr - gl) - (ir - il)) / (j - i - 1);
                for (int m = i; m < j; m++) rel[m] += extra * (m - i);
                ir += extra * (j - 1 - i);
            }
            float start = tab ? gl - il : (g_retitled ? g_title_cx : (gl + gr) * 0.5f) - (il + ir) * 0.5f;   /* (another word: on the game's middle) */
            if (tab) {
                int w = g_ntabword++ % NTAB;
                g_tabword[w].frame = g_frame; g_tabword[w].base = base; g_tabword[w].game_r = gr; g_tabword[w].our_r = start + ir;
            }
            /* the Help window's title, the network window hidden: moved right as far as its window grew (so it sits
             * where the network window's title was, as far from the window's right end as before) */
            const float *nb = g_nbox[2] > g_nbox[0] ? g_nbox : NULL;
            if (!g_net_window && g_canvas_pass && nb && gr <= nb[0] + 0.5f && gr >= nb[0] - 200 &&
                g_run[i].v[0].y >= nb[1] - 8 && g_run[i].v[0].y <= nb[1] + 8)
                start += nb[2] - (nb[0] - 2);
            for (int m = i; m < j; m++) px[m] = start + rel[m];
        } else if (lab) {
            /* A label (a word or a line of the bold font) covers exactly the ink the game's covers, or less: our
             * first letter's ink starts where the game's starts, and in Square Enix's spacing our last letter's ink
             * ends where the game's ends (the letters spread or close up between); in the font's spacing it ends
             * where the font puts it, but never past the game's. If the font's letters are wider than the room,
             * the whole label is narrowed to fit. */
            const glyph_t *G0 = &g_gl[gd[i]], *G1 = &g_gl[gd[j - 1]];
            float a = G0->ox * k * es[i], b = (G1->is[2] - G1->ox) * k * es[j - 1];
            /* a square button's label (OK, Cancel, Take...): all of them as small as the longest needs to fit inside its button
             * ("Cancel" ran out of it), each centred on its button, its capitals' middle where it was */
            int sq = -1;
            if (g_canvas_pass && i == 0 && j == n && G0->set != SET_MACRO)
                for (unsigned b1 = 1; b1 <= 16 && sq < 0; b1++) {   /* (the latest: a button's face is drawn after its shadow, 2 right and down) */
                    int b2 = (int)((g_nsqb - b1) & 15);
                    const spot_t *B = &g_sqb[b2]; float my = (g_run[i].v[0].y + g_run[i].v[2].y) * 0.5f;
                    if (B->frame && recent(B->frame) && gl > B->x - 3 && gr < B->x + 36 && my > B->y && my < B->y + 34) sq = b2;
                }
            if (sq >= 0) {
                g_sq_run = 1;                            /* (a faint one is a disabled button's, not a shadow: flush_impl) */
                if (g_sqf_frame != g_frame) { g_sqf = g_sqf_frame + 1 == g_frame ? g_sqf_now : 1; g_sqf_now = 1; g_sqf_frame = g_frame; }
                float nat = rel[j - 1] + a + b, need = nat > 32 - 2 * SQ_PAD ? (32 - 2 * SQ_PAD) / nat : 1;
                g_sqf_now = fminf(g_sqf_now, need);
                float f = fminf(need, g_sqf);
                int hg = cap_glyph(G0->set);
                if (hg >= 0) base -= (1 - f) * (g_gl[hg].oy - g_gl[hg].is[3] * 0.5f) * k * ey[i];
                for (int m = i; m < j; m++) { rel[m] *= f; es[m] *= f; ey[m] *= f; }
                a *= f; b *= f;
                gl = g_sqb[sq].x + 16 - (rel[j - 1] + a + b) * 0.5f; gr = gl + rel[j - 1] + a + b;
            }
            if (g_relabel_fit > 0) {                     /* a reworded label: smaller (as much both ways) if it would not fit */
                float nat = rel[j - 1] + a + b;
                if (gl + nat > g_relabel_fit && nat > 0) {
                    float f = (g_relabel_fit - gl) / nat;
                    for (int m = i; m < j; m++) { rel[m] *= f; es[m] *= f; ey[m] *= f; }
                    a *= f; b *= f;
                }
                g_relabel_fit = 0;
            }
            /* a macro button's name: inside its tile, 2 of its 40 pixels in from either edge (the game starts a name on
             * the tile's very edge, and the HD letters, bolder, crossed it); narrowed if it has to be */
            float edge = 0;
            if (G0->set == SET_MACRO) {
                const vtx_t *v0 = g_run[i].v;
                int t = mtile_at(v0[0].x + 0.5f, (v0[0].y + v0[2].y) * 0.5f);
                if (t >= 0) {
                    float pad = (g_mtile[t][2] - g_mtile[t][0]) * (2.0f / 40);
                    gl = fmaxf(gl, g_mtile[t][0] + pad); edge = g_mtile[t][2] - pad;
                }
            }
            float room = gr - gl, natural = rel[j - 1] + a + b;
            if (!sqex && G0->set != SET_INFO) room *= 1.15f;   /* the font's spacing may grow a label a little (not the
                                                          * character list's information: as wide as the game's) */
            if (edge > 0 && gl + room > edge) room = fmaxf(edge - gl, 1);
            /* (and in a button, never past its end: the 15% may only go as far as the pill does) */
            float pr = !sqex && g_canvas_pass && G0->set != SET_TITLE ? pill_right(gl, base) : 0;
            if (pr > gl + 4 && gl + room > pr) room = fmaxf(pr - gl, gr - gl);
            /* (a macro button's tile last: a full name, wider than the game's cut one, must not take the pill's room
             * past it, as it did in the font's own spacing) */
            if (edge > 0 && gl + room > edge) room = fmaxf(edge - gl, 1);
            if (natural > room && natural > 0) {
                /* too wide for its room: the added space between letters gives way first (letters keep their
                 * shape); only if the font's own spacing does not fit are the letters narrowed */
                float tr = 0;
                for (int m = i; m < j - 1; m++) tr += tpx[m];
                float over = natural - room, take = fminf(over, fmaxf(tr, 0));
                if (j - i > 1) for (int m = i; m < j; m++) rel[m] -= take * (m - i) / (j - i - 1);
                natural -= take;
                if (natural > room) {
                    float f = room / natural;
                    for (int m = i; m < j; m++) { rel[m] *= f; es[m] *= f; }
                    a *= f; b *= f;
                }
            } else if (sqex && j - i > 1 && rel[j - 1] > 0) {   /* the letters spread to the game's width: the room
                 * left over shared evenly between them (scaling the pens would leave more after a wide letter) */
                float extra = (room - a - b - rel[j - 1]) / (j - i - 1);
                for (int m = i; m < j; m++) rel[m] += extra * (m - i);
            } else if (sqex) {                            /* one letter: centred on the game's */
                rel[i] = (room - a - b) * 0.5f;
            }
            float c0 = 0;                                 /* the title screen's (in their buttons): on the game's middle */
            /* a label just under an icon, centred on it by the game (the Friend List's Online, Away, Invisible): on the icon's middle,
             * whatever the font and its spacing (it kept the game's left end, and grew to the right) */
            if (g_canvas_pass && sq < 0 && i == 0 && j == n) {
                float top = g_run[i].v[0].y, mid = (gl + gr) * 0.5f;
                for (unsigned b1 = 1; b1 <= 32; b1++) {
                    const float *ic = g_icon[(g_nicon - b1) & 31];
                    if (!recent((unsigned)ic[3]) || fabsf(ic[0] - mid) > 3 || top < ic[1] - 3 || top > ic[1] + 10 || gr - gl > ic[2] * 3) continue;
                    gl = ic[0] - (rel[j - 1] + a + b) * 0.5f; gr = gl + rel[j - 1] + a + b; break;
                }
            }
            /* (and a label of one character, a number in a round button: on the game's character's middle) */
            if (G0->set == SET_LABELS || (n == 1 && j - i == 1)) c0 = ((gr - gl) - (rel[j - 1] + a + b)) * 0.5f;
            /* "Storage Options", a triangle after it: the two as one, on the game's middle, the triangle as far from the words as
             * the game's (they are as wide as the game's only in its own spacing) */
            if (g_canvas_pass && n == 14 && j - i == n && run_says(n, "StorageOptions")) {
                c0 = ((gr - gl) - (rel[j - 1] + a + b)) * 0.5f;
                g_so_frame = g_frame; g_so_x = gr; g_so_bl = g_run[i].bl; g_so_dx = -c0;
                base -= 1;                               /* (level with its box, as its bar: list_bars) */
            }
            for (int m = i; m < j; m++) px[m] = gl + a + rel[m] + c0;
            last_our_r = px[j - 1] + b;                   /* its ink's right edge, as laid out */
        } else {
            /* from where the game's first glyph sits in its cell (its sqex pen), not the cell's edge: a cell has room
             * either side of its glyph, so starting at the edge closes the gap after what comes before ("S 183") */
            float gl0 = gl;
            if (g_run[i].g >= 0 && gd[i] == g_run[i].g && g_gl[gd[i]].kind == K_CELL) {
                int r0[4]; rect_of(g_run[i].v, r0);
                gl0 = g_run[i].v[0].x + g_gl[gd[i]].sq * (g_run[i].v[1].x - g_run[i].v[0].x) / r0[2];
            }
            float start = g_run_dir < 0 && i == 0 && j == n ? gr - total : gl0;   /* a number drawn from the right */
            /* (the bag's room in the Help window's left part, "6/30": in the font's spacing it ran over its window's edge: its ink
             * ends where the game's does, inside it) */
            if (g_canvas_pass && !sqex && g_run_dir < 0 && gr > 118 && gr < 130 && g_nbox[2] > g_nbox[0] && g_run[i].v[0].y >= g_nbox[1] - 2 && g_run[i].v[2].y <= g_nbox[3] + 2 && i == 0 && j == n && gd[j - 1] >= 0 && g_run[j - 1].g >= 0 && g_gl[g_run[j - 1].g].kind == K_CELL) {
                const glyph_t *g1 = &g_gl[g_run[j - 1].g], *G1 = &g_gl[gd[j - 1]];
                const vtx_t *q = g_run[j - 1].v; int r1[4]; rect_of(q, r1);
                float gi = q[0].x + (g1->cx - r1[0] + g1->cw) * (q[1].x - q[0].x) / r1[2];
                float R = start + rel[j - 1] + (G1->is[2] - G1->ox) * k * es[j - 1];
                if (R > gi) start -= R - gi;
            }
            /* an item's count on its box in a list: the game's two digits are as wide as the box; xihdui's, closer, were kept to
             * their right end and stood out of it. On the box's middle (one digit: where the game has it, inside the box) */
            if (g_canvas_pass && i == 0 && j == n && n <= 2 && gd[i] >= 0 && gd[j - 1] >= 0 && g_gl[gd[i]].cp >= '0' && g_gl[gd[i]].cp <= '9') {
                const vtx_t *q = g_run[i].v;
                for (int b = 0; b < NIBOX; b++) {
                    /* (from the oldest: an item has two, its tile and its picture a pixel to the right, and in the list's own
                     * order the one found changed as the list came round: the count went a pixel to and fro) */
                    const spot_t *B = &g_ibox[(g_nibox + b) % NIBOX];
                    if (B->frame != g_frame || gl < B->x - 3 || gr > B->x + 19 || q[0].y < B->y - 2 || q[2].y > B->y + 18) continue;
                    const glyph_t *G0 = &g_gl[gd[i]], *G1 = &g_gl[gd[j - 1]];
                    float L = start + rel[i] - G0->ox * k * es[i], R = start + rel[j - 1] + (G1->is[2] - G1->ox) * k * es[j - 1];
                    if (n == 2) start += B->x + 8 - (L + R) * 0.5f;
                    else if (R > B->x + 16) start -= R - (B->x + 16);
                    break;
                }
            }
            /* (a piece of a number drawn in pieces that meet: joined to the piece after it, else the one before; see piece_t) */
            float span = rel[j - 1] + adv[j - 1] + tpx[j - 1];
            const piece_t *P = i == 0 && j == n ? piece_at(base, gr, 1) : NULL;
            if (P && P->gap1 >= 0 && gd[j - 1] >= 0) {     /* (before a ",000": as much room before the comma as after it) */
                const glyph_t *Gl = &g_gl[gd[j - 1]];
                start = P->ink_l - P->gap1 - (rel[j - 1] + (Gl->is[2] - Gl->ox) * k * es[j - 1]);
            } else if (P) start = P->our_l - span;
            else if (i == 0 && j == n && (P = piece_at(base, gl, 0)) != NULL) {
                start = P->our_next;
                /* (a ",000" after the piece before it: as much room before its comma as after it) */
                if (gd[i] >= 0 && (g_gl[gd[i]].cp == ',' || g_gl[gd[i]].cp == '.') && i + 1 < j && gd[i + 1] >= 0) {
                    const glyph_t *A = &g_gl[gd[i]], *B = &g_gl[gd[i + 1]];
                    float after = (rel[i + 1] - B->ox * k * es[i + 1]) - (rel[i] - A->ox * k * es[i] + A->is[2] * k * es[i]);
                    start = P->ink_r + fmaxf(after, 0) - (rel[i] - A->ox * k * es[i]);
                }
            }
            if (i > 0 && start < prev_end + (gl - prev_game_end)) start = prev_end + (gl - prev_game_end);
            for (int m = i; m < j; m++) px[m] = start + rel[m];
            if (i == 0 && j == n) {                       /* (remembered, for a piece that meets it) */
                piece_t *Q = &g_piece[g_piecei++ & (NPIECE - 1)];
                float il = 0, g1 = -1;
                if (gd[i] >= 0) {
                    const glyph_t *A = &g_gl[gd[i]];
                    il = start + rel[i] - A->ox * k * es[i];
                    if ((A->cp == ',' || A->cp == '.') && i + 1 < j && gd[i + 1] >= 0) {
                        const glyph_t *B = &g_gl[gd[i + 1]];
                        g1 = (start + rel[i + 1] - B->ox * k * es[i + 1]) - (il + A->is[2] * k * es[i]);
                        if (g1 < 0) g1 = 0;
                    }
                }
                float ir = 0;
                if (gd[j - 1] >= 0) { const glyph_t *Z = &g_gl[gd[j - 1]]; ir = start + rel[j - 1] + (Z->is[2] - Z->ox) * k * es[j - 1]; }
                *Q = (piece_t){ g_frame, base, gl, gr, start, start + span, il, g1, ir };
            }
        }
        /* (a number padded with spaces before it, " 2" in a shop's quantity box: the game sets it to the right of its box.
         * An HD digit is wider than the game's, so placed from the left (the game's place, or the font's spacing from
         * where the game started) its ink reached past the box's edge; our last glyph's ink ends where the game's does,
         * in either spacing. A number not padded is held so too, never past the game's ink: the Status window's HP
         * (1287/1287), from the left, ended past the padded MP and TP under it) */
        if (!lab) {
            int m0 = i;
            while (m0 < j && gd[m0] >= 0 && g_gl[gd[m0]].kind == K_SPACE) m0++;
            int num = m0 < j;                         /* (only digits, and a slash between them) */
            for (int m = m0; m < j && num; m++) { int c = gd[m] >= 0 ? (int)g_gl[gd[m]].cp : -1; num = c >= 0 && c < 128 && (isdigit(c) || c == '/'); }
            const elem_t *e1 = &g_run[j - 1];
            if ((m0 > i || num) && m0 < j && e1->g >= 0 && gd[j - 1] == e1->g && g_gl[e1->g].kind == K_CELL) {
                const glyph_t *g1 = &g_gl[e1->g];
                int r1[4]; rect_of(e1->v, r1);
                float gi = e1->v[0].x + (g1->cx - r1[0] + g1->cw) * (e1->v[1].x - e1->v[0].x) / r1[2];   /* the game's ink's right */
                float R = px[j - 1] + (g1->is[2] - g1->ox) * k * es[j - 1];                             /* ours */
                /* (an equipment slot's count, in its square's top right corner: the same distance inside the square's right edge
                 * in every slot. The game's are 1.95 inside, but for one column's at 0.95 (measured: the equipment menu), so one
                 * count stood nearer its edge than the rest) */
                const spot_t *sq = NULL;
                if (num && g_canvas_pass)
                    for (int b = 0; b < NSLOT && !sq; b++) {
                        const spot_t *S = &g_slot[b];
                        if (recent(S->frame) && gi > S->x + 16 && gi < S->x + 34 && base > S->y && base < S->y + 18) sq = S;
                    }
                if (sq) { float t = sq->x + 32 - SLOT_COUNT; for (int m = m0; m < j; m++) px[m] += t - R; }
                else if (gi < R) for (int m = m0; m < j; m++) px[m] += gi - R;   /* (only back: a number that fits stays where the game
                                                       * set it, centred ones (the storage box's 92) too) */
            }
        }
        prev_end = px[j - 1] + adv[j - 1]; prev_game_end = gr;
        if (i == 0) first_gl = gl;
        last_lab = lab && !title; last_game_r = gr;
        i = j;
    }
    /* the second run of a label ("Setting" and "s" of "Gamepad Settings", each drawn on its own): moved as far as
     * the run before it moved its right edge, that run ending up to a space before it. The game may draw the later
     * run first ("Setting", then "Gamepad"): last frame's then (a menu stays put from frame to frame). */
    if (small[0] && g_gl[g_run[0].g].set != SET_TITLE && g_gl[g_run[0].g].set != SET_MACRO) {   /* (a macro button's name is
         * whole in its button: the next button's would follow it, and each would take on the shifts of those before) */
        float h = re->v[2].y - re->v[0].y;
        const follow_t *best = NULL;
        for (unsigned f = 1; f <= NFOLLOW; f++) {        /* the nearest before it; this frame's before last frame's */
            const follow_t *F = &g_follow[(g_followi - f) & (NFOLLOW - 1)];
            if ((F->frame != g_frame && F->frame + 1 != g_frame) || F->c != g_run[0].v[0].c || fabsf(F->base - base) > 1.0f) continue;
            if (F->game_l >= first_gl - 0.5f || first_gl < F->game_r - 0.4f * h || first_gl > F->game_r + 1.6f * h) continue;   /* (letters overlap: up to 0.4 of their height) */
            if (!best || F->game_r > best->game_r + 0.5f || (fabsf(F->game_r - best->game_r) <= 0.5f && F->frame > best->frame)) best = F;
        }
        if (best) {
            float shift = best->our_r - best->game_r;
            for (int m = 0; m < n; m++) px[m] += shift;
            last_our_r += shift;
        }
    }
    if (last_lab && !g_view_key_run) {                    /* remembered, for a run that may follow it (not the Change
                                                          * View hint's key: drawn after its words) */
        follow_t *F = &g_follow[g_followi++ & (NFOLLOW - 1)];
        F->c = g_run[n - 1].v[0].c; F->frame = g_frame; F->base = base; F->game_l = first_gl; F->game_r = last_game_r; F->our_r = last_our_r;
    }
    /* punctuation in the nameplate font between two glyphs (the colon in 21:30), and a slash between two digits (the
     * Status window's 1287/1287: it sat against the digit after it): centred between their ink */
    for (int i = 1; i + 1 < n; i++) {
        if (g_run[i].g < 0 || g_run[i - 1].g < 0 || g_run[i + 1].g < 0) continue;
        int slash = gd[i] >= 0 && g_gl[gd[i]].cp == '/' && run_digit(i - 1, n) && run_digit(i + 1, n);
        if (!slash && (gd[i] == g_run[i].g || g_gl[gd[i]].set == g_gl[g_run[i].g].set)) continue;
        const glyph_t *A = &g_gl[gd[i - 1]], *G = &g_gl[gd[i]], *B = &g_gl[gd[i + 1]];
        if (A->kind == K_SPACE || B->kind == K_SPACE || gap[i] || gap[i + 1]) continue;
        float ar = px[i - 1] - A->ox * k * es[i - 1] + A->fs[2] * k * es[i - 1];      /* right of the one before */
        float bl = px[i + 1] - B->ox * k * es[i + 1];                                 /* left of the one after */
        float w = G->fs[2] * k * es[i];
        px[i] = (ar + bl) * 0.5f - w * 0.5f + G->ox * k * es[i];
    }
    /* a number's comma ("155,000"): as much room before it as after it, by the digits' feet, where it stands. (They lean:
     * in the font's spacing it stood at the foot of the one after it, 10 pixels from the one before and 5 from that) */
    for (int i = 1; i + 1 < n; i++) {
        int c = gd[i], a = gd[i - 1], b = gd[i + 1];
        if (c < 0 || g_gl[c].cp != ',' || !run_digit(i - 1, n) || !run_digit(i + 1, n) || a < 0 || b < 0 ||
            g_inkl[a] > g_inkr[a] || g_inkl[b] > g_inkr[b] || g_inkl[c] > g_inkr[c]) continue;
        float r = px[i - 1] + (g_inkr[a] - g_gl[a].ox) * k * es[i - 1], l = px[i + 1] + (g_inkl[b] - g_gl[b].ox) * k * es[i + 1];
        px[i] = (r + l) * 0.5f - ((g_inkl[c] + g_inkr[c]) * 0.5f - g_gl[c].ox) * k * es[i];
    }
    /* (an ellipsis's gap closed: the run's ink centred on the game's run, so it stays evenly between what the game
     * drew either side, the loading line's circles. Not moved right by the gap: in Square Enix's spacing the letters
     * already fill the game's width, and the ellipsis ran into the big circle after it) */
    if (ell_shift != 0) {
        float L = 1e9f, R = -1e9f;
        for (int i = 0; i < n; i++) {
            if (gd[i] < 0 || g_gl[gd[i]].kind == K_SPACE) continue;
            const glyph_t *G = &g_gl[gd[i]];
            float l = px[i] - G->ox * k * es[i];
            if (l < L) L = l;
            if (l + G->fs[2] * k * es[i] > R) R = l + G->fs[2] * k * es[i];
        }
        float shift = R > L ? ((g_run[0].v[0].x + g_run[n - 1].v[1].x) - (L + R)) * 0.5f : 0;
        for (int i = 0; i < n; i++) px[i] += shift;
    }
    /* the game's number after an equipment slot's word ("Ear" "1"): moved as its word was (see the label's layout) */
    if (g_canvas_pass && n == 1 && g_run[0].g >= 0 && g_gl[g_run[0].g].cp < 128 && isdigit(g_gl[g_run[0].g].cp))
        for (unsigned b = 1; b <= 8; b++) {
            const slotnum_t *N = &g_slotnum[(g_nslotnum - b) & 7];
            if ((N->frame == g_frame || N->frame + 1 == g_frame) && fabsf(g_run[0].v[0].x - N->game_r) < 1.5f && fabsf(re->bl - N->base) < 1.0f) {
                px[0] += N->dx; es[0] *= N->f; ey[0] *= N->f; break;   /* (and as much smaller as its word) */
            }
        }
    return base;
}
