-- Beside warp.lua, before pages.lua: the scene 'eve' plays the lines of an event file without pressing circle, so each page
-- stands as long as in the game. For the lines of tools/tour.py that no event run reaches (branches for other heroes).
local press, mem = L.press, PCSX.getMemPtr()
local function r32(a) a = a % 0x200000; return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216 end
L.press = function(key, frames)
  local playing = r32(0x800DA410) == 0x800E7A00 and mem[0x94AA4] ~= 0 -- warp.lua's synthetic script runs
  return press(playing and key == "circle" and "-" or key, frames)
end
