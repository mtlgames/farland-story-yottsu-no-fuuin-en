"""Pseudo-C of EXE or overlay functions, through the m2c decompiler (github.com/matt-kempster/m2c).

    python -X utf8 tools/decomp.py 80028704 8002A078 ... [> out.c]     # each function that starts at these addresses
    python -X utf8 tools/decomp.py --range 80025000 80026000           # every function in the range

Needs m2c importable by the interpreter in env M2C_PYTHON (default: this one):
    python -m venv work/m2c; work/m2c/Scripts/python -m pip install git+https://github.com/matt-kempster/m2c
Functions run side by side, one m2c process per batch.
"""
import os
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from exeasm import MD, MEM, STARTS, word  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "work/m2c/Scripts/python.exe"
M2C = os.environ.get("M2C_PYTHON") or (str(LOCAL) if LOCAL.exists() else sys.executable)
CODE = (0x800247C4, 0x8007EE58)


def branch_target(a, w):
    op, rt = w >> 26, w >> 16 & 31
    if op in (4, 5, 6, 7) or (op == 1 and rt in (0, 1)):
        off = w & 0xFFFF
        return a + 4 + ((off - 0x10000 if off & 0x8000 else off) << 2)
    if op == 2:
        return 0x80000000 | (w & 0x3FFFFFF) << 2
    return None


def jump_table(a):
    """(table address, entries) for the `jr` at a: the last lui/lw pair before it, sized by the last sltiu."""
    n = tab = None
    for b in range(a - 4, a - 0x60, -4):
        w = word(b)
        op, rs, imm = w >> 26, w >> 21 & 31, w & 0xFFFF
        lo = imm - 0x10000 if imm & 0x8000 else imm
        if op == 35 and tab is None:
            for c in range(b - 4, b - 0x20, -4):
                v = word(c)
                if v >> 26 == 15 and v >> 16 & 31 == rs:
                    tab = ((v & 0xFFFF) << 16) + lo
                    break
        if op == 9 and tab is None:  # addiu rt, rt, %lo(table), then addu, lw
            v = word(b - 4)
            if v >> 26 == 15:
                tab = ((v & 0xFFFF) << 16) + lo
        if op == 11 and n is None:
            n = imm
    return tab, n


def function(lo):
    """(end, jump tables) of the function at lo: past its last reachable return."""
    far, a, tables = lo, lo, {}
    while a < CODE[1]:
        w = word(a)
        t = branch_target(a, w)
        if t is not None and lo <= t < lo + 0x8000 and not (w >> 26 == 2 and t in STARTS):
            far = max(far, t)
        if w & 0xFC1FFFFF == 8:  # jr
            if w >> 21 & 31 != 31:
                tab, n = jump_table(a)
                if tab and n and 0x80010000 <= tab < 0x800B0000:
                    tables[a] = (tab, [word(tab + 4 * i) for i in range(n)])
                    far = max(far, *tables[a][1])
            elif far <= a + 4:
                return a + 8, tables
        a += 4
    raise ValueError(f"no end for {lo:08x}")


def gas(lo):
    end, tables = function(lo)
    labels, body = set(), []
    for _, targets in tables.values():
        labels.update(targets)
    high = {}
    for a in range(lo, end, 4):
        w = word(a)
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        ins = next(MD.disasm(struct.pack("<I", w), a), None)
        s = f"{ins.mnemonic} {ins.op_str}" if ins else f".word 0x{w:08x}"
        t = branch_target(a, w)
        if t is not None:
            if lo <= t < end:
                labels.add(t)
                s = re.sub(r"0x[0-9a-f]+$", f".L{t:08X}", s)
            else:
                s = f"j func_{t:08X}"
        elif op == 3:
            s = f"jal func_{0x80000000 | (w & 0x3FFFFFF) << 2:08X}"
        elif op == 15:
            high[rt] = imm << 16
            s = s.replace("$zero", "$0")
        elif op in (9, *MEM) and rs in high:
            v = high[rs] + (imm - 0x10000 if imm & 0x8000 else imm) & 0xFFFFFFFF
            for tab, _ in tables.values():
                if v == tab:
                    s = re.sub(r"(-?0x[0-9a-f]+|-?\d+|)(\(\$\w+\))?$", lambda m: f"%lo(jtbl_{tab:08X}){m[2] or ''}", s, 1)
                    for k in range(len(body) - 1, -1, -1):
                        if body[k][1].startswith("lui") and f"${reg(rs)}," in body[k][1]:
                            body[k] = (body[k][0], f"lui ${reg(rs)}, %hi(jtbl_{tab:08X})")
                            break
        body.append((a, s))
    out = [".set noat", ".set noreorder", ".section .rodata"]
    for tab, targets in tables.values():
        out += [f"glabel jtbl_{tab:08X}"] + [f".word .L{t:08X}" for t in targets]
    out += [".section .text", f"glabel func_{lo:08X}"]
    for a, s in body:
        if a in labels:
            out.append(f".L{a:08X}:")
        out.append("  " + s)
    return "\n".join(out) + "\n"


def reg(n):
    return ("zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra").split()[n]


def tidy(c):
    """Drop declarations; a global at a fixed address prints as D_<address>, a call as f_<address>."""
    c = re.sub(r"\*(?:\(\w+ \*\))?0x(8[0-9A-F]{7})", r"D_\1", c)
    c = re.sub(r"\bfunc_8", "f_8", c)
    c = re.sub(r"\((?:[su](?:8|16|32)|\?) ?\**\) ", "", c)
    drop = r"^(extern .*|struct .*|    /\* 0x.*|\S.*;\s*(/\*.*\*/)?|\s+[\w?]+ \**\w+(\[\d+\])?;.*|)$"
    return "\n".join(ln.replace("    ", " ") for ln in c.splitlines() if not re.match(drop, ln))


def sweep(lo, hi):
    """Every function in lo..hi, called or not: the next one starts at the first non-zero word past the last."""
    out = []
    while lo < hi:
        if not word(lo):
            lo += 4
            continue
        out.append(lo)
        lo = function(lo)[0]
    return out


def decompile(lo):
    try:
        src = gas(lo)
    except ValueError as e:
        return f"/* {e} */"
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "f.s"
        p.write_text(src, encoding="utf-8")
        r = subprocess.run([M2C, "-m", "m2c.main", "-t", "mipsel-gcc-c", "--stack-structs", str(p)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=d)
    return tidy(r.stdout) if r.returncode == 0 else f"/* {lo:08x}: m2c failed\n{r.stdout[-600:]}{r.stderr[-600:]} */"


def main(argv):
    if argv[0] == "--range":
        lo, hi = int(argv[1], 16), int(argv[2], 16)
        todo = sweep(lo, hi)
    else:
        todo = [int(a, 16) for a in argv]
    with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as ex:
        for lo, c in zip(todo, ex.map(decompile, todo)):
            print(f"// ---- {lo:08x}\n{c}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
