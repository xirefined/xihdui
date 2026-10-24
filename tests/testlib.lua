-- A small test helper: cases, equality checks with readable failures, a summary and an exit code.
local t = { failed = 0, passed = 0 }

local function show(v)
    if (type(v) == 'table') then
        local parts = {}
        for i, x in ipairs(v) do parts[i] = show(x) end
        return '{ ' .. table.concat(parts, ', ') .. ' }'
    end
    if (type(v) == 'string') then return string.format('%q', v) end
    return tostring(v)
end

local current
function t.case(name, fn)
    current = name
    local ok, err = pcall(fn)
    if (not ok) then
        t.failed = t.failed + 1
        print('FAIL  ' .. name .. ': error: ' .. tostring(err))
    end
end
local function report(ok, what)
    if (ok) then t.passed = t.passed + 1
    else t.failed = t.failed + 1; print('FAIL  ' .. current .. ': ' .. what) end
end
function t.ok(cond, what) report(cond and true or false, what or 'expected true') end
function t.eq(a, b, what) report(a == b, (what and what .. ': ' or '') .. 'got ' .. show(a) .. ', expected ' .. show(b)) end
function t.same(a, b, what) report(show(a) == show(b), (what and what .. ': ' or '') .. 'got ' .. show(a) .. ', expected ' .. show(b)) end
function t.done()
    print(string.format('%s: %d checks passed, %d failed', arg and arg[0] or 'tests', t.passed, t.failed))
    os.exit(t.failed == 0 and 0 or 1)
end
return t
