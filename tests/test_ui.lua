-- Tests for addon\hdui_ui.lua (the settings window), with a stand-in for Ashita's imgui that records what is drawn
-- and can "click" a widget by its label. Run with tests\run.ps1 (LuaJIT in WSL).
package.path = '../addon/?.lua;' .. package.path
local core = require 'hdui_core'
local ui = require 'hdui_ui'
local t = require 'testlib'

local function fake_imgui()
    local im = { drawn = {}, clicks = {}, open_tabs = {}, depth = 0, begun = 0, ended = 0, active = false }
    local function record(kind, label) im.drawn[#im.drawn + 1] = { kind, label } end
    local function clicked(label) local c = im.clicks[label]; im.clicks[label] = nil; return c end
    function im.SetNextWindowSize(sz, cond) assert(type(sz) == 'table') end
    function im.Begin(title, open, flags) assert(type(title) == 'string' and type(open) == 'table'); im.begun = im.begun + 1; return true end
    function im.End() im.ended = im.ended + 1 end
    function im.BeginTabBar(id) return true end
    function im.EndTabBar() end
    function im.BeginTabItem(label) record('tab', label); return im.open_tabs[label] or im.open_tabs['*'] end
    function im.EndTabItem() end
    function im.Text(s) assert(type(s) == 'string'); record('text', s) end
    function im.TextWrapped(s) assert(type(s) == 'string'); record('wrapped', s) end
    function im.TextDisabled(s) assert(type(s) == 'string'); record('disabled', s) end
    function im.Checkbox(label, v)
        assert(type(label) == 'string' and type(v) == 'table' and type(v[1]) == 'boolean', 'Checkbox(label, {bool})')
        record('checkbox', label)
        local c = clicked(label); if (c ~= nil) then v[1] = c; return true end
        return false
    end
    function im.RadioButton(label, active)
        assert(type(label) == 'string' and type(active) == 'boolean', 'RadioButton(label, bool)')
        record('radio', label)
        return clicked(label) ~= nil
    end
    function im.SliderFloat(label, v, lo, hi, fmt)
        assert(type(label) == 'string' and type(v) == 'table' and type(v[1]) == 'number' and lo < hi and type(fmt) == 'string', 'SliderFloat(label, {n}, lo, hi, fmt)')
        record('slider', label)
        local c = clicked(label); if (c ~= nil) then v[1] = c; return true end
        return false
    end
    function im.SliderInt(label, v, lo, hi, fmt)
        assert(type(label) == 'string' and type(v) == 'table' and type(v[1]) == 'number' and lo < hi and type(fmt) == 'string', 'SliderInt(label, {n}, lo, hi, fmt)')
        record('slider', label)
        local c = clicked(label); if (c ~= nil) then v[1] = math.floor(c); return true end
        return false
    end
    function im.Button(label, size) assert(type(label) == 'string'); record('button', label); return clicked(label) ~= nil end
    function im.InputText(label, buf, size)
        assert(type(label) == 'string' and type(buf) == 'table' and type(buf[1]) == 'string' and type(size) == 'number', 'InputText(label, {string}, size)')
        record('input', label)
        local c = clicked(label); if (c ~= nil) then buf[1] = c; return true end
        return false
    end
    function im.IsItemHovered() return true end
    function im.IsAnyItemActive() return im.active end
    function im.SetTooltip(s) assert(type(s) == 'string', 'SetTooltip(string), got ' .. type(s)) end
    function im.SameLine() end
    function im.Spacing() end
    function im.Separator() end
    function im.Indent(n) im.depth = im.depth + 1 end
    function im.Unindent(n) im.depth = im.depth - 1 end
    return im
end

local function mocklib()
    local calls = {}
    return setmetatable({ calls = calls }, { __index = function (_, name) return function (...) calls[#calls + 1] = { name, ... } end end })
end

local function env(lib)
    local e = { core = core, lib = lib, saves = 0, version = '0.3.0' }
    e.save = function () e.saves = e.saves + 1 end
    e.status = function () return { 'status line' } end
    return e
end
local function has(im, kind, label_part)
    for _, d in ipairs(im.drawn) do if (d[1] == kind and d[2]:find(label_part, 1, true)) then return true end end
    return false
end

t.case('closed: draws nothing', function ()
    local im = fake_imgui(); ui.open[1] = false
    ui.render(im, env(mocklib()))
    t.eq(im.begun, 0)
end)

t.case('open: every tab and every setting draws, Begin/End balanced, Indent balanced', function ()
    core.reset_values()
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    ui.render(im, env(mocklib()))
    t.eq(im.begun, 1); t.eq(im.ended, 1); t.eq(im.depth, 0, 'Indent/Unindent balanced')
    for _, g in ipairs(core.groups) do t.ok(has(im, 'tab', g), 'tab ' .. g) end
    t.ok(has(im, 'checkbox', 'Menus at full resolution'), 'canvas checkbox')
    t.ok(has(im, 'radio', 'Square Enix\'s spacing##spacing'), 'name spacing radio')
    t.ok(has(im, 'slider', 'Extra space##spacing'), 'name spacing slider (font spacing is the default)')
    t.ok(not has(im, 'slider', 'Extra space##menuspacing'), 'no menu slider while menus use Square Enix spacing')
    t.ok(has(im, 'slider', 'Yalms##top'), 'depth slider (nudge is the default)')
    t.ok(has(im, 'disabled', 'status line'), 'status shown')
end)

t.case('each tab says what it covers; the Menus tab says when it cannot take effect', function ()
    core.reset_values()
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    ui.render(im, env(mocklib()))
    for _, g in ipairs(core.groups) do t.ok(has(im, 'wrapped', core.group_notes[g]), 'note for ' .. g) end
    t.ok(not has(im, 'disabled', 'Menus at full resolution'), 'no notice while the canvas is on')
    t.ok(has(im, 'checkbox', 'HD fonts##layout'), 'HD fonts is a general setting')
    t.ok(has(im, 'radio', 'The font\'s own##glyphs'), 'symbol choices')
    core.set(nil, 'canvas', 'off')
    im = fake_imgui(); im.open_tabs['*'] = true
    ui.render(im, env(mocklib()))
    t.ok(has(im, 'disabled', 'Menus at full resolution'), 'notice with the canvas off')
end)

t.case('every name mode has its button, and choosing one sets it', function ()
    core.reset_values()
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    ui.render(im, env(mocklib()))
    local n = 0
    for _, d in ipairs(im.drawn) do if (d[1] == 'radio' and d[2]:find('##namemode', 1, true)) then n = n + 1 end end
    t.eq(n, #core.NAME_MODES, 'one button per mode')
    im = fake_imgui(); im.open_tabs['*'] = true
    im.clicks['No NPCs, nor mine##namemode'] = true
    ui.render(im, env(mocklib()))
    t.eq(core.values.namemode, 'hidenpcself')
end)

t.case('the tabs drawn on the menu canvas each say when they cannot take effect', function ()
    core.reset_values(); core.set(nil, 'canvas', 'off')
    local n = 0
    for _, g in ipairs(core.groups) do
        local im = fake_imgui(); im.open_tabs[g .. '##hdui_tab_' .. g] = true; ui.open[1] = true
        ui.render(im, env(mocklib()))
        local shown = has(im, 'disabled', 'Menus at full resolution')
        t.eq(shown, core.canvas_groups[g] == true, g)
        if (shown) then n = n + 1 end
    end
    t.eq(n, 3, 'Menus, Button hints and Network')
    core.reset_values()
end)

t.case('a choice click sets that value', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local im = fake_imgui(); im.open_tabs['*'] = true
    im.clicks['The font\'s own##glyphs'] = true
    ui.render(im, e)
    t.eq(core.values.glyphs, 'natural')
end)

t.case('clicks change settings, reach the DLL and save', function ()
    core.reset_values()
    local lib = mocklib(); local e = env(lib)
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    im.clicks['Square Enix\'s spacing##spacing'] = true
    im.clicks['Name size##size'] = 1.33
    im.clicks['Menus at full resolution##canvas'] = false
    ui.render(im, e)
    t.eq(core.values.spacing, 'sqex'); t.eq(core.values.size, '1.35', 'size snaps to 0.05 steps')
    t.eq(core.values.canvas, 'off'); t.eq(e.saves, 1, 'saved once, after the changes')
    t.ok(#lib.calls == 3, 'three DLL calls')
end)

t.case('switching back to font spacing remembers the last extra space', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local im = fake_imgui(); im.open_tabs['*'] = true
    im.clicks['Extra space##spacing'] = 3.1
    ui.render(im, e)
    t.eq(core.values.spacing, '3', 'quarter steps')
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['Square Enix\'s spacing##spacing'] = true; ui.render(im, e)
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['The font\'s spacing##spacing'] = true; ui.render(im, e)
    t.eq(core.values.spacing, '3')
end)

t.case('a slider being dragged is not saved until it is let go', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local im = fake_imgui(); im.open_tabs['*'] = true; im.active = true
    im.clicks['Name size##size'] = 1.2
    ui.render(im, e)
    t.eq(core.values.size, '1.2', 'applied while dragging'); t.eq(e.saves, 0, 'not saved while dragging')
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['Name size##size'] = 1.3; im.active = true
    ui.render(im, e)
    t.eq(e.saves, 0)
    im = fake_imgui(); im.open_tabs['*'] = true
    ui.render(im, e)
    t.eq(core.values.size, '1.3'); t.eq(e.saves, 1, 'saved when let go')
end)

t.case('the network title: typed text is the title, empty is the game\'s', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['##nettitle'] = 'My LS: 12!'
    ui.render(im, e)
    t.eq(core.values.nettitle, 'My LS: 12!')
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['##nettitle'] = ''
    ui.render(im, e)
    t.eq(core.values.nettitle, 'game')
end)

t.case('the preset and defaults buttons', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['Square Enix\'s look##hdui_sqex'] = true
    ui.render(im, e)
    for k, v in pairs(core.preset_sqex) do t.eq(core.values[k], v, 'preset ' .. k) end
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['Defaults##hdui_defaults'] = true
    ui.render(im, e)
    for _, s in ipairs(core.settings) do t.eq(core.values[s.key], s.default, 'default ' .. s.key) end
end)

t.done()
