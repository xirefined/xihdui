-- Tests for xiupdate.lua (the suite's update check): which release it takes from GitHub's answer to /releases. The
-- same xiupdate.lua ships with every addon of the suite; run from tests\ with LuaJIT (nothing is asked of the network).
package.path = '../addon/?.lua;' .. package.path
ashita = { events = { register = function () end } }        -- (what it needs of Ashita when loaded)
addon = { name = 'xitest', version = '0.18.1' }
string.fmt = string.fmt or string.format
local update = require 'xiupdate'

local fails, n = 0, 0
local function check(ok, what)
    n = n + 1
    if (not ok) then fails = fails + 1; print('FAIL ' .. what); end
end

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

print(('test_xiupdate.lua: %d checks passed, %d failed'):format(n - fails, fails))
os.exit(fails == 0 and 0 or 1)
