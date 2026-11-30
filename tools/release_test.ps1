# The release zip on a clean PC, as far as this one can be: build/release/xihdui-<version>.zip (tools/release.sh)
# unzipped into an empty folder, its build.cmd run there with the Python the zip carries (python\python.exe, Python
# 3.12; or -Python, another with nothing but numpy and Pillow) and only the free fonts it carries
# (-Fonts: more, as files in the addon's fonts folder), then the native tests on what it made. Nothing is written to the game folder: the
# game is only read.
#   powershell -File tools\release_test.ps1 [-Fonts <folder of more font files>] [-Python <python.exe>] [-Out <folder>]
#     [-Recommended]   the fonts this PC has (the made-with ones where installed) instead of the free ones only
#     [-Windower]      Windower's zip (xihdui-<version>-windower.zip): its entry, host and DLL, the same build
param([string]$Python = '', [string]$Fonts = '', [string]$Out = '', [switch]$Recommended, [switch]$Windower)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$game = 'C:\Games\FFXI'
if (Test-Path (Join-Path $root 'local.ps1')) { . (Join-Path $root 'local.ps1') }
$ver = ([regex]::Match((Get-Content (Join-Path $root 'addon\xihdui.lua') -Raw), "addon.version\s*=\s*'([\d.]+)'")).Groups[1].Value
$sfx = if ($Windower) { '-windower' } else { '' }   # (Windower's zip and DLL: xihdui-<version>-windower)
$zip = Join-Path $root "build\release\xihdui-$ver$sfx.zip"
if (-not (Test-Path $zip)) { throw "no $zip (run tools/release.sh first)" }
if (-not $Out) { $Out = Join-Path $env:TEMP "xihdui-release-test" }
if (Test-Path $Out) { Remove-Item -Recurse -Force $Out }
Expand-Archive $zip $Out
$addon = Join-Path $Out 'addons\xihdui'
$fails = 0
function check($ok, $what) { if ($ok) { "ok    $what" } else { "FAIL  $what"; $script:fails++ } }
# 1. what the zip holds: nothing made from the game or a font
$bad = Get-ChildItem $Out -Recurse -File | Where-Object { $_.Extension -in '.bin', '.tex', '.npz', '.ttf', '.otf', '.ttc', '.jpg' -and $_.FullName -notlike '*\builder\fonts\free\*' }
check (-not $bad) "the zip holds no game-derived file and no font but the free ones ($(@(Get-ChildItem $Out -Recurse -File).Count) files)"
check (Test-Path "$addon\xihdui-$ver$sfx.dll") "the DLL"
if ($Windower) {
    check ((Get-Content "$addon\xihdui.lua" -Raw) -match "_addon\.version\s*=\s*'$([regex]::Escape($ver))'") 'Windower''s entry, at this version'
    check ((Test-Path "$addon\xh_host_windower.lua") -and -not (Test-Path "$addon\xh_host_ashita.lua") -and -not (Test-Path "$addon\xh_ui.lua")) 'Windower''s host, none of Ashita''s'
}
if (-not $Python) { check (Test-Path "$addon\python\python.exe") 'the bundled Python' }
# 2. the build, as a player runs it (stdin not a console: no questions, the fonts picked as the mode says)
if ($Fonts) { Copy-Item (Join-Path $Fonts '*') (Join-Path $addon 'fonts') }
if ($Python) { $env:XIHDUI_PYTHON = $Python } else { Remove-Item Env:\XIHDUI_PYTHON -ErrorAction SilentlyContinue }
$mode = if ($Recommended) { 'recommended' } else { 'free' }
$t0 = Get-Date
$log = Join-Path $Out 'build.log'
cmd /c "echo.| `"$addon\build.cmd`" --from-game --game `"$game`" --fonts $mode > `"$log`" 2>&1"
$code = $LASTEXITCODE
Remove-Item Env:\XIHDUI_PYTHON -ErrorAction SilentlyContinue
Get-Content $log | Select-Object -Last 12
check ($code -eq 0) "build.cmd ran ($([int]((Get-Date) - $t0).TotalSeconds) s, exit $code)"
if (-not $Recommended) { check (@(Select-String -Path "$addon\xh_build.txt" -Pattern '^font \S+ alternative .*\\builder\\fonts\\free\\').Count -eq 11) 'every part but the two with no free font drawn with one the zip carries' }
if (-not $Python) {   # (the bundled Python's bytecode, Python 3.12's, beside the builder's scripts: it was the one that ran)
    check (Get-ChildItem "$addon\builder" -Recurse -Filter '*.cpython-312.pyc' -ErrorAction SilentlyContinue) 'the bundled Python ran the build'
}
check ((Get-Content "$addon\xh_build_done.txt" -ErrorAction SilentlyContinue) -eq 'ok') 'it told the game it was done (xh_build_done.txt: ok)'
foreach ($f in 'xh_sheet.bin', 'xh_glyphs.bin', 'xh_textures.bin', 'xh_help.bin', 'xh_harvest.txt', 'xh_build.txt') {
    check (Test-Path "$addon\$f") "$f made"
}
check (Test-Path "$addon\build\ui\wordtool.png") 'the software keyboard''s sheet (left out until 0.14.37 without the character list''s font)'
check ((Get-Content "$addon\xh_build.txt" -TotalCount 1) -eq "version $ver") "xh_build.txt says $ver"
# 3. the native tests on what it made (the release's own DLL; for Windower's, Ashita's of the same version, built from
# the same code: Windower's imports Windower's LuaCore.dll and loads only there)
$dll = Join-Path $root 'dll'
$tdll = if ($Windower) { Join-Path $dll "xihdui-$ver.dll" } else { "$addon\xihdui-$ver.dll" }
& (Join-Path $dll 'test.exe') $tdll "$addon\xh_sheet.bin" "$addon\xh_glyphs.bin" | Select-String 'FAIL|passed'
check ($LASTEXITCODE -eq 0) 'test.exe on the built files'
& (Join-Path $dll 'test_canvas.exe') $tdll | Select-String 'FAIL|passed'
check ($LASTEXITCODE -eq 0) 'test_canvas.exe'
"previews: $addon\build\names_preview.png, $addon\build\glyph_atlas_preview.png, $addon\build\ui"
if ($fails) { "$fails failed"; exit 1 } else { 'release test passed' }
