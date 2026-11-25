# The project's own build: xihdui's HD files (tools\build.py, the same build a release's build.cmd runs), then the DLL
# and all the tests.
#   .\build_all.ps1                 what is out of date, then the DLL build + tests: each step runs only when what it
#                                   makes is missing or older than what it is made from (its script, the game's file,
#                                   the fonts, the step before), so a build after a small change takes a minute or two
#   .\build_all.ps1 -Force          every step again (the fits take about six minutes)
#   .\build_all.ps1 -SkipFits       reuse the fits in out\ even if out of date
#   .\build_all.ps1 -Install        also copy the DLL, the addon and the HD files into the game's addons\xihdui folder
#   .\build_all.ps1 -Fonts ask      choose the fonts again (tools\fontroles.py; kept in out\fonts.json)
#   .\build_all.ps1 -Cases a,b      while testing one thing: the replay gate runs only these cases (tools\regress_cases.json),
#                                   and approved images are not taken; a full build (no -Cases) before committing
#   .\build_all.ps1 -Free           also build with only the free fonts and gate that (a release does: tools\release.py)
#   .\build_all.ps1 -Reload         after -Install, reload xihdui in the open game (tools\remote.ps1)
# (XIHDUI_TIMES=1: how long each step of tools\build.py takes)
# Inputs: the game's DAT files (read only), the textures the DLL saved from the game's memory (addons\xihdui\ref), the
# fonts chosen. Outputs: out\ (fits, previews, ref\, ui\, the .bin files): local only, never committed (they are made
# from the game's files and from fonts).
param([switch]$SkipFits, [switch]$Install, [switch]$Force, [string]$Version = '', [string]$Fonts = 'saved', [string]$Cases = '', [switch]$Reload, [switch]$Free)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
# where the game is: C:\Games\FFXI unless local.ps1 (beside this repo's README, never committed) sets $game
$game = 'C:\Games\FFXI'
if (Test-Path (Join-Path $here '..\local.ps1')) { . (Join-Path $here '..\local.ps1') }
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
    py ..\tools\build.py @opts
    # the same with only the free fonts xihdui carries, as a new player has it: for the gate (-Free; out\free; nothing installed)
    if ($Free) { py ..\tools\build.py --work (Join-Path $here 'out\free') --game $game --fonts free --harvested "$addon\ref" --flags "$addon\flags" }
    # 4. the DLL and its tests (version from xihdui.lua unless given), then the addon's Lua tests (LuaJIT in WSL)
    if (-not $Version) { $Version = ([regex]::Match((Get-Content $lua -Raw), "addon.version\s*=\s*'([\d.]+)'")).Groups[1].Value }
    wsl -e bash "$(wsl -e wslpath -a $dll)/build.sh" $Version
    if ($LASTEXITCODE) { throw 'build failed' }
    # the native tests, all at once; the same ones on the game's own DXVK too (its d3d8.dll/d3d9.dll next to the test
    # programs win the DLL search)
    $tests = New-Object System.Collections.ArrayList
    function Start-Tests($d, $hd, $say) {
        $lib = '"' + (Join-Path $d "xihdui-$Version.dll") + '"'
        foreach ($t in @('test', "$lib `"$hd\hdui_sheet.bin`" `"$hd\hdui_glyphs.bin`""), @('test_canvas', $lib)) {
            $o = Join-Path $d "$($t[0])-out.log"
            $p = Start-Process (Join-Path $d "$($t[0]).exe") $t[1] -NoNewWindow -PassThru -RedirectStandardOutput $o -RedirectStandardError "$o.err.log"
            [void]$p.Handle                          # (asked for now, or the exit code is lost)
            [void]$tests.Add(@($p, $o, "$say$($t[0])"))
        }
    }
    Start-Tests $dll 'out' ''
    # (FINAL FANTASY XI's folder: its own name, so $game stays the game's for the steps after; reusing $game here
    # sent the gate's ximap lookup into this folder, and the suite cases were skipped in every build)
    $ffxi = Split-Path (Split-Path $dat) -Parent | Split-Path -Parent
    if (Test-Path "$ffxi\d3d8.dll") {
        $dx = Join-Path $dll 'dxvk'
        New-Item -ItemType Directory -Force $dx | Out-Null
        Get-ChildItem $dx -Filter 'xihdui-*.dll' | Where-Object Name -ne "xihdui-$Version.dll" | Remove-Item -Force   # (earlier builds' copies)
        Copy-Item "$ffxi\d3d8.dll", "$ffxi\d3d9.dll", (Join-Path $dll 'test.exe'), (Join-Path $dll 'test_canvas.exe'), (Join-Path $dll "xihdui-$Version.dll"), out\hdui_sheet.bin, out\hdui_glyphs.bin $dx -Force   # (the HD files too: crash reports are written beside them, one test's over the other's)
        $env:DXVK_LOG_LEVEL = 'none'
        Start-Tests $dx $dx 'DXVK: '
    }
    $bad = @()
    foreach ($t in $tests) {
        if (-not $t[0].WaitForExit(120000)) { $t[0].Kill(); $bad += "$($t[2]) (not done in 2 minutes)"; continue }
        Get-Content $t[1], "$($t[1]).err.log" | Select-String 'FAIL|all passed' | ForEach-Object { "$($t[2]): $_" }
        if ($t[0].ExitCode) { $bad += $t[2] }
    }
    if ($bad) { throw "tests failed: $($bad -join ', ')" }
    & (Join-Path $root 'tests\run.ps1')
    # 5. the replay regression gate (tools\regress.py): the captures in out\regress replayed through this build, with
    # the default settings and yours, against the approved images; a changed region stops the build here
    if (Test-Path out\regress\captures) {
        # (ximap's newest installed DLL, for the cases replayed with ximap over xihdui: the suite as loaded)
        $xm = Get-ChildItem "$game\ashita\addons\ximap\ximap-*.dll" -ErrorAction SilentlyContinue | Sort-Object { [version]($_.BaseName -replace '^ximap-', '') } | Select-Object -Last 1
        $xa = if ($xm) { @('--ximap', $xm.FullName) } else { @() }
        $xa += @('--cells', $(if ($Free) { 'free,1440,1080' } else { '1440,1080' }))
        if ($Cases) { $xa += @('--only', $Cases); "the replay gate: only $Cases (a full build before committing)" }
        python -I ..\tools\regress.py --dll (Join-Path $dll "xihdui-$Version.dll") --cfg "$addon\xihdui.cfg" @xa
        if ($LASTEXITCODE) { throw 'the replay regression gate failed: see fonts\out\regress\report' }
    }
    else { 'the replay gate: no captures in out\regress\captures, so nothing was replayed (your own: CONTRIBUTING.md)' }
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
        $files = @((Join-Path $dll "xihdui-$Version.dll"), 'out\hdui_sheet.bin', 'out\hdui_glyphs.bin') + @(Get-Item out\hdui_textures.bin, out\hdui_help.bin, out\hdui_bigfont.bin, out\hdui_harvest.txt, out\hdui_build.txt -ErrorAction SilentlyContinue | ForEach-Object FullName) + (Get-ChildItem (Join-Path $root 'addon\*.lua')).FullName
        Copy-Item $files $addon -Force
        "installed xihdui $Version to $addon (/addon reload xihdui in game)"
        if ($Reload) { & (Join-Path $root 'tools\remote.ps1') 'reload' }
    }
} finally { (Get-Process -Id $PID).PriorityClass = $priority; Pop-Location }
