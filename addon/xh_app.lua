--[[
* xihdui's logic, the same on every loader: its commands, starting the DLL, the UI scale, the names hidden, the build,
* tuning, captures and the remote files. Plain Lua 5.1 (no ffi, no Ashita's string helpers): what is the loader's (its
* chat, its events, the DLL's loading, files, the game's entities, the boot file the UI scale is kept in) comes from the
* host, H (xh_host_ashita.lua's host.make for Ashita's).
--]]

local core = require 'xh_core';

local app = {};
local H, lib = nil, nil;                         -- (the host; the DLL once installed)
local dir, cfgpath, dllname;
local update, report;

-- messages go to the chat log, and to the remote log while a remote command runs (see remote below)
local sink = nil;
local function say(msg) H.say(msg); if (sink) then sink[#sink + 1] = msg; end end
local function warn(msg) H.warn(msg); if (sink) then sink[#sink + 1] = 'error: ' .. msg; end report.note(msg); end
local function save() core.save(cfgpath); end
local function exists(p) local f = io.open(p, 'rb'); if (f == nil) then return false; end f:close(); return true; end

-- The game's gamepad settings (the registry: FFXI's own config tool writes them; read only): which button is bound to
-- the window's options (padsin000, its 9th entry), and whether the pad is read as XInput (padmode000, its 6th flag).
-- Its place on the pad, for the menu hint's "+": 0 bottom, 1 right, 2 left, 3 top; nil if not a face button.
local function read_pad_binding()
    for _, region in ipairs({ 'PlayOnlineUS', 'PlayOnlineEU', 'PlayOnline' }) do
        local sub = ('SOFTWARE\\%s\\SquareEnix\\FinalFantasyXI'):format(region);   -- (a 32-bit game: WOW6432Node)
        local sin, mode = H.reg_sz(sub, 'padsin000'), H.reg_sz(sub, 'padmode000');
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

-- automatic: the button while the controller is used, the + while the keyboard is (the host says which was used)
function app.input_used(pad)
    if (core.pad_in_use == pad) then return; end
    core.pad_in_use = pad;
    if (lib ~= nil and core.values.prompts == 'auto') then core.apply_prompt(lib); end
end

-- boot.log: each step of starting up and the first frames, written as they happen, to see where a crash happens
local bootlog = nil;
local function step(what)
    if (bootlog == nil) then return; end
    bootlog:write(('%s %s\n'):format(os.date('%H:%M:%S'), what)); bootlog:flush();
end
local boot_frames = 0;

-- Older DLLs are deleted once nothing holds them (a still-loaded one fails to delete, and goes next launch).
-- (the folder's xihdui-*.dll but this one; where the folder cannot be listed, every version up to this one's minor,
-- 0.0.0 to 0.<minor>.199, and the builds after this one's release, <release>.1 to .999 (a build between releases is the
-- last release and a fourth number, the commits since it: tools/xiver.py). The loader's own: Windower's are
-- xihdui-<version>-windower.dll, H.dll_suffix)
local function remove_old_dlls()
    local files = H.files(dir);
    if (type(files) == 'table' and #files > 0) then
        for _, f in ipairs(files) do
            local name = f:match('[^\\/]+$') or f;
            if (name:lower():match('^xihdui%-[%d%.]+' .. (H.dll_suffix or '') .. '%.dll$') and name ~= dllname) then os.remove(dir .. '\\' .. name); end
        end
        return;
    end
    local major, minor = H.version:match('^(%d+)%.(%d+)');
    major, minor = tonumber(major) or 0, tonumber(minor) or 0;
    for mi = 0, minor do
        for pa = 0, 199 do
            local v = ('%d.%d.%d'):format(major, mi, pa);
            if (v ~= H.version) then os.remove(('%s\\xihdui-%s%s.dll'):format(dir, v, H.dll_suffix or '')); end
        end
    end
    local release = H.version:match('^(%d+%.%d+%.%d+)') or H.version;
    for n = 1, 999 do
        local v = ('%s.%d'):format(release, n);
        if (v ~= H.version) then os.remove(('%s\\xihdui-%s%s.dll'):format(dir, v, H.dll_suffix or '')); end
    end
end

-- The UI scale (the settings window's General page): the game lays its menus out at the loader's menu resolution (Ashita:
-- its boot file's 0037 and 0038) and stretches them to the window, so the scale is the window's width over the menus'.
-- The game takes it once, as it starts; uiscale.c changes it as the game runs, and the host keeps it for the next start
-- (H.scale: where, and how).
local next_menu_w = nil;                      -- (the menu width kept for the next start, once read; set again when saved)
-- now: the scale the game runs at; next: the one the game will start with; file: where that is kept (nil if not found)
local function uiscale_state()
    if (lib == nil) then return nil; end
    local c = H.doubles(24); lib.xh_canvas_stats(c);
    local w, h = H.window_size();
    if (c[2] ~= 1 or c[3] <= 0 or w <= 0) then return nil; end
    local st = { w = w, h = h, mw = c[3], mh = c[4], now = w / c[3], file = H.scale.file() };
    local u = H.doubles(8); lib.xh_uiscale_info(u);
    st.live = u[0] == 1 or H.scale.live == true;   -- (it can change as the game runs: the game's code found, its menus up; or the loader changes it: VanaCore)
    if (st.live and u[1] > 0) then st.mw, st.mh, st.now = u[1], u[2], w / u[1]; end   -- (the game's own, at once)
    if (u[3] > 0) then st.start = w / u[3]; end   -- (what the game started at, once changed)
    -- (not 1: menus as big as the picture have no canvas of their own; and the menus 640x360 at the least: at 512x288
    -- the game's own do not follow)
    -- (nor more than 4096 either way, as large as the game's own canvas can be made)
    st.lo = math.max(1.05, math.ceil(math.max(w, h) / 4096 * 20) / 20);
    st.hi = math.max(st.lo, math.min(5, math.floor(math.min(w / 640, h / 360) * 20) / 20));
    if (next_menu_w == nil and st.file ~= nil) then   -- (read once, then kept: the window draws every frame)
        next_menu_w = H.scale.width(st.file) or 0;
    end
    st.next = (next_menu_w ~= nil and next_menu_w > 0) and (w / next_menu_w) or st.now;
    return st;
end

-- the menus at a scale, from the next frame on; false when it cannot be now (then it can only be saved)
local function uiscale_live(scale)
    local st = uiscale_state();
    if (st == nil or not st.live) then return false; end
    scale = math.max(st.lo, math.min(st.hi, scale));
    local mw, mh = math.floor(st.w / scale + 0.5), math.floor(st.h / scale + 0.5);
    if (H.scale.apply ~= nil) then return H.scale.apply(mw, mh); end   -- (the loader's own: VanaCore's resolution.ui)
    return lib.xh_uiscale(mw, mh) == 1;
end

-- keeps the menu resolution for a scale for the next start (where the host keeps it); returns what to say
local function uiscale_save(scale)
    local st = uiscale_state();
    if (st == nil) then return 'The UI scale can be set once the game has drawn its menus.'; end
    if (st.file == nil) then return H.scale.not_found; end
    scale = math.max(st.lo, math.min(st.hi, scale));   -- (typed: kept in the slider's range)
    local mw, mh = math.floor(st.w / scale + 0.5), math.floor(st.h / scale + 0.5);
    local why = H.scale.write(st.file, mw, mh);
    if (why ~= nil) then return why; end
    next_menu_w = mw;
    -- (kept for this screen size, for whatever switches screens: core.scales_parse)
    local sp, all = dir .. '\\uiscale.cfg', {};
    local sf = io.open(sp, 'rb');
    if (sf ~= nil) then all = core.scales_parse(sf:read('*a')); sf:close(); end
    all[('%dx%d'):format(st.w, st.h)] = ('%dx%d'):format(mw, mh);
    sf = io.open(sp, 'wb');
    if (sf ~= nil) then sf:write(core.scales_text(all)); sf:close(); end
    return ('UI scale: %s, saved in %s%s'):format(core.num(st.w / mw), st.file:match('[^\\/]+$'), st.live and '.' or '. It applies the next time the game starts.');
end

local function uiscale()
    if (lib == nil) then return { 'Shown once xihdui is running.' }; end
    local c = H.doubles(24); lib.xh_canvas_stats(c);
    if (c[2] ~= 1 or c[3] <= 0) then return { 'Shown once the game has drawn its menus.' }; end
    local w, h = H.window_size();
    if (w <= 0) then
        return { ('The menus are laid out at %dx%d.'):format(c[3], c[4]), 'The window\'s size could not be read, so the scale is not shown.' };
    end
    local st = uiscale_state();
    return { ('UI scale %.2f: the menus are laid out at %dx%d and stretched to the %dx%d window.'):format(w / c[3], c[3], c[4], w, h),
             st ~= nil and st.live
                 and ('Bigger is bigger menus. Drag the slider: the menus change as you do, and it is saved in %s when you let go.'):format(H.scale.where)
                 or ('Bigger is bigger menus. It cannot change while the game runs here (an update may have changed the game\'s code): a new scale is saved in %s for the next start.'):format(H.scale.where) };
end

-- What is in HD right now, in short lines (for /xh status and the Status tab of the settings window): the build and when
-- it loaded, then a line or two a player needs, a hint only when something needs doing. The counters and sizes behind
-- them are status_all's.
local loaded_at = nil;                           -- (the time app.load ran: the status's first line)
local built = nil;                               -- (the version that built the HD files, read at load: a file not read every frame)
local tuned = 0;                                 -- (look constants taken from tune.txt at load)
local function status()
    if (lib == nil) then return { 'Not running.' }; end
    local s, c = H.doubles(11), H.doubles(24);
    lib.xh_stats(s);
    lib.xh_canvas_stats(c);
    -- (first, the build running and since when: a picture or video of a fix is checked against the build that has it,
    -- and a build installed without a reload is still the old one; the chat's prefix names xihdui)
    local lines = { ('%s, loaded at %s.'):format(H.version, loaded_at or '?') };
    if (core.values.active ~= 'on') then
        lines[#lines + 1] = ('Off. Type %s on to switch it on.'):format(H.cmd);
    else
        local names, menus = s[0] == 1, c[2] == 1 and c[5] > 0;
        if (names and menus) then lines[#lines + 1] = 'On: names, numbers and menus in HD.';
        elseif (names) then lines[#lines + 1] = 'On: names and numbers in HD. Menus: once the game draws them.';
        elseif (menus) then lines[#lines + 1] = 'On: menus in HD. Names and numbers: once one is on screen.';
        else lines[#lines + 1] = 'On: names, numbers and menus in HD once the game draws them.'; end
        if (c[22] > 0) then
            lines[#lines + 1] = ('Menus: %d drawing problems. Type %s canvaslog while they look wrong.'):format(c[22], H.cmd);
        end
    end
    -- (the scales on one line: the UI scale, then the loader's own, Ashita's windows)
    local scale = {};
    local w = H.window_size();
    if (c[2] == 1 and c[3] > 0 and w > 0) then scale[1] = ('UI scale: %s.'):format(core.num(w / c[3])); end
    for _, l in ipairs(H.status_lines and H.status_lines() or {}) do scale[#scale + 1] = l; end
    if (#scale > 0) then lines[#lines + 1] = table.concat(scale, ' '); end
    if (built ~= nil and built ~= H.version) then
        lines[#lines + 1] = ('HD files: made by %s. Type %s build to remake them.'):format(built, H.cmd);
    end
    return lines;
end

-- /xh status all: the short status, then what a bug report or the maintainer needs (the counters, the canvas's sizes,
-- the UI scale's, the look constants tried), then every setting. The report holds the same.
local function status_more()
    local lines = {};
    if (lib == nil) then return lines; end
    local s, c = H.doubles(11), H.doubles(24);
    lib.xh_stats(s);
    lib.xh_canvas_stats(c);
    if (s[0] == 1) then
        lines[#lines + 1] = ('font sheet: in HD, %d names and numbers laid out'):format(s[9]);
    else
        lines[#lines + 1] = 'font sheet: not drawn yet';
    end
    if (core.values.active ~= 'on') then
        lines[#lines + 1] = 'menu canvas: not used, xihdui is off';
    elseif (c[2] == 1 and c[5] > 0) then
        lines[#lines + 1] = ('menu canvas: %dx%d, the game\'s %dx%d'):format(c[5], c[6], c[3], c[4]);
    else
        lines[#lines + 1] = 'menu canvas: not seen yet';
    end
    if (c[22] > 0) then lines[#lines + 1] = ('menu canvas problems: %d'):format(c[22]); end
    local w, h = H.window_size();
    if (c[2] ~= 1 or c[3] <= 0) then lines[#lines + 1] = 'UI scale: not known until the game draws its menus';
    elseif (w <= 0) then lines[#lines + 1] = ('UI scale: menus %dx%d, window size unreadable'):format(c[3], c[4]);
    else lines[#lines + 1] = ('UI scale: %s, menus %dx%d, window %dx%d'):format(core.num(w / c[3]), c[3], c[4], w, h); end
    if (tuned > 0) then lines[#lines + 1] = ('look constants from tune.txt: %d'):format(tuned); end
    return lines;
end
local STATUS_ALL = { status, status_more, core.summary };   -- (asked apart in the report: one failing leaves the others)
local function status_all()
    local lines = {};
    for _, part in ipairs(STATUS_ALL) do for _, l in ipairs(part()) do lines[#lines + 1] = l; end end
    return lines;
end

-- Names shown: the names of the entities the setting hides, sent to the DLL (which then draws neither the game's
-- name nor its own) when they change, checked twice a second. Players have spawn flag 0x01; anyone else (NPCs,
-- monsters) is a non-player (the host says which an entity is). "none" needs no list (the DLL hides every name).
local function hidden_names()
    local mode = core.values.namemode;
    if (mode == 'all' or mode == 'none') then return ''; end
    local self_i = H.self_index();
    local names = {};
    local self_too = mode == 'hideself' or mode == 'hidepcself' or mode == 'hidenpcself';
    if (self_too) then
        local me = H.self_name();
        if (me ~= nil and me ~= '') then names[#names + 1] = me; end
    end
    if (mode ~= 'hideself') then
        local pc = mode == 'hidepc' or mode == 'hidepcself';
        H.each_entity(function (i, name, is_pc)
            if (i ~= self_i and name ~= nil and name ~= '' and is_pc == pc) then names[#names + 1] = name; end
        end);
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
    if (ok and list ~= core.names_sent) then lib.xh_hidenames(0, list); core.names_sent = list; end
end

-- one line: the main commands, and where every one is (the README's Commands: docs/commands.md lists each setting)
local function help()
    local c = H.cmd;
    -- (what this loader has: Windower has no settings window, so there the bare command gives the status)
    say(('%s%s status | on | off | uiscale <n> | build | report. Every command is in the README\'s Commands.'):format(
        H.settings_window ~= nil and (c .. ' opens the settings window. ') or '', c));
end

-- the version that built the HD files (xh_build.txt's first line, written by the build), or nil
local function built_version()
    local f = io.open(dir .. '\\xh_build.txt', 'r');
    if (f == nil) then return nil; end
    local v = (f:read('*l') or ''):match('^version%s+(%S+)');
    f:close();
    return v;
end

-- /xh report's own lines: /xh status all (the status, its counters, the settings), and what built the HD files (each
-- font by its file's name only)
local function report_lines()
    local lines = {};
    for _, part in ipairs(STATUS_ALL) do
        local ok, got = (H.pcall or pcall)(part);   -- (H.pcall: Windower's, through which a call may wait for a frame)
        for _, l in ipairs(ok and got or { '? ' .. tostring(got) }) do lines[#lines + 1] = l; end
    end
    local f = io.open(dir .. '\\xh_build.txt', 'r');
    if (f == nil) then lines[#lines + 1] = 'HD files: not built (xh_build.txt missing)'; return lines; end
    for l in f:lines() do lines[#lines + 1] = 'build: ' .. l:gsub('%a:[\\/].*[\\/]', ''); end
    f:close();
    return lines;
end

-- The build (build.cmd, in a window of its own, with the fonts chosen last time: one not chosen yet takes the recommended
-- font, never asked there, behind the game; build.cmd run by hand asks). When
-- it ends it writes xh_build_done.txt ("ok" or what went wrong); seen here once a second, xihdui then reloads.
local building = false;
local build_slow_told = false;             -- the build's window slow to open, told of
local older_told = 0;                      -- times an older copy was switched off, told of
local harvest_wait, harvest_told = 0, 0;   -- textures the DLL waits to save for the next build; saved ones told of
local harvest_seen, harvest_quiet = 0, 0;  -- saved ones seen, and checks since the last was (told once they stop coming)
-- (not os.execute: the game waits for that, and froze for good when its command did not come back)
local function run_build()
    local line = core.build_command(os.getenv('ComSpec') or 'C:\\Windows\\System32\\cmd.exe', dir, H.game_dir and H.game_dir() or nil);
    return H.spawn(line, dir);
end
local function start_build()
    if (not building and H.spawned() == 0) then building = true; end   -- (one started before a reload, still running)
    if (building) then say('The build is already running in its own window. xihdui reloads when it is done.'); return; end
    if (not exists(dir .. '\\build.cmd')) then warn('Couldn\'t build: build.cmd is missing from the addon folder. Extract the whole zip again.'); return; end
    os.remove(dir .. '\\xh_build_done.txt');
    local ok, started = pcall(run_build);
    if (not ok or not started) then warn(('Couldn\'t start the build. Run build.cmd in the addon folder, then type %s.'):format(H.reload_words)); return; end
    building, build_slow_told = true, false;
    say('Building the HD files in their own window, several minutes the first time. xihdui reloads when it is done.');
end
local function build_check()
    if (building) then
        local f = io.open(dir .. '\\xh_build_done.txt', 'r');
        if (f == nil) then
            local s = H.spawned();
            -- (its window closed before it was done: not running any more)
            if (s == 1) then
                building = false;
                warn(('The build\'s window was closed before it was done. Type %s build to start it again.'):format(H.cmd));
            elseif (s == 2) then
                building = false;
                warn(('Windows would not start the build. Run build.cmd in the addon folder, then type %s.'):format(H.reload_words));
            elseif (s == 3 and not build_slow_told) then   -- (Windows has not made it yet: it may still come)
                build_slow_told = true;
                warn(('The build\'s window has not opened yet. If it does not open, run build.cmd in the addon folder, then type %s.'):format(H.reload_words));
            end
            return;
        end
        H.spawn_release();                     -- (done: let go of it)
        local r = f:read('*l') or '';
        f:close();
        os.remove(dir .. '\\xh_build_done.txt');
        building = false;
        if (r == 'ok') then
            say('The build is done. Reloading xihdui.');
            H.reload();
        else warn(('The build stopped: %s. Its window says more.'):format(r)); end
    end
    -- (said once they stop coming, or all are in: they come one by one as windows are first opened)
    if (lib ~= nil and harvest_wait > 0) then
        local n = lib.xh_harvested();
        if (n > harvest_seen) then harvest_seen, harvest_quiet = n, 0; else harvest_quiet = harvest_quiet + 1; end
        if (n > harvest_told and (n >= harvest_wait or harvest_quiet >= 10)) then
            harvest_told = n;
            say(('Saved %d of the game\'s pictures that show only while it runs. Type %s build to make them HD.'):format(n, H.cmd));
        end
    end
    -- an older copy loaded beside this one (a trial of an earlier version) tried to turn it off:
    -- it was turned off instead
    local refused = lib ~= nil and tonumber(lib.xh_older_refused()) or 0;
    if (refused > older_told) then
        older_told = refused;
        warn(core.other_copy(H.str(lib.xh_older_path()), 'xihdui', H.version, H.reload_words:match('^(%S+)')));
    end
end

-- a build started before a reload (the DLL stays loaded, and knows of it; this Lua does not): watched again, and one
-- that ended meanwhile acted on at the next check (without this, xh_spawn refused every later build till a restart)
local function resume_build()
    local s = H.spawned();
    if (s == 0 or s == 3 or (s == 1 and exists(dir .. '\\xh_build_done.txt'))) then building = true; end
end

--[[
* tune.txt: look constants tried without a build (dll\xh\tune.c lists them), a "NAME value" a line, read when xihdui
* loads; "/xh tune NAME value" sets one at once and keeps it there. A value kept for good goes into tune.c, so the
* replay gate checks it and everyone gets it.
--]]
local tunepath;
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
    if (lib == nil or not pcall(function () return lib.xh_tune; end)) then return 0, {}; end
    lib.xh_tune(nil, 0);
    local t, order = tune_read();
    local unknown = {};
    for _, n in ipairs(order) do if (lib.xh_tune(n, t[n]) == 0) then unknown[#unknown + 1] = n; end end
    return #order - #unknown, unknown;
end
local function tune_command(name, value)
    if (not pcall(function () return lib.xh_tune; end)) then warn('This build has no tuning. Restart the game to load the new one.'); return; end
    if (name == nil or name:lower() == 'list') then
        for line in H.str(lib.xh_tunes()):gmatch('[^\n]+') do
            local n, v, made = line:match('^(%S+) (%S+) (%S+)$');
            say(('%s %s%s'):format(n, v, v ~= made and (' (made %s)'):format(made) or ''));
        end
        say(('%s tune NAME value tries one (kept in tune.txt); %s tune reset puts them all back.'):format(H.cmd, H.cmd));
        return;
    end
    if (name:lower() == 'reset') then os.remove(tunepath); tune_apply(); say('Every look constant is back to its value as made (tune.txt removed).'); return; end
    name = name:upper();
    local v = tonumber(value or '');
    if (v == nil) then
        for line in H.str(lib.xh_tunes()):gmatch('[^\n]+') do
            local n, cur, made = line:match('^(%S+) (%S+) (%S+)$');
            if (n == name) then say(('%s is %s (made %s).'):format(n, cur, made)); return; end
        end
        warn(('No look constant %s: %s tune lists them.'):format(name, H.cmd)); return;
    end
    if (lib.xh_tune(name, v) == 0) then warn(('No look constant %s: %s tune lists them.'):format(name, H.cmd)); return; end
    local t, order = tune_read();
    if (t[name] == nil) then order[#order + 1] = name; end
    t[name] = v;
    local f = io.open(tunepath, 'w');
    if (f ~= nil) then
        f:write(('# look constants tried (dll\\xh\\tune.c): NAME value; %s tune reset removes this file\n'):format(H.cmd));
        for _, n in ipairs(order) do f:write(('%s %s\n'):format(n, tostring(t[n]))); end
        f:close();
    end
    say(('%s is %s now (kept in tune.txt).'):format(name, tostring(v)));
end

-- The load's one line (MESSAGES.md: the version, on or off, and what to type), and nothing else unless something is wrong.
local function say_loaded()
    if (core.values.active == 'on') then say(('%s on. %s for settings.'):format(H.version, H.cmd));
    else say(('%s, switched off. %s on to switch it on.'):format(H.version, H.cmd)); end
end

-- a line the build wrote for the game ("tell" in xh_build.txt) names Ashita's command: the loader's own here
local function own_cmd(t) return ((' ' .. t):gsub(' /xh ', ' ' .. H.cmd .. ' '):sub(2)); end

function app.load()
    loaded_at = os.date('%H:%M');
    built, tuned = nil, 0;
    update.start('xirefined/xihdui');
    step('load'); remove_old_dlls(); step('old DLLs removed');
    local l, why = H.load_dll(dir .. '\\' .. dllname);
    if (l == nil) then
        if (not exists(dir .. '\\' .. dllname)) then   -- (most often a zip extracted in part, or an old DLL left over)
            -- (the zip's files start with addons\xihdui\: extracted into the addon folder, they would nest)
            warn(('Couldn\'t start: %s is missing. Extract the whole zip into your %s folder, then type %s.'):format(dllname, H.dll_suffix and 'Windower' or 'Ashita', H.reload_words));
        else
            warn(('Couldn\'t start: %s is there, but Windows would not load it (%s). If your antivirus blocked it, allow it, then type %s.'):format(dllname, tostring(why), H.reload_words));
        end
        return;
    end
    step('DLL loaded; installing');
    resume_build();
    -- the HD files are made on this PC (build.cmd): without them xihdui changes nothing
    if (not exists(dir .. '\\xh_sheet.bin') or not exists(dir .. '\\xh_glyphs.bin')) then
        warn(('The HD files are not built yet, so nothing is in HD. Type %s build, or run build.cmd in the addon folder.'):format(H.cmd));
        return;
    end
    -- (Windower finds the device in the game's code: none before the game has made it, or after an update moved it)
    local dev = H.device();
    if (dev == nil) then
        warn(('Couldn\'t start: %s. Type %s once the game shows its title screen.'):format(core.install_errors[-7], H.reload_words));
        return;
    end
    local r = l.xh_install(dev, dir .. '\\xh_sheet.bin', dir .. '\\xh_glyphs.bin');
    if (r == -1) then
        lib = l;   -- still running from before (it was never unloaded): keep control of it, its settings applied again
        core.load(cfgpath); core.apply_all(lib); tuned = tune_apply();
        built = built_version();
        say_loaded();
        return;
    end
    if (r ~= 0) then
        warn(('Couldn\'t start: %s.'):format(core.install_errors[r] or ('error %d'):format(r)));
        return;
    end
    step(('installed: %d'):format(r));
    lib = l;
    -- (older xihdui copies still loaded from a reload are switched off by the install; only ones from before 0.11.0
    -- cannot be)
    if (lib.xh_old_copies() > 0) then warn('An xihdui from before 0.11.0 is still running from an earlier reload. Restart the game once to clear it.'); end
    -- HD replacements for window parts, buttons and title letters (optional: xh_textures.bin)
    if (exists(dir .. '\\xh_textures.bin')) then
        if (lib.xh_textures(dir .. '\\xh_textures.bin') < 0) then warn(('Couldn\'t read xh_textures.bin, so the windows and buttons are the game\'s. Type %s build.'):format(H.cmd)); end
    end
    -- the game's help lines (optional: xh_help.bin), for the Help line drawn whole when the network window is hidden
    if (exists(dir .. '\\xh_help.bin')) then
        if (lib.xh_helptext(dir .. '\\xh_help.bin') < 0) then warn(('Couldn\'t read xh_help.bin, so the Help line is the game\'s. Type %s build.'):format(H.cmd)); end
    end
    -- the big font's letters (optional: xh_bigfont.bin), for its own spacing (the chat log, the Help line)
    if (exists(dir .. '\\xh_bigfont.bin')) then
        if (lib.xh_bigfont(dir .. '\\xh_bigfont.bin') < 0) then warn(('Couldn\'t read xh_bigfont.bin, so the chat log keeps the game\'s spacing. Type %s build.'):format(H.cmd)); end
    end
    -- the game's textures to save for the next build (those only in its memory: xh_harvest.txt, from the build)
    if (exists(dir .. '\\xh_harvest.txt')) then harvest_wait = lib.xh_harvest(dir .. '\\xh_harvest.txt', dir .. '\\ref'); end
    -- files built by another version: still read, but its HD files may be out of step
    built = built_version();
    if (built ~= nil and built ~= H.version) then
        warn(('The HD files were built by xihdui %s. Type %s build to make them for %s.'):format(built, H.cmd, H.version));
    end
    -- what the build could not do and said so (a font not on this PC: "tell ..." lines in xh_build.txt)
    local bt = io.open(dir .. '\\xh_build.txt', 'r');
    if (bt ~= nil) then
        local lines = {};
        for l2 in bt:lines() do lines[#lines + 1] = l2; local t = l2:match('^tell%s+(.+)$'); if (t ~= nil) then warn(own_cmd(t)); end end
        bt:close();
        -- (not wrong, but HD left out until a build: one line, with what to type)
        local n = core.saved_since(lines, function (name) return exists(('%s\\ref\\%s.tex'):format(dir, name)); end);
        if (n > 0) then say(('%d of the game\'s pictures were saved since the last build. Type %s build to make them HD.'):format(n, H.cmd)); end
    end
    step('textures loaded'); core.load(cfgpath); step('settings read'); core.apply_all(lib); step('settings applied');
    local unknown;
    tuned, unknown = tune_apply();   -- (how many: /xh status all)
    if (#unknown > 0) then warn(('tune.txt names %s, which this build does not have.'):format(table.concat(unknown, ', '))); end
    core.prompt_bound = read_pad_binding(); core.apply_prompt(lib); step('pad binding read');
    say_loaded();
end

function app.unload()
    if (bootlog ~= nil) then bootlog:close(); bootlog = nil; end
    H.remote_gone();
    if (lib == nil) then return; end
    -- (unloaded on a thread other than the one drawing, on either loader: the DLL unhooks after its next frame, on that
    -- one, no one waiting for it)
    if (H.unload_later and lib.xh_uninstall_later() == 0) then lib = nil; return; end
    if (lib.xh_uninstall() == 1) then
        -- another addon hooked the game's graphics after xihdui: unhooking would cut it out, so xihdui stays in place,
        -- doing nothing, until it is loaded again
        say('Switched off but kept in place: an addon loaded after xihdui draws through it. Loading xihdui again switches it back on.');
    end
    lib = nil;
end

-- A capture's size and what it holds, said once it is written: a GitHub issue takes files up to 25 MB, and a capture
-- holds everything on screen (text.txt as plain text: the chat log, names), so it is for sharing with care.
local capture_wait = nil;
local function folder_size(d)
    local total = 0;
    for _, sub in ipairs({ '', '\\tex' }) do
        for _, name in ipairs(H.files(d .. sub) or {}) do
            local f = io.open(d .. sub .. '\\' .. name, 'rb');
            if (f ~= nil) then total = total + (f:seek('end') or 0); f:close(); end
        end
    end
    return total;
end
local function capture_done(d, note)
    if (note ~= nil) then                        -- (what's wrong, in the player's words: note.txt beside capture.txt)
        local f = io.open(d .. '\\note.txt', 'w');
        if (f ~= nil) then f:write(note, '\n'); f:close(); else H.caution('Couldn\'t write your note beside the capture.'); end
    end
    local mb = folder_size(d) / (1024 * 1024);
    say(('Capture saved: captures\\%s, %.0f MB. %s'):format(d:match('[^\\]+$') or d, mb,
        mb > 24 and 'Zip it for an issue; a zip over 25 MB goes by a link.' or 'Zip it for an issue.'));
    H.caution('It holds everything on screen, chat and names too. Look before you share it, or capture again with the chat log closed.');
end

-- /xh <cmd> [value]: args as from the command line (args[1] is the command itself)
local function run(args)
    local cmd, value = (args[2] or ''):lower(), args[3];
    if (update.command({ cmd, args[3] and args[3]:lower() }, say)) then return; end
    if (cmd == 'build') then start_build(); return; end   -- (works when xihdui could not start: nothing built yet)
    if (cmd == 'report') then say(report.run({ name = 'xihdui', version = H.version, dir = dir, lines = report_lines() })); return; end
    if (lib == nil) then warn('Not running. The message from when it loaded says why.'); return; end
    if (#args > 3) then value = table.concat(args, ' ', 3); end   -- (a value with spaces: a title)
    -- (a capture's note as typed, from the line itself where the loader gives it (Ashita: its split cut "for names in
    -- [the chat]" at the "["))
    if (cmd == 'capture' and type(args.raw) == 'string') then value = args.raw:match('^%s*%S+%s+%S+%s*(.-)%s*$') or value; end
    if (cmd == '' or cmd == 'settings' or cmd == 'config') then
        if (H.settings_window ~= nil) then H.settings_window();
        else                                    -- (a loader with no settings window: the status; status all lists the settings)
            for _, line in ipairs(status()) do say(line); end
        end
    elseif (cmd == 'uiscale') then   -- (the General page's slider, from chat)
        local st = uiscale_state();
        if (value == nil) then
            if (st == nil) then say(uiscale()[1]);
            else say(('UI scale: %s. Bigger is bigger menus.'):format(core.num(st.now))); end
            if (st ~= nil and math.abs(st.next - st.now) > 0.01) then say(('Saved for the next start: %.2f.'):format(st.next)); end
        elseif (tonumber(value) == nil or tonumber(value) < 1) then
            warn(('UI scale takes 1 or more, bigger for bigger menus: %s uiscale 3.5.'):format(H.cmd));
        else
            uiscale_live(tonumber(value));
            say(uiscale_save(tonumber(value)));
        end
    elseif (cmd == 'status') then               -- (all: the counters and every setting too, as the report has them)
        local all = (value or ''):lower();
        if (all ~= '' and all ~= 'all') then warn(('%s status takes all, or nothing.'):format(H.cmd)); return; end
        for _, line in ipairs(all == 'all' and status_all() or status()) do say(line); end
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
        if (lib.xh_log(p, 2) == 0) then say('Recording the next two frames to frames.log.'); else warn('Couldn\'t open frames.log.'); end
    elseif (cmd == 'perf') then
        local o = H.doubles(4); lib.xh_perf(o);
        say(('xihdui per frame: %.3f ms on text (%.0f glyphs looked up), %.0f textures matched; the whole frame %.2f ms (%.0f fps).'):format(o[0], o[1], o[2], o[3], o[3] > 0 and 1000 / o[3] or 0));
    elseif (cmd == 'capture') then
        -- /xh capture [frames] [what's wrong]: a number first is the frames (an animation); the words after it (or all of
        -- them) are kept beside the capture in note.txt, so a report says what to look at without a message of its own
        local p = ('%s\\captures\\%s\\capture.txt'):format(dir, os.date('%Y%m%d_%H%M%S'));   -- each its own, with its textures
        local count, note = (value or ''):match('^%s*(%d+)%s*(.-)%s*$');
        if (count == nil) then note = (value or ''):match('^%s*(.-)%s*$'); end
        local n = math.max(1, math.min(300, math.floor(tonumber(count or '') or 1)));
        if (note == '') then note = nil; end
        if (lib.xh_capture(p, n) == 0) then
            local d = p:match('^(.*)\\');
            say(('Recording the next %s to captures\\%s%s.'):format(n == 1 and 'frame' or n .. ' frames', d:match('[^\\]+$'),
                note and ', with your note' or ''));
            -- (its size said once it is written, and the note written then: on Windower the capture starts on the
            -- game's thread, its folder made a frame later)
            capture_wait = { dir = d, frames = n + 30, note = note };
        else warn(('Couldn\'t open captures\\%s.'):format(p:match('([^\\]+)\\capture%.txt$'))); end
    elseif (cmd == 'helplog') then              -- the Help line's doings, to helplog.txt, until /xh helplog off
        if (value == 'off') then lib.xh_helplog(nil); say('Help line log stopped.');
        else
            local p = dir .. '\\helplog.txt';
            if (lib.xh_helplog(p) == 0) then say(('Logging the Help line to helplog.txt. %s helplog off stops it.'):format(H.cmd)); else warn('Couldn\'t open helplog.txt.'); end
        end
    elseif (cmd == 'fontdump') then             -- (research) the game's fonts as they are in memory, to fontdump.txt
        local p = dir .. '\\fontdump.txt';
        local n = lib.xh_fontdump(p);
        if (n >= 0) then say(('%d glyph shapes written to fontdump.txt.'):format(n)); else warn('Couldn\'t write fontdump.txt.'); end
    elseif (cmd == 'canvaslog') then            -- (two frames, or as many as asked: up to 600)
        local p = dir .. '\\canvas.log';
        local n = math.max(1, math.min(600, math.floor(tonumber(value or '') or 2)));
        if (lib.xh_canvas_log(p, n) == 0) then say(('Recording the menus for %d frames to canvas.log.'):format(n)); else warn('Couldn\'t open canvas.log.'); end
    elseif (cmd == 'canvas' and (value == 'on' or value == 'off')) then   -- (research: the 4x menu canvas off, until reloaded)
        lib.xh_canvas(value == 'on' and 1 or 0);
        say(('Menu canvas: %s until xihdui reloads.'):format(value));
    elseif (core.by_key[cmd] ~= nil) then
        if (value == nil) then
            local s = core.by_key[cmd];
            say(('%s is %s. Change it with %s %s <value>.'):format(s.label, s.words(core.values[cmd]), H.cmd, cmd));
            return;
        end
        local said, why = core.set(lib, cmd, value);
        if (said == nil) then warn((why:gsub('^%l', string.upper)) .. '.'); return; end
        save();
        say(said);
    else
        warn(('There is no %s %s.'):format(H.cmd, cmd));
        help();
    end
end
function app.command(args) run(args); end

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
local remote_tick = 0;
local remote_dir;
local me = {};
-- this process: its id, its program, and so the server (the retail game runs in PlayOnline's pol.exe); false until known
local function who()
    me.pid = H.pid();
    if (me.pid == nil) then return false; end
    me.exe = H.exe_name() or '?';
    me.server = me.exe:lower() == 'pol.exe' and 'retail' or 'private';
    return true;
end
local function remote_file(ext) return ('%s\\%d.%s'):format(remote_dir, me.pid, ext); end
local function remote_announce()
    local ok, name = pcall(H.self_name);
    name = ok and name or '';
    if (me.told == name) then return; end
    local f = io.open(remote_file('txt'), 'w');
    if (f == nil) then return; end
    f:write(('pid %d\nserver %s\nexe %s\nname %s\nversion %s\n'):format(me.pid, me.server, me.exe, name, H.version));
    f:close();
    me.told = name;
end
local function remote()
    if (not H.dir_exists(remote_dir)) then me.told = nil; return; end   -- (no remote\ folder: off)
    if (me.pid == nil and not who()) then return; end   -- (Windower's: from the DLL, once loaded)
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
        local cmd = line:gsub('^%s*/xihdui%s*', ''):gsub('^%s*/xh%s*', ''):gsub('%s+$', '');
        if (cmd ~= '') then
            sink = {};
            if (cmd == 'reload') then
                H.reload();
                sink[1] = 'reloading xihdui';
            elseif (cmd == 'screenshot') then
                sink[1] = H.screenshot() == false and 'no screenshot: not on this loader' or 'screenshot taken';
            elseif (cmd == 'xitest') then            -- (the test server's driver addon, xitest: it runs only
                H.load_driver();                     -- on the test server's client)
                sink[1] = 'loading xitest';
            else
                local args = { H.cmd };
                for w in cmd:gmatch('%S+') do args[#args + 1] = w; end
                local ok, err = (H.pcall or pcall)(run, args);
                if (not ok) then sink[#sink + 1] = 'error: ' .. tostring(err); end
            end
            if (out) then out:write(('%s  %s  %s\n'):format(os.date('%H:%M:%S'), cmd, table.concat(sink, ' | '))); end
            sink = nil;
        end
    end
    if (out) then out:close(); end
end

-- each frame: the update check, the names hidden, the boot log's frames, twice a second the remote file and the
-- build, a capture's size once written
function app.present()
    update.step();
    if (lib ~= nil) then update_names(); end
    if (boot_frames < 600) then
        boot_frames = boot_frames + 1;
        if (boot_frames % 60 == 0) then step(('frame %d'):format(boot_frames)); end
        if (boot_frames == 600 and bootlog ~= nil) then bootlog:close(); bootlog = nil; end
    end
    remote_tick = remote_tick + 1;
    if (remote_tick >= 30) then remote_tick = 0; remote(); build_check(); end
    if (capture_wait ~= nil) then
        capture_wait.frames = capture_wait.frames - 1;
        if (capture_wait.frames <= 0) then local d, note = capture_wait.dir, capture_wait.note; capture_wait = nil; capture_done(d, note); end
    end
end

-- what the settings window (the host's) uses
function app.lib() return lib; end
app.core = core;
app.save = save;
app.status = status;
app.uiscale = uiscale;
app.uiscale_state = uiscale_state;
app.uiscale_live = uiscale_live;
app.uiscale_save = uiscale_save;

-- the host, once, before load: H.version, H.dir, H.cmd and the rest (see xh_host_ashita.lua)
function app.init(host)
    H = host;
    update, report = H.update, H.report;
    dir = H.dir;
    core.dir = dir;
    cfgpath = dir .. '\\xihdui.cfg';
    dllname = ('xihdui-%s%s.dll'):format(H.version, H.dll_suffix or '');
    tunepath = dir .. '\\tune.txt';
    remote_dir = dir .. '\\remote';
    who();                                     -- (not yet known where only the DLL can say: remote() asks again)
    H.remote_gone = function () if (me.pid ~= nil) then os.remove(remote_file('txt')); end end;   -- (unloaded: no longer there to take commands)
    bootlog = io.open(dir .. '\\boot.log', 'w');
end

return app;
