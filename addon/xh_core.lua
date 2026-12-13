--[[
* xh_core - the settings model shared by the commands, the settings window, the saved settings file and the chat
* messages. Each setting knows its default, how to check a value, how to hand it to the DLL and how to describe it
* in plain words. Nothing here touches Ashita directly, so it can be tested on its own (tests\test_core.lua).
--]]

local core = {};

-- How a value is described when it is set, e.g. "Name spacing: the font's own, plus 1.5."
local function spacing_words(v)
    if (v == 'sqex') then return 'Square Enix\'s original'; end
    local n = tonumber(v);
    if (n == 0) then return 'the font\'s own'; end
    return ('the font\'s own, plus %g'):format(n);
end
local function size_words(v)
    local n = tonumber(v);
    if (n == 1) then return 'the game\'s size'; end
    return ('%g times the game\'s size'):format(n);
end

-- extra space between letters, in the font's units (the settings window's slider has the same range)
core.SPACING_MIN, core.SPACING_MAX = -5, 10;
local function check_spacing(v)
    v = tostring(v):lower();
    if (v == 'sqex' or v == 'se' or v == 'original') then return 'sqex'; end
    local n = tonumber(v);
    if (n ~= nil and n >= core.SPACING_MIN and n <= core.SPACING_MAX) then return tostring(n); end
    return nil, ('a number from %d to %d, or sqex for Square Enix\'s spacing'):format(core.SPACING_MIN, core.SPACING_MAX);
end
local function check_size(v)
    local n = tonumber(v);
    if (n ~= nil and n >= 0.5 and n <= 3) then return tostring(n); end
    return nil, 'a number from 0.5 to 3 (1 is the game\'s size)';
end
local function check_onoff(v)
    v = tostring(v):lower();
    if (v == 'on' or v == '1' or v == 'true' or v == 'yes') then return 'on'; end
    if (v == 'off' or v == '0' or v == 'false' or v == 'no') then return 'off'; end
    return nil, 'on or off';
end
local function check_glyphs(v)
    v = tostring(v):lower();
    if (v == 'game' or v == 'sqex' or v == 'original') then return 'game'; end
    if (v == 'natural' or v == 'font') then return 'natural'; end
    return nil, 'game (Square Enix\'s symbols, like the tall +) or natural (the font\'s own, like a square +)';
end
local function check_pills(v)
    v = tostring(v):lower();
    if (v == 'even' or v == 'under' or v == 'on') then return 'even'; end
    if (v == 'game' or v == 'sqex' or v == 'original' or v == 'off') then return 'game'; end
    return nil, 'even (no light rim along a button\'s top and left) or game (the game\'s: a light, see-through rim there)';
end
local function check_helpscroll(v)
    v = tostring(v):lower();
    if (v == 'revamped' or v == 'smooth' or v == 'on') then return 'revamped'; end
    if (v == 'classic' or v == 'game' or v == 'off') then return 'classic'; end
    return nil, 'revamped (xihdui\'s own smooth scroll) or classic (the game\'s)';
end
-- how fast the game's Window Effect (windows growing open, shrinking closed) runs: 1 the game's, 0.5 to 4, in tenths
core.WINSPEED_MIN, core.WINSPEED_MAX = 0.5, 4;
local function check_winspeed(v)
    local n = tonumber((tostring(v):lower():gsub('x$', '')));
    if (n ~= nil and n >= core.WINSPEED_MIN and n <= core.WINSPEED_MAX) then
        n = math.floor(n * 100 + 0.5) / 100;   -- (two decimals: 1.25 stays 1.25)
        return (n == math.floor(n)) and tostring(math.floor(n)) or tostring(n);
    end
    return nil, 'a number from 0.5 to 4 (times the game\'s speed; 1 is the game\'s)';
end
-- the controller button for a menu hint's "+" ("+ : Sort"): when, which glyph set, which button
local function check_prompts(v)
    v = tostring(v):lower();
    if (v == 'auto' or v == 'controller' or v == 'keyboard') then return v; end
    if (v == 'pad' or v == 'gamepad' or v == 'on') then return 'controller'; end
    if (v == 'off' or v == 'plus' or v == 'key') then return 'keyboard'; end
    return nil, 'auto (the button while you use a controller, the + while you use the keyboard), controller or keyboard';
