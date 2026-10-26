--[[
* hdui_ui - the settings window (/hdui opens it). One tab per group of settings from hdui_core, each opening with a
* line on what it covers; every change is applied at once and saved. Drawn with Ashita's imgui binding; `imgui` is
* passed in so the window can be tested with a stand-in (tests\test_ui.lua).
--]]

local ui = {};

local SPACING_MIN, SPACING_MAX = -2.0, 8.0
local SIZE_MIN, SIZE_MAX = 0.5, 3.0
local DEPTH_MAX = 10.0

-- what each setting does, shown when the pointer rests on it
local TIPS = {
    enabled = 'Off: the game\'s own text, as if hdui were not loaded.',
    layout = 'Letters drawn again from HD fonts (the fonts Square Enix\'s text was made from).\nOff: the game\'s own letters and layout, only sharper.',
    canvas = 'Menus, the chat log, the party list and the map drawn at your screen\'s resolution instead of small and stretched.\nThe Menus tab needs this on.',
    size = 'Relative to the game\'s size. Text grows upward from its baseline.',
    dmgsize = 'Relative to the game\'s size. Numbers grow upward from their baseline.',
    smooth = 'Window frames, the compass, icons and buttons drawn smoothly at full resolution, as they looked when the game stretched its small menus.\nOff: every texel shows sharply, and with it the game\'s dithered shading.',
    nettext = 'The connection numbers in the Network window (top right): the percentage and the S and R counts.',
    netsize = 'Smaller keeps them inside the Network window and clear of its title. Numbers and arrows shrink together, centred in the window.',
    netarrows = 'The green glass arrows beside the connection numbers; a glint runs along them as data is sent.',
    netwindow = 'Off: the Network window is hidden and the Help window widened into its place.',
    cursorstyle = 'Crystal: the game\'s colours and see-through facets, with light along its ridges and edges and a glint at the tip.\nFaithful: the game\'s facets and opacity, nothing added.',
    wordspace = 'On: where the game runs two words together (a long button label squeezed to fit, "MasterLevels"; an area, "PortBastok"), a space before the capital that starts the second.\nExperimental: it goes by capitals alone, so it can split in odd places or miss a word ("CopytoClipboard" comes out "Copyto Clipboard").\nOff: as the game writes them.',
    netfade = 'On: the connection numbers and arrows show only while the Network window does, fading in and out with it.\nOff: as the game draws them (they stay when the window has gone).',
};
local SPACING_TIPS = {
    sqex = 'Each letter where the game puts it, drawn in HD.',
    font = 'The font\'s own letter widths and kerning, plus the extra space below.',
    extra = 'Space added between letters, in steps of a quarter. 0 is the font\'s own spacing; negative is tighter.',
};
-- what a spacing setting applies to, under its name
local SPACING_NOTES = {
    menuspacing = 'Names in the party list, numbers, the clock: text in the nameplate font.',
    labelspacing = 'STR, Blue Mage, button labels: text in the menu font. Labels stay in their buttons.',
    chatspacing = 'The chat log, the Help line, item lists and descriptions: text in the big font. With the font\'s spacing a line starts where the game starts it.',
};

-- widget state lives in tables (imgui writes into them); kept per setting between frames
local state = {};
local function cell(key, init)
    local c = state[key];
    if (c == nil) then c = { init }; state[key] = c; end
    return c;
end

ui.open = { false };

-- set through the core and remember the result for the status line; saved once nothing is being dragged (a slider
-- changes the setting every frame it moves, and hdui.cfg would be written as often)
local function set(env, key, value)
    local said = env.core.set(env.lib, key, value);
    if (said ~= nil) then
        ui.last = said;
        ui.dirty = true;
    end
end

local function tooltip(imgui, text)
    if (text ~= nil and imgui.IsItemHovered()) then imgui.SetTooltip(text); end
end

local function draw_onoff(imgui, env, s)
    local c = cell(s.key, false);
    c[1] = env.core.values[s.key] == 'on';
    if (imgui.Checkbox(s.label .. '##' .. s.key, c)) then set(env, s.key, c[1] and 'on' or 'off'); end
    tooltip(imgui, TIPS[s.key] or (s.words(env.core.values[s.key]):gsub('^%l', string.upper)));
end

-- a choice, drawn as radio buttons on a line: { { value, label, tip }, ... }; an entry with row = true starts a new line
local function draw_choice(imgui, env, s, choices)
    local v = env.core.values[s.key];
    imgui.Text(s.label);
    imgui.Indent(16);
    for i, c in ipairs(choices) do
        if (i > 1 and not c.row) then imgui.SameLine(); end
        if (imgui.RadioButton(c[2] .. '##' .. s.key, v == c[1])) then set(env, s.key, c[1]); end
        tooltip(imgui, c[3]);
    end
    imgui.Unindent(16);
