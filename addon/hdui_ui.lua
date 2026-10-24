--[[
* hdui_ui - the settings window (/hdui opens it). One tab per group of settings from hdui_core; every change is
* applied at once and saved. Drawn with Ashita's imgui binding; `imgui` is passed in so the window can be tested
* with a stand-in (tests\test_ui.lua).
--]]

local ui = {};

local SPACING_MIN, SPACING_MAX = -2.0, 8.0
local SIZE_MIN, SIZE_MAX = 0.5, 3.0
local DEPTH_MAX = 10.0

-- widget state lives in tables (imgui writes into them); kept per setting between frames
local state = {};
local function cell(key, init)
    local c = state[key];
    if (c == nil) then c = { init }; state[key] = c; end
    return c;
end

ui.open = { false };

-- set through the core, remember the result for the status line, and save
local function set(env, key, value)
    local said = env.core.set(env.lib, key, value);
    if (said ~= nil) then
        ui.last = said;
        env.save();
    end
end

local function tooltip(imgui, text)
    if (imgui.IsItemHovered()) then imgui.SetTooltip(text); end
end

local function draw_onoff(imgui, env, s)
    local c = cell(s.key, false);
    c[1] = env.core.values[s.key] == 'on';
    if (imgui.Checkbox(s.label .. '##' .. s.key, c)) then set(env, s.key, c[1] and 'on' or 'off'); end
    tooltip(imgui, (s.words(env.core.values[s.key]):gsub('^%l', string.upper)));
end

local function draw_spacing(imgui, env, s)
    local v = env.core.values[s.key];
    imgui.Text(s.label);
    imgui.Indent(16);
    if (imgui.RadioButton('Square Enix\'s spacing##' .. s.key, v == 'sqex')) then set(env, s.key, 'sqex'); end
    tooltip(imgui, 'Each letter where the game puts it, drawn in HD.');
    imgui.SameLine();
    if (imgui.RadioButton('The font\'s spacing##' .. s.key, v ~= 'sqex')) then
        if (v == 'sqex') then set(env, s.key, tostring(state[s.key .. '#n'] and state[s.key .. '#n'][1] or 1.5)); end
    end
    tooltip(imgui, 'The font\'s own letter widths and kerning, plus the extra space below.');
    if (env.core.values[s.key] ~= 'sqex') then
        local c = cell(s.key .. '#n', 1.5);
        c[1] = tonumber(env.core.values[s.key]) or c[1];
        if (imgui.SliderFloat('Extra space##' .. s.key, c, SPACING_MIN, SPACING_MAX, '%.2f')) then
            c[1] = math.floor(c[1] * 4 + 0.5) / 4;      -- quarter steps
            set(env, s.key, tostring(c[1]));
        end
        tooltip(imgui, 'Space added after every letter, in the font sheet\'s pixels (0 = the font\'s own spacing).');
    end
    imgui.Unindent(16);
end

local function draw_size(imgui, env, s)
    local c = cell(s.key, 1.0);
    c[1] = tonumber(env.core.values[s.key]) or 1.0;
    if (imgui.SliderFloat(s.label .. '##' .. s.key, c, SIZE_MIN, SIZE_MAX, '%.2fx')) then
        c[1] = math.floor(c[1] * 20 + 0.5) / 20;
        set(env, s.key, tostring(c[1]));
    end
    tooltip(imgui, 'Relative to the game\'s size. Text grows upward from its baseline.');
end

