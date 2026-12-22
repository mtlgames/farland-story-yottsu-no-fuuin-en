-- One picture of every page of text a run shows, for tools/tour.py. Used beside warp.lua, whose string log it reads:
--   emu.py CUE --out OUT --script tools/debug/warp.lua --script tools/debug/pages.lua --var "SCENE='ev010'" ...
-- A page is shot once no text has moved for SETTLE frames (default 14); outside dialogue also AFTER frames (8) after its
-- last letter. When it goes on after a wait, it is shot again under the same name, so the picture left is the full page.
-- With VOICES set, log.txt "CHUNK <event file> <n> <frame>": so many of the file's chunks are loaded from this frame on. A new page: a string starts, or the cursor goes back.
--   OUT/p0001.png ..     OUT/pages.tsv: page, frame of the shot, 1 + number of the row of text.tsv it began with,
--   the row it ended with, which page of its last string it is
--   log.txt "TEXT <address>": strings of the English engine drawn through a token (textcover.py)
--   log.txt "CUT <row of text.tsv>": the dialogue line of that row was wiped before its last letter; "HELD <row> <frames>":
--   how long it stood complete
--   (tools/tour.py keeps runs when this file changes; raise SHOTS there when the pictures would differ)
--   MOVIE_VARS=address (movie_vars in engine.sym): also a shot in the middle of every subtitle, m<first frame>.png, and of
--   the opening's title card
--   STRESS={w={ids}, i=item count, u=n}: the party has top numbers and these weapons; the cursor's cell shows unit n
--   STRESS={item=id, keys={'down', ..}}: this item is the first in the bag; keys pressed 60 frames apart once the scene stands
--   STRESS={drop=id}: the enemy killed in the battle scene leaves this item
--   STRESS={speed=n}: battle animation off, message speed 0, 60 or 120: only then the settings have their third row
local IDX, RING = 0x800E7100, 0x800E7200
local settle = SETTLE or 14
local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function w8(a, v) mem[a % 0x200000] = v end
local function r16(a) return r8(a) + r8(a + 1) * 256 end
local function w16(a, v) w8(a, v % 256); w8(a + 1, math.floor(v / 256)) end
local function r32(a) return r16(a) + r16(a + 2) * 65536 end

local objects, at = {}, nil      -- objects[address] = {rect, last state, cursor}
local newest                     -- the one whose string started last
-- Dialogue waits SETTLE: in a busy scene letters reach the screen 10 frames late. The other windows may close soon behind
-- their last letter.
local after = AFTER or 8
local chunk                      -- last CHUNK line of the log
local page, from, part, dirty, moved, unsettled = 0, 0, 1, false, 0, 0
local out = Support.File.open(OUT .. "pages.tsv", "TRUNCATE")
local tokens = {}

local function rect(o) return r32(o + 0x12) + r32(o + 0x16) * 4294967296 end
local function log_tokens(a)
  for i = 0, 799 do
    local b = r8(a + i)
    if b == 0 then return end
    if (b == 0x1D or b == 0x1E) and r8(a + i + 1) > 127 and r8(a + i + 2) > 127 then
      local t = 0x800E0000 + 4 * (r8(a + i + 1) % 128 * 128 + r8(a + i + 2) % 128)
      if not tokens[t] then tokens[t] = true; L.log(string.format("TEXT %08x", t)) end
    end
  end
end
local function open_page(row)    -- the page before is done, or was too short to be shot
  if dirty then
    unsettled = unsettled + 1
    return
  end
  page, from, dirty = page + 1, row, true
end