end
core.PROMPT_STYLES = { xbox = 0, playstation = 1, switch = 2 };
local function check_promptstyle(v)
    v = tostring(v):lower();
    if (v == 'ps' or v == 'ps2' or v == 'ps4' or v == 'ps5' or v == 'dualshock' or v == 'dualsense') then v = 'playstation'; end
    if (v == 'nintendo' or v == 'pro') then v = 'switch'; end
    if (core.PROMPT_STYLES[v] ~= nil) then return v; end
    return nil, 'xbox, playstation or switch';
end
core.PROMPT_PLACES = { bottom = 0, right = 1, left = 2, top = 3 };
local function check_promptkey(v)
    v = tostring(v):lower();
    if (v == 'keycap' or v == 'key' or v == 'icon' or v == 'on') then return 'keycap'; end
    if (v == 'plain' or v == 'game' or v == 'plus' or v == 'off') then return 'plain'; end
    return nil, 'keycap (a Numpad + key) or plain (the game\'s +)';
end

local function check_promptbutton(v)
    v = tostring(v):lower();
    if (v == 'auto' or core.PROMPT_PLACES[v] ~= nil) then return v; end
    return nil, 'auto (the button bound to it in the game\'s gamepad settings), or bottom, right, left or top';
end
local function check_title(v)
    v = tostring(v or ''):match('^%s*(.-)%s*$');
    if (v == '' or v:lower() == 'game' or v == 'Network') then return 'game'; end
    if (#v <= 31 and not v:find('[^%w%p ]')) then return v; end
    return nil, 'any text of up to 31 letters, digits, punctuation and spaces, or game for the game\'s "Network"';
end
local function check_depth(v)
    v = tostring(v):lower();
    if (v == 'off' or v == 'all') then return v; end
    local n = tonumber(v);
    if (n ~= nil and n >= 0 and n <= 10) then return tostring(n); end
    return nil, 'how many yalms a name may sit inside a wall and still show (0 to 10), off, or all';
end

-- which names show in the scene (xihdui.lua sends the DLL the names to hide, xh_hidenames)
core.NAME_MODES = { 'all', 'none', 'hideself', 'hidepc', 'hidepcself', 'hidenpc', 'hidenpcself' };
local MODE_WORDS = { all = 'all of them', none = 'none', hideself = 'all but your own', hidepc = 'no players\'',
    hidepcself = 'no players\', nor your own', hidenpc = 'no NPCs\' or monsters\'', hidenpcself = 'no NPCs\' or monsters\', nor your own' };
local function check_shape(v)
    v = tostring(v):lower();
    if (v == 'true' or v == 'own' or v == 'font' or v == 'on') then return 'true'; end
    if (v == 'game' or v == 'sqex' or v == 'false' or v == 'off') then return 'game'; end   -- (off: as the game, its default)
    return nil, 'true (the letters\' own proportions) or game (a little narrow, as the game draws them)';
end
local function check_namemode(v)
    v = tostring(v):lower();
    if (MODE_WORDS[v] ~= nil) then return v; end
    return nil, 'all, none, hideself, hidepc, hidepcself, hidenpc or hidenpcself';
end

-- glyph sets / styles in the DLL
local NAMES, DAMAGE, MENUS, LABELS, BIG = 0, 1, 2, 3, 4

local function apply_spacing(style)
    return function (lib, v)
        if (v == 'sqex') then lib.xh_style(style, 1, -1000, -1);
        else lib.xh_style(style, 0, tonumber(v), -1); end
    end
end
local function apply_size(style)
    return function (lib, v) lib.xh_style(style, -1, -1000, tonumber(v)); end
end

-- The settings, in the order the window and the status message show them. `key` is the name in xihdui.cfg and in
-- the command (/xh <key> <value>). Keys no longer used (enabled, layout, canvas, smooth before 0.11.0) are ignored.
core.settings = {
    -- General
    { key = 'active', group = 'General', label = 'xihdui enabled', default = 'on', check = check_onoff,
      apply = function (lib, v) lib.xh_active(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'on' or 'off'; end },
    -- Names
    { key = 'namemode', group = 'Names', label = 'Names shown', default = 'all', check = check_namemode,
      apply = function (lib, v)
          core.names_sent = nil;                 -- (xihdui.lua sends the names to hide again, for this mode)
          if (lib ~= nil) then lib.xh_hidenames(v == 'none' and 1 or 0, ''); end
      end,
      words = function (v) return MODE_WORDS[v] or v; end },
    { key = 'size', group = 'Names', label = 'Name size', default = '1', check = check_size,
      apply = apply_size(NAMES), words = size_words },
    { key = 'iconsize', group = 'Names', label = 'Icon size beside names', default = '1', check = check_size,
      apply = function (lib, v) lib.xh_iconsize(tonumber(v)); end,
      words = function (v) return tonumber(v) == 1 and 'as big as the name makes them' or ('%g times as big beside the name'):format(tonumber(v)); end },
    { key = 'spacing', group = 'Names', label = 'Name spacing', default = '1.5', check = check_spacing,
      apply = apply_spacing(NAMES), words = spacing_words },
    { key = 'top', group = 'Names', label = 'Names near walls', default = '2', check = check_depth,
      apply = function (lib, v)
          if (v == 'off') then lib.xh_config(-1, 0, -1, -1);
          elseif (v == 'all') then lib.xh_config(-1, 2, -1, -1);
          else lib.xh_config(-1, 1, -1, tonumber(v)); end
      end,
      words = function (v)
          if (v == 'off') then return 'hidden by walls, as in the game'; end
          if (v == 'all') then return 'drawn over everything'; end
          return ('readable up to %g yalms inside a wall'):format(tonumber(v));
      end },
    { key = 'shape', group = 'Names', label = 'Letter shape of names and damage numbers', default = 'game', check = check_shape,
      apply = function (lib, v) lib.xh_shape(v == 'true' and 1 or 0); end,
      words = function (v) return v == 'true' and 'the letters\' own' or 'the game\'s (a little narrow)'; end },
    { key = 'stars', group = 'Names', label = 'Job Mastery stars over names', default = 'on', check = check_onoff,
      apply = function (lib, v) lib.xh_stars(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'shown, as in the game' or 'hidden'; end },
    -- Damage numbers
    { key = 'dmgsize', group = 'Damage numbers', label = 'Damage number size', default = '1', check = check_size,
      apply = apply_size(DAMAGE), words = size_words },
    { key = 'dmgspacing', group = 'Damage numbers', label = 'Damage number spacing', default = '2', check = check_spacing,
      apply = apply_spacing(DAMAGE), words = spacing_words },
    -- Menus
    { key = 'menuspacing', group = 'Menus', label = 'Spacing of names and numbers', default = 'sqex', check = check_spacing,
      apply = apply_spacing(MENUS), words = spacing_words },
    { key = 'labelspacing', group = 'Menus', label = 'Spacing of labels and buttons', default = 'sqex', check = check_spacing,
      apply = apply_spacing(LABELS), words = spacing_words },
    { key = 'chatspacing', group = 'Menus', label = 'Spacing of the chat log and Help line', default = 'sqex', extra = 0, check = check_spacing,
      apply = apply_spacing(BIG), words = spacing_words },
    { key = 'wordspace', group = 'Menus', label = 'Split run-together words (experimental)', default = 'off', check = check_onoff,
      apply = function (lib, v) lib.xh_wordspace(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'on ("Master Levels")' or 'off'; end },
    { key = 'glyphs', group = 'Menus', label = 'Menu symbols', default = 'game', check = check_glyphs,
      apply = function (lib, v) lib.xh_glyphs(v == 'natural' and 1 or 0); end,
      words = function (v)
          if (v == 'natural') then return 'the font\'s own (a square +)'; end
          return 'Square Enix\'s (a tall +, a flat /, a long dash)';
      end },
    { key = 'pills', group = 'Menus', label = 'Button shading', default = 'even', check = check_pills,
      apply = function (lib, v) lib.xh_pills(v == 'even' and 1 or 0); end,
      words = function (v) return v == 'even' and 'even (no light rim)' or 'the game\'s (a light rim along the top and left)'; end },
    { key = 'winspeed', group = 'Menus', label = 'Window animation speed', default = '1', check = check_winspeed,
      apply = function (lib, v) lib.xh_winspeed(tonumber(v)); end,
      words = function (v) return v == '1' and 'the game\'s' or (v .. ' times the game\'s'); end },
    { key = 'macronames', group = 'Menus', label = 'Full macro names', default = 'off', check = check_onoff,
      apply = function (lib, v) lib.xh_macronames(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'whole, from your macro files, narrowed to fit' or 'as the game cuts them'; end },
    { key = 'banners', group = 'Menus', label = 'Rhapsodies and Resurgence banners', default = 'on', check = check_onoff,
      apply = function (lib, v) lib.xh_banners(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'shown on the title screen, under the game\'s' or 'not shown, as in the game'; end },
    { key = 'helpscroll', group = 'Menus', label = 'Help line scroll', default = 'revamped', check = check_helpscroll,
      apply = function (lib, v) lib.xh_helpscroll(v == 'revamped' and 1 or 0); end,
      words = function (v) return v == 'revamped' and 'xihdui\'s own, smooth' or 'the game\'s'; end },
    -- Button hints: the button shown for a menu hint's "+" ("+ : Sort")
    { key = 'prompts', group = 'Button hints', label = 'Hint button', default = 'auto', check = check_prompts,
      apply = function (lib, v) core.apply_prompt(lib); end,
      words = function (v) return ({ auto = 'follows your last input', controller = 'the controller\'s', keyboard = 'the game\'s +' })[v] or v; end },
    { key = 'promptstyle', group = 'Button hints', label = 'Controller style', default = 'xbox', check = check_promptstyle,
      apply = function (lib, v) core.apply_prompt(lib); end,
      words = function (v) return ({ xbox = 'Xbox', playstation = 'PlayStation', switch = 'Nintendo Switch' })[v] or v; end },
    { key = 'promptbutton', group = 'Button hints', label = 'Controller button', default = 'auto', check = check_promptbutton,
      apply = function (lib, v) core.apply_prompt(lib); end,
      words = function (v) return v == 'auto' and 'the one bound in the game\'s gamepad settings' or ('the ' .. v .. ' face button'); end },
    { key = 'promptkey', group = 'Button hints', label = 'Keyboard key', default = 'keycap', check = check_promptkey,
      apply = function (lib, v) core.apply_prompt(lib); end,
      words = function (v) return v == 'keycap' and 'a Numpad + keycap' or 'the game\'s +'; end },
    { key = 'viewhint', group = 'Button hints', label = 'Change View hint', default = 'on', check = check_onoff,
      apply = function (lib, v) core.apply_prompt(lib); end,
      words = function (v) return v == 'on' and 'shown in the character creator (as on PS2: R3, or Numpad 5; with the keyboard, not on its name screen)' or 'off'; end },
    -- Distance: xirange's distance to the target, drawn by xihdui
    { key = 'targetrow', group = 'Distance', label = 'Distance in the Target window', default = 'on', check = check_onoff,
      apply = function (lib, v) lib.xh_targetrowon(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'on (under the name; the window a row taller)' or 'off (xirange draws its own)'; end },
    -- Network: the window at the top right
    { key = 'netwindow', group = 'Network', label = 'Network window', default = 'on', check = check_onoff,
      apply = function (lib, v) lib.xh_netwindow(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'shown' or 'hidden (the Help window widened into its place)'; end },
    { key = 'nettitle', group = 'Network', label = 'Network window title', default = 'game', check = check_title,
      apply = function (lib, v) lib.xh_nettitle(v == 'game' and '' or v); end,
      words = function (v) return v == 'game' and 'Network, as in the game' or ('"%s"'):format(v); end },
    { key = 'netdist', group = 'Network', label = 'Replace with distance', default = 'off', check = check_onoff,
      apply = function (lib, v) lib.xh_netdist(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'on (titled Distance, xirange\'s distance in place of the numbers)' or 'off'; end },
    { key = 'nettext', group = 'Network', label = 'Network numbers', default = 'on', check = check_onoff,
      apply = function (lib, v) lib.xh_net(-1, v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'shown' or 'hidden'; end },
    { key = 'netsize', group = 'Network', label = 'Network numbers size', default = '1', check = check_size,
      apply = function (lib, v) lib.xh_net(tonumber(v), -1); end, words = size_words },
    { key = 'netarrows', group = 'Network', label = 'Network arrows', default = 'on', check = check_onoff,
      apply = function (lib, v) lib.xh_netarrows(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'shown' or 'hidden (the numbers centred alone)'; end },
    { key = 'netfade', group = 'Network', label = 'Numbers and arrows fade with the window', default = 'off', check = check_onoff,
      apply = function (lib, v) lib.xh_netfade(v == 'on' and 1 or 0); end,
      words = function (v) return v == 'on' and 'on (shown only while the window is, fading with it)' or 'off (always shown, as in the game)'; end },
};
-- what kind of control each setting is (the settings window draws one per kind)
local kinds = { [check_onoff] = 'onoff', [check_namemode] = 'namemode', [check_shape] = 'shape', [check_helpscroll] = 'helpscroll', [check_prompts] = 'prompts', [check_promptstyle] = 'promptstyle', [check_promptbutton] = 'promptbutton', [check_promptkey] = 'promptkey', [check_winspeed] = 'winspeed', [check_spacing] = 'spacing', [check_size] = 'size', [check_depth] = 'depth',
                [check_glyphs] = 'glyphs', [check_pills] = 'pills', [check_title] = 'title' };
core.by_key = {};
for _, s in ipairs(core.settings) do core.by_key[s.key] = s; s.kind = kinds[s.check]; end

-- Square Enix's look, in HD: their spacing everywhere, the game's sizes, names hidden by walls as in the game
core.preset_sqex = { spacing = 'sqex', dmgspacing = 'sqex', menuspacing = 'sqex', labelspacing = 'sqex', chatspacing = 'sqex', glyphs = 'game', pills = 'game', shape = 'game', wordspace = 'off', size = '1', iconsize = '1', dmgsize = '1', top = 'off' };
core.groups = { 'General', 'Names', 'Damage numbers', 'Menus', 'Button hints', 'Distance', 'Network' };
-- the order the window shows a group's settings in, where it differs from the table's: in Menus, behaviour, then the
-- look, then spacing
core.order = {
    Names = { 'namemode', 'size', 'iconsize', 'spacing', 'shape', 'top', 'stars' },
    ['Damage numbers'] = { 'dmgsize', 'dmgspacing' },
    Menus = { 'helpscroll', 'winspeed', 'macronames', 'banners', 'pills', 'glyphs', 'wordspace', 'menuspacing', 'labelspacing', 'chatspacing' },
};
-- what a setting needs to have any effect (the window greys it out without it): xihdui on, or another setting's value
local NEEDS = {
    promptstyle = function (v) return v.prompts ~= 'keyboard'; end,
    promptbutton = function (v) return v.prompts ~= 'keyboard'; end,
    promptkey = function (v) return v.prompts ~= 'controller'; end,
    nettitle = function (v) return v.netwindow == 'on'; end,
    netdist = function (v) return v.netwindow == 'on'; end,
    -- (the Network window's distance, when shown, is drawn in place of the Target window's: the DLL draws only one)
    targetrow = function (v) return not (v.netdist == 'on' and v.netwindow == 'on'); end,
    netsize = function (v) return v.nettext == 'on' or v.netarrows == 'on'; end,
};
-- whether a setting has an effect now
function core.usable(key)
    local v = core.values;
    if (key ~= 'active' and v.active ~= 'on') then return false; end
    if (NEEDS[key] ~= nil and not NEEDS[key](v)) then return false; end
    return true;
end
-- what each group covers, at the top of its tab
core.group_notes = {
    General = 'Changes apply at once and are saved.',
    Names = 'The names over players, NPCs and monsters.',
    ['Damage numbers'] = 'The numbers that pop up in battle.',
    Menus = 'Menus, party list, status windows, clock, map.',
    ['Button hints'] = 'The button shown for a hint\'s "+" ("+ : Sort").',
    Distance = 'xirange\'s distance to your target, drawn by xihdui.',
    Network = 'The Network window at the top right.',
};

-- current values
core.values = {};
function core.reset_values()
    for _, s in ipairs(core.settings) do core.values[s.key] = s.default; end
end
core.reset_values();

-- Set one setting: checks the value, applies it to the DLL (if attached) and returns the sentence to show.
-- Returns nil and the reason when the key or value is not right.
function core.set(lib, key, value)
    local s = core.by_key[key];
    if (s == nil) then return nil, ('there is no setting called "%s"'):format(tostring(key)); end
    local v, why = s.check(value);
    if (v == nil) then return nil, ('%s takes %s'):format(s.label, why); end
    core.values[key] = v;
    if (lib ~= nil) then s.apply(lib, v); end
    return ('%s: %s.'):format(s.label, s.words(v));
end

-- What the menu hint's "+" shows: the button (its place on the pad, 0 bottom, 1 right, 2 left, 3 top) or -1 for the
-- "+". core.prompt_bound: the place bound in the game's gamepad settings (xihdui.lua reads them), or nil;
-- core.pad_in_use: the last input was the controller's (xihdui.lua follows the input).
core.prompt_bound = nil;
core.pad_in_use = false;
function core.prompt_place()
    local v = core.values;
    if (v.prompts == 'keyboard' or (v.prompts == 'auto' and not core.pad_in_use)) then return -1; end
    if (v.promptbutton ~= 'auto') then return core.PROMPT_PLACES[v.promptbutton] or -1; end
    return core.prompt_bound or -1;
end
function core.apply_prompt(lib)
    if (lib ~= nil) then
        lib.xh_prompt(core.prompt_place(), core.PROMPT_STYLES[core.values.promptstyle] or 0, core.values.promptkey == 'plain' and 0 or 1);
        local v = core.values;
        local pad = v.prompts == 'controller' or (v.prompts == 'auto' and core.pad_in_use);
        lib.xh_viewhint(v.viewhint == 'on' and 1 or 0, pad and 1 or 0);
    end
end

-- The UI scale chosen on each screen size (uiscale.cfg, one line a screen: its size = the menus'): "2560x1440=1113x626". xihdui's
-- is the one place a scale is kept; Ashita's boot file holds the one the game starts with, and whatever writes boot files (a
-- profile that switches screens) takes it from here. Lines that are not one are left out.
function core.scales_parse(text)
    local t = {};
    for w, h, mw, mh in (text or ''):gmatch('(%d+)x(%d+)%s*=%s*(%d+)x(%d+)') do
        w, h, mw, mh = tonumber(w), tonumber(h), tonumber(mw), tonumber(mh);
        if (mw >= 512 and mh >= 288 and mw <= w and mh <= h) then t[('%dx%d'):format(w, h)] = ('%dx%d'):format(mw, mh); end
    end
    return t;
end
function core.scales_text(t)
    local ks, out = {}, {};
    for k in pairs(t) do ks[#ks + 1] = k; end
    table.sort(ks, function (a, b) return tonumber(a:match('%d+')) < tonumber(b:match('%d+')) or (a:match('%d+') == b:match('%d+') and a < b); end);
    for _, k in ipairs(ks) do out[#out + 1] = k .. '=' .. t[k] .. '\r\n'; end
    return table.concat(out);
end

function core.apply_all(lib)
    for _, s in ipairs(core.settings) do s.apply(lib, core.values[s.key]); end
end

-- xihdui.cfg: one key=value per line. Unknown keys and bad values are ignored (the default stays).
core.loaded = {};                                -- the keys xihdui.cfg had
function core.load(path)
    local f = io.open(path, 'r');
    if (f == nil) then return false; end
    for line in f:lines() do
        local k, v = line:match('^%s*(%w+)%s*=%s*(.-)%s*$');   -- (the rest of the line: a title may have spaces)
        local s = k and core.by_key[k];
        if (s ~= nil) then
            local ok = s.check(v);
            if (ok ~= nil) then core.values[k] = ok; core.loaded[k] = true; end
        end
    end
    f:close();
    return true;
end
function core.save(path)
    local f = io.open(path, 'w');
    if (f == nil) then return false; end
    for _, s in ipairs(core.settings) do f:write(('%s=%s\n'):format(s.key, core.values[s.key])); end
    f:close();
    return true;
end

-- a number as status writes it: up to two decimals, no trailing zeros (2, 1.5, 1.25)
function core.num(x) return (('%.2f'):format(x):gsub('%.?0+$', '')); end

-- the current settings, one "label: value" fragment per line, in the groups' order (/xh status all and the report): the
-- words' explanations in brackets left out, the value kept
function core.summary()
    local lines = {};
    for _, g in ipairs(core.groups) do
        for _, s in ipairs(core.settings) do
            if (s.group == g) then
                local words = s.words(core.values[s.key]):gsub('%s*%b()', '');
                lines[#lines + 1] = ('%s: %s'):format(s.label:lower(), words);
            end
        end
    end
    return lines;
end

-- What went wrong when the DLL would not start, for each error it returns.
core.install_errors = {
    [-1] = 'it is already running',
    [-2] = 'the HD font sheet (xh_sheet.bin) is missing from the addon folder',
    [-3] = 'xh_sheet.bin is not an HD font sheet (run build.cmd again)',
    [-4] = 'the HD font sheet could not be created on the graphics card',
    [-5] = 'the HD font sheet could not be filled in',
    [-6] = 'xh_sheet.bin is incomplete (rebuild it)',
    [-7] = 'the game\'s graphics device was not found (a game update may have moved it; check for a newer xihdui)',
    [-8] = 'another addon has cut xihdui out of the game\'s graphics too many times; restart the game',
    [-12] = 'the glyph atlas (xh_glyphs.bin) is missing from the addon folder',
    [-13] = 'xh_glyphs.bin is from another version of xihdui (run build.cmd again)',
    [-14] = 'the glyph atlas could not be created on the graphics card',
    [-15] = 'the glyph atlas could not be filled in',
    [-16] = 'xh_glyphs.bin is incomplete (rebuild it)',
};

-- the command line that runs the build in a window of its own (cmd.exe's path, the addon's folder): the whole line after /c
-- is in quotes of its own, as cmd takes it, so a path with spaces, & or parentheses is one
-- (game: the running game's folder, when the host knows it: the build then needn't look for it)
function core.build_command(comspec, dir, game)
    if (game ~= nil and game ~= '') then
        return ('"%s" /d /c ""%s\\build.cmd" --from-game --game "%s""'):format(comspec, dir, game);
    end
    return ('"%s" /d /c ""%s\\build.cmd" --from-game"'):format(comspec, dir);
end

-- of the pictures the last build did not have (xh_build.txt's "missing" lines), how many have been saved since
function core.saved_since(lines, has)
    local n = 0;
    for _, l in ipairs(lines) do
        local name = l:match('^missing%s+(%S+)');
        if (name ~= nil and has(name)) then n = n + 1; end
    end
    return n;
end

-- A line with every path in it cut to its last part, a file's name ('xh_app.lua:160: ...'): a caught Lua error starts
-- with its file's path, which can hold the Windows user's name. Lua 5.1 cuts a long one from the front ('...me\addons\
-- xihdui\xh_app.lua'). Windower's report goes through this; Ashita's through the suite's xireport.scrub (which needs ffi).
-- (xikeys' xk_app.scrub, the same)
local HEADS = { '%a:[\\/]', '\\\\', '%.%.%.' };   -- (a drive, a share, Lua's cut-down path)
function core.scrub(s)
    s = tostring(s);
    local out, at = {}, 1;
    while true do
        local i, j;
        for _, h in ipairs(HEADS) do
            local a, b = s:find(h, at);
            if (a ~= nil and (i == nil or a < i)) then i, j = a, b; end
        end
        if (i == nil) then break; end
        -- (its folders, spaces allowed, up to what a path cannot hold; then its last part)
        local e, dirs = j, 0;
        while true do
            local _, n = s:find('^[^\\/:*?"<>|\'\n;,]*[\\/]', e + 1);
            if (n == nil) then break; end
            e, dirs = n, dirs + 1;
        end
        local _, n = s:find('^[^\\/:*?"<>|\'\n;,%s]*', e + 1);
        if (dirs == 0 and s:sub(i, j) == '...') then      -- (three dots, not a path)
            out[#out + 1] = s:sub(at, j); at = j + 1;
        else
            local last = s:sub(e + 1, n);
            out[#out + 1] = s:sub(at, i - 1) .. (last ~= '' and last or '<path>'); at = n + 1;
        end
    end
    out[#out + 1] = s:sub(at);
    return table.concat(out);
end

-- what to say of another copy switched off because this one is newer: its DLL's path (Ashita's xihdui-<v>.dll or
-- Windower's xihdui-<v>-windower.dll), this addon's name and version, and the loader's command word ('/addon' on
-- Ashita, the default; '//lua' on Windower)
function core.other_copy(path, name, version, loader)
    loader = loader or '/addon';
    local folder, ver = (path or ''):match('([^\\/]+)[\\/]xihdui%-([%d%.]+)%-?%a*%.dll$');
    if (folder == nil or folder:lower() == name:lower()) then
        return ('An older copy of this was loaded beside it and was switched off (this is %s %s): only one can run.'):format(name, version);
    end
    local what = ('%s %s'):format(folder, ver);
    return ('Only one can run: %s %s is newer, so %s was switched off. Type %s unload %s; or, to use that one, %s unload %s and then %s reload %s.'):format(
        name, version, what, loader, folder, loader, name, loader, folder);
end

return core;
