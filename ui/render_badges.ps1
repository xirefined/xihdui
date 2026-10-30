# Renders the item badges' passes into ui\art\badges (a developer's tool: they ship ready-made, so players never
# need Blender). Each badge is Blender's own sphere with its word (the game's badge letters drawn again, ui\badges.py)
# printed on it under a soft clear coat, lit for a label (a band of light along the top, a glow low down, the middle
# even), with a faint marbling and unevenness. Every pass is grey, one part of the ball white and the rest black:
#   zero.png              no colour anywhere (the coat's reflections alone); alpha.png the ball's outline
#   <word>_ball.png       the ball's own colour (not under the word); <word>_fill.png the letters; <word>_edge.png
#                         their outline
# ui\badges.py adds them up in each badge's colours from the player's game (light is linear in a surface's colour).
#   powershell -File ui\render_badges.ps1 [-Blender <blender.exe>]
param([string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe')
$ErrorActionPreference = 'Stop'
$ui = $PSScriptRoot
$out = Join-Path $ui 'art\badges'
$masks = Join-Path ([IO.Path]::GetTempPath()) 'xihdui_badge_masks'
New-Item -ItemType Directory -Force $out, $masks | Out-Null
python -I (Join-Path $ui 'badges.py') --masks pixel $masks
if ($LASTEXITCODE) { throw 'badges.py --masks failed' }
$look = @('size=256', 'sphere=1', 'metallic=0', 'lights=bands', 'samples=128', 'world=0.3,0.4', 'roughness=0.6',
          'coat=0.4', 'coatrough=0.3', 'top=5', 'bottom=4', 'topsize=3', 'bottomsize=4.5', 'front=1.0', 'marble=0.2', 'bump=0.03')
function render($file, [string[]]$more) {
    & $Blender --background --disable-autoexec --factory-startup --python (Join-Path $ui 'blender_ball.py') -- (Join-Path $out $file) @look @more | Out-Null
    if ($LASTEXITCODE) { throw "rendering $file failed" }
}
render 'zero.png' @('albedo=zero')
render 'alpha.png' @('albedo=ball', 'rgba=1')
foreach ($w in 'Alt', 'Aug', 'Ex', 'Rare', 'Tmp') {
    foreach ($p in 'ball', 'fill', 'edge') { render "$w`_$p.png" @("albedo=$p", "masks=$(Join-Path $masks $w)") }
}
"rendered into $out"
