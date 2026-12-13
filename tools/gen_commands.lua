-- Writes docs\commands.md from the addon's own settings table (addon\xh_core.lua), so the list of settings can't
-- drift from the code. Run from tools\ with LuaJIT (in WSL: wsl -e luajit gen_commands.lua), after changing a setting.
-- `luajit gen_commands.lua check` writes nothing: it exits 1 if docs\commands.md is not what it would write
-- (tools/docscheck.py runs it).
package.path = '../addon/?.lua;' .. package.path
local core = require 'xh_core'

local out = {}
local function w(s) out[#out + 1] = s or '' end

w('# xihdui commands and settings')
w()
w('Made from the addon\'s settings by `tools/gen_commands.lua`; don\'t edit by hand.')
w()
w('These are Ashita\'s. On Windower each is `//xh` in place of `/xh`, with these differences: `//xh` gives the status '
  .. '(there is no settings window; `//xh status all` lists the settings), `//xh uiscale <n>` saves to Windower\'s `settings.xml`, '
  .. '`//xh report` writes `report.txt` only (no clipboard; xihdui\'s version and state, without the system\'s versions and '
  .. 'graphics setup), and there is no `update` (no check for a newer release). See the README\'s "On Windower".')
w()
w('## Commands')
w()
w('| Command | What it does |')
w('|---|---|')
for _, c in ipairs({
    { '/xh', 'Opens the settings window' },
    { '/xh status', 'Says the build running and when it loaded, then in a line or two whether names and menus are drawn in HD, the UI scale, and anything not working' },
    { '/xh status all', 'Says the same, then what a bug report needs, one `label: values` line each: the counters, the menus\' size, the look constants tried and every setting (`/xh report` holds the same)' },
    { '/xh uiscale', 'Says the UI scale (how big the menus are)' },
    { '/xh uiscale <n>', 'Changes the UI scale (bigger is bigger menus) and saves it in your Ashita boot file (under VanaCore: its `[ffxi] resolution.ui`)' },
    { '/xh help', 'Says the main commands in one line, and that this page lists them all' },
    { '/xh on', 'Turns xihdui on' },
    { '/xh off', 'Turns xihdui off' },
    { '/xh sqex', 'Square Enix\'s look: their spacing everywhere, the game\'s sizes, names hidden by walls' },
    { '/xh reset', 'Back to xihdui\'s defaults' },
    { '/xh build', 'Builds the HD files again (with the fonts chosen last time) and reloads xihdui' },
    { '/xh report', 'Copies a bug report (versions, your graphics setup, xihdui\'s state; no paths or names) to the clipboard and saves it to report.txt' },
    { '/xh capture [frames] [what\'s wrong]', 'Records what the game draws (1 to 300 frames), for a bug report; it holds what is on screen, chat and names too. Words after it are saved beside it, in note.txt' },
    { '/xh update [on \\| off \\| now]', 'The check for a newer xihdui on GitHub (once a day; it only tells you): on, off, or check now' },
    { '/xh <setting> <value>', 'Changes one setting (below); `/xh <setting>` says its value' },
}) do w(('| `%s` | %s |'):format(c[1], c[2])) end
w()
w('`/xihdui` works in place of `/xh`. Settings are kept in `addons\\xihdui\\xihdui.cfg`.')
w()
w('## Settings')
local group
for _, s in ipairs(core.settings) do
    if s.group ~= group then
        group = s.group
        w(); w('### ' .. group); w()
        w('| Setting | Values | Default |')
        w('|---|---|---|')
    end
    local _, allowed = s.check('\0')               -- (an invalid value: the check says what is allowed)
    allowed = (allowed or ''):gsub('|', '\\|')
    local default = ('`%s` (%s)'):format(s.default, s.words(s.default))
    w(('| `%s`: %s | %s | %s |'):format(s.key, s.label, allowed, default))
end
w()
local made = table.concat(out, '\n')
if (arg[1] == 'check') then
    local f = io.open('../docs/commands.md', 'rb')
    local have = f and f:read('*a'):gsub('\r\n', '\n') or ''
    if (f) then f:close(); end
    if (have ~= made) then print('docs/commands.md differs from what gen_commands.lua makes: run it'); os.exit(1); end
    print('docs/commands.md is as the code makes it'); os.exit(0)
end
local f = assert(io.open('../docs/commands.md', 'w'))
f:write(made)
f:close()
print(('docs/commands.md: %d settings'):format(#core.settings))
