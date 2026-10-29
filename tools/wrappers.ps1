# xihdui's native tests (dll\test.exe: names, damage numbers, relayout; dll\test_canvas.exe: the 4x menu canvas) on
# the Direct3D 8s players use, each in a folder of its own (build\wrappers\<name>) beside copies of the programs and the
# DLL (a d3d8.dll next to the program wins the DLL search). Each test prints which d3d8.dll ran and what it drew with.
# With an unpacked FFXiMain.dll image ($image in local.ps1, or XIHDUI_IMAGE; never committed) dll\test_code.exe runs
# too, at both of the game's load addresses: the game's code found by its bytes, and when it has moved.
#   windows    Windows' own Direct3D 8
#   dxvk       the game's DXVK (its d3d8.dll and d3d9.dll), when the game has it
#   d3d8to9    crosire's d3d8to9: Direct3D 8 on Windows' Direct3D 9
#   dgv-d3d11  dgVoodoo2's D3D8.dll, its output on Direct3D 11
#   dgv-d3d12  dgVoodoo2's D3D8.dll, its output on Direct3D 12
# The wrappers are downloaded by hand into build\wrappers\dl (never committed): d3d8to9.dll (d3d8to9's d3d8.dll),
# dgv_D3D8.dll and dgVoodoo.conf (dgVoodoo2's MS\x86\D3D8.dll and its dgVoodoo.conf). Run after dll\build.sh, with
# the HD files built (fonts\out).
#   powershell -File tools\wrappers.ps1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$game = 'C:\Games\FFXI'
if (Test-Path (Join-Path $root 'local.ps1')) { . (Join-Path $root 'local.ps1') }
$ver = ([regex]::Match((Get-Content (Join-Path $root 'addon\xihdui.lua') -Raw), "addon.version\s*=\s*'([\d.]+)'")).Groups[1].Value
$dll = Join-Path $root 'dll'; $out = Join-Path $root 'fonts\out'; $dl = Join-Path $root 'build\wrappers\dl'
$sheet = Join-Path $out 'hdui_sheet.bin'; $glyphs = Join-Path $out 'hdui_glyphs.bin'
if (-not $image) { $image = $env:XIHDUI_IMAGE }
$fails = 0
function run($name, $files) {
    $d = Join-Path $root "build\wrappers\$name"
    if (Test-Path $d) { Remove-Item -Recurse -Force $d }
    New-Item -ItemType Directory -Force $d | Out-Null
    foreach ($k in $files.Keys) {
        if (-not (Test-Path $files[$k])) { "${name}: no $($files[$k]): skipped"; return }
        Copy-Item $files[$k] (Join-Path $d $k)
    }
    Copy-Item (Join-Path $dll 'test.exe'), (Join-Path $dll 'test_canvas.exe'), (Join-Path $dll 'test_code.exe'), (Join-Path $dll "xihdui-$ver.dll") $d
    $env:DXVK_LOG_LEVEL = 'none'
    Push-Location $d   # (dgVoodoo reads its dgVoodoo.conf from the current folder or the program's)
    try {
        $a = & "$d\test.exe" "$d\xihdui-$ver.dll" $sheet $glyphs 2>&1 | Out-String; $ca = $LASTEXITCODE
        $b = & "$d\test_canvas.exe" "$d\xihdui-$ver.dll" 2>&1 | Out-String; $cb = $LASTEXITCODE
        $c = ''; $cc = 0
        if ($image -and (Test-Path $image)) {
            foreach ($at in '10000000', '0E8E0000') {
                $c += & "$d\test_code.exe" "$d\xihdui-$ver.dll" $image $at 2>&1 | Out-String; if ($LASTEXITCODE) { $cc = $LASTEXITCODE }
            }
        }
    } finally { Pop-Location }
    Set-Content (Join-Path $d 'test.log') ($a + $b + $c) -Encoding utf8
    $which = ([regex]::Match($a, 'd3d8\.dll: (.*)')).Groups[1].Value.Trim()
    $runs = @(@('test', $a, $ca), @('test_canvas', $b, $cb)); if ($c) { $runs += ,@('test_code', $c, $cc) }
    foreach ($r in $runs) {
        $n = ([regex]::Matches($r[1], '(?m)^ok ')).Count
        if ($r[2] -eq 0) { "${name}: $($r[0]) all passed ($n checks)" }
        else { "${name}: $($r[0]) FAILED (exit $($r[2]))"; $r[1] -split "`n" | Where-Object { $_ -match 'FAIL|failed' } | Select-Object -First 15 | ForEach-Object { "  $_" }; $script:fails++ }
    }
    "  $which"
}
function conf($api) {   # dgVoodoo.conf with its output set, windowed, no watermark
    $c = (Get-Content (Join-Path $dl 'dgVoodoo.conf')) -replace '^OutputAPI\s*=.*', "OutputAPI                            = $api" `
        -replace '^FullScreenMode\s*=.*', 'FullScreenMode                       = false' -replace '^dgVoodooWatermark\s*=.*', 'dgVoodooWatermark                   = false'
    $p = Join-Path $root "build\wrappers\dgVoodoo-$api.conf"
    Set-Content $p $c -Encoding ascii
    return $p
}
run 'windows' @{}
$dxvk = if (Test-Path "$game\d3d8.dll") { $game } else { Join-Path $dll 'dxvk' }   # (else the copy build_all.ps1 made)
if (Test-Path "$dxvk\d3d8.dll") { run 'dxvk' @{ 'd3d8.dll' = "$dxvk\d3d8.dll"; 'd3d9.dll' = "$dxvk\d3d9.dll" } }
run 'd3d8to9' @{ 'd3d8.dll' = (Join-Path $dl 'd3d8to9.dll') }
if (Test-Path (Join-Path $dl 'dgVoodoo.conf')) {
    run 'dgv-d3d11' @{ 'D3D8.dll' = (Join-Path $dl 'dgv_D3D8.dll'); 'dgVoodoo.conf' = (conf 'd3d11_fl11_0') }
    run 'dgv-d3d12' @{ 'D3D8.dll' = (Join-Path $dl 'dgv_D3D8.dll'); 'dgVoodoo.conf' = (conf 'd3d12_fl11_0') }
}
if ($fails) { "wrappers: $fails failed"; exit 1 } else { 'wrappers: all passed' }
