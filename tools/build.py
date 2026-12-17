"""Builds xihdui's HD files on this PC, from the player's own copy of the game and the fonts they choose: none of them
can be shipped (they are made from Square Enix's textures and from fonts, several of them commercial).
  1. the fonts: for each role (tools\\fontroles.py) the font xihdui is made with, a free alternative, another font of
     the player's (untested), or none (that piece stays the game's). Asked once, kept in <work>\\fonts.json; the font
     installed is recommended (the made-with one first)
  2. the game's textures, read from its DAT files (tools\\game_refs.py), and those the DLL has saved from the game's
     memory (the addon's ref folder)
  3. every step of the old fonts\\build_all.ps1 asset half, each run only when what it makes is missing or older than
     what it is made from (the fits take about six minutes the first time)
  4. xh_sheet.bin, xh_glyphs.bin and, when they could be made, xh_textures.bin, xh_bigfont.bin,
     xh_help.bin, copied into the addon folder (--install), with xh_harvest.txt and xh_build.txt
usage: build.py [--game <folder>] [--work <folder>] [--install <addon folder>] [--fonts ask|saved|recommended|free]
                [--force] [--skip-fits] [--check]
  --fonts ask          ask for every font (the default the first time); saved: the last answers (asks only for a role
                       not answered yet); recommended: the recommended font for every role, without asking
  --fonts free         the free alternatives only (none where there is none): the release test
  --check              also score every HD picture against the game's (tools\\assetcheck.py; the project's own build)
Run from the release by build.cmd (which passes --install to the addon folder it is in)."""
import argparse, glob, json, os, re, shutil, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
fontsdir = os.path.join(root, 'fonts')
sys.path.insert(0, here)

def say(*a): print(*a, flush=True)

def version():
    """xihdui's version: the build's (XI_VERSION, set by fonts\\build_all.ps1: tools\\xiver.py build), the repo's
    addon\\xihdui.lua, or the release's builder\\VERSION"""
    if re.fullmatch(r'\d+(\.\d+){2,3}', os.environ.get('XI_VERSION', '')): return os.environ['XI_VERSION']
    for p in (os.path.join(root, 'addon', 'xihdui.lua'), os.path.join(root, 'VERSION')):
        if os.path.exists(p):
            m = re.search(r"addon\.version\s*=\s*'(\d+(?:\.\d+){2,3})'" if p.endswith('.lua') else r'(\d+(?:\.\d+){2,3})', open(p, encoding='utf-8').read())   # (a release's three numbers, a build's four)
            if m: return m.group(1)
    return '?'
VERSION = version()

def need_libraries(ask=True):
    """numpy and Pillow, offered to be installed with pip when missing (ask False: /xh build's window, behind the game,
    where no one sees a question: said, in the game's chat, instead)"""
    try:
        import numpy, PIL
        return
    except ImportError: pass
    say('The build needs two Python libraries, numpy and Pillow, which are not installed.')
    if ask and sys.stdin.isatty() and input('Install them now (python -m pip install numpy pillow)? [y/N] ').strip().lower() == 'y':
        if subprocess.run([sys.executable, '-m', 'pip', 'install', 'numpy', 'pillow']).returncode == 0: return
    raise SystemExit('install them with: python -m pip install numpy pillow')

# --- where the game is -----------------------------------------------------------------------------------------------
def is_game(d):
    return d and os.path.exists(os.path.join(d, 'SquareEnix', 'FINAL FANTASY XI', 'ROM', '119', '51.DAT'))

def game_folder(p):
    """the game folder a path leads to: itself, or (the path further in, SquareEnix or FINAL FANTASY XI) one above"""
    p = os.path.abspath(p) if p else None
    for _ in range(3):
        if is_game(p): return p
        p = os.path.dirname(p) if p else None
    return None

def registry_games():
    """the folders PlayOnline's installers and the game's updates write down (a 32-bit program's part of the registry)"""
    try: import winreg
    except ImportError: return                      # (not Windows' Python)
    for region in ('PlayOnlineUS', 'PlayOnlineEU', 'PlayOnline'):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f'SOFTWARE\\{region}\\InstallFolder', 0,
                                winreg.KEY_READ | winreg.KEY_WOW64_32KEY) as k:
                yield str(winreg.QueryValueEx(k, '0001')[0])
        except OSError: pass

def addon_folder(game):
    """the game's addons\\xihdui (<game>\\ashita\\addons, HorizonXI's <game>\\addons, or Windower's <game>\\windower\\addons),
    or None"""
    for d in (os.path.join(game, 'ashita', 'addons', 'xihdui'), os.path.join(game, 'addons', 'xihdui'), os.path.join(game, 'windower', 'addons', 'xihdui')):
        if os.path.isdir(d): return d

def find_game(given, addon, work, ask=True):
    """the game folder: given; else the one this addon folder is in (<game>\\ashita\\addons\\xihdui, Windower's
    <game>\\windower\\addons\\xihdui, or <game>\\addons\\xihdui as HorizonXI's); else local.ps1 beside the repo's README ($game = '...'); else the answer
    given before (<work>\\game.txt); else the registry's; else ask, and keep the answer (ask False: /xh build's window,
    where no one sees a question: the build stops and says how, in the game's chat)"""
    if given: return game_folder(given) or given
    for up in ((os.path.join('..', '..', '..'), os.path.join('..', '..')) if addon else ()):
        g = os.path.abspath(os.path.join(addon, up))
        if is_game(g): return g
    lp = os.path.join(root, 'local.ps1')
    if os.path.exists(lp):
        m = re.search(r"\$game\s*=\s*'([^']+)'", open(lp, encoding='utf-8-sig').read())
        if m: return m.group(1)
    kept = os.path.join(work, 'game.txt')
    if os.path.exists(kept):
        g = game_folder(open(kept, encoding='utf-8').read().strip())
        if g: return g
    for p in registry_games():
        g = game_folder(p)
        if g: return g
    if ask and sys.stdin.isatty():
        try: g = input('Where is the game? (the folder with SquareEnix in it): ').strip().strip('"')
        except EOFError: g = ''
        if game_folder(g):
            os.makedirs(work, exist_ok=True)
            open(kept, 'w', encoding='utf-8').write(game_folder(g))
            return game_folder(g)
        if g: return g
    raise SystemExit('the game was not found (not beside this folder, nor where PlayOnline says it is): run build.cmd '
                     'in a window and answer it, or: build.cmd --game "<the folder with SquareEnix in it>"')

# --- the fonts -------------------------------------------------------------------------------------------------------
ABSENT = set()   # roles with neither their font nor its alternative on this PC

