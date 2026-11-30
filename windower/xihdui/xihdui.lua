--[[
* xihdui for Windower 4 - HD text for FINAL FANTASY XI: nameplates, damage numbers and menus drawn again at full
* resolution, without changing any game file. The same addon as Ashita's (xh_app.lua), Windower's events and API to it
* (xh_host_windower.lua). Every setting is a command:
*   //xh                     the settings, as they are
*   //xh status              what is in HD right now
*   //xh <setting> <value>   changes one setting (//xh help lists them); remembered in xihdui.cfg
*   //xh uiscale [n]         the UI scale while the game runs (the one it starts with is Windower's own setting)
*   //xh sqex | reset        Square Enix's look in HD | xihdui's defaults
*   //xh on | off            HD text on or off
*   //xh build               builds the HD files again (build.cmd), then reloads
--]]

_addon.name     = 'xihdui';
_addon.author   = 'petreman';
_addon.version  = '0.18.1.14';
_addon.commands = { 'xihdui', 'xh' };

local host = require 'xh_host_windower';
local app  = require 'xh_app';

local H = host.make({ version = _addon.version });
app.init(H);

windower.register_event('load', function () app.load(); end);
windower.register_event('unload', function () app.unload(); end);
windower.register_event('prerender', function () app.present(); end);
-- (the prompts' "automatic": a key pressed is the keyboard's; Windower reports no controller buttons, so there it stays
-- the keyboard's unless the prompts are set to the controller)
windower.register_event('keyboard', function (dik, down) if (down) then app.input_used(false); end return false; end);

windower.register_event('addon command', function (...)
    local args = { '//xh' };
    for _, a in ipairs({ ... }) do args[#args + 1] = a; end
    app.command(args);
end);
