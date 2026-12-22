"""Compact MIPS listing of the game's EXE for reverse engineering (nops dropped, lui pairs resolved, strings shown).

    python -X utf8 tools/exeasm.py 80028704 80029100    # a range
    python -X utf8 tools/exeasm.py fn 80028704          # to the end of that function (next call target)
    python -X utf8 tools/exeasm.py calls 80028704       # who calls it (jal), in which function
    python -X utf8 tools/exeasm.py refs 80020280        # lui/addiu and pointer-word references

Reads work/disc/tree/SLPS_007.97 (dumpsxiso output). Loads at 0x80010000, file offset = address - 0x8000F800.
"""
import re
import struct
import sys
from bisect import bisect_right
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS32, Cs

EXE = Path(__file__).resolve().parent.parent / "work/disc/tree/SLPS_007.97"
DELTA = 0x8000F800
DATA = EXE.read_bytes()
END = DELTA + len(DATA)
MD = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
MEM = (32, 33, 35, 36, 37, 40, 41, 43, 34, 38, 42, 46, 50, 58)


def word(a):
    return struct.unpack_from("<I", DATA, a - DELTA)[0]


CALLS = {}
for _a in range(0x80010000, END - 3, 4):
    _w = word(_a)
    if _w >> 26 == 3:
        CALLS.setdefault(0x80000000 | (_w & 0x3FFFFFF) << 2, []).append(_a)
STARTS = sorted(CALLS)


def text_at(v):
    if not 0x80010000 <= v < END:
        return ""
    raw = DATA[v - DELTA:v - DELTA + 60].split(b"\0")[0]
    s = raw.decode("cp932", "ignore")
    return repr(s) if len(raw) >= 3 and re.match(r"^[\n\t -~\u3000-\u30ff\u4e00-\u9fff\uff00-\uff5e]+$", s) else ""


def listing(lo, hi):
    """Yield (addr, text, resolved address or None); tracking restarts 0x80 bytes early to catch the lui."""
    high = {}
    for a in range(max(0x80010000, lo - 0x80), hi, 4):
        w = word(a)
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        ref = None
        if op == 15:
            high[rt] = (imm << 16, a)
        elif op in (8, 9, 13, *MEM) and rs in high and a - high[rs][1] < 0x60:
            ref = high[rs][0] + (imm if op == 13 or imm < 0x8000 else imm - 0x10000) & 0xFFFFFFFF
        if a >= lo and w:
            ins = next(MD.disasm(struct.pack("<I", w), a), None)
            yield a, f"{ins.mnemonic} {ins.op_str}" if ins else f".word {w:08x}", ref


def func_of(a):
    i = bisect_right(STARTS, a)
    return STARTS[i - 1] if i else 0


def main(argv):
    if argv[0] == "calls":
        for a in CALLS.get(int(argv[1], 16), []):
            print(f"{a:08x} in {func_of(a):08x}")
    elif argv[0] == "refs":
        t = int(argv[1], 16)
        for a, s, ref in listing(0x80010000, END - 3):
            if ref == t or word(a) == t:
                print(f"{a:08x} in {func_of(a):08x}  {s if ref == t else '.word'}")
    else:
        if argv[0] == "fn":
            lo = int(argv[1], 16)
            hi = STARTS[bisect_right(STARTS, lo)]
        else:
            lo, hi = int(argv[0], 16), int(argv[1], 16)
        for a, s, ref in listing(lo, hi):
            if a in CALLS:
                print(f"--- {a:08x} ({len(CALLS[a])} calls)")
            print(f"{a & 0xFFFFF:05x} {s.replace('$', '')}" + (f" ;{ref:08x} {text_at(ref)}" if ref else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
