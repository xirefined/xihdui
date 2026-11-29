# Runs xihdui commands in an open game through the addon's remote files, waits for them to be read, and prints what
# they said. One command per argument: .\remote.ps1 'capture' 'menuspacing 2.75' 'reload' 'screenshot'
# (only /xh commands, plus reload and screenshot; see the remote section of addon\xihdui.lua)
#   -Game retail | private | <process id> | all   which game (all: every one open); without it, the one open (refused
#                                           when several are)
#   -Games                                  the open games: process id, retail or private server, character
param([Parameter(Position = 0, ValueFromRemainingArguments)] [string[]]$Commands, [Alias('Game')] [string]$Which = '', [switch]$Games)
$TimeoutSec = 30
$game = 'C:\Games\FFXI'                                 # (or local.ps1's, beside the README: never committed)
if (Test-Path (Join-Path $PSScriptRoot '..\local.ps1')) { . (Join-Path $PSScriptRoot '..\local.ps1') }
$dir = "$game\ashita\addons\xihdui\remote"
# (the addon reads and writes there only when the folder exists: a player's install has none. Made here, a game
# records itself within half a second, and the wait below gives it that)
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
# (each game's own record, remote\<pid>.txt; one left by a game that has closed is passed over)
function Get-Open {
    $got = @()
    foreach ($f in @(Get-ChildItem "$dir\*.txt" -ErrorAction SilentlyContinue)) {
        $id = 0; if (-not [int]::TryParse($f.BaseName, [ref]$id)) { continue }
        if (-not (Get-Process -Id $id -ErrorAction SilentlyContinue)) { continue }
        $r = @{ pid = $id }
        foreach ($l in Get-Content $f.FullName -ErrorAction SilentlyContinue) { if ($l -match '^(\w+) ?(.*)$') { $r[$Matches[1]] = $Matches[2] } }
        $got += [pscustomobject]$r
    }
    return ,$got
}
function Get-Pick($open) {
    if ($Which -eq 'all') { return ,@($open) }
    if ($Which -match '^\d+$') { return ,@($open | Where-Object { $_.pid -eq [int]$Which }) }
    if ($Which) { return ,@($open | Where-Object { $_.server -eq $Which }) }
    return ,@($open)
}
$open = Get-Open
if ($Games) {
    if (-not $open) { 'no game open with xihdui loaded' }
    foreach ($g in $open) { '{0}  {1}  {2}  xihdui {3}' -f $g.pid, $g.server, $(if ($g.name) { $g.name } else { '(not in game)' }), $g.version }
    return
}
if (-not $Commands) { 'no commands given'; exit 2 }
$pick = Get-Pick $open
# (a game reloading xihdui takes its record away and writes it again a moment later: a few seconds for it)
# (only when that game is running: no game recorded at all, the process asked for, or pol.exe for retail)
$running = (-not $open) -or ($Which -match '^\d+$' -and (Get-Process -Id ([int]$Which) -ErrorAction SilentlyContinue)) -or ($Which -eq 'retail' -and (Get-Process pol -ErrorAction SilentlyContinue))
for ($i = 0; $running -and $i -lt 16 -and $pick.Count -eq 0; $i++) { Start-Sleep -Milliseconds 500; $open = Get-Open; $pick = Get-Pick $open }
if ($pick.Count -eq 0) {
    if ($open) { "no such game open ($Which); open: " + (($open | ForEach-Object { "$($_.pid) $($_.server)" }) -join ', ') }
    else { 'not read: is a game open with xihdui 0.16.79 or later loaded? (older ones read one remote.txt for every game)' }
    exit 1
}
if ($pick.Count -gt 1 -and $Which -eq 'all') {          # (each in turn: what each said)
    foreach ($g in $pick) { "game $($g.pid) ($($g.server)):"; & $PSCommandPath -Game $g.pid @Commands }
    return
}
if ($pick.Count -gt 1) {
    'several games are open: say which with -Game retail, -Game private or -Game <process id>:'
    foreach ($g in $pick) { '  {0}  {1}  {2}' -f $g.pid, $g.server, $g.name }
    exit 2
}
$id = $pick[0].pid
$inbox = "$dir\$id.in"; $log = "$dir\$id.log"
$before = if (Test-Path $log) { (Get-Content $log).Count } else { 0 }
Set-Content -Path $inbox -Value $Commands -Encoding ascii
$t = 0
while ((Test-Path $inbox) -and $t -lt $TimeoutSec * 4) { Start-Sleep -Milliseconds 250; $t++ }
if (Test-Path $inbox) { Remove-Item $inbox -ErrorAction SilentlyContinue; "not read by game $id ($($pick[0].server)) in $TimeoutSec s"; exit 1 }
Start-Sleep -Milliseconds 300
if (Test-Path $log) { Get-Content $log | Select-Object -Skip $before }
