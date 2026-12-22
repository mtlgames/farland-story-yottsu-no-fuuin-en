-- Is a RAM range free? Fill it with A5 at frame FILL_AT (default 1000), then log every 600 frames which part changed.
-- emu.py CUE --route tools/routes/newgame.txt --script tools/debug/canary.lua --var LO=0xE0420 --var HI=0xE8000
-- Combine with event.lua's EVENT by passing it to that script instead; this one also takes EVENT for that reason.
local TABLE = 0x93C58
local mem = PCSX.getMemPtr()
local fill_at = FILL_AT or 1000
local target
L.on_frame(function(n)
  if EVENT and n >= fill_at and n <= 1700 then
    target = target or { mem[TABLE + EVENT * 4], mem[TABLE + EVENT * 4 + 1], mem[TABLE + EVENT * 4 + 2] }
    for i = 1, 3 do mem[TABLE + i - 1] = target[i] end
  end
  if n == fill_at then
    local used, first, last = 0, nil, nil
    for a = LO, HI - 1 do
      if mem[a] ~= 0 then used = used + 1; first = first or a; last = a end
      mem[a] = 0xA5
    end
    L.log(string.format("fill %06x-%06x: %d bytes were non-zero (%06x..%06x)", LO, HI, used, first or 0, last or 0))
  elseif n > fill_at and n % 600 == 0 then
    local changed, first, last = 0, nil, nil
    for a = LO, HI - 1 do
      if mem[a] ~= 0xA5 then changed = changed + 1; first = first or a; last = a end
    end
    L.log(string.format("frame %d: %d bytes changed (%06x..%06x)", n, changed, first or 0, last or 0))
  end
end)
