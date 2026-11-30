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
* xh_app.lua (what xihdui does, on any loader), xh_host_ashita.lua (Ashita's side of it), xh_core.lua (settings),
* xh_ui.lua (window), build.cmd and builder\ (the build). Made on this PC by build.cmd
* (never shipped: they come from the game's files and your fonts): xh_sheet.bin and xh_glyphs.bin (needed),
* xh_textures.bin, xh_bigfont.bin, xh_help.bin, xh_harvest.txt, xh_build.txt; ref\ (the game's textures
* xihdui saves from its memory for the next build) and build\ (the build's work).
--]]

addon.name      = 'xihdui';
addon.author    = 'petreman';
addon.version   = '0.18.1.18';
addon.desc      = 'HD text for FFXI: nameplates, damage numbers and menus drawn again at full resolution.';
addon.link      = 'https://github.com/xirefined/xihdui';

require 'common';
local imgui = require 'imgui';
local ui    = require 'xh_ui';
local host  = require 'xh_host_ashita';
local app   = require 'xh_app';

local H = host.make(addon, ui, imgui);
app.init(H);

-- which the player uses, for the prompts' "automatic": a key pressed, not released (lParam's top bit clear), or a
-- controller's button pressed, its digital buttons only (the events also report the sticks and triggers, whose drift
-- would keep it the controller's)
ashita.events.register('key', 'prompt_key_cb', function (e)
    local lp = e.lparam;   -- (its top bit set, as an unsigned or a negative number: a key released)
    if (lp == nil or (lp >= 0 and lp < 0x80000000)) then app.input_used(false); end
end);
-- (the game reads the keyboard through DirectInput: its keys may never come as window messages)
ashita.events.register('key_data', 'prompt_keydata_cb', function (e)
    if (e.down) then app.input_used(false); end
end);
ashita.events.register('xinput_button', 'prompt_xinput_cb', function (e)
    if (e.button ~= nil and e.button >= 0 and e.button < 16 and (e.state or 0) ~= 0) then app.input_used(true); end
end);
ashita.events.register('dinput_button', 'prompt_dinput_cb', function (e)
    if (e.button ~= nil and e.button >= 0 and e.button < 32 and (e.state or 0) ~= 0) then app.input_used(true); end
end);

ashita.events.register('load', 'load_cb', function () app.load(); end);
ashita.events.register('unload', 'unload_cb', function () app.unload(); end);

ashita.events.register('command', 'command_cb', function (e)
    local args = e.command:args();
    if (#args == 0) then return; end
    local c = args[1]:lower();
    if (c ~= '/xihdui' and c ~= '/xh') then return; end
    e.blocked = true;
    app.command(args);
end);

-- the settings window's (xh_ui.lua) view of xihdui, made once, not every frame
local ui_env = { core = app.core, save = app.save, status = app.status, uiscale = app.uiscale, uiscale_state = app.uiscale_state,
                 uiscale_live = app.uiscale_live, uiscale_save = app.uiscale_save, imgui_state = H.imgui_state, imgui_set = H.imgui_set,
                 imgui_system = H.imgui_system, version = addon.version };
ui_env.preview = function (text, w, h)   -- (the damage number preview, redrawn by the DLL only when something changed)
    local lib = app.lib();
    if (lib == nil) then return nil; end
    local p = lib.xh_preview(text, w, h);
    if (p == nil) then return nil; end
    return tonumber(require('ffi').cast('uint32_t', p));
end
ashita.events.register('d3d_present', 'present_cb', function ()
    local lib = app.lib();
    if (lib ~= nil) then
        ui_env.lib = lib;
        ui.render(imgui, ui_env);
    end
    app.present();
end);
