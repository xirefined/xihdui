-- Writes docs\commands.md from the addon's own settings table (addon\hdui_core.lua), so the list of settings can't
-- drift from the code. Run from tools\ with LuaJIT (in WSL: wsl -e luajit gen_commands.lua), after changing a setting.
package.path = '../addon/?.lua;' .. package.path
local core = require 'hdui_core'

local out = {}
local function w(s) out[#out + 1] = s or '' end

w('# xihdui commands and settings')
w()
w('Made from the addon\'s settings by `tools/gen_commands.lua`; don\'t edit by hand.')
w()
w('## Commands')
w()
w('| Command | What it does |')
w('|---|---|')
for _, c in ipairs({
    { '/xh', 'Opens the settings window' },
    { '/xh status', 'Says what is in HD right now, and every setting' },
    { '/xh uiscale', 'Says the UI scale (how big the menus are)' },
    { '/xh uiscale <n>', 'Saves a UI scale (1 or more; bigger is bigger menus) in your Ashita boot file, for the next start' },
    { '/xh help', 'Lists every setting and its values' },
    { '/xh on', 'Turns xihdui on' },
    { '/xh off', 'Turns xihdui off' },
    { '/xh sqex', 'Square Enix\'s look: their spacing everywhere, the game\'s sizes, names hidden by walls' },
    { '/xh reset', 'Back to xihdui\'s defaults' },
    { '/xh build', 'Builds the HD files again (with the fonts chosen last time) and reloads xihdui' },
    { '/xh report', 'Copies a bug report (versions, your graphics setup, xihdui\'s state; no paths or names) to the clipboard and saves it to report.txt' },
    { '/xh capture [frames]', 'Records what the game draws (1 to 300 frames), for a bug report; it holds what is on screen, chat and names too' },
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
local f = assert(io.open('../docs/commands.md', 'w'))
f:write(table.concat(out, '\n'))
f:close()
print(('docs/commands.md: %d settings'):format(#core.settings))
