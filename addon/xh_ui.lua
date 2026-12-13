--[[
* xh_ui - the settings window (/xh opens it), in tabs: General (on or off, presets), Names (names, near walls,
* damage numbers), Text (letter spacing, symbols, words), Menus (look, motion), Button hints,
* Distance, Network, Status. Each tab has titled sections (ui.TABS) and a line on what it covers; every setting has a short
* tooltip, a sentence a line. Changes apply at once and are saved. Drawn with Ashita's imgui binding; `imgui` is
* passed in so the window can be tested with a stand-in (tests\test_ui.lua). Laid out and worded as
* ximap's window is (/xm), so the two read alike.
--]]

local ui = {};

local SIZE_MIN, SIZE_MAX = 0.5, 3.0
local DEPTH_MAX = 10.0
local W = 210                                    -- (sliders' width, at ImGui's own text size: see px)
-- a width in pixels, as much wider as the text is set larger than ImGui's own 13 (imguiscale's scale)
local function px(imgui, n) return math.floor(n * imgui.GetFontSize() / 13 + 0.5); end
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
-- changes the setting every frame it moves, and xihdui.cfg would be written as often)
-- a setting changed (true), or refused (nil, and why: said in Last change, never dropped without a word)
local function set(env, key, value)
    local said, why = env.core.set(env.lib, key, value);
    if (said ~= nil) then
        ui.last = said;
        ui.dirty = true;
        return true;
    end
    if (why ~= nil) then ui.last = why .. '.'; end
    return nil, why;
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
    active = 'Off: the game as it is without xihdui. Your settings are kept for when it is on again.',
    size = '1: the game\'s size. The icons beside names follow it.',
    iconsize = 'The icons beside names, on top of the name\'s size. 1: as big as the name makes them.',
    dmgsize = '1: the game\'s size.',
    netsize = 'The numbers and the arrows together. 1: the game\'s size.',
    namemode = 'A hidden name is not drawn at all.',
    wordspace = 'A space where the game ran two words together, such as MasterLevels. It can also split words that should stay whole.',
    winspeed = 'How fast windows grow open and shrink closed, with the game\'s Window Effect on (Config). 1x: the game\'s speed. Ctrl+click to type one.',
    netwindow = 'Off: hidden, and the Help window widens into its place.',
    banners = 'The title screen\'s banners for Rhapsodies of Vana\'diel and The Voracious Resurgence, which the game has none for (shown when its version has them). Off: only the game\'s.',
    stars = 'The gold stars the game draws over the names of players who have mastered their job. Off: not drawn.',
    macronames = 'The game cuts a long macro name to fit its button. On: the whole name, read from your macro files, narrowed to fit.',
    nettext = 'The % and the S and R numbers.',
    netarrows = 'The green arrows beside the numbers.',
    netfade = 'Shown only while the window is, fading with it. Off: always shown, as in the game.',
    targetrow = 'Under the target\'s name; the window grows a row. Off: xirange draws its own.',
    netdist = 'Titled Distance, with xirange\'s distance in place of the numbers. The Target window then has no distance row.',
};
-- what a letter-spacing setting covers (its label's tooltip)
local SPACING_TIPS = {
    spacing = 'The names over characters.',
    dmgspacing = 'The numbers that pop up in battle.',
    menuspacing = 'Party names, numbers and the clock.',
    labelspacing = 'Labels, buttons and the chat window\'s tabs, such as STR or Blue Mage.',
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
    imgui.PushItemWidth(px(imgui, W));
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
        if (fslider(imgui, 'Extra space##' .. s.key, c, env.core.SPACING_MIN, env.core.SPACING_MAX, '%.2f')) then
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
        { 'even', 'Even', 'No light rim: the button sits evenly on its shadow.' },
        { 'game', 'The game\'s', 'A light, see-through rim along the top and left, as in the game.' },
    });
end

local function draw_winspeed(imgui, env, s)
    local c = cell(s.key, 1.0);
    c[1] = tonumber(env.core.values[s.key]) or 1.0;
    if (fslider(imgui, s.label .. '##' .. s.key, c, env.core.WINSPEED_MIN, env.core.WINSPEED_MAX, '%.1fx')) then
        c[1] = math.floor(c[1] * 10 + 0.5) / 10;        -- tenths, as it shows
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
        { 'hidepc', 'No players', row = true },
        { 'hidepcself', 'No players, nor mine' },
        { 'hidenpc', 'No NPCs', row = true },
        { 'hidenpcself', 'No NPCs, nor mine' },
    });
end

local function draw_shape(imgui, env, s)
    draw_choice(imgui, env, s, {
        { 'game', 'The game\'s', 'A little narrow, as the game draws them.' },
        { 'true', 'True', 'Each letter its own proportions.' },
    });
end

