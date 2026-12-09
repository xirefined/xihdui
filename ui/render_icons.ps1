# Renders the nameplate icons made in Blender into ui\art (a developer's tool: they ship ready-made, so players never need Blender).
# How they are made and changed: docs\BLENDER_ICONS.md.
#   powershell -File ui\render_icons.ps1 [-Only question|info|green|red|yellow|se|arrows|globe] [-Out <folder>] [-Blender <blender.exe>] [-More name=value,...]
param([string[]]$Only = @('question', 'info', 'green', 'red', 'yellow', 'se', 'arrows', 'globe'), [string]$Out = '', [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe', [string[]]$More = @())
$ErrorActionPreference = 'Stop'
$ui = $PSScriptRoot
$Only = @($Only -split ','); $More = @($More | ForEach-Object { $_ -split ',(?=[a-z]\w*=)' })   # (-File gives a list as one word; a colour's commas belong to it)
if (-not $Out) { $Out = Join-Path $ui 'art' }
New-Item -ItemType Directory -Force $Out | Out-Null
$Out = (Resolve-Path $Out).Path
function render($script, [string[]]$what) {
    $ErrorActionPreference = 'Continue'                             # (Blender's own warnings are not failures)
    $o = & $Blender --background --factory-startup --python-exit-code 1 --python (Join-Path $ui $script) -- @what @More 2>&1
    if ($LASTEXITCODE) { $o | Select-Object -Last 12 | Out-Host; throw "rendering $($what -join ' ') failed" }
    "rendered $($what[-1])"
}
foreach ($i in $Only) {
    switch ($i) {
        'question' {
            $shape = Join-Path ([IO.Path]::GetTempPath()) 'xihdui_question_shape.npz'
            python -I -c "import runpy, sys; sys.path.insert(0, sys.argv[1]); sys.argv = ['question_mark.py', '--shape', sys.argv[2]]; runpy.run_path(sys.path[0] + '/question_mark.py', run_name='__main__')" $ui $shape
            if ($LASTEXITCODE) { throw 'question_mark.py --shape failed' }
            render 'blender_question.py' @($shape, (Join-Path $Out 'question_cg.png'))
            Remove-Item $shape
        }
        'info' { render 'blender_icons.py' @('info', (Join-Path $Out 'info_cg.png')) }
        'green' { render 'blender_orb.py' @('green', (Join-Path $Out 'orb_green.png')) }
        'red' { render 'blender_orb.py' @('red', (Join-Path $Out 'orb_red.png')) }
        'yellow' { render 'blender_orb.py' @('yellow', (Join-Path $Out 'orb_yellow.png')) }
        'globe' {
            $shape = Join-Path ([IO.Path]::GetTempPath()) 'xihdui_globe_shape.npz'
            python -I (Join-Path $ui 'globe_icon.py') --shape $shape
            if ($LASTEXITCODE) { throw 'globe_icon.py --shape failed' }
            render 'blender_icons.py' @('globe', (Join-Path $Out 'globe_cg.png'), "shape=$shape")
            Remove-Item $shape
        }
        'se' { render 'blender_orb.py' @('se', (Join-Path $Out 'se_ball.png')) }
        'arrows' { render 'blender_orb.py' @('arrows', (Join-Path $Out 'orb_arrows.png')) }
        default { throw "no icon '$i': question, info, green, red, yellow, se, arrows or globe" }
    }
}
