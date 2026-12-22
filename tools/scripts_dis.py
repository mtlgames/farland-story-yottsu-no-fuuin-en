"""Disassemble the scenario scripts in the EXE (u16 bytecode, docs/re/scripts.md).

    python -X utf8 tools/scripts_dis.py > work/tmp/scripts.txt

Operand lengths come from the game: every handler skips its operands without acting when obj.mode is 0, so each
opcode is run once per use in unicorn and the pc it leaves is the length. An op that branches in that mode is
reported as such ("->").
"""
import struct
import sys
from pathlib import Path

from unicorn import UC_ARCH_MIPS, UC_MODE_LITTLE_ENDIAN, UC_MODE_MIPS32, Uc, UcError
from unicorn import mips_const as R

sys.path.append(str(Path(__file__).resolve().parent))
from exeasm import DATA, DELTA, END, word  # noqa: E402

SCRIPTS, OPS, NOPS = 0x80093C58, 0x80094AA8, 107
STAGES = 0x8009594C
HEADER = {4: 4, 5: 2, 6: 2, 0xC: 1}  # IF, SWITCH, LOOP and BEGIN push the instruction that follows them instead of skipping it
OBJ, STOP, SP = 0x801F0000, 0x801F1000, 0x801FF000


def u16(a):
    return struct.unpack_from("<H", DATA, a - DELTA)[0]


class Vm:
    def __init__(self):
        self.uc = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
        self.uc.mem_map(0, 0x200000)  # physical: unicorn translates KSEG0 itself
        self.uc.mem_map(0x1F800000, 0x10000)
        self.uc.mem_write(0x10000, DATA[0x800:])
        self.clean = self.uc.context_save()

    def step(self, base, pc):
        """pc after the instruction at pc, or None if the handler did not return."""
        uc = self.uc
        uc.context_restore(self.clean)
        uc.mem_write(OBJ & 0x1FFFFF, struct.pack("<IHHHH", base, pc, 0, 0, 0))
        uc.reg_write(R.UC_MIPS_REG_A0, OBJ)
        uc.reg_write(R.UC_MIPS_REG_SP, SP)
        uc.reg_write(R.UC_MIPS_REG_RA, STOP)
        try:
            uc.emu_start(word(OPS + 4 * u16(base + 2 * pc)), STOP, count=20000)
        except UcError:
            return None
        if uc.reg_read(R.UC_MIPS_REG_PC) != STOP:
            return None
        return struct.unpack("<H", uc.mem_read(OBJ + 4 & 0x1FFFFF, 2))[0]


def walk(vm, base, limit):
    pc, out = 0, []
    while base + 2 * pc < limit:
        op = u16(base + 2 * pc)
        if op == 0xFFFF:  # end of the event; subroutines (GOSUB = 07 pc, RETURN = 08) can follow it
            out.append((pc, op, [], ""))
            pc += 1
            continue
        if op >= NOPS:
            return out + [(pc, op, [], "bad opcode")], False
        new = pc + HEADER[op] if op in HEADER else vm.step(base, pc)
        if new is None or new == pc or not 0 < new - pc < 400:
            return out + [(pc, op, [u16(base + 2 * (pc + k)) for k in range(1, 8)], f"pc -> {new}")], False
        out.append((pc, op, [u16(base + 2 * (pc + k)) for k in range(1, new - pc)], ""))
        pc = new
    return out, True


def table():
    out, a = [], SCRIPTS
    while word(a) == 0 or 0x80010000 <= word(a) < 0x80020000:
        out.append(word(a))
        a += 4
    return out


def main():
    vm, tab, bad = Vm(), table(), 0
    stages = [word(STAGES + 4 * i) for i in range(32)]
    print("# stage event tables:", " ".join(f"{s:08x}" for s in stages))
    starts = sorted(set(tab) - {0}) + [0x8001F860]
    for i, base in enumerate(tab):
        if not base:
            continue
        rows, ok = walk(vm, base, starts[starts.index(base) + 1])
        bad += not ok
        print(f"\n== event {i} ({i:#x}) at {base:08x}{'' if ok else '  INCOMPLETE'}")
        for pc, op, args, note in rows:
            print(f"  {pc:04x}: {op:02x} {' '.join(f'{x:x}' for x in args)}{'  ; ' + note if note else ''}")
    print(f"\n# {sum(map(bool, tab))} scripts, {bad} incomplete")


if __name__ == "__main__":
    main()