end

local function draw_spacing(imgui, env, s)
    local v = env.core.values[s.key];
    imgui.Text(s.label);
    if (SPACING_NOTES[s.key] ~= nil and imgui.IsItemHovered()) then imgui.SetTooltip(SPACING_NOTES[s.key]); end
    imgui.Indent(16);
    if (imgui.RadioButton('Square Enix\'s spacing##' .. s.key, v == 'sqex')) then set(env, s.key, 'sqex'); end
    tooltip(imgui, SPACING_TIPS.sqex);
    imgui.SameLine();
    if (imgui.RadioButton('The font\'s spacing##' .. s.key, v ~= 'sqex')) then
        if (v == 'sqex') then set(env, s.key, tostring(state[s.key .. '#n'] and state[s.key .. '#n'][1] or tonumber(s.default) or s.extra or 1.5)); end
    end
    tooltip(imgui, SPACING_TIPS.font);
    if (env.core.values[s.key] ~= 'sqex') then
        local c = cell(s.key .. '#n', tonumber(s.default) or s.extra or 1.5);
        c[1] = tonumber(env.core.values[s.key]) or c[1];
        if (imgui.SliderFloat('Extra space##' .. s.key, c, SPACING_MIN, SPACING_MAX, '%.2f')) then
            c[1] = math.floor(c[1] * 4 + 0.5) / 4;      -- quarter steps
            set(env, s.key, tostring(c[1]));
        end
        tooltip(imgui, SPACING_TIPS.extra);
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
    tooltip(imgui, TIPS[s.key] or TIPS.size);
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
    tooltip(imgui, 'A name that sits just inside a wall still shows; a building or a character in front still hides it.\nDamage numbers stay in front of names.');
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
    draw_choice(imgui, env, s, {
        { 'game', 'Square Enix\'s', 'The game\'s own +, / and dash (tall, flat and long), redrawn in HD.' },
        { 'natural', 'The font\'s own', 'The font\'s +, / and dash (a square +). Colons, brackets and dashes beside numbers are drawn in the numbers\' font.' },
    });
end

local function draw_pills(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'even', 'Even', 'The button sits evenly on its shadow.' },
        { 'game', 'The game\'s', 'As the game draws it: the button is see-through, and its top 2 pixels, with no shadow under them, show as a lighter band.' },
    });
end


-- a height in pixels (the Nameplate plugin's): sent when the slider is let go, not on every step of a drag
local function draw_px(imgui, env, s)
    local c = cell(s.key, 72);
    if (not ui.px_editing or ui.px_editing ~= s.key) then c[1] = tonumber(env.core.values[s.key]) or 72; end
    local changed = imgui.SliderInt(s.label .. '##' .. s.key, c, 8, 200, '%d px');
    if (imgui.IsItemDeactivatedAfterEdit ~= nil) then
        if (changed) then ui.px_editing = s.key; end
        if (imgui.IsItemDeactivatedAfterEdit()) then ui.px_editing = nil; set(env, s.key, tostring(c[1])); end
    elseif (changed) then set(env, s.key, tostring(c[1])); end
    tooltip(imgui, TIPS[s.key] or 'The height in pixels the Nameplate plugin draws these at (it keeps them from stretching at 16:9).');
end

local function draw_helpscroll(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'revamped', 'Revamped', 'hdui scrolls the Help line itself: smoothly at any frame rate, only as far as its window needs (not at all if it fits), fading as it starts again. With the network window hidden, across the widened window.' },
        { 'classic', 'Classic', 'The game\'s own scroll, as the game draws it.' },
    });
end

local function draw_prompts(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'auto', 'Automatic', 'The controller button while you use a controller, the + while you use the keyboard: it changes as you switch.' },
        { 'controller', 'Controller', 'Always the controller button.' },
        { 'keyboard', 'Keyboard', 'Always the + (the game\'s).' },
    });
end
local function draw_promptstyle(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'xbox', 'Xbox', 'A, B, X, Y.' },
        { 'playstation', 'PlayStation', 'Cross, circle, square, triangle.' },
        { 'switch', 'Switch', 'B, A, Y, X (where they are on a Nintendo pad).' },
    });
end
local function draw_promptkey(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'keycap', 'Keycap', 'The keyboard\'s key for it, Numpad +, drawn as a key.' },
        { 'plain', 'Plain +', 'The game\'s +.' },
    });
end
local function draw_cursorstyle(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'crystal', 'Crystal', 'The game\'s colours and see-through facets, light along its ridges and edges, a glint at the tip.' },
        { 'faithful', 'Faithful', 'The game\'s facets and opacity, nothing added.' },
    });
