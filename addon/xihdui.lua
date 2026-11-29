--[[
* xihdui - HD text for FINAL FANTASY XI: nameplates, damage numbers and menus drawn again at full resolution, without
* changing any game file.
*
*   /xh                    opens the settings window
*   /xh status             what is in HD right now
*   /xh uiscale [n]        the UI scale; with n, the menus at it, and saved (Ashita's boot file)
*   /xh <setting> <value>  changes one setting (see /xh help); remembered in xihdui.cfg
*   /xh sqex | reset       Square Enix's look in HD | xihdui's defaults
*   /xh on | off           HD text on or off
*
*   /xh update [on|off|now] the once-a-day check for a newer release on GitHub (it only tells you)
*
*   /xh build              builds the HD files again (build.cmd, with the fonts chosen last time), then reloads
*
* Files in this folder: xihdui-<version>.dll (versioned: a running game keeps an old one loaded, switched off),
* hdui_core.lua (settings), hdui_ui.lua (window), build.cmd and builder\ (the build). Made on this PC by build.cmd
* (never shipped: they come from the game's files and your fonts): hdui_sheet.bin and hdui_glyphs.bin (needed),
* hdui_textures.bin, hdui_bigfont.bin, hdui_help.bin, hdui_harvest.txt, hdui_build.txt; ref\ (the game's textures
* xihdui saves from its memory for the next build) and build\ (the build's work).
--]]

addon.name      = 'xihdui';
addon.author    = 'petreman';
addon.version   = '0.16.102';
addon.desc      = 'HD text for FFXI: nameplates, damage numbers and menus drawn again at full resolution.';
addon.link      = 'https://github.com/petreman/xihdui';

require 'common';
local chat  = require 'chat';
local ffi   = require 'ffi';
local bit   = require 'bit';
local imgui = require 'imgui';
local core  = require 'hdui_core';
local ui    = require 'hdui_ui';
local update = require 'xiupdate';
local report = require 'xireport';   -- (the suite's /xh report: what an issue needs, on the clipboard)

ffi.cdef[[
    int hdui_tune(const char* name, float v);
    const char* hdui_tunes(void);
    int hdui_install(void* dev, const char* atlas, const char* glyphs);
    int hdui_uninstall(void);
    void hdui_config(int swap, int top, int mips, float nudge);
    void hdui_style(int set, int sqex, float tracking, float size);
    void hdui_active(int on);
    void hdui_glyphs(int natural);
    void hdui_net(float size, int show);
    int hdui_textures(const char* path);
    void hdui_iconsize(float size);
    void hdui_netarrows(int show);
    void hdui_netfade(int on);
    void hdui_wordspace(int on);
    void hdui_cursorstyle(int style);
    void hdui_targetrowon(int on);
    void hdui_netdist(int on);
    void hdui_shape(int on);
    void hdui_banners(int on);
    void hdui_stars(int on);
    void hdui_hidenames(int all, const char* list);
    void* hdui_preview(const char* text, int w, int h);
    int hdui_helptext(const char* path);
    int hdui_bigfont(const char* path);
    void hdui_winspeed(float k);
    int hdui_old_copies(void);
    int hdui_older_refused(void);
    const char* hdui_older_path(void);
    void hdui_macronames(int on);
    int hdui_helplog(const char* path);
    void hdui_helpscroll(int revamped);
    void hdui_prompt(int place, int style, int keycap);
    void hdui_viewhint(int on, int pad);
    typedef void* HKEY;
    long __stdcall RegGetValueA(HKEY hkey, const char* subkey, const char* value, unsigned long flags, unsigned long* type, void* data, unsigned long* size);
    void hdui_netwindow(int on);
    void hdui_nettitle(const char *s);
    void hdui_perf(double* out);
    void hdui_pills(int under);
    int hdui_log(const char* path, int frames);
    void hdui_stats(double* out);
    int hdui_canvas_log(const char* path, int frames);
    void hdui_canvas_stats(double* out);
    int hdui_uiscale(int w, int h);
    void hdui_uiscale_info(double* out);
    int hdui_capture(const char* path, int frames);
    int hdui_fontdump(const char* path);
    int hdui_harvest(const char* path, const char* dir);
    int hdui_harvested(void);
    typedef struct { long left, top, right, bottom; } XH_RECT;
    int __stdcall GetClientRect(void* hwnd, XH_RECT* r);
]]

local lib = nil;
local dir = addon.path:gsub('[\\/]+$', '');
local cfgpath = dir .. '\\xihdui.cfg';
core.dir = dir;

-- messages go to the chat log, and to the remote log while a remote command runs (see remote below)
local sink = nil;
local function say(msg) print(chat.header(addon.name):append(chat.message(msg))); if (sink) then sink[#sink + 1] = msg; end end
local function warn(msg) print(chat.header(addon.name):append(chat.error(msg))); if (sink) then sink[#sink + 1] = 'error: ' .. msg; end report.note(msg); end
local function save() core.save(cfgpath); end

-- The game's gamepad settings (the registry: FFXI's own config tool writes them; read only): which button is bound to
-- the window's options (padsin000, its 9th entry), and whether the pad is read as XInput (padmode000, its 6th flag).
-- Its place on the pad, for the menu hint's "+": 0 bottom, 1 right, 2 left, 3 top; nil if not a face button.
local function read_pad_binding()
    local ok, adv = pcall(ffi.load, 'advapi32');
    if (not ok) then return nil; end
    local function get(sub, name)
        local buf, size = ffi.new('char[512]'), ffi.new('unsigned long[1]', 512);
        local r = adv.RegGetValueA(ffi.cast('HKEY', 0x80000002), sub, name, 0x2, nil, buf, size);   -- HKLM, REG_SZ
        if (r ~= 0) then return nil; end
        return ffi.string(buf);
    end
    for _, region in ipairs({ 'PlayOnlineUS', 'PlayOnlineEU', 'PlayOnline' }) do
        local sub = ('SOFTWARE\\%s\\SquareEnix\\FinalFantasyXI'):fmt(region);   -- (a 32-bit game: WOW6432Node)
        local sin, mode = get(sub, 'padsin000'), get(sub, 'padmode000');
        if (sin ~= nil) then
            local ids, flags = {}, {};
            for n in sin:gmatch('%-?%d+') do ids[#ids + 1] = tonumber(n); end
            for n in (mode or ''):gmatch('%-?%d+') do flags[#flags + 1] = tonumber(n); end
            local id = ids[9];
            if (id == nil or id < 0 or id > 3) then return nil; end
            if (flags[6] == 1) then return ({ [0] = 1, [1] = 2, [2] = 3, [3] = 0 })[id]; end   -- XInput: B, X, Y, A
            return ({ [0] = 2, [1] = 0, [2] = 1, [3] = 3 })[id];                                 -- DirectInput: square, cross, circle, triangle
        end
    end
    return nil;
end

-- automatic: the button while the controller is used, the + while the keyboard is
local function input_used(pad)
    if (core.pad_in_use == pad) then return; end
    core.pad_in_use = pad;
    if (lib ~= nil and core.values.prompts == 'auto') then core.apply_prompt(lib); end
end
-- (a key pressed, not released: lParam's top bit clear; a controller's button pressed, its digital buttons only: the
-- events also report the sticks and triggers, whose drift would keep it the controller's)
ashita.events.register('key', 'prompt_key_cb', function (e)
    local lp = e.lparam;   -- (its top bit set, as an unsigned or a negative number: a key released)
    if (lp == nil or (lp >= 0 and lp < 0x80000000)) then input_used(false); end
end);
-- (the game reads the keyboard through DirectInput: its keys may never come as window messages)
ashita.events.register('key_data', 'prompt_keydata_cb', function (e)
    if (e.down) then input_used(false); end
end);
ashita.events.register('xinput_button', 'prompt_xinput_cb', function (e)
    if (e.button ~= nil and e.button >= 0 and e.button < 16 and (e.state or 0) ~= 0) then input_used(true); end
end);
ashita.events.register('dinput_button', 'prompt_dinput_cb', function (e)
    if (e.button ~= nil and e.button >= 0 and e.button < 32 and (e.state or 0) ~= 0) then input_used(true); end
end);

-- boot.log: each step of starting up and the first frames, written as they happen, to see where a crash happens
local bootlog = io.open(dir .. '\\boot.log', 'w');
local function step(what)
    if (bootlog == nil) then return; end
    bootlog:write(('%s %s\n'):fmt(os.date('%H:%M:%S'), what)); bootlog:flush();
end
local boot_frames = 0;

-- Older DLLs are deleted once nothing holds them (a still-loaded one fails to delete, and goes next launch).
local dllname = ('xihdui-%s.dll'):fmt(addon.version);
-- (the folder's xihdui-*.dll but this one; where Ashita cannot list it, every version up to this one's minor, 0.0.0 to
-- 0.<minor>.199)
local function remove_old_dlls()
    local ok, files = pcall(ashita.fs.get_dir, dir, '.*.dll', true);   -- (a regular expression; this one's own is there)
    if (ok and type(files) == 'table' and #files > 0) then
        for _, f in ipairs(files) do
            local name = f:match('[^\\/]+$') or f;
            if (name:lower():match('^xihdui%-[%d%.]+%.dll$') and name ~= dllname) then os.remove(dir .. '\\' .. name); end
        end
        return;
    end
    local major, minor = addon.version:match('^(%d+)%.(%d+)');
    major, minor = tonumber(major) or 0, tonumber(minor) or 0;
    for mi = 0, minor do
        for pa = 0, 199 do
            local v = ('%d.%d.%d'):fmt(major, mi, pa);
            if (v ~= addon.version) then os.remove(('%s\\xihdui-%s.dll'):fmt(dir, v)); end
        end
    end
end

-- The UI scale (the settings window's General page): the game lays its menus out at Ashita's menu resolution (its boot
-- file's 0037 and 0038) and stretches them to the window, so the scale is the window's width over the menus'. The game
-- takes it once, as it starts; uiscale.c changes it as the game runs, and it is written to the boot file for the next start.
local user32 = nil;
local function window_size()
    if (user32 == nil) then local ok, u = pcall(ffi.load, 'user32'); user32 = ok and u or false; end
    if (not user32) then return 0, 0; end
    local ok, hwnd = pcall(function () return AshitaCore:GetProperties():GetFinalFantasyHwnd(); end);
    local r = ffi.new('XH_RECT');
    if (ok and hwnd ~= nil and user32.GetClientRect(ffi.cast('void*', hwnd), r) ~= 0) then return r.right - r.left, r.bottom - r.top; end
    return 0, 0;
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

local next_menu_w = nil;                      -- (the boot file's menu width, once read; set again when saved)
-- now: the scale the game runs at; next: the one its boot file will start it with; file: that file (nil if not found)
local function uiscale_state()
    if (lib == nil) then return nil; end
    local c = ffi.new('double[24]'); lib.hdui_canvas_stats(c);
    local w, h = window_size();
    if (c[2] ~= 1 or c[3] <= 0 or w <= 0) then return nil; end
    local st = { w = w, h = h, mw = c[3], mh = c[4], now = w / c[3], file = boot_file() };
    local u = ffi.new('double[8]'); lib.hdui_uiscale_info(u);
    st.live = u[0] == 1;                       -- (it can change as the game runs: the game's code found, its menus up)
    if (st.live and u[1] > 0) then st.mw, st.mh, st.now = u[1], u[2], w / u[1]; end   -- (the game's own, at once)
    if (u[3] > 0) then st.start = w / u[3]; end   -- (what the game started at, once changed)
    -- (not 1: menus as big as the picture have no canvas of their own; and the menus 640x360 at the least: at 512x288
    -- the game's own do not follow)
    -- (nor more than 4096 either way, as large as the game's own canvas can be made)
    st.lo = math.max(1.05, math.ceil(math.max(w, h) / 4096 * 20) / 20);
    st.hi = math.max(st.lo, math.min(5, math.floor(math.min(w / 640, h / 360) * 20) / 20));
    if (next_menu_w == nil and st.file ~= nil) then   -- (read once, then kept: the window draws every frame)
        local ini = read_ini(st.file);
        next_menu_w = ini and ini['ffxi.registry'] and tonumber(ini['ffxi.registry']['0037']) or 0;
    end
    st.next = (next_menu_w ~= nil and next_menu_w > 0) and (w / next_menu_w) or st.now;
    return st;
end

-- the menus at a scale, from the next frame on; false when it cannot be now (then it can only be saved)
local function uiscale_live(scale)
    local st = uiscale_state();
    if (st == nil or not st.live) then return false; end
    scale = math.max(st.lo, math.min(st.hi, scale));
    return lib.hdui_uiscale(math.floor(st.w / scale + 0.5), math.floor(st.h / scale + 0.5)) == 1;
end

-- writes the menu resolution for a scale into the boot file, those two lines only (the rest as it was), after a copy of
-- the file as it was (<file>.xihdui-bak, the first time); returns what to say
local function uiscale_save(scale)
    local st = uiscale_state();
    if (st == nil) then return 'The UI scale can be set once the game has drawn its menus.'; end
    if (st.file == nil) then return 'Your Ashita boot file could not be found, so the UI scale was not saved.'; end
    scale = math.max(st.lo, math.min(st.hi, scale));   -- (typed: kept in the slider's range)
    local mw, mh = math.floor(st.w / scale + 0.5), math.floor(st.h / scale + 0.5);
    local _, text = read_ini(st.file);
    if (text == nil) then return ('%s could not be read.'):fmt(st.file); end
    local bak = st.file .. '.xihdui-bak';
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
    local f = io.open(st.file, 'wb');
    if (f == nil) then return ('%s could not be written (is it read-only?).'):fmt(st.file); end
    f:write(table.concat(out)); f:close();
    next_menu_w = mw;
    -- (kept for this screen size, for whatever switches screens: core.scales_parse)
    local sp, all = dir .. '\\uiscale.cfg', {};
    local sf = io.open(sp, 'rb');
    if (sf ~= nil) then all = core.scales_parse(sf:read('*a')); sf:close(); end
    all[('%dx%d'):fmt(st.w, st.h)] = ('%dx%d'):fmt(mw, mh);
    sf = io.open(sp, 'wb');
    if (sf ~= nil) then sf:write(core.scales_text(all)); sf:close(); end
    return ('UI scale %.2f saved (menus %dx%d) in %s%s'):fmt(st.w / mw, mw, mh, st.file:match('[^\\/]+$'), st.live and '.' or '; it takes effect the next time the game starts.');
end

local function uiscale()
    if (lib == nil) then return { 'Shown once xihdui is running.' }; end
    local c = ffi.new('double[24]'); lib.hdui_canvas_stats(c);
    if (c[2] ~= 1 or c[3] <= 0) then return { 'Shown once the game has drawn its menus.' }; end
    local w, h = window_size();
    if (w <= 0) then
        return { ('The menus are laid out at %dx%d.'):fmt(c[3], c[4]), 'The window\'s size could not be read, so the scale is not shown.' };
    end
    local st = uiscale_state();
    return { ('UI scale %.2f: the menus are laid out at %dx%d and stretched to the %dx%d window.'):fmt(w / c[3], c[3], c[4], w, h),
             st ~= nil and st.live
                 and 'Bigger is bigger menus. Drag the slider: the menus change as you do, and it is saved in your Ashita boot file (its menu resolution, 0037 and 0038) when you let go.'
                 or 'Bigger is bigger menus. It cannot change while the game runs here (an update may have changed the game\'s code): a new scale is saved in your Ashita boot file (its menu resolution, 0037 and 0038) for the next start.' };
end

-- imguiscale (its own addon): whether it is loaded (looked at once a second: Ashita's AddonManager, a global of its own,
-- not one of AshitaCore's), the scale it has set, and setting it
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

-- What is in HD right now, in plain sentences (for /xh status and the bottom of the settings window).
local function status()
    if (lib == nil) then return { 'xihdui is not running.' }; end
    local s, c = ffi.new('double[11]'), ffi.new('double[24]');
    lib.hdui_stats(s);
    lib.hdui_canvas_stats(c);
    local lines = {};
    if (s[0] == 1) then
        lines[#lines + 1] = ('The game\'s font sheet is drawn in HD; %d names and numbers laid out so far.'):fmt(s[9]);
    else
        lines[#lines + 1] = 'The game\'s font sheet has not been drawn yet; it will be once a name is on screen.';
    end
    if (core.values.active ~= 'on') then
        lines[#lines + 1] = 'xihdui is off: the game is drawn as if xihdui were not loaded.';
    elseif (c[2] == 1 and c[5] > 0) then
        lines[#lines + 1] = ('Menus are drawn at %dx%d instead of %dx%d.'):fmt(c[5], c[6], c[3], c[4]);
    else
        lines[#lines + 1] = 'The menu canvas has not been seen yet; it will be found when the game next draws its menus.';
    end
    if (c[22] > 0) then
        lines[#lines + 1] = ('The menu canvas hit %d problems; /xh canvaslog records two frames to look into them.'):fmt(c[22]);
    end
    local im = imgui_state();
    lines[#lines + 1] = im.loaded and ('Ashita windows: imguiscale, %.2f.'):format(im.now) or 'Ashita windows: imguiscale is not loaded.';
    return lines;
end

-- Names shown: the names of the entities the setting hides, sent to the DLL (which then draws neither the game's
-- name nor its own) when they change, checked twice a second. Players have spawn flag 0x01; anyone else (NPCs,
-- monsters) is a non-player. "none" needs no list (the DLL hides every name).
local function hidden_names()
    local mode = core.values.namemode;
    if (mode == 'all' or mode == 'none') then return ''; end
    local ent = AshitaCore:GetMemoryManager():GetEntity();
    local party = AshitaCore:GetMemoryManager():GetParty();
    local self_i = party:GetMemberTargetIndex(0);
    local names = {};
    local self_too = mode == 'hideself' or mode == 'hidepcself' or mode == 'hidenpcself';
    if (self_too) then
        local me = party:GetMemberName(0);
        if (me ~= nil and me ~= '') then names[#names + 1] = me; end
    end
    if (mode ~= 'hideself') then
        local pc = mode == 'hidepc' or mode == 'hidepcself';
        for i = 0, 2303 do
            if (i ~= self_i) then
                local name = ent:GetName(i);
                if (name ~= nil and name ~= '') then
                    local is_pc = bit.band(ent:GetSpawnFlags(i) or 0, 0x01) ~= 0;
                    if (is_pc == pc) then names[#names + 1] = name; end
                end
            end
        end
    end
    table.sort(names);
    return table.concat(names, '\n');
end
local names_tick = 0;
local function update_names()
    names_tick = names_tick + 1;
    if (names_tick < 30) then return; end
    names_tick = 0;
    local mode = core.values.namemode;
    if (mode == 'all' or mode == 'none') then return; end
    local ok, list = pcall(hidden_names);
    if (ok and list ~= core.names_sent) then core.names_sent = list; lib.hdui_hidenames(0, list); end
end

local function help()
    say('Type /xh to open the settings window. Commands:');
    say('/xh status, /xh on | off (xihdui as a whole), /xh sqex (Square Enix\'s look in HD), /xh reset (xihdui\'s defaults)');
    say('/xh uiscale [n]: the UI scale; with a number (bigger is bigger menus), the menus change to it, and it is saved in your Ashita boot file');
    say('/xh build: builds the HD files again (with the fonts chosen last time; build.cmd in the addon folder asks again), then reloads xihdui');
    say('/xh update [on | off | now]: the check for a newer xihdui on GitHub (once a day; it only tells you, nothing is downloaded)');
    say('/xh report: what a bug report needs (versions, your graphics setup, xihdui\'s state; no paths or names), copied to the clipboard and saved to report.txt, to paste into an issue');
    say('/xh capture [frames]: records one frame (or up to 300, for an animation) of the screen as it is, with the text xihdui read (text.txt), for looking into a problem (captures\\<time>\\capture.txt)');
    for _, s in ipairs(core.settings) do
        say(('/xh %s <value>: %s, now %s'):fmt(s.key, s.label:lower(), s.words(core.values[s.key])));
    end
end

local function exists(p) local f = io.open(p, 'rb'); if (f == nil) then return false; end f:close(); return true; end

-- the version that built the HD files (hdui_build.txt's first line, written by the build), or nil
local function built_version()
    local f = io.open(dir .. '\\hdui_build.txt', 'r');
    if (f == nil) then return nil; end
    local v = (f:read('*l') or ''):match('^version%s+(%S+)');
    f:close();
    return v;
end

-- /xh report's own lines: /xh status, the settings, and what built the HD files (each font by its file's name only)
local function report_lines()
    local lines = {};
    for _, part in ipairs({ status, function () return { uiscale()[1] }; end, core.summary }) do
        local ok, got = pcall(part);
        for _, l in ipairs(ok and got or { '? ' .. tostring(got) }) do lines[#lines + 1] = l; end
    end
    local f = io.open(dir .. '\\hdui_build.txt', 'r');
    if (f == nil) then lines[#lines + 1] = 'HD files: not built (hdui_build.txt missing)'; return lines; end
    for l in f:lines() do lines[#lines + 1] = 'build: ' .. l:gsub('%a:[\\/].*[\\/]', ''); end
    f:close();
    return lines;
end

-- The build (build.cmd, in a window of its own, with the fonts chosen last time: it asks for any not chosen yet). When
-- it ends it writes hdui_build_done.txt ("ok" or what went wrong); seen here once a second, xihdui then reloads.
local building = false;
local older_told = 0;                      -- times an older copy was switched off, told of
local harvest_wait, harvest_told = 0, 0;   -- textures the DLL waits to save for the next build; saved ones told of
for _, d in ipairs({
    'typedef struct { uint32_t cb; char rest[64]; } xh_startup_t;',
    'typedef struct { void* process; void* thread; uint32_t pid, tid; } xh_process_t;',
    'int CreateProcessA(const char* app, char* line, void* pa, void* ta, int inherit, uint32_t flags, void* env, const char* dir, void* si, void* pi);',
    'uint32_t WaitForSingleObject(void* h, uint32_t ms);',
    'int CloseHandle(void* h);',
}) do pcall(ffi.cdef, d); end
local build_process = nil;                 -- the build's window, while it is open
-- (not os.execute: the game waits for that, and froze for good when its command did not come back)
local function run_build()
    local line = core.build_command(os.getenv('ComSpec') or 'C:\\Windows\\System32\\cmd.exe', dir);
    local si, pi, buf = ffi.new('xh_startup_t[1]'), ffi.new('xh_process_t[1]'), ffi.new('char[?]', #line + 1, line);
    si[0].cb = ffi.sizeof('xh_startup_t');
    if (ffi.C.CreateProcessA(nil, buf, nil, nil, 0, 0x10, nil, dir, si, pi) == 0) then return false; end   -- (0x10: a console of its own)
    ffi.C.CloseHandle(pi[0].thread);
    build_process = pi[0].process;
    return true;
end
local function start_build()
    if (building) then say('The build is already running, in its own window: xihdui reloads when it is done.'); return; end
    if (not exists(dir .. '\\build.cmd')) then warn('There is no build.cmd in the addon folder (see the README).'); return; end
    os.remove(dir .. '\\hdui_build_done.txt');
    local ok, started = pcall(run_build);
    if (not ok or not started) then warn('The build could not be started from here: run build.cmd in the addon folder, then /addon reload xihdui.'); return; end
    building = true;
    say('Building xihdui\'s HD files in a window of their own (several minutes the first time); xihdui reloads when it is done.');
end
local function build_check()
    if (building) then
        local f = io.open(dir .. '\\hdui_build_done.txt', 'r');
        if (f == nil) then
            -- (its window closed before it was done: not running any more)
            if (build_process ~= nil and ffi.C.WaitForSingleObject(build_process, 0) == 0) then
                ffi.C.CloseHandle(build_process); build_process = nil; building = false;
                warn('The build\'s window was closed before it was done. Type /xh build to start it again.');
            end
            return;
        end
        if (build_process ~= nil) then ffi.C.CloseHandle(build_process); build_process = nil; end
        local r = f:read('*l') or '';
        f:close();
        os.remove(dir .. '\\hdui_build_done.txt');
        building = false;
        if (r == 'ok') then
            say('The build is done: reloading xihdui.');
            AshitaCore:GetChatManager():QueueCommand(-1, '/addon reload xihdui');
        else warn(('The build stopped: %s (its window says more).'):fmt(r)); end
    end
    if (lib ~= nil and harvest_wait > 0) then
        local n = lib.hdui_harvested();
        if (n > harvest_told) then
            harvest_told = n;
            say(('xihdui saved %d of the game\'s textures it can only get while the game runs; /xh build makes their HD versions.'):fmt(n));
        end
    end
    -- an older copy loaded beside this one (a trial of an earlier version, or the old hdui addon) tried to turn it off:
    -- it was turned off instead
    local refused = lib ~= nil and tonumber(lib.hdui_older_refused()) or 0;
    if (refused > older_told) then
        older_told = refused;
        warn(core.other_copy(ffi.string(lib.hdui_older_path()), addon.name, addon.version));
    end
end

--[[
* tune.txt: look constants tried without a build (dll\hdui\tune.c lists them), a "NAME value" a line, read when xihdui
* loads; "/xh tune NAME value" sets one at once and keeps it there. A value kept for good goes into tune.c, so the
* replay gate checks it and everyone gets it.
--]]
local tunepath = dir .. '\\tune.txt';
local function tune_read()
    local t, order = {}, {};
    local f = io.open(tunepath, 'r');
    if (f == nil) then return t, order; end
    for line in f:lines() do
        local n, v = line:match('^%s*([%w_]+)%s+([-%d.]+)%s*$');
        if (n ~= nil and tonumber(v) ~= nil) then
            n = n:upper();
            if (t[n] == nil) then order[#order + 1] = n; end
            t[n] = tonumber(v);
        end
    end
    f:close();
    return t, order;
end
local function tune_apply()   -- (every one back to its value as made, then the file's: none left from before a reload)
    if (lib == nil or not pcall(function () return lib.hdui_tune; end)) then return 0, {}; end
    lib.hdui_tune(nil, 0);
    local t, order = tune_read();
    local unknown = {};
    for _, n in ipairs(order) do if (lib.hdui_tune(n, t[n]) == 0) then unknown[#unknown + 1] = n; end end
    return #order - #unknown, unknown;
end
local function tune_command(name, value)
    if (not pcall(function () return lib.hdui_tune; end)) then warn('This xihdui DLL has no tuning: restart the game to load the new one.'); return; end
    if (name == nil or name:lower() == 'list') then
        for line in ffi.string(lib.hdui_tunes()):gmatch('[^\n]+') do
            local n, v, made = line:match('^(%S+) (%S+) (%S+)$');
            say(('%s %s%s'):fmt(n, v, v ~= made and (' (made %s)'):fmt(made) or ''));
        end
        say('/xh tune NAME value tries one (kept in tune.txt); /xh tune reset puts them all back.');
        return;
    end
    if (name:lower() == 'reset') then os.remove(tunepath); tune_apply(); say('Every look constant is back to its value as made (tune.txt removed).'); return; end
    name = name:upper();
    local v = tonumber(value or '');
    if (v == nil) then
        for line in ffi.string(lib.hdui_tunes()):gmatch('[^\n]+') do
            local n, cur, made = line:match('^(%S+) (%S+) (%S+)$');
            if (n == name) then say(('%s is %s (made %s).'):fmt(n, cur, made)); return; end
        end
        warn(('No look constant %s: /xh tune lists them.'):fmt(name)); return;
    end
    if (lib.hdui_tune(name, v) == 0) then warn(('No look constant %s: /xh tune lists them.'):fmt(name)); return; end
    local t, order = tune_read();
    if (t[name] == nil) then order[#order + 1] = name; end
    t[name] = v;
    local f = io.open(tunepath, 'w');
    if (f ~= nil) then
        f:write('# look constants tried (dll\\hdui\\tune.c): NAME value; /xh tune reset removes this file\n');
        for _, n in ipairs(order) do f:write(('%s %s\n'):fmt(n, tostring(t[n]))); end
        f:close();
    end
    say(('%s is %s now (kept in tune.txt).'):fmt(name, tostring(v)));
end

ashita.events.register('load', 'load_cb', function ()
    update.start('petreman/xihdui');
    step('load'); remove_old_dlls(); step('old DLLs removed');
    local ok, l = pcall(ffi.load, dir .. '\\' .. dllname);
    if (not ok) then
        if (not exists(dir .. '\\' .. dllname)) then   -- (most often a zip extracted in part, or an old DLL left over)
            warn(('xihdui could not start: %s is not in %s. Extract the whole release zip over the addon folder (the DLL goes beside xihdui.lua), then /addon reload xihdui.'):fmt(dllname, dir));
        else
            warn(('xihdui could not start: %s is there but Windows would not load it (%s). If your antivirus quarantined or blocked it, allow it, then /addon reload xihdui.'):fmt(dllname, tostring(l)));
        end
        return;
    end
    step('DLL loaded; installing');
    -- the HD files are made on this PC (build.cmd): without them xihdui changes nothing
    if (not exists(dir .. '\\hdui_sheet.bin') or not exists(dir .. '\\hdui_glyphs.bin')) then
        warn('xihdui\'s HD files are not built yet, so the game is drawn as it is. Run build.cmd in the addon folder (or type /xh build), then /addon reload xihdui. See the README.');
        return;
    end
    local r = l.hdui_install(ffi.cast('void*', AshitaCore:GetDirect3DDevice()), dir .. '\\hdui_sheet.bin', dir .. '\\hdui_glyphs.bin');
    if (r == -1) then
        lib = l;   -- still running from before (it was never unloaded): keep control of it
        core.load(cfgpath); core.apply_all(lib); tune_apply();
        say('xihdui was still running; its settings have been applied again.');
        return;
    end
    if (r ~= 0) then
        warn(('xihdui could not start: %s.'):fmt(core.install_errors[r] or ('error %d'):fmt(r)));
        return;
    end
    step(('installed: %d'):fmt(r));
    lib = l;
    -- (older xihdui copies still loaded from a reload are switched off by the install; only ones from before 0.11.0
    -- cannot be)
    if (lib.hdui_old_copies() > 0) then warn('An xihdui from before 0.11.0 is still running from an earlier reload. Restart the game once to clear it.'); end
    -- HD replacements for window parts, buttons and title letters (optional: hdui_textures.bin)
    local tf = io.open(dir .. '\\hdui_textures.bin', 'rb');
    if (tf ~= nil) then
        tf:close();
        if (lib.hdui_textures(dir .. '\\hdui_textures.bin') < 0) then warn('hdui_textures.bin could not be read (rebuild it): the game\'s own pictures are used.'); end
    end
    -- the game's help lines (optional: hdui_help.bin), for the Help line drawn whole when the network window is hidden
    local hf = io.open(dir .. '\\hdui_help.bin', 'rb');
    if (hf ~= nil) then
        hf:close();
        if (lib.hdui_helptext(dir .. '\\hdui_help.bin') < 0) then warn('hdui_help.bin could not be read (rebuild it): the Help line is the game\'s.'); end
    end
    -- the big font's letters (optional: hdui_bigfont.bin), for its own spacing (the chat log, the Help line)
    local bf = io.open(dir .. '\\hdui_bigfont.bin', 'rb');
    if (bf ~= nil) then
        bf:close();
        if (lib.hdui_bigfont(dir .. '\\hdui_bigfont.bin') < 0) then warn('hdui_bigfont.bin could not be read (rebuild it): the chat log keeps the game\'s spacing.'); end
    end
    -- the game's textures to save for the next build (those only in its memory: hdui_harvest.txt, from the build)
    if (exists(dir .. '\\hdui_harvest.txt')) then harvest_wait = lib.hdui_harvest(dir .. '\\hdui_harvest.txt', dir .. '\\ref'); end
    -- files built by another version: still read, but its HD files may be out of step
    local built = built_version();
    if (built ~= nil and built ~= addon.version) then
        warn(('The HD files were built by xihdui %s: type /xh build (or run build.cmd) to build them for %s.'):fmt(built, addon.version));
    end
    -- what the build could not do and said so (a font not on this PC: "tell ..." lines in hdui_build.txt)
    local bt = io.open(dir .. '\\hdui_build.txt', 'r');
    if (bt ~= nil) then
        local lines = {};
        for l in bt:lines() do lines[#lines + 1] = l; local t = l:match('^tell%s+(.+)$'); if (t ~= nil) then warn(t); end end
        bt:close();
        local n = core.saved_since(lines, function (name) return exists(('%s\\ref\\%s.tex'):fmt(dir, name)); end);
        if (n > 0) then say(('%d of the game\'s pictures were saved since the HD files were built, the chat log\'s letters among them perhaps: type /xh build to add them.'):fmt(n)); end
    end
    step('textures loaded'); core.load(cfgpath); step('settings read'); core.apply_all(lib); step('settings applied');
    local tuned, unknown = tune_apply();
    if (tuned > 0) then say(('%d look constant%s from tune.txt (/xh tune lists them).'):fmt(tuned, tuned == 1 and '' or 's')); end
    if (#unknown > 0) then warn(('tune.txt names %s, which this xihdui does not have.'):fmt(table.concat(unknown, ', '))); end
    core.prompt_bound = read_pad_binding(); core.apply_prompt(lib); step('pad binding read');
    say(('xihdui %s is on: names, damage numbers and menus in HD. Type /xh for the settings.'):fmt(addon.version));
end);

ashita.events.register('unload', 'unload_cb', function ()
    if (bootlog ~= nil) then bootlog:close(); bootlog = nil; end
    if (lib == nil) then return; end
    if (lib.hdui_uninstall() == 1) then
        -- another addon hooked the game's graphics after xihdui: unhooking would cut it out, so xihdui stays in place,
        -- doing nothing, until it is loaded again
        say('xihdui is off. Another addon hooked the game\'s graphics after it, so xihdui stays in place doing nothing; loading it again turns it back on.');
    end
    lib = nil;
end);


-- A capture's size and what it holds, said once it is written: a GitHub issue takes files up to 25 MB, and a capture
-- holds everything on screen (text.txt as plain text: the chat log, names), so it is for sharing with care.
local capture_wait = nil;
local function folder_size(d)
    local total = 0;
    for _, sub in ipairs({ '', '\\tex' }) do
        local ok, files = pcall(ashita.fs.get_dir, d .. sub, '.*', true);
        for _, name in ipairs(ok and type(files) == 'table' and files or {}) do
            local f = io.open(d .. sub .. '\\' .. name, 'rb');
            if (f ~= nil) then total = total + (f:seek('end') or 0); f:close(); end
        end
    end
    return total;
end
local function capture_done(d)
    local mb = folder_size(d) / (1024 * 1024);
    say(('The capture is written: %s, %.0f MB.'):fmt(d:match('[^\\]+$') or d, mb));
    say(mb > 24 and 'For an issue: zip the folder; if the zip is over 25 MB (GitHub\'s limit), share it by a link (Google Drive, OneDrive, Dropbox) instead.'
        or 'For an issue: zip the folder and drop the zip into the issue.');
    print(chat.header(addon.name):append(chat.error('A capture holds everything that was on screen: the chat log and names, your character\'s too (text.txt has them as plain text, and the replay shows them). Look before you share it; if it shows anything private, send the link to the developer only, or capture again with the chat log closed.')));
end

-- /xh <cmd> [value]: args as from the command line (args[1] is '/xh')
local function run(args)
    local cmd, value = (args[2] or ''):lower(), args[3];
    if (update.command({ cmd, args[3] and args[3]:lower() }, say)) then return; end
    if (cmd == 'build') then start_build(); return; end   -- (works when xihdui could not start: nothing built yet)
    if (cmd == 'report') then say(report.run({ name = 'xihdui', version = addon.version, dir = dir, lines = report_lines() })); return; end
    if (lib == nil) then warn('xihdui is not running (see the message from when it loaded).'); return; end
    if (#args > 3) then value = table.concat(args, ' ', 3); end   -- (a value with spaces: a title)
    if (cmd == '' or cmd == 'settings' or cmd == 'config') then
        ui.open[1] = not ui.open[1];
    elseif (cmd == 'uiscale') then   -- (the General page's slider, from chat)
        local st = uiscale_state();
        if (value == nil) then
            say(uiscale()[1]);
            if (st ~= nil and math.abs(st.next - st.now) > 0.01) then say(('Saved for the next start: %.2f.'):fmt(st.next)); end
        elseif (tonumber(value) == nil or tonumber(value) < 1) then
            warn('Give a scale of 1 or more, e.g. /xh uiscale 3.5 (bigger is bigger menus).');
        else
            uiscale_live(tonumber(value));
            say(uiscale_save(tonumber(value)));
        end
    elseif (cmd == 'status') then
        for _, line in ipairs(status()) do say(line); end
        say(uiscale()[1]);
        for _, line in ipairs(core.summary()) do say(line); end
    elseif (cmd == 'help') then
        help();
    elseif (cmd == 'tune') then                 -- (look constants tried without a build: tune.txt)
        tune_command(args[3], args[4]);
    elseif (cmd == 'on' or cmd == 'off') then
        say((core.set(lib, 'active', cmd)));
        save();
    elseif (cmd == 'sqex') then
        for k, v in pairs(core.preset_sqex) do core.set(lib, k, v); end
        save();
        say('Square Enix\'s look, in HD: their spacing everywhere, the game\'s sizes, names hidden by walls.');
    elseif (cmd == 'reset') then
        core.reset_values();
        core.apply_all(lib);
        save();
        say('Back to xihdui\'s defaults.');
    elseif (cmd == 'log') then
        local p = dir .. '\\frames.log';
        if (lib.hdui_log(p, 2) == 0) then say(('Recording the next two frames to %s.'):fmt(p)); else warn('Could not open frames.log.'); end
    elseif (cmd == 'perf') then
        local o = ffi.new('double[4]'); lib.hdui_perf(o);
        say(('xihdui per frame: %.3f ms on text (%.0f glyphs looked up), %.0f textures matched; the whole frame %.2f ms (%.0f fps).'):fmt(o[0], o[1], o[2], o[3], o[3] > 0 and 1000 / o[3] or 0));
    elseif (cmd == 'capture') then
        local p = ('%s\\captures\\%s\\capture.txt'):fmt(dir, os.date('%Y%m%d_%H%M%S'));   -- each its own, with its textures
        local n = math.max(1, math.min(300, math.floor(tonumber(value or '') or 1)));   -- several frames: an animation
        if (lib.hdui_capture(p, n) == 0) then
            say(('Recording everything the game draws in the next %s to %s (and the text it reads to text.txt beside it).'):fmt(n == 1 and 'frame' or n .. ' frames', p));
            capture_wait = { dir = p:match('^(.*)\\'), frames = n + 30 };   -- (its size said once it is written)
        else warn(('Could not open %s.'):fmt(p)); end
    elseif (cmd == 'helplog') then              -- the Help line's doings, to helplog.txt, until /xh helplog off
        if (value == 'off') then lib.hdui_helplog(nil); say('Help line log stopped.');
        else
            local p = dir .. '\\helplog.txt';
            if (lib.hdui_helplog(p) == 0) then say(('Logging what the Help line does to %s (/xh helplog off to stop).'):fmt(p)); else warn('Could not open helplog.txt.'); end
        end
    elseif (cmd == 'fontdump') then             -- (research) the game's fonts as they are in memory, to fontdump.txt
        local p = dir .. '\\fontdump.txt';
        local n = lib.hdui_fontdump(p);
        if (n >= 0) then say(('%d glyph shapes written to %s.'):fmt(n, p)); else warn('Could not write fontdump.txt.'); end
    elseif (cmd == 'canvaslog') then
        local p = dir .. '\\canvas.log';
        if (lib.hdui_canvas_log(p, 2) == 0) then say(('Recording the menu canvas for two frames to %s.'):fmt(p)); else warn('Could not open canvas.log.'); end
    elseif (core.by_key[cmd] ~= nil) then
        if (value == nil) then
            local s = core.by_key[cmd];
            say(('%s is %s. Change it with /xh %s <value>.'):fmt(s.label, s.words(core.values[cmd]), cmd));
            return;
        end
        local said, why = core.set(lib, cmd, value);
        if (said == nil) then warn((why:gsub('^%l', string.upper)) .. '.'); return; end
        save();
        say(said);
    else
        warn(('There is no /xh %s. Type /xh help for the list.'):fmt(cmd));
    end
end

ashita.events.register('command', 'command_cb', function (e)
    local args = e.command:args();
    if (#args == 0) then return; end
    local c = args[1]:lower();
    if (c ~= '/xihdui' and c ~= '/xh' and c ~= '/hdui') then return; end   -- (/hdui: its name before 0.13)
    e.blocked = true;
    run(args);
end);

--[[
* remote: for working on xihdui with the game open, only where the addon's remote\ folder already exists (a player's
* install has none, so nothing is read or written there; tools\remote.ps1 makes it). Each game says who it is in remote\<process id>.txt (its process,
* "retail" or "private" by the program it runs in, its character), and reads only remote\<process id>.in: so with
* the retail game and a test server's both open, a command reaches the one it was meant for (tools\remote.ps1 picks
* it). A line there is run as a /xh command ("capture", "menuspacing 1.5", ...); "reload" reloads xihdui (to pick up
* a new build), "screenshot" takes a screenshot, "xitest" loads the test server's driver addon (which refuses to run
* anywhere else). Nothing else is accepted. What each command says goes to remote\<process id>.log. The file is
* checked twice a second and deleted once read.
--]]
for _, d in ipairs({
    'uint32_t GetCurrentProcessId(void);',
    'uint32_t GetModuleFileNameA(void* mod, char* out, uint32_t n);',
}) do pcall(ffi.cdef, d); end
local remote_tick = 0;
local remote_dir = dir .. '\\remote';
local me = { pid = ffi.C.GetCurrentProcessId() };
do
    local buf = ffi.new('char[260]');
    local exe = ffi.C.GetModuleFileNameA(nil, buf, 260) > 0 and ffi.string(buf):match('([^\\/]+)$') or '?';
    me.exe = exe;
    me.server = exe:lower() == 'pol.exe' and 'retail' or 'private';   -- (the retail game runs in PlayOnline's pol.exe)
end
local function remote_file(ext) return ('%s\\%d.%s'):fmt(remote_dir, me.pid, ext); end
local function remote_announce()
    local ok, name = pcall(function () return AshitaCore:GetMemoryManager():GetParty():GetMemberName(0); end);
    name = ok and name or '';
    if (me.told == name) then return; end
    local f = io.open(remote_file('txt'), 'w');
    if (f == nil) then return; end
    f:write(('pid %d\nserver %s\nexe %s\nname %s\nversion %s\n'):fmt(me.pid, me.server, me.exe, name, addon.version));
    f:close();
    me.told = name;
end
ashita.events.register('unload', 'remote_unload_cb', function ()   -- (unloaded: no longer there to take commands)
    os.remove(remote_file('txt'));
end);
local function remote()
    if (not ashita.fs.exists(remote_dir)) then me.told = nil; return; end   -- (no remote\ folder: off)
    remote_announce();
    local inbox = remote_file('in');
    local f = io.open(inbox, 'r');
    if (f == nil) then return; end
    local lines = {};
    for line in f:lines() do lines[#lines + 1] = line; end
    f:close();
    os.remove(inbox);
    local out = io.open(remote_file('log'), 'a');
    for _, line in ipairs(lines) do
        local cmd = line:gsub('^%s*/x?i?hdui%s*', ''):gsub('^%s*/xh%s*', ''):gsub('%s+$', '');
        if (cmd ~= '') then
            sink = {};
            if (cmd == 'reload') then
                AshitaCore:GetChatManager():QueueCommand(-1, '/addon reload xihdui');
                sink[1] = 'reloading xihdui';
            elseif (cmd == 'screenshot') then
                AshitaCore:GetChatManager():QueueCommand(-1, '/screenshot');
                sink[1] = 'screenshot taken';
            elseif (cmd == 'xitest') then            -- (the test server's driver addon, xitest: it runs only
                AshitaCore:GetChatManager():QueueCommand(-1, '/addon load xitest');   -- on the test server's client)
                sink[1] = 'loading xitest';
            else
                local args = { '/xihdui' };
                for w in cmd:gmatch('%S+') do args[#args + 1] = w; end
                local ok, err = pcall(run, args);
                if (not ok) then sink[#sink + 1] = 'error: ' .. tostring(err); end
            end
            if (out) then out:write(('%s  %s  %s\n'):fmt(os.date('%H:%M:%S'), cmd, table.concat(sink, ' | '))); end
            sink = nil;
        end
    end
    if (out) then out:close(); end
end

local ui_env = { core = core, save = save, status = status, uiscale = uiscale, uiscale_state = uiscale_state, uiscale_live = uiscale_live, uiscale_save = uiscale_save, imgui_state = imgui_state, imgui_set = imgui_set, version = addon.version };   -- made once, not every frame
ui_env.preview = function (text, w, h)   -- (the damage number preview, redrawn by the DLL only when something changed)
    if (lib == nil) then return nil; end
    local p = lib.hdui_preview(text, w, h);
    if (p == nil) then return nil; end
    return tonumber(ffi.cast('uint32_t', p));
end   -- made once, not every frame
ashita.events.register('d3d_present', 'present_cb', function ()
    update.step();
    if (lib ~= nil) then
        ui_env.lib = lib;
        ui.render(imgui, ui_env);
        update_names();
    end
    if (boot_frames < 600) then
        boot_frames = boot_frames + 1;
        if (boot_frames % 60 == 0) then step(('frame %d'):fmt(boot_frames)); end
        if (boot_frames == 600 and bootlog ~= nil) then bootlog:close(); bootlog = nil; end
    end
    remote_tick = remote_tick + 1;
    if (remote_tick >= 30) then remote_tick = 0; remote(); build_check(); end
    if (capture_wait ~= nil) then
        capture_wait.frames = capture_wait.frames - 1;
        if (capture_wait.frames <= 0) then local d = capture_wait.dir; capture_wait = nil; capture_done(d); end
    end
end);
