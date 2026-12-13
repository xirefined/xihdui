-- Tests for addon\xh_ui.lua (the settings window), with a stand-in for Ashita's imgui that records what is drawn
-- and can "click" a widget by its label. Run with tests\run.ps1 (LuaJIT in WSL).
package.path = '../addon/?.lua;' .. package.path
local core = require 'xh_core'
local ui = require 'xh_ui'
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
        record('slider', label); im.ranges = im.ranges or {}; im.ranges[label] = { lo, hi }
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
    im.tips = {}; im.tipdepth = 0; im.wrapdepth = 0
    function im.BeginTooltip() im.tipdepth = im.tipdepth + 1 end
    function im.EndTooltip() im.tipdepth = im.tipdepth - 1 end
    function im.TextUnformatted(s) assert(type(s) == 'string'); if (im.tipdepth > 0) then im.tips[#im.tips + 1] = s end end
    function im.PushTextWrapPos(w) assert(type(w) == 'number'); im.wrapdepth = im.wrapdepth + 1 end
    function im.PopTextWrapPos() im.wrapdepth = im.wrapdepth - 1 end
    function im.GetFontSize() return 13 end
    function im.TextColored(c, s) assert(type(c) == 'table' and type(s) == 'string', 'TextColored({rgba}, string)'); record('head', s) end
    function im.PushItemWidth(w) assert(type(w) == 'number') end
    function im.PopItemWidth() end
    function im.SameLine() end
    function im.Image(id, size) assert(type(id) == 'number' and type(size) == 'table', 'Image(id, {w, h})'); record('image', id) end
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
    for _, tb in ipairs(ui.TABS) do t.ok(has(im, 'tab', tb.name), 'tab ' .. tb.name) end
    t.eq(im.wrapdepth, 0, 'PushTextWrapPos/PopTextWrapPos balanced'); t.eq(im.tipdepth, 0, 'tooltips ended')
    t.ok(has(im, 'checkbox', 'xihdui on##active'), 'the on/off switch')
    t.ok(has(im, 'head', 'Letter spacing'), 'section titles')
    t.ok(has(im, 'radio', 'Square Enix\'s##spacing'), 'name spacing radio')
    t.ok(has(im, 'slider', 'Extra space##spacing'), 'name spacing slider (font spacing is the default)')
    t.ok(not has(im, 'slider', 'Extra space##menuspacing'), 'no menu slider while menus use Square Enix spacing')
    t.ok(has(im, 'slider', 'How far in##top'), 'depth slider (nudge is the default)')
    t.ok(has(im, 'wrapped', 'status line'), 'status shown (Status tab)')
end)

t.case('each tab says what it covers', function ()
    core.reset_values()
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    ui.render(im, env(mocklib()))
    for _, tb in ipairs(ui.TABS) do t.ok(has(im, 'disabled', tb.note), 'note for ' .. tb.name) end
    t.ok(has(im, 'radio', 'The font\'s own##glyphs'), 'symbol choices')
end)

t.case('every setting is in exactly one tab, and every one drawn there', function ()
    local seen = {}
    for _, tb in ipairs(ui.TABS) do
        for _, sec in ipairs(tb.sections or {}) do
            for _, k in ipairs(sec.keys or {}) do seen[k[1]] = (seen[k[1]] or 0) + 1 end
        end
    end
    for _, s in ipairs(core.settings) do t.eq(seen[s.key], 1, 'in one tab: ' .. s.key) end
    for k in pairs(seen) do t.ok(core.by_key[k] ~= nil, 'a real setting: ' .. k) end
end)

t.case('a % in drawn text is doubled (Ashita reads imgui text as a printf format)', function ()
    core.reset_values()
    local e = env(mocklib()); e.status = function () return { 'network title "100% up"' } end
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    ui.render(im, e)
    t.ok(has(im, 'wrapped', 'network title "100%% up"'), 'the status line, its % doubled')
    t.eq(ui.lit('5% of 10%'), '5%% of 10%%')
end)

