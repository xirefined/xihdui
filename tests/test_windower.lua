-- xihdui's Windower entry (windower/xihdui/xihdui.lua) on stand-ins for Windower's API and for the DLL's Lua module: it
-- loads with no ffi, binds every export from its declaration, installs on the game's device, takes its commands, hides
-- names from Windower's mob array, and says who it is in the remote files with the DLL's process id. The game itself is
-- not here (in game: by hand). Run with tests\run.ps1 (LuaJIT in WSL).
package.path = '../windower/xihdui/?.lua;../addon/?.lua;' .. package.path
local t = require 'testlib'
local real_require = require
require = function (n) if (n == 'ffi') then error('no ffi on Windower') end return real_require(n) end

local sep = package.config:sub(1, 1)
local function path(p) return (p:gsub('\\', sep)) end
local real_open, real_remove = io.open, os.remove
io.open = function (p, m) return real_open(path(p), m) end
os.remove = function (p) return real_remove(path(p)) end
local root = (os.getenv('TEMP') or '/tmp') .. '\\xh_wtest'
local function mkdir(d) os.execute((sep == '\\' and 'mkdir "%s" 2>nul' or 'mkdir -p "%s"'):format(path(d))) end
local function rmtree(d) os.execute((sep == '\\' and 'rmdir /s /q "%s" 2>nul' or 'rm -rf "%s"'):format(path(d))) end
local function write(p, s) local f = io.open(p, 'w'); f:write(s or ''); f:close() end
local function read(p) local f = io.open(p, 'r'); if (f == nil) then return nil end local s = f:read('*a'); f:close(); return s end
rmtree(root); mkdir(root); mkdir(root .. '\\remote'); write(root .. '\\remote\\.here', '')
write(root .. '\\xh_sheet.bin', 'x'); write(root .. '\\xh_glyphs.bin', 'x')

-- Windower's API, stood in
local events, chat, sent = {}, {}, {}
local mobs = { [1] = { index = 1, name = 'Tester', spawn_type = 13 }, [700] = { index = 700, name = 'Pal', spawn_type = 1 },
               [777] = { index = 777, name = 'Leech', spawn_type = 16 } }
