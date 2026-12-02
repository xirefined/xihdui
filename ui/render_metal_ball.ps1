# Renders the metal ball (ui\art\metal_ball.png) from its model, ui\models\metal_ball.blend ("Metal ball" by sannas66,
# CC BY 4.0: ASSETS.md), with xihdui's own material and lights (a developer's tool: the picture ships ready-made, so
# players never need Blender). The bars' end caps, the party MP bar's ends, the scroll bar's ball and its thumb's ends
# and the plain nameplate balls are all this one ball, coloured in the player's game (ui\hud.py metal_ball, ui\ball_icons.py).
#   powershell -File ui\render_metal_ball.ps1 [-Blender <blender.exe>] [-Out <png>]
# The shipped picture was rendered on 2026-10-29 (commit 12b98ef: white satin metal, roughness 0.8, lights=left with
# right=1). With Blender 5.1 these settings (key=2.2) come closest to it, about 8 levels in 255 apart on average; the
# old setup can't be rebuilt exactly. So a re-render is new art: write it to -Out first, compare it in the replayer
# (hdart=0 against 1) and run tools\assetcheck.py, as for any picture, before it replaces ui\art\metal_ball.png.
param([string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe',
      [string]$Out = (Join-Path ([IO.Path]::GetTempPath()) 'metal_ball.png'))
$ErrorActionPreference = 'Stop'
$ui = $PSScriptRoot
& $Blender --background --disable-autoexec --factory-startup (Join-Path $ui 'models\metal_ball.blend') `
    --python (Join-Path $ui 'blender_ball.py') -- $Out `
    size=512 color=1,1,1 metallic=1 roughness=0.8 lights=left right=1 key=2.2 | Out-Null
if ($LASTEXITCODE) { throw 'rendering the metal ball failed' }
"rendered $Out (compare it before it replaces ui\art\metal_ball.png)"
