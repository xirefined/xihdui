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
    active = 'Off: the game exactly as it is without hdui.',
    size = '1 is the game\'s size.',
    dmgsize = '1 is the game\'s size.',
    nettext = 'The % and S/R numbers in the Network window.',
    netsize = 'Numbers and arrows shrink together.',
    netarrows = 'The green arrows beside the numbers.',
    netwindow = 'Off: hidden; the Help window takes its place.',
    wordspace = '"MasterLevels" becomes "Master Levels". Can misfire.',
    netfade = 'Hide the numbers while the window is hidden.',
};
local SPACING_TIPS = {
    sqex = 'Letters where the game puts them.',
    font = 'The font\'s own widths and kerning.',
    extra = 'Space between letters; 0 is the font\'s own.',
};
-- what a spacing setting applies to, under its name
local SPACING_NOTES = {
    menuspacing = 'Party names, numbers, the clock.',
    labelspacing = 'Labels and buttons (STR, Blue Mage).',
    chatspacing = 'Chat log, Help line, item text.',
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
    tooltip(imgui, TIPS[s.key]);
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
    tooltip(imgui, 'Shows names just inside a wall.');
    imgui.SameLine();
    if (imgui.RadioButton('Over everything##' .. s.key, v == 'all')) then set(env, s.key, 'all'); end
    tooltip(imgui, 'Never hidden, even by buildings.');
    if (nudge) then
        local c = cell(s.key .. '#n', 2.0);
        c[1] = tonumber(v) or c[1];
        if (imgui.SliderFloat('Yalms##' .. s.key, c, 0.0, DEPTH_MAX, '%.1f')) then
            c[1] = math.floor(c[1] * 10 + 0.5) / 10;
            set(env, s.key, tostring(c[1]));
        end
        tooltip(imgui, 'How deep in a wall a name still shows.');
    end
    imgui.Unindent(16);
end

local function draw_glyphs(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'game', 'Square Enix\'s', 'Tall +, flat /, long dash.' },
        { 'natural', 'The font\'s own', 'The font\'s own symbols, like a square +.' },
    });
end

local function draw_pills(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'even', 'Even', 'The button sits evenly on its shadow.' },
        { 'game', 'The game\'s', 'A lighter band along the top, as in the game.' },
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
    tooltip(imgui, TIPS[s.key] or 'Set by the Nameplate plugin (needs it loaded).');
end

local function draw_winspeed(imgui, env, s)
    local c = cell(s.key, 1.0);
    c[1] = tonumber(env.core.values[s.key]) or 1.0;
    if (imgui.SliderFloat(s.label .. '##' .. s.key, c, env.core.WINSPEED_MIN, env.core.WINSPEED_MAX, '%.1fx')) then
        set(env, s.key, tostring(c[1]));
    end
    tooltip(imgui, TIPS[s.key] or '1x is the game\'s speed. Ctrl+click to type one.');
end

local function draw_helpscroll(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'revamped', 'Revamped', 'Smooth, and only as far as the line needs.' },
        { 'classic', 'Classic' },
    });
end

local function draw_prompts(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'auto', 'Automatic', 'Follows whichever you used last.' },
        { 'controller', 'Controller' },
        { 'keyboard', 'Keyboard' },
    });
end
local function draw_promptstyle(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'xbox', 'Xbox', 'A, B, X, Y.' },
        { 'playstation', 'PlayStation', 'Cross, circle, square, triangle.' },
        { 'switch', 'Switch', 'B, A, Y, X.' },
    });
end
local function draw_promptkey(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'keycap', 'Keycap', 'Numpad +, drawn as a key.' },
        { 'plain', 'Plain +' },
    });
end
local function draw_cursorstyle(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'crystal', 'Crystal', 'Light on its ridges, a glint at the tip.' },
        { 'faithful', 'Faithful', 'The game\'s cursor, nothing added.' },
    });