local function draw_depth(imgui, env, s)
    local v = env.core.values[s.key];
    imgui.Text(s.label);
    imgui.Indent(16);
    if (imgui.RadioButton('Hidden by walls##' .. s.key, v == 'off')) then set(env, s.key, 'off'); end
    tooltip(imgui, 'As in the game.');
    imgui.SameLine();
    local nudge = v ~= 'off' and v ~= 'all';
    if (imgui.RadioButton('Readable near walls##' .. s.key, nudge)) then
        if (not nudge) then set(env, s.key, tostring(state[s.key .. '#n'] and state[s.key .. '#n'][1] or 2)); end
    end
    tooltip(imgui, 'A name that sits just inside a wall still shows; a building or a character in front still hides it.');
    imgui.SameLine();
    if (imgui.RadioButton('Over everything##' .. s.key, v == 'all')) then set(env, s.key, 'all'); end
    tooltip(imgui, 'Names are never hidden, even through buildings.');
    if (nudge) then
        local c = cell(s.key .. '#n', 2.0);
        c[1] = tonumber(v) or c[1];
        if (imgui.SliderFloat('Yalms##' .. s.key, c, 0.0, DEPTH_MAX, '%.1f')) then
            c[1] = math.floor(c[1] * 10 + 0.5) / 10;
            set(env, s.key, tostring(c[1]));
        end
        tooltip(imgui, 'How far inside a wall a name may be and still show.');
    end
    imgui.Unindent(16);
end

local function draw_glyphs(imgui, env, s)
    local v = env.core.values[s.key];
    imgui.Text(s.label);
    imgui.Indent(16);
    if (imgui.RadioButton('Square Enix\'s##' .. s.key, v == 'game')) then set(env, s.key, 'game'); end
    tooltip(imgui, 'The game\'s own letter shapes (the tall, narrow +), redrawn in HD.');
    imgui.SameLine();
    if (imgui.RadioButton('Natural##' .. s.key, v == 'natural')) then set(env, s.key, 'natural'); end
    tooltip(imgui, 'The font\'s own shapes: a square +, and brackets, dashes and colons that match the numbers beside them.');
    imgui.Unindent(16);
end

local draw = { onoff = draw_onoff, spacing = draw_spacing, size = draw_size, depth = draw_depth, glyphs = draw_glyphs };

-- env: { core = hdui_core, lib = the DLL (or nil), save = function, status = function returning lines, version }
function ui.render(imgui, env)
    if (not ui.open[1]) then return; end
    imgui.SetNextWindowSize({ 520, 0 }, ImGuiCond_FirstUseEver or 4);
    if (imgui.Begin(('hdui %s###hdui_settings'):format(env.version or ''), ui.open, ImGuiWindowFlags_NoCollapse or 0)) then
        if (imgui.BeginTabBar('##hdui_tabs', 0)) then
            for _, g in ipairs(env.core.groups) do
                if (imgui.BeginTabItem(g .. '##hdui_tab_' .. g, nil)) then
                    for _, s in ipairs(env.core.settings) do
                        if (s.group == g and draw[s.kind] ~= nil) then
                            draw[s.kind](imgui, env, s);
                            imgui.Spacing();
                        end
                    end
                    imgui.EndTabItem();
                end
            end
            imgui.EndTabBar();
        end
        imgui.Separator();
        if (imgui.Button('Square Enix\'s look##hdui_sqex', { 0, 0 })) then
            for k, v in pairs(env.core.preset_sqex) do env.core.set(env.lib, k, v); end
            ui.last = 'Square Enix\'s spacing and sizes, in HD.';
            env.save();
        end
        tooltip(imgui, 'Their spacing everywhere, the game\'s sizes, names hidden by walls: the original look, in HD.');
        imgui.SameLine();
        if (imgui.Button('Defaults##hdui_defaults', { 0, 0 })) then
            env.core.reset_values();
            env.core.apply_all(env.lib);
            ui.last = 'Back to hdui\'s defaults.';
            env.save();
        end
        tooltip(imgui, 'The font\'s spacing for names and damage numbers, Square Enix\'s for menus.');
        if (ui.last ~= nil) then imgui.TextWrapped(ui.last); end
        if (env.status ~= nil) then
            for _, line in ipairs(env.status()) do imgui.TextDisabled(line); end
        end
    end
    imgui.End();
end

return ui;
