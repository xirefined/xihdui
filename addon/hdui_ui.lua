--[[
* hdui_ui - the settings window (/hdui opens it), in tabs: General (on or off, presets), Names (names, near walls,
* damage numbers, the Nameplate plugin's), Text (letter spacing, symbols, words), Menus (look, motion), Button hints,
* Network, Status. Each tab has titled sections (ui.TABS) and a line on what it covers; every setting has a short
* tooltip, a sentence a line. Changes apply at once and are saved. Drawn with Ashita's imgui binding; `imgui` is
* passed in so the window can be tested with a stand-in (tests\test_ui.lua). Laid out and worded as
* minimapnative's window is (/mmn), so the two read alike.
--]]

local ui = {};

local SPACING_MIN, SPACING_MAX = -2.0, 8.0
local SIZE_MIN, SIZE_MAX = 0.5, 3.0
local DEPTH_MAX = 10.0
local W = 210                                    -- (sliders' width)
local HEAD = { 0.95, 0.80, 0.45, 1.0 }           -- (sections' titles: the game's gold)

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

-- a hovered item's tooltip: each sentence on a line of its own, wrapped at about 24 characters' widths
local function tip(imgui, t)
    if (t == nil or not imgui.IsItemHovered()) then return; end
    local fs = imgui.GetFontSize and imgui.GetFontSize();
    imgui.BeginTooltip();
    imgui.PushTextWrapPos((type(fs) == 'number' and fs or 13) * 24);
    imgui.TextUnformatted((t:gsub('([%.%?!]) +([%u%d"])', '%1\n%2')));   -- (a sentence ends, the next begins)
    imgui.PopTextWrapPos();
    imgui.EndTooltip();
end
ui.tip = tip;
-- Ashita's Text, TextWrapped, TextDisabled and TextColored read their text as a printf format: a bare % (in a status
-- line, say, from a title you typed) would crash the game. Every such text goes through lit() first.
local function lit(t) return (tostring(t):gsub('%%', '%%%%')); end
ui.lit = lit;
local function head(imgui, name) imgui.Spacing(); imgui.TextColored(HEAD, lit(name)); imgui.Separator(); imgui.Spacing(); end
local function note(imgui, t) imgui.PushTextWrapPos(0); imgui.TextDisabled(lit(t)); imgui.PopTextWrapPos(); end

-- what each setting does (keyed by setting), shown when the pointer rests on it
local TIPS = {
    active = 'Off: the game as it is without hdui. Your settings are kept for when it is on again.',
    size = '1: the game\'s size.',
    dmgsize = '1: the game\'s size.',
    netsize = 'The numbers and the arrows together. 1: the game\'s size.',
    namepx = 'In pixels, sent when you let go of the slider.',
    dmgpx = 'In pixels, sent when you let go of the slider.',
    stars = 'The stars by a name for job mastery.',
    wordspace = 'A space where the game ran two words together, such as MasterLevels. It can also split words that should stay whole.',
    winspeed = 'How fast windows grow open and shrink closed, with the game\'s Window Effect on (Config). 1x: the game\'s speed. Ctrl+click to type one.',
    netwindow = 'Off: hidden, and the Help window widens into its place.',
    macronames = 'The game cuts a long macro name to fit its button. On: the whole name, read from your macro files, narrowed to fit.',
    nettext = 'The % and the S and R numbers.',
    netarrows = 'The green arrows beside the numbers.',
    netfade = 'Shown only while the window is, fading with it. Off: always shown, as in the game.',
};
-- what a letter-spacing setting covers (its label's tooltip)
local SPACING_TIPS = {
    spacing = 'The names over characters.',
    dmgspacing = 'The numbers that pop up in battle.',
    menuspacing = 'Party names, numbers and the clock.',
    labelspacing = 'Labels and buttons, such as STR or Blue Mage.',
    chatspacing = 'The chat log, the Help line and item text.',
    sqex = 'Letters where the game puts them.',
    font = 'The font\'s own widths and kerning.',
    extra = 'Room between letters. 0: the font\'s own.',
};

local function draw_onoff(imgui, env, s)
    local c = cell(s.key, false);
    c[1] = env.core.values[s.key] == 'on';
    if (imgui.Checkbox(s.label .. '##' .. s.key, c)) then set(env, s.key, c[1] and 'on' or 'off'); end
    tip(imgui, TIPS[s.key]);
end

-- a choice, drawn as radio buttons on a line: { { value, label, tip }, ... }; an entry with row = true starts a new line
local function draw_choice(imgui, env, s, choices)
    local v = env.core.values[s.key];
    imgui.Text(lit(s.label));
    tip(imgui, TIPS[s.key]);
    imgui.Indent(16);
    for i, c in ipairs(choices) do
        if (i > 1 and not c.row) then imgui.SameLine(); end
        if (imgui.RadioButton(c[2] .. '##' .. s.key, v == c[1])) then set(env, s.key, c[1]); end
        tip(imgui, c[3]);
    end
    imgui.Unindent(16);
end

local function fslider(imgui, label, c, lo, hi, fmt)
    imgui.PushItemWidth(W);
    local ch = imgui.SliderFloat(label, c, lo, hi, fmt);
    imgui.PopItemWidth();
    return ch;
end

local function draw_spacing(imgui, env, s)
    local v = env.core.values[s.key];
    imgui.Text(lit(s.label));
    tip(imgui, SPACING_TIPS[s.key]);
    imgui.Indent(16);
    if (imgui.RadioButton('Square Enix\'s##' .. s.key, v == 'sqex')) then set(env, s.key, 'sqex'); end
    tip(imgui, SPACING_TIPS.sqex);
    imgui.SameLine();
    if (imgui.RadioButton('The font\'s##' .. s.key, v ~= 'sqex')) then
        if (v == 'sqex') then set(env, s.key, tostring(state[s.key .. '#n'] and state[s.key .. '#n'][1] or tonumber(s.default) or s.extra or 1.5)); end
    end
    tip(imgui, SPACING_TIPS.font);
    if (env.core.values[s.key] ~= 'sqex') then
        local c = cell(s.key .. '#n', tonumber(s.default) or s.extra or 1.5);
        c[1] = tonumber(env.core.values[s.key]) or c[1];
        if (fslider(imgui, 'Extra space##' .. s.key, c, SPACING_MIN, SPACING_MAX, '%.2f')) then
            c[1] = math.floor(c[1] * 4 + 0.5) / 4;      -- quarter steps
            set(env, s.key, tostring(c[1]));
        end
        tip(imgui, SPACING_TIPS.extra);
    end
    imgui.Unindent(16);
end

local function draw_size(imgui, env, s)
    local c = cell(s.key, 1.0);
    c[1] = tonumber(env.core.values[s.key]) or 1.0;
    if (fslider(imgui, s.label .. '##' .. s.key, c, SIZE_MIN, SIZE_MAX, '%.2fx')) then
        c[1] = math.floor(c[1] * 20 + 0.5) / 20;
        set(env, s.key, tostring(c[1]));
    end
    tip(imgui, TIPS[s.key] or TIPS.size);
end

local function draw_depth(imgui, env, s)
    local v = env.core.values[s.key];
    if (imgui.RadioButton('Hidden by walls##' .. s.key, v == 'off')) then set(env, s.key, 'off'); end
    tip(imgui, 'As in the game.');
    imgui.SameLine();
    local nudge = v ~= 'off' and v ~= 'all';
    if (imgui.RadioButton('Readable near walls##' .. s.key, nudge)) then
        if (not nudge) then set(env, s.key, tostring(state[s.key .. '#n'] and state[s.key .. '#n'][1] or 2)); end
    end
    tip(imgui, 'A name just inside a wall still shows.');
    imgui.SameLine();
    if (imgui.RadioButton('Over everything##' .. s.key, v == 'all')) then set(env, s.key, 'all'); end
    tip(imgui, 'Never hidden, even by buildings.');
    if (nudge) then
        local c = cell(s.key .. '#n', 2.0);
        c[1] = tonumber(v) or c[1];
        if (fslider(imgui, 'How far in##' .. s.key, c, 0.0, DEPTH_MAX, '%.1f yalms')) then
            c[1] = math.floor(c[1] * 10 + 0.5) / 10;
            set(env, s.key, tostring(c[1]));
        end
        tip(imgui, 'How deep inside a wall a name still shows.');
    end
end

local function draw_glyphs(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'game', 'Square Enix\'s', 'A tall +, a flat / and a long dash.' },
        { 'natural', 'The font\'s own', 'The font\'s own symbols, such as a square +.' },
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
    imgui.PushItemWidth(W);
    local changed = imgui.SliderInt(s.label .. '##' .. s.key, c, 8, 200, '%d px');
    imgui.PopItemWidth();
    if (imgui.IsItemDeactivatedAfterEdit ~= nil) then
        if (changed) then ui.px_editing = s.key; end
        if (imgui.IsItemDeactivatedAfterEdit()) then ui.px_editing = nil; set(env, s.key, tostring(c[1])); end
    elseif (changed) then set(env, s.key, tostring(c[1])); end
    tip(imgui, TIPS[s.key]);
end

local function draw_winspeed(imgui, env, s)
    local c = cell(s.key, 1.0);
    c[1] = tonumber(env.core.values[s.key]) or 1.0;
    if (fslider(imgui, s.label .. '##' .. s.key, c, env.core.WINSPEED_MIN, env.core.WINSPEED_MAX, '%.1fx')) then
        set(env, s.key, tostring(c[1]));
    end
    tip(imgui, TIPS[s.key]);
end

local function draw_helpscroll(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'revamped', 'Revamped', 'Smooth, and only as far as the line needs.' },
        { 'classic', 'Classic', 'The game\'s own scroll.' },
    });
