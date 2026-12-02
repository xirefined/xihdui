-- Tests for addon\xh_app.lua (what xihdui does, on any loader) on a stand-in host and DLL: it needs no ffi (Windower's
-- Lua has none), starts the DLL, takes its commands, hides names, runs the remote files and the build, keeps the UI
-- scale. Run with tests\run.ps1 (LuaJIT in WSL).
package.path = '../addon/?.lua;' .. package.path
local t = require 'testlib'

-- (as on Windower: no ffi; xh_app.lua and xh_core.lua must not need it)
local real_require = require
require = function (n) if (n == 'ffi') then error('no ffi here') end return real_require(n) end

-- (the addon's paths have backslashes: the stand-in's files take them where it runs)
local sep = package.config:sub(1, 1)
local function path(p) return (p:gsub('\\', sep)) end
local real_open, real_remove = io.open, os.remove
io.open = function (p, m) return real_open(path(p), m) end
os.remove = function (p) return real_remove(path(p)) end
local root = (os.getenv('TEMP') or '/tmp') .. '\\xh_apptest'
local function mkdir(d) os.execute((sep == '\\' and 'mkdir "%s" 2>nul' or 'mkdir -p "%s"'):format(path(d))) end
local function rmtree(d) os.execute((sep == '\\' and 'rmdir /s /q "%s" 2>nul' or 'rm -rf "%s"'):format(path(d))) end
local function write(p, s) local f = io.open(p, 'w'); f:write(s or ''); f:close() end
local function read(p) local f = io.open(p, 'r'); if (f == nil) then return nil end local s = f:read('*a'); f:close(); return s end
rmtree(root); mkdir(root)

