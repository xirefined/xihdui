--[[
* hdui - HD text for FINAL FANTASY XI: nameplates, damage numbers and menus drawn again at full resolution, without
* changing any game file.
*
*   /hdui                    opens the settings window
*   /hdui status             what is in HD right now
*   /hdui <setting> <value>  changes one setting (see /hdui help); remembered in hdui.cfg
*   /hdui sqex | reset       Square Enix's look in HD | hdui's defaults
*   /hdui on | off           HD text on or off
*
* Files in this folder: hdui-<version>.dll (versioned: a running game keeps an old one loaded), hdui_sheet.bin and
* hdui_glyphs.bin (built by the repo's fonts\build_all.ps1), hdui_core.lua (settings), hdui_ui.lua (window).
--]]

addon.name      = 'hdui';
addon.author    = 'petreman';
addon.version   = '0.11.6';
addon.desc      = 'HD text for FFXI: nameplates, damage numbers and menus drawn again at full resolution.';
addon.link      = '';

require 'common';
local chat  = require 'chat';
local ffi   = require 'ffi';
local imgui = require 'imgui';
local core  = require 'hdui_core';
local ui    = require 'hdui_ui';

ffi.cdef[[
    int hdui_install(void* dev, const char* atlas, const char* glyphs);
    int hdui_uninstall(void);
    void hdui_config(int swap, int top, int mips, float nudge);
    void hdui_style(int set, int sqex, float tracking, float size);
    void hdui_active(int on);
    void hdui_glyphs(int natural);
    void hdui_net(float size, int show);
    int hdui_textures(const char* path);
    void hdui_netarrows(int show);
    void hdui_netfade(int on);
    void hdui_wordspace(int on);
    void hdui_cursorstyle(int style);
    int hdui_helptext(const char* path);
    int hdui_bigfont(const char* path);
    int hdui_helplog(const char* path);
    void hdui_helpscroll(int revamped);
    void hdui_prompt(int place, int style, int keycap);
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
    int hdui_capture(const char* path, int frames);
    int hdui_fontdump(const char* path);
]]

local lib = nil;
local dir = addon.path:gsub('[\\/]+$', '');
local cfgpath = dir .. '\\hdui.cfg';
core.dir = dir;

-- messages go to the chat log, and to the remote log while a remote command runs (see remote below)
local sink = nil;
local function say(msg) print(chat.header(addon.name):append(chat.message(msg))); if (sink) then sink[#sink + 1] = msg; end end
local function warn(msg) print(chat.header(addon.name):append(chat.error(msg))); if (sink) then sink[#sink + 1] = 'error: ' .. msg; end end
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
local dllname = ('hdui-%s.dll'):fmt(addon.version);
-- (every version up to this one's minor, 0.0.0 to 0.<minor>.199, but this one: no list to keep by hand)
local function remove_old_dlls()
    local major, minor = addon.version:match('^(%d+)%.(%d+)');
    major, minor = tonumber(major) or 0, tonumber(minor) or 0;
    for mi = 0, minor do
        for pa = 0, 199 do
            local v = ('%d.%d.%d'):fmt(major, mi, pa);
            if (v ~= addon.version) then os.remove(('%s\\hdui-%s.dll'):fmt(dir, v)); end
        end
    end
end

-- What is in HD right now, in plain sentences (for /hdui status and the bottom of the settings window).
local function status()
    if (lib == nil) then return { 'hdui is not running.' }; end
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
        lines[#lines + 1] = 'hdui is off: the game is drawn as if hdui were not loaded.';
    elseif (c[2] == 1 and c[5] > 0) then
        lines[#lines + 1] = ('Menus are drawn at %dx%d instead of %dx%d.'):fmt(c[5], c[6], c[3], c[4]);
    else
        lines[#lines + 1] = 'The menu canvas has not been seen yet; it will be found when the game next draws its menus.';
    end
    if (c[22] > 0) then
        lines[#lines + 1] = ('The menu canvas hit %d problems; /hdui canvaslog records two frames to look into them.'):fmt(c[22]);
    end
    return lines;
end

-- The Nameplate plugin (names and damage numbers kept from stretching at 16:9, their height in pixels, stars, which
-- names show): hdui's settings for it run its commands, and save its settings file, while it is loaded.
local function nameplate_loaded()
    local ok, r = pcall(function () return AshitaCore:GetPluginManager():IsLoaded('Nameplate'); end);
    return ok and r == true;
end
core.nameplate = function (cmd)
    if (not nameplate_loaded()) then return; end
    local cm = AshitaCore:GetChatManager();
    cm:QueueCommand(-1, '/nameplate ' .. cmd);
    cm:QueueCommand(-1, '/nameplate save');
end
-- at load: hdui's settings for Nameplate and Nameplate's own file agree. A setting hdui.cfg does not have yet takes
-- Nameplate's value (nothing changes when hdui first takes these over); one that differs is sent to Nameplate.
local function sync_nameplate()
    if (not nameplate_loaded()) then return; end
    local f = io.open(AshitaCore:GetInstallPath() .. '\\config\\nameplate\\defaults.ini', 'r');
    if (f == nil) then return; end
    local ini = {};
    for line in f:lines() do
        local k, v = line:match('^%s*(%w+)%s*=%s*(%-?%d+)');
        if (k ~= nil) then ini[k] = tonumber(v); end
    end
    f:close();
    local theirs = {
        namepx = ini.FontSizeInPx and tostring(ini.FontSizeInPx),
        dmgpx = ini.DamageFontSizeInPx and tostring(ini.DamageFontSizeInPx),
        stars = ini.HideStars and (ini.HideStars ~= 0 and 'off' or 'on'),
        namemode = ini.NameMode and core.NAME_MODES[ini.NameMode + 1],
    };
    local adopted = false;
    for _, key in ipairs({ 'namepx', 'dmgpx', 'stars', 'namemode' }) do
        local v = theirs[key];
        if (v ~= nil and not core.loaded[key]) then
            if (core.by_key[key].check(v) ~= nil) then core.values[key] = core.by_key[key].check(v); adopted = true; end
        elseif (v ~= core.values[key]) then
            core.by_key[key].apply(lib, core.values[key]);
        end
    end
    if (adopted) then save(); end
end

local function help()
    say('Type /hdui to open the settings window. Commands:');
    say('/hdui status, /hdui on | off (hdui as a whole), /hdui sqex (Square Enix\'s look in HD), /hdui reset (hdui\'s defaults)');
    say('/hdui capture [frames]: records one frame (or up to 300, for an animation) of the screen as it is, with the text hdui read (text.txt), for looking into a problem (captures\\<time>\\capture.txt)');
    for _, s in ipairs(core.settings) do
        say(('/hdui %s <value>: %s, now %s'):fmt(s.key, s.label:lower(), s.words(core.values[s.key])));
    end
end

ashita.events.register('load', 'load_cb', function ()
    step('load'); remove_old_dlls(); step('old DLLs removed');
    local ok, l = pcall(ffi.load, dir .. '\\' .. dllname);
    if (not ok) then warn(('hdui could not start: %s could not be loaded (%s).'):fmt(dllname, tostring(l))); return; end
    step('DLL loaded; installing');
    local r = l.hdui_install(ffi.cast('void*', AshitaCore:GetDirect3DDevice()), dir .. '\\hdui_sheet.bin', dir .. '\\hdui_glyphs.bin');
    if (r == -1) then
        lib = l;   -- still running from before (it was never unloaded): keep control of it
        core.load(cfgpath); core.apply_all(lib);
        say('hdui was still running; its settings have been applied again.');
        return;
    end
    if (r ~= 0) then
        warn(('hdui could not start: %s.'):fmt(core.install_errors[r] or ('error %d'):fmt(r)));
        return;
    end
    step(('installed: %d'):fmt(r));
    lib = l;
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
    step('textures loaded'); core.load(cfgpath); step('settings read'); core.apply_all(lib); step('settings applied');
    sync_nameplate(); step('Nameplate matched');
    core.prompt_bound = read_pad_binding(); core.apply_prompt(lib); step('pad binding read');
    say(('hdui %s is on: names, damage numbers and menus in HD. Type /hdui for the settings.'):fmt(addon.version));
end);

ashita.events.register('unload', 'unload_cb', function ()
    if (core.window_speed_reset ~= nil) then core.window_speed_reset(); end   -- (the game's own speed back)
    if (bootlog ~= nil) then bootlog:close(); bootlog = nil; end
    if (lib == nil) then return; end
    if (lib.hdui_uninstall() == 1) then
        -- another addon hooked the game's graphics after hdui: unhooking would cut it out, so hdui stays in place,
        -- doing nothing, until it is loaded again
        say('hdui is off. Another addon hooked the game\'s graphics after it, so hdui stays in place doing nothing; loading it again turns it back on.');
    end
    lib = nil;
end);


-- /hdui <cmd> [value]: args as from the command line (args[1] is '/hdui')
local function run(args)
    if (lib == nil) then warn('hdui is not running (see the message from when it loaded).'); return; end
    local cmd, value = (args[2] or ''):lower(), args[3];
    if (#args > 3) then value = table.concat(args, ' ', 3); end   -- (a value with spaces: a title)
    if (cmd == '' or cmd == 'settings' or cmd == 'config') then
        ui.open[1] = not ui.open[1];
    elseif (cmd == 'status') then
        for _, line in ipairs(status()) do say(line); end
        for _, line in ipairs(core.summary()) do say(line); end
    elseif (cmd == 'help') then
        help();
    elseif (cmd == 'on' or cmd == 'off') then
        say((core.set(lib, 'active', cmd)));
        save();
    elseif (cmd == 'sqex') then
        for k, v in pairs(core.preset_sqex) do core.set(lib, k, v); end
        save();
        say('Square Enix\'s look, in HD: their spacing everywhere, the game\'s sizes, names hidden by walls.');
    elseif (cmd == 'reset') then
        core.reset_values();
        core.apply_all(lib, true);
        save();
        say('Back to hdui\'s defaults.');
    elseif (cmd == 'log') then
        local p = dir .. '\\frames.log';
        if (lib.hdui_log(p, 2) == 0) then say(('Recording the next two frames to %s.'):fmt(p)); else warn('Could not open frames.log.'); end
    elseif (cmd == 'perf') then
        local o = ffi.new('double[4]'); lib.hdui_perf(o);
        say(('hdui per frame: %.3f ms on text (%.0f glyphs looked up), %.0f textures matched; the whole frame %.2f ms (%.0f fps).'):fmt(o[0], o[1], o[2], o[3], o[3] > 0 and 1000 / o[3] or 0));
    elseif (cmd == 'capture') then
        local p = ('%s\\captures\\%s\\capture.txt'):fmt(dir, os.date('%Y%m%d_%H%M%S'));   -- each its own, with its textures
        local n = math.max(1, math.min(300, math.floor(tonumber(value or '') or 1)));   -- several frames: an animation
        if (lib.hdui_capture(p, n) == 0) then
            say(('Recording everything the game draws in the next %s to %s (and the text it reads to text.txt beside it).'):fmt(n == 1 and 'frame' or n .. ' frames', p));
        else warn(('Could not open %s.'):fmt(p)); end
    elseif (cmd == 'helplog') then              -- the Help line's doings, to helplog.txt, until /hdui helplog off
        if (value == 'off') then lib.hdui_helplog(nil); say('Help line log stopped.');
        else
            local p = dir .. '\\helplog.txt';
            if (lib.hdui_helplog(p) == 0) then say(('Logging what the Help line does to %s (/hdui helplog off to stop).'):fmt(p)); else warn('Could not open helplog.txt.'); end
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
            say(('%s is %s. Change it with /hdui %s <value>.'):fmt(s.label, s.words(core.values[cmd]), cmd));
            return;
        end
        local said, why = core.set(lib, cmd, value);
        if (said == nil) then warn((why:gsub('^%l', string.upper)) .. '.'); return; end
        save();
        say(said);
    else
        warn(('There is no /hdui %s. Type /hdui help for the list.'):fmt(cmd));
    end
end

ashita.events.register('command', 'command_cb', function (e)
    local args = e.command:args();
    if (#args == 0 or args[1]:lower() ~= '/hdui') then return; end
    e.blocked = true;
    run(args);
end);

--[[
* remote: for working on hdui with the game open. A line written to remote.txt in this folder is run as a /hdui
* command ("capture", "menuspacing 1.5", ...); "reload" reloads hdui (to pick up a new build), "screenshot" takes a
* screenshot. Nothing else is accepted. What each command says goes to remote.log. The file is checked twice a
* second and deleted once read.
--]]
local remote_tick = 0;
local function remote()
    local f = io.open(dir .. '\\remote.txt', 'r');
    if (f == nil) then return; end
    local lines = {};
    for line in f:lines() do lines[#lines + 1] = line; end
    f:close();
    os.remove(dir .. '\\remote.txt');
    local out = io.open(dir .. '\\remote.log', 'a');
    for _, line in ipairs(lines) do
        local cmd = line:gsub('^%s*/hdui%s*', ''):gsub('%s+$', '');
        if (cmd ~= '') then
            sink = {};
            if (cmd == 'reload') then
                AshitaCore:GetChatManager():QueueCommand(-1, '/addon reload hdui');
                sink[1] = 'reloading hdui';
            elseif (cmd == 'screenshot') then
                AshitaCore:GetChatManager():QueueCommand(-1, '/screenshot');
                sink[1] = 'screenshot taken';
            else
                local args = { '/hdui' };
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

-- The game's Window Effect speed: its length in steps is one int in FFXiMain (25 with the effect on, 0 off; every
-- window's opening and closing is measured against it), found by the code that sets it from the option (config
-- 164). Kept at 25 / the speed each frame (left alone at 0); put back to 25 when hdui is off or unloaded.
local we_addr = nil;
pcall(function ()
    local p = ashita.memory.find(0, 0, 'F7D81BC024E783C019A3', 10, 0);
    if (p ~= nil and p ~= 0) then we_addr = ashita.memory.read_uint32(p); end
end);
local function window_speed(k)
    if (we_addr == nil or we_addr == 0) then return; end
    local ok, v = pcall(ashita.memory.read_int32, we_addr);
    if (not ok or v == nil or v == 0) then return; end
    local want = math.max(1, math.floor(25 / (k or 1) + 0.5));
    if (v ~= want) then pcall(ashita.memory.write_int32, we_addr, want); end
end
core.window_speed_found = function () return we_addr ~= nil and we_addr ~= 0; end
core.window_speed_reset = function () window_speed(1); end

local ui_env = { core = core, save = save, status = status, version = addon.version, nameplate = nameplate_loaded };   -- made once, not every frame
ashita.events.register('d3d_present', 'present_cb', function ()
    window_speed(core.values.active == 'on' and core.winspeed or 1);
    if (lib ~= nil) then
        ui_env.lib = lib;
        ui.render(imgui, ui_env);
    end
    if (boot_frames < 600) then
        boot_frames = boot_frames + 1;
        if (boot_frames % 60 == 0) then step(('frame %d'):fmt(boot_frames)); end
        if (boot_frames == 600 and bootlog ~= nil) then bootlog:close(); bootlog = nil; end
    end
    remote_tick = remote_tick + 1;
    if (remote_tick >= 30) then remote_tick = 0; remote(); end
end);
