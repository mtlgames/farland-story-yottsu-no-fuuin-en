"""save.py: read and edit this game's memory-card saves (.mcd, 128 KB raw card). Layout: docs/re/debug.md.

    python -X utf8 tools/debug/save.py show CARD.mcd
    python -X utf8 tools/debug/save.py set CARD.mcd OUT.mcd gold=65535 turn=98 bag=99 party.hp=999 unit0.weapon=70 ...
    python -X utf8 tools/debug/save.py fixtures        (work/saves/*.mcd: saves made in the game by warp.lua, then edited)

Fields: stage turn gold anim speed fast; bag (all 20 counts) or bag3; unitN.F, or party.F for every living party
member, with F one of x y acted slot item0-3 char class level weapon maxhp hp exp atk def int mdef agi type.
The game stores no checksum of its own; only the card's directory frames have one, and an edit leaves them alone.
"""
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))

NAMES = (b"BISLPS-00797-1", b"BISLPS-00797-2")
HEAD = {"stage": (0x200, "B"), "turn": (0x201, "B"), "gold": (0x202, "<H"),
        "anim": (0x1672, "B"), "speed": (0x1673, "B"), "fast": (0x1674, "B")}
UNITS, BAG = 0x204, 0x1348  # 48 records of 28 bytes; 20 u16 counts
UNIT = {"x": (0, "<h"), "y": (2, "<h"), "acted": (4, "B"), "id": (5, "B"), "charge": (6, "B"), "slot": (7, "B"),
        "item0": (8, "B"), "item1": (9, "B"), "item2": (10, "B"), "item3": (11, "B"), "char": (12, "B"),
        "class": (13, "B"), "level": (14, "B"), "weapon": (15, "B"), "maxhp": (16, "<H"), "hp": (18, "<H"),
        "exp": (20, "<H"), "atk": (22, "B"), "def": (23, "B"), "int": (24, "B"), "mdef": (25, "B"), "agi": (26, "B"),
        "type": (27, "B")}


def slots(card):
    """{save number: offset of its 8 KB block}, from the card's directory frames."""
    if len(card) != 0x20000 or card[:2] != b"MC":
        raise SystemExit("not a formatted 128 KB memory card")
    found = {}
    for f in range(1, 16):
        frame = card[f * 128:(f + 1) * 128]
        name = frame[10:31].split(b"\0")[0]
        if frame[0] == 0x51 and name in NAMES:
            found[NAMES.index(name)] = f * 0x2000
    return found


def fields(card, base, key):
    """The (offset, struct format) list that a field name stands for."""
    if key in HEAD:
        return [(base + HEAD[key][0], HEAD[key][1])]
    if m := re.fullmatch(r"bag(\d*)", key):
        return [(base + BAG + 2 * i, "<H") for i in ([int(m[1])] if m[1] else range(20))]
    m = re.fullmatch(r"(party|unit(\d+))\.(\w+)", key)
    if not m or m[3] not in UNIT:
        raise SystemExit(f"unknown field {key!r}")
    off, fmt = UNIT[m[3]]
    who = [int(m[2])] if m[2] else [i for i in range(16) if card[base + UNITS + 28 * i + 5]]
    return [(base + UNITS + 28 * i + off, fmt) for i in who]


def edit(card, changes):
    for base in slots(card).values():
        for key, value in changes.items():
            for off, fmt in fields(card, base, key):
                struct.pack_into(fmt, card, off, value)
    return card


def show(card):
    for n, base in slots(card).items():
        get = lambda k: [struct.unpack_from(f, card, o)[0] for o, f in fields(card, base, k)]  # noqa: E731
        title = card[base + 4:base + 68].split(b"\0")[0].decode("cp932", "replace")
        print(f"save {n + 1}: {title}")
        print("  " + " ".join(f"{k}={get(k)[0]}" for k in HEAD) + f" bag={get('bag')}")
        for i in range(48):
            if card[base + UNITS + 28 * i + 5]:
                print(f"  unit{i} " + " ".join(f"{k}={get(f'unit{i}.{k}')[0]}" for k in UNIT))


def fixtures():
    from skill import SKILL
    out = ROOT / "work/saves"
    out.mkdir(parents=True, exist_ok=True)
    rom = "rom/Farland Story - Yottsu no Fuuin (Japan).cue"
    runs = {}
    for stage in (5, 23):  # full early party; full late party
        run = ROOT / f"work/qa/save/st{stage:02d}"
        runs[stage] = (run, subprocess.Popen(
            [sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", rom, "--out", str(run), "--script",
             "tools/debug/warp.lua", "--var", "SCENE='save_done'", "--var", f"STAGE={stage}", "--var", "SCENE_FLAG=0x800E7FF0",
             # the emulator writes the card file a while after the game has finished saving: 400 frames were too few
             "--var", "SCENE_VAL=1", "--var", "LINGER=1500", "--frames", "9000"],
            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    for stage, (run, proc) in runs.items():
        if proc.wait():
            raise SystemExit(f"stage {stage}: the emulator failed, see {run}")
        card = run / "memcard1.mcd"
        if not slots(card.read_bytes()):
            raise SystemExit(f"stage {stage}: no save on {card}")
        shutil.copy(card, out / f"st{stage:02d}.mcd")
    top = {"gold": 65000,  # the game's own cap (80043F50)
"bag": 99, "party.maxhp": 999, "party.hp": 999, "party.level": 99, "party.atk": 255,
           "party.def": 255, "party.int": 255, "party.mdef": 255, "party.agi": 255}
    for stage in runs:
        card = bytearray((out / f"st{stage:02d}.mcd").read_bytes())
        (out / f"stress_max{stage:02d}.mcd").write_bytes(edit(card, top))
    card = bytearray((out / "st05.mcd").read_bytes())
    low = {"gold": 0, "bag": 0, "party.hp": 1, "turn": 98, "anim": 0}
    (out / "stress_low05.mcd").write_bytes(edit(card, low))
    print("wrote", ", ".join(sorted(p.name for p in out.glob("*.mcd"))))


def main(argv):
    if argv[:1] == ["show"] and len(argv) == 2:
        show(Path(argv[1]).read_bytes())
    elif argv[:1] == ["set"] and len(argv) > 3:
        changes = {k: int(v, 0) for k, v in (a.split("=") for a in argv[3:])}
        Path(argv[2]).write_bytes(edit(bytearray(Path(argv[1]).read_bytes()), changes))
    elif argv == ["fixtures"]:
        fixtures()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
