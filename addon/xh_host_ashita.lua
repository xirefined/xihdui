--[[
* xihdui on Ashita v4: what xh_app.lua asks of the loader (host.make), and the settings window. The DLL through LuaJIT's
* ffi; Windows' own calls (the registry, the window's size, the build's process, this process) through it too; Ashita's
* chat, commands, entities and its boot file (where the UI scale is kept for the next start).
--]]

require 'common';
local chat  = require 'chat';
local ffi   = require 'ffi';
local bit   = require 'bit';

local host = {};

ffi.cdef[[
    int xh_tune(const char* name, float v);
    const char* xh_tunes(void);
    int xh_install(void* dev, const char* atlas, const char* glyphs);
    int xh_uninstall(void);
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
    void xh_cursorstyle(int style);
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
    typedef void* HKEY;
    long __stdcall RegGetValueA(HKEY hkey, const char* subkey, const char* value, unsigned long flags, unsigned long* type, void* data, unsigned long* size);
    void xh_netwindow(int on);
    void xh_nettitle(const char *s);
    void xh_perf(double* out);
    void xh_pills(int under);
    int xh_log(const char* path, int frames);
    void xh_stats(double* out);
    int xh_canvas_log(const char* path, int frames);
    void xh_canvas_stats(double* out);
    int xh_uiscale(int w, int h);
    void xh_uiscale_info(double* out);
    int xh_capture(const char* path, int frames);
    int xh_fontdump(const char* path);
    int xh_harvest(const char* path, const char* dir);
    int xh_harvested(void);
    typedef struct { long left, top, right, bottom; } XH_RECT;
    int __stdcall GetClientRect(void* hwnd, XH_RECT* r);
]]

-- the game's window, its inside's size (Ashita knows the window)
local user32 = nil;
local function window_size()
    if (user32 == nil) then local ok, u = pcall(ffi.load, 'user32'); user32 = ok and u or false; end
    if (not user32) then return 0, 0; end
    local ok, hwnd = pcall(function () return AshitaCore:GetProperties():GetFinalFantasyHwnd(); end);
    local r = ffi.new('XH_RECT');
    if (ok and hwnd ~= nil and user32.GetClientRect(ffi.cast('void*', hwnd), r) ~= 0) then return r.right - r.left, r.bottom - r.top; end
    return 0, 0;
end

