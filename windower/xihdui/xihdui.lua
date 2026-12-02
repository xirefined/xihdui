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
_addon.version  = '0.18.1';
_addon.commands = { 'xihdui', 'xh' };

local host = require 'xh_host_windower';
local app  = require 'xh_app';

local H = host.make({ version = _addon.version });
app.init(H);

-- Windower runs this Lua on a thread of its own. Every DLL call that may touch the game's graphics or code is made on
-- the thread that draws, at the game's next frame, this one waiting (dll/render_call.h); it is never made here. So
-- xihdui starts at the first frame after its load event (the game drawing, its device made: Windower may hold the game
-- while it loads an addon), and unloads by asking the DLL to unhook at its next frame, no one waiting. A call the game
-- draws no frame for in 5 seconds is not made, and the module raises "no frame": said here (a command: type it again;
-- the start: reload), and a frame's own work tries again at the next.
local starting = false;
local function no_frame(err) return type(err) == 'string' and (err:find('no frame', 1, true) or err:find('no device', 1, true)) ~= nil; end
-- f(...) made; false if a call was not made for want of a frame (another error is raised as it was)
local function guarded(f, ...)
    local ok, err = pcall(f, ...);
    if (ok) then return true; end
    if (not no_frame(err)) then error(err, 0); end
    return false;
end
windower.register_event('load', function () starting = true; end);
windower.register_event('unload', function () starting = false; guarded(app.unload); end);
windower.register_event('prerender', function ()
    if (starting) then
        starting = false;
        if (not guarded(app.load)) then
            H.warn('xihdui could not finish starting: the game drew no frame for 5 seconds. Type //lua reload xihdui.');
        end
    end
    guarded(app.present);
end);
-- (the prompts' "automatic": a key pressed is the keyboard's; Windower reports no controller buttons, so there it stays
-- the keyboard's unless the prompts are set to the controller)
windower.register_event('keyboard', function (dik, down) if (down) then app.input_used(false); end return false; end);

windower.register_event('addon command', function (...)
    local args = { '//xh' };
    for _, a in ipairs({ ... }) do args[#args + 1] = a; end
    if (not guarded(app.command, args)) then
        H.warn('The game drew no frame for 5 seconds, so that was not done (or only in part). Type it again.');
    end
end);
