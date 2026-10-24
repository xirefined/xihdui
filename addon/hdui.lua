--[[
* hdui - HD text for FFXI (nameplates, damage numbers, and menus drawn at 4x), without changing any game file.
* Loads hdui-<version>.dll (versioned: a running game keeps an old one loaded), hdui_sheet.bin and hdui_glyphs.bin
* from this folder (built by the repo's fonts\build_all.ps1). Settings are remembered in hdui.cfg.
*
*   /hdui                status
*   /hdui on | off       HD sheet (and everything else) on / off
*   /hdui spacing <n>    the font's spacing, plus <n> texels between letters (default 1.5; 0 = the font's own)
*   /hdui spacing sqex   Square Enix's spacing (each letter where the game puts it), still in HD and unclipped
*   /hdui layout on | off   relayout of names on / off (off: the HD sheet with the game's own quads)
*   /hdui size <x>       names x times the game's size, growing upward from their baseline (default 1)
*   /hdui dmgspacing <n> | sqex   damage numbers: the font's spacing + <n> texels (default 2), or Square Enix's
*   /hdui dmgsize <x>    damage numbers x times the game's size (default 1)
*   /hdui canvas on | off   menus, chat and the party list drawn at 4x (default on)
*   /hdui menuspacing <n> | sqex   text on the 4x menus: Square Enix's spacing (default) or the font's + <n>
*   /hdui top <yalms> | off | all
*                           names inside a wall up to <yalms> deep still show (default 2); off: the game's own
*                           depth test; all: names over everything
*   /hdui log            records two frames of draws to frames.log (for development)
*   /hdui help           this list
--]]

addon.name      = 'hdui';
addon.author    = 'petreman';
addon.version   = '0.2.0';
addon.desc      = 'HD text for FFXI: nameplates, damage numbers and menus drawn again at full resolution.';
addon.link      = '';

require 'common';
local chat = require 'chat';
local ffi  = require 'ffi';

ffi.cdef[[
    int hdui_install(void* dev, const char* atlas, const char* glyphs);
    int hdui_uninstall(void);
    void hdui_config(int swap, int top, int mips, float nudge);
    void hdui_layout(int on, int sqex, float tracking);
    void hdui_size(float size);
    void hdui_style(int set, int sqex, float tracking, float size);
    void hdui_canvas(int on);
    void hdui_canvas_stats(double* out);
    int hdui_canvas_log(const char* path, int frames);
    int hdui_log(const char* path, int frames);
    void hdui_stats(double* out);
]]

local lib = nil;
local dir = addon.path:gsub('[\\/]+$', '');
local cfgpath = dir .. '\\hdui.cfg';
local cfg = { top = '2', spacing = '1.5', layout = 'on', size = '1', dmgspacing = '2', dmgsize = '1', canvas = 'on', menuspacing = 'sqex' };

local function say(msg) print(chat.header(addon.name):append(chat.message(msg))); end

local function load_cfg()
    local f = io.open(cfgpath, 'r');
    if (f == nil) then return; end
    for line in f:lines() do
        local k, v = line:match('^(%w+)=(%S+)');
        if (k ~= nil and cfg[k] ~= nil) then cfg[k] = v; end
    end
    f:close();
end
local function save_cfg()
    local f = io.open(cfgpath, 'w');
    if (f == nil) then return; end
    for _, k in ipairs({ 'top', 'spacing', 'layout', 'size', 'dmgspacing', 'dmgsize', 'canvas', 'menuspacing' }) do f:write(k .. '=' .. cfg[k] .. '\n'); end
    f:close();
end

local function apply_top(v)
    if (v == 'off') then lib.hdui_config(-1, 0, -1, -1); return 'names use the game\'s own depth test';
    elseif (v == 'all') then lib.hdui_config(-1, 2, -1, -1); return 'names drawn over everything';
    end
    local n = tonumber(v);
    if (n == nil or n < 0) then return nil; end
    lib.hdui_config(-1, 1, -1, n);
    return ('names inside a wall up to %g yalms deep still show'):fmt(n);
end
local function apply_spacing(v)
    if (v == 'sqex') then lib.hdui_layout(-1, 1, -1000); return 'Square Enix\'s spacing'; end
    local n = tonumber(v);
    if (n == nil or n < -10 or n > 20) then return nil; end
    lib.hdui_layout(-1, 0, n);
    return ('the font\'s spacing + %g texels'):fmt(n);
end
local function apply_size(v)
    local n = tonumber(v);
    if (n == nil or n < 0.25 or n > 4) then return nil; end
    lib.hdui_size(n);
    return ('names %g x the game\'s size'):fmt(n);
end
local function apply_dmgspacing(v)
    if (v == 'sqex') then lib.hdui_style(1, 1, -1000, -1); return 'damage numbers: Square Enix\'s spacing'; end
    local n = tonumber(v);
    if (n == nil or n < -10 or n > 20) then return nil; end
    lib.hdui_style(1, 0, n, -1);
    return ('damage numbers: the font\'s spacing + %g texels'):fmt(n);
end
local function apply_dmgsize(v)
    local n = tonumber(v);
    if (n == nil or n < 0.25 or n > 4) then return nil; end
    lib.hdui_style(1, -1, -1000, n);
    return ('damage numbers %g x the game\'s size'):fmt(n);
end
local function apply_canvas(v)
    if (v ~= 'on' and v ~= 'off') then return nil; end
    lib.hdui_canvas(v == 'on' and 1 or 0);
    return 'menus at 4x ' .. v;
end
local function apply_menuspacing(v)
    if (v == 'sqex') then lib.hdui_style(2, 1, -1000, -1); return 'menu text: Square Enix\'s spacing'; end
    local n = tonumber(v);
    if (n == nil or n < -10 or n > 20) then return nil; end
    lib.hdui_style(2, 0, n, -1);
    return ('menu text: the font\'s spacing + %g texels'):fmt(n);
end
local function apply_layout(v)
    if (v ~= 'on' and v ~= 'off') then return nil; end
    lib.hdui_layout(v == 'on' and 1 or 0, -1, -1000);
    return 'relayout ' .. v;
end

local errors = {
    [-1] = 'already installed', [-2] = 'hdui_sheet.bin not found', [-3] = 'hdui_sheet.bin is not a sheet file',
    [-4] = 'could not create the HD texture', [-5] = 'could not fill the HD texture', [-6] = 'hdui_sheet.bin is cut short',
    [-12] = 'hdui_glyphs.bin not found', [-13] = 'hdui_glyphs.bin is not a glyph file (or an older one)',
    [-14] = 'could not create the glyph atlas', [-15] = 'could not fill the glyph atlas', [-16] = 'hdui_glyphs.bin is cut short',
};

-- The DLL file carries the version (a running game keeps an older one loaded and pinned until it exits); older ones
-- are deleted here once nothing holds them (a still-loaded one simply fails to delete, and goes next launch).
local dllname = ('hdui-%s.dll'):fmt(addon.version);
local previous_versions = { '0.1.0' };   -- add each released version here when bumping addon.version
local function remove_old_dlls()
    for _, v in ipairs(previous_versions) do os.remove(('%s\\hdui-%s.dll'):fmt(dir, v)); end
end

ashita.events.register('load', 'load_cb', function ()
    remove_old_dlls();
    local ok, l = pcall(ffi.load, dir .. '\\' .. dllname);
    if (not ok) then say('could not load ' .. dllname .. ': ' .. tostring(l)); return; end
    lib = l;
    local r = lib.hdui_install(ffi.cast('void*', AshitaCore:GetDirect3DDevice()), dir .. '\\hdui_sheet.bin', dir .. '\\hdui_glyphs.bin');
    if (r ~= 0) then say('not started: ' .. (errors[r] or tostring(r))); lib = nil; return; end
    load_cfg();
    lib.hdui_config(1, -1, 1, -1);
    local t = apply_top(cfg.top) or apply_top('2');
    local s = apply_spacing(cfg.spacing) or apply_spacing('1.5');
    apply_layout(cfg.layout);
    apply_size(cfg.size);
    apply_dmgspacing(cfg.dmgspacing);
    apply_dmgsize(cfg.dmgsize);
    apply_canvas(cfg.canvas);
    apply_menuspacing(cfg.menuspacing);
    say(('HD nameplates on; %s; %s%s. /hdui for status.'):fmt(s, t, cfg.layout == 'off' and '; relayout off' or ''));
end);

ashita.events.register('unload', 'unload_cb', function ()
    if (lib ~= nil) then lib.hdui_uninstall(); end
end);

ashita.events.register('command', 'command_cb', function (e)
    local args = e.command:args();
    if (#args == 0 or args[1]:lower() ~= '/hdui') then return; end
    e.blocked = true;
    if (lib == nil) then say('hdui is not running.'); return; end
    local a2, a3 = (args[2] or ''):lower(), (args[3] or ''):lower();
    if (a2 == 'on' or a2 == 'off') then
        lib.hdui_config(a2 == 'on' and 1 or 0, -1, -1, -1);
        say('HD nameplates ' .. a2 .. '.');
    elseif (a2 == 'top' or a2 == 'spacing' or a2 == 'layout' or a2 == 'size' or a2 == 'dmgspacing' or a2 == 'dmgsize'
            or a2 == 'canvas' or a2 == 'menuspacing') then
        local fn = ({ top = apply_top, spacing = apply_spacing, layout = apply_layout, size = apply_size,
                      dmgspacing = apply_dmgspacing, dmgsize = apply_dmgsize, canvas = apply_canvas, menuspacing = apply_menuspacing })[a2];
        local t = fn(a3);
        if (t == nil) then
            say(({ top = 'use /hdui top <yalms> | off | all', spacing = 'use /hdui spacing <texels> | sqex',
                   layout = 'use /hdui layout on | off', size = 'use /hdui size <0.25 - 4>',
                   dmgspacing = 'use /hdui dmgspacing <texels> | sqex', dmgsize = 'use /hdui dmgsize <0.25 - 4>',
                   canvas = 'use /hdui canvas on | off', menuspacing = 'use /hdui menuspacing <texels> | sqex' })[a2]);
            return;
        end
        cfg[a2] = a3;
        save_cfg();
        say(t .. ' (remembered).');
    elseif (a2 == 'help') then
        say('commands: /hdui [on|off|help|log|canvaslog] | spacing <n>|sqex | size <x> | dmgspacing <n>|sqex | dmgsize <x> | canvas on|off | menuspacing <n>|sqex | top <yalms>|off|all | layout on|off');
    elseif (a2 == 'canvaslog') then
        local p = dir .. '\\canvas.log';
        say(lib.hdui_canvas_log(p, 2) == 0 and ('recording two frames of the menu canvas to ' .. p) or 'could not open the log file.');
    elseif (a2 == 'log') then
        local p = dir .. '\\frames.log';
        say(lib.hdui_log(p, 2) == 0 and ('recording two frames to ' .. p) or 'could not open the log file.');
    else
        local s = ffi.new('double[11]');
        lib.hdui_stats(s);
        say(('font sheet %s; names laid out %d (%d glyphs); HD draws %d (nudged %d); textures checked %d (rejected %d); target full-size %s; frames %d')
            :fmt(s[0] == 1 and 'found' or 'not seen yet', s[9], s[10], s[2], s[8], s[3], s[4], s[5] == 1 and 'yes' or 'no', s[7]));
        local c = ffi.new('double[24]');
        lib.hdui_canvas_stats(c);
        say(('menus at 4x: %s; canvas %s %dx%d, drawn at %dx%d; %d draws scaled, %d failures')
            :fmt(cfg.canvas, c[2] == 1 and 'found' or 'not seen yet', c[3], c[4], c[5], c[6], c[11], c[22]));
        say(('names: spacing %s, size %s; damage numbers: spacing %s, size %s; menu text: spacing %s; depth: %s; relayout %s')
            :fmt(cfg.spacing, cfg.size, cfg.dmgspacing, cfg.dmgsize, cfg.menuspacing, cfg.top, cfg.layout));
    end
end);
