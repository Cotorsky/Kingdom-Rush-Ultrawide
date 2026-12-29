-- Controller-only installation. Preserve the original display and camera setup.
assert(love.filesystem.load("kr00.lua"))(...)
local function bound(v, a, b) return math.max(a, math.min(b, v)) end
