-- Tests for xiupdate.lua (the suite's update check): which release it takes from GitHub's answer to /releases, and what
-- a frame of it costs once the check is done. The same xiupdate.lua ships with every addon of the suite; run from tests\
-- with LuaJIT (nothing is asked of the network, nothing written to disk).
package.path = '../addon/?.lua;' .. package.path
string.fmt = string.fmt or string.format
local out = print

-- A game, faked: update.txt in memory; the party read (whether you are in game) counted; the chat a list; a check's
-- start counted and failed at its first step (loading crypt32), so none goes further.
local CFG = 'game/config/addons/xitest/update.txt'
local files, reads, starts, said, packet = {}, 0, 0, {}, nil
local game = { active = 0, id = 0 }
local party = { GetMemberIsActive = function () return game.active end, GetMemberServerId = function () return game.id end }
AshitaCore = {
    GetInstallPath = function () return 'game' end,
    GetMemoryManager = function () return { GetParty = function () reads = reads + 1; return party end } end,
}
ashita = { events = { register = function (_, _, fn) packet = fn end }, fs = { create_directory = function () end } }
addon = { name = 'xitest', version = '0.18.1' }
package.loaded.ffi = setmetatable({ load = function () starts = starts + 1; error('no crypt32 in the test', 0) end },
                                  { __index = require 'ffi' })
package.preload.chat = function ()
    local line = {}; line.__index = line
    function line:append(s) self.text = self.text .. s; return self end
    return { header = function (name) return setmetatable({ text = '[' .. name .. '] ' }, line) end,
             message = function (s) return s end, color1 = function (_, s) return s end }
end
print = function (x) said[#said + 1] = type(x) == 'table' and x.text or tostring(x) end
local real_open, real_gmatch, parsed = io.open, string.gmatch, 0
io.open = function (path, mode)
    if (path ~= CFG) then return real_open(path, mode) end
    if ((mode or 'r'):sub(1, 1) == 'r') then
        local text = files[path]
        if (text == nil) then return nil end
        return { lines = function () return real_gmatch(text, '[^\n]+') end, close = function () end }
    end
    local buf = {}
    return { write = function (_, s) buf[#buf + 1] = s end, close = function () files[path] = table.concat(buf) end }
end
-- (every version read goes through gmatch: counted per frame)
string.gmatch = function (...) parsed = parsed + 1; return real_gmatch(...) end

-- a fresh copy of the module, as an addon loading with this update.txt (nil: none yet)
local function load(cfg)
    files, said, starts = { [CFG] = cfg }, {}, 0
    package.loaded.xiupdate = nil
    local u = require 'xiupdate'
    u.start('xirefined/xitest')
    return u
end
-- k frames: how many version reads and party reads they made
local function frames(u, k)
    local p0, r0 = parsed, reads
    for _ = 1, k do u.step() end
    return parsed - p0, reads - r0
end
local function command(u, ...)
    local got
    u.command({ 'update', ... }, function (s) got = s end)
    return got
end

local fails, n = 0, 0
local function check(ok, what)
    n = n + 1
    if (not ok) then fails = fails + 1; out('FAIL ' .. what); end
end

local update = load(nil)

-- GitHub's /releases answer lists pre-releases too (what /releases/latest leaves out), newest made first
local pre = '[{"url":"x","tag_name":"v0.18.1","name":"xihdui 0.18.1","prerelease":true,"body":"- notes, with \\"tag_name\\": \\"v9.9.9\\" quoted"}]'
check(update.newest(pre) == 'v0.18.1', 'a pre-release is seen (' .. update.newest(pre) .. ')')
check(update.newest('[]') == '', 'none published: nothing')
check(update.newest('') == '', 'an empty answer: nothing')
local several = '[{"tag_name":"v0.18.2","prerelease":true},{"tag_name":"v0.19.0","prerelease":false},{"tag_name":"v0.18.10"}]'
check(update.newest(several) == 'v0.19.0', 'the highest version, whatever the order (' .. update.newest(several) .. ')')
check(update.newest('[{"tag_name": "v2.50"},{"tag_name": "v2.9"}]') == 'v2.50', 'compared as numbers: 2.50 after 2.9')
check(update.newest('[{"tag_name":"v0.18.1.2"},{"tag_name":"v0.18.1"}]') == 'v0.18.1.2', 'a fourth number counts')

-- the request: the list (pre-releases in it), never /releases/latest (pre-releases left out: no notice would ever come)
local f = io.open('../addon/xiupdate.lua', 'r'); local src = f:read('*a'); f:close()
check(not src:find('/releases/latest HTTP', 1, true) and src:find('GET /repos/%s/releases?per_page=', 1, true) ~= nil, 'it asks for /releases, not /releases/latest')

local today = os.time()
local function cfg(latest, last, on) return ('on=%d\nlast=%d\nlatest=%s\n'):format(on == false and 0 or 1, last or today, latest or '') end

-- Up to date, checked today, in game (a player's usual frame): no version read, no party read, nothing said
game.active, game.id = 1, 1
for _, latest in ipairs({ 'v0.18.1', 'v0.18.0', '' }) do
    local u = load(cfg(latest))
    local p, r = frames(u, 600)
    check(p == 0 and r == 0, ('latest %q: a frame reads nothing (%d version reads, %d party reads in 600 frames)'):format(latest, p, r))
    check(#said == 0, ('latest %q: nothing said'):format(latest))
end
check(command(load(cfg('v0.18.1')), nil):find('latest release: v0.18.1 (you have 0.18.1)', 1, true) ~= nil, '/update: the same version, not "newer"')
check(command(load(cfg(''))):find('latest release: none published', 1, true) ~= nil, '/update: none published')

-- A newer one: said once you are in game, once; then a frame reads nothing
local u = load(cfg('v0.18.1.1'))
game.active, game.id = 0, 0
frames(u, 10)
check(#said == 0, 'newer: nothing said before you are in game')
game.active, game.id = 1, 1
frames(u, 1)
check(#said == 1 and said[1]:find('v0.18.1.1 is out (you have 0.18.1)', 1, true) ~= nil, 'newer: said in game (' .. tostring(said[1]) .. ')')
local p, r = frames(u, 600)
check(#said == 1, 'newer: said only once')
check(p == 0 and r == 0, ('newer, told: a frame reads nothing (%d version reads, %d party reads)'):format(p, r))
check(command(u):find('v0.18.1.1, newer', 1, true) ~= nil, '/update: "newer"')
-- 'update now': a check started at once, even in game, and the newer one said again
command(u, 'now')
frames(u, 1)
check(starts == 1 and u.error == 'no crypt32 in the test', 'update now: a check starts at once, in game')
frames(u, 1)
check(#said == 2, 'update now: the newer one said again')

-- A check due: started before you are in game, or behind a loading screen; never in game otherwise
u = load(nil)
frames(u, 30)
check(starts == 0, 'due, in game: no check started until a zone')
packet({ id = 0x000A })
frames(u, 1)
check(starts == 1, 'due, in game: started behind the loading screen')
p, r = frames(u, 30)
check(starts == 1 and p == 0 and r == 0, ('due, after a failed check: nothing more (%d starts, %d party reads)'):format(starts, r))
game.active, game.id = 0, 0
u = load(cfg('', today - 2 * 24 * 60 * 60))
frames(u, 1)
check(starts == 1, 'due, before you are in game: started at once')
game.active, game.id = 1, 1
u = load(cfg('', today - 60))
packet({ id = 0x000A })
frames(u, 5)
check(starts == 0, 'checked within the day: none started, even zoning')

-- A zone-in seen once does not start every later check at once in game: switched off and on again (due, the last
-- check failed), the next waits for the next loading screen
game.active, game.id = 1, 1
u = load(nil)
packet({ id = 0x000A })
frames(u, 1)
command(u, 'off'); command(u, 'on')
frames(u, 5)
check(starts == 1, ('on again, in game: no check until the next zone (%d started)'):format(starts))
packet({ id = 0x000A })
frames(u, 1)
check(starts == 2, 'and one at the next loading screen')

-- Switched off: nothing at all, a newer one known or not
u = load(cfg('v9.0', 0, false))
p, r = frames(u, 30)
check(starts == 0 and #said == 0 and p == 0 and r == 0, 'off: nothing checked, said or read')

print = out
print(('test_xiupdate.lua: %d checks passed, %d failed'):format(n - fails, fails))
os.exit(fails == 0 and 0 or 1)
