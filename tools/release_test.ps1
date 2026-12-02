# The release zip on a clean PC, as far as this one can be: build/release/xihdui-<version>.zip (tools/release.sh)
# unzipped into an empty folder, its build.cmd run there with the Python the zip carries (python\python.exe, Python
# 3.12; or -Python, another with nothing but numpy and Pillow) and only the free fonts it carries
# (-Fonts: more, as files in the addon's fonts folder), then the native tests on what it made. Nothing is written to the game folder: the
# game is only read.
#   powershell -File tools\release_test.ps1 [-Fonts <folder of more font files>] [-Python <python.exe>] [-Out <folder>]
#     [-Recommended]   the fonts this PC has (the made-with ones where installed) instead of the free ones only
#     [-Windower]      Windower's zip (xihdui-<version>-windower.zip): its entry, host and DLL, the same build
#     [-Compare <xh_textures.txt>]  the maintainer's build to hold it to: every texture that build replaced, the zip's
#                      replaces too (but those a clean PC can't have yet: the textures saved from the game's memory, and
#                      crests made from the maintainer's own flag pictures). By default the free-fonts build's
#                      (fonts\out\free\, from fonts\build_all.ps1 -Free; with -Recommended, fonts\out\), here or in the
#                      folder with main checked out; none there: said, and not compared
#     [-Zip <xihdui-<version>[-windower].zip>]  that zip instead of build\release's: one GitHub packed (a "prepare
#                      release" dry run keeps its zips as the run's artifact), its version from its name; Windower's
#                      native tests take Ashita's DLL from Ashita's zip beside it
param([string]$Python = '', [string]$Fonts = '', [string]$Out = '', [switch]$Recommended, [switch]$Windower, [string]$Compare = '', [string]$Zip = '')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$game = 'C:\Games\FFXI'
if (Test-Path (Join-Path $root 'local.ps1')) { . (Join-Path $root 'local.ps1') }
$ver = ([regex]::Match((Get-Content (Join-Path $root 'addon\xihdui.lua') -Raw), "addon.version\s*=\s*'([\d.]+)'")).Groups[1].Value
$sfx = if ($Windower) { '-windower' } else { '' }   # (Windower's zip and DLL: xihdui-<version>-windower)
$zip = Join-Path $root "build\release\xihdui-$ver$sfx.zip"
if ($Zip) {
    $m = [regex]::Match((Split-Path $Zip -Leaf), '^xihdui-([\d.]+?)(-windower)?\.zip$')
    if (-not $m.Success -or [bool]$m.Groups[2].Value -ne [bool]$Windower) { throw "$Zip is not xihdui-<version>$sfx.zip" }
    $zip = (Resolve-Path $Zip).Path; $ver = $m.Groups[1].Value
}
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
if (-not $Recommended) { check (@(Select-String -Path "$addon\xh_build.txt" -Pattern '^font \S+ alternative .*\\builder\\fonts\\free\\').Count -eq 11) 'every part but the three with no free font drawn with one the zip carries' }
if (-not $Python) {   # (the bundled Python's bytecode, Python 3.12's, beside the builder's scripts: it was the one that ran)
    check (Get-ChildItem "$addon\builder" -Recurse -Filter '*.cpython-312.pyc' -ErrorAction SilentlyContinue) 'the bundled Python ran the build'
}
check ((Get-Content "$addon\xh_build_done.txt" -ErrorAction SilentlyContinue) -eq 'ok') 'it told the game it was done (xh_build_done.txt: ok)'
foreach ($f in 'xh_sheet.bin', 'xh_glyphs.bin', 'xh_textures.bin', 'xh_help.bin', 'xh_harvest.txt', 'xh_build.txt') {
    check (Test-Path "$addon\$f") "$f made"
}
check (Test-Path "$addon\build\ui\wordtool.png") 'the software keyboard''s sheet (left out until 0.14.37 without the character list''s font)'
check ((Get-Content "$addon\xh_build.txt" -TotalCount 1) -eq "version $ver") "xh_build.txt says $ver"
# what it made, against what the build reads: xihdui's own crests (ui\art\crests, this checkout's) made into the game's
# crests (the zip once left that folder out, and every player got the game's)
$ours = @(Get-ChildItem (Join-Path $root 'ui\art\crests') -Filter '*.png' -ErrorAction SilentlyContinue | ForEach-Object BaseName)
$said = @(Select-String -Path $log -Pattern "nations' crests: (.*)$" | ForEach-Object { $_.Matches[0].Groups[1].Value })
$made = if ($said) { @($said[-1] -split ', ' | ForEach-Object { ($_ -split ' ')[0] }) } else { @() }
$lack = @($ours | Where-Object { $_ -notin $made })
check ($ours -and -not $lack) "xihdui's own nations' crests made ($($ours -join ', '))$(if ($lack) { ': not ' + ($lack -join ', ') + '; the build said: ' + ($said -join ' | ') })"
# and every texture the maintainer's build replaced, this one replaces too (-Compare), but those a clean PC can't have
# yet: the game's textures saved from its memory (xh_harvest.txt's), and crests of nations xihdui has none of (the
# maintainer's own flag pictures). Each as its mark and texture (xh_textures.txt: mark, the game's texture, the picture)
if (-not $Compare) {
    $sub = if ($Recommended) { 'fonts\out\xh_textures.txt' } else { 'fonts\out\free\xh_textures.txt' }
    $main = ((git -C $root worktree list --porcelain) -join "`n") -split "`n`n" | Where-Object { $_ -match 'branch refs/heads/main' } |
        ForEach-Object { ($_ -split "`n")[0] -replace '^worktree ', '' } | Select-Object -First 1
    $Compare = @((Join-Path $root $sub), $(if ($main) { Join-Path $main $sub })) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}