end

local function draw_prompts(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'auto', 'Automatic', 'Whichever you used last.' },
        { 'controller', 'Controller', 'Always the controller\'s button.' },
        { 'keyboard', 'Keyboard', 'Always the keyboard\'s key.' },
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
        { 'keycap', 'Keycap', 'The Numpad + key, drawn as a key.' },
        { 'plain', 'Plain +', 'The game\'s plain +.' },
    });
end
local function draw_cursorstyle(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'crystal', 'Crystal', 'Light on its ridges and a glint at its tip.' },
        { 'faithful', 'Faithful', 'The game\'s cursor, nothing added.' },
    });
end
local function draw_barstyle(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'glass', 'Glass', 'The bars and scroll bars in a glass tube, as the game\'s bars.' },
        { 'clean', 'Clean', 'The bar the tube\'s whole height, nothing round it.' },
    });
end
local function draw_promptbutton(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'auto', 'As bound', 'The button bound in the game\'s gamepad settings.' },
        { 'bottom', 'Bottom', 'A or Cross.', row = true },
        { 'right', 'Right', 'B or Circle.' },
        { 'left', 'Left', 'X or Square.' },
        { 'top', 'Top', 'Y or Triangle.' },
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
    imgui.Text(lit(s.label));
    imgui.Indent(16);
    if (imgui.RadioButton('The game\'s (Network)##' .. s.key, v == 'game')) then set(env, s.key, 'game'); c[1] = ''; end
    tip(imgui, 'The game\'s own title.');
    imgui.SameLine();
    imgui.PushItemWidth(W - 40);
    if (imgui.InputText('##' .. s.key, c, 32)) then
        ui.title_editing = true;
        set(env, s.key, c[1] ~= '' and c[1] or 'game');
    end
    imgui.PopItemWidth();
    if (imgui.IsItemDeactivated ~= nil and imgui.IsItemDeactivated()) then ui.title_editing = false; end
    tip(imgui, 'Your own title, up to 31 characters. Empty: the game\'s.');
    imgui.Unindent(16);
