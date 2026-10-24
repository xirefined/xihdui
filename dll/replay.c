/* replay: draws the font-sheet text of one logged frame of the menu canvas through hdui, on a 4K back buffer, and
 * saves it as a BMP, to see menu text the way the game would show it without the game.
 *   replay.exe hdui-<v>.dll hdui_sheet.bin hdui_glyphs.bin quads.txt out.bmp [layout 0|1] [spacing sqex|<n>] [glyphs game|natural] [font bold|names]
 * quads.txt: one quad per line, as the game drew it on its 1010x568 canvas: x0 y0 x1 y1 u0 v0 u1 v1 colour (hex). */
#define COBJMACROS
#include <windows.h>
#include <d3d8.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z, rhw; DWORD c; float u, v; } vtx_t;
#define CW 1010
#define CH 568
#define BW 3840
#define BH 2160

int main(int argc, char **argv) {
    if (argc < 6) { printf("usage: replay dll sheet glyphs quads.txt out.bmp [layout] [spacing] [glyphs]\n"); return 2; }
    static uint8_t ref[0x10000];
    FILE *f = fopen(argv[2], "rb");
    if (!f) { printf("no sheet\n"); return 2; }
    fseek(f, -(long)sizeof ref, SEEK_END); fread(ref, 1, sizeof ref, f); fclose(f);
    static vtx_t quads[8192][4]; int nq = 0;
    f = fopen(argv[4], "r");
    if (!f) { printf("no quads\n"); return 2; }
    float x0, y0, x1, y1, u0, v0, u1, v1; unsigned c;
    while (nq < 8192 && fscanf(f, "%f %f %f %f %f %f %f %f %x", &x0, &y0, &x1, &y1, &u0, &v0, &u1, &v1, &c) == 9) {
        vtx_t q[4] = { { x0, y0, 0, 1, c, u0, v0 }, { x1, y0, 0, 1, c, u1, v0 }, { x0, y1, 0, 1, c, u0, v1 }, { x1, y1, 0, 1, c, u1, v1 } };
        memcpy(quads[nq++], q, sizeof q);
    }
    fclose(f);

    HMODULE m = LoadLibraryA(argv[1]);
    if (!m) { printf("no dll\n"); return 2; }
    int (*install)(void *, const char *, const char *) = (void *)GetProcAddress(m, "hdui_install");
    void (*layout)(int, int, float) = (void *)GetProcAddress(m, "hdui_layout");
    void (*style)(int, int, float, float) = (void *)GetProcAddress(m, "hdui_style");
    void (*glyphs)(int) = (void *)GetProcAddress(m, "hdui_glyphs");
    void (*stats)(double *) = (void *)GetProcAddress(m, "hdui_stats");

    WNDCLASSA wc = { 0 }; wc.lpfnWndProc = DefWindowProcA; wc.hInstance = GetModuleHandleA(NULL); wc.lpszClassName = "hdrp";
    RegisterClassA(&wc);
    HWND w = CreateWindowA("hdrp", "hdrp", WS_OVERLAPPEDWINDOW, 0, 0, 640, 360, NULL, NULL, wc.hInstance, NULL);
    IDirect3D8 *d3d = Direct3DCreate8(D3D_SDK_VERSION);
    D3DDISPLAYMODE dm; IDirect3D8_GetAdapterDisplayMode(d3d, 0, &dm);
    D3DPRESENT_PARAMETERS pp = { 0 };
    pp.BackBufferWidth = BW; pp.BackBufferHeight = BH; pp.BackBufferFormat = D3DFMT_X8R8G8B8; pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.Windowed = TRUE; pp.hDeviceWindow = w; pp.EnableAutoDepthStencil = TRUE; pp.AutoDepthStencilFormat = D3DFMT_D16;
    pp.Flags = D3DPRESENTFLAG_LOCKABLE_BACKBUFFER;
    IDirect3DDevice8 *dev = NULL;
    HRESULT hr = IDirect3D8_CreateDevice(d3d, 0, D3DDEVTYPE_HAL, w, D3DCREATE_SOFTWARE_VERTEXPROCESSING, &pp, &dev);
    if (FAILED(hr)) { printf("CreateDevice failed %#lx\n", hr); return 2; }

    /* the game's sheet (white, alpha from the DXT3 blocks), as fastdxt leaves it */
    IDirect3DTexture8 *font = NULL;
    IDirect3DDevice8_CreateTexture(dev, 256, 256, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &font);
    D3DLOCKED_RECT lr;
    IDirect3DTexture8_LockRect(font, 0, &lr, NULL, 0);
    for (int y = 0; y < 256; y++) for (int x = 0; x < 256; x++) {
        const uint8_t *b = ref + ((y >> 2) * 64 + (x >> 2)) * 16; int i = (y & 3) * 4 + (x & 3);
        ((uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch))[x] = ((uint32_t)(((b[i >> 1] >> ((i & 1) * 4)) & 15) * 17) << 24) | 0xffffff;
    }
    IDirect3DTexture8_UnlockRect(font, 0);
    if (install(dev, argv[2], argv[3]) != 0) { printf("install failed\n"); return 2; }
    int (*capture)(const char *, int) = (void *)GetProcAddress(m, "hdui_capture");
    if (getenv("HDUI_CAPTURE") && capture) capture(getenv("HDUI_CAPTURE"), 1);   /* for testing replay_cap */
    if (argc > 6) layout(atoi(argv[6]), -1, -1000);
    if (argc > 7) { if (!strcmp(argv[7], "sqex")) style(2, 1, -1000, -1); else style(2, 0, (float)atof(argv[7]), -1); }
    if (argc > 8) glyphs(!strcmp(argv[8], "natural"));
    void (*menufont)(int) = (void *)GetProcAddress(m, "hdui_menufont");
    if (argc > 9 && menufont) menufont(!strcmp(argv[9], "names"));

    IDirect3DTexture8 *cv = NULL; IDirect3DSurface8 *cvs = NULL, *bb = NULL, *zs = NULL;
    IDirect3DDevice8_CreateTexture(dev, CW, CH, 1, D3DUSAGE_RENDERTARGET, D3DFMT_A8R8G8B8, D3DPOOL_DEFAULT, &cv);
    IDirect3DTexture8_GetSurfaceLevel(cv, 0, &cvs);
    IDirect3DDevice8_GetRenderTarget(dev, &bb); IDirect3DDevice8_GetDepthStencilSurface(dev, &zs);
    vtx_t comp[4] = { { -0.5f, -0.5f, 0, 1, 0xffffffff, 0, 0 }, { BW - 0.5f, -0.5f, 0, 1, 0xffffffff, 1, 0 },
                      { -0.5f, BH - 0.5f, 0, 1, 0xffffffff, 0, 1 }, { BW - 0.5f, BH - 0.5f, 0, 1, 0xffffffff, 1, 1 } };
    for (int fr = 0; fr < 2; fr++) {                 /* the first frame lets hdui find the canvas */
        IDirect3DDevice8_SetRenderTarget(dev, cvs, NULL);
        IDirect3DDevice8_BeginScene(dev);
        IDirect3DDevice8_Clear(dev, 0, NULL, D3DCLEAR_TARGET, 0xff20204a, 1, 0);
        IDirect3DDevice8_SetVertexShader(dev, D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ZENABLE, D3DZB_FALSE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_LIGHTING, FALSE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, TRUE);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_SRCBLEND, D3DBLEND_SRCALPHA);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_DESTBLEND, D3DBLEND_INVSRCALPHA);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLOROP, D3DTOP_MODULATE2X);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ALPHAOP, D3DTOP_MODULATE4X);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_MINFILTER, D3DTEXF_LINEAR);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_MAGFILTER, D3DTEXF_LINEAR);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)font);
        for (int i = 0; i < nq; i++) IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, quads[i], sizeof(vtx_t));
        IDirect3DDevice8_EndScene(dev);
        IDirect3DDevice8_SetRenderTarget(dev, bb, zs);
        IDirect3DDevice8_BeginScene(dev);
        IDirect3DDevice8_SetRenderState(dev, D3DRS_ALPHABLENDENABLE, FALSE);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_COLOROP, D3DTOP_SELECTARG1);
        IDirect3DDevice8_SetTextureStageState(dev, 0, D3DTSS_ALPHAOP, D3DTOP_SELECTARG1);
        IDirect3DDevice8_SetTexture(dev, 0, (IDirect3DBaseTexture8 *)cv);
        IDirect3DDevice8_DrawPrimitiveUP(dev, D3DPT_TRIANGLESTRIP, 2, comp, sizeof comp[0]);
        IDirect3DDevice8_SetTexture(dev, 0, NULL);
        IDirect3DDevice8_EndScene(dev);
        if (fr == 0) IDirect3DDevice8_Present(dev, NULL, NULL, NULL, NULL);
    }
    double s[11]; stats(s);
    printf("%d quads, %g runs, %g glyphs laid out\n", nq, s[9], s[10]);

    /* the back buffer as a 24-bit BMP */
    if (FAILED(IDirect3DSurface8_LockRect(bb, &lr, NULL, D3DLOCK_READONLY))) { printf("lock failed\n"); return 2; }
    f = fopen(argv[5], "wb");
    uint32_t rowb = BW * 3, size = 54 + rowb * BH;
    uint8_t hdr[54] = { 'B', 'M' };
    memcpy(hdr + 2, &size, 4); uint32_t off = 54, dib = 40, wd = BW, ht = BH; uint16_t planes = 1, bpp = 24;
    memcpy(hdr + 10, &off, 4); memcpy(hdr + 14, &dib, 4); memcpy(hdr + 18, &wd, 4); memcpy(hdr + 22, &ht, 4);
    memcpy(hdr + 26, &planes, 2); memcpy(hdr + 28, &bpp, 2);
    fwrite(hdr, 1, 54, f);
    static uint8_t row[BW * 3];
    for (int y = BH - 1; y >= 0; y--) {
        const uint32_t *p = (const uint32_t *)((uint8_t *)lr.pBits + y * lr.Pitch);
        for (int x = 0; x < BW; x++) { row[x * 3] = p[x] & 255; row[x * 3 + 1] = (p[x] >> 8) & 255; row[x * 3 + 2] = (p[x] >> 16) & 255; }
        fwrite(row, 1, sizeof row, f);
    }
    fclose(f);
    IDirect3DSurface8_UnlockRect(bb);
    return 0;
}
