# The project's own build: xihdui's HD files (tools\build.py, the same build a release's build.cmd runs), then the DLL
# and all the tests.
#   .\build_all.ps1                 what is out of date, then the DLL build + tests: each step runs only when what it
#                                   makes is missing or older than what it is made from (its script, the game's file,
#                                   the fonts, the step before), so a build after a small change takes a minute or two
#   .\build_all.ps1 -Force          every step again (the fits take about six minutes)
#   .\build_all.ps1 -SkipFits       reuse the fits in out\ even if out of date (never after a font changed, nor to install)
#   .\build_all.ps1 -Install        also copy the DLL, the addon and the HD files into the game's addons\xihdui folder;
#                                   with $windower_dir in local.ps1, Windower's too, from this same run (below)
#   .\build_all.ps1 -AshitaOnly     -Install, into Ashita's alone (even with $windower_dir in local.ps1)
#   .\build_all.ps1 -Fonts ask      choose the fonts again (tools\fontroles.py; kept in out\fonts.json)
#   .\build_all.ps1 -Cases a,b      while testing one thing: the replay gate runs only these cases (tools\regress_cases.json),
#                                   and approved images are not taken; a full build (no -Cases) before committing
#   .\build_all.ps1 -Free           also build with only the free fonts and gate that (before a release: tools\release.py)
#   .\build_all.ps1 -Version 0.18.1.7  name the build so (by default this checkout's: tools\xiver.py build)
#   .\build_all.ps1 -Reload         after -Install, reload xihdui in every open game (tools\remote.ps1 -Game all)
#   .\build_all.ps1 -Windower <dir> also copy Windower's build into <dir>\addons\xihdui (the files windower\MANIFEST
#                                   lists, and the HD files): //lua reload xihdui in game. With -Install: both
# Both loaders are installed from one run, never two: the build's version comes from git, and a commit landing between
# two runs names the second's files with another (ximap's install did so, 2026-12-01). local.ps1's Windower folder is
# $windower_dir, not $windower: PowerShell's names ignore case, so that would be this script's -Windower (and
# tools\release_test.ps1's -Windower switch).
# (XIHDUI_TIMES=1: how long each step of tools\build.py takes)
# Inputs: the game's DAT files (read only), the textures the DLL saved from the game's memory (addons\xihdui\ref), the
# fonts chosen. Outputs: out\ (fits, previews, ref\, ui\, the .bin files): local only, never committed (they are made
# from the game's files and from fonts).
param([switch]$SkipFits, [switch]$Install, [switch]$Force, [string]$Version = '', [string]$Fonts = 'saved', [string]$Cases = '', [switch]$Reload, [switch]$Free, [string]$Windower = '', [switch]$AshitaOnly)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
# where the game is: C:\Games\FFXI unless local.ps1 (beside this repo's README, never committed) sets $game
$game = 'C:\Games\FFXI'
$windower_dir = ''                               # (local.ps1's Windower folder, if it has one)
$windowerArg = $Windower
if (Test-Path (Join-Path $here '..\local.ps1')) { . (Join-Path $here '..\local.ps1') }
if ($Windower -ne $windowerArg) { throw 'local.ps1 sets $windower: name it $windower_dir (PowerShell''s names ignore case: $windower is this script''s -Windower)' }
if ($AshitaOnly) {
    if ($Windower) { throw '-AshitaOnly and -Windower: one or the other' }
    $Install = $true
}
# (-Install with local.ps1's Windower folder: both loaders, from this run, with one build and one version)
elseif ($Install -and -not $Windower -and $windower_dir) { $Windower = $windower_dir }
if ($Windower -and -not (Test-Path (Join-Path $Windower 'addons'))) {   # (before the build, not after it: a wrong folder stops here)
    throw "$Windower is not Windower's folder (no addons folder in it): -Windower <folder>, or `$windower_dir in local.ps1 (-AshitaOnly: Ashita's alone)"
}
$dat = "$game\SquareEnix\FINAL FANTASY XI\ROM\119\51.DAT"
$addon = "$game\ashita\addons\xihdui"
$root = (Resolve-Path (Join-Path $here '..')).Path
$dll = Join-Path $root 'dll'
$lua = Join-Path $root 'addon\xihdui.lua'
Push-Location $here
$priority = (Get-Process -Id $PID).PriorityClass
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'    # (and all it starts: the game may be open)
try {
    function py { python -I @args; if ($LASTEXITCODE) { throw "python $($args[0]) failed" } }
    # 1-3. the HD files, into out\ (the fonts asked for once, then the saved choice), with the asset check
    $opts = @('--work', (Join-Path $here 'out'), '--game', $game, '--fonts', $Fonts, '--harvested', "$addon\ref", '--check')
    if ($Force) { $opts += '--force' }
    if ($SkipFits) { $opts += '--skip-fits' }
    $opts += @('--flags', "$addon\flags")      # (the nations' flag pictures, as a player's build.cmd finds them)
    # (this checkout's build: the release, or between releases the release and a fourth number from git, never
    # committed: tools\xiver.py build. It names the DLL and goes into the copies installed and xh_build.txt)
    if (-not $Version) { $Version = "$(python -I (Join-Path $root 'tools\xiver.py') build)".Trim(); if ($LASTEXITCODE -or -not $Version) { throw 'tools\xiver.py build failed' } }
    $env:XI_VERSION = $Version
    if ($Install -and $Windower) { "installing into Ashita and Windower, one build: $Version" }
    # (the DLL at the same time, in the background: tools\native.py)
    $cc = Start-Process python -ArgumentList '-I', ('"' + (Join-Path $root 'tools\native.py') + '"'), 'compile', $Version -NoNewWindow -PassThru -RedirectStandardOutput out\compile.log -RedirectStandardError out\compile.err.log
    [void]$cc.Handle
    py ..\tools\build.py @opts
    # the same with only the free fonts xihdui carries, as a new player has it: for the gate (-Free; out\free; nothing installed)
    if ($Free) { py ..\tools\build.py --work (Join-Path $here 'out\free') --game $game --fonts free --harvested "$addon\ref" --flags "$addon\flags" }
    # 4. the DLL and its tests (version from xihdui.lua unless given), on Windows' own Direct3D 8 and on the game's own DXVK (its
    # d3d8.dll/d3d9.dll next to the test programs win the DLL search), then the addon's Lua tests (LuaJIT in WSL)
    $cc.WaitForExit(); Get-Content out\compile.log, out\compile.err.log
    if ($cc.ExitCode) { throw 'build failed' }
    # (FINAL FANTASY XI's folder: its own name, so $game stays the game's for the steps after; reusing $game here
    # sent the gate's ximap lookup into this folder, and the suite cases were skipped in every build)
    $ffxi = Split-Path (Split-Path $dat) -Parent | Split-Path -Parent
    py ..\tools\native.py test $Version (Join-Path $here 'out') $ffxi
    & (Join-Path $root 'tests\run.ps1')
    # 5. the replay regression gate (tools\regress.py): the captures in out\regress replayed through this build, with
    # the default settings and yours, against the approved images; a changed region stops the build here
    if (Test-Path out\regress\captures) {
        # (ximap's newest installed DLL, for the cases replayed with ximap over xihdui: the suite as loaded; by each part of
        # its version as a number, however many parts it has: a test build's ximap-0.31.0.5.3 stopped [version])
        $xm = Get-ChildItem "$game\ashita\addons\ximap\ximap-*.dll" -ErrorAction SilentlyContinue | Sort-Object { (($_.BaseName -replace '^ximap-', '') -split '\.' | ForEach-Object { '{0:D6}' -f [int]($_ -replace '\D', '') }) -join '.' } | Select-Object -Last 1
        $xa = if ($xm) { @('--ximap', $xm.FullName) } else { @() }
        $xa += @('--cells', $(if ($Free) { 'free,1440,1080' } else { '1440,1080' }))
        if ($Cases) { $xa += @('--only', $Cases); "the replay gate: only $Cases (a full build before committing)" }
        python -I ..\tools\regress.py --dll (Join-Path $dll "xihdui-$Version.dll") --cfg "$addon\xihdui.cfg" @xa
        if ($LASTEXITCODE) { throw 'the replay regression gate failed: see fonts\out\regress\report' }
    }
    else { 'the replay gate: no captures in out\regress\captures, so nothing was replayed (your own: CONTRIBUTING.md)' }
    # 6. ximap's arrow check on this pack: ximap draws its red point from xihdui's pack, from a cell the Wide Scan arrow
    # also uses (docs\PROTOCOL.md section 8); a pack that breaks it stops the build here. ximap checked out beside
    # xihdui (or beside its work copies' folder) is used; without it, or a version of it that can run this check alone,
    # it is skipped with a line saying so
    $xmt = @((Join-Path (Split-Path $root) 'ximap'), (Join-Path (Split-Path (Split-Path $root)) 'ximap')) | ForEach-Object { Join-Path $_ 'tests\test_layout.py' } | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $xmt) { "ximap's arrow check: skipped (ximap is not checked out beside xihdui)" }
    elseif (-not (Select-String -Path $xmt -Pattern '--only' -SimpleMatch -Quiet)) { "ximap's arrow check: skipped (this ximap's tests\test_layout.py cannot run it alone: --only)" }
    else {
        $env:XM_HDPACK = (Resolve-Path out\xh_textures.bin).Path
        python -I $xmt --only point_red
        $code = $LASTEXITCODE; Remove-Item Env:XM_HDPACK
        if ($code) { throw "ximap's arrow check failed on this pack (its red point): see the lines above" }
    }
    if ($Install) {
        New-Item -ItemType Directory -Force $addon | Out-Null
        # (the same version again, loaded by the open game: a loaded DLL can be renamed, not overwritten; moved aside,
        # the new one copied in, and the reload loads it. Earlier ones moved aside go once the game lets them go)
        Get-ChildItem $addon -Filter 'xihdui-*.dll.old*' -ErrorAction SilentlyContinue | ForEach-Object { try { Remove-Item $_.FullName -Force -ErrorAction Stop } catch {} }
        $inst = Join-Path $addon "xihdui-$Version.dll"
        if (Test-Path $inst) {
            try { [IO.File]::Open($inst, 'Open', 'ReadWrite', 'None').Close() }
            catch { Rename-Item $inst "xihdui-$Version.dll.old$([DateTime]::Now.ToString('HHmmss'))" }
        }
        $files = @((Join-Path $dll "xihdui-$Version.dll"), 'out\xh_sheet.bin', 'out\xh_glyphs.bin') + @(Get-Item out\xh_textures.bin, out\xh_help.bin, out\xh_bigfont.bin, out\xh_harvest.txt, out\xh_build.txt -ErrorAction SilentlyContinue | ForEach-Object FullName) + (Get-ChildItem (Join-Path $root 'addon\*.lua')).FullName
        Copy-Item $files $addon -Force
        py (Join-Path $root 'tools\xiver.py') stamp $Version (Join-Path $addon 'xihdui.lua')   # (the copy's version: this build's)
        "installed xihdui $Version to $addon (/addon reload xihdui in game)"
        if ($Reload) { & (Join-Path $root 'tools\remote.ps1') -Game all 'reload' }
    }
    if ($Windower) {                             # (Windower's: windower\MANIFEST's files, its DLL by version, and the HD files)
        $wdest = Join-Path $Windower 'addons\xihdui'
        New-Item -ItemType Directory -Force $wdest | Out-Null
        $winst = Join-Path $wdest "xihdui-$Version-windower.dll"   # (one a running game holds: moved aside, as above)
        Get-ChildItem $wdest -Filter 'xihdui-*-windower.dll.old*' -ErrorAction SilentlyContinue | ForEach-Object { try { Remove-Item $_.FullName -Force -ErrorAction Stop } catch {} }
        if (Test-Path $winst) {
            try { [IO.File]::Open($winst, 'Open', 'ReadWrite', 'None').Close() }
            catch { Rename-Item $winst "xihdui-$Version-windower.dll.old$([DateTime]::Now.ToString('HHmmss'))" }
        }
        $wfiles = foreach ($l in Get-Content (Join-Path $root 'windower\MANIFEST')) { if ($l.Trim()) { Join-Path $root ($l.Trim().Replace('{ver}', $Version).Replace('/', '\')) } }
        $wfiles += @('out\xh_sheet.bin', 'out\xh_glyphs.bin') + @(Get-Item out\xh_textures.bin, out\xh_help.bin, out\xh_bigfont.bin, out\xh_harvest.txt, out\xh_build.txt -ErrorAction SilentlyContinue | ForEach-Object FullName)
        Copy-Item $wfiles $wdest -Force
        py (Join-Path $root 'tools\xiver.py') stamp $Version (Join-Path $wdest 'xihdui.lua')
        "installed xihdui $Version (Windower) to $wdest (//lua reload xihdui in game)"
    }
} finally { (Get-Process -Id $PID).PriorityClass = $priority; Pop-Location }
