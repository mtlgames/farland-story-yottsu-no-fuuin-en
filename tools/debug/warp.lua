-- Debug warp: from a cold boot to any stage, event, menu, shop, battle or ending, by name (docs/re/debug.md).
--   emu.py CUE --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='st05'" --frames 4000 --sheet
--   options, each --var NAME=1: GOD (the party's HP stays full), FAST (text appears at once), HOLD (after the scene is
--   reached, keep pressing circle: plays the rest of an event or a menu). STAGE=n: map and party for menus, battles
--   and the viewer (0-24, default 5). TEXTSHOT=n: a shot n frames after each text began, unless the next one came first.
-- Scenes: the names in tools/debug/scenes.tsv; plus the string viewer, which shows any text in the game's own window:
--   SCENE='view'  VIEW='80020288,80021044,=hex bytes'  addresses of EXE strings, or raw Shift-JIS after "="
--   SCENE='eve'   EVE='1,2,40'                         EVE files (event numbers: 0 = ST01A) in the dialogue boxes
-- Proof: PROOF (800E7FF0) is 1 while the scene's own check holds on the game's state. scenes.tsv tests that byte.
-- OUT/text.tsv: every string the game starts to print: frame, address, bytes in hex, its box (x,y,w,h), and where its
-- lines start, its font and line height, and its length in memory (the engine's tokens are 3 bytes; shown here in full).
local PROOF = 0x800E7FF0
local HOOK, IDX, FROM, TO, RING = 0x800E7000, 0x800E7100, 0x800E7108, 0x800E710C, 0x800E7200 -- free RAM (files.md)
local SCRATCH = 0x800E7A00 -- viewer text, synthetic scripts (up to 5F0 bytes)
local STAGE_NO, SCRIPT_ON, SCRIPT, STATE, SUB = 0x800DA3C8, 0x80094AA4, 0x800DA410, 0x80097A69, 0x80097A6A
local UNITS, OCCUPIED, EVENTS, STAGES, SHOPS = 0x800DD98C, 0x800BE0E4, 0x80093C58, 0x8009594C, 0x80096980
local MENU, MENU_ROW, SYS, SYS_ROW = 0x800979AC, 0x800979B0, 0x800979D0, 0x800979D2
local BAG, GOLD, ANIM, WIN = 0x80094944, 0x800E01F4, 0x800D9A18, 0x800BC454

local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function w8(a, v) mem[a % 0x200000] = v end
local function r16(a) return r8(a) + r8(a + 1) * 256 end
local function s16(a) local v = r16(a); return v < 32768 and v or v - 65536 end
local function r32(a) return r16(a) + r16(a + 2) * 65536 end
local function w16(a, v) v = v % 65536; w8(a, v % 256); w8(a + 1, math.floor(v / 256)) end
local function w32(a, v) w16(a, v % 65536); w16(a + 2, math.floor(v / 65536)) end
local function cstr(a, max)
  local t = {}
  for i = 0, (max or 400) - 1 do
    local b = r8(a + i)
    if b == 0 then break end
    t[#t + 1] = string.char(b)
  end
  return table.concat(t)
end
local function hex(s) return (s:gsub(".", function(c) return string.format("%02x", c:byte()) end)) end
local function unhex(s) return (s:gsub("%x%x", function(h) return string.char(tonumber(h, 16)) end)) end
local function poke(a, s) for i = 1, #s do w8(a + i - 1, s:byte(i)) end; w8(a + #s, 0) end

-- ---------------------------------------------------------------- text log and string swap: hooks on 800297C0, 80056AAC
local shown, texts, last_text, log_at = {}, {}, 0, nil -- shown[address] = last frame it was started
local textf = Support.File.open(OUT .. "text.tsv", "TRUNCATE")
local function install()
  w32(0x80042A20, 0x1000001E) -- stage load: always place the developers' party of UNI_STAR.UNT, not the saved one
  local first, second = r32(0x800297C0), r32(0x800297C4)
  local code = { 0x3C18800E, 0x8F027108, 0x8F19710C, 0, 0x10400004, 0, 0x14A20002, 0, 0x03202821, 0x8F197100, 0,
                 0x332200FF, 0x000210C0, 0x00581021, 0xAC457200, 0xAC447204, 0x27390001, 0xAF197100, first, second,
                 0x0800A5F2, 0 }
  for i = IDX, PROOF + 15, 4 do w32(i, 0) end
  for i, w in ipairs(code) do w32(HOOK + 4 * (i - 1), w) end
  local b1, b2 = r32(0x80056AAC), r32(0x80056AB0) -- the battle window starts its strings here (a0)
  for i, w in ipairs({ 0x3C18800E, 0x8F197100, 0, 0x332200FF, 0x000210C0, 0x00581021, 0xAC447200, 0xAC407204,
                       0x27390001, 0xAF197100, b1, b2, 0x08015AAD, 0 }) do w32(HOOK + 0x80 + 4 * (i - 1), w) end
  w32(0x80056AB0, 0)
  w32(0x80056AAC, 0x08039C20)
  w32(0x800297C4, 0)
  w32(0x800297C0, 0x08039C00)
  if FAST then w32(0x800297D4, 0xA100002F) end -- sb a2 -> sb zero: speed 0
  log_at = 0
end
local function read_log(n)
  local idx = r32(IDX)
  while log_at < idx do
    local a, o = r32(RING + 8 * (log_at % 256)), r32(RING + 8 * (log_at % 256) + 4)
    log_at = log_at + 1
    local s = cstr(a, 800):gsub("[\29\30]([\128-\255])([\128-\255])", function(h, l) -- the English engine's tokens
      return cstr(0x800E0000 + 4 * (h:byte() % 128 * 128 + l:byte() % 128))
    end):gsub("\27", ""):gsub("\28", " ")
    shown[a], last_text = n, n
    if o == 0 then o = 0x800DDED0 end -- the battle window's text object
    texts[#texts + 1] = { a = a, s = s, n = n, x = s16(o + 0x12), y = s16(o + 0x14) }
    textf:write(string.format("%d\t%08x\t%s\t%d,%d,%d,%d\t%d,%d,%d\t%d\n", n, a, hex(s), s16(o + 0x12), s16(o + 0x14),
      s16(o + 0x16), s16(o + 0x18), s16(o + 0x1E), r8(o + 0x29), r8(o + 0x2A), #cstr(a, 800)))
  end
end
local function text_since(n0) -- a string was started after frame n0
  return last_text > n0
end
local function saw(want, n0) -- a string holding one of "<Shift-JIS hex>|<English, lower case>" was started after frame n0
  local jp, en = want:match("(.*)|(.*)")
  for i = #texts, 1, -1 do
    if texts[i].n <= n0 then return false end
    if texts[i].s:find(unhex(jp), 1, true) or texts[i].s:lower():find(en, 1, true) then return true end
  end
  return false
end
local function window(x, y, n0) -- a string was started after frame n0 in the window at x, y (the same on every build)
  for i = #texts, 1, -1 do
    if texts[i].n <= (n0 or 0) then return false end
    if texts[i].x == x and texts[i].y == y then return true end
  end
  return false
end

-- ---------------------------------------------------------------- the script runs as a coroutine, one step per frame
local frame, check = 0, nil
local function idle(n) for _ = 1, n do coroutine.yield() end end
local function wait(what, cond, max)
  local stop = frame + (max or 3000)
  while not cond() do
    if frame > stop then L.log("TIMEOUT waiting for " .. what .. " at frame " .. frame); error("TIMEOUT", 0) end
    coroutine.yield()
  end
end
local function tap(key, gap)
  L.press(key, 5); L.press("-", gap or 25)
  while not L.route_done() do coroutine.yield() end
  coroutine.yield()
end
local function tap_until(what, key, cond, max, gap) -- press key until cond holds
  local stop = frame + (max or 3000)
  while not cond() do
    if frame > stop then L.log("TIMEOUT tapping for " .. what .. " at frame " .. frame); error("TIMEOUT", 0) end
    tap(key, gap)
  end
end

local function U(i) return UNITS + 28 * i end
local function live(i) return r8(U(i) + 5) ~= 0 and s16(U(i) + 0x12) > 0 end
local function script_on() return r8(SCRIPT_ON) ~= 0 end
local function lit() return r8(0x8007EF08) == 0 end -- no fade is on: 80 is black, 0 the full picture
local function player_turn() return r8(STATE) == 4 and r8(SUB) == 0 and not script_on() end

local function title_menu()
  while frame < 1200 do coroutine.yield() end
  -- not by the clock: how long the program takes to load differs between discs
  tap_until("the title menu", "start", function() return window(88, 156) end, 1500, 100)
  idle(60)
end
local function new_game() title_menu(); tap("up", 60); tap("circle", 5) end

local function stage_event0(s) return r16(r32(STAGES + 4 * s) + 2) end
local function owner(ev) -- the stage that starts this event's script: its own table, or the shop that calls it
  for s = 0, 24 do
    local a = r32(STAGES + 4 * s)
    while r16(a) ~= 0xFFFF do
      local e = r16(a + 2)
      if e == ev or e < 199 and r32(EVENTS + 4 * e) == r32(EVENTS + 4 * ev) then return s end -- (90-93 are 94)
      a = a + 8
    end
  end
  for s = 0, 24 do
    for i = 0, r32(SHOPS + 8 * s) - 1 do
      if r8(r32(SHOPS + 8 * s + 4) + 8 * i + 2) == ev then return s end
    end
  end
  return 0
end

-- Some events pose members who join during the stage, and whom the developers' party there lacks. An empty slot has
-- number 0, so its sprite gets id FF, the mark of a free one: the sprite list closes on itself and the game hangs.
-- PARTY[stage]: how many members to start with. Stage 14's opening always needs a sixth.
local PARTY = { [14] = 6 }
local function stage_rows(a, s) -- UNI_STAR.UNT in RAM at a: the address of stage s's records (20 bytes; a stage ends at FF)
  for _ = 1, s do
    while r8(a + 4) ~= 0xFF do a = a + 20 end
    a = a + 20
  end
  return a
end
-- Once UNI_STAR.UNT is in RAM, and before the game reads it, add the missing members at the end of stage s. They come
-- from the fullest party with the same order of members: stage 13's, and from stage 14 on stage 20's.
local function add_members(s, size)
  local handle = r16(0x80097A1E)
  local a = handle > 0 and r32(0x800BD8DC + 4 * handle) + 0x10 or 0
  if a < 0x80010000 or r32(a) ~= 0x00030003 or r32(a + 16184) ~= 0xFF then return false end -- not loaded yet
  local to, have, roster, new = stage_rows(a, s), 0, stage_rows(a, s < 14 and 13 or 20), {}
  while r8(to + 4) ~= 0xFF do
    if r8(to + 19) == 0 then have = have + 1 end
    to = to + 20
  end
  local count = 20 * (size - have)
  for k = 0, count - 1 do new[k] = r8(roster + 20 * have + k) end
  for p = a + 16199, to + count, -1 do w8(p, r8(p - count)) end -- the last stages (25-30, unused) lose a few records
  for k = 0, count - 1 do w8(to + k, new[k]) end
  for i = 0, size - have - 1 do -- in the map's corner until the event places them; stage 14's walks from here
    w16(to + 20 * i, s == 14 and 0x19 or i); w16(to + 20 * i + 2, s == 14 and 0x1E or 0)
  end
  return true
end
-- start stage s; t: run the script at this address in place of the opening event
local function stage(s, t)
  new_game()
  if t then w32(EVENTS + 4 * stage_event0(s), t) end
  local stop, added = frame + 900, not PARTY[s]
  while r32(0x800B3ADC) == 0 do -- the stage number is read while loading; the title screen keeps clearing it
    w8(STAGE_NO, s)
    if not added then added = add_members(s, PARTY[s]) end
    if frame > stop then L.log("TIMEOUT loading stage"); error("TIMEOUT", 0) end
    coroutine.yield()
  end
end
local function skip_event() -- Start skips most events; a few hold on to a window that only circle closes
  local stop = frame + 4000
  while script_on() do
    if frame > stop then L.log(string.format("TIMEOUT skipping event %08x at op %x", r32(SCRIPT), r16(SCRIPT + 4))); error("TIMEOUT", 0) end
    if SKIP ~= "circle" then tap("start", SKIPGAP) end
    if script_on() then tap("circle", 10) end
  end
end
-- the opening event skipped and the stage card closed (circle): the player's first turn
local function play(s, before)
  stage(s)
  skip_event()
  if before then before() end
  tap_until("the player's turn", "circle", function() return r8(STATE) >= 3 end, 6000)
  wait("the player's turn", player_turn)
  idle(40)
end

local function place(i, x, y) -- move unit i on the map: record, occupancy, sprite
  local u = U(i)
  local old = OCCUPIED + s16(u + 2) * 32 + s16(u)
  if r8(old) == i + 1 then w8(old, 0) end
  w16(u, x); w16(u + 2, y)
  w8(OCCUPIED + y * 32 + x, i + 1)
  local p = r32(0x800BF88C)
  for _ = 1, 48 do
    if p == 0 then break end
    if r8(p + 8) == i then w16(p + 4, x * 16); w16(p + 6, y * 16) end
    p = r32(p)
  end
end
local function bag(count) for i = 0, 19 do w16(BAG + 2 + 4 * i, count) end end -- 20 fixed items, a count for each

local function unit_menu() -- the action menu of the unit under the cursor (Arc on turn 1)
  tap_until("the action menu", "circle", function() return r8(MENU) == 0x0B end, 900, 40)
  idle(20)
end
local function pick(row, state) -- choose a row of the action menu whether or not it is offered
  w16(MENU_ROW, row)
  idle(6)
  w16(MENU, state)
  idle(60)
end
local function system_menu() -- cross on an empty cell; the cursor is on Arc, so hide him from the map for that press
  local cell = OCCUPIED + s16(U(0) + 2) * 32 + s16(U(0))
  w8(cell, 0)
  tap_until("the system menu", "cross", function() return r8(SYS) == 1 end, 900, 40)
  w8(cell, 1)
  idle(20)
end
local function sys(row)
  w16(SYS_ROW, row)
  idle(6); tap("circle", 80)
end
-- a script that starts with "04 v op n: if script variable v ..." runs only when the story is there: give v such a value.
-- v = first bit * 16 + number of bits - 1, in the bit array at 800BCE70, highest bit first (80032038)
local function satisfy(t)
  if r16(t) ~= 0x04 then return end
  local v, op, n = r16(t + 2), r16(t + 4), r16(t + 6)
  if op == 0x14 then n = 0 elseif op ~= 0x15 and op ~= 0x11 then return end -- 14: less than; 15: equal; 11: at least
  local first, count = math.floor(v / 16), v % 16 + 1
  for k = 0, count - 1 do
    local bit = first + k
    local a, m = 0x800BCE70 + math.floor(bit / 16) * 2, 2 ^ (bit % 16)
    local old = r16(a)
    if math.floor(old / m) % 2 == 1 then old = old - m end
    if math.floor(n / 2 ^ (count - 1 - k)) % 2 == 1 then old = old + m end
    w16(a, math.floor(old))
  end
end
-- on the player's turn: "end turn" runs event 190 (the turn dispatcher), so point that at the script first
local function run_script(t)
  satisfy(t)
  w16(0x800D8934, 1) -- the unit that set the event off (op 2F reads it): Arc; without one the game crashes
  w32(EVENTS + 4 * 190, t)
  system_menu(); sys(0)
  wait("the event", function() return r32(SCRIPT) == t end, 600) -- (a short script can be over by the next frame)
end

-- ---------------------------------------------------------------- battles
local function template(class) -- the first UNI_STAR record of a battle class (20 bytes)
  local a = r32(0x800BD8DC + 4 * r16(0x80097A1E)) + 0x10
  local stop = a + 16200
  while a < stop do
    if r8(a + 4) ~= 0xFF and r8(a + 5) == class then return a end
    a = a + 20
  end
end
-- unit i becomes class c (its own name, weapon and stats); HP kept high so that nobody dies unless asked
local function become(i, c, weapon, hp)
  local u, t = U(i), template(c)
  if t then for k = 0, 14 do w8(u + 0xC + k, r8(t + 4 + k)) end end
  w8(u + 0xD, c)
  if weapon then w8(u + 0xF, weapon) end
  w8(u + 8, r8(u + 0xF)); w8(u + 7, 1)
  w16(u + 0x10, 99); w16(u + 0x12, hp or 99)
end
-- o.att, o.def: classes; o.weapon, o.dweapon: items; o.far: two cells apart when the weapon reaches that far;
-- o.charge: both charged (special attacks); o.hp: the target's HP; o.exp, o.stats, o.dstats, o.agi; o.ally: the
-- target is a party member (healing); o.noanim: battle animation off, messages on the map
local function duel(o)
  local e, u = o.ally and 2, U(1)
  for i = 16, 47 do if live(i) then e = e or i end end
  -- Arc has to exist or the game is over, so the second party member fights, from the cell the cursor is on
  local ax, ay = s16(U(0)), s16(U(0) + 2)
  place(0, s16(u), s16(u + 2)); place(1, ax, ay)
  become(1, o.att or 0, o.weapon)
  w8(u + 0x1B, 0)
  if o.crit then w32(0x800529A4, 0x03E00008); w32(0x800529A8, 0x24020001) end -- the critical roll always succeeds
  if o.ally then
    w16(U(e) + 0x12, o.hp or 10)
    w8(U(e) + 4, o.acted or 0)
    if o.hp == 0 then w8(U(e) + 6, 1) end -- out cold: at 0 HP this flag is what lets a healer aim at the unit
  else
    become(e, o.def or 26, o.dweapon, o.hp)
    if r8(U(e) + 0x1B) <= 2 then w8(U(e) + 0x1B, 3) end
  end
  if o.charge then w8(u + 6, 1); w8(U(e) + 6, 1) end
  if o.exp then w16(u + 0x14, o.exp) end
  for k = 0x16, 0x1A do
    if o.stats then w8(u + k, o.stats) end
    if o.dstats then w8(U(e) + k, o.dstats) end
  end
  if o.agi then w8(U(e) + 0x1A, o.agi) end
  local reach = r8(0x800990FE + 0x14 * r8(u + 0xF)) % 4 -- 1: next to it, 2: two cells away, 3: both
  local x, y, d = ax, ay, (o.far and reach >= 2 or reach == 2) and 2 or 1
  local side = x + d < 31 and d or -d
  local was = r8(OCCUPIED + y * 32 + x + side) -- someone stands there: swap places
  if was ~= 0 and was ~= e + 1 then
    local ex, ey = s16(U(e)), s16(U(e) + 2)
    place(e, x + side, y); w8(OCCUPIED + ey * 32 + ex, 0); w16(U(was - 1), ex); w16(U(was - 1) + 2, ey)
    w8(OCCUPIED + ey * 32 + ex, was)
  else
    place(e, x + side, y)
  end
  if o.noanim then w8(ANIM, 0) end
  unit_menu()
  local targets = r8(0x80097988)
  if targets == 0 or targets > 16 then error("nobody in range", 0) end
  pick(2, 0x28)
  for k = 0, targets - 1 do -- several targets in range: aim at ours
    if r32(0x800C10B0 + 4 * k) == U(e) then w16(0x800979F6, k) end
  end
  idle(4)
  local n0 = frame
  tap("circle", 10)
  wait("the battle", function() return text_since(n0 + 10) and r8(0x800979F4) >= 10 end, 1500)
  return n0, e
end

-- ---------------------------------------------------------------- scenes
local S = {}
local home = STAGE or 5

S.title = function() title_menu(); check = function() return shown[0x800BC354] ~= nil or last_text > 0 end end
S.title_load = function()
  title_menu(); tap("circle", 300)
  check = function() return window(32, 64) end -- "checking the memory card"
end
S.movie_op = function() -- the opening movie: leave the logo alone
  while frame < 2000 do coroutine.yield() end
  check = function() return r8(STAGE_NO) == 0 and last_text == 0 and r32(0x800B3ADC) == 0 end
end
for s = 0, 24 do
  S[string.format("st%02d", s)] = function()
    play(s)
    check = function() return player_turn() and r8(STAGE_NO) == s and live(0) and live(16) end
  end
end
S.card = function()
  stage(home)
  skip_event()
  wait("the stage card", function() return shown[0x800BF894] end)
  idle(60)
  check = function() return r8(0x800979FC) == 1 end
end
-- events that show no text: movies, voice-only shop greetings, staging (tests/test_debug.py compares this with the disc)
local SILENT = "35-35 62-62 132-170 172-198"
local function silent(ev)
  for a, b in SILENT:gmatch("(%d+)-(%d+)") do if ev >= tonumber(a) and ev <= tonumber(b) then return true end end
  return false
end
local function line_since(n0) -- a line of an EVE file (their two windows stand at x 70), not a banner or a menu
  for i = #texts, 1, -1 do
    if texts[i].n <= n0 then return false end
    if texts[i].x == 70 then return true end
  end
  return false
end
local JOINED = { [24] = 8, [34] = 10, [37] = 11, [41] = 12, [59] = 15, [61] = 15 } -- event: members it poses
for ev = 0, 198 do
  S[string.format("ev%03d", ev)] = function()
    local s, t = owner(ev), r32(EVENTS + 4 * ev)
    PARTY[s] = JOINED[ev] or PARTY[s]
    if t == r32(EVENTS + 4 * stage_event0(s)) or ev >= 177 and ev <= 189 then -- openings, movies, endings: they fade in
      if ev == 0 then w16(t + 8, 0x07); w16(t + 10, 0x09) end -- past its movie (Start would skip the whole event)
      stage(s, t)
    else
      if ev == 84 then t = t - 2; w16(t, 0x37) end -- it follows movie 182, whose op 37 closes the map; event 83's end mark
      play(s); run_script(t)
    end
    local n0 = frame
    check = function() -- this script has shown a line; one without text runs 400 frames or to its end
      if r32(SCRIPT) ~= t or not (lit() or frame > n0 + 900) then return false end
      if silent(ev) then return frame > n0 + 400 or not script_on() end
      return line_since(n0)
    end
  end
end
S.movie_prologue = function() -- event 0 as it is: movie SINE02
  stage(0)
  local n0 = frame
  check = function() return r16(SCRIPT + 4) <= 8 and script_on() and frame > n0 + 400 end
end
for name, pc in pairs({ staff_roll = 0x5B, staff_last = 0x4000 }) do -- event 186 past its movie: first page; last page
  S[name] = function()
    local t = r32(EVENTS + 4 * 186)
    w16(t + 4, 0x07); w16(t + 6, 0x0B) -- "play the movie" -> "jump to 0B"; Start can't skip this movie
    stage(24, t)
    local on = function() return script_on() and r32(SCRIPT) == t end
    wait("the staff roll", function() return on() and r16(SCRIPT + 4) >= 0x5B end)
    local n0, far, at = frame, 0, frame
    if pc > 0x5B then -- run to the page after which nothing new comes for 20 s
      while on() and frame < at + 1200 do
        if r16(SCRIPT + 4) > far then far, at = r16(SCRIPT + 4), frame end
        coroutine.yield()
      end
      L.log(string.format("staff roll: %d frames, stops at op %x", at - n0, far))
    end
    check = function() return on() and frame > n0 + 300 end
  end
end
for s = 0, 24 do
  for i = 0, 4 do
    S[string.format("shop%02d_%d", s, i)] = function()
      local row
      play(s, function()
        if i >= r32(SHOPS + 8 * s) then error("no such shop", 0) end
        row = r32(SHOPS + 8 * s + 4) + 8 * i
        place(0, r8(row), r8(row + 1))
      end)
      w16(GOLD, 65000)
      unit_menu()
      pick(1, 0x1E)
      check = function() return r8(MENU) == 0x1E and r16(0x80096A58) ~= 0 and shown[0x800202CC] == nil end
    end
  end
end

-- menus on the map
local function menu(name, fn) S[name] = function() play(home); fn() end end
menu("menu_unit", function() unit_menu(); check = function() return r8(MENU) == 0x0B end end)
menu("status", function() tap("cross", 60); check = function() return r8(STATE) == 4 and r8(SUB) == 3 end end)
menu("menu_move", function() unit_menu(); pick(0, 0x14); check = function() return r8(MENU) == 0x15 end end)
menu("menu_item", function()
  bag(99); unit_menu(); pick(5, 0x46)
  check = function() return r8(MENU) == 0x46 and r8(0x80094AA0) == 11 end
end)
menu("menu_item_empty", function()
  bag(0); unit_menu(); pick(5, 0x46)
  check = function() return r8(MENU) == 0x46 and r8(0x80094AA0) == 10 end
end)
menu("menu_weapon", function()
  for k, id in ipairs({ 1, 93, 32, 54 }) do w8(U(0) + 7 + k, id) end
  unit_menu(); pick(4, 0x3C)
  check = function() return r8(MENU) == 0x3C and r8(0x800980EA) == 11 end
end)
menu("menu_trade", function()
  place(1, s16(U(0)) + 1, s16(U(0) + 2)); unit_menu(); pick(6, 0x50); tap("circle", 60)
  check = function() return r8(MENU) == 0x50 and r8(0x800980E8) >= 11 end
end)
menu("menu_gather", function() unit_menu(); pick(9, 0x6E); check = function() return r8(MENU) == 0x6F end end)
menu("menu_warp", function() unit_menu(); pick(8, 0x64); check = function() return r8(MENU) == 0x65 end end)
menu("menu_system", function() system_menu(); check = function() return r8(SYS) == 1 end end)
menu("unit_list", function() system_menu(); sys(1, 0x14); check = function() return r8(0x80097FD4) == 10 end end)
menu("sys_save", function() system_menu(); sys(2, 0x1E); idle(300); check = function() return window(32, 64) and r8(SYS) == 0x1F end end)
menu("sys_load", function() system_menu(); sys(3, 0x28); idle(300); check = function() return window(32, 64) and r8(SYS) == 0x29 end end)
menu("settings", function() system_menu(); sys(4, 0x32); check = function() return r8(SYS) == 0x32 and r8(0x80098138) == 1 end end)
menu("full_map", function() system_menu(); sys(5, 0x3C); check = function() return r8(SYS) == 0x3C end end)
menu("status_enemy", function() -- the cursor's cell says it holds the first enemy
  w8(OCCUPIED + s16(U(0) + 2) * 32 + s16(U(0)), 17); tap("cross", 60)
  check = function() return r8(STATE) == 4 and r8(SUB) == 3 end
end)
-- one level deeper: open the menu, then press the listed keys; the last press has to start a new text
local function deeper(name, base, keys)
  S[name] = function()
    S[base]()
    local n0
    check = nil
    for key in keys:gmatch("%S+") do n0 = frame; tap(key, 60) end
    check = function() return text_since(n0) end
  end
end
deeper("item_pick", "menu_item", "circle") -- use / look / sell
deeper("item_look", "menu_item", "circle circle") -- at full HP "use" is greyed out, so circle looks
menu("item_use", function() -- Arc is hurt, so "use" can be chosen
  bag(99); w16(U(0) + 0x12, 5); unit_menu(); pick(5, 0x46)
  tap("circle", 60); tap("up", 20); local n0 = frame; tap("circle", 60)
  check = function() return text_since(n0) end
end)
deeper("item_sell", "menu_item", "circle down circle")
deeper("weapon_pick", "menu_weapon", "down circle")
deeper("weapon_pick2", "menu_weapon", "circle circle")
deeper("trade_pick", "menu_trade", "circle circle")
deeper("shop_buy", "shop05_0", "circle")
deeper("shop_buy2", "shop05_0", "circle circle")
deeper("shop_buy3", "shop05_0", "down circle circle circle")
deeper("save_slot", "sys_save", "circle")
menu("save_done", function()
  system_menu(); sys(2); idle(300); tap("circle", 120)
  local n0 = frame
  tap("circle", 5); idle(500)
  check = function() return text_since(n0) end
end)
menu("save_list", function() -- the list with a used file: save, then open "load"
  system_menu(); sys(2); idle(300); tap("circle", 120); tap("circle", 5); idle(500); tap("circle", 60)
  wait("the map", player_turn, 600)
  system_menu(); sys(3, 0x28)
  local n0 = frame; idle(300)
  check = function() return window(16, 24, n0) end
end)
-- refusals
menu("weapon_none", function()
  for k = 1, 4 do w8(U(0) + 7 + k, 0) end
  unit_menu(); pick(4, 0x3C)
  check = function() return window(8, 24) end
end)
local function refused(name, open, setup, keys) -- open a menu, change what it works with, press the keys
  S[name] = function()
    open(setup)
    local n0
    for key in keys:gmatch("%S+") do n0 = frame; tap(key, 60) end
    check = function() return text_since(n0) end
  end
end
local function weapons(ids, trade)
  return function()
    play(home)
    for k = 1, 4 do w8(U(0) + 7 + k, ids[k] or 0) end
    if ids.class then w8(U(0) + 0xD, ids.class); w8(U(0) + 0xE, 20); w8(U(0) + 7, 0) end -- nothing in hand
    if trade then place(1, s16(U(0)) + 1, s16(U(0) + 2)) end
    unit_menu()
    if trade then pick(6, 0x50); tap("circle", 60) else pick(4, 0x3C) end
  end
end
refused("weapon_refused", weapons({ 25 }), nil, "circle circle") -- the holy sword has no price
refused("trade_refused", weapons({ 25 }, true), nil, "circle circle")
refused("class_change", weapons({ 1, 94, class = 2 }), nil, "down circle down circle") -- the cleric's staff: "equip"
refused("item_refused", function() play(home); bag(99); w16(BAG, 37); unit_menu(); pick(5, 0x46) end, nil, "circle down circle")
refused("shop_full", function(f) S.shop05_0(); check = nil; f() end, function() bag(999) end, "circle")
refused("shop_poor", function(f) S.shop05_0(); check = nil; f() end, function() w16(GOLD, 0) end, "circle")
-- memory card messages: 80067EB4 says how the card is (-1 fails, 0 fine, 1 not formatted, 2 none, 3 no room)
local function card(name, status, x, y, after)
  S[name] = function()
    play(home)
    if status then -- lui v0, 800E; lh v0, 7110(v0); jr ra
      w16(IDX + 0x10, status)
      for k, w in ipairs({ 0x3C02800E, 0x84427110, 0, 0x03E00008, 0 }) do w32(0x80067EB0 + 4 * k, w) end
    end
    if after == "format" then -- the format routine does nothing: 1 = busy, the message stays; 0 = started
      w32(0x80067DE0, 0x03E00008); w32(0x80067DE4, name == "card_formatting" and 0x24020001 or 0x24020000)
    end
    if name == "card_full" then w32(0x80067814, 0x03E00008); w32(0x80067818, 0x00001021) end -- no free block
    if name == "card_no_room" then w32(0x80044BEC, 0x24020003) end -- while writing only
    if name == "card_failed" then w32(0x80044BEC, 0x24020001) end -- ten tries, then it gives up
    system_menu(); sys(2)
    if after == "format" then
      wait("the question", function() return window(16, 64) end, 900)
      idle(60); tap("circle", 5) -- "yes" is chosen
      if name == "card_format_failed" then wait("formatting", function() return window(24, 96) end, 300); w16(IDX + 0x10, 0xFFFF) end
    elseif after == "save" then
      idle(300); tap("circle", 120); tap("circle", 5)
    end
    wait("the message", function() return window(x, y) end, 1500)
    check = function() return window(x, y) end
  end
end
card("card_checking", nil, 32, 64)
card("card_missing", 2, 24, 64)
card("card_damaged", -1, 8, 96)
card("card_format", 1, 16, 64)
card("card_formatting", 1, 24, 96, "format")
card("card_format_failed", 1, 72, 64, "format")
card("card_full", nil, 8, 86)
card("card_no_room", nil, 8, 168, "save")
card("card_failed", nil, 24, 176, "save")
menu("enemy_turn", function()
  system_menu(); sys(0)
  wait("the enemy banner", function() return saw("96828c5282cc8d7393ae|demons' move", 0) end, 900)
  check = function() return r8(STATE) >= 5 end
end)
menu("next_turn", function() -- a whole enemy phase, then the party's banner
  local n0 = frame
  for i = 17, 47 do if live(i) then w8(U(i) + 5, 0) end end -- one enemy left, so it ends soon
  system_menu(); sys(0)
  wait("the party's banner", function() return saw("8341815b834e924282cc8d7393ae|arc's move", n0) end, 6000)
  check = function() return r8(0x800BEF6C) == 1 end
end)
menu("game_over", function() -- Arc falls
  w16(U(0) + 0x12, 0)
  wait("Game Over", function() return r32(SCRIPT) == r32(EVENTS + 4 * 188) and script_on() end, 3000)
  check = function() return r32(SCRIPT) == r32(EVENTS + 4 * 188) and r16(SCRIPT + 4) >= 0x14 and lit() end
end)
menu("stage_clear", function() -- how every winning event ends: stop the music, fade out, win (without 1E the loader hangs)
  for i, op in ipairs({ 0x1E, 0x26, 0x38, 0xFFFF }) do w16(SCRATCH + 2 * i - 2, op) end
  run_script(SCRATCH)
  wait("the next stage", function() return r8(STAGE_NO) == home + 1 and script_on() end, 3000)
  local n0 = frame
  check = function() return r8(STAGE_NO) == home + 1 and text_since(n0) end -- the next opening's first line
end)

-- treasure chests: rows {state, x, y, gold, item} of the stage table's condition 32; opened by ending a move there
local function chest(name, want, full)
  S[name] = function()
    local s, c
    for k = 0, 24 do
      local a = r32(STAGES + 4 * k)
      while r16(a) ~= 0xFFFF and not c do
        local p = r32(a + 4)
        while r16(a) == 32 and p > 0x80000000 and r16(p) ~= 0xFFFF and not c do
          if want(r16(p), r16(p + 6), r16(p + 8)) then s, c = k, { r16(p + 2), r16(p + 4) } end
          p = p + 10
        end
        a = a + 8
      end
    end
    if not c then error("no such chest", 0) end
    play(s, function() place(0, c[1], c[2]) end)
    if full then bag(999) end -- the most the bag counts; one more is refused
    unit_menu()
    local n0, f0 = #texts, frame
    w16(0x800979EE, 0xFFFF); w16(MENU, 0x15)
    wait("the chest", function() return window(64, 80, f0) end, 600) -- "found a chest!", then what is in it
    wait("its contents", function() return #texts >= n0 + 2 end, 600)
    if full then wait("the refusal", function() return saw("8e9d82c482c882a2|can't carry", f0) end, 600) end
    check = function() return script_on() end
  end
end
chest("chest_item", function(_, gold, item) return gold == 0 and item > 0 end)
chest("chest_gold", function(_, gold) return gold > 0 end)
chest("chest_empty", function(_, gold, item) return gold == 0 and item == 0 end)
chest("chest_full", function(_, gold, item) return gold == 0 and item >= 22 and item <= 31 end, true)

-- battles: every class as attacker (bat) and on both sides with the special attack (max), then every outcome.
-- o.want: what a message must hold before the scene counts as reached (see saw)
local function battle(name, o)
  S[name] = function()
    play(o.stage or home)
    local n0 = duel(o)
    if o.want then wait("the message", function() return saw(o.want, n0) end, 2500) end
    check = function() return (o.noanim or r8(0x80098148) ~= 0) and text_since(n0) end
  end
end
for c = 0, 57 do
  battle(string.format("bat%02d", c), { att = c })
  battle(string.format("bat%02d_max", c), { att = c, def = c, charge = true, far = true })
end
for name, o in pairs({
  hit = { want = "8d558c82|attacks" }, crit = { crit = true, want = "b8d8c3a8b6d9|critical" },
  miss = { agi = 250, want = "82a982ed82b582bd|dodged" },
  kill = { hp = 1, stats = 99, dstats = 1, want = "97cd907382ab82bd|has fallen" },
  levelup = { hp = 1, stats = 90, dstats = 1, exp = 99, want = "838c8378838b82aa|level" },
  heal = { att = 2, ally = true, want = "89f1959c|recovered" },
  spell = { att = 2, ally = true, want = "8149|spell!\n" }, -- the spell's name on the second line
  revive = { att = 2, ally = true, hp = 0, want = "8b4382aa82c282a282bd|came to" },
  fullheal = { att = 2, ally = true, hp = 95, want = "915389f5|fully healed" },
  action = { att = 0x13, ally = true, hp = 99, acted = 1, want = "8d7393ae97cd|can act again" },
}) do
  local map = {}
  for k, v in pairs(o) do map[k] = v end
  map.noanim, map.want = true, nil -- other wording on the map
  battle("fight_" .. name, o); battle("fight_" .. name .. "_map", map)
end

-- ---------------------------------------------------------------- string viewer
S.view = function() -- the settings window, enlarged; each circle press redraws it with the next string
  local list = {}
  for w in (VIEW or "80020288"):gmatch("[^,]+") do list[#list + 1] = w end
  while frame < 1000 do coroutine.yield() end
  -- the window's rectangle: x 8, y 48, width 242, height 112 (lui/ori/sw twice, then the old v0 = 2)
  for k, w in ipairs({ 0x3C030030, 0x34630008, 0xAFA30018, 0x3C020070, 0x344200F2, 0xAFA2001C, 0x34020002, 0 }) do
    w32(0x8004C4E0 + 4 * k, w)
  end
  play(home)
  system_menu()
  local first = r32(IDX)
  sys(4, 0x32)
  local box = texts[#texts].a -- the window's own text buffer
  L.log(string.format("VIEW box text %08x (started %d)", box, r32(IDX) - first))
  for i, w in ipairs(list) do
    local a = tonumber(w, 16)
    if w:sub(1, 1) == "=" then a = SCRATCH; poke(a, unhex(w:sub(2))) end
    w32(TO, a); w32(FROM, box)
    local at = r32(IDX)
    tap("circle", 6)
    wait("string " .. w, function() return r32(IDX) > at end, 120)
    idle(FAST and 12 or 40)
    L.shot(string.format("view%04d.png", i))
    L.log(string.format("VIEW %d %s frame %d %s", i, w, frame, shown[a] and "shown" or "MISSED"))
    if i == #list then check = function() return shown[a] ~= nil end end
  end
end
S.eve = function() -- a synthetic event: open each file and play all its lines
  local a, total = SCRATCH, 0
  local function put(v) w16(a, v); a = a + 2 end
  while frame < 1000 do coroutine.yield() end
  put(0x0C)
  for w in (EVE or "1"):gmatch("[^,]+") do
    local id, lines = w:match("(%d+):?(%d*)")
    put(0x24); put(tonumber(id)); put(0x25) -- open the file; the first 25 only gets it ready
    for _ = 1, tonumber(lines) or 1 do -- 06 2: stop skipping (circle skips up to here); 25: next line; 2B: until it is read
      put(0x06); put(2); put(0x25); put(0x2B)
      total = total + 1
    end
    put(0x26)
  end
  put(0x0D); put(0xFFFF)
  play(home)
  local done, n0 = #texts, frame
  run_script(SCRATCH)
  local shots, seen = 0, #texts
  while r32(SCRIPT) == SCRATCH and script_on() and #texts < done + total do
    if #texts > seen then seen, shots = #texts, shots + 1; idle(FAST and 20 or 90); L.shot(string.format("eve%04d.png", shots)) end
    if last_text > n0 then tap("circle", 15) else coroutine.yield() end
  end
  L.log(string.format("EVE %d of %d lines shown", #texts - done, total))
  check = function() return r32(SCRIPT) == SCRATCH and #texts >= done + total end
end

-- ---------------------------------------------------------------- driver
local co
if SCENE and SCENE ~= "" then
  if not S[SCENE] then error("warp.lua: no scene " .. tostring(SCENE)) end
  co = coroutine.create(function()
    while not log_at do coroutine.yield() end -- the tables below are only there once the program is loaded
    S[SCENE]()
    L.log("WARP " .. SCENE .. " frame " .. frame)
    if RUNOUT then -- tools/runs.py --out-to-end: no button pressed until the event's script is over
      local t, n0, lines = r32(SCRIPT), frame, #texts
      while script_on() and r32(SCRIPT) == t do coroutine.yield() end
      L.log(string.format("PLAYED %s %d frames, %d lines", SCENE, frame - n0, #texts - lines))
      L.stop()
    end
    if HOLD then while true do tap("circle", 20) end end
  end)
end
local last, held, ended, loaded = nil, 0, nil, 0
L.on_frame(function(n)
  frame = n
  if not log_at then
    -- the program loads from low to high addresses: its last word (800B3A78) says that it is complete; the English one goes
    -- on to 800F1000 and would load over the hook, so give it a second more
    if r32(0x800B3A78) == 0x5BFF0006 and r32(0x800297C0) == 0x00804021 and n > 260 then
      loaded = loaded + 1
      if loaded > 60 then install() end
    end
  else
    read_log(n)
    if GOD then for i = 0, 15 do if r8(U(i) + 5) ~= 0 then w16(U(i) + 0x12, r16(U(i) + 0x10)) end end end
  end
  if TEXTSHOT then -- the last text, TEXTSHOT frames after it began
    local t = texts[#texts]
    if t and not t.shot and n >= t.n + TEXTSHOT then t.shot = true; L.shot(string.format("text%05d.png", t.n)) end
  end
  if co and coroutine.status(co) ~= "dead" then
    local ok, e = coroutine.resume(co)
    if not ok then L.log("SCENE_FAIL " .. SCENE .. " frame " .. n .. ": " .. tostring(e)); check = nil end
    if coroutine.status(co) == "dead" then ended = n end
  end
  -- under scene_states.py or w.sh: a scene that failed, or whose check stays false, ends here, not at --frames
  if SCENE_FLAG and ended and (not check or n > ended + 1500) then L.stop() end
  local ok = check and check()
  held = ok and held + 1 or 0
  w8(PROOF, ok and 1 or 0)
  w8(PROOF + 1, not SCENE and log_at and player_turn() and live(0) and 1 or 0) -- a loaded save is on the map (--sav-flag)
  if SCENE_FLAG and held == (LINGER or 40) then L.stop() end -- scene_states.py: keep the state from this moment
  if SCENE_FLAG then
    local ok = r8(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
