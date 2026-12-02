--[[
* xihdui - the DLL's exports the addon calls, declared once for both loaders. Ashita: ffi.cdef(cdef.text), then ffi.load.
* Windower (plain Lua 5.1, no ffi): cdef.signatures() makes each declaration a signature for the DLL's Lua module, whose
* one caller calls any of them (dll/windower/lua_module.c). Every argument is four bytes and every result an int, an
* unsigned, a float, a C string, a pointer (as a number) or nothing (the module needs that). Plain Lua 5.1.
--]]

local cdef = {};

cdef.text = [[
    int xh_tune(const char* name, float v);
    const char* xh_tunes(void);
    int xh_install(void* dev, const char* atlas, const char* glyphs);
    int xh_uninstall(void);
    int xh_uninstall_later(void);
    void xh_config(int swap, int top, int mips, float nudge);
    void xh_style(int set, int sqex, float tracking, float size);
    void xh_active(int on);
    void xh_glyphs(int natural);
    void xh_net(float size, int show);
    int xh_textures(const char* path);
    void xh_iconsize(float size);
    void xh_netarrows(int show);
    void xh_netfade(int on);
    void xh_wordspace(int on);
    void xh_targetrowon(int on);
    void xh_netdist(int on);
    void xh_shape(int on);
    void xh_banners(int on);
    void xh_stars(int on);
    void xh_hidenames(int all, const char* list);
    void* xh_preview(const char* text, int w, int h);
    int xh_helptext(const char* path);
    int xh_bigfont(const char* path);
    void xh_winspeed(float k);
    int xh_old_copies(void);
    int xh_older_refused(void);
    const char* xh_older_path(void);
    void xh_macronames(int on);
    int xh_helplog(const char* path);
    void xh_helpscroll(int revamped);
    void xh_prompt(int place, int style, int keycap);
    void xh_viewhint(int on, int pad);
    void xh_netwindow(int on);
    void xh_nettitle(const char *s);
    void xh_perf(double* out);
    void xh_pills(int under);
    int xh_log(const char* path, int frames);
    void xh_stats(double* out);
    int xh_canvas_log(const char* path, int frames);
    void xh_canvas(int on);
    void xh_canvas_stats(double* out);
    int xh_uiscale(int w, int h);
    void xh_uiscale_info(double* out);
    int xh_capture(const char* path, int frames);
    int xh_fontdump(const char* path);
    int xh_harvest(const char* path, const char* dir);
    int xh_harvested(void);
    int xh_pid(void);
    int xh_exe_name(char* out, int n);
    int xh_reg_sz(const char* sub, const char* name, char* out, int n);
    int xh_window_size(double* out);
    int xh_spawn(const char* line, const char* dir);
    int xh_spawned(void);
    void xh_spawn_release(void);
]];

-- Windower: the exports its module makes on the calling thread, at once. They touch no device and none of the game's
-- code: the process, a program started, a flag set, a look constant, counters read. Every other is posted to the game's
-- render thread and made at its next frame (dll/render_call.h), as Windower's Lua runs on a thread of its own: the Lua
-- goes on, or, for a result, its coroutine waits (windower/xihdui/xihdui.lua). Ashita: unused.
cdef.direct = {
    xh_pid = true, xh_exe_name = true, xh_reg_sz = true, xh_spawn = true, xh_spawned = true, xh_spawn_release = true,
    xh_uninstall_later = true, xh_older_refused = true, xh_older_path = true, xh_old_copies = true, xh_harvested = true,
    xh_stats = true, xh_canvas_stats = true, xh_perf = true, xh_tunes = true, xh_tune = true,
};

-- a C type as the module takes it: i an integer, f a float, s a string, b a buffer (any array), p a pointer; nil not
-- one it can take
local function arg_kind(t)
    t = t:gsub('^%s+', ''):gsub('%s+$', ''):gsub('^const%s+', ''):gsub('%s+', ' '):gsub(' %*', '*');
    if (t == 'int' or t == 'unsigned' or t == 'unsigned int' or t == 'uint32_t' or t == 'int32_t' or t == 'uintptr_t' or t == 'short'
        or t == 'DWORD' or t == 'BOOL') then return 'i'; end
    if (t == 'float') then return 'f'; end
    if (t == 'char*') then return 's'; end   -- (const char*: a string in; char*: a buffer out, told apart below)
    if (t == 'void*') then return 'p'; end
    if (t:match('^%a[%w_]*%*$')) then return 'b'; end
    return nil;
end
-- (a result: const char* comes back as a string, nil for NULL; void* as a number, its address)
local RESULT = { void = 'v', int = 'i', unsigned = 'u', float = 'f', short = 'i', DWORD = 'u', BOOL = 'i', ['const char*'] = 's', ['void*'] = 'u' };

-- { name = signature } for every declaration (Windower's module: bind(name, signature)); error names the one it cannot
function cdef.signatures(text)
    local out = {};
    for line in (text or cdef.text):gmatch('[^\n]+') do
        local ret, name, args = line:match('^%s*([%w_ ]-%**)%s*([%w_]+)%((.-)%);%s*$');
        if (name ~= nil) then
            ret = ret:gsub('%s+$', ''):gsub('%s*%*', '*');
            local sig = RESULT[ret];
            if (sig == nil) then error(('cdef: %s returns %s'):format(name, ret)); end
            if (args ~= 'void' and args ~= '') then
                for a in (args .. ','):gmatch('([^,]+),') do
                    local ty = a:gsub('[%w_]+%s*$', '');   -- (its name dropped)
                    local k = arg_kind(ty);
                    if (k == 's' and not ty:match('const')) then k = 'b'; end
                    if (k == nil) then error(('cdef: %s takes %s'):format(name, a)); end
                    sig = sig .. k;
                end
            end
            out[name] = sig;
        end
    end
    return out;
end

return cdef;
