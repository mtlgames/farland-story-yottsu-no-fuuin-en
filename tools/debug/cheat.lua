-- For playtesters who look at text, not at tactics (docs/playtester-brief.md):
--   play.py SESSION --rom CUE --state work/qa/campaign/stNN.sstate --script tools/debug/cheat.lua
-- The party's HP stays full; the enemies on the map have 1 HP and no defence, so one hit is enough; on the player's turn a
-- unit walks up to STEPS points (the game gives everybody 27). RICH=1: 9999 gold at least, for the shops.
-- BOSSES=1: bosses (unit types 1 and 2) fall in one hit too, and the party heals during the enemies' turn as well.
-- No code and no text of the game is changed but the number of steps (800384BC: li a2, 1B). Don't report what follows from
-- the cheat: endless HP, enemies that fall at once.
local mem = PCSX.getMemPtr()
local function r8(a) return mem[a % 0x200000] end
local function w8(a, v) mem[a % 0x200000] = v end
local function r16(a) return r8(a) + r8(a + 1) * 256 end
local function w16(a, v) w8(a, v % 256); w8(a + 1, math.floor(v / 256)) end
local UNITS = 0x800DD98C

L.on_frame(function()
  if r16(0x800384BE) ~= 0x3406 then return end -- the program isn't loaded yet
  local mine = r8(0x80097A69) == 4
  w8(0x800384BC, mine and (STEPS or 120) or 0x1B)
  if not (mine or BOSSES) or r8(0x80094AA4) ~= 0 then return end -- not while a script runs: it may be somebody's death
  for i = 0, 47 do
    local u = UNITS + 28 * i
    if r8(u + 5) ~= 0 and r16(u + 0x12) > 0 then
      if i < 16 then
        w16(u + 0x12, r16(u + 0x10))
      elseif mine and r8(u + 0x1B) > (BOSSES and 0 or 2) and r8(u + 4) == 0 then
        w16(u + 0x12, 1); w8(u + 0x17, 0); w8(u + 0x19, 0); w8(u + 0x1A, 0)
      end
    end
  end
  if RICH and r16(0x800E01F4) < 9999 then w16(0x800E01F4, 9999) end
end)