end

local draw = { pills = draw_pills, onoff = draw_onoff, spacing = draw_spacing, size = draw_size, depth = draw_depth, glyphs = draw_glyphs, title = draw_title, px = draw_px, namemode = draw_namemode, helpscroll = draw_helpscroll, winspeed = draw_winspeed, prompts = draw_prompts, promptstyle = draw_promptstyle, promptbutton = draw_promptbutton, promptkey = draw_promptkey, cursorstyle = draw_cursorstyle, barstyle = draw_barstyle };

-- The window's tabs, each with a line on what it covers and its sections; a section lists its settings as
-- { key, label } (the label as the window shows it there; the core's, fuller, is for the chat log). `nameplate`:
-- the section's settings are the Nameplate plugin's.
ui.TABS = {
    { name = 'General', note = 'Changes apply at once and are saved.', sections = {
        { title = 'hdui', keys = { { 'active', 'hdui on' } } },
        { title = 'Presets', presets = true },
    } },
    { name = 'Names', note = 'The names over characters, and the numbers that pop up in battle.', sections = {
        { title = 'Names', keys = { { 'size', 'Size' }, { 'spacing', 'Letter spacing' } } },
        { title = 'Near walls', keys = { { 'top', 'Near walls' } } },
        { title = 'Damage numbers', keys = { { 'dmgsize', 'Size' }, { 'dmgspacing', 'Letter spacing' } } },
        { title = 'Nameplate plugin', nameplate = true, note = 'The Nameplate plugin\'s own settings, set from here.',
          keys = { { 'namemode', 'Names shown' }, { 'namepx', 'Name height' }, { 'dmgpx', 'Damage number height' }, { 'stars', 'Job mastery stars' } } },
    } },
    { name = 'Text', note = 'The letters in menus, the chat log and the Help line.', sections = {
        { title = 'Letter spacing', keys = { { 'menuspacing', 'Names and numbers' }, { 'labelspacing', 'Labels and buttons' },
                                             { 'chatspacing', 'Chat log and Help line' } } },
        { title = 'Symbols', keys = { { 'glyphs', 'Symbols' } } },
        { title = 'Words', keys = { { 'wordspace', 'Split run-together words (experimental)' } } },
    } },
    { name = 'Menus', note = 'Menus, the party list, status windows and the map.', sections = {
        { title = 'Look', keys = { { 'cursorstyle', 'Menu cursor' }, { 'barstyle', 'HP/MP bars' }, { 'pills', 'Button shading' } } },
        { title = 'Motion', keys = { { 'winspeed', 'Window animation speed' }, { 'helpscroll', 'Help line scroll' } } },
        { title = 'Macro palette', keys = { { 'macronames', 'Full macro names' } } },
    } },
    { name = 'Button hints', note = 'The button shown for a hint\'s "+", such as "+ : Sort".', sections = {
        { title = 'Which to show', keys = { { 'prompts', 'Show' } } },
        { title = 'Controller', keys = { { 'promptstyle', 'Style' }, { 'promptbutton', 'Button' } } },
        { title = 'Keyboard', keys = { { 'promptkey', 'Key' } } },
    } },
    { name = 'Network', note = 'The Network window at the top right.', sections = {
        { title = 'Window', keys = { { 'netwindow', 'Show the Network window' }, { 'nettitle', 'Title' } } },
        { title = 'Numbers and arrows', keys = { { 'nettext', 'Numbers' }, { 'netarrows', 'Arrows' }, { 'netsize', 'Size' },
                                                 { 'netfade', 'Fade with the window' } } },
    } },
    { name = 'Status', status = true, note = 'What hdui is doing now.' },
};

-- a setting drawn under its window label (the core's own table untouched)
local function labelled(s, label) return setmetatable({ label = label or s.label }, { __index = s }); end

local function draw_presets(imgui, env)
    if (imgui.Button('Square Enix\'s look##hdui_sqex', { 0, 0 })) then
        for k, v in pairs(env.core.preset_sqex) do env.core.set(env.lib, k, v); end
        ui.last = 'Square Enix\'s look, in HD.';
        ui.dirty = true;
    end
    tip(imgui, 'The game\'s spacing, symbols and sizes, and names hidden by walls. In HD.');
    imgui.SameLine();
    if (imgui.Button('hdui\'s defaults##hdui_defaults', { 0, 0 })) then
        env.core.reset_values();
        env.core.apply_all(env.lib, true);
        ui.last = 'Back to hdui\'s defaults.';
        ui.dirty = true;
    end
    tip(imgui, 'Every setting back to hdui\'s default.');
end

local function draw_tab(imgui, env, tb)
    note(imgui, tb.note);
    local core = env.core;
    local np = env.nameplate == nil or env.nameplate();
    if (tb.name ~= 'General' and not tb.status and core.values.active ~= 'on') then note(imgui, 'hdui is off (General): these wait until it is on.'); end
    if (tb.status) then
        head(imgui, 'Now');
        if (env.status ~= nil) then for _, line in ipairs(env.status()) do imgui.TextWrapped(lit(line)); end end
        head(imgui, 'Last change');
        note(imgui, ui.last or 'Nothing changed yet.');
        return;
    end
    for _, sec in ipairs(tb.sections) do
        head(imgui, sec.title);
        if (sec.presets) then draw_presets(imgui, env);
        else
            if (sec.nameplate and not np) then note(imgui, 'Needs the Nameplate plugin (/load nameplate).');
            elseif (sec.note) then note(imgui, sec.note); end
            for _, k in ipairs(sec.keys) do
                local s = core.by_key[k[1]];
                if (s ~= nil and draw[s.kind] ~= nil) then
                    local off = not core.usable(s.key, np);
                    if (off and imgui.BeginDisabled ~= nil) then imgui.BeginDisabled(true); end
                    draw[s.kind](imgui, env, labelled(s, k[2]));
                    if (off and imgui.EndDisabled ~= nil) then imgui.EndDisabled(); end
                end
            end
        end
    end
end

-- env: { core = hdui_core, lib = the DLL (or nil), save = function, status = function returning lines, version,
-- nameplate = function: whether the Nameplate plugin is loaded (nil: taken as loaded) }
function ui.render(imgui, env)
    if (not ui.open[1]) then return; end
    imgui.SetNextWindowSize({ 470, 560 }, ImGuiCond_FirstUseEver or 4);
    if (imgui.Begin(('hdui %s###hdui_settings'):format(env.version or ''), ui.open, ImGuiWindowFlags_NoCollapse or 0)) then
        if (imgui.BeginTabBar('##hdui_tabs', 0)) then
            for _, tb in ipairs(ui.TABS) do
                if (imgui.BeginTabItem(tb.name .. '##hdui_tab_' .. tb.name, nil)) then
                    draw_tab(imgui, env, tb);
                    imgui.EndTabItem();
                end
            end
            imgui.EndTabBar();
        end
    end
    imgui.End();
    if (ui.dirty and not (imgui.IsAnyItemActive ~= nil and imgui.IsAnyItemActive())) then
        env.save();
        ui.dirty = false;
    end
end

return ui;