local shown_since                -- frame at which warp.lua's check first held
local function stress(n)
  if STRESS.keys then
    if not shown_since and r8(0x800E7FF0) == 1 then shown_since = n end
    local k = shown_since and (n - shown_since) / 60
    if k and k > 0 and STRESS.keys[k] then L.press(STRESS.keys[k], 6) end
  end
  if r32(0x800B3ADC) == 0 then return end -- no stage yet
  if STRESS.item then w16(0x80094944, STRESS.item) end
  if STRESS.drop then w16(0x800C1014, STRESS.drop) end
  if STRESS.speed then w8(0x800D9A18, 0); w8(0x800980F0, STRESS.speed) end
  if not STRESS.w then return end
  for i = 0, 15 do
    local u = 0x800DD98C + 28 * i
    if r8(u + 5) ~= 0 then
      for k = 1, 4 do w8(u + 7 + k, STRESS.w[k] or 0) end
      w8(u + 0xE, 99); w16(u + 0x10, 999); w16(u + 0x12, 999); w16(u + 0x14, 99)
      for k = 0x16, 0x1A do w8(u + k, 255) end
    end
  end
  for i = 0, 19 do w16(0x80094946 + 4 * i, STRESS.i or 99) end
  w16(0x800E01F4, 65000)
  if STRESS.u and r8(0x80097A69) == 4 then -- the cursor's cell says it holds unit u
    local u = 0x800DD98C
    w8(0x800BE0E4 + r16(u + 2) * 32 + r16(u), STRESS.u + 1)
  end
end

local movie_last, card_last = -1, 0
local function movie()
  local now, first, last, on, card = r32(MOVIE_VARS + 8), r32(MOVIE_VARS + 12), r32(MOVIE_VARS + 16), r32(MOVIE_VARS + 24), r32(MOVIE_VARS + 28)
  if on == 1 and last > first + 1 and first ~= movie_last and now >= first + math.floor((last - first) / 2) then
    movie_last = first           -- (one that stays a single frame is empty: it fills a long gap)
    L.shot(string.format("m%05d.png", first))
  end
  for _, at_ in ipairs({ 566, 575, 600 }) do -- (not every frame number is seen here)
    if card == 2 and card_last < at_ and now >= at_ and now < at_ + 8 then
      card_last = at_
      L.shot(string.format("c%05d.png", at_))
    end
  end
end

L.on_frame(function(n)
  if MOVIE_VARS and r32(0x800297C0) == 0x08039C00 then movie() end
  if not at then
    if r32(0x800297C0) == 0x08039C00 then at = 0 end -- warp.lua has put its hooks in
    return
  end
  if STRESS then stress(n) end
  local idx = r32(IDX)
  while at < idx do
    local a, o = r32(RING + 8 * (at % 256)), r32(RING + 8 * (at % 256) + 4)
    at = at + 1
    if o == 0 then o = 0x800DDED0 end
    local old = objects[o]
    if old and r16(o + 0x12) == 70 then -- a dialogue line gives way to the next: was it typed to its end, and since when?
      L.log(old.done and string.format("HELD %d %d", old.row, n - old.done) or string.format("CUT %d", old.row))
    end
    log_tokens(a)
    open_page(at)
    part, moved = 1, n
    objects[o] = { rect = rect(o), x = r16(o + 0x12), state = -1, cursor = 0, row = at, start = n }
    newest = objects[o]
  end
  if VOICES then                 -- the event player: which file, how many of its chunks are loaded
    local c = r32(0x800D5BFC)
    if c > 0x80010000 and c < 0x801FFF00 and r8(0x80097A0E) ~= 0 then
      local s = r16(0x80097A10) .. " " .. r16(c + 0x4C)
      if s ~= chunk then L.log(string.format("CHUNK %s %d", s, n)); chunk = s end
    end
  end
  for o, t in pairs(objects) do
    if rect(o) ~= t.rect then
      objects[o] = nil           -- the memory serves something else now
    else
      local cursor = r16(o + 0x1C) * 65536 + r16(o + 0x1A)
      local state = r32(o + 8) + cursor / 4294967296
      if n > t.start then t.done = math.floor(r8(o + 0x2E) / 32) % 2 == 1 and (t.done or n) or nil end
      if state ~= t.state then
        if t.state >= 0 and cursor < t.cursor then open_page(t.row); part = part + 1 end
        if not dirty and t.state >= 0 then dirty = true end -- the same page goes on after a wait
        t.state, t.cursor, moved = state, cursor, n
      end
    end
  end
  local wait = newest and newest.x == 48 and 2 or after       -- 48: a stage title, which warp.lua taps away
  if dirty and page > 0 and (n >= moved + settle or (newest and newest.done and newest.x ~= 70 and n >= newest.done + wait
      and n >= moved + math.min(wait, 3))) then
    dirty = false
    L.shot(string.format("p%04d.png", page))
    out:write(string.format("%d\t%d\t%d\t%d\t%d\n", page, n, from, at, part))
  end
end)