-- the damage number preview: a number you type, drawn by the DLL as one in battle is (its size, spacing and shape
-- settings, the game's two passes and its colour for your hits), at its size on screen
local PREVIEW_W, PREVIEW_H = 480, 160;
local function draw_preview(imgui, env)
    local c = cell('dmgpreview', '1234');
    imgui.PushItemWidth(px(imgui, 120));
    if (imgui.InputText('Number##dmgpreview', c, 9)) then c[1] = c[1]:gsub('[^%d]', ''); end
    imgui.PopItemWidth();
    tip(imgui, 'Type any number to see it drawn. As in battle, at its size on your screen.');
    local id = env.preview ~= nil and env.preview(c[1] ~= '' and c[1] or '0', PREVIEW_W, PREVIEW_H) or nil;
    if (id ~= nil) then imgui.Image(id, { PREVIEW_W, PREVIEW_H }); else note(imgui, 'The preview shows once xihdui is running.'); end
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
    imgui.PushItemWidth(px(imgui, W - 40));
    if (imgui.InputText('##' .. s.key, c, 32)) then
        ui.title_editing = true;
        local ok, why = set(env, s.key, c[1] ~= '' and c[1] or 'game');
        ui.title_why = not ok and why or nil;
    end
    imgui.PopItemWidth();
    if (imgui.IsItemDeactivated ~= nil and imgui.IsItemDeactivated()) then ui.title_editing = false; ui.title_why = nil; end
    tip(imgui, 'Your own title, up to 31 characters. Empty: the game\'s.');
    if (ui.title_why ~= nil) then note(imgui, 'Not taken: ' .. ui.title_why .. '. The title stays the last one taken.'); end
    imgui.Unindent(16);
end

local draw = { pills = draw_pills, onoff = draw_onoff, spacing = draw_spacing, size = draw_size, depth = draw_depth, glyphs = draw_glyphs, title = draw_title, namemode = draw_namemode, shape = draw_shape, helpscroll = draw_helpscroll, winspeed = draw_winspeed, prompts = draw_prompts, promptstyle = draw_promptstyle, promptbutton = draw_promptbutton, promptkey = draw_promptkey };

-- The window's tabs, each with a line on what it covers and its sections; a section lists its settings as
-- { key, label } (the label as the window shows it there; the core's, fuller, is for the chat log).
ui.TABS = {
    { name = 'General', note = 'Changes apply at once and are saved.', sections = {
        { title = 'xihdui', keys = { { 'active', 'xihdui on' } } },
        { title = 'Presets', presets = true },
        { title = 'UI scale', info = 'uiscale' },
        { title = 'Ashita windows', info = 'imgui' },
    } },
    { name = 'Names', note = 'The names over characters, and the numbers that pop up in battle.', sections = {
        { title = 'Which names', keys = { { 'namemode', 'Names shown' } } },
        { title = 'Names', keys = { { 'size', 'Size' }, { 'iconsize', 'Icon size' }, { 'spacing', 'Letter spacing' } } },
        { title = 'Near walls', keys = { { 'top', 'Near walls' } } },
        { title = 'Job Mastery', keys = { { 'stars', 'Stars over names' } } },
        { title = 'Damage numbers', keys = { { 'dmgsize', 'Size' }, { 'dmgspacing', 'Letter spacing' } }, preview = true },
        { title = 'Shape', keys = { { 'shape', 'Letter shape' } } },
    } },
    { name = 'Text', note = 'The letters in menus, the chat log and the Help line.', sections = {
        { title = 'Letter spacing', keys = { { 'menuspacing', 'Names and numbers' }, { 'labelspacing', 'Labels and buttons' },
                                             { 'chatspacing', 'Chat log and Help line' } } },
        { title = 'Symbols', keys = { { 'glyphs', 'Symbols' } } },
        { title = 'Words', keys = { { 'wordspace', 'Split run-together words (experimental)' } } },
    } },
    { name = 'Menus', note = 'Menus, the party list, status windows and the map.', sections = {
        { title = 'Look', keys = { { 'pills', 'Button shading' } } },
        { title = 'Motion', keys = { { 'winspeed', 'Window animation speed' }, { 'helpscroll', 'Help line scroll' } } },
        { title = 'Macro palette', keys = { { 'macronames', 'Full macro names' } } },
        { title = 'Title screen', keys = { { 'banners', 'Rhapsodies and Resurgence banners' } } },
    } },
    { name = 'Button hints', note = 'The button shown for a hint\'s "+", such as "+ : Sort".', sections = {
        { title = 'Which to show', keys = { { 'prompts', 'Show' } } },
        { title = 'Controller', keys = { { 'promptstyle', 'Style' }, { 'promptbutton', 'Button' } } },
        { title = 'Keyboard', keys = { { 'promptkey', 'Key' } } },
        { title = 'Character creator', keys = { { 'viewhint', 'Change View hint' } } },
    } },
    { name = 'Distance', note = 'xirange\'s distance to your target (in xirange: "Controlled by xihdui").', sections = {
        { title = 'Where', keys = { { 'targetrow', 'In the Target window' } } },
    } },
    { name = 'Network', note = 'The Network window at the top right.', sections = {
        { title = 'Window', keys = { { 'netwindow', 'Show the Network window' }, { 'nettitle', 'Title' }, { 'netdist', 'Replace with distance' } } },
        { title = 'Numbers and arrows', keys = { { 'nettext', 'Numbers' }, { 'netarrows', 'Arrows' }, { 'netsize', 'Size' },
                                                 { 'netfade', 'Fade with the window' } } },
    } },
    { name = 'Status', status = true, note = 'What xihdui is doing now.' },
};

-- a setting drawn under its window label (the core's own table untouched)
local function labelled(s, label) return setmetatable({ label = label or s.label }, { __index = s }); end

local function draw_presets(imgui, env)
    if (imgui.Button('Square Enix\'s look##xh_sqex', { 0, 0 })) then
        for k, v in pairs(env.core.preset_sqex) do env.core.set(env.lib, k, v); end
        ui.last = 'Square Enix\'s look, in HD.';
        ui.dirty = true;
    end
    tip(imgui, 'The game\'s spacing, symbols and sizes, and names hidden by walls. In HD.');
    imgui.SameLine();
    if (imgui.Button('xihdui\'s defaults##xh_defaults', { 0, 0 })) then
        env.core.reset_values();
        env.core.apply_all(env.lib);
        ui.last = 'Back to xihdui\'s defaults.';
        ui.dirty = true;
    end
    tip(imgui, 'Every setting back to xihdui\'s default.');
end

-- the UI scale: a slider the menus follow as it is dragged (env.uiscale_live), saved to the boot file when let go
-- (env.uiscale_save). Where it cannot change as the game runs: the scale for the next start, and a button to save it
local function draw_uiscale_live(imgui, env, st)
    local c = cell('uiscale_live', st.now);
    local s = state['uiscale_drag'] or {}; state['uiscale_drag'] = s;
    if (not s.on) then c[1] = math.floor(st.now * 20 + 0.5) / 20; end   -- (what it is, unless being dragged)
    if (fslider(imgui, 'UI scale##uiscale', c, st.lo, st.hi, '%.2f')) then
        c[1] = math.floor(c[1] * 20 + 0.5) / 20;
        if (c[1] ~= s.last) then s.last = c[1]; env.uiscale_live(c[1]); end
        s.on = true;
    end
    local held = imgui.IsItemActive ~= nil and imgui.IsItemActive() or false;
    tip(imgui, 'Bigger is bigger menus. They change as you drag, and it is saved when you let go.');
    if (s.on and not held) then s.on = false; s.last = nil; ui.last = env.uiscale_save(c[1]); end
    if (st.start ~= nil and math.abs(st.start - st.now) > 0.01) then
        imgui.SameLine();
        if (imgui.Button('Undo##uiscale')) then env.uiscale_live(st.start); ui.last = env.uiscale_save(st.start); end
        tip(imgui, ('Back to %.2f, the scale the game started with this time.'):format(st.start));
    end
    if (st.file == nil) then note(imgui, 'Your Ashita boot file could not be found, so the scale is not kept for the next start.'); end
end
local function draw_uiscale(imgui, env)
    local st = env.uiscale_state and env.uiscale_state();
    if (st == nil) then return; end
    if (st.live) then draw_uiscale_live(imgui, env, st); return; end
    if (st.file == nil) then note(imgui, 'Your Ashita boot file could not be found, so the scale cannot be changed here.'); return; end
    local c = cell('uiscale_next', math.floor(st.next * 20 + 0.5) / 20);
    if (fslider(imgui, 'Next start##uiscale', c, st.lo, st.hi, '%.2f')) then c[1] = math.floor(c[1] * 20 + 0.5) / 20; end
    tip(imgui, 'The UI scale the game starts with next time. Bigger is bigger menus. Your current one is ' .. ('%.2f'):format(st.now) .. '.');
    imgui.SameLine();
    if (imgui.Button('Save##uiscale')) then ui.last = env.uiscale_save(c[1]); end
    tip(imgui, 'Writes it to ' .. (st.file:match('[^\\/]+$') or st.file) .. ' (its menu resolution, 0037 and 0038), after keeping a copy of the file as it was. It takes effect the next time the game starts.');
    if (math.abs(st.next - st.now) > 0.01) then note(imgui, ('Saved for the next start: %.2f.'):format(st.next)); end
end

-- the size of Ashita's ImGui windows (this one too), which the imguiscale addon sets: changed when the slider is let go,
-- as the window under the pointer changes with it
local function draw_imguiscale(imgui, env)
    local st = env.imgui_state and env.imgui_state();
    if (st == nil) then return; end
    if (not st.loaded) then note(imgui, 'The size of these windows is set by the imguiscale addon, which is not loaded.'); return; end
    local c = cell('imguiscale', st.now);
    local s = state['imguiscale_drag'] or {}; state['imguiscale_drag'] = s;
    if (not s.on) then c[1] = math.floor(st.now * 20 + 0.5) / 20; end
    -- (0.5 to 6: imguiscale's own range)
    if (fslider(imgui, 'Size##imguiscale', c, 0.5, 6.0, '%.2f')) then c[1] = math.floor(c[1] * 20 + 0.5) / 20; s.on = true; end
    local held = imgui.IsItemActive ~= nil and imgui.IsItemActive() or false;
    tip(imgui, 'Every addon\'s settings windows, through the imguiscale addon (/imguiscale), which keeps one size for each screen size. It changes when you let go.');
    if (s.on and not held) then s.on = false; env.imgui_set(c[1]); ui.last = ('Ashita windows: %.2f.'):format(c[1]); end
    if (env.imgui_system ~= nil) then
        imgui.SameLine();
        if (imgui.Button('System##imguiscale')) then env.imgui_system(); ui.last = 'Ashita windows: the system\'s display scale.'; end
        tip(imgui, 'Follows your system\'s own display scale on this screen size (on Windows: Settings, Display, Scale; 125% is 1.25), also after a restart or on another monitor. Moving the slider sets a size of your own instead.');
    end
end

local function draw_tab(imgui, env, tb)
    note(imgui, tb.note);
    local core = env.core;
    if (tb.name ~= 'General' and not tb.status and core.values.active ~= 'on') then note(imgui, 'xihdui is off (General): these wait until it is on.'); end
    if (tb.status) then
        head(imgui, 'Now');
        if (env.status ~= nil) then for _, line in ipairs(env.status()) do imgui.TextWrapped(lit(line)); end end
        head(imgui, 'Last change');
        note(imgui, ui.last or 'Nothing changed yet.');
        return;
    end
    for _, sec in ipairs(tb.sections) do
        -- (Ashita windows: only where the loader sizes them through imguiscale; under VanaCore it gives no imgui_state)
        if (sec.info ~= 'imgui' or env.imgui_state ~= nil) then
            head(imgui, sec.title);
            if (sec.presets) then draw_presets(imgui, env);
            elseif (sec.info) then   -- (lines to read, not settings: env[sec.info] gives them)
                if (env[sec.info] ~= nil) then for _, line in ipairs(env[sec.info]()) do note(imgui, line); end end
                if (sec.info == 'uiscale') then draw_uiscale(imgui, env); end
                if (sec.info == 'imgui') then draw_imguiscale(imgui, env); end
            else
                if (sec.note) then note(imgui, sec.note); end
                for _, k in ipairs(sec.keys) do
                    local s = core.by_key[k[1]];
                    if (s ~= nil and draw[s.kind] ~= nil) then
                        local off = not core.usable(s.key);
                        if (off and imgui.BeginDisabled ~= nil) then imgui.BeginDisabled(true); end
                        local ok, err = pcall(draw[s.kind], imgui, env, labelled(s, k[2]));
                        if (off and imgui.EndDisabled ~= nil) then imgui.EndDisabled(); end
                        if (not ok) then error(err, 0); end
                    end
                end
                if (sec.preview) then draw_preview(imgui, env); end
            end
        end
    end
end

-- env: { core = xh_core, lib = the DLL (or nil), save = function, status = function returning lines, version,
-- preview = function (text, w, h): the damage number preview's texture id for imgui.Image, or nil }
function ui.render(imgui, env)
    if (ui.dirty and not ui.open[1]) then env.save(); ui.dirty = false; end   -- (a change made as the window closed)
    if (not ui.open[1]) then return; end
    imgui.SetNextWindowSize({ px(imgui, 470), px(imgui, 560) }, ImGuiCond_FirstUseEver or 4);
    if (imgui.Begin(('xihdui %s###xh_settings'):format(env.version or ''), ui.open, ImGuiWindowFlags_NoCollapse or 0)) then
        if (imgui.BeginTabBar('##xh_tabs', 0)) then
            for _, tb in ipairs(ui.TABS) do
                if (imgui.BeginTabItem(tb.name .. '##xh_tab_' .. tb.name, nil)) then
                    -- (an error in a page: said in Last change, and every Begin still ends, as ImGui needs)
                    local ok, err = pcall(draw_tab, imgui, env, tb);
                    if (not ok) then ui.last = 'The settings window met an error: ' .. tostring(err); end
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
