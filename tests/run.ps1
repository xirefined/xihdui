# Runs the Lua tests (LuaJIT in WSL, as Ashita uses LuaJIT) and the Lua syntax check of every addon file.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $fail = 0
    foreach ($f in Get-ChildItem ..\addon\*.lua) {
        wsl -e luajit -e "assert(loadfile([[../addon/$($f.Name)]]))"
        if ($LASTEXITCODE) { "syntax error in $($f.Name)"; $fail++ }
    }
    foreach ($f in Get-ChildItem ..\windower\xihdui\*.lua) {   # (Windower's entry and host)
        wsl -e luajit -e "assert(loadfile([[../windower/xihdui/$($f.Name)]]))"
        if ($LASTEXITCODE) { "syntax error in windower\xihdui\$($f.Name)"; $fail++ }
    }
    foreach ($t in 'test_core.lua', 'test_ui.lua', 'test_app.lua', 'test_ashita_entry.lua', 'test_windower.lua', 'test_xireport.lua', 'test_xiupdate.lua', 'lua51_check.lua') {
        wsl -e luajit $t
        if ($LASTEXITCODE) { $fail++ }
    }
    python -I test_build_fonts.py      # (the build's font choice: /xh build's window never stops to ask)
    if ($LASTEXITCODE) { $fail++ }
    if ($fail) { throw "$fail test file(s) failed" }
} finally { Pop-Location }
