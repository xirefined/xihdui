--[[
* xihdui on Windower 4: what xh_app.lua asks of the loader (host.make). Windower's Lua is plain Lua 5.1 with no ffi:
* the DLL is its Lua module (xihdui-<version>-windower.dll, dll/windower/lua_module.c), every export bound from its
* declaration (xh_cdef.lua), and the Windows calls the addon makes are the DLL's (dll/xh/host.c). Windower has no
* settings window here: every setting is a command (//xh <setting> <value>), kept in xihdui.cfg as on Ashita. The UI
* scale for the next start is Windower's own setting; xihdui changes it while the game runs.
--]]

local bit = require 'bit';
local cdef = require 'xh_cdef';
local core = require 'xh_core';                -- (core.scrub, for the report)

local host = {};
local N, lib = nil, nil;                       -- (the DLL's module; the exports bound)

-- The UI scale the game starts with: Windower's settings.xml, the <uiscale> of the profile the game was started with
-- (Windower says which: get_windower_settings().profile_name), or else of its first profile, the one every other
-- inherits from. Only that one value is written; the file is copied first (settings.xml.xihdui-bak, the first time).
local function xml_name(s) return (s:gsub('&', '&amp;'):gsub('"', '&quot;'):gsub('<', '&lt;'):gsub('>', '&gt;')); end
local function profile_span(text, name)    -- (where the profile's element is: its start tag's end, its end tag's start)
    local tag = '<profile name="' .. xml_name(name) .. '"';
    local a = text:find(tag, 1, true);
    if (a == nil) then return nil; end
    local open_end = text:find('>', a, true);
    local close = open_end and text:find('</profile>', open_end, true);
    if (close == nil) then return nil; end
    return open_end, close;
end
local function profile_scale(text, name)
    local o, c = profile_span(text, name);
    if (o == nil) then return nil; end
    return tonumber(text:sub(o + 1, c - 1):match('<uiscale>%s*([%d.]+)%s*</uiscale>'));
end
local function read_all(path) local f = io.open(path, 'rb'); if (f == nil) then return nil; end local t = f:read('*a'); f:close(); return t; end

-- the DLL as Windower's Lua takes it: its module, every declared export bound (nil where this build has none), posted to
-- the game's render thread unless it is one of cdef.direct (one with a result suspends its coroutine until it is made)
local function load_module(path)
    local open, why = package.loadlib(path, 'luaopen_xihdui');
    if (open == nil) then return nil, why; end
    N = open();
    local sigs = cdef.signatures();
    lib = setmetatable({}, { __index = function (t, name)
        local sig = sigs[name];
        local f = sig and N.bind(name, sig, cdef.direct[name] == true) or nil;
        if (f ~= nil) then rawset(t, name, f); end
        return f;
    end });
    return lib;
end

-- what xh_app.lua asks of Windower: addon is _addon (name, version)
function host.make(addon)
    local dir = windower.addon_path:gsub('[\\/]+$', '');
    -- (unload_later: the unload asks the DLL to unhook at its next frame, on the thread that draws, no one waiting)
    local H = { version = addon.version, dir = dir, cmd = '//xh', reload_words = '//lua reload xihdui', dll_suffix = '-windower',
                unload_later = true };
    -- ("[xihdui] ", as every addon of the suite starts its lines; a problem in Windower's red)
    function H.say(msg) windower.add_to_chat(207, '[xihdui] ' .. msg); end
    function H.warn(msg) windower.add_to_chat(167, '[xihdui] ' .. msg); end
    H.caution = H.warn;
    function H.reload() windower.send_command('lua reload xihdui'); end
    function H.screenshot() return false; end   -- (Windower's own screenshot command crashed the game here: none taken)
    function H.load_driver() windower.send_command('lua load xitestw'); end
    -- (the update check and the report: the suite's files are Ashita's; on Windower none yet, and a report.txt of its own)
    H.update = { none = true, start = function () end, step = function () end, command = function () return false; end };
    H.report = {
        file_only = true,              -- (no clipboard: said so in //xh help)
        note = function () end,
        run = function (t)
            local f = io.open(dir .. '\\report.txt', 'w');
            if (f == nil) then return 'Couldn\'t write report.txt.'; end
            -- (each line with its paths cut to file names: a caught error starts with its file's path, which can hold
            -- the Windows user's name; Ashita's report is scrubbed by xireport)
            f:write(core.scrub(('%s %s (Windower)'):format(t.name, t.version)), '\n');
            for _, l in ipairs(t.lines or {}) do f:write(core.scrub(l), '\n'); end
            f:close();
            return 'Report saved to report.txt in the addon folder. Attach it to a new issue: it holds no paths or names.';
        end,
    };
    function H.load_dll(path) return load_module(path); end
    function H.device() return N and N.device() or nil; end
    -- (the call a coroutine waits on: false while it is not made; then true and its result)
    function H.collect() if (N == nil) then return false; end return N.collect(); end
    -- pcall for code that may wait on a call (Lua 5.1 cannot suspend a coroutine inside pcall): f in a coroutine of its
    -- own, whose waits are passed up to the task's, and their results down
    function H.pcall(f, ...)
        local function pack(...) return { n = select('#', ...), ... }; end
        local co = coroutine.create(f);
        local r = pack(coroutine.resume(co, ...));
        while (true) do
            if (not r[1]) then return false, r[2]; end
            if (coroutine.status(co) == 'dead') then return unpack(r, 1, r.n); end
            r = pack(coroutine.resume(co, coroutine.yield(unpack(r, 2, r.n))));
        end
    end
    function H.doubles(n) return N.buf('d', n); end
    function H.str(x)                          -- (a C string comes back as a string; a char buffer read to its 0)
        if (type(x) == 'string') then return x; end
        if (x == nil) then return ''; end
        return N.str(x);
    end
    function H.files(d) return windower.get_dir(d); end
    function H.dir_exists(d) return windower.dir_exists(d); end
    function H.window_size()
        if (lib == nil) then return 0, 0; end
        local b = N.buf('d', 2);
        if (lib.xh_window_size(b) ~= 1) then return 0, 0; end
        return b[0], b[1];
    end
    function H.reg_sz(sub, name)
        if (lib == nil) then return nil; end
        local b = N.buf('c', 512);
        if (lib.xh_reg_sz(sub, name, b, 512) ~= 1) then return nil; end
        return N.str(b);
    end
    function H.spawn(line, d) return lib ~= nil and lib.xh_spawn(line, d) == 1; end
    function H.spawned() return lib ~= nil and lib.xh_spawned() or -1; end
    function H.spawn_release() if (lib ~= nil) then lib.xh_spawn_release(); end end
    function H.pid() return lib ~= nil and lib.xh_pid() or nil; end
    function H.exe_name()
        if (lib == nil) then return nil; end
        local b = N.buf('c', 260);
        return lib.xh_exe_name(b, 260) > 0 and N.str(b) or nil;
    end
    -- the game's entities (for the names hidden): yourself, and every one Windower has (players: spawn type bit 0x01)
    function H.self_index() local p = windower.ffxi.get_player(); return p and p.index or nil; end
    function H.self_name() local p = windower.ffxi.get_player(); return p and p.name or ''; end
    function H.each_entity(f)
        for _, m in pairs(windower.ffxi.get_mob_array() or {}) do
            if (m.name ~= nil and m.name ~= '') then f(m.index, m.name, bit.band(m.spawn_type or 0, 0x01) ~= 0); end
        end
    end
    -- the UI scale for the next start: Windower's own, its settings.xml (the launcher's UI scale for this profile)
    local function profile() local w = windower.get_windower_settings(); return w and w.profile_name or ''; end
    H.scale = {
        where = 'Windower\'s settings (the UI scale of this profile, as its launcher sets it)',
        where_short = 'Windower\'s settings (this profile\'s UI scale)',
        not_found = 'Couldn\'t find Windower\'s settings.xml, so the UI scale was not saved for the next start.',
        file = function ()
            local p = (windower.windower_path or ''):gsub('/', '\\'):gsub('\\+$', '') .. '\\settings.xml';
            local t = read_all(p);
            if (t == nil or (profile_span(t, profile()) == nil and profile_span(t, '') == nil)) then return nil; end
            return p;
        end,
        -- (the menus' width the next start lays them out at: the window's over the profile's scale, or its parent's)
        width = function (file)
            local t = read_all(file);
            local u = t and (profile_scale(t, profile()) or profile_scale(t, ''));
            local w = windower.get_windower_settings();
            if (u == nil or u <= 0 or w == nil or not w.x_res) then return 0; end
            return math.floor(w.x_res / u + 0.5);
        end,
        write = function (file, mw, mh)
            local t = read_all(file);
            local fname = file:match('[^\\/]+$') or file;   -- (said in chat: the file's name, no path)
            if (t == nil) then return ('Couldn\'t read %s, so the UI scale was not saved.'):format(fname); end
            local w = windower.get_windower_settings();
            local scale = (w and w.x_res and mw > 0) and w.x_res / mw or nil;
            if (scale == nil) then return 'Couldn\'t read the window\'s size, so the UI scale was not saved.'; end
            local name = profile();
            local o, c = profile_span(t, name);
            if (o == nil) then name = ''; o, c = profile_span(t, ''); end
            if (o == nil) then return ('%s has no profile %q, so the UI scale was not saved.'):format(fname, profile()); end
            local bak = file .. '.xihdui-bak';
            local e = io.open(bak, 'rb');
            if (e ~= nil) then e:close() else local b = io.open(bak, 'wb'); if (b ~= nil) then b:write(t); b:close(); end end
            local v = ('%.2f'):format(scale):gsub('0+$', ''):gsub('%.$', '');
            local body = t:sub(o + 1, c - 1);
            local nb, n = body:gsub('<uiscale>%s*[%d.]+%s*</uiscale>', '<uiscale>' .. v .. '</uiscale>', 1);
            if (n == 0) then   -- (the profile had none: added before its end, indented as its last line is)
                local nl = t:find('\r\n', 1, true) and '\r\n' or '\n';
                local ind = body:match('\n([ \t]*)<[^\n]*%s*$') or '    ';
                nb = body:gsub('%s*$', '') .. nl .. ind .. '<uiscale>' .. v .. '</uiscale>' .. nl .. (body:match('\n([ \t]*)$') or '  ');
            end
            local f = io.open(file, 'wb');
            if (f == nil) then return ('Couldn\'t write %s. Is it read-only?'):format(fname); end
            f:write(t:sub(1, o), nb, t:sub(c)); f:close();
            return nil;
        end,
    };
    return H;
end

return host;