if (-not $Compare) { "--    the textures against the maintainer's build: none to compare with (fonts\build_all.ps1 -Free makes it)" }
else {
    function texkeys($f) { @(Get-Content $f | ForEach-Object { $p = $_ -split "`t"; if ($p.Count -ge 3) { "$($p[0]):$([IO.Path]::GetFileNameWithoutExtension($p[1]))" } } | Sort-Object -Unique) }
    $saved = @(Get-Content "$addon\xh_harvest.txt" -ErrorAction SilentlyContinue | Where-Object { $_ -and $_ -notmatch '^#' } | ForEach-Object { ($_ -split ' ')[0] })
    $crest = @{}   # (texture -> nation: ui\crests.py's TEXTURES line)
    foreach ($m in [regex]::Matches((Select-String -Path (Join-Path $root 'ui\crests.py') -Pattern '^TEXTURES = ').Line, "\('(\w+)', '(\w+)'\)")) { $crest[$m.Groups[1].Value] = $m.Groups[2].Value }
    $got = texkeys "$addon\build\xh_textures.txt"
    $want = @(texkeys $Compare | Where-Object { $n = ($_ -split ':')[-1]; $n -notin $saved -and -not ($crest.ContainsKey($n) -and $crest[$n] -notin $ours) })
    $lack = @($want | Where-Object { $_ -notin $got })
    check ($want -and -not $lack) "every texture $Compare's build replaced (a clean PC's $($want.Count)), this one replaces too$(if ($lack) { ': not ' + ($lack -join ', ') })"
}
# 3. the native tests on what it made (the release's own DLL; for Windower's, Ashita's of the same version, built from
# the same code: Windower's imports Windower's LuaCore.dll and loads only there)
$dll = Join-Path $root 'dll'
$tdll = if ($Windower) { Join-Path $dll "xihdui-$ver.dll" } else { "$addon\xihdui-$ver.dll" }
if ($Windower -and -not (Test-Path $tdll)) {   # (a zip given: Ashita's DLL from Ashita's zip beside it)
    $az = Join-Path (Split-Path $zip) "xihdui-$ver.zip"
    if (Test-Path $az) {
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        $za = [IO.Compression.ZipFile]::OpenRead($az)
        try { $e = $za.GetEntry("addons/xihdui/xihdui-$ver.dll"); if ($e) { $tdll = Join-Path $Out "xihdui-$ver.dll"; [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $tdll, $true) } }
        finally { $za.Dispose() }
    }
}
& (Join-Path $dll 'test.exe') $tdll "$addon\xh_sheet.bin" "$addon\xh_glyphs.bin" | Select-String 'FAIL|passed'
check ($LASTEXITCODE -eq 0) 'test.exe on the built files'
& (Join-Path $dll 'test_canvas.exe') $tdll | Select-String 'FAIL|passed'
check ($LASTEXITCODE -eq 0) 'test_canvas.exe'
"previews: $addon\build\names_preview.png, $addon\build\glyph_atlas_preview.png, $addon\build\ui"
if ($fails) { "$fails failed"; exit 1 } else { 'release test passed' }
