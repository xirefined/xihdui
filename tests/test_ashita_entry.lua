-- Tests for addon\xihdui.lua, Ashita's entry, on a stand-in Ashita: Ashita runs an addon's load, unload and commands
-- on the thread the command came on while another draws, so xihdui's load is made at the first frame after it, each
-- command at the next frame, and the unload goes straight to xh_app (which hands it to the DLL). Run with tests\run.ps1
-- (LuaJIT in WSL).
package.path = '../addon/?.lua;' .. package.path
local t = require 'testlib'

local log = {}
local app = {
    init = function () end,
    load = function () log[#log + 1] = 'load' end,
    unload = function () log[#log + 1] = 'unload' end,
    command = function (args) log[#log + 1] = 'command ' .. table.concat(args, ' ', 2) end,
    present = function () log[#log + 1] = 'present' end,
    input_used = function () end,
    lib = function () return nil end,
}
package.preload['common'] = function () return true end
package.preload['imgui'] = function () return {} end
package.preload['xh_ui'] = function () return { render = function () end } end
package.preload['xh_host_ashita'] = function () return { make = function () return {} end } end
package.preload['xh_app'] = function () return app end

local events = {}
ashita = { events = { register = function (name, _, fn) events[name] = fn end } }
addon = {}
-- a command typed: e.command:args() its words, as Ashita's string method gives them; true if blocked
local function cmd(line)
    local words = {}
    for w in line:gmatch('%S+') do words[#words + 1] = w end
    local e = { command = { args = function () return words end }, blocked = false }
    events.command(e)
    return e.blocked
end
dofile('../addon/xihdui.lua')

t.case('the load is made at the first frame, not on the loading thread', function ()
    events.load()
    t.same(log, {}, 'nothing at load')
    events.d3d_present()
    t.same(log, { 'load', 'present' }, 'made at the first frame')
    log = {}
    events.d3d_present()
    t.same(log, { 'present' }, 'once')
end)

t.case('a command waits for the next frame, blocked at once', function ()
    log = {}
    t.ok(cmd('/xh uiscale 3'), 'blocked')
    t.ok(cmd('/xihdui status'), 'blocked')
    t.ok(not cmd('/other thing'), 'another addon\'s left alone')
    t.same(log, {}, 'not made on the command\'s thread')
    events.d3d_present()
    t.same(log, { 'command uiscale 3', 'command status', 'present' }, 'made at the next frame, in order')
    log = {}
    events.d3d_present()
    t.same(log, { 'present' }, 'once each')
end)

t.case('unloaded with a load and commands still waiting: none made', function ()
    log = {}
    events.load()
    cmd('/xh off')
    events.unload()
    events.d3d_present()
    t.same(log, { 'unload', 'present' }, 'the unload only')
end)

t.done()