-- a REG_SZ of HKEY_LOCAL_MACHINE\<sub> (the game's own settings), or nil
local adv = nil;
local function reg_sz(sub, name)
    if (adv == nil) then local ok, a = pcall(ffi.load, 'advapi32'); adv = ok and a or false; end
    if (not adv) then return nil; end
    local buf, size = ffi.new('char[512]'), ffi.new('unsigned long[1]', 512);
    local r = adv.RegGetValueA(ffi.cast('HKEY', 0x80000002), sub, name, 0x2, nil, buf, size);   -- HKLM, REG_SZ
    if (r ~= 0) then return nil; end
    return ffi.string(buf);
end

-- an .ini's [section] key = value pairs (lower-case sections and keys), ';' and '#' lines skipped
local function read_ini(path)
    local f = io.open(path, 'rb'); if (f == nil) then return nil; end
    local text = f:read('*a'); f:close();
    local out, sec = {}, '';
    for line in text:gmatch('[^\r\n]+') do
        local s = line:match('^%s*%[([^%]]+)%]');
        if (s ~= nil) then sec = s:lower(); out[sec] = out[sec] or {};
        elseif (not line:match('^%s*[;#]')) then
            local k, v = line:match('^%s*([^=]-)%s*=%s*(.-)%s*$');
            if (k ~= nil and k ~= '') then out[sec] = out[sec] or {}; out[sec][k:lower()] = v; end
        end
    end
    return out, text;
end

-- the log Ashita wrote for this game: named by when it started (MM_DD_YYYY HH.MM.SS.txt), a second or two after this process
for _, d in ipairs({   -- (one at a time: another file of the addon's may have declared one already)
    'typedef struct { uint32_t lo, hi; } xh_filetime_t;',
    'typedef struct { uint16_t year, month, wday, day, hour, minute, second, ms; } xh_systime_t;',
    'void* GetCurrentProcess(void);',
    'int GetProcessTimes(void* p, void* made, void* ended, void* kernel, void* user);',
    'int FileTimeToLocalFileTime(const void* u, void* l);',
    'int FileTimeToSystemTime(const void* f, void* s);',
}) do pcall(ffi.cdef, d); end
local function own_log_start()
    local t, l, x, st = ffi.new('xh_filetime_t[1]'), ffi.new('xh_filetime_t[1]'), ffi.new('xh_filetime_t[3]'), ffi.new('xh_systime_t[1]');
    if (ffi.C.GetProcessTimes(ffi.C.GetCurrentProcess(), t, x, x + 1, x + 2) == 0) then return nil; end
    if (ffi.C.FileTimeToLocalFileTime(t, l) == 0 or ffi.C.FileTimeToSystemTime(l, st) == 0) then return nil; end
    return os.time({ year = st[0].year, month = st[0].month, day = st[0].day, hour = st[0].hour, min = st[0].minute, sec = st[0].second });
end

-- the boot file Ashita started this game with: the one its log for this start names; without that log, the one of
-- config\boot's .ini files whose window and menu resolution and boot script are the ones loaded now (Ashita keeps them
-- as 'boot'), when only one is
local boot_found = false;                     -- (found once: the game started with it and keeps it)
local function find_boot_file()
    local cm = AshitaCore:GetConfigurationManager();
    local root = AshitaCore:GetInstallPath():gsub('[\\/]$', '');
    local dir = root .. '\\config\\boot';
    local tok, started = pcall(own_log_start);
    local lok, lf = pcall(ashita.fs.get_dir, root .. '\\logs', '.*.txt', true);
    local best, gap = nil, 60;
    for _, f in ipairs(tok and started ~= nil and lok and type(lf) == 'table' and lf or {}) do
        local name = f:match('[^\\/]+$') or f;
        local mo, d, y, h, mi, sec = name:match('^(%d+)_(%d+)_(%d+) (%d+)%.(%d+)%.(%d+)%.txt$');
        if (mo ~= nil) then
            local dt = os.difftime(os.time({ year = tonumber(y), month = tonumber(mo), day = tonumber(d), hour = tonumber(h), min = tonumber(mi), sec = tonumber(sec) }), started);
            if (dt >= -2 and dt < gap) then best, gap = name, dt; end
        end
    end
    local g = best ~= nil and io.open(root .. '\\logs\\' .. best, 'rb') or nil;
    if (g ~= nil) then
        local head = g:read(4096) or ''; g:close();
        local ini = head:match('Ashita Config Script: [\\/]?boot[\\/]([^\r\n]+%.ini)');
        local e = ini ~= nil and io.open(dir .. '\\' .. ini, 'rb') or nil;
        if (e ~= nil) then e:close(); return dir .. '\\' .. ini; end
    end
    local want = { ['0001'] = cm:GetString('boot', 'ffxi.registry', '0001'), ['0002'] = cm:GetString('boot', 'ffxi.registry', '0002'),
                   ['0037'] = cm:GetString('boot', 'ffxi.registry', '0037'), ['0038'] = cm:GetString('boot', 'ffxi.registry', '0038') };
    local script = cm:GetString('boot', 'ashita.boot', 'script');
    local hits = {};
    local ok, files = pcall(ashita.fs.get_dir, dir, '.*.ini', true);
    for _, f in ipairs(ok and type(files) == 'table' and files or {}) do
        local name = f:match('[^\\/]+$') or f;
        if (name:lower():match('%.ini$')) then
            local ini = read_ini(dir .. '\\' .. name);
            local reg, boot = ini and ini['ffxi.registry'] or {}, ini and ini['ashita.boot'] or {};
            local same = true;
            for k, v in pairs(want) do if (tostring(reg[k]) ~= tostring(v)) then same = false; end end
            if (same and (script == nil or tostring(boot.script) == tostring(script))) then hits[#hits + 1] = dir .. '\\' .. name; end
        end
    end
    return #hits == 1 and hits[1] or nil;
end
local function boot_file()
    if (boot_found == false) then local ok, f = pcall(find_boot_file); boot_found = ok and f or nil; end
    return boot_found;
end

-- writes the menu resolution into the boot file, those two lines only (the rest as it was), after a copy of the file
-- as it was (<file>.xihdui-bak, the first time); nil when written, else what to say
local function boot_write(file, mw, mh)
    local _, text = read_ini(file);
    if (text == nil) then return ('%s could not be read.'):fmt(file); end
    local bak = file .. '.xihdui-bak';
    local e = io.open(bak, 'rb');
    if (e ~= nil) then e:close() else local b = io.open(bak, 'wb'); if (b ~= nil) then b:write(text); b:close(); end end
    -- (the settings Ashita has in memory, what other addons read; first: it writes the file too, in its own spacing)
    local cm = AshitaCore:GetConfigurationManager();
    pcall(function () cm:SetValue('boot', 'ffxi.registry', '0037', tostring(mw)); cm:SetValue('boot', 'ffxi.registry', '0038', tostring(mh)); end);
    local sec, done, out = '', {}, {};
    for line, nl in text:gmatch('([^\r\n]*)(\r?\n?)') do
        if (line == '' and nl == '') then break; end
        local s = line:match('^%s*%[([^%]]+)%]');
        if (s ~= nil) then
            if (sec == 'ffxi.registry') then   -- (a key the section did not have: added at its end)
                for k, v in pairs({ ['0037'] = mw, ['0038'] = mh }) do if (not done[k]) then out[#out + 1] = ('%s = %d%s'):fmt(k, v, nl); done[k] = true; end end
            end
            sec = s:lower();
        elseif (sec == 'ffxi.registry') then
            local pre, k = line:match('^(%s*)(003[78])%s*=');
            if (k ~= nil) then line = ('%s%s = %d'):fmt(pre, k, k == '0037' and mw or mh); done[k] = true; end
        end
        out[#out + 1] = line .. nl;
    end
    if (not done['0037'] and not done['0038'] and sec ~= 'ffxi.registry') then   -- (no such section in the file: added)
        out[#out + 1] = '\r\n[ffxi.registry]\r\n'; sec = 'ffxi.registry';
    end
    if (sec == 'ffxi.registry') then   -- (the section last in the file)
        for k, v in pairs({ ['0037'] = mw, ['0038'] = mh }) do if (not done[k]) then out[#out + 1] = ('\r\n%s = %d\r\n'):fmt(k, v); done[k] = true; end end
    end
    local f = io.open(file, 'wb');
    if (f == nil) then return ('%s could not be written (is it read-only?).'):fmt(file); end
    f:write(table.concat(out)); f:close();
    return nil;
end

-- imguiscale (its own addon): whether it is loaded (looked at once a second: Ashita's AddonManager, a global of its own,
-- not one of AshitaCore's), the scale it has set, and setting it
local imgui = nil;
local imgui_seen, imgui_at = false, -9;
local function imgui_state()
    if (os.clock() - imgui_at > 1) then
        imgui_at = os.clock();
        local ok, on = pcall(function () return AddonManager:IsLoaded('imguiscale'); end);
        imgui_seen = ok and on == true;
    end
    local ok, v = pcall(function () return imgui.GetStyle().FontScaleDpi; end);
    return { loaded = imgui_seen, now = ok and type(v) == 'number' and v or 1 };
end
local function imgui_set(n) AshitaCore:GetChatManager():QueueCommand(-1, ('/imguiscale %.2f'):format(n)); end

for _, d in ipairs({
    'typedef struct { uint32_t cb; char rest[64]; } xh_startup_t;',
    'typedef struct { void* process; void* thread; uint32_t pid, tid; } xh_process_t;',
    'int CreateProcessA(const char* app, char* line, void* pa, void* ta, int inherit, uint32_t flags, void* env, const char* dir, void* si, void* pi);',
    'uint32_t WaitForSingleObject(void* h, uint32_t ms);',
    'int CloseHandle(void* h);',
    'uint32_t GetCurrentProcessId(void);',
    'uint32_t GetModuleFileNameA(void* mod, char* out, uint32_t n);',
}) do pcall(ffi.cdef, d); end

-- what xh_app.lua asks of Ashita: addon is the addon table (name, version, path); ui the settings window (xh_ui.lua)
function host.make(addon, ui, imgui_module)
    imgui = imgui_module;
    local H = { version = addon.version, dir = addon.path:gsub('[\\/]+$', ''), cmd = '/xh', reload_words = '/addon reload xihdui' };
    H.update = require 'xiupdate';
    H.report = require 'xireport';     -- (the suite's /xh report: what an issue needs, on the clipboard)
    function H.say(msg) print(chat.header(addon.name):append(chat.message(msg))); end
    function H.warn(msg) print(chat.header(addon.name):append(chat.error(msg))); end
    H.caution = H.warn;                -- (said in red, not into the remote log)
    local function queue(c) AshitaCore:GetChatManager():QueueCommand(-1, c); end
    function H.reload() queue('/addon reload xihdui'); end
    function H.screenshot() queue('/screenshot'); end
    function H.load_driver() queue('/addon load xitest'); end
    function H.load_dll(path)
        local ok, l = pcall(ffi.load, path);
        if (not ok) then return nil, l; end
        return l;
    end
    function H.device() return ffi.cast('void*', AshitaCore:GetDirect3DDevice()); end
    function H.doubles(n) return ffi.new('double[?]', n); end
    function H.str(p) return p ~= nil and ffi.string(p) or ''; end
    -- (a folder's file names: Ashita's listing takes a regular expression)
    function H.files(d) local ok, f = pcall(ashita.fs.get_dir, d, '.*', true); return ok and type(f) == 'table' and f or nil; end
    function H.dir_exists(d) return ashita.fs.exists(d); end
    H.window_size = window_size;
    H.reg_sz = reg_sz;
    local proc = nil;                  -- the build's window, while it is open
    function H.spawn(line, d)
        local si, pi, buf = ffi.new('xh_startup_t[1]'), ffi.new('xh_process_t[1]'), ffi.new('char[?]', #line + 1, line);
        si[0].cb = ffi.sizeof('xh_startup_t');
        if (ffi.C.CreateProcessA(nil, buf, nil, nil, 0, 0x10, nil, d, si, pi) == 0) then return false; end   -- (0x10: a console of its own)
        ffi.C.CloseHandle(pi[0].thread);
        proc = pi[0].process;
        return true;
    end
    function H.spawned()
        if (proc == nil) then return -1; end
        if (ffi.C.WaitForSingleObject(proc, 0) ~= 0) then return 0; end
        ffi.C.CloseHandle(proc); proc = nil;
        return 1;
    end
    function H.spawn_release() if (proc ~= nil) then ffi.C.CloseHandle(proc); proc = nil; end end
    function H.pid() return ffi.C.GetCurrentProcessId(); end
    function H.exe_name()
        local buf = ffi.new('char[260]');
        return ffi.C.GetModuleFileNameA(nil, buf, 260) > 0 and ffi.string(buf):match('([^\\/]+)$') or '?';
    end
    -- the game's entities (for the names hidden): yourself, and every one by its index (players have spawn flag 0x01)
    function H.self_index() return AshitaCore:GetMemoryManager():GetParty():GetMemberTargetIndex(0); end
    function H.self_name() return AshitaCore:GetMemoryManager():GetParty():GetMemberName(0); end
    function H.each_entity(f)
        local ent = AshitaCore:GetMemoryManager():GetEntity();
        for i = 0, 2303 do
            local name = ent:GetName(i);
            if (name ~= nil and name ~= '') then f(i, name, bit.band(ent:GetSpawnFlags(i) or 0, 0x01) ~= 0); end
        end
    end
    -- the UI scale kept for the next start: Ashita's boot file, its menu resolution (0037 and 0038)
    H.scale = {
        where = 'your Ashita boot file (its menu resolution, 0037 and 0038)',
        where_short = 'your Ashita boot file',
        not_found = 'Your Ashita boot file could not be found, so the UI scale was not saved.',
        file = boot_file,
        width = function (file) local ini = read_ini(file); return ini and ini['ffxi.registry'] and tonumber(ini['ffxi.registry']['0037']) or 0; end,
        write = boot_write,
    };
    -- (the end of /xh status: Ashita's windows, imguiscale's)
    function H.status_lines()
        local im = imgui_state();
        return { im.loaded and ('Ashita windows: imguiscale, %.2f.'):format(im.now) or 'Ashita windows: imguiscale is not loaded.' };
    end
    function H.settings_window() ui.open[1] = not ui.open[1]; end
    H.imgui_state, H.imgui_set = imgui_state, imgui_set;
    return H;
end

return host;