def explain_fonts(found, extra_dirs, mode):
    """what a first build says of the fonts: which each part gets here, that the made-with ones can be installed, and
    which parts have no free one"""
    from asset_registry import FONTS
    get = {f['font']: f['get'] for f in FONTS}
    here_, free, hunt = [], [], []
    for r in fontroles.ROLES:
        p = fontroles.find(r.keys, found) if mode != 'free' else None
        alt = fontroles.find(r.alt_keys, found) if r.alt else None
        (here_ if p else free if alt else hunt).append((r, p or alt))
    say('\nFONTS')
    say('xihdui draws the game\'s letters again from fonts. It comes with free ones, so it works as it is. The fonts it is')
    say('made with are closest to the game: any of those on this PC is used instead of the free one.')
    if here_:
        say('\n  The font xihdui is made with, found on this PC:')
        for r, p in here_: say(f'    {r.draws}: {r.font}')
    if free:
        say('\n  The free font (and the one xihdui is made with, if you have it or want to get it):')
        for r, p in free:
            say(f'    {r.draws}: {r.alt}')
            say(f'        made with {r.font} ({get.get(r.font, "")})')
    if hunt:
        say('\n  No free font for these: they keep the game\'s own letters unless you find the font yourself:')
        for r, p in hunt:
            say(f'    {r.draws}: {r.font}')
            say(f'        {get.get(r.font, "")}')
            if r.alt: say(f'        or {r.alt} ({r.alt_from})')
    say('\n  To use a font later: install it, or put its .ttf or .otf file in')
    say('    ' + (extra_dirs[0] if extra_dirs else 'a fonts folder'))
    say('  then run build.cmd --fonts ask. (docs\\fonts.md has the whole list.)')

def choose_fonts(saved_path, mode, extra_dirs, ask=True):
    """{role: path or None} and {role: 'made-with'|'alternative'|'other'|'none'}, asked or from the saved answers
    (ask False: /xh build's window, behind the game, where no one sees a question: a part with no saved answer takes the
    recommended font, as Enter at the question does)"""
    found = fontroles.scan(extra_dirs)
    saved = json.load(open(saved_path, encoding='utf-8')) if os.path.exists(saved_path) else {}
    chosen = {}
    ask_all = mode == 'ask'
    auto = mode in ('recommended', 'free') or not sys.stdin.isatty() or (not ask and mode != 'ask')
    def better_now(r):
        """a part that took none or the free font for want of a better one (never declined it): the made-with font, or
        for none the free one, on this PC now (installed since): chosen again, as the in-game message says"""
        old = saved[r.key]
        if old.get('declined') or old['kind'] not in ('none', 'alternative'): return False
        if fontroles.find(r.keys, found): return True
        return old['kind'] == 'none' and bool(r.alt) and bool(fontroles.find(r.alt_keys, found))
    kept = lambda r: mode == 'saved' and r.key in saved and (saved[r.key]['kind'] == 'none' or os.path.exists(saved[r.key].get('path') or '')) and not (
        # (xihdui is made with another font here since: chosen again, where that one is on this PC)
        saved[r.key]['kind'] == 'made-with' and fontroles.find(r.keys, found) and fontroles.name_of(saved[r.key]['path']) != fontroles.name_of(fontroles.find(r.keys, found))) and not better_now(r)
    if not all(kept(r) for r in fontroles.ROLES):
        explain_fonts(found, extra_dirs, mode)
        if not ask and mode != 'ask': say('\n(started from the game: building with these; build.cmd --fonts ask chooses them part by part)')
        if not auto and not ask_all:
            try: a = input('\nEnter to build with these, or c to choose part by part: ').strip().lower()
            except EOFError: a = ''
            if a != 'c': auto = True
        if not auto:
            say('\nFor each part: the font xihdui is made with, the free one, another font of yours (not tested: it may look')
            say('wrong), or none (the game\'s own letters).')
    for r in fontroles.ROLES:
        mine, alt = fontroles.find(r.keys, found), (fontroles.find(r.alt_keys, found) if r.alt else None)
        rec = ('made-with', mine) if mine else ('alternative', alt) if alt else None
        if mode == 'free': rec = ('alternative', alt) if alt else None   # (the release test: the free fonts only)
        if not mine and not alt: ABSENT.add(r.key)                       # (neither on this PC: told of in game, if the role says)
        old = saved.get(r.key)
        if kept(r): chosen[r.key] = old; continue
        if auto:
            if rec: chosen[r.key] = {'kind': rec[0], 'path': rec[1]}
            elif r.required: raise SystemExit(f'no font for {r.draws}: install {r.font}' + (f' or {r.alt}' if r.alt else '') + ', or run build.cmd and pick one')
            else: chosen[r.key] = {'kind': 'none', 'path': None}
            continue
        say(f'\n{r.draws}:')
        opts = [('made-with', mine, f'{r.font} (xihdui is made with it)' + (f': found, {mine}' if mine else ': not found'))]
        if r.alt and r.alt != r.font: opts.append(('alternative', alt, f'{r.alt} (free, {r.alt_from})' + (': comes with xihdui' if alt and alt.startswith(fontroles.FREE) else f': found, {alt}' if alt else ': not found')))
        opts.append(('other', None, 'another font file (not tested)'))
        if not r.required: opts.append(('none', None, 'none: keep the game\'s own letters here'))
        for i, (k, p, label) in enumerate(opts, 1):
            say(f'  {i}. {label}' + ('   <- recommended' if rec and k == rec[0] else ''))
        while True:
            dflt = str(next(i for i, o in enumerate(opts, 1) if o[0] == rec[0])) if rec else '' if r.required else str(len(opts))
            try: a = input(f'  choice [{dflt}]: ' if dflt else '  choice: ').strip() or dflt
            except EOFError:   # (no one to answer: the recommended one, else none)
                if not dflt and r.required: raise SystemExit(f'no font for {r.draws}: run build.cmd and pick one')
                a = dflt or str(len(opts)); say(a)
            if not a.isdigit() or not 1 <= int(a) <= len(opts): continue
            k, p, _ = opts[int(a) - 1]
            if k == 'other':
                p = input('  the font file (.ttf or .otf): ').strip().strip('"')
                if not os.path.exists(p): say('  not found'); continue
            if k in ('made-with', 'alternative') and not p: say('  that font is not on this PC: install it first, or pick another'); continue
            chosen[r.key] = {'kind': k, 'path': p}
            if mine and k != 'made-with': chosen[r.key]['declined'] = True   # (not told of again at each build)
            break
    os.makedirs(os.path.dirname(saved_path), exist_ok=True)
    text = json.dumps(chosen, indent=1)
    try: same = open(saved_path, encoding='utf-8').read() == text
    except OSError: same = False
    if not same: open(saved_path, 'w', encoding='utf-8').write(text)   # (written only when the choice changed: every
                                                                        # step made from the fonts is dated by it)
    return {k: v['path'] for k, v in chosen.items()}, {k: v['kind'] for k, v in chosen.items()}

def builder_fingerprint():
    """a hash of the builder's own files: its scripts (tools, ui, fonts) and the pictures it ships (ui\\prompts,
    ui\\art); not what it makes (out\\, build\\)"""
    import hashlib
    h = hashlib.sha256()
    for top in ('tools', 'ui', 'fonts'):
        for d, dirs, files in os.walk(os.path.join(root, top)):
            dirs[:] = sorted(x for x in dirs if x not in ('out', 'build', '__pycache__'))
            for n in sorted(files):
                if n.endswith('.py') or (top != 'tools' and n.lower().endswith(('.png', '.jpg', '.json'))):
                    p = os.path.join(d, n)
                    h.update(os.path.relpath(p, root).replace(os.sep, '/').encode()); h.update(open(p, 'rb').read())
    return h.hexdigest()