end
local function draw_promptbutton(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'auto', 'As bound', 'The button bound in the game\'s pad settings.' },
        { 'bottom', 'Bottom', 'A / Cross.', row = true },
        { 'right', 'Right', 'B / Circle.' },
        { 'left', 'Left', 'X / Square.' },
        { 'top', 'Top', 'Y / Triangle.' },
    });
end

local function draw_namemode(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'all', 'All' },
        { 'hideself', 'All but mine' },
        { 'none', 'None' },
        { 'hidepc', 'No players', 'Charmed players still show.', row = true },
        { 'hidepcself', 'No players, nor mine', 'Charmed players still show.' },
        { 'hidenpc', 'No NPCs', row = true },
        { 'hidenpcself', 'No NPCs, nor mine' },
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
    tooltip(imgui, 'Up to 31 characters.');
    imgui.Unindent(16);
end

local draw = { pills = draw_pills, onoff = draw_onoff, spacing = draw_spacing, size = draw_size, depth = draw_depth, glyphs = draw_glyphs, title = draw_title, px = draw_px, namemode = draw_namemode, helpscroll = draw_helpscroll, winspeed = draw_winspeed, prompts = draw_prompts, promptstyle = draw_promptstyle, promptbutton = draw_promptbutton, promptkey = draw_promptkey, cursorstyle = draw_cursorstyle };

-- a group's settings in the order the window shows them (core.order, else the table's)
local function ordered(core, g)
    local out = {};
    if (core.order ~= nil and core.order[g] ~= nil) then
        for _, k in ipairs(core.order[g]) do if (core.by_key[k] ~= nil) then out[#out + 1] = core.by_key[k]; end end
    else
        for _, s in ipairs(core.settings) do if (s.group == g) then out[#out + 1] = s; end end
    end
    return out;
end

-- env: { core = hdui_core, lib = the DLL (or nil), save = function, status = function returning lines, version,
-- nameplate = function: whether the Nameplate plugin is loaded (nil: taken as loaded) }
function ui.render(imgui, env)
    if (not ui.open[1]) then return; end
    imgui.SetNextWindowSize({ 540, 0 }, ImGuiCond_FirstUseEver or 4);
    if (imgui.Begin(('hdui %s###hdui_settings'):format(env.version or ''), ui.open, ImGuiWindowFlags_NoCollapse or 0)) then
        if (imgui.BeginTabBar('##hdui_tabs', 0)) then
            for _, g in ipairs(env.core.groups) do
                if (imgui.BeginTabItem(g .. '##hdui_tab_' .. g, nil)) then
                    local note = env.core.group_notes and env.core.group_notes[g];
                    if (note ~= nil) then imgui.TextWrapped(note); imgui.Spacing(); end
                    -- why some settings are greyed out, in one line
                    local np = env.nameplate == nil or env.nameplate();
                    local why;
                    if (g ~= 'General' and env.core.values.active ~= 'on') then why = 'hdui is off (General).';
                    else
                        local plug = false;
                        for _, s in ipairs(env.core.settings) do
                            if (s.group == g and env.core.needs_nameplate[s.key]) then plug = true; end
                        end
                        if (plug and not np) then why = 'Nameplate settings need the Nameplate plugin.'; end
                    end
                    if (why ~= nil) then imgui.TextDisabled(why); imgui.Spacing(); end
                    for _, s in ipairs(ordered(env.core, g)) do
                        if (draw[s.kind] ~= nil) then
                            local off = not env.core.usable(s.key, np);
                            if (off and imgui.BeginDisabled ~= nil) then imgui.BeginDisabled(true); end
                            draw[s.kind](imgui, env, s);
                            if (off and imgui.EndDisabled ~= nil) then imgui.EndDisabled(); end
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
        tooltip(imgui, 'The game\'s spacing, symbols and sizes, in HD.');
        imgui.SameLine();
        if (imgui.Button('Defaults##hdui_defaults', { 0, 0 })) then
            env.core.reset_values();
            env.core.apply_all(env.lib, true);
            ui.last = 'Back to hdui\'s defaults.';
            ui.dirty = true;
        end
        tooltip(imgui, 'Reset every setting to hdui\'s default.');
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