-- the DLL, stood in: every export records its call and answers 0, or as set below
local calls = {}
local answers = {
    xh_install = function () return 0 end,
    xh_tunes = function () return 'MENU_K 1 1\nNET_K 2 1.5\n' end,
    xh_canvas_stats = function (c) c[2], c[3], c[4], c[5], c[6] = 1, 1280, 720, 5120, 2880 end,
    xh_uiscale_info = function (u) u[0], u[1], u[2] = 1, 1280, 720 end,
    xh_uiscale = function () return 1 end,
    xh_stats = function (s) s[0], s[9] = 1, 42 end,
}
local lib = setmetatable({}, { __index = function (_, name)
    return function (...) calls[#calls + 1] = { name, ... }; local f = answers[name]; if (f) then return f(...) end return 0 end
end })
local function called(name) for i = #calls, 1, -1 do if (calls[i][1] == name) then return calls[i] end end end

-- the host, stood in
local said, warned, queued, spawned = {}, {}, {}, {}
local spawn_state = -1                             -- what H.spawned answers (-1 none, 0 running, 1 ended, 2 not started, 3 slow)
local entities = { [5] = { 'Me', true }, [10] = { 'Bob', true }, [11] = { 'Leech', false }, [12] = { 'Ann', true } }
local scale_written
local H = {
    version = '9.9.9', dir = root, cmd = '/xh', reload_words = 'reload it',
    update = { start = function () end, step = function () end, command = function () return false end },
    report = { note = function () end, run = function () return 'report made' end },
    say = function (m) said[#said + 1] = m end, warn = function (m) warned[#warned + 1] = m end,
    caution = function (m) warned[#warned + 1] = m end,
    reload = function () queued[#queued + 1] = 'reload' end, screenshot = function () queued[#queued + 1] = 'screenshot' end,
    load_driver = function () queued[#queued + 1] = 'driver' end,
    load_dll = function (p) if (read(p) ~= nil) then return lib end return nil, 'not there' end,
    device = function () return 'device' end,
    doubles = function (n) local b = {}; for i = 0, n - 1 do b[i] = 0 end return b end,
    str = function (s) return s or '' end,
    files = function () return {} end,
    dir_exists = function (d) return read(d .. '\\.here') ~= nil end,
    window_size = function () return 2560, 1440 end,
    reg_sz = function () return nil end,
    spawn = function (line, d) spawned[#spawned + 1] = { line, d }; return true end,
    spawned = function () return spawn_state end, spawn_release = function () end,
    pid = function () return 4242 end, exe_name = function () return 'ffxi.exe' end,
    self_index = function () return 5 end, self_name = function () return 'Me' end,
    each_entity = function (f) for i, e in pairs(entities) do f(i, e[1], e[2]) end end,
    scale = { where = 'the boot file', where_short = 'the boot file', not_found = 'no boot file',
              file = function () return root .. '\\boot.ini' end, width = function () return 1280 end,
              write = function (file, w, h) scale_written = { file, w, h } end },
    settings_window = function () said[#said + 1] = 'window' end,
}

local app = require 'xh_app'
local function frames(n) for _ = 1, n do app.present() end end
local function last(list) return list[#list] or '' end

t.case('it loads without ffi', function ()
    t.ok(type(app.init) == 'function' and type(app.load) == 'function')
end)

t.case('no DLL in the folder: says so, nothing started', function ()
    app.init(H); app.load()
    t.ok(last(warned):find('xihdui%-9%.9%.9%.dll is not in') ~= nil, last(warned))
    t.ok(last(warned):find('reload it', 1, true) ~= nil, 'the loader\'s reload words')
    t.eq(app.lib(), nil)
end)

t.case('the DLL but no HD files: says to build them', function ()
    write(root .. '\\xihdui-9.9.9.dll', 'x')
    app.init(H); app.load()
    t.ok(last(warned):find('not built yet', 1, true) ~= nil, last(warned))
    t.eq(called('xh_install'), nil, 'not installed')
end)

t.case('no graphics device found (Windower, before the game made it): says so, nothing installed', function ()
    write(root .. '\\xh_sheet.bin', 'x'); write(root .. '\\xh_glyphs.bin', 'x')
    local was = H.device; H.device = function () return nil end
    warned = {}
    app.init(H); app.load()
    H.device = was
    t.ok(last(warned):find('graphics device was not found', 1, true) ~= nil and last(warned):find('reload it', 1, true) ~= nil, last(warned))
    t.eq(called('xh_install'), nil, 'not installed')
    t.eq(app.lib(), nil)
end)

t.case('the HD files there: installed on the device, settings applied, said so', function ()
    write(root .. '\\xh_sheet.bin', 'x'); write(root .. '\\xh_glyphs.bin', 'x')
    warned = {}
    app.init(H); app.load()
    local c = called('xh_install')
    t.ok(c ~= nil and c[2] == 'device' and c[3] == root .. '\\xh_sheet.bin', 'installed')
    t.ok(called('xh_active') ~= nil, 'settings applied')
    t.ok(last(said):find('xihdui 9.9.9 is on', 1, true) ~= nil, last(said))
    write(root .. '\\xihdui.cfg', 'active=off\n')
    app.init(H); app.load()
    t.ok(last(said):find('loaded but off', 1, true) ~= nil, 'off in its settings: not said to be on (' .. last(said) .. ')')
    os.remove(root .. '\\xihdui.cfg')
    app.init(H); app.load()
    t.eq(#warned, 0, 'no warnings: ' .. table.concat(warned, ' | '))
    t.eq(called('xh_textures'), nil, 'no xh_textures.bin: not read')
end)

t.case('commands: status, a setting kept in xihdui.cfg, an unknown one', function ()
    said = {}
    app.command({ '/xh', 'status' })
    -- (first, the build running and since when: a picture of a fix is checked against the build that has it)
    t.ok(said[1]:find('^xihdui 9%.9%.9 running, loaded at %d%d:%d%d:%d%d%.$') ~= nil, said[1])
    t.ok(said[2]:find('42 names', 1, true) ~= nil, said[2])
    t.ok(table.concat(said, ' '):find('UI scale 2.00', 1, true) ~= nil, 'the UI scale said')
    app.command({ '/xh', 'off' })
    t.ok((read(root .. '\\xihdui.cfg') or ''):find('active=off', 1, true) ~= nil, 'kept')
    app.command({ '/xh', 'on' })
    app.command({ '/xh', 'nosuch' })
    t.ok(last(warned):find('There is no /xh nosuch', 1, true) ~= nil, last(warned))
    app.command({ '/xh' }); t.eq(last(said), 'window', 'a bare /xh: the loader\'s settings')
    said = {}; app.command({ '/xh', 'tune' })
    t.eq(said[1], 'MENU_K 1', 'tune lists the constants'); t.eq(said[2], 'NET_K 2 (made 1.5)')
end)

t.case('names hidden: the players but yourself, sent once they change', function ()
    app.command({ '/xh', 'namemode', 'hidepc' })
    calls = {}
    frames(30)
    local c = called('xh_hidenames')
    t.ok(c ~= nil, 'sent'); t.eq(c and c[3], 'Ann\nBob', 'players, not yourself, not the monster')
    calls = {}; frames(30)
    t.eq(called('xh_hidenames'), nil, 'the same list: not sent again')
    app.command({ '/xh', 'namemode', 'all' })
end)

t.case('the UI scale: the menus at it now, kept for the next start', function ()
    calls = {}; scale_written = nil
    app.command({ '/xh', 'uiscale', '2.5' })
    local c = called('xh_uiscale')
    t.ok(c ~= nil and c[2] == 1024 and c[3] == 576, 'live: 1024x576')
    t.same(scale_written, { root .. '\\boot.ini', 1024, 576 }, 'kept where the host keeps it')
    t.ok((read(root .. '\\uiscale.cfg') or ''):find('2560x1440', 1, true) ~= nil, 'uiscale.cfg')
    t.ok(last(said):find('UI scale 2.50 saved', 1, true) ~= nil, last(said))
end)

t.case('remote: off without its folder; with it, said who it is, ran its commands', function ()
    frames(30)
    t.eq(read(root .. '\\remote\\4242.txt'), nil, 'no folder: nothing written')
    mkdir(root .. '\\remote'); write(root .. '\\remote\\.here', '')
    write(root .. '\\remote\\4242.in', 'status\nreload\n')
    queued = {}
    frames(30)
    local who = read(root .. '\\remote\\4242.txt') or ''
    t.ok(who:find('pid 4242', 1, true) and who:find('server private', 1, true) and who:find('name Me', 1, true), who)
    t.eq(read(root .. '\\remote\\4242.in'), nil, 'read and deleted')
    local log = read(root .. '\\remote\\4242.log') or ''
    t.ok(log:find('status', 1, true) and log:find('42 names', 1, true), 'what status said, in the log')
    t.eq(queued[1], 'reload')
end)

t.case('the build: started in its own window, xihdui reloaded when it is done', function ()
    write(root .. '\\build.cmd', '')
    app.command({ '/xh', 'build' })
    t.eq(#spawned, 1, 'started'); t.eq(spawned[1] and spawned[1][2], root, 'in the addon folder')
    queued = {}
    write(root .. '\\xh_build_done.txt', 'ok\n')
    frames(30)
    t.eq(queued[1], 'reload', 'reloaded')
    t.eq(read(root .. '\\xh_build_done.txt'), nil, 'its file removed')
end)

t.case('the build: Windows slow to start it is told of once, one it would not start ends it', function ()
    app.command({ '/xh', 'build' })
    t.eq(#spawned, 2, 'started again')
    warned = {}; spawn_state = 3
    frames(90)
    t.eq(#warned, 1, 'told once'); t.ok(last(warned):find('has not opened yet', 1, true), last(warned))
    spawn_state = 2
    frames(30)
    t.eq(#warned, 2); t.ok(last(warned):find('Windows would not start the build', 1, true), last(warned))
    spawn_state = -1                                 -- (the DLL forgets one it could not start once it has said so)
    app.command({ '/xh', 'build' })
    t.eq(#spawned, 3, 'can be started again')
    spawn_state = 1; frames(30); spawn_state = -1
end)

-- (the DLL stays loaded across a reload and knows of the build; the reloaded Lua did not, and xh_spawn then refused every
-- build till the game restarted)
t.case('the build: a reload while it runs watches it again, and reloads when it is done', function ()
    app.command({ '/xh', 'build' })
    t.eq(#spawned, 4, 'started')
    spawn_state = 0
    package.loaded['xh_app'] = nil
    local app2 = require 'xh_app'                    -- (a reload: a fresh Lua)
    app2.init(H); app2.load()
    said = {}; app2.command({ '/xh', 'build' })
    t.eq(#spawned, 4, 'not started twice'); t.ok(last(said):find('already running', 1, true), last(said))
    queued = {}
    write(root .. '\\xh_build_done.txt', 'ok\n')
    for _ = 1, 30 do app2.present() end
    t.eq(queued[1], 'reload', 'reloaded when it is done')
    spawn_state = -1
    package.loaded['xh_app'] = nil
    app = require 'xh_app'; app.init(H); app.load()
end)

-- (the game's textures saved for the next build come one by one, as windows are first opened: said once)
t.case('textures saved for the next build: said once they stop coming', function ()
    local got = 0
    answers.xh_harvest = function () return 3 end
    answers.xh_harvested = function () return got end
    write(root .. '\\xh_harvest.txt', 'x\n')
    app.init(H); app.load()
    said = {}
    local function told() local n = 0; for _, m in ipairs(said) do if (m:find('saved %d of the game', 1) or m:find('textures it can only get', 1, true)) then n = n + 1 end end return n end
    got = 1; frames(60); got = 2; frames(60)
    t.eq(told(), 0, 'not while they come')
    frames(30 * 12)
    t.eq(told(), 1, 'once, when they stopped')
    got = 3; frames(30)
    t.eq(told(), 2, 'and when the last is in')
    answers.xh_harvest, answers.xh_harvested = nil, nil
    os.remove(root .. '\\xh_harvest.txt')
    app.init(H); app.load()
end)

-- (CreateProcessA from Ashita's addon thread froze the game for good, 2026-11-30: Ashita's hook of it waits on the game's
-- window while the game's thread waits for the addon thread's lock; the DLL starts the build from a thread of its own)
t.case("Ashita's host starts the build through the DLL, never itself", function ()
    local f = io.open('../addon/xh_host_ashita.lua', 'r') or io.open('addon/xh_host_ashita.lua', 'r')
    local src = f:read('*a'); f:close()
    t.ok(not src:find('ffi.C.CreateProcess', 1, true) and not src:find('int CreateProcessA', 1, true), 'xh_host_ashita.lua makes no CreateProcessA call of its own')
    t.ok(src:find('dll.xh_spawn(line, d)', 1, true), "the DLL's xh_spawn")
end)

t.case('help says what this loader has: the settings window, the update check, the clipboard', function ()
    local function help_text() said = {}; app.command({ '/xh', 'help' }); return table.concat(said, '\n') end
    local s = help_text()
    t.ok(s:find('open the settings window', 1, true) and s:find('update [on', 1, true) and s:find('copied to the clipboard', 1, true), 'Ashita: all three')
    local win, upd, rep = H.settings_window, H.update.none, H.report.file_only
    H.settings_window, H.update.none, H.report.file_only = nil, true, true      -- (as Windower's host says)
    s = help_text()
    H.settings_window, H.update.none, H.report.file_only = win, upd, rep
    t.ok(s:find('to list the settings', 1, true) and not s:find('settings window', 1, true), 'no settings window promised')
    t.ok(not s:find('update [on', 1, true), 'no update command')
    t.ok(not s:find('clipboard', 1, true) and s:find('saved to report.txt', 1, true), 'the report: a file only')
end)

t.case('unloaded: the DLL uninstalled, the remote file gone', function ()
    calls = {}
    app.unload()
    t.ok(called('xh_uninstall') ~= nil)
    t.eq(read(root .. '\\remote\\4242.txt'), nil, 'no longer there to take commands')
end)

t.case('unloaded on Ashita: handed to the DLL for its next frame, not unhooked from this thread', function ()
    app.load()
    t.ok(app.lib() ~= nil, 'loaded again')
    calls = {}
    H.unload_later = true
    app.unload()
    H.unload_later = nil
    t.ok(called('xh_uninstall_later') ~= nil, 'asked to unload later')
    t.eq(called('xh_uninstall'), nil, 'not unhooked here')
    t.eq(app.lib(), nil, 'let go of')
end)

rmtree(root)
t.done()
