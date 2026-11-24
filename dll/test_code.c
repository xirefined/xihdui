/* hdui's finding of the game's code (ffx_find in hdui.c), on an unpacked FFXiMain.dll image mapped and relocated as
 * the game loads it: the Window Effect's two places and N found and switched on and off, the font table found; then
 * the same with the game's code moved up 0x35 bytes (as a game update adding code before it would: the calls within
 * it still meet, the data stays put), and refused when a byte of what it looks for differs or it is there twice.
 * Needs no Direct3D. The image is the 2026-10-05 build's (never committed).
 * usage: test_code.exe <xihdui dll> <image.bin> [load address, hex] */
#include <windows.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>

static int fails;
#define CHECK(c, ...) do { if (c) printf("ok    "); else { printf("FAIL  "); fails++; } printf(__VA_ARGS__); printf("\n"); } while (0)

/* the image's relocations applied for where it was mapped; how many */
static int relocate(uint8_t *base) {
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
    DWORD delta = (DWORD)(base - (uint8_t *)nt->OptionalHeader.ImageBase);
    IMAGE_DATA_DIRECTORY dd = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_BASERELOC];
    IMAGE_SECTION_HEADER *sec = IMAGE_FIRST_SECTION(nt);
    DWORD from = dd.VirtualAddress;                 /* (the unpacked image's blocks start at its .reloc section) */
    int n = 0;
    for (int i = 0; i < nt->FileHeader.NumberOfSections; i++)
        if (!memcmp(sec[i].Name, ".reloc", 6)) from = sec[i].VirtualAddress;
    if (!delta || !dd.VirtualAddress) return 0;
    for (DWORD off = 0; from + off < dd.VirtualAddress + dd.Size; ) {
        IMAGE_BASE_RELOCATION *blk = (IMAGE_BASE_RELOCATION *)(base + from + off);
        if (!blk->SizeOfBlock) break;
        WORD *e = (WORD *)(blk + 1);
        DWORD count = (blk->SizeOfBlock - sizeof *blk) / 2;
        for (DWORD i = 0; i < count; i++)
            if ((e[i] >> 12) == IMAGE_REL_BASED_HIGHLOW) { *(DWORD *)(base + blk->VirtualAddress + (e[i] & 0xFFF)) += delta; n++; }
        off += blk->SizeOfBlock;
    }
    return n;
}

/* whether the bytes of a that differ from b (both .text, from 0x1000, len long) are all within the sites: pairs of
 * address in the image and length, ending in 0; and at least one differs */
static int diffs_only_at(const uint8_t *a, const uint8_t *b, size_t len, const uint32_t *sites) {
    int any = 0;
    for (size_t i = 0; i < len; i++) {
        if (a[i] == b[i]) continue;
        uint32_t rva = (uint32_t)i + 0x1000;
        int ok = 0;
        for (const uint32_t *s = sites; *s; s += 2) if (rva >= s[0] && rva < s[0] + s[1]) ok = 1;
        if (!ok) { printf("      differs at 0x%x\n", rva); return 0; }
        any = 1;
    }
    return any;
}

static HMODULE g_dll;
/* a call at p into hdui's DLL */
static int calls_hdui(const uint8_t *p) {
    if (p[0] != 0xE8) return 0;
    const uint8_t *to = p + 5 + *(const int32_t *)(p + 1);
    HMODULE h = NULL;
    return GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)to, &h) && h == g_dll;
}

/* the font table as hdui_fontdump found it (its file's first line), or 0 */
static uintptr_t font_table(int (*dump)(const char *)) {
    char tmp[MAX_PATH], path[MAX_PATH], line[256]; void *img = NULL, *t = NULL;
    GetTempPathA(MAX_PATH, tmp); snprintf(path, sizeof path, "%shdui-test-fonts.txt", tmp);
    if (dump(path) < 0) return 0;
    FILE *f = fopen(path, "r");
    if (!f) return 0;
    if (!fgets(line, sizeof line, f) || sscanf(line, "# FFXiMain at %p, fonts at %p", &img, &t) != 2) t = NULL;
    fclose(f); DeleteFileA(path);
    return (uintptr_t)t;
}

