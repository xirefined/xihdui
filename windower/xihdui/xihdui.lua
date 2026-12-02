--[[
* xihdui for Windower 4 - HD text for FINAL FANTASY XI: nameplates, damage numbers and menus drawn again at full
* resolution, without changing any game file. The same addon as Ashita's (xh_app.lua), Windower's events and API to it
* (xh_host_windower.lua). Every setting is a command:
*   //xh                     the settings, as they are
*   //xh status              what is in HD right now
*   //xh status all          that, then the counters and every setting, as //xh report has them
*   //xh <setting> <value>   changes one setting (docs/commands.md lists them); remembered in xihdui.cfg
*   //xh uiscale [n]         the UI scale while the game runs (the one it starts with is Windower's own setting)
*   //xh sqex | reset        Square Enix's look in HD | xihdui's defaults
*   //xh on | off            HD text on or off
*   //xh build               builds the HD files again (build.cmd), then reloads
--]]

_addon.name     = 'xihdui';
_addon.author   = 'xirefined';
_addon.version  = '0.18.1';
_addon.commands = { 'xihdui', 'xh' };

local host = require 'xh_host_windower';
local app  = require 'xh_app';

local H = host.make({ version = _addon.version });
app.init(H);

-- Windower runs this Lua on a thread of its own. Every DLL call that may touch the game's graphics or code is posted to
-- the thread that draws and made at the game's next frame (dll/render_call.h); never here, and this thread never waits
-- for it: Windower's render thread may itself be waiting for this one to take an event (a key), and a wait held both
-- until it ran out (5 s frames at zone changes, 2026-12-01). So xihdui's work runs as tasks, one at a time, in the order
-- they came: the start (at the first frame after the load event: Windower may hold the game while it loads an addon),
-- each command, each frame's own. A task is a coroutine: a call whose result it needs suspends it (the module yields),
-- and it goes on at a later prerender once the call is made (H.collect). Nothing waits for a frame that does not come:
-- the task just goes on when one does. The unload asks the DLL to unhook at its next frame, no one waiting.
local function pack(...) return { n = select('#', ...), ... }; end
local tasks, cur, framed = {}, nil, false;   -- (waiting, running or suspended, a frame's own queued)
local function add(f, ...) tasks[#tasks + 1] = { f = f, args = pack(...) }; end
local function frame_task() framed = false; app.present(); end
local function run_tasks()
    for _ = 1, 16 do                         -- (a few a frame: each goes on until it waits on a call, or is done)
        local r;
        if (cur == nil) then
            local t = table.remove(tasks, 1);
            if (t == nil) then return; end
            cur = coroutine.create(t.f);
            r = pack(coroutine.resume(cur, unpack(t.args, 1, t.args.n)));
        else
            local got = pack(H.collect());
            if (not got[1]) then return; end -- (the call it waits on not made yet: the next frame)
            r = pack(coroutine.resume(cur, unpack(got, 2, got.n)));
        end
        if (not r[1]) then cur = nil; error(r[2], 0); end
        if (coroutine.status(cur) == 'dead') then cur = nil; else return; end   -- (suspended: it waits on a call)
    end
end
windower.register_event('load', function () add(app.load); end);
windower.register_event('unload', function () tasks = {}; cur = nil; pcall(app.unload); end);
windower.register_event('prerender', function ()
    if (not framed) then framed = true; add(frame_task); end
    run_tasks();
end);
-- (the prompts' "automatic": a key pressed is the keyboard's; Windower reports no controller buttons, so there it stays
-- the keyboard's unless the prompts are set to the controller)
windower.register_event('keyboard', function (dik, down) if (down) then app.input_used(false); end return false; end);

windower.register_event('addon command', function (...)
    local args = { '//xh' };
    for _, a in ipairs({ ... }) do args[#args + 1] = a; end
    add(app.command, args);                  -- (made at the next frame, in its turn)
end);
