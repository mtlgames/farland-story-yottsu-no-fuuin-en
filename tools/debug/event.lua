-- Start any scenario event from a cold boot: New Game runs event 0, so point event 0's script at event EVENT.
-- emu.py CUE --route tools/routes/newgame.txt --script tools/debug/event.lua --var EVENT=187
-- Events are listed by tools/scripts_dis.py. MAP=<n> (optional) also sets the stage number the event starts on.
local TABLE, STAGE = 0x93C58, 0xDA3C8
local mem = PCSX.getMemPtr()
local function r32(a) return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 end
local target
L.on_frame(function(n)
  if n < 1000 or n > 1700 then return end
  if not target then
    target = r32(TABLE + EVENT * 4)
    L.log(string.format("event %d script at 80%06x", EVENT, target))
  end
  for i = 0, 2 do mem[TABLE + i] = math.floor(target / 256 ^ i) % 256 end
  if MAP then mem[STAGE] = MAP end
end)
