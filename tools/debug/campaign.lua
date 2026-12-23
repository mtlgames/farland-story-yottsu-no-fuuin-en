-- Plays the whole game in one run, New Game to the staff roll, with the party the story gives (docs/re/debug.md, "The
-- campaign"). Run by tools/campaign.py. No code of the game is changed: units are put beside their target in RAM, then act
-- through the game's own menus (event targets and bosses first), so battles, wins, joining members, saves and stage changes happen as for a player.
--   GAP=n: frames between two presses of circle in dialogue (default 24)   UNTIL=n: stop once stage n is on the map
--   FASTMODE=1: the setting "Fast Mode" is on from the first turn, as if chosen in the menu (scenes then skip themselves)
--   SKIP='unit26/3': never go for this goal (the names are in the ACT lines), to see a stage end without it
--   RESUME=1: go on from a state (emu.py --state-in OUT/stNN.sstate) instead of booting
-- OUT/stNN.sstate: the first turn of each stage. log.txt: STAGE, EVENT, ACT, TURN, GAMEOVER, THE END lines with frames.
local STAGE_NO, SCRIPT_ON, SCRIPT, STATE, SUB = 0x800DA3C8, 0x80094AA4, 0x800DA410, 0x80097A69, 0x80097A6A
local UNITS, OCCUPIED, EVENTS, STAGES = 0x800DD98C, 0x800BE0E4, 0x80093C58, 0x8009594C
local MENU, MENU_ROW, SYS, SYS_ROW = 0x800979AC, 0x800979B0, 0x800979D0, 0x800979D2
local MOVE, AFTER_ROW, CX, CY = 0x800979EE, 0x800979E8, 0x800D8DBC, 0x800D8DC0 -- move: state; menu row after it; cursor (pixels)
local ANIM, TURN = 0x800D9A18, 0x800BEF6C

local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function w8(a, v) mem[a % 0x200000] = v end
local function r16(a) return r8(a) + r8(a + 1) * 256 end
local function s16(a) local v = r16(a); return v < 32768 and v or v - 65536 end
local function r32(a) return r16(a) + r16(a + 2) * 65536 end
local function w16(a, v) v = v % 65536; w8(a, v % 256); w8(a + 1, math.floor(v / 256)) end

local frame = 0
local function idle(n) for _ = 1, n do coroutine.yield() end end
local function tap(key, gap)
  L.press(key, 4); L.press("-", gap or 24)
  while not L.route_done() do coroutine.yield() end
  coroutine.yield()
end
local function reach(cond, max, key, gap) -- wait for cond, pressing key meanwhile; false after max frames
  local stop = frame + max
  while not cond() do
    if frame > stop then return false end
    if key then tap(key, gap) else coroutine.yield() end
  end
  return true
end

local function U(i) return UNITS + 28 * i end
local function live(i) return r8(U(i) + 5) ~= 0 and s16(U(i) + 0x12) > 0 end
local function script_on() return r8(SCRIPT_ON) ~= 0 end
local function free() return r8(STATE) == 4 and r8(SUB) == 0 and not script_on() end
local function cell(x, y) return OCCUPIED + y * 32 + x end

local function place(i, x, y)
  local u = U(i)
  local old = cell(s16(u), s16(u + 2))
  if r8(old) == i + 1 then w8(old, 0) end
  w16(u, x); w16(u + 2, y); w8(cell(x, y), i + 1)
  local p = r32(0x800BF88C)
  for _ = 1, 48 do
    if p == 0 then break end
    if r8(p + 8) == i then w16(p + 4, x * 16); w16(p + 6, y * 16) end
    p = r32(p)
  end
end
local function cursor(x, y) -- with the d-pad, as a player does
  for _ = 1, 80 do
    local cx, cy = math.floor(s16(CX) / 16), math.floor(s16(CY) / 16)
    if cx == x and cy == y then idle(6); return true end
    if not free() and r16(MOVE) ~= 10 then return false end
    tap(cx < x and "right" or cx > x and "left" or cy < y and "down" or "up", 9)
  end
  return false
end
local function menu(i) -- the action menu of unit i
  if not cursor(s16(U(i)), s16(U(i) + 2)) then return false end
  return reach(function() return r8(MENU) == 0x0B end, 200, "circle", 30)
end
local function offers(row) return math.floor(r16(0x800979AE) / 2 ^ row) % 2 == 1 end -- 0 move, 2 attack; else the cursor slips on
local function back()reach(function() return free() and r8(MENU) == 0 end, 600, "cross", 24) end

local fights = 0
local function attack(i, e)
  local two = r8(0x800990FE + 0x14 * r8(U(i) + 0xF)) % 4 == 2 and 2 or 1
  local x, y, ax, ay = s16(U(e)), s16(U(e) + 2), s16(U(0)), s16(U(0) + 2)
  local best, bx, by = 1e9, nil, nil
  for _, d in ipairs({ { two, 0 }, { -two, 0 }, { 0, two }, { 0, -two } }) do
    local nx, ny = x + d[1], y + d[2]
    if nx >= 1 and ny >= 1 and nx < 31 and ny < 31 and (r8(cell(nx, ny)) == 0 or r8(cell(nx, ny)) == i + 1) then
      local far = math.abs(nx - ax) + math.abs(ny - ay) -- towards Arc: away from the map's edge
      if far < best then best, bx, by = far, nx, ny end
    end
  end
  if not bx then return nil end -- walled in by others: once they are beaten
  place(i, bx, by)
  if not menu(i) or not offers(2) then back(); return false end
  local n, at = r8(0x80097988), nil
  for k = 0, (n <= 16 and n or 0) - 1 do if r32(0x800C10B0 + 4 * k) == U(e) then at = k end end
  if not at then back(); return false end
  w16(U(e) + 0x12, 1); w8(U(e) + 0x17, 0); w8(U(e) + 0x19, 0); w8(U(e) + 0x1A, 0) -- one hit is enough, no dodging
  fights = fights + 1
  w8(ANIM, fights <= 2 and 1 or 0) -- the battle scene for the first two fights of a stage, the short way after that
  w16(MENU_ROW, 2); idle(6); tap("circle", 40)
  w16(0x800979F6, at); idle(4)
  tap("circle", 30)
  return reach(function() return r8(U(i) + 4) ~= 0 or script_on() end, 3000, "circle", 30)
end
local function walk(i, x, y) -- a move that ends on x, y, then "wait": what sets off the events of an area
  place(i, x, y)
  if not menu(i) or not offers(0) then back(); return false end
  w16(MENU_ROW, 0); idle(6); tap("circle", 40)
  if not reach(function() return r16(MOVE) == 10 end, 200) then back(); return false end
  tap("circle", 40)
  if not reach(function() return r16(MOVE) == 11 end, 300) then back(); return false end
  idle(20)
  for _ = 1, 3 do if r16(MOVE) == 11 then tap("down", 12) end end -- the last row is "wait"; the menu may wrap around
  local rows = 1 + (math.floor(r16(0x800979F0) / 2) % 2) + (math.floor(r16(0x800979F0) / 4) % 2)
  w16(AFTER_ROW, rows - 1); idle(4)
  tap("circle", 30)
  return reach(function() return r8(U(i) + 4) ~= 0 or script_on() end, 900)
end

-- ---------------------------------------------------------------- what the stage still waits for (docs/re/debug.md)
local function var(v)
  local n = 0
  for k = 0, v % 16 do
    local bit = math.floor(v / 16) + k
    n = n * 2 + math.floor(r16(0x800BCE70 + math.floor(bit / 16) * 2) / 2 ^ (bit % 16)) % 2
  end
  return n
end
local function here(e) -- alive and on the map: reinforcements wait at 0,0
  return live(e) and s16(U(e)) > 0 and r8(cell(s16(U(e)), s16(U(e) + 2))) == e + 1
end
local LIST = { [13] = true, [14] = true, [15] = true, [16] = true, [17] = "var", [18] = true, [29] = "var", [33] = "var" }
local AREA = { [4] = true, [5] = true, [6] = "cells", [8] = "char", [9] = "char", [31] = true }
local tries = {}
local function goals() -- first areas, then the units that events ask for, then everyone else
  local out, a, late = {}, r32(STAGES + 4 * r8(STAGE_NO)), {}
  local function add(to, g)
    g.key = g.key .. "/" .. r8(STAGE_NO)
    if g.key ~= SKIP and (tries[g.key] or 0) < g.max then to[#to + 1] = g end
  end
  while r16(a) ~= 0xFFFF do
    local c, p = r16(a), r32(a + 4)
    if c == 32 then -- treasure chests {state, x, y, gold, item}; each has a variable that says it is open
      local k = 0
      while s16(p) ~= -1 do
        local x, y = s16(p + 2), s16(p + 4)
        if var(r16(0x80094018 + 2 * k)) == 0 then add(out, { x = x, y = y, x2 = x, y2 = y, key = "chest" .. k, max = 1 }) end
        p, k = p + 10, k + 1
      end
    elseif AREA[c] then
      local char
      if AREA[c] == "char" then char = s16(p); p = p + 4 end
      while s16(p) ~= -1 do
        local x, y = s16(p), s16(p + 2)
        p = p + 4
        local x2, y2 = x, y
        if AREA[c] ~= "cells" and s16(p) ~= -1 then x2, y2 = s16(p), s16(p + 2); p = p + 4 end
        if AREA[c] ~= "cells" and s16(p) == -1 and x2 == x then p = p + 4 end
        add(out, { x = x, y = y, x2 = x2, y2 = y2, char = c == 8 and char, no = c == 9 and char, key = "area" .. a, max = 6 })
        if AREA[c] ~= "cells" then break end
      end
    elseif LIST[c] then
      while s16(p) ~= -1 do
        local e = LIST[c] == "var" and var(r16(p)) or s16(p)
        if e >= 16 and e < 48 and here(e) then add((c == 18 or c == 16) and late or out, { e = e, key = "unit" .. e, max = 12 }) end
        p = p + 2
      end
    end
    a = a + 8
  end
  for e = 16, 47 do if here(e) and r8(U(e) + 0x1B) > 2 then add(late, { e = e, key = "unit" .. e, max = 12 }) end end
  for _, g in ipairs(late) do out[#out + 1] = g end
  return out
end

local cannot, idle_turns = {}, 0
local function act() -- one unit does one thing; false when nobody can do any more this turn
  local duel = var(0xEC0) == 1 -- the game (800321AC) lets only Arc attack; his turn goes to the fight, not to a walk
  for _, g in ipairs(goals()) do
    for i = 0, 15 do
      local char = r8(U(i) + 0xC)
      if live(i) and r8(U(i) + 4) == 0 and not cannot[i .. (g.e and "a" or "w")] and not cannot[g.key]
          and not (g.char and g.char ~= char) and not (g.no and g.no == char) and not (duel and not (g.e and char == 1)) then
        tries[g.key] = (tries[g.key] or 0) + 1
        local ok
        if g.e then
          ok = attack(i, g.e)
        else
          for y = g.y, g.y2 do for x = g.x, g.x2 do
            if ok == nil and (r8(cell(x, y)) == 0 or r8(cell(x, y)) == i + 1) then ok = walk(i, x, y) end
          end end
        end
        if ok == nil then
          cannot[g.key], tries[g.key] = true, tries[g.key] - 1
        else
          L.log(string.format("ACT f%d stage %d unit %d %s: %s", frame, r8(STAGE_NO), i, g.key, tostring(ok)))
          if not ok then cannot[i .. (g.e and "a" or "w")] = true end
          if not g.e then cannot[g.key] = true end -- a place that nothing happens at yet: once a turn
          idle_turns = 0
        end
        return true
      end
    end
  end
  return false
end
local function end_turn()
  back()
  for r = 1, 6 do
    local x, y = math.floor(s16(CX) / 16), math.floor(s16(CY) / 16)
    if r8(cell(x, y)) == 0 then break end
    tap(({ "left", "up", "right", "down", "down", "right" })[r], 12)
  end
  if not reach(function() return r8(SYS) == 1 end, 300, "cross", 40) then return end
  w16(SYS_ROW, 0); idle(6); tap("circle", 60)
  L.log(string.format("TURN f%d stage %d turn %d ended", frame, r8(STAGE_NO), r16(TURN)))
  idle_turns = idle_turns + 1
  if idle_turns > 15 then L.log("STUCK f" .. frame .. " stage " .. r8(STAGE_NO) .. ": nothing left to do"); L.stop() end
end

local ASKS = { [0x0B] = true, [0x3C] = true, [0x46] = true, [0x50] = true } -- unit menu, weapons, items, trade
local last_stage = -1
local co = coroutine.create(function()
  if not RESUME then
    while frame < 1200 do coroutine.yield() end
    reach(function() return r8(0x80097A69) ~= 0 or r32(0x800BC354) ~= 0 end, 900, "start", 100)
    tap("start", 200); tap("up", 60); tap("circle", 60)
  end
  while true do
    if free() then
      idle(20)
      if free() then
        if r8(STAGE_NO) ~= last_stage then
          last_stage, cannot, fights = r8(STAGE_NO), {}, 0
          idle(30)
          L.log(string.format("STAGE f%d %d", frame, last_stage))
          L.save_state(OUT .. string.format("st%02d.sstate", last_stage))
          L.shot(string.format("st%02d.png", last_stage))
          if UNTIL and last_stage >= UNTIL then L.stop(); return end
        end
        if FASTMODE and r8(0x800DD8F8) == 0 then w8(0x800DD8F8, 1); L.log("FASTMODE on f" .. frame) end
        if r8(MENU) ~= 0 then back() end
        if not act() then end_turn(); cannot = {} end
      end
    elseif r8(STATE) == 4 and not script_on() and ASKS[r8(MENU)] then
      tap("cross", 24) -- after an event the unit's menu opens again: circle would go shopping there
    else
      tap("circle", GAP or 24)
    end
  end
end)

local at, was, quiet, ending = nil, nil, 0, nil
L.on_frame(function(n)
  frame = n
  if ending and n == ending then L.log("THE END f" .. n); L.stop() end
  local now = r32(SCRIPT) + r16(SCRIPT + 4) + r8(STAGE_NO) * 7 + r16(TURN) * 11 + r8(STATE) * 13 + r8(MENU)
  for i = 0, 47 do now = now + (r8(U(i) + 4) + r16(U(i)) + r16(U(i) + 2) + r16(U(i) + 0x12)) * (i + 1) end
  if now ~= was then was, quiet = now, n elseif n == quiet + (script_on() and 25000 or 4000) then -- a script can be playing a movie
    L.log(string.format("STUCK f%d stage %d state %d/%d script %s pc %x menu %d sys %d", n, r8(STAGE_NO), r8(STATE), r8(SUB),
      tostring(script_on()), r16(SCRIPT + 4), r8(MENU), r8(SYS)))
    L.stop()
  end
  if (RESUME or n > 1300) and r32(0x800DD98C) ~= 0 then
    for i = 0, 15 do if r8(U(i) + 5) ~= 0 and r8(STATE) >= 4 then w16(U(i) + 0x12, r16(U(i) + 0x10)) end end
    if r8(STATE) > 4 then w8(ANIM, 0) end
  end
  if script_on() then
    if r32(SCRIPT) ~= at then
      at = r32(SCRIPT)
      for e = 0, 198 do
        if r32(EVENTS + 4 * e) == at then
          L.log(string.format("EVENT f%d %d", n, e))
          if e == 188 then L.log("GAMEOVER"); L.stop() end
          if e == 186 then ending = n + 3000 end -- ending movie, then the staff roll, which stays (scene staff_last shows it)
          break
        end
      end
    end
  else
    at = nil
  end
  if coroutine.status(co) ~= "dead" then
    local ok, err = coroutine.resume(co)
    if not ok then L.log("BOT_FAIL f" .. n .. ": " .. tostring(err)); L.stop() end
  end
end)
