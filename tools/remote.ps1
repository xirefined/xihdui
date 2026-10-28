# Runs xihdui commands in the open game through the addon's remote file, waits for them to be read, and prints what
# they said. One command per argument: .\remote.ps1 'capture' 'menuspacing 2.75' 'reload' 'screenshot'
# (only /xh commands, plus reload and screenshot; see the remote section of addon\xihdui.lua)
param([Parameter(Position = 0, ValueFromRemainingArguments)] [string[]]$Commands)
$TimeoutSec = 30
$game = 'C:\Games\FFXI'                                 # (or local.ps1's, beside the README: never committed)
if (Test-Path (Join-Path $PSScriptRoot '..\local.ps1')) { . (Join-Path $PSScriptRoot '..\local.ps1') }
$dir = "$game\ashita\addons\xihdui"
$log = Join-Path $dir 'remote.log'
$before = if (Test-Path $log) { (Get-Content $log).Count } else { 0 }
Set-Content -Path (Join-Path $dir 'remote.txt') -Value $Commands -Encoding ascii
$t = 0
while ((Test-Path (Join-Path $dir 'remote.txt')) -and $t -lt $TimeoutSec * 4) { Start-Sleep -Milliseconds 250; $t++ }
if (Test-Path (Join-Path $dir 'remote.txt')) { Write-Output 'not read: is the game open with xihdui loaded?'; exit 1 }
Start-Sleep -Milliseconds 300
if (Test-Path $log) { Get-Content $log | Select-Object -Skip $before }
