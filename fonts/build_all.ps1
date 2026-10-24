# Rebuilds every hdui asset from the game's own files and the installed fonts, then the DLL and all the tests.
#   .\build_all.ps1                 fits, atlases, DLL build + tests (about 15 minutes; the fits are the slow part)
#   .\build_all.ps1 -SkipFits       reuse the fits in out\ (atlases, DLL and tests only: a minute)
#   .\build_all.ps1 -Install        also copy the DLL, the addon and the atlases into the game's addons\hdui folder
# Inputs: ROM/119/51.DAT (read only), Helvetica Condensed Oblique, Bold Oblique and Black Oblique (licensed copies
# in the per-user font folder). Outputs: out\ (fits, previews, hdui_sheet.bin, hdui_glyphs.bin): local only,
# never committed (they are made from the game's files and licensed fonts).
param([switch]$SkipFits, [switch]$Install, [string]$Version = '', [string]$MenuFont = '')
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$dat = 'C:\Games\FFXI\SquareEnix\FINAL FANTASY XI\ROM\119\51.DAT'
$fonts = "$env:LOCALAPPDATA\Microsoft\Windows\Fonts"
$names = "$fonts\Helvetica Condensed Oblique.otf"
$dmg = "$fonts\Helvetica Condensed Bold Oblique.otf"
$small = if ($MenuFont) { $MenuFont } else { "$fonts\Helvetica Condensed Bold Oblique.otf" }      # the small menu font (labels, buttons), made a little bolder
$addon = 'C:\Games\FFXI\ashita\addons\hdui'
$root = (Resolve-Path (Join-Path $here '..')).Path
$dll = Join-Path $root 'dll'
$lua = Join-Path $root 'addon\hdui.lua'
foreach ($f in $dat, $names, $dmg, $small) { if (-not (Test-Path $f)) { throw "missing: $f" } }
Push-Location $here
try {
    function py { python -I @args; if ($LASTEXITCODE) { throw "python $($args[0]) failed" } }
    # 1. the game's glyphs: nameplate cells (measure.py) and the big damage digits (dmg_glyphs.py)
    py measure.py $dat out | Out-Null
    py dmg_glyphs.py $dat out\dmg | Out-Null
    py small_font.py $dat out\small_font.json out\small_font.png | Out-Null
    # 2. per-glyph fits (the slow part)
    if (-not $SkipFits) {
        py fit_glyphs.py out\glyphs.json $names 0.0 0.25 2.4 out | Select-String 'mean|outline'
        py fit_glyphs.py out\dmg\glyphs.json $dmg 0.0 0.25 1.0 out --caps 35 --margin 1.0 1.0 --radius 1.0 `
            --gradient 1.0 0.775 --outlum 0.0 --prefix _dmg | Select-String 'mean|outline'
    }
    # 3. the HD sheet (draw-time swap) and the relayout glyph atlas
    py build_hd_sheet.py $dat out\hd4_cells.npz out\glyphs.json unused out\atlas_preview.png --atlas out\hdui_sheet.bin `
        --extra out\hd4_cells_dmg.npz out\dmg\glyphs.json
    py make_glyph_atlas.py out\hdui_glyphs.bin out\glyph_atlas_preview.png `
        --set out\glyphs.json out\glyph_fit.json $names 19 names --set out\dmg\glyphs.json out\glyph_fit_dmg.json $dmg 35 none `
        --small out\small_font.json $dat "$small@weight=0.1667" game --small out\small_font.json $dat "$small@weight=0.1667" natural `
        --small out\small_font.json $dat "$names@weight=0.12@radius=1.22@outline=0.16@fill=0.98@fit=0@xs=1.01" game --small out\small_font.json $dat "$names@weight=0.12@radius=1.22@outline=0.16@fill=0.98@fit=0@xs=1.01" natural `
        @(if (Test-Path out\title_font.json) { '--titles', 'out\title_font.json', $dat, "$env:WINDIR\Fonts\ROCKBI.TTF@upright=6@radius=1.2@outline=0.08@fill=0.94" })
    py preview_names.py $dat out\hdui_glyphs.json out\hdui_glyphs.bin out\names_preview.png sqex 1.5 3 | Out-Null
    # HD replacements for other game textures (the window title letters), from textures a capture saved into
    # out\ref (menu2fon.tex: the game's own sheet, read from memory): skipped when out\ref has none
    if (Test-Path out\ref\menu2fon.tex) {
        py title_font.py out\ref\menu2fon.tex out\title_font.json out\title_font.png | Out-Null
        $rock = "$env:WINDIR\Fonts\ROCKBI.TTF@upright=6"
        if (-not $SkipFits -or -not (Test-Path out\title_fit.json)) { py fit_small.py out\title_font.json $rock out\title_fit.json out\title_fit.png --width-only | Select-String 'mean' }
        if (Test-Path out\captures) { py title_rects.py out\title_font.json out\title_rects.json (Get-ChildItem out\captures\*.txt).FullName | Out-Null }
        py ..\ui\titles.py out\ref\menu2fon.tex out\title_font.json $rock out\title_fit.json out\ui\menu2fon.png | Out-Null
        $pairs = @('text6:out\ref\menu2fon.tex', 'out\ui\menu2fon.png')   # 6: the title letters' glyph set
        $lit = @()
        if (Test-Path out\ref\buttons.tex) {             # the menu buttons: classic (the game's shading) and lit
            py ..\ui\buttons_classic.py out\ref\buttons.tex out\ui\buttons.png out\ui\buttons_classic_preview.png | Select-String 'pieces'
            py ..\ui\buttons.py out\ref\buttons.tex out\ui\buttons_lit.png out\ui\buttons_preview.png | Out-Null
            $lit = @('out\ref\buttons.tex', 'out\ui\buttons_lit.png')
            $pairs += @('out\ref\buttons.tex', 'out\ui\buttons.png')   # (text100: would have hdui draw them whole; the game's pieces look truer)
        }
        $cors = "$fonts\Monotype Corsiva Regular.ttf"; if (-not (Test-Path $cors)) { $cors = 'out\extfonts\Monotype Corsiva Regular.ttf' }
        if ((Test-Path out\ref\compass.tex) -and (Test-Path $cors)) {   # the compass letters, from Monotype Corsiva
            py ..\ui\compass.py out\ref\compass.tex $cors out\ui\compass.png out\ui\compass_preview.png | Out-Null
            $pairs += @('out\ref\compass.tex', 'out\ui\compass.png')
        }
        foreach ($n in 'hline', 'hcorner') {              # window type 1's silver lines, softened
            if (Test-Path out\ref\$n.tex) { py ..\ui\lines.py out\ui out\ref\$n.tex | Out-Null; $pairs += @("out\ref\$n.tex", "out\ui\$n.png") }
        }
        py ..\tools\build_textures.py out\hdui_textures.bin @pairs | Out-Null
        if ($lit) { $pl = @(); for ($i = 0; $i -lt $pairs.Count; $i += 2) { if ($pairs[$i] -eq 'out\ref\buttons.tex') { $pl += $lit } else { $pl += $pairs[$i], $pairs[$i + 1] } }; py ..\tools\build_textures.py out\hdui_textures_lit.bin @pl | Out-Null }
    }
    # 4. the DLL and its tests (version from hdui.lua unless given), then the addon's Lua tests (LuaJIT in WSL)
    if (-not $Version) { $Version = ([regex]::Match((Get-Content $lua -Raw), "addon.version\s*=\s*'([\d.]+)'")).Groups[1].Value }
    wsl -e bash "$(wsl -e wslpath -a $dll)/build.sh" $Version
    if ($LASTEXITCODE) { throw 'build failed' }
    & (Join-Path $dll 'test.exe') (Join-Path $dll "hdui-$Version.dll") out\hdui_sheet.bin out\hdui_glyphs.bin | Select-String 'FAIL|passed'
    if ($LASTEXITCODE) { throw 'tests failed' }
    & (Join-Path $dll 'test_canvas.exe') (Join-Path $dll "hdui-$Version.dll") | Select-String 'FAIL|passed'
    if ($LASTEXITCODE) { throw 'canvas tests failed' }
    # the same native tests on the game's own DXVK (its d3d8.dll/d3d9.dll next to the test programs win the DLL search)
    $game = Split-Path (Split-Path $dat) -Parent | Split-Path -Parent
    if (Test-Path "$game\d3d8.dll") {
        $dx = Join-Path $dll 'dxvk'
        New-Item -ItemType Directory -Force $dx | Out-Null
        Copy-Item "$game\d3d8.dll", "$game\d3d9.dll", (Join-Path $dll 'test.exe'), (Join-Path $dll 'test_canvas.exe'), (Join-Path $dll "hdui-$Version.dll") $dx -Force
        $env:DXVK_LOG_LEVEL = 'none'
        & (Join-Path $dx 'test.exe') (Join-Path $dx "hdui-$Version.dll") out\hdui_sheet.bin out\hdui_glyphs.bin | Select-String 'FAIL|passed' | ForEach-Object { "DXVK: $_" }
        if ($LASTEXITCODE) { throw 'tests failed on DXVK' }
        & (Join-Path $dx 'test_canvas.exe') (Join-Path $dx "hdui-$Version.dll") | Select-String 'FAIL|passed' | ForEach-Object { "DXVK: $_" }
        if ($LASTEXITCODE) { throw 'canvas tests failed on DXVK' }
    }
    & (Join-Path $root 'tests\run.ps1')
    if ($Install) {
        New-Item -ItemType Directory -Force $addon | Out-Null
        $files = @((Join-Path $dll "hdui-$Version.dll"), 'out\hdui_sheet.bin', 'out\hdui_glyphs.bin') + @(Get-Item out\hdui_textures.bin, out\hdui_textures_lit.bin -ErrorAction SilentlyContinue | ForEach-Object FullName) + (Get-ChildItem (Join-Path $root 'addon\*.lua')).FullName
        Copy-Item $files $addon -Force
        "installed hdui $Version to $addon (/addon reload hdui in game)"
    }
} finally { Pop-Location }
