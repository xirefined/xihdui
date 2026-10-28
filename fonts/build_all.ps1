# Rebuilds every hdui asset from the game's own files and the installed fonts, then the DLL and all the tests.
#   .\build_all.ps1                 what is out of date, then the DLL build + tests: each step runs only when what it
#                                   makes is missing or older than what it is made from (its script, the game's file,
#                                   the fonts, the step before), so a build after a small change takes a minute or two
#   .\build_all.ps1 -Force          every step again (the fits take about six minutes)
#   .\build_all.ps1 -SkipFits       reuse the fits in out\ even if out of date
#   .\build_all.ps1 -Install        also copy the DLL, the addon and the atlases into the game's addons\xihdui folder
# Inputs: ROM/119/51.DAT (read only), Helvetica Condensed Oblique, Bold Oblique and Black Oblique (licensed copies
# in the per-user font folder). Outputs: out\ (fits, previews, hdui_sheet.bin, hdui_glyphs.bin): local only,
# never committed (they are made from the game's files and licensed fonts).
param([switch]$SkipFits, [switch]$Install, [switch]$Force, [string]$Version = '', [string]$MenuFont = '')
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
# where the game is: C:\Games\FFXI unless local.ps1 (beside this repo's README, never committed) sets $game
$game = 'C:\Games\FFXI'
if (Test-Path (Join-Path $here '..\local.ps1')) { . (Join-Path $here '..\local.ps1') }
$dat = "$game\SquareEnix\FINAL FANTASY XI\ROM\119\51.DAT"
$fonts = "$env:LOCALAPPDATA\Microsoft\Windows\Fonts"
$names = "$fonts\Helvetica Condensed Oblique.otf"
$dmg = "$fonts\Helvetica Condensed Bold Oblique.otf"
# the menu font (labels, buttons): Nimbus Sans L Bold Italic (URW, a Helvetica squeezed to the game's width)
$small = if ($MenuFont) { $MenuFont } elseif (Test-Path "$fonts\NimbusSanL-BoldItal.ttf") { "$fonts\NimbusSanL-BoldItal.ttf" } else { "$here\out\extfonts\NimbusSanL-BoldItal.ttf" }
$addon = "$game\ashita\addons\xihdui"
$root = (Resolve-Path (Join-Path $here '..')).Path
$dll = Join-Path $root 'dll'
$lua = Join-Path $root 'addon\xihdui.lua'
foreach ($f in $dat, $names, $dmg, $small) { if (-not (Test-Path $f)) { throw "missing: $f" } }
Push-Location $here
try {
    function py { python -I @args; if ($LASTEXITCODE) { throw "python $($args[0]) failed" } }
    # is everything in $outs there and newer than everything in $ins (files; missing inputs are ignored)?
    function fresh([string[]]$outs, [string[]]$ins) {
        if ($Force) { return $false }
        foreach ($o in $outs) { if (-not (Test-Path $o)) { return $false } }
        $made = ($outs | ForEach-Object { (Get-Item $_).LastWriteTimeUtc } | Measure-Object -Minimum).Minimum
        foreach ($i in $ins) { if ((Test-Path $i) -and (Get-Item $i).LastWriteTimeUtc -gt $made) { return $false } }
        return $true
    }
    $lib = @('measure.py', 'small_font.py', 'small_render.py', 'ffxitex.py', 'otkern.py', '..\tools\textures.py')   # (shared by the steps)
    # 1. the game's glyphs: nameplate cells (measure.py) and the big damage digits (dmg_glyphs.py)
    if (-not (fresh @('out\glyphs.json') (@($dat) + $lib))) { py measure.py $dat out | Out-Null }
    if (-not (fresh @('out\dmg\glyphs.json') (@($dat, 'dmg_glyphs.py') + $lib))) { py dmg_glyphs.py $dat out\dmg | Out-Null }
    if (-not (fresh @('out\small_font.json') (@($dat) + $lib))) { py small_font.py $dat out\small_font.json out\small_font.png | Out-Null }
    # 2. per-glyph fits (the slow part)
    if (-not $SkipFits -and -not (fresh @('out\glyph_fit.json', 'out\hd4_cells.npz') @('fit_glyphs.py', $names, 'out\glyphs.json'))) {
        py fit_glyphs.py out\glyphs.json $names 0.0 0.25 2.4 out | Select-String 'mean|outline'
    }
    if (-not $SkipFits -and -not (fresh @('out\glyph_fit_dmg.json', 'out\hd4_cells_dmg.npz') @('fit_glyphs.py', $dmg, 'out\dmg\glyphs.json'))) {
        py fit_glyphs.py out\dmg\glyphs.json $dmg 0.0 0.25 1.0 out --caps 35 --margin 1.0 1.0 --radius 1.0 `
            --gradient 1.0 0.775 --outlum 0.0 --prefix _dmg | Select-String 'mean|outline'
    }
    # 3. the HD sheet (draw-time swap) and the relayout glyph atlas
    if (-not (fresh @('out\hdui_sheet.bin') @('build_hd_sheet.py', 'out\hd4_cells.npz', 'out\hd4_cells_dmg.npz', 'out\glyphs.json', 'out\dmg\glyphs.json', $dat))) {
    py build_hd_sheet.py $dat out\hd4_cells.npz out\glyphs.json unused out\atlas_preview.png --atlas out\hdui_sheet.bin `
        --extra out\hd4_cells_dmg.npz out\dmg\glyphs.json
    }
    # the window titles' letters (menu2fon): their sheet's map, read by the label and atlas steps below (set 4)
    if ((Test-Path out\ref\menu2fon.tex) -and -not (fresh @('out\title_font.json') (@('title_font.py', 'out\ref\menu2fon.tex') + $lib))) { py title_font.py out\ref\menu2fon.tex out\title_font.json out\title_font.png | Out-Null }
    # the title screen's button letters (Select Character, Accept): their sheet's map, for a glyph set of their own
    # (set 5, after the window titles': upright Nimbus Sans L Bold, the menu font not leaning)
    $labfont = "$fonts\NimbusSanL-Bold.ttf"
    $labels = (Test-Path out\ref\titlelabels.tex) -and (Test-Path out\title_font.json) -and (Test-Path $labfont)
    if ($labels -and -not (fresh @('out\label_font.json') @('label_font.py', 'title_font.py', 'out\ref\titlelabels.tex'))) {
        py label_font.py out\ref\titlelabels.tex out\label_font.json out\label_font.png | Select-String 'rows|skipped'
    }
    # set 7, the text-input sheet the macro book's and palette's buttons are lettered from: the label sheet's letters
    # (its lower part) and its own grid (its upper part: the palette's "Alt 1" digits)
    $macro = $labels -and (Test-Path out\ref\wordtool.tex)
    if ($macro -and -not (fresh @('out\macro_font.json') @('wordtool_font.py', 'out\label_font.json', 'out\ref\wordtool.tex'))) {
        py wordtool_font.py out\ref\wordtool.tex out\label_font.json out\macro_font.json
        if ($LASTEXITCODE) { throw 'wordtool_font.py failed' }
    }
    # the character list's information (World, Race, Job, the name): MistralMN, set 6 (after the title screen's)
    $infofont = @("$fonts\MistralMN.ttf", "$env:WINDIR\Fonts\MistralMN.ttf") | Where-Object { Test-Path $_ } | Select-Object -First 1
    $info = $labels -and (Test-Path out\ref\charinfo.tex) -and $infofont
    if ($info -and -not (fresh @('out\charinfo_font.json') @('charinfo_font.py', 'out\ref\charinfo.tex'))) {
        py charinfo_font.py out\ref\charinfo.tex out\charinfo_font.json out\charinfo_font.png | Select-String 'rows|skipped'
    }
    $atlas_in = @(Get-ChildItem ..\ui\prompts\*.png | ForEach-Object FullName) + @('make_glyph_atlas.py', 'out\glyphs.json', 'out\glyph_fit.json', 'out\dmg\glyphs.json', 'out\glyph_fit_dmg.json', 'out\small_font.json', 'out\title_font.json', 'out\label_font.json', 'out\charinfo_font.json', 'small_render.py', $names, $dmg, $small, "$env:WINDIR\Fonts\ROCKBI.TTF", 'build_all.ps1') + @($labfont, $infofont | Where-Object { $_ }) + $lib + @(if ($macro) { 'out\macro_font.json' })
    if (-not (fresh @('out\hdui_glyphs.bin') $atlas_in)) {
    # sets 4-7 (--titles): the window titles' letters; the title screen's button letters; the character list's
    # information; 7, the macro book's and palette's buttons (the labels' letters and the text-input grid, in the
    # title screen's upright font: the menu font leans)
    py make_glyph_atlas.py out\hdui_glyphs.bin out\glyph_atlas_preview.png `
        --set out\glyphs.json out\glyph_fit.json $names 19 names --set out\dmg\glyphs.json out\glyph_fit_dmg.json $dmg 35 none `
        --small out\small_font.json $dat "$small@weight=0.1667" game --small out\small_font.json $dat "$small@weight=0.1667" natural `
        @(if (Test-Path out\title_font.json) { '--titles', 'out\title_font.json', $dat, "$env:WINDIR\Fonts\ROCKBI.TTF@upright=3@leanall=1@fit=0@radius=1.2@outline=0.08@fill=0.94" }) `
        @(if ($labels) { '--titles', 'out\label_font.json', $dat, "$labfont@fit=0@fill=0.94" }) `
        @(if ($info) { '--titles', 'out\charinfo_font.json', $dat, "$infofont@fit=0@fill=0.9@radius=0.6@outline=0.0" }) `
        @(if ($labels -and $info) { '--titles', $(if ($macro) { 'out\macro_font.json' } else { 'out\label_font.json' }), $dat, "$labfont@fit=0@fill=0.94" })
    py preview_names.py $dat out\hdui_glyphs.json out\hdui_glyphs.bin out\names_preview.png sqex 1.5 3 | Out-Null
    }
    # HD replacements for other game textures (the window title letters), from textures a capture saved into
    # out\ref (menu2fon.tex: the game's own sheet, read from memory): skipped when out\ref has none
    if (Test-Path out\ref\menu2fon.tex) {
        $rock = "$env:WINDIR\Fonts\ROCKBI.TTF@upright=6"
        if (-not (Test-Path out\title_fit.json) -or (-not $SkipFits -and -not (fresh @('out\title_fit.json') (@('fit_small.py', 'out\title_font.json') + $lib)))) { py fit_small.py out\title_font.json $rock out\title_fit.json out\title_fit.png --width-only | Select-String 'mean' }
        if (Test-Path out\captures) { py title_rects.py out\title_font.json out\title_rects.json (Get-ChildItem out\captures\*.txt).FullName | Out-Null }
        py ..\ui\titles.py out\ref\menu2fon.tex out\title_font.json $rock out\title_fit.json out\ui\menu2fon.png | Out-Null
        py ..\ui\menu2fon_extras.py out\ref\menu2fon.tex out\ui\menu2fon.png   # the rest of the sheet: abbreviations, dots, signs, rank letters
        $pairs = @('text4:out\ref\menu2fon.tex', 'out\ui\menu2fon.png')   # 4: the title letters' glyph set
        if (Test-Path out\ref\georun.tex) {               # the sheet GEO and RUN were added to (under Japanese labels)
            py ..\ui\menu2fon_extras.py --georun out\ref\georun.tex out\ui\georun.png | Out-Null
            $pairs += @('out\ref\georun.tex', 'out\ui\georun.png')
        }
        if (Test-Path out\ref\buttons.tex) {             # the menu buttons, the game's shading in HD
            $tb = @(); if (Test-Path out\ref\titlebutton.tex) { $tb = @('--title', 'out\ref\titlebutton.tex', 'out\ui\titlebutton.png') }   # (and the title screen's, lit and coloured the same)
            py ..\ui\buttons.py out\ref\buttons.tex out\ui\buttons.png out\ui\buttons_preview.png @tb | Select-String 'pieces'
            $pairs += @('out\ref\buttons.tex', 'out\ui\buttons.png')   # (text100: would have hdui draw them whole; the game's pieces look truer)
            if ($tb) { $pairs += @('out\ref\titlebutton.tex', 'out\ui\titlebutton.png') }
        }
        if ((Test-Path out\ref\token.tex) -and (Test-Path out\ref\token_photo.jpg) -and (Test-Path out\ref\token_photo2.jpg)) {
            # the title screen's security token: from the pictures the user supplied (not committed)
            if (-not (fresh @('out\ui\token.png') @('..\ui\securetoken.py', 'out\ref\token.tex', 'out\ref\token_photo.jpg', 'out\ref\token_photo2.jpg'))) {
                py ..\ui\securetoken.py out\ref\token.tex out\ref\token_photo.jpg out\ref\token_photo2.jpg out\ui\token.png | Out-Null
            }
            $pairs += @('out\ref\token.tex', 'out\ui\token.png')
        }
        if (Test-Path out\ref\icons128.tex) {            # the small icon sheet: enlarged, the music note drawn again
            py ..\ui\icons128.py out\ref\icons128.tex out\ui\icons128.png | Out-Null
            $pairs += @('out\ref\icons128.tex', 'out\ui\icons128.png')
        }
        if ($labels) {                                   # the title screen's letters: hdui draws them (set 5)
            py label_font.py --png out\ref\titlelabels.tex out\ui\titlelabels.png
            $pairs += @('text5:out\ref\titlelabels.tex', 'out\ui\titlelabels.png')
            # the same sheet at half size (256), the text-input sheet the macro book's buttons are lettered from
            # ("Book01"): its letters set 7's (the labels' boxes, in the menu font, as the other buttons), its HD
            # picture the same
            if ($info -and (Test-Path out\ref\wordtool.tex)) { $pairs += @('text7:out\ref\wordtool.tex', 'out\ui\titlelabels.png') }
            if ($info) {                                 # the character list's information: hdui draws it (set 6);
                # the race names in MistralMN and the female and male signs (the game's, smoothed), at 4x
                py charinfo_art.py out\ref\charinfo.tex $infofont out\ui\charinfo.png | Out-Null
                if ($LASTEXITCODE) { throw 'charinfo_art.py failed' }
                $pairs += @('text6:out\ref\charinfo.tex', 'out\ui\charinfo.png')
            }
        }
        # the big font (the chat log, the Help line): its whole sheet, Japanese too, drawn again at 2x: its kana and
        # kanji from Rodin DB, its Latin from Nimbus Sans L Condensed Bold (Helvetica Condensed's design, the game's)
        $rodin = "$fonts\FOT-Rodin Pro DB.otf"
        $bigl = "$fonts\NimbusSanL-BoldCond.ttf"; if (-not (Test-Path $bigl)) { $bigl = 'out\extfonts\NimbusSanL-BoldCond.ttf' }
        if ((Test-Path out\ref\bigfont.tex) -and (Test-Path $rodin)) {
            if (-not (fresh @('out\bigfont_map.json') @('bigfont_map.py', 'out\ref\bigfont.tex', $rodin))) { py bigfont_map.py out\ref\bigfont.tex $rodin out\bigfont_map.json | Out-Null }
            $bl = @(); if (Test-Path $bigl) { $bl = @($bigl) }
            if (-not (fresh @('out\ui\bigfont.png', 'out\hdui_bigfont.bin') (@('bigfont_hd.py', 'out\bigfont_map.json', 'out\ref\bigfont.tex', '..\tools\textures.py', 'otkern.py', $rodin) + $bl))) { py bigfont_hd.py out\ref\bigfont.tex out\bigfont_map.json $rodin out\ui\bigfont.png out\hdui_bigfont.bin @bl | Out-Null }
            $pairs += @('dxt5:out\ref\bigfont.tex', 'out\ui\bigfont.png')
        }
        $cors = "$fonts\Monotype Corsiva Regular.ttf"; if (-not (Test-Path $cors)) { $cors = 'out\extfonts\Monotype Corsiva Regular.ttf' }
        if ((Test-Path out\ref\compass.tex) -and (Test-Path $cors)) {   # the compass letters, from Monotype Corsiva
            py ..\ui\compass.py out\ref\compass.tex $cors out\ui\compass.png out\ui\compass_preview.png | Out-Null
            $pairs += @('out\ref\compass.tex', 'out\ui\compass.png')
        }
        $w1 = @{ win1bg = 'background'; hline = 'line'; hcorner = 'line'; win1side = 'clear'      # window type 1, recreated:
                background = 'background'; hframe = 'line'; corner = 'line'; vframe = 'clear'     # (its pieces come in two formats)
                win3bg = 'background' }   # window type 3: type 1's frame pieces, its own stripes
        $w1args = @($w1.Keys | Where-Object { Test-Path out\ref\$_.tex } | ForEach-Object { "$($w1[$_]):out\ref\$_.tex" })
        if ($w1args) {
            py ..\ui\window1.py out\ui @w1args | Out-Null
            foreach ($n in $w1.Keys) { if (Test-Path out\ref\$n.tex) { $pairs += @("out\ref\$n.tex", "out\ui\$n.png") } }
            foreach ($n in 'corner', 'hcorner') {        # the corners' copies for the game's faded draws (no uprights)
                if (Test-Path out\ref\$n.tex) { py ..\ui\window1.py out\ui faded:out\ref\$n.tex | Out-Null; $pairs += @("faded:out\ref\$n.tex", "out\ui\${n}_faded.png") }
            }
        }
        foreach ($hk in @(@('icons', 'icons256'), @('parts', 'parts'), @('netarrow', 'netarrow'), @('bars', 'bars'), @('compassring', 'compassring'), @('compassdot', 'compassdot'), @('scroll', 'scroll'), @('markers', 'markers'), @('maparrow', 'maparrow'), @('bracket', 'at_open'), @('bracket', 'at_close'))) {   # HUD pieces (ui\hud.py; at_*: the chat's auto-translate brackets)
            $mark = if ($hk[0] -eq 'bars') { 'bars:' } elseif ($hk[0] -eq 'scroll') { 'scroll:' } elseif ($hk[0] -eq 'markers') { 'markers:' } else { '' }   # (the bars' sheet marked: hdui draws their fill as tall as their caps)
            if (Test-Path out\ref\$($hk[1]).tex) { py ..\ui\hud.py $hk[0] out\ref\$($hk[1]).tex out\ui\$($hk[1]).png | Out-Null; $pairs += @("${mark}out\ref\$($hk[1]).tex", "out\ui\$($hk[1]).png") }
        }
        if (Test-Path out\ref\bars.tex) {                  # the bars' clean style (/xh barstyle clean): the fill the track's whole height
            py ..\ui\hud.py bars_clean out\ref\bars.tex out\ui\bars_clean.png | Out-Null; $pairs += @('extra:out\ref\bars.tex', 'out\ui\bars_clean.png')
        }
        if (Test-Path out\ref\scroll.tex) {                # (and the scroll bars': no glass tube round the thumb)
            py ..\ui\hud.py scroll_clean out\ref\scroll.tex out\ui\scroll_clean.png | Out-Null; $pairs += @('extra:out\ref\scroll.tex', 'out\ui\scroll_clean.png')
        }
        if (Test-Path out\ref\cursor.tex) {                # the menu cursor, its six frames (ui\cursor.py): crystal
            py ..\ui\cursor.py out\ref\cursor.tex out\ui\cursor.png crystal | Out-Null; $pairs += @('cursor:out\ref\cursor.tex', 'out\ui\cursor.png')
            # (and the faithful style, the game's facets without the crystal's light: /xh cursorstyle faithful)
            py ..\ui\cursor.py out\ref\cursor.tex out\ui\cursor_faithful.png faithful | Out-Null; $pairs += @('extra:out\ref\cursor.tex', 'out\ui\cursor_faithful.png')
        }
        # A texture the game made uncompressed (fastdxt's no-compression switch, on before the game loaded it) has other
        # bytes than its compressed copy: its saved copy out\ref\<name>_u.tex gets the same HD picture
        $more = @()
        for ($i = 0; $i -lt $pairs.Count; $i += 2) {
            $m = [regex]::Match($pairs[$i], '^([a-z0-9]+:)?(.+)\.tex$')
            $u = "$($m.Groups[2].Value)_u.tex"
            if ($m.Success -and (Test-Path $u)) { $more += @("$($m.Groups[1].Value)$u", $pairs[$i + 1]) }
        }
        $pairs += $more
        py ..\tools\build_textures.py out\hdui_textures.bin @pairs | Out-Null
        # every piece checked against the game's at the game's size (docs\ASSET_RULES.md): those under the pass mark
        # are listed (out\assetcheck\report.md), each for the project author to decide on
        py ..\tools\assetcheck.py out\ref out\ui out\assetcheck
    }
    # the game's help lines (ROM\165\75.DAT) and the big font's advances (measured from the captures, else from the
    # font sheet a capture saved): for the Help line drawn whole across the widened window (tools\help_index.py)
    $hdat = Join-Path (Split-Path (Split-Path $dat)) '165\75.DAT'
    if (Test-Path $hdat) {
        $caps = @(Get-ChildItem "$addon\captures\*\capture.txt", 'out\captures\*.txt' -ErrorAction SilentlyContinue | ForEach-Object FullName)
        if ($caps -and -not (fresh @('out\bigfont_adv.json') (@('..\tools\bigfont_advances.py') + $caps))) { py ..\tools\bigfont_advances.py out\bigfont_adv.json @caps | Out-Null }
        if (-not (fresh @('out\hdui_help.bin') @('..\tools\help_index.py', $hdat, 'out\bigfont_adv.json', 'out\ref\bigfont.tex'))) {
            py ..\tools\help_index.py out\hdui_help.bin $hdat out\bigfont_adv.json out\ref\bigfont.tex
        }
    }
    # 4. the DLL and its tests (version from xihdui.lua unless given), then the addon's Lua tests (LuaJIT in WSL)
    if (-not $Version) { $Version = ([regex]::Match((Get-Content $lua -Raw), "addon.version\s*=\s*'([\d.]+)'")).Groups[1].Value }
    wsl -e bash "$(wsl -e wslpath -a $dll)/build.sh" $Version
    if ($LASTEXITCODE) { throw 'build failed' }
    & (Join-Path $dll 'test.exe') (Join-Path $dll "xihdui-$Version.dll") out\hdui_sheet.bin out\hdui_glyphs.bin | Select-String 'FAIL|passed'
    if ($LASTEXITCODE) { throw 'tests failed' }
    & (Join-Path $dll 'test_canvas.exe') (Join-Path $dll "xihdui-$Version.dll") | Select-String 'FAIL|passed'
    if ($LASTEXITCODE) { throw 'canvas tests failed' }
    # the same native tests on the game's own DXVK (its d3d8.dll/d3d9.dll next to the test programs win the DLL search)
    $game = Split-Path (Split-Path $dat) -Parent | Split-Path -Parent
    if (Test-Path "$game\d3d8.dll") {
        $dx = Join-Path $dll 'dxvk'
        New-Item -ItemType Directory -Force $dx | Out-Null
        Get-ChildItem $dx -Filter 'xihdui-*.dll' | Where-Object Name -ne "xihdui-$Version.dll" | Remove-Item -Force   # (earlier builds' copies)
        Copy-Item "$game\d3d8.dll", "$game\d3d9.dll", (Join-Path $dll 'test.exe'), (Join-Path $dll 'test_canvas.exe'), (Join-Path $dll "xihdui-$Version.dll") $dx -Force
        $env:DXVK_LOG_LEVEL = 'none'
        & (Join-Path $dx 'test.exe') (Join-Path $dx "xihdui-$Version.dll") out\hdui_sheet.bin out\hdui_glyphs.bin | Select-String 'FAIL|passed' | ForEach-Object { "DXVK: $_" }
        if ($LASTEXITCODE) { throw 'tests failed on DXVK' }
        & (Join-Path $dx 'test_canvas.exe') (Join-Path $dx "xihdui-$Version.dll") | Select-String 'FAIL|passed' | ForEach-Object { "DXVK: $_" }
        if ($LASTEXITCODE) { throw 'canvas tests failed on DXVK' }
    }
    & (Join-Path $root 'tests\run.ps1')
    if ($Install) {
        New-Item -ItemType Directory -Force $addon | Out-Null
        $files = @((Join-Path $dll "xihdui-$Version.dll"), 'out\hdui_sheet.bin', 'out\hdui_glyphs.bin') + @(Get-Item out\hdui_textures.bin, out\hdui_help.bin, out\hdui_bigfont.bin -ErrorAction SilentlyContinue | ForEach-Object FullName) + (Get-ChildItem (Join-Path $root 'addon\*.lua')).FullName
        Copy-Item $files $addon -Force
        "installed xihdui $Version to $addon (/addon reload xihdui in game)"
        if (Test-Path out\assetcheck\scores.json) { py ..\tools\asset_table.py ..\ASSETS.md out\assetcheck\scores.json $Version }   # (ASSETS.md's tier table, this release's scores)
    }
} finally { Pop-Location }