end
local function draw_promptbutton(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'auto', 'As bound', 'The button bound to the window\'s options in the game\'s gamepad settings.' },
        { 'bottom', 'Bottom', 'The bottom face button (A, cross).', row = true },
        { 'right', 'Right', 'The right face button (B, circle).' },
        { 'left', 'Left', 'The left face button (X, square).' },
        { 'top', 'Top', 'The top face button (Y, triangle).' },
    });
end

local function draw_namemode(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'all', 'All', 'Every name.' },
        { 'hideself', 'All but mine', 'Every name but your own.' },
        { 'none', 'None', 'No names.' },
        { 'hidepc', 'No players', 'No players\' names (unless charmed).', row = true },
        { 'hidepcself', 'No players, nor mine', 'No players\' names (unless charmed), and never your own.' },
        { 'hidenpc', 'No NPCs', 'No NPCs\' or monsters\' names.', row = true },
        { 'hidenpcself', 'No NPCs, nor mine', 'No NPCs\' or monsters\' names, and never your own.' },
    });
end

-- a title: the game's, or any text typed in
local function draw_title(imgui, env, s)
    local v = env.core.values[s.key];
    local c = cell(s.key, '');
    if (not ui.title_editing) then c[1] = v == 'game' and '' or v; end
    imgui.Text(s.label);
    imgui.Indent(16);
    if (imgui.RadioButton('The game\'s (Network)##' .. s.key, v == 'game')) then set(env, s.key, 'game'); c[1] = ''; end
    imgui.SameLine();
    if (imgui.InputText('##' .. s.key, c, 32)) then
        ui.title_editing = true;
        set(env, s.key, c[1] ~= '' and c[1] or 'game');
    end
    if (imgui.IsItemDeactivated ~= nil and imgui.IsItemDeactivated()) then ui.title_editing = false; end
    tooltip(imgui, 'Any text of up to 31 letters, digits, punctuation and spaces (or /hdui nettitle <text>).');
    imgui.Unindent(16);
end

local draw = { pills = draw_pills, onoff = draw_onoff, spacing = draw_spacing, size = draw_size, depth = draw_depth, glyphs = draw_glyphs, title = draw_title, px = draw_px, namemode = draw_namemode, helpscroll = draw_helpscroll, prompts = draw_prompts, promptstyle = draw_promptstyle, promptbutton = draw_promptbutton, promptkey = draw_promptkey, cursorstyle = draw_cursorstyle };

-- env: { core = hdui_core, lib = the DLL (or nil), save = function, status = function returning lines, version }
function ui.render(imgui, env)
    if (not ui.open[1]) then return; end
    imgui.SetNextWindowSize({ 540, 0 }, ImGuiCond_FirstUseEver or 4);
    if (imgui.Begin(('hdui %s###hdui_settings'):format(env.version or ''), ui.open, ImGuiWindowFlags_NoCollapse or 0)) then
        if (imgui.BeginTabBar('##hdui_tabs', 0)) then
            for _, g in ipairs(env.core.groups) do
                if (imgui.BeginTabItem(g .. '##hdui_tab_' .. g, nil)) then
                    local note = env.core.group_notes and env.core.group_notes[g];
                    if (note ~= nil) then imgui.TextWrapped(note); imgui.Spacing(); end
                    if (env.core.canvas_groups and env.core.canvas_groups[g] and env.core.values.canvas ~= 'on') then
                        imgui.TextDisabled('These take effect with "Menus at full resolution" on (General).');
                        imgui.Spacing();
                    end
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
            ui.last = 'Square Enix\'s look, in HD.';
            ui.dirty = true;
        end
        tooltip(imgui, 'The original look, in HD: Square Enix\'s spacing and symbols everywhere, the game\'s sizes,\nnames hidden by walls.');
        imgui.SameLine();
        if (imgui.Button('Defaults##hdui_defaults', { 0, 0 })) then
            env.core.reset_values();
            env.core.apply_all(env.lib, true);
            ui.last = 'Back to hdui\'s defaults.';
            ui.dirty = true;
        end
        tooltip(imgui, 'hdui\'s own look: the font\'s spacing for names and damage numbers, Square Enix\'s for menus,\nnames readable near walls.');
        if (ui.last ~= nil) then imgui.TextWrapped(ui.last); end
        if (env.status ~= nil) then
            for _, line in ipairs(env.status()) do imgui.TextDisabled(line); end
        end
    end
    imgui.End();
    if (ui.dirty and not (imgui.IsAnyItemActive ~= nil and imgui.IsAnyItemActive())) then
        env.save();
        ui.dirty = false;
    end
end

return ui;