t.case('tooltips: a sentence a line', function ()
    core.reset_values()
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    ui.render(im, env(mocklib()))
    local found = false
    for _, tx in ipairs(im.tips) do
        if (tx:find('Off: the game as it is without xihdui.', 1, true)) then
            found = true
            t.ok(tx:find('xihdui.\nYour settings', 1, true) ~= nil, 'the second sentence on its own line')
        end
    end
    t.ok(found, 'the on/off tooltip shown')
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
    im.clicks['Square Enix\'s##spacing'] = true
    im.clicks['Size##size'] = 1.33
    im.clicks['xihdui on##active'] = false
    ui.render(im, e)
    t.eq(core.values.spacing, 'sqex'); t.eq(core.values.size, '1.35', 'size snaps to 0.05 steps')
    t.eq(core.values.active, 'off'); t.eq(e.saves, 1, 'saved once, after the changes')
    t.ok(#lib.calls == 3, 'three DLL calls')
end)

t.case('switching back to font spacing remembers the last extra space', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local im = fake_imgui(); im.open_tabs['*'] = true
    im.clicks['Extra space##spacing'] = 3.1
    ui.render(im, e)
    t.eq(core.values.spacing, '3', 'quarter steps')
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['Square Enix\'s##spacing'] = true; ui.render(im, e)
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['The font\'s##spacing'] = true; ui.render(im, e)
    t.eq(core.values.spacing, '3')
end)

t.case('a slider being dragged is not saved until it is let go', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local im = fake_imgui(); im.open_tabs['*'] = true; im.active = true
    im.clicks['Size##size'] = 1.2
    ui.render(im, e)
    t.eq(core.values.size, '1.2', 'applied while dragging'); t.eq(e.saves, 0, 'not saved while dragging')
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['Size##size'] = 1.3; im.active = true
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
    local im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['Square Enix\'s look##xh_sqex'] = true
    ui.render(im, e)
    for k, v in pairs(core.preset_sqex) do t.eq(core.values[k], v, 'preset ' .. k) end
    im = fake_imgui(); im.open_tabs['*'] = true; im.clicks['xihdui\'s defaults##xh_defaults'] = true
    ui.render(im, e)
    for _, s in ipairs(core.settings) do t.eq(core.values[s.key], s.default, 'default ' .. s.key) end
end)

t.case('the UI scale: followed as it is dragged, saved once when let go', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local st = { w = 3840, h = 2160, now = 3.8, next = 3.8, live = true, lo = 1.25, hi = 5.4, file = 'C:\\boot\\xi.ini' }
    local live, saved, held = {}, {}, false
    e.uiscale_state = function () return st end
    e.uiscale_live = function (v) live[#live + 1] = v; st.now = v; return true end
    e.uiscale_save = function (v) saved[#saved + 1] = v; return 'saved' end
    local function go(v, hold)
        local im = fake_imgui(); im.open_tabs['*'] = true; im.IsItemActive = function () return hold end
        im.clicks['UI scale##uiscale'] = v
        ui.render(im, e); return im
    end
    local im = go(nil, false)
    t.ok(has(im, 'slider', 'UI scale##uiscale'), 'the live slider'); t.eq(#live, 0); t.eq(#saved, 0, 'nothing saved by drawing it')
    go(4.02, true); t.same(live, { 4 }, 'in steps of 0.05'); t.eq(#saved, 0, 'not saved while dragged')
    go(4.01, true); t.eq(#live, 1, 'the same step asked for once')
    go(4.31, true); t.same(live, { 4, 4.3 })
    go(nil, false); t.same(saved, { 4.3 }, 'saved when let go'); go(nil, false); t.eq(#saved, 1, 'once')
    st.start = 3.8
    local im2 = fake_imgui(); im2.open_tabs['*'] = true; im2.IsItemActive = function () return false end
    im2.clicks['Undo##uiscale'] = true
    ui.render(im2, e); t.eq(live[#live], 3.8, 'Undo'); t.eq(saved[#saved], 3.8, 'Undo saved')
    st.live = false
    local im3 = go(nil, false)
    t.ok(has(im3, 'slider', 'Next start##uiscale') and not has(im3, 'slider', 'UI scale##uiscale'), 'where it cannot change live: for the next start')
end)

t.case('Ashita windows: set once the slider is let go', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local st, sent = { loaded = true, now = 2.5 }, {}
    e.imgui_state = function () return st end
    e.imgui_set = function (n) sent[#sent + 1] = n; st.now = n end
    local function go(v, hold)
        local im = fake_imgui(); im.open_tabs['*'] = true; im.IsItemActive = function () return hold end
        im.clicks['Size##imguiscale'] = v
        ui.render(im, e); return im
    end
    go(nil, false); t.eq(#sent, 0, 'nothing set by drawing it')
    go(1.71, true); go(1.66, true); t.eq(#sent, 0, 'not while dragged')
    go(nil, false); t.same(sent, { 1.65 }, 'when let go'); go(nil, false); t.eq(#sent, 1, 'once')
    st.loaded = false
    t.ok(not has(go(nil, false), 'slider', 'Size##imguiscale'), 'no slider without imguiscale')
end)

t.case('Ashita windows: no section where the loader gives no imgui_state (VanaCore: imguiscale stays off)', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local function go() local im = fake_imgui(); im.open_tabs['*'] = true; ui.render(im, e); return im end
    e.imgui_state = function () return { loaded = true, now = 1.5 } end
    e.imgui_set = function () end
    local im = go()
    t.ok(has(im, 'head', 'Ashita windows') and has(im, 'slider', 'Size##imguiscale'), 'shown with imguiscale\'s state')
    e.imgui_state, e.imgui_set = nil, nil
    im = go()
    t.ok(not has(im, 'head', 'Ashita windows') and not has(im, 'slider', 'Size##imguiscale'), 'no heading, no slider')
    t.ok(has(im, 'head', 'UI scale'), 'the other sections still drawn')
end)

t.case('Ashita windows: System asks imguiscale for the system\'s scale', function ()
    core.reset_values()
    local e = env(mocklib()); ui.open[1] = true
    local asked = 0
    e.imgui_state = function () return { loaded = true, now = 1.65 } end
    e.imgui_set = function () end
    e.imgui_system = function () asked = asked + 1 end
    local function go(click)
        local im = fake_imgui(); im.open_tabs['*'] = true
        if (click) then im.clicks['System##imguiscale'] = true end
        ui.render(im, e); return im
    end
    t.ok(has(go(false), 'button', 'System##imguiscale'), 'the button beside the slider'); t.eq(asked, 0, 'nothing asked by drawing it')
    go(true); t.eq(asked, 1, 'asked once when clicked')
    e.imgui_system = nil
    t.ok(not has(go(false), 'button', 'System##imguiscale'), 'no button where the loader has none')
end)

t.case('the damage number preview: the number typed, drawn by the DLL', function ()
    core.reset_values()
    local im, e = fake_imgui(), env(mocklib())
    local asked
    e.preview = function (text, w, h) asked = text; return 1234 end
    im.open_tabs['*'] = true; ui.open[1] = true
    ui.render(im, e)
    t.eq(asked, '1234', 'the preview asked for the default number')
    local shown = false
    for _, d in ipairs(im.drawn) do if (d[1] == 'image' and d[2] == 1234) then shown = true end end
    t.ok(shown, 'its picture is drawn')
end)

local function label_of(im, kind, part)
    for _, d in ipairs(im.drawn) do if (d[1] == kind and d[2]:find(part, 1, true)) then return d[2] end end
end
local function render_all(e, clicks)
    local im = fake_imgui(); im.open_tabs['*'] = true; ui.open[1] = true
    for k, v in pairs(clicks or {}) do im.clicks[k] = v end
    ui.render(im, e)
    return im
end

t.case('sliders: the window animation speed stored as shown, the spacing as far as the command goes', function ()
    core.reset_values()
    local e = env(mocklib())
    local wl = label_of(render_all(e), 'slider', '##winspeed')
    render_all(e, { [wl] = 1.37 })
    t.eq(core.values.winspeed, '1.4', 'tenths, as it shows "1.4x"')
    core.set(nil, 'dmgspacing', '10')
    local im = render_all(e)
    local r = im.ranges and im.ranges['Extra space##dmgspacing']
    t.ok(r and r[1] == core.SPACING_MIN and r[2] == core.SPACING_MAX and r[2] >= 10, 'the slider reaches what /xh dmgspacing 10 set')
    core.reset_values()
end)

t.case('a Network title not taken: said why, not dropped silently', function ()
    core.reset_values(); ui.last = nil
    local e = env(mocklib())
    local im = render_all(e, { ['##nettitle'] = ('\195\132'):rep(3) .. 'bc' })
    t.eq(core.values.nettitle, 'game', 'not taken')
    t.ok((ui.last or ''):find('takes', 1, true), 'Last change says why: ' .. tostring(ui.last))
    t.ok(has(im, 'disabled', 'Not taken'), 'and under the field')
    core.reset_values(); ui.last = nil; ui.title_why = nil
end)

t.case('an error in a page: the window still ends every Begin, and says so', function ()
    core.reset_values(); ui.last = nil
    local e = env(mocklib())
    e.status = function () error('boom') end
    local ok = pcall(render_all, e)
    t.ok(ok, 'no error out of the window')
    local im = render_all(e)
    t.eq(im.begun, im.ended, 'Begin/End balanced')
    t.ok((ui.last or ''):find('boom', 1, true), 'Last change says what: ' .. tostring(ui.last))
    ui.last = nil
end)

t.done()
