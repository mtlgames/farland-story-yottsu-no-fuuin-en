-- Beside warp.lua without a SCENE: says when a loaded save has reached the map (warp.lua's byte 800E7FF1), with pictures of
-- the screens on the way. For tools/tour.py.
local mem, since = PCSX.getMemPtr(), 0
L.on_frame(function(n)
  since = mem[0xE7FF1] == 1 and since + 1 or 0
  if since == 60 then
    L.log("ON THE MAP frame " .. n)
    L.stop()
  end
  if n % 60 == 0 and n > 1500 then L.shot(string.format("s%05d.png", n)) end
end)
