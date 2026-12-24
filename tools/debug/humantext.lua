-- Text hook for human play sessions (the skill's humanqa.py --hook). Logs every string the game starts to print as
--   TXT <address> <bytes in hex>
-- which tools/human_text.py turns into the ids of build/strings.tsv. Same print hook as warp.lua (addresses, ring
-- and tokens are explained there), without its cheats: the game plays as on the released disc.
local HOOK, IDX, RING, RING_END = 0x800E7000, 0x800E7100, 0x800E7200, 0x800E7A00
local PRINT, BATTLE = 0x800297C0, 0x80056AAC
local JUMP_PRINT, JUMP_BATTLE = 0x08039C00, 0x08039C20

local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function r32(a) return r8(a) + r8(a + 1) * 256 + r8(a + 2) * 65536 + r8(a + 3) * 16777216 end
local function w32(a, v)
  for i = 0, 3 do mem[(a + i) % 0x200000] = math.floor(v / 256 ^ i) % 256 end
end
local function cstr(a, max)
  local t = {}
  for i = 0, max - 1 do
    local b = r8(a + i)
    if b == 0 then break end
    t[#t + 1] = string.char(b)
  end
  return table.concat(t)
end
local function hex(s) return (s:gsub(".", function(c) return string.format("%02x", c:byte()) end)) end

local function install()
  local first, second = r32(PRINT), r32(PRINT + 4)
  local b1, b2 = r32(BATTLE), r32(BATTLE + 4)
  for a = IDX, RING_END - 4, 4 do w32(a, 0) end
  for i, w in ipairs({ 0x3C18800E, 0x8F027108, 0x8F19710C, 0, 0x10400004, 0, 0x14A20002, 0, 0x03202821, 0x8F197100, 0,
                       0x332200FF, 0x000210C0, 0x00581021, 0xAC457200, 0xAC447204, 0x27390001, 0xAF197100, first, second,
                       0x0800A5F2, 0 }) do w32(HOOK + 4 * (i - 1), w) end
  for i, w in ipairs({ 0x3C18800E, 0x8F197100, 0, 0x332200FF, 0x000210C0, 0x00581021, 0xAC447200, 0xAC407204,
                       0x27390001, 0xAF197100, b1, b2, 0x08015AAD, 0 }) do w32(HOOK + 0x80 + 4 * (i - 1), w) end
  w32(BATTLE + 4, 0)
  w32(BATTLE, JUMP_BATTLE)
  w32(PRINT + 4, 0)
  w32(PRINT, JUMP_PRINT)
end

local at, loaded = nil, 0 -- at: strings read so far; nil while the hook is not in the game's memory
L.on_frame(function(n)
  local op = r32(PRINT)
  if op ~= JUMP_PRINT then -- cold boot, or the user reset the game
    at = nil
    if r32(0x800B3A78) == 0x5BFF0006 and op == 0x00804021 and n > 260 then
      loaded = loaded + 1
      if loaded > 60 then install(); at, loaded = 0, 0 end
    else
      loaded = 0
    end
    return
  end
  local idx = r32(IDX)
  if not at or at > idx then at = idx end -- a savestate that already holds the hook
  if idx - at > 256 then at = idx - 256 end
  while at < idx do
    local a = r32(RING + 8 * (at % 256))
    at = at + 1
    local s = cstr(a, 800):gsub("[\29\30]([\128-\255])([\128-\255])", function(h, l)
      return cstr(0x800E0000 + 4 * (h:byte() % 128 * 128 + l:byte() % 128), 400)
    end):gsub("\27", ""):gsub("\28", " ")
    local line = string.format("TXT %08x %s", a, hex(s))
    if L.event then L.event(line) else L.log(line) end
  end
end)
