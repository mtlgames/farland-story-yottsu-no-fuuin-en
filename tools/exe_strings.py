"""Phase-1 survey of the Shift-JIS strings in the EXE, with what points at them (docs/re/text.md).

    python -X utf8 tools/exe_strings.py [list]      # summary, or one line per string: address, bytes, refs, text

A string is a NUL-terminated run that decodes as cp932. It misses strings glued to a pointer or mixed with half-width
characters: tools/script.py has the full list and is what the build uses. find_refs is shared by both.
Refs: P = pointer word (a table), C = the low half (addiu, sb...) of a lui pair in code.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from exeasm import DATA, DELTA, MEM  # noqa: E402

CODE, CODE_END = 0x800247C4, 0x8007F000
RODATA = (0x8001F860, CODE)          # literals: every one has a reference
RWDATA = (0x80093B00, 0x80099E38)    # tables, item/class/person names; the file table follows
TEXT_OK = re.compile("^[\n\t -~\uff61-\uff9f\u3000-\u30ff\u4e00-\u9fff\uff00-\uff5e\u2010-\u2030\u2190-\u21ff"
                     "\u25a0-\u266f\u00d7\u00f7\u00b1\u2225\u2212]+$")
KANA = re.compile("[\u3041-\u3093\u30a1-\u30f6]")


def scan(lo, hi):
    a = lo
    while a < hi:
        end = DATA.index(b"\0", a - DELTA) + DELTA
        raw = DATA[a - DELTA:end - DELTA]
        try:
            s = raw.decode("cp932")
        except UnicodeDecodeError:
            s = ""
        if len(raw) > 1 and TEXT_OK.match(s):
            yield a, raw, s
        a = end + 1


def find_refs(data, base, code_end, inside):
    """{address: ["C" or "P" + where]} for every address with inside(address) that MIPS code or a pointer word in
    data (loaded at base, aligned) names. Code ends at code_end (an address), pointers are looked for after it.
    A register counts until something else is loaded into it; adding an index to it (addu at, at, v0) keeps it."""
    out, high = {}, {}
    for i, (w,) in enumerate(struct.iter_unpack("<I", data[:len(data) & ~3])):
        a = base + 4 * i
        if a >= code_end:
            if inside(w):
                out.setdefault(w, []).append(f"P{a:08x}")
            continue
        op, rs, imm = w >> 26, w >> 21 & 31, w & 0xFFFF
        if op == 15:
            high[w >> 16 & 31] = imm << 16, a
        elif op in (8, 9, 13, *MEM) and rs in high and a - high[rs][1] < 0x60:
            ref = high[rs][0] + (imm if op == 13 or imm < 0x8000 else imm - 0x10000) & 0xFFFFFFFF
            if inside(ref):
                out.setdefault(ref, []).append(f"C{a:08x}")
        if 8 <= op < 15 or 32 <= op < 40:        # immediate arithmetic and loads write rt, register arithmetic rd
            high.pop(w >> 16 & 31, None)
        elif op == 0 and w and not (w & 63 == 33 and w >> 11 & 31 in (rs, w >> 16 & 31)):
            high.pop(w >> 11 & 31, None)
    return out


def refs():
    return find_refs(DATA[CODE - DELTA:], CODE, CODE_END,
                     lambda v: RODATA[0] <= v < RODATA[1] or RWDATA[0] <= v < RWDATA[1])


def strings():
    """[(address, raw bytes, text, refs)] for all Japanese strings, plus referenced ASCII ones in RODATA."""
    rf, out = refs(), []
    for a, raw, s in scan(*RODATA):
        if a in rf or any(ord(c) > 0x7F for c in s):
            out.append((a, raw, s, rf.get(a, [])))
    for a, raw, s in scan(*RWDATA):
        full = all(ord(c) >= 0x3000 for c in s) and len(s) > 1
        if full and (a in rf or len(KANA.findall(s)) * 2 >= len(s)):
            out.append((a, raw, s, rf.get(a, [])))
    return out


def main(argv):
    rows = strings()
    if argv[:1] == ["list"]:
        for a, raw, s, r in rows:
            print(f"{a:08x} {len(raw):3d} {','.join(r) or '-'} {s!r}")
        return
    for name, (lo, hi) in (("rodata", RODATA), ("rwdata", RWDATA)):
        jp = [r for r in rows if lo <= r[0] < hi and any(ord(c) > 0x7F for c in r[2])]
        lone = [r for r in jp if not r[3]]
        print(f"{name}: {len(jp)} Japanese strings, {sum(len(r[2]) for r in jp)} characters, "
              f"{jp[0][0]:08x}-{jp[-1][0] + len(jp[-1][1]):08x}; without a reference: {len(lone)}")
        print("   ", " ".join(f"{r[0]:08x}:{r[2]}" for r in lone))


if __name__ == "__main__":
    main(sys.argv[1:])