int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IONBF, 0);
    if (argc < 3) { printf("usage: test_code.exe <xihdui dll> <image.bin> [load address]\n"); return 2; }
    unsigned long want = argc > 3 ? strtoul(argv[3], NULL, 16) : 0x10000000;
    FILE *f = fopen(argv[2], "rb");
    if (!f) { printf("cannot open %s\n", argv[2]); return 2; }
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    /* (mapped before the DLL is loaded: the DLL could take the game's address) */
    uint8_t *base = VirtualAlloc((void *)want, n, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
    if (base != (uint8_t *)want) { printf("could not map at 0x%08lx\n", want); return 2; }
    if (fread(base, 1, n, f) != (size_t)n) { printf("cannot read %s\n", argv[2]); return 2; }
    fclose(f);
    printf("image at 0x%08lx (%d relocations applied)\n", want, relocate(base));
    g_dll = LoadLibraryA(argv[1]);
    int (*code)(void *, int) = g_dll ? (void *)GetProcAddress(g_dll, "hdui_code_image") : NULL;
    int (*dump)(const char *) = g_dll ? (void *)GetProcAddress(g_dll, "hdui_fontdump") : NULL;
    if (!code || !dump) { printf("FAIL  cannot load %s or its hdui_code_image / hdui_fontdump\n", argv[1]); return 1; }

    /* 2026-10-05's places: N's store (its address at +10), the opening and closing time calls, the font getter */
    const uint32_t NSTORE = 0x199542, OPEN = 0x11966c, CLOSE = 0x1177a2, FONTGET = 0x1c8c30, FONTS = 0x662e50;
    uint8_t *text = base + 0x1000;
    const size_t textLen = 0x32762e, D = 0x35;      /* (.text's size: its section has room after it) */
    uint8_t *before = malloc(textLen);
    memcpy(before, text, textLen);
    uintptr_t want_fonts = (uintptr_t)base + FONTS;
    CHECK(*(uint32_t *)(base + NSTORE + 10) - (uintptr_t)base < (uint32_t)n, "the image is the 2026-10-05 build's (N's store where it was)");

    #define SITES(d) (const uint32_t[]){ OPEN + (d), 5, CLOSE + (d), 5, 0 }
    CHECK(code(base, 1) == 1 && calls_hdui(base + OPEN) && calls_hdui(base + CLOSE) && diffs_only_at(text, before, textLen, SITES(0)),
          "Window Effect: hdui's at both places (0x%x, 0x%x), nothing else changed", OPEN, CLOSE);
    CHECK(code(base, 0) == 0 && !memcmp(text, before, textLen), "Window Effect off: the game's code exactly as it was");
    int (*scale)(void) = (void *)GetProcAddress(g_dll, "hdui_uiscale_sites");
    CHECK(scale && scale() == 7, "UI scale: its seven places found, each once (%d)", scale ? scale() : -1);
    uintptr_t ft = font_table(dump);
    CHECK(ft == want_fonts, "font table found through its getter (0x%x): %p", FONTGET, (void *)ft);

    /* a game update that moves the code */
    memmove(text + D, text, textLen);
    memset(text, 0xCC, D);
    uint8_t *moved = malloc(textLen);
    memcpy(moved, text, textLen);
    CHECK(code(base, 1) == 1 && calls_hdui(base + OPEN + D) && calls_hdui(base + CLOSE + D) && diffs_only_at(text, moved, textLen, SITES(D)),
          "moved code: the Window Effect goes in at its new place");
    CHECK(code(base, 0) == 0 && !memcmp(text, moved, textLen), "moved code: and comes out exactly");
    CHECK(font_table(dump) == want_fonts, "moved code: the font table found (the data stays put)");
    /* code it is not sure of: a byte of N's store changed (its 25), or the opening's pattern there twice */
    base[NSTORE + D + 8] ^= 0xff;
    int r1 = code(base, 1);
    base[NSTORE + D + 8] ^= 0xff;
    CHECK(r1 == 0 && !memcmp(text, moved, textLen), "moved code: refused when a byte of N's store differs (nothing written)");
    memcpy(text, base + OPEN + D, 20);
    CHECK(code(base, 1) == 0, "moved code: refused when the opening's pattern is there twice");
    CHECK(!memcmp(text + D, moved + D, textLen - D), "moved code: (nothing written)");
    base[FONTGET + D + 11] ^= 0xff;
    CHECK(font_table(dump) == 0, "moved code: no font table when a byte of its getter differs");
    base[FONTGET + D + 11] ^= 0xff;

    memcpy(text, before, textLen);
    CHECK(code(NULL, 0) == 0, "back to the game's module (none here)");
    printf(fails ? "%d failed\n" : "all passed\n", fails);
    free(before); free(moved);
    return fails != 0;
}