# --- the steps -------------------------------------------------------------------------------------------------------
class Build:
    def __init__(s, a, fonts):
        s.a, s.fonts, s.W = a, fonts, a.work
        s.builder_changed = False
        s.env = dict(os.environ, XIHDUI_FONTS=json.dumps(fonts))
        import stepcache
        s.cache = stepcache.Cache(root, a.work, fonts)

    def py(s, *args, quiet=True, show=None):
        """runs one of the scripts (from fonts\\, as build_all.ps1 did); prints its lines matching `show` (and, with
        XIHDUI_TIMES set, how long it took)"""
        t0 = time.time()
        prof = os.environ.get('XIHDUI_PROFILE')   # (a developer's: that script run under cProfile, its profile in the work folder)
        pre = ['-m', 'cProfile', '-o', s.w(os.path.basename(str(args[0])) + '.prof')] if prof and prof == os.path.basename(str(args[0])) else []
        if pre:
            r = subprocess.run([sys.executable, '-I'] + pre + [str(x) for x in args], cwd=fontsdir, env=s.env,
                               capture_output=True, text=True, encoding='utf-8', errors='replace')
            code, out, err = r.returncode, r.stdout, r.stderr
        else: code, out, err = s.cache.run(args, fontsdir, s.env, sys.executable)
        if os.environ.get('XIHDUI_TIMES'): say(f'  [{time.time() - t0:6.1f} s] ' + ' '.join(os.path.basename(str(a)) for a in args[:3]))
        if code:
            say(out[-3000:], err[-3000:])
            raise SystemExit(f'{os.path.basename(str(args[0]))} failed')
        for line in out.splitlines():
            if not quiet or (show and re.search(show, line)): say('  ' + line)
        return out

    def py_together(s, calls, show=None):
        """runs several of the scripts at once (each one core's work, none needing another's output), then prints each
        one's lines as py does, in the order given"""
        t0 = time.time()
        # (the workers shared between them, each worker one thread: together no more than lowprio.jobs())
        env = dict(s.env, XIHDUI_JOBS=str(max(1, lowprio.jobs() // len(calls))), OPENBLAS_NUM_THREADS='1')
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(len(calls)) as ex:
            outs = [(args,) + r for args, r in zip(calls, ex.map(lambda c: s.cache.run(c, fontsdir, env, sys.executable), calls))]
        if os.environ.get('XIHDUI_TIMES'): say(f'  [{time.time() - t0:6.1f} s] together: ' + ', '.join(os.path.basename(str(a[0])) for a in calls))
        for args, code, out, err in outs:
            if code:
                say(out[-3000:], err[-3000:])
                raise SystemExit(f'{os.path.basename(str(args[0]))} failed')
        for args, code, out, err in outs:
            for line in out.splitlines():
                if show and re.search(show, line): say('  ' + line)

    def w(s, *p): return os.path.join(s.W, *p)
    def has(s, *p): return os.path.exists(s.w(*p))

    def fresh(s, outs, ins):
        """is everything in outs there and newer than everything in ins (missing inputs ignored)?"""
        if s.a.force or s.builder_changed: return False
        outs = [o if os.path.isabs(o) else os.path.join(fontsdir, o) for o in outs]
        if not all(os.path.exists(o) for o in outs): return False
        made = min(os.path.getmtime(o) for o in outs)
        for i in ins:
            if not i: continue
            i = i if os.path.isabs(i) else os.path.join(fontsdir, i)
            if os.path.exists(i) and os.path.getmtime(i) > made: return False
        return True

def run(a):
    addon = os.path.abspath(a.install) if a.install else None
    a.work = os.path.abspath(a.work)
    a.game = find_game(a.game, addon, a.work, ask=not a.from_game)
    if not is_game(a.game): raise SystemExit(f'the game is not in {a.game} (no SquareEnix\\FINAL FANTASY XI\\ROM\\119\\51.DAT)')
    os.makedirs(a.work, exist_ok=True)
    extra = [d for d in (os.path.join(addon, 'fonts') if addon else None, os.path.join(a.work, 'extfonts')) if d and os.path.isdir(d)]
    fonts, kinds = choose_fonts(os.path.join(a.work, 'fonts.json'), a.fonts, extra, ask=not a.from_game)
    t0 = time.time()
    say(f'\nbuilding xihdui {VERSION}\'s HD files from {a.game}')
    rom = os.path.join(a.game, 'SquareEnix', 'FINAL FANTASY XI', 'ROM')
    dat = os.path.join(rom, '119', '51.DAT')
    there = addon or addon_folder(a.game)                # (a clone's build: what the installed xihdui saved)
    harvested = a.harvested or (os.path.join(there, 'ref') if there else None)
    written, changed, missing = game_refs.extract(a.game, os.path.join(a.work, 'ref'), harvested)
    say(f'  {len(written)} of the game\'s textures read' + (f'; changed by a game update (check them in game): {", ".join(changed)}' if changed else ''))
    if missing: say(f'  not yet saved from the game\'s memory ({", ".join(missing)}): load xihdui in game and look around, then build again')
    b = Build(a, fonts)
    flagdir = a.flags or (os.path.join(addon, 'flags') if addon else None)        # (the nations' crests: the player's flag pictures)
    flagdir = flagdir if flagdir and os.path.isdir(flagdir) else '-'
    sys.path.insert(0, os.path.join(here, '..', 'ui'))
    import crests
    picks = {n: crests.pick(flagdir, n) for n in crests.NAMES}
    stamp = os.path.join(a.work, 'crests.txt'); said = '; '.join(f'{n} {p}' for n, p in sorted(picks.items()))   # (which picture each crest is made from:
    if not os.path.exists(stamp) or open(stamp, encoding='utf-8').read() != said:                     # changed, every step with a crest is made again)
        open(stamp, 'w', encoding='utf-8').write(said)
    crestpics = [p for p in picks.values() if p] + [stamp]
    # the builder itself (its scripts and the art it ships) by content, not by date: a release's files keep the dates
    # stored in its zip, older than what the last build made, so after an update every step would look up to date.
    # Changed since the last build that finished: every step made again
    stamp, fp = os.path.join(a.work, 'builder.fingerprint'), builder_fingerprint()
    try: b.builder_changed = open(stamp, encoding='utf-8').read().strip() != fp
    except OSError: b.builder_changed = True
    only = set(a.only.split(',')) if a.only else None      # (tools\try.py: just these HD pictures made again)
    if only: b.builder_changed = False
    if b.builder_changed: say('  the builder changed since the last build (or there was none): every step is made again')
    W, w, has, fresh, py = a.work, b.w, b.has, b.fresh, b.py
    F = lambda k: fonts.get(k)
    names, dmg, small = F('names'), F('damage'), F('menu')
    lib = ['measure.py', 'small_font.py', 'small_render.py', 'ffxitex.py', 'otkern.py', os.path.join('..', 'tools', 'textures.py')]
    # 1. the game's glyphs: nameplate cells (measure.py), the big damage digits (dmg_glyphs.py), the small font
    say('  the game\'s letters')
    if not fresh([w('glyphs.json')], [dat] + lib): py('measure.py', dat, W)
    if not fresh([w('dmg', 'glyphs.json')], [dat, 'dmg_glyphs.py'] + lib): py('dmg_glyphs.py', dat, w('dmg'))
    if not fresh([w('small_font.json')], [dat] + lib): py('small_font.py', dat, w('small_font.json'), w('small_font.png'))
    # 2. per-glyph fits (the slow part), each against its font: a new font choice is a newer input
    fj = os.path.join(a.work, 'fonts.json')
    # (the two fits are each one core's work and write different files: run together, the first build is ~2.5 min shorter)
    fits = []
    if not a.skip_fits and not fresh([w('glyph_fit.json'), w('hd4_cells.npz')], ['fit_glyphs.py', names, w('glyphs.json'), fj]):
        fits.append(('fit_glyphs.py', w('glyphs.json'), names, '0.0', '0.25', '2.4', W))
    if not a.skip_fits and not fresh([w('glyph_fit_dmg.json'), w('hd4_cells_dmg.npz')], ['fit_glyphs.py', dmg, w('dmg', 'glyphs.json'), fj]):
        fits.append(('fit_glyphs.py', w('dmg', 'glyphs.json'), dmg, '0.0', '0.25', '1.0', W, '--caps', '35', '--margin', '1.0', '1.0',
                     '--radius', '1.0', '--gradient', '1.0', '0.775', '--outlum', '0.0', '--prefix', '_dmg'))
    if fits:
        say('  fitting the names\' letters and the damage numbers\' digits' if len(fits) == 2 else
            '  fitting the names\' letters' if fits[0][1] == w('glyphs.json') else '  fitting the damage numbers\' digits')
        b.py_together(fits, show='mean|outline')
    # 3. the HD sheet (draw-time swap) and the relayout glyph atlas
    say('  the HD sheet and the glyph atlas')
    if not fresh([w('xh_sheet.bin')], ['build_hd_sheet.py', w('hd4_cells.npz'), w('hd4_cells_dmg.npz'), w('glyphs.json'), w('dmg', 'glyphs.json'), dat]):
        py('build_hd_sheet.py', dat, w('hd4_cells.npz'), w('glyphs.json'), 'unused', w('atlas_preview.png'), '--atlas', w('xh_sheet.bin'),
           '--extra', w('hd4_cells_dmg.npz'), w('dmg', 'glyphs.json'))
    ref = lambda n: w('ref', n + '.tex')
    hasref = lambda n: os.path.exists(ref(n))
    titlefont = F('titles')
    # the window titles' letters (menu2fon): their sheet's map, read by the label and atlas steps below (set 4)
    titles = hasref('menu2fon') and titlefont
    if titles and not fresh([w('title_font.json')], ['title_font.py', ref('menu2fon')] + lib):
        py('title_font.py', ref('menu2fon'), w('title_font.json'), w('title_font.png'))
    # the title screen's button letters: a glyph set of their own (set 5: upright)
    labfont = F('labels')
    labels = titles and hasref('titlelabels') and labfont
    if labels and not fresh([w('label_font.json')], ['label_font.py', 'title_font.py', ref('titlelabels')]):
        py('label_font.py', ref('titlelabels'), w('label_font.json'), w('label_font.png'))
    # set 7, the text-input sheet the macro book's and palette's buttons are lettered from
    macro = labels and hasref('wordtool')
    if macro and not fresh([w('macro_font.json')], ['wordtool_font.py', w('label_font.json'), ref('wordtool')]):
        py('wordtool_font.py', ref('wordtool'), w('label_font.json'), w('macro_font.json'))
    # the character list's information (World, Race, Job, the name): a brush script, set 6
    infofont = F('charinfo')
    info = labels and hasref('charinfo') and infofont
    cells = labels and hasref('charinfo') and not infofont          # (no font: only known by its own letters, for the Change View hint)
    if (info or cells) and not fresh([w('charinfo_font.json')], ['charinfo_font.py', ref('charinfo')]):
        py('charinfo_font.py', ref('charinfo'), w('charinfo_font.json'), w('charinfo_font.png'))
    prompts = glob.glob(os.path.join(root, 'ui', 'prompts', '*.png'))
    atlas_in = prompts + ['make_glyph_atlas.py', w('glyphs.json'), w('glyph_fit.json'), w('dmg', 'glyphs.json'), w('glyph_fit_dmg.json'),
                          w('small_font.json'), w('title_font.json'), w('label_font.json'), w('charinfo_font.json'), 'small_render.py', 'titles_narrow.json',
                          names, dmg, small, titlefont, labfont, infofont, fj, ref('charinfo')] + lib + ([w('macro_font.json')] if macro else [])
    if not fresh([w('xh_glyphs.bin')], atlas_in):
        # sets 4-7 (--titles): the window titles' letters; the title screen's button letters; the character list's
        # information; 7, the macro book's and palette's buttons and the software keyboard (numbered: one not made, the
        # information's without its font, leaves its number empty)
        args = ['--set', w('glyphs.json'), w('glyph_fit.json'), names, '19', 'names', '--set', w('dmg', 'glyphs.json'), w('glyph_fit_dmg.json'), dmg, '35', 'none',
                '--small', w('small_font.json'), dat, f'{small}@weight=0.1667', 'game', '--small', w('small_font.json'), dat, f'{small}@weight=0.1667', 'natural']
        # (its E and r narrower: "Ear" on the equipment slots, as narrow as the game's, overlapped; all a quarter of a texel lower,
        # where the game's letters sit on the screen)
        narrow = '@fitfile=titles_narrow.json' if titlefont and fontroles.name_of(titlefont) in ('bookmanoldstylebold', 'texgyrebonumbold') else ''
        if titles: args += ['--titles', w('title_font.json'), dat, f'{titlefont}@upright=3@leanall=1@fit=0@radius=1.2@outline=0.08@fill=0.94@drop=0.27{narrow}']
        if labels: args += ['--titles', w('label_font.json'), dat, f'{labfont}@fit=0@fill=0.94']
        if info: args += ['--titles', w('charinfo_font.json'), dat, f'{infofont}@fit=0@fill=0.9@radius=0.6@outline=0.0']
        elif cells: args += ['--cells', w('charinfo_font.json'), ref('charinfo')]
        elif macro: args += ['--no-titles']
        if info or macro: args += ['--titles', w('macro_font.json') if macro else w('label_font.json'), dat, f'{labfont}@fit=0@fill=0.94']
        py('make_glyph_atlas.py', w('xh_glyphs.bin'), w('glyph_atlas_preview.png'), *args)
        py('preview_names.py', dat, w('xh_glyphs.json'), w('xh_glyphs.bin'), w('names_preview.png'), 'sqex', '1.5', '3')
    # 4. HD replacements for the game's textures (xh_textures.bin), each from its texture in ref\
    say('  the HD pictures')
    os.makedirs(w('ui'), exist_ok=True)
    U = lambda n: w('ui', n + '.png')
    uip = lambda n: os.path.join('..', 'ui', n + '.py')
    # an art step only when something it is made from changed: the files named in its arguments, the art scripts
    # (any of them: they share helpers) and tools\textures.py. A build with nothing changed then makes nothing again.
    art_deps = glob.glob(os.path.join(here, '..', 'ui', '*.py')) + [os.path.join(here, 'textures.py')]
    import pieces
    drawn = pieces.drawn()
    def isfile(x): return isinstance(x, str) and os.path.isfile(x if os.path.isabs(x) else os.path.join(fontsdir, x))
    def drawn_files(stems): return [f for n in stems for _, _, f, _ in drawn.get(n, [])]
    def stale(stems, ins): return bool(only and only & set(stems)) or not fresh([U(n) for n in stems], ins + drawn_files(stems))
    def put_drawn(stems):
        for n in stems:
            if n in drawn: pieces.apply(U(n), drawn[n], w('ref'))
    # A picture's step that fails (a game update that changed its texture's size or cells, say) is said, its pictures
    # deleted (a half-made one must not look made next time) and kept out of the pack, and the build goes on: the
    # game's own picture stays there, and xihdui says so in game. Only the letters (above) are needed for the rest.
    failed, tells = set(), []
    def soft(outs, run):
        try:
            run(); return True
        except (SystemExit, Exception) as e:
            if only: raise                                # (tools\try.py, working on a piece: stopped, as before)
            what = ', '.join(os.path.splitext(os.path.basename(o))[0] for o in outs)
            for o in outs:
                if os.path.exists(o): os.remove(o)
            failed.update(os.path.abspath(o) for o in outs)
            say(f'  {what}: not made ({e.code if isinstance(e, SystemExit) else type(e).__name__ + ": " + str(e)}): the game\'s own picture stays there')
            tells.append(what)
            return False
    def mk(outs, *args, show=None, ins=(), hard=False):
        made = lambda x: x in outs or 'preview' in os.path.basename(x)      # (a preview it writes is an output too)
        stems = [os.path.splitext(os.path.basename(o))[0] for o in outs]
        if only and not only & set(stems) and all(os.path.exists(o) for o in outs): return
        over = [(o, drawn[n]) for o, n in zip(outs, stems) if n in drawn]          # (a person's picture in its place: ui\art\pieces)
        if (only and only & set(stems)) or not fresh(outs, [x for x in args if isfile(x) and not made(x)] + art_deps + list(ins) + drawn_files(stems)):
            def run():
                py(*args, show=show)
                for o, l in over: pieces.apply(o, l, w('ref'))
            if hard: run()                                # (its caller says why it failed: PlayOnline missing)
            else: soft(outs, run)
    # which picture stands for which texture: tools\texture_table.py, in its order; each step below says which pairs it made
    import texture_table
    used = {}                                            # (mark, texture) -> the HD picture made for it this build
    pics = {(m, t): q for m, t, q, _ in texture_table.TEXTURES}
    def use(mark, n, pic=None):
        if (mark, n) not in pics: raise SystemExit('build: a pair tools/texture_table.py does not list: %s %s' % (mark, n))
        if os.path.abspath(pic or U(pics[(mark, n)])) in failed: return   # (not made: the game's own stays)
        used[(mark, n)] = pic or U(pics[(mark, n)])
    def drop(mark, n): used.pop((mark, n), None)
    if titles:
        titlespec = f'{titlefont}@upright=6'
        if not os.path.exists(w('title_fit.json')) or (not a.skip_fits and not fresh([w('title_fit.json')], ['fit_small.py', w('title_font.json'), fj] + lib)):
            soft([w('title_fit.json'), U('menu2fon')], lambda: py('fit_small.py', w('title_font.json'), titlespec, w('title_fit.json'), w('title_fit.png'), '--width-only', show='mean'))
        caps = glob.glob(w('captures', '*.txt'))
        if caps: mk([w('title_rects.json')], 'title_rects.py', w('title_font.json'), w('title_rects.json'), *caps)
        # (the two write one picture, the second over the first: made again together)
        logo = os.path.join(here, '..', 'ui', 'art', 'playonline.png')   # (menu2fon_extras reads these two itself)
        if stale(['menu2fon'], [ref('menu2fon'), w('title_font.json'), w('title_fit.json'), titlefont, 'titles.py', logo, F('abbrev'), ref('charinfo'), os.path.join(here, '..', 'fonts', 'charinfo_art.py')] + art_deps):
            def run():
                py(uip('titles'), ref('menu2fon'), w('title_font.json'), titlespec, w('title_fit.json'), U('menu2fon'))
                py(uip('menu2fon_extras'), ref('menu2fon'), U('menu2fon'), '--title', w('title_font.json'), titlespec)     # the rest of the sheet: abbreviations, dots, signs, rank letters
                put_drawn(['menu2fon'])
            soft([U('menu2fon')], run)
        use('text4', 'menu2fon')                                         # 4: the title letters' glyph set
        if hasref('georun') and F('abbrev'):                             # the sheet GEO and RUN were added to
            mk([U('georun')], uip('menu2fon_extras'), '--georun', ref('georun'), U('georun'), ins=[F('abbrev')])
            use('', 'georun')
    if hasref('buttons'):                                                # the menu buttons, the game's shading in HD
        tb = ['--title', ref('titlebutton'), U('titlebutton')] if hasref('titlebutton') else []
        mk([U('buttons')] + ([U('titlebutton')] if tb else []), uip('buttons'), ref('buttons'), U('buttons'), w('ui', 'buttons_preview.png'), *tb, show='pieces')
        use('', 'buttons')
        if tb: use('titlebtn', 'titlebutton')
    photos = [w('ref', 'token_photo.jpg'), w('ref', 'token_photo2.jpg')]
    token = os.path.join(here, '..', 'ui', 'art', 'token.png')          # the security token, made from Square Enix's
    if hasref('token') and all(os.path.exists(p) for p in photos):     # pictures by ui\securetoken.py; with them
        if stale(['token'], [uip('securetoken'), ref('token')] + photos):   # beside the refs it is made again
            soft([U('token')], lambda: (py(uip('securetoken'), ref('token'), *photos, U('token')), put_drawn(['token'])))
        use('token', 'token')
    elif hasref('token') and os.path.exists(token):                     # else the one in ui\art (a release's)
        use('token', 'token', token)
    logoart = os.path.join(here, '..', 'ui', 'art', 'logo.png')         # the title screen's logo
    if hasref('titlwin') and os.path.exists(logoart):
        mk([U('titlwin')], uip('logo'), ref('titlwin'), logoart, U('titlwin'), *([F('copyright')] if F('copyright') else []), ins=[uip('copyright')])
        use('logo', 'titlwin')
    bannerart = os.path.join(here, '..', 'ui', 'art', 'banners.png')     # its expansion banners, and two more the game has none for
    if os.path.exists(bannerart) and all(hasref('banners%d' % i) for i in (1, 2, 3)):
        for i in (1, 2, 3):
            mk([U('banners%d' % i)], uip('banners'), bannerart, str(i), U('banners%d' % i)); use('banner', 'banners%d' % i)
        mk([U('banners4')], uip('banners'), bannerart, '4', U('banners4')); use('extra', 'banners3')
    if hasref('chattab'):                                                # the chat window's tabs
        mk([U('chattab')], uip('tabs'), ref('chattab'), U('chattab'), ins=[os.path.join(here, '..', 'ui', 'icons128.py')])
        use('keep:tabs', 'chattab')
    os.makedirs(w('pol'), exist_ok=True)                 # (pictures made from the player's PlayOnline)
    try: mk([w('pol', 'sphere.png')], uip('pol_icons'), '--sphere', a.game, w('pol', 'sphere.png'), ins=[uip('pol_icons')], hard=True)
    except SystemExit: say('  no PlayOnline wallpaper on this PC: the blue sphere stays the game\'s')
    polart = [f for f in [w('pol', 'sphere.png')] if os.path.exists(f)]
    if hasref('warning'):                                                # the warning triangle: PlayOnline's
        try:
            mk([U('warning')], uip('pol_icons'), '--warning', ref('warning'), a.game, U('warning'), hard=True); use('', 'warning')
        except SystemExit: say('  no PlayOnline help pictures on this PC: the warning triangle stays the game\'s')
    if hasref('icons128'):                                               # the small icon sheet: enlarged, the music note drawn again
        # (with no font for the note, "none": the note stays the game's, the rest of the sheet is still made)
        mk([U('icons128')], uip('icons128'), ref('icons128'), U('icons128'), F('symbols') or '-', flagdir, w('pol'), ins=polart + crestpics + [os.path.join(here, '..', 'ui', p) for p in ('hud.py', 'gm_sign.py', 'ball_icons.py', 'art/metal_ball.png')] + [fj] + glob.glob(os.path.join(here, '..', 'ui', 'art', 'question_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'orb_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'dots_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'star_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'chest_cg.png')) + [os.path.join(here, '..', 'ui', 'art', n) for n in ('offline_flat.png', 'wakaba.png', 'globe_cg.png', 'linkpearl.png', 'banner_red.png', 'banner_blue.png')] + [ref('ustatshd')])   # (its balls: hud's sphere; the GM sign; the nameplate sheet's large cells)
        use('', 'icons128')
        yellow = os.path.join(here, '..', 'ui', 'art', 'orb_yellow.png')   # (the yellow "!": ui\blender_orb.py's piece yellow)
        if os.path.exists(yellow): use('extra', 'icons128', yellow)
    if hasref('mesicon'):                                                # the menus' small blue round icons: PlayOnline's own, twice the size
        try:
            mk([U('mesicon')], uip('pol_icons'), ref('mesicon'), a.game, U('mesicon'), hard=True); use('', 'mesicon')
        except SystemExit: say('  no PlayOnline on this PC: the menus\' small blue icons stay the game\'s')
    if hasref('msgicon'):                                                # the Friend List's online status: flat, drawn anew
        mk([U('msgicon')], uip('flat_icons'), ref('msgicon'), U('msgicon')); use('', 'msgicon')
    if hasref('itempearl'):                                              # the Linkpearl item's icon: the nameplate's pearl, moved to its place
        mk([U('itempearl')], uip('item_linkpearl'), ref('itempearl'), U('itempearl'), ins=[os.path.join(here, '..', 'ui', 'art', 'linkpearl.png')])
        use('', 'itempearl')
    if hasref('ustatshd'):                                               # the nameplate icons: enlarged, the GM sign and the question mark drawn again
        mk([U('ustatshd')], uip('gm_sign'), ref('ustatshd'), U('ustatshd'), flagdir, w('pol'), ins=polart + crestpics + [os.path.join(here, '..', 'ui', p) for p in ('icons128.py', 'hud.py', 'ball_icons.py', 'art/metal_ball.png')] + [fj] + glob.glob(os.path.join(here, '..', 'ui', 'art', 'question_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'orb_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'dots_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'info_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'linkpearl.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'star_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'se_ball.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'globe_cg.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'wakaba.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'offline_flat.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'mark_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'chest_cg.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'banner_*.png')) + glob.glob(os.path.join(here, '..', 'ui', 'art', 'flag_*.png')))   # (its font: the gmsign role's, fonts.json; the question mark's pictures)
        use('', 'ustatshd')
    if labels:                                                           # the title screen's letters: xihdui draws them (set 5)
        mk([U('titlelabels')], 'label_font.py', '--png', ref('titlelabels'), U('titlelabels'))
        use('text5', 'titlelabels')
        if macro: use('text7', 'wordtool')
        if info:                                                         # the character list's information (set 6)
            mk([U('charinfo')], 'charinfo_art.py', ref('charinfo'), infofont, U('charinfo'))
            use('text6', 'charinfo')
    if cells:                                                            # (the sheet as it is: xihdui reads "Face" on it, for the hint)
        if not fresh([U('charinfo')], [ref('charinfo')]):
            from PIL import Image
            from textures import load as load_tex
            soft([U('charinfo')], lambda: Image.fromarray(load_tex(ref('charinfo'))[0], 'RGBA').save(U('charinfo')))
        use('info', 'charinfo')
    # the big font (the chat log, the Help line): its whole sheet, Japanese too, at 2x
    rodin, bigl = F('kana'), F('biglatin')
    if hasref('bigfont') and rodin:
        bigouts = [w('bigfont_map.json'), U('bigfont'), w('xh_bigfont.bin')]
        if not fresh([w('bigfont_map.json')], ['bigfont_map.py', ref('bigfont'), rodin]):
            soft(bigouts, lambda: py('bigfont_map.py', ref('bigfont'), rodin, w('bigfont_map.json')))
        if os.path.exists(w('bigfont_map.json')) and not fresh([U('bigfont'), w('xh_bigfont.bin')], ['bigfont_hd.py', w('bigfont_map.json'), ref('bigfont'), os.path.join('..', 'tools', 'textures.py'), 'otkern.py', rodin, bigl]):
            soft(bigouts, lambda: py('bigfont_hd.py', ref('bigfont'), w('bigfont_map.json'), rodin, U('bigfont'), w('xh_bigfont.bin'), *([bigl] if bigl else [])))
        use('dxt5', 'bigfont')
    cors = F('chancery')
    if hasref('compass') and cors:                                       # the compass letters
        mk([U('compass')], uip('compass'), ref('compass'), cors, U('compass'), w('ui', 'compass_preview.png'))
        use('', 'compass')
    w1 = {'win1bg': 'background', 'hline': 'line', 'hcorner': 'line', 'win1side': 'clear',   # window type 1, recreated
          'background': 'background', 'hframe': 'line', 'corner': 'line', 'vframe': 'clear', # (its pieces in two formats)
          'win3bg': 'background'}                                                            # window type 3's stripes
    w1args = [f'{k}:{ref(n)}' for n, k in w1.items() if hasref(n)]
    if w1args:
        have = [n for n in w1 if hasref(n)]
        if stale(have, [ref(n) for n in have] + art_deps): soft([U(n) for n in have], lambda: (py(uip('window1'), w('ui'), *w1args), put_drawn(have)))
        for n in w1:
            if hasref(n): use('', n)
        for n in ('corner', 'hcorner'):                                  # the corners' copies for the game's faded draws
            if hasref(n): mk([U(n + '_faded')], uip('window1'), w('ui'), 'faded:' + ref(n), ins=[ref(n)]); use('faded', n)
    exclaim = glob.glob(os.path.join(here, '..', 'ui', 'art', 'exclaim.png'))
    for kind, n in (('icons', 'icons256'), ('parts', 'parts'), ('netarrow', 'netarrow'), ('bars', 'bars'), ('compassring', 'compassring'),
                    ('compassdot', 'compassdot'), ('scroll', 'scroll'), ('markers', 'markers'), ('maparrow', 'maparrow'),
                    ('bracket', 'at_open'), ('bracket', 'at_close'), ('markblue', 'markblue'), ('itemslot', 'itemslot'), ('slant', 'slant')):    # HUD pieces (ui\hud.py)
        mark = {'bars': 'bars', 'scroll': 'scroll', 'markers': 'markers', 'icons': 'keep'}.get(kind, '')
        # (the chat's green bracket ball is the compass dot's texture: the compass dot's picture is the one used, the
        # bracket's never is; waiting on the project author's decision, 2026-10-28)
        if n == 'at_open': mark = 'dup'
        # (maparrow also reads markers.tex beside its own)
        if hasref(n): mk([U(n)], uip('hud'), kind, ref(n), U(n), ins=[ref('markers'), ref('cursor'), uip('cursor')] if kind == 'maparrow' else [uip('net_arrow')] if kind == 'netarrow' else exclaim if kind == 'bars' else []); use(mark, n)
    # (the player's map point: the arrow sheet's other picture, drawn where the game tints that cell red (dll/xh/draw.c);
    # the sheet's own cell is a frame of the Wide Scan arrow)
    if hasref('maparrow') and hasref('markers'): mk([U('maparrow_player')], uip('hud'), 'maparrow_player', ref('maparrow'), U('maparrow_player'), ins=[ref('markers')]); use('extra', 'maparrow')
    # the item badges (itemgenr: Aug, Rare, Ex, Tmp; itm2genr: Alt, Rare, Ex, Tmp): rendered balls with the game's
    # letters drawn again printed on them (ui\art\badges), in each badge's colours; no font
    passes = sorted(glob.glob(os.path.join(here, '..', 'ui', 'art', 'badges', '*.png')))
    for sheet in ('itemgenr', 'itm2genr'):
        if hasref(sheet):
            mk([U(sheet)], uip('badges'), ref(sheet), 'pixel', U(sheet), sheet, ins=passes + [os.path.join(here, '..', 'ui', p) for p in ('hud.py', 'menu2fon_extras.py')])
            use('', sheet)
    # the nations' crests: from the flag pictures the player put in the flags folder (fuzzyren's HD flags: credit the
    # artist), else xihdui's own (ui\art\crests); a nation with neither keeps the game's
    sys.path.insert(0, os.path.join(here, '..', 'ui'))
    import crests
    made = []
    for n, nation in crests.TEXTURES:
        pic = picks[nation]
        if not hasref(n) or not pic: continue
        mk([U(n)], uip('crests'), ref(n), nation, flagdir, U(n), ins=[pic, stamp])
        use('', n); made.append(nation + ('' if os.path.dirname(pic) == crests.OURS else ' (yours)'))
    say('  nations\' crests: ' + (', '.join(made) if made else 'the game\'s'))
    # the title screen letters' sheet (set 7, "wordtool") is the icons' texture too, and xihdui uses the first picture
    # for a texture: the letters' one, with the triangles from the icons' (texels 240-256, 80-108, 4 a texel). It is
    # the label sheet at half size only in places: its text-entry grid and the software keyboard's symbols (accents,
    # the guillemets) are its own, its key icons drawn (ui\keymarks.py). Wherever its texels differ from the label sheet's halved,
    # its own, enlarged (the label sheet's there showed other symbols on the keyboard's keys)
    def wordtool():
        from PIL import Image
        im = Image.open(U('titlelabels')).convert('RGBA'); ic = Image.open(U('icons256')).convert('RGBA')
        if stale(['wordtool'], [U('titlelabels'), U('icons256'), ref('wordtool'), ref('titlelabels'), uip('keymarks')]):
            import numpy as np
            sys.path.insert(0, os.path.join(here, '..', 'ui'))
            from icons128 import enlarged
            from keymarks import draw as key_icons
            from textures import load as load_tex
            wt, _ = load_tex(ref('wordtool')); tl, _ = load_tex(ref('titlelabels'))
            half = tl.astype(np.float32).reshape(tl.shape[0] // 2, 2, tl.shape[1] // 2, 2, 4).mean((1, 3))
            al = lambda x: x[..., 3:4] / 255
            w32 = wt.astype(np.float32)
            diff = np.abs(w32[..., :3] * al(w32) - half[..., :3] * al(half)).max(-1) + 255 * np.abs(al(w32) - al(half))[..., 0]
            own = diff > 48
            for _ in range(2): own = own | np.roll(own, 1, 0) | np.roll(own, -1, 0) | np.roll(own, 1, 1) | np.roll(own, -1, 1)   # (with a margin)
            k = im.width // wt.shape[1]
            mine = enlarged(wt, k).copy()
            # (their edges made crisp: the enlargement's alpha steepened about its middle, so a symbol, an accent or an
            # arrow keeps the game's shape with an edge a pixel or two wide instead of a blur; the mirrored grave
            # accent, drawn from the acute's cell, with it)
            alpha = mine[..., 3].astype(np.float32) / 255
            mine[..., 3] = (np.clip((alpha - 0.5) * 2.6 + 0.5, 0, 1) * 255 + 0.5).astype(np.uint8)
            base = np.asarray(im).copy()
            m = np.repeat(np.repeat(own, k, 0), k, 1)
            base[m] = mine[m]
            im = Image.fromarray(key_icons(base), 'RGBA')      # (the keyboard's arrows and list icon: drawn)
            im.paste(ic.crop((960, 320, 1024, 432)), (960, 320)); im.save(U('wordtool')); put_drawn(['wordtool'])
    if ('text7', 'wordtool') in used and hasref('icons256'):
        if soft([U('wordtool')], wordtool):          # (not made: the letters' picture alone stands for the texture)
            # (the triangles beside "Locked": a picture of their own, the sheet's other one)
            mk([U('locktri')], uip('locktri'), ref('icons256'), U('locktri'))
            mk([U('tabtri')], uip('tabtri'), U('locktri'), U('tabtri'))
            drop('text7', 'wordtool'); use('keep:text7', 'wordtool'); use('extra', 'wordtool')   # (and the one after "Storage Options" beside it: ui\tabtri.py)
        drop('keep', 'icons256')                                         # (the same texture: one picture, that one)
    # the Target window's side wedges: the parts sheet's other picture, drawn where the game draws its flag that tall
    if hasref('parts') and hasref('bars'): mk([U('wedge')], uip('wedge'), ref('parts'), ref('bars'), U('wedge')); use('extra', 'parts')
    # the bars' and scroll bars' track (the game's glass, its noise smoothed away): their other picture, which xihdui
    # draws the track from (the fill and the rest from the first)
    if hasref('bars'): mk([U('bars_track')], uip('hud'), 'bars_track', ref('bars'), U('bars_track'), ins=([ref('gilitem')] if hasref('gilitem') else []) + exclaim); use('extra', 'bars')
    if hasref('scroll'): mk([U('scroll_track')], uip('hud'), 'scroll_track', ref('scroll'), U('scroll_track')); use('extra', 'scroll')
    if hasref('cursor'):                                                 # the menu cursor's six frames (half a minute)
        n = 'cursor'
        if not (only and n not in only and has(os.path.join('ui', n + '.png'))):
            if (only and n in only) or not fresh([U(n)], [uip('cursor'), ref('cursor')] + [f for _, _, f, _ in drawn.get(n, [])]):
                soft([U(n)], lambda: (py(uip('cursor'), ref('cursor'), U(n)), n in drawn and pieces.apply(U(n), drawn[n], w('ref'))))
        use('cursor', 'cursor')
    # the pairs made, in the table's order (none whose picture was not made: a step that failed after its pair was noted)
    for k in [k for k, v in used.items() if os.path.abspath(v) in failed]: del used[k]
    off = set(used) - {(m, t) for m, t, _, _ in texture_table.TEXTURES}
    if off: raise SystemExit('build: pairs that tools' + chr(92) + 'texture_table.py does not list: %s' % sorted(off))
    pairs = []
    for mark, n, _, _ in texture_table.TEXTURES:
        if (mark, n) in used: pairs += [(mark + ':' if mark else '') + ref(n), used[(mark, n)]]
    # a texture the game made uncompressed (xiperf's no-compression switch) has other bytes: its saved copy
    # ref\<name>_u.tex gets the same HD picture
    more = []
    for i in range(0, len(pairs), 2):
        m = re.match(r'^([a-z0-9]+:)?(.+)\.tex$', pairs[i])
        if m and os.path.exists(m.group(2) + '_u.tex'): more += [(m.group(1) or '') + m.group(2) + '_u.tex', pairs[i + 1]]
    pairs += more
    pair_files = [re.sub(r'^[a-z0-9]+:', '', x) for x in pairs]   # (each with its mark: "keep:", "text4:"...)
    with open(w('xh_textures.txt'), 'w', encoding='utf-8') as f:   # (which picture stands for which texture: tools\probe.py reads it)
        for i in range(0, len(pairs), 2):
            m = re.match(r'^((?:[a-z][a-z0-9]+:)*)(.+)$', pairs[i])
            f.write('%s\t%s\t%s\n' % (m.group(1).rstrip(':'), os.path.abspath(os.path.join(fontsdir, m.group(2))), os.path.abspath(os.path.join(fontsdir, pairs[i + 1]))))
    tex_in = pair_files + [os.path.join(here, 'build_textures.py'), os.path.join(here, 'textures.py')]
    packing = None                                         # (at once with the art check, below)
    if pairs and not fresh([w('xh_textures.bin')], tex_in):
        from concurrent.futures import ThreadPoolExecutor
        packing = ThreadPoolExecutor(1).submit(b.cache.run, (os.path.join('..', 'tools', 'build_textures.py'), w('xh_textures.bin'), *pairs), fontsdir, b.env, sys.executable)
    # (the asset check when a picture, a reference or the check itself changed: its scores file is its output)
    chk_in = tex_in + [os.path.join(here, n) for n in ('assetcheck.py', 'asset_registry.py', 'asset_scores.json')]
    if a.check and pairs:                                  # (every texture replaced is checked, or the registry says why not)
        py(os.path.join('..', 'tools', 'assetaudit.py'), 'textures',
           *sorted({os.path.splitext(os.path.basename(f))[0] for f in pair_files[0::2]}), quiet=False)
    if a.check and pairs and not fresh([w('assetcheck', 'scores.json')], chk_in):
        # every piece checked against the game's at the game's size (docs\ASSET_RULES.md)
        try: py(os.path.join('..', 'tools', 'assetcheck.py'), w('ref'), w('ui'), w('assetcheck'), quiet=False)
        except SystemExit:                                 # (failed: no scores left behind, or the next build would
            if os.path.exists(w('assetcheck', 'scores.json')): os.remove(w('assetcheck', 'scores.json'))   # skip it)
            raise
    if packing:
        code, pout, perr = packing.result()
        if code: say(pout[-3000:], perr[-3000:]); raise SystemExit('build_textures.py failed')
    # the game's help lines (ROM\165\75.DAT) and the big font's advances, for the Help line drawn whole
    hdat = os.path.join(rom, '165', '75.DAT')
    if os.path.exists(hdat):
        game_addon = addon or (os.path.dirname(os.path.abspath(harvested)) if harvested else None)   # (/xh capture's)
        caps = glob.glob(os.path.join(game_addon, 'captures', '*', 'capture.txt')) if game_addon else []
        caps += glob.glob(w('captures', '*.txt'))
        if caps and not fresh([w('bigfont_adv.json')], [os.path.join('..', 'tools', 'bigfont_advances.py')] + caps):
            py(os.path.join('..', 'tools', 'bigfont_advances.py'), w('bigfont_adv.json'), *caps)
        if not fresh([w('xh_help.bin')], [os.path.join('..', 'tools', 'help_index.py'), hdat, w('bigfont_adv.json'), ref('bigfont')]):
            py(os.path.join('..', 'tools', 'help_index.py'), w('xh_help.bin'), hdat, w('bigfont_adv.json'), ref('bigfont'))
    game_refs.harvest_list(w('xh_harvest.txt'))
    with open(w('xh_build.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'version {VERSION}\n')
        for r in fontroles.ROLES: f.write(f'font {r.key} {kinds[r.key]} {fonts.get(r.key) or "-"}\n')
        for n in missing: f.write(f'missing {n}\n')
        for r in fontroles.ROLES:                                        # (xihdui says these in game, on load)
            if r.tell and r.key in ABSENT and not fonts.get(r.key): f.write(f'tell {r.tell}\n')
        if tells: f.write(f'tell The last build couldn\'t make the pictures for {", ".join(tells)}, so they are the game\'s. '
                          f'The build\'s window said why; after a game update, a newer xihdui may be needed.\n')
    built = [n for n in ('xh_sheet.bin', 'xh_glyphs.bin', 'xh_textures.bin', 'xh_bigfont.bin', 'xh_help.bin') if has(n)]
    say(f'  made {", ".join(built)} in {time.time() - t0:.0f} s')
    if b.cache.hits: say(f'  {b.cache.hits} step(s) done before used again ({b.cache.saved:.0f} s of work), {b.cache.made} made')
    b.cache.trim()
    if addon:
        os.makedirs(addon, exist_ok=True)
        for n in built + ['xh_harvest.txt', 'xh_build.txt']: shutil.copyfile(w(n), os.path.join(addon, n))
        say(f'installed into {addon} (in game: /addon reload xihdui)')
    if not only:
      with open(stamp, 'w', encoding='utf-8') as f: f.write(fp + '\n')   # (only once everything was made)
    untested = [r.draws for r in fontroles.ROLES if kinds[r.key] == 'other']
    if untested: say('untested fonts (another font of yours) for: ' + '; '.join(untested))
    for r in fontroles.ROLES:
        if r.tell and r.key in ABSENT and not fonts.get(r.key): say(r.tell)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Builds xihdui\'s HD files from your game and fonts.')
    ap.add_argument('--game'); ap.add_argument('--work', default=os.path.join(fontsdir, 'out'))
    ap.add_argument('--install'); ap.add_argument('--fonts', choices=['ask', 'saved', 'recommended', 'free'], default='saved')
    ap.add_argument('--force', action='store_true'); ap.add_argument('--skip-fits', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--only', help=argparse.SUPPRESS)                # (tools\try.py)
    ap.add_argument('--flags', help='a folder of nation flag pictures for the crests (default: <install>\\flags)')
    ap.add_argument('--harvested', help='where the DLL saved the game\'s textures (default: <install>\\ref)')
    ap.add_argument('--from-game', action='store_true', help=argparse.SUPPRESS)   # (/xh build: tells the addon when done)
    a = ap.parse_args()
    result = 'ok'
    try:
        need_libraries(ask=not a.from_game)
        global fontroles, game_refs, lowprio
        import fontroles, game_refs, lowprio
        lowprio.lower()
        run(a)
    except KeyboardInterrupt: result = 'stopped'
    except SystemExit as e:
        if e.code not in (None, 0): result = str(e.code)
    except Exception as e:
        import traceback; traceback.print_exc(); result = f'{type(e).__name__}: {e}'
    if result != 'ok': say(f'\nthe build stopped: {result}')
    if a.from_game and a.install:
        with open(os.path.join(a.install, 'xh_build_done.txt'), 'w', encoding='utf-8') as f: f.write(result + '\n')
    sys.exit(0 if result == 'ok' else 1)
