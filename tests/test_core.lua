-- Tests for addon\xh_core.lua (the settings model). Run with tests\run.ps1 (LuaJIT in WSL).
package.path = '../addon/?.lua;' .. package.path
local core = require 'xh_core'
local t = require 'testlib'

-- a stand-in for the DLL: records every call
local function mocklib()
    local calls = {}
    local lib = setmetatable({ calls = calls }, { __index = function (_, name)
        return function (...) calls[#calls + 1] = { name, ... } end
    end })
    return lib
end
local function last(lib) return lib.calls[#lib.calls] end

t.case('every default is valid and describes itself as a sentence part', function ()
    core.reset_values()
    for _, s in ipairs(core.settings) do
        t.eq(s.check(s.default), s.default, s.key .. ' default checks as itself')
        local w = s.words(s.default)
        t.ok(type(w) == 'string' and #w > 0 and not w:find('%.$'), s.key .. ' words: "' .. tostring(w) .. '"')
        t.ok(s.kind ~= nil, s.key .. ' has a control kind')
    end
end)

t.case('values reach the DLL the way it expects', function ()
    local lib = mocklib()
    core.set(lib, 'spacing', 'sqex');      t.same(last(lib), { 'xh_style', 0, 1, -1000, -1 })
    core.set(lib, 'spacing', '2.25');      t.same(last(lib), { 'xh_style', 0, 0, 2.25, -1 })
    core.set(lib, 'dmgsize', '1.5');       t.same(last(lib), { 'xh_style', 1, -1, -1000, 1.5 })
    core.set(lib, 'menuspacing', '0');     t.same(last(lib), { 'xh_style', 2, 0, 0, -1 })
    core.set(lib, 'labelspacing', '1');    t.same(last(lib), { 'xh_style', 3, 0, 1, -1 })
    core.set(lib, 'top', 'off');           t.same(last(lib), { 'xh_config', -1, 0, -1, -1 })
    core.set(lib, 'top', 'all');           t.same(last(lib), { 'xh_config', -1, 2, -1, -1 })
    core.set(lib, 'top', '3');             t.same(last(lib), { 'xh_config', -1, 1, -1, 3 })
    core.set(lib, 'active', 'off');        t.same(last(lib), { 'xh_active', 0 })
    core.set(lib, 'glyphs', 'natural');    t.same(last(lib), { 'xh_glyphs', 1 })
    core.set(lib, 'glyphs', 'sqex');       t.same(last(lib), { 'xh_glyphs', 0 })
    t.eq(core.values.glyphs, 'game', 'sqex is another word for the game\'s shapes')
end)

t.case('bad values are refused with a reason, and change nothing', function ()
    core.reset_values()
    local lib = mocklib()
    for _, bad in ipairs({ { 'size', '9' }, { 'size', 'big' }, { 'spacing', '50' }, { 'top', '-1' }, { 'active', 'maybe' } }) do
        local said, why = core.set(lib, bad[1], bad[2])
        t.eq(said, nil, bad[1] .. ' ' .. bad[2] .. ' refused')
        t.ok(type(why) == 'string' and #why > 10, 'with a reason: ' .. tostring(why))
    end
    t.eq(#lib.calls, 0, 'the DLL was not called')
    local said, why = core.set(lib, 'nosuch', '1')
    t.ok(said == nil and why:find('no setting'), 'unknown setting: ' .. tostring(why))
end)

t.case('accepted values come back as sentences', function ()
    local lib = mocklib()
    t.eq(core.set(lib, 'spacing', 'SQEX'), 'Name spacing: Square Enix\'s original.')
    t.eq(core.set(lib, 'spacing', '0'), 'Name spacing: the font\'s own.')
    t.eq(core.set(lib, 'size', '1'), 'Name size: the game\'s size.')
    t.eq(core.set(lib, 'dmgsize', '1.25'), 'Damage number size: 1.25 times the game\'s size.')
    t.eq(core.set(lib, 'top', '2'), 'Names near walls: readable up to 2 yalms inside a wall.')
end)

t.case('the settings file round-trips and ignores junk', function ()
    core.reset_values()
    core.set(nil, 'spacing', '3')
    core.set(nil, 'active', 'off')
    local path = os.tmpname()
    t.ok(core.save(path), 'saved')
    core.reset_values()
    t.ok(core.load(path), 'loaded')
    t.eq(core.values.spacing, '3'); t.eq(core.values.active, 'off')
    local f = io.open(path, 'w')
    f:write('spacing=banana\n  size = 2 \nunknown=1\nnot a line\ntop=all\n')
    f:close()
    core.reset_values(); core.load(path)
    t.eq(core.values.spacing, '1.5', 'a bad value keeps the default')
    t.eq(core.values.size, '2', 'spaces around = are fine')
    t.eq(core.values.top, 'all')
    os.remove(path)
    t.eq(core.load(path), false, 'a missing file is not an error, just false')
end)

t.case('settings files from 0.1/0.2 load', function ()
    local path = os.tmpname()
    local f = io.open(path, 'w')
    f:write('top=2\nspacing=2.75\nlayout=on\nsize=1\ndmgspacing=2.5\ndmgsize=1\n')
    f:close()
    core.reset_values(); core.load(path)
    t.eq(core.values.spacing, '2.75'); t.eq(core.values.dmgspacing, '2.5')
    os.remove(path)
end)

t.case('the summary: one label: value fragment per setting', function ()
    core.reset_values()
    local lines = core.summary()
    t.eq(#lines, #core.settings)
    for _, l in ipairs(lines) do
        t.ok(l:find('^[%l%d][^:]*: ') and not l:find('%.$') and not l:match(': (.*)$'):find('(', 1, true) and #l <= 100, 'fragment: ' .. l)
    end
    t.eq(lines[1], 'xihdui enabled: on')
end)

t.case('numbers as status writes them: no trailing zeros', function ()
    t.eq(core.num(2), '2'); t.eq(core.num(1.5), '1.5'); t.eq(core.num(1.25), '1.25'); t.eq(core.num(10), '10')
    t.eq(core.num(0.5), '0.5'); t.eq(core.num(4 / 3), '1.33')
end)

t.case('the Square Enix preset only names real settings with valid values', function ()
    for k, v in pairs(core.preset_sqex) do
        t.ok(core.by_key[k] ~= nil, k .. ' exists')
        t.eq(core.by_key[k].check(v), v, k .. ' = ' .. v .. ' is valid')
    end
end)

t.case('every DLL error has an explanation', function ()
    for _, code in ipairs({ -1, -2, -3, -4, -5, -6, -12, -13, -14, -15, -16 }) do
        t.ok(type(core.install_errors[code]) == 'string', 'error ' .. code)
    end
end)

t.case('names shown and letter shape go to the DLL', function ()
    local lib = mocklib()
    core.set(lib, 'namemode', 'none');     t.same(last(lib), { 'xh_hidenames', 1, '' })
    core.set(lib, 'namemode', 'hidepc');   t.same(last(lib), { 'xh_hidenames', 0, '' })
    t.eq(core.names_sent, nil, 'a new mode has its list sent again')
    t.eq(core.set(lib, 'namemode', 'some'), nil, 'an unknown mode is refused')
    core.set(lib, 'shape', 'true');        t.same(last(lib), { 'xh_shape', 1 })
    core.set(lib, 'shape', 'game');        t.same(last(lib), { 'xh_shape', 0 })
    core.set(lib, 'shape', 'on');          t.same(last(lib), { 'xh_shape', 1 })
    core.set(lib, 'shape', 'off');         t.same(last(lib), { 'xh_shape', 0 })
    core.set(lib, 'winspeed', '1.25');     t.eq(core.values.winspeed, '1.25', 'a speed keeps two decimals')
    core.set(lib, 'winspeed', '1.234');    t.eq(core.values.winspeed, '1.23', 'and only two')
    t.eq(core.by_key.namepx, nil, 'no Nameplate settings left')
    core.reset_values()
end)

t.case('settings greyed out when they cannot take effect', function ()
    core.reset_values()
    t.ok(core.usable('size', true), 'size with xihdui on')
    core.set(nil, 'active', 'off')
    t.ok(not core.usable('netwindow', true), 'nothing while xihdui is off'); t.ok(core.usable('active', true), 'but the switch')
    core.reset_values()
    core.set(nil, 'prompts', 'keyboard')
    t.ok(not core.usable('promptstyle', true) and core.usable('promptkey', true), 'keyboard hints: no controller style')
    core.set(nil, 'netwindow', 'off')
    t.ok(not core.usable('nettitle', true), 'no title for a hidden window')
    core.reset_values()
end)

t.case('another copy switched off: named by its folder and version, with what to type', function ()
    local s = core.other_copy([[F:\Ashita\addons\xihdui\xihdui-0.16.10.dll]], 'xihduitest', '0.16.94')
    t.ok(s:find('xihduitest 0.16.94 is newer, so xihdui 0.16.10 was switched off', 1, true), s)
    t.ok(s:find('/addon unload xihdui;', 1, true) and s:find('/addon unload xihduitest and then /addon reload xihdui.', 1, true), s)
    s = core.other_copy([[F:\Windower\addons\xihduitest\xihdui-0.16.10-windower.dll]], 'xihdui', '0.16.94', '//lua')
    t.ok(s:find('xihdui 0.16.94 is newer, so xihduitest 0.16.10 was switched off', 1, true) and s:find('//lua unload xihduitest;', 1, true)
         and s:find('//lua unload xihdui and then //lua reload xihduitest.', 1, true) and not s:find('/addon', 1, true), 'Windower: its DLL and its commands: ' .. s)
    for _, p in ipairs({ '', [[C:\a\xihdui\xihdui-0.1.2.dll]], [[C:\odd.dll]] }) do
        s = core.other_copy(p, 'xihdui', '0.16.10')
        t.ok(not s:find('/addon unload', 1, true) and s:find('older copy', 1, true), s)
    end
end)

t.case('the build: its command line, and what was saved since the last one', function ()
    t.eq(core.build_command([[C:\W\cmd.exe]], [[F:\My Games (x86) & more\addons\xihdui]]), [["C:\W\cmd.exe" /d /c ""F:\My Games (x86) & more\addons\xihdui\build.cmd" --from-game"]])
    -- (the running game's folder, where the host knows it: VanaCore keeps addons away from the game's folder)
    t.eq(core.build_command([[C:\W\cmd.exe]], [[V\addons\ashita\xihdui]], [[G:\FF XI\SquareEnix\FINAL FANTASY XI]]),
         [["C:\W\cmd.exe" /d /c ""V\addons\ashita\xihdui\build.cmd" --from-game --game "G:\FF XI\SquareEnix\FINAL FANTASY XI""]])
    local function has(n) return n == 'bigfont' or n == 'corner' end
    t.eq(core.saved_since({ 'version 1', 'font names none -', 'missing bigfont', 'missing corner', 'missing win3bg' }, has), 2)
    t.eq(core.saved_since({ 'version 1' }, has), 0)
end)

t.case('the UI scale kept for each screen size', function ()
    local a = core.scales_parse('2560x1440=1113x626\r\n3840x2160 = 1010x568\r\n')
    t.eq(a['2560x1440'], '1113x626'); t.eq(a['3840x2160'], '1010x568')
    a['1920x1080'] = '1010x568'
    t.eq(core.scales_text(a), '1920x1080=1010x568\r\n2560x1440=1113x626\r\n3840x2160=1010x568\r\n')
    t.eq(core.scales_text(core.scales_parse(core.scales_text(a))), core.scales_text(a))
    t.eq(next(core.scales_parse('rubbish\n2560x1440=9000x9\n=x\n')), nil)
    t.eq(next(core.scales_parse(nil)), nil)
end)

t.case('the distance in the Target window: greyed while the Network window shows it instead', function ()
    core.reset_values()
    t.ok(core.usable('targetrow'), 'usable by default')
    core.set(nil, 'netdist', 'on')
    t.ok(not core.usable('targetrow'), 'not while the Network window shows the distance')
    core.set(nil, 'netwindow', 'off')
    t.ok(core.usable('targetrow'), 'usable again with the Network window hidden')
    core.reset_values()
end)

t.done()
