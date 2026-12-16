/* xihdui - look constants that can be changed without a build: each a float here with its value as made, set by name
 * through xh_tune (the addon reads tune.txt in its folder when it loads, and "/xh tune NAME value" sets one at once;
 * replay_cap.exe takes tune=NAME:value). For trying values: a value kept is written here, so the replay gate and
 * everyone else get it. */
#define TUNES(X) \
    X(TAB_CLOSE,    0.8f,   "a chat tab's word: its letters closer than the labels' spacing, in the game's texels") \
    X(TAB_LEAST,    2.0f,   "a chat tab's word: the least room kept either side") \
    X(TAB_NUM,      0.8f,   "a tab's number: taken off that much less (the tab darkens to its right)") \
    X(TAB_OUTLINE,  0.15f,  "the titles' dark outline on a tab: how much of it") \
    X(SQ_PAD,       2.5f,   "a label under a square icon: room left either side in its 32-texel square") \
    X(SLOT_CLOSE,   2.5f,   "an equipment slot's label: its letters closer than the font sets them, in the game's texels") \
    X(SLOT_NUM,     6.0f,   "the number after \"Ear\" and \"Ring\": its room, a space and the digit") \
    X(SLOT_PAD,     1.25f,  "an equipment slot's label: room left either side in its square") \
    X(SLOT_COUNT,   1.95f,  "an equipment slot's count (its corner's number): its ink this far inside its square's right edge, canvas units") \
    X(VIEW_KEY_K,   1.5f,   "the view hint's key: a hint's size times this") \
    X(TITLEBTN_END, 1.584f, "a title-screen button's end piece: its width on a 4:3 screen, in its heights") \
    X(TITLEBTN_R,   1.056f, "a title-screen button's end piece: how much wider than tall its texels are") \
    X(TSH_OFF,      0.065f, "a title-screen button: how far up and left of its shadow it sits, in its heights") \
    X(TSH_RAISED,   0.16f,  "the chosen title-screen button: how far up and left of its shadow it sits, in its heights") \
    X(RING_DOT,     0.8f,   "the \"random\" music's dots: their size against the game's") \
    X(RING_OPEN,    1.15f,  "the \"random\" music's ring: how open") \
    X(ICON_EDGE,    1.0f,   "an icon beside a name kept inside its own cell of the HD picture: 1 on, 0 off (as the game draws it)") \
    X(KEY_SIZE,     0.85f,  "a software keyboard key's letter: its size against the game's (as big, solid white, it looked larger)") \
    X(KEY_DX,       -0.5f,  "a software keyboard key's letter: its middle right of the key picture's, in the game's texels (the ball's own)") \
    X(KEY_DY,       -0.75f, "a software keyboard key's letter: its middle below the key picture's, in the game's texels (the ball's own)") \
    X(KEY_LINE,     0.0f,   "a software keyboard key's letters: 0, each one's ink on the middle; 1, on one baseline, a capital's middle there") \
    X(WORD_SPACE,   1.0f,   "a space between two words in names and menus: its width against the font's own space") \
    X(CHAT_SPACE,   1.0f,   "a space in the chat log and the Help line: its width against the chat font's own space")

#define X(n, v, d) static float n = v;
TUNES(X)
#undef X
static const struct { const char *name; float *p; float made; } g_tunes[] = {
#define X(n, v, d) { #n, &n, v },
    TUNES(X)
#undef X
};
#define NTUNES ((int)(sizeof g_tunes / sizeof g_tunes[0]))

/* one set by name (case as written here): 1 when there is one; NULL: every one back to its value as made */
EXPORT int xh_tune(const char *name, float v) {
    for (int i = 0; i < NTUNES; i++) {
        if (!name) *g_tunes[i].p = g_tunes[i].made;
        else if (!strcmp(name, g_tunes[i].name)) { if (v == v && v > -1000 && v < 1000) *g_tunes[i].p = v; return 1; }
    }
    return 0;
}

/* every one, "NAME value made" a line (for /xh tune) */
EXPORT const char *xh_tunes(void) {
    static char s[NTUNES * 48 + 1];
    int n = 0; s[0] = 0;
    for (int i = 0; i < NTUNES && n < (int)sizeof s - 48; i++)
        n += snprintf(s + n, sizeof s - n, "%s %g %g\n", g_tunes[i].name, *g_tunes[i].p, g_tunes[i].made);
    return s;
}