-- (Windower's own settings: three profiles, the game started with the second; the first is what others inherit)
local SETTINGS = '<?xml version="1.0" encoding="utf-8"?>\r\n<settings>\r\n  <profile name="">\r\n    <uiscale>1.3</uiscale>\r\n  </profile>\r\n'
    .. '  <profile name="LSB test server">\r\n    <executable>x</executable>\r\n    <uiscale>2</uiscale>\r\n  </profile>\r\n'
    .. '  <profile name="Other">\r\n    <uiscale>3.8</uiscale>\r\n  </profile>\r\n</settings>\r\n'
write(root .. '\\settings.xml', SETTINGS)
windower = {
    addon_path = root .. '\\',
    windower_path = root .. '/',
    get_windower_settings = function () return { profile_name = 'LSB test server', x_res = 2560, y_res = 1440, ui_x_res = 1280, ui_y_res = 720 } end,
    register_event = function (name, f) events[name] = f end,
    add_to_chat = function (_, m) chat[#chat + 1] = m end,
    send_command = function (c) sent[#sent + 1] = c end,
    get_dir = function () return {} end,
    dir_exists = function (d) return read(d .. '\\.here') ~= nil end,
    ffxi = {
        get_player = function () return { index = 1, name = 'Tester' } end,
        get_mob_array = function () return mobs end,
    },
}

-- the DLL's module, stood in: bind gives a function for any export (0 unless answered below), buffers from 0
local calls, bound, direct = {}, {}, {}
-- (an export whose calls wait for a frame, as the module's do: the calling coroutine suspended until held is false; the
-- module's collect() answers once it is made)
local stalled, held, waited = nil, false, nil
local answers = {
    xh_install = function (dev) return dev == 'device' and 0 or -9 end,
    xh_pid = function () return 31337 end,
    xh_exe_name = function (b) local s = 'pol.exe'; for i = 1, #s do b[i - 1] = s:byte(i) end return #s end,
    xh_tunes = function () return 'MENU_K 1 1\n' end,
    xh_window_size = function (b) b[0], b[1] = 2560, 1440; return 1 end,
    xh_canvas_stats = function (c) c[2], c[3], c[4] = 1, 1280, 720 end,
    xh_uiscale_info = function (u) u[0], u[1], u[2] = 1, 1280, 720 end,
    xh_uiscale = function () return 1 end,
}
local function buf(kind, n) local b = { kind = kind }; for i = 0, n - 1 do b[i] = 0 end return b end
local module = {
    bind = function (name, sig, here)
        assert(type(sig) == 'string' and sig:match('^[vifus][ifsbp]*$'), name .. ': ' .. tostring(sig))
        bound[name] = sig; direct[name] = here
        return function (...)
            if (name == stalled) then waited = name; coroutine.yield(); end
            calls[#calls + 1] = { name, ... }; local f = answers[name]; if (f) then return f(...) end if (sig:sub(1, 1) ~= 'v') then return 0 end end
    end,
    buf = buf,
    str = function (b) local s = {}; for i = 0, 1023 do if (b[i] == nil or b[i] == 0) then break end s[#s + 1] = string.char(b[i]) end return table.concat(s) end,
    device = function () return 'device' end,
    collect = function () if (waited == nil or held) then return false end waited = nil; return true, 1 end,
}
local loaded_from
package.loadlib = function (p, f)
    if (f == 'luaopen_xihdui' and p:match('xihdui%-[%d.]+%-windower%.dll$')) then loaded_from = p; return function () return module end end
    return nil, 'not found'
end
local function called(name) for i = #calls, 1, -1 do if (calls[i][1] == name) then return calls[i] end end end

_addon = {}
dofile('../windower/xihdui/xihdui.lua')
local function frames(n) for _ = 1, n do events.prerender() end end
-- (a command: taken at the event, made at the next frame, in its turn)
local function cmd(...) chat = {}; events['addon command'](...); events.prerender(); return chat[#chat] or '' end

t.case('Windower\'s events registered', function ()
    for _, e in ipairs({ 'load', 'unload', 'prerender', 'keyboard', 'addon command' }) do t.ok(events[e] ~= nil, e) end
    t.same(_addon.commands, { 'xihdui', 'xh' })
end)

t.case('loaded: the DLL as Windower\'s module, installed on the game\'s device at the first frame', function ()
    write(root .. '\\xihdui-' .. _addon.version .. '-windower.dll', 'x')
    events.load()
    t.eq(called('xh_install'), nil, 'nothing made in the load event (Windower may hold the game then)')
    frames(1)
    t.ok(loaded_from ~= nil and loaded_from:find('xihdui-' .. _addon.version .. '-windower.dll', 1, true) ~= nil, tostring(loaded_from))
    t.ok(called('xh_install') ~= nil, 'installed')
    -- (MESSAGES.md: one line at load, "[xihdui] " first as every addon of the suite)
    t.same(chat, { '[xihdui] ' .. _addon.version .. ' on. //xh for settings.' }, 'one line: ' .. table.concat(chat, ' | '))
    t.eq(bound.xh_reg_sz, 'issbi', 'a buffer out (the pad\'s binding read)')
    t.eq(direct.xh_install, false, 'the install made on the render thread')
    t.eq(direct.xh_old_copies, true, 'a counter read at once')
    calls = {}; frames(1)
    t.eq(called('xh_install'), nil, 'started once')
end)

t.case('a call waiting for its frame: nothing here waits; the command goes on once it is made, the next after it', function ()
    stalled, held = 'xh_wordspace', true
    local said = cmd('wordspace', 'off')
    t.eq(said, '', 'not done yet, nothing said: the command waits on its call, Windower\'s thread does not')
    events['addon command']('wordspace', 'on')
    frames(5)
    t.eq(called('xh_wordspace'), nil, 'its frame not come: nothing made, the next command waits its turn')
    held = false; chat = {}; frames(1)
    stalled = nil; frames(1)
    local c = called('xh_wordspace')
    t.ok(c ~= nil and c[2] == 1, 'both made, in their order (the last: on)')
    t.ok(table.concat(chat, ' '):find('pacing', 1, true) ~= nil or #chat > 0, 'and said: ' .. table.concat(chat, ' | '))
end)

t.case('commands: //xh gives the status (no window), a setting kept, status, tune', function ()
    chat = {}; events['addon command'](); events.prerender()
    t.ok((chat[1] or ''):find(', loaded at ', 1, true) ~= nil, 'a bare //xh: the status: ' .. table.concat(chat, ' | '))
    cmd('wordspace', 'off')
    t.ok((read(root .. '\\xihdui.cfg') or ''):find('wordspace=off', 1, true) ~= nil, 'kept in xihdui.cfg')
    chat = {}; events['addon command']('status'); events.prerender()
    t.ok((chat[1] or ''):find('^%[xihdui%] ' .. _addon.version:gsub('%.', '%%.') .. ', loaded at %d%d:%d%d%.$') ~= nil, 'the build first: ' .. tostring(chat[1]))
    t.ok(table.concat(chat, ' '):find('UI scale: 2.', 1, true) ~= nil, 'the scale from the DLL\'s window size')
    t.ok(#chat <= 6, 'status: at most 6 lines: ' .. table.concat(chat, ' | '))
    chat = {}; events['addon command']('status', 'all'); events.prerender()
    t.ok(#chat > 6 and table.concat(chat, '\n'):find('[xihdui] xihdui enabled: on', 1, true) ~= nil, 'status all: the settings too: ' .. table.concat(chat, ' | '))
    t.eq(cmd('tune'):find('//xh tune NAME value', 1, true) ~= nil, true)
    t.eq(bound.xh_tunes, 's', 'a C string result')
    cmd('wordspace', 'on')
end)

t.case('the UI scale for the next start: this profile\'s <uiscale> in Windower\'s settings.xml, the others left alone', function ()
    local said = cmd('uiscale', '2.5')
    local x = read(root .. '\\settings.xml') or ''
    t.ok(x:find('<profile name="LSB test server">\r\n    <executable>x</executable>\r\n    <uiscale>2.5</uiscale>', 1, true) ~= nil, 'written in its profile: ' .. x)
    t.ok(x:find('<uiscale>1.3</uiscale>', 1, true) ~= nil and x:find('<uiscale>3.8</uiscale>', 1, true) ~= nil, 'the other profiles as they were')
    t.eq(read(root .. '\\settings.xml.xihdui-bak'), SETTINGS, 'a copy of it as it was, first')
    t.ok(said:find('saved', 1, true) ~= nil and said:find('settings.xml', 1, true) ~= nil, said)
    chat = {}; events['addon command']('uiscale'); events.prerender()
    t.ok(table.concat(chat, ' '):find('Saved for the next start: 2.50', 1, true) ~= nil, 'read back for the next start (the stand-in runs at 2)')
end)

t.case('names hidden: the players from Windower\'s mob array, not yourself', function ()
    cmd('namemode', 'hidepc')
    calls = {}
    frames(30)
    local c = called('xh_hidenames')
    t.eq(c and c[3], 'Pal')
    cmd('namemode', 'all')
end)

t.case('remote: the DLL\'s process id and program', function ()
    frames(30)
    local who = read(root .. '\\remote\\31337.txt') or ''
    t.ok(who:find('pid 31337', 1, true) and who:find('server retail', 1, true) and who:find('exe pol.exe', 1, true), who)
    write(root .. '\\remote\\31337.in', 'screenshot\nreload\n')
    sent = {}
    frames(30)
    local log = read(root .. '\\remote\\31337.log') or ''
    t.ok(log:find('no screenshot', 1, true) ~= nil, 'no screenshot taken on Windower: ' .. log)
    t.eq(sent[1], 'lua reload xihdui')
end)

t.case('//xh report: report.txt holds no path, a caught error\'s cut to its file\'s name', function ()
    answers.xh_stats = function () error([[C:\Users\John Smith\Windower\addons\xihdui\xh_app.lua:160: boom]], 0) end
    local said = cmd('report')
    answers.xh_stats = nil
    local rep = read(root .. '\\report.txt') or ''
    t.ok(rep:find('xihdui ' .. _addon.version .. ' (Windower)', 1, true) ~= nil, rep)
    t.ok(rep:find('? xh_app.lua:160: boom', 1, true) ~= nil and not rep:find('John', 1, true) and not rep:find('Users', 1, true), 'no path: ' .. rep)
    t.ok(rep:find('xihdui enabled: on', 1, true) ~= nil, 'the settings, as status all has them')
    t.ok(said:find('^%[xihdui%] Report saved to report.txt') ~= nil, said)
    local scrub = require('xh_core').scrub
    for _, c in ipairs({
        { [[...ers\John Smith\Windower\addons\xihdui\xh_app.lua:51: boom]], 'xh_app.lua:51: boom' },   -- (Lua 5.1's cut-down path)
        { [[\\server\share\bob\x.lua:3: y]], 'x.lua:3: y' },
        { [[no file 'D:/Win dower/addons/x.lua'; no file 'E:\a\b\']], [[no file 'x.lua'; no file '<path>']] },
        { [[The menu canvas has not been seen yet...]], [[The menu canvas has not been seen yet...]] },
        { [[Menus are drawn at 5120x2880 instead of 1280x720.]], [[Menus are drawn at 5120x2880 instead of 1280x720.]] },
    }) do t.eq(scrub(c[1]), c[2], 'scrub: ' .. c[1]) end
end)

t.case('unloaded: the DLL asked to unhook at its next frame, the remote file gone', function ()
    calls = {}
    events.unload()
    t.ok(called('xh_uninstall_later') ~= nil and called('xh_uninstall') == nil, 'asked, not made here')
    t.eq(direct.xh_tune, true, 'a look constant set at once')
    t.eq(direct.xh_uninstall_later, true, 'asked at once, no one waiting')
    t.eq(read(root .. '\\remote\\31337.txt'), nil)
end)

t.case('Windower\'s entry is the same version as Ashita\'s, and by xirefined in both', function ()
    local a = read('../addon/xihdui.lua') or ''
    t.eq(a:match("addon%.version%s*=%s*'([^']+)'"), _addon.version)
    t.eq(a:match("addon%.author%s*=%s*'([^']+)'"), 'xirefined')
    t.eq(_addon.author, 'xirefined')
end)

rmtree(root)
t.done()
