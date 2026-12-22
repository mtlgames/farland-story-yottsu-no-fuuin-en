"""The game's text as JSON in script/, and back into the game's files (docs/re/text.md).

    python -X utf8 tools/script.py dump [--force]    # original disc -> script/; keeps every "en" and hand-added field,
                                                     # and stops when a translated line changed or went away (--force)
    python -X utf8 tools/script.py enter FILE.tsv    # English of a table (id, text) into script/
    python -X utf8 tools/script.py stats             # strings and characters per file

script/eve/<file>.json    event dialogue, one entry per line, in the order it plays
script/exe/<group>.json   strings of the EXE, one entry per address
script/battle.json        attack names in the battle overlays, one entry per text, with every place it is stored in
script/faces.json         who each event portrait shows (hash of the portrait chunk -> name); written by hand
script/voice.json         lines the Japanese game speaks but doesn't show, from tools/voices.py, corrected by hand; file: the
                          event, voice: which of its voices, after: how many of its texts come before
script/movies.json        the movies' spoken lines the same way: start and end in seconds

Fields: id, jp, en, box (where it is drawn), and where they apply
    speaker   the name for the portrait shown with the line
    refs      EXE: what points at the string: P + address of a pointer word, C + address of the addiu of a lui pair;
              +n behind it: it points n bytes into the string, and the code gets the start by subtracting n
    slots     overlays: file:offset of each copy
    numbers   [offset, digits]: the game writes a number at this byte of the string before it shows it
    copy      the game copies exactly this many bytes: longer text is cut, shorter text is padded with spaces
    status    "debug": can't be reached; "keep": must stay as it is
    en_at     {ref: English}, by hand: other English for one of the refs, where the game uses a string in two sentences
"""
import argparse
import hashlib
import json
import re
import sys
from functools import cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from exe_strings import CODE, CODE_END, find_refs, refs  # noqa: E402
from exeasm import DATA, DELTA, word  # noqa: E402
from formats import TREE, eve_build, eve_parse  # noqa: E402
from textcodec import decode, encode  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
EXE = "SLPS_007.97"
EVE_FACE, EVE_TEXT = 1, 3
EVE_MAX = 767                                    # the text engine's line buffer (the game's own holds 256 with the NUL)
OVERLAY = {"L": 0x800E8000, "R": 0x800EB800}     # load address by the first letter of the file name
GENERATED = ("id", "refs", "slots", "speaker", "box", "numbers", "copy", "status", "jp")

# (start, end, file, box) of every range of the EXE that holds strings. Jump tables between them are skipped.
GROUPS = [
    (0x8001FC94, 0x8001FCAC, "item_menu", "item_type"),
    (0x8001FCAC, 0x8001FDC8, "item_menu", "item_message"),
    (0x8001FDC8, 0x8001FE10, "item_menu", "item_list"),
    (0x8001FE10, 0x8002000C, "item_menu", "item_message"),
    (0x8002000C, 0x80020264, "stages", "stage_card"),
    (0x80020264, 0x800203AC, "shop", "shop"),
    (0x800203AC, 0x800206DC, "map", "gather"),
    (0x800206DC, 0x800207EC, "map", "turn_banner"),
    (0x800207EC, 0x800207F8, "stages", "stage_card"),
    (0x800207F8, 0x80020A74, "map", "chest"),
    (0x80020A74, 0x80020AD8 + 68, "save", "card_title"),
    (0x80020B1C, 0x80020C94, "save", "save_message"),
    (0x80020C94, 0x80020DF8, "stages", "save_slot"),
    (0x80020DF8, 0x80020E08, "save", "save_slot"),
    (0x80020E08, 0x80020EC0, "save", "save_message"),
    (0x80020EC0, 0x80020EE8, "save", "save_slot"),
    (0x80020EE8, 0x800211E8, "save", "save_message"),
    (0x800211E8, 0x80021204, "title", "title_menu"),
    (0x80021204, 0x800212C4, "status", "unit_list"),
    (0x800212C4, 0x80021418, "status", "status"),
    (0x80021418, 0x80021430, "weapon_menu", "weapon_actions"),
    (0x80021430, 0x80021440, "weapon_menu", "class_change"),
    (0x80021440, 0x800214F8, "weapon_menu", "weapon_info"),
    (0x800214F8, 0x80021524, "settings", "settings"),
    (0x80021524, 0x80021758, "battle_map", "battle_map"),
    (0x80021758, 0x80021B78, "battle_scene", "battle_scene"),
    (0x80021B78, 0x80022074, "debug", "debug"),
    (0x80022074, 0x800220B4, "battle_scene", "battle_scene"),
    (0x800220B4, 0x80022434, "names", "debug"),     # classes and terrain, read only by the developer menu (80052FA8)
    (0x80022434, 0x80023268, "items", "item_description"),
    (0x80023268, 0x8002384C, "items", "item_effect"),
    (0x8002384C, 0x800238F8, "names", "class_short"),
    (0x800238F8, 0x80023924, "weapon_menu", "weapon_users"),
    (0x800949A4, 0x80094A68, "item_menu", "item_header"),
    (0x80097BE4, 0x80097C04, "status", "unit_header"),
    (0x80098018, 0x800980C8, "weapon_menu", "weapon_header"),
    (0x800980F4, 0x80098124, "settings", "settings"),
    (0x80098500, 0x80098664, "names", "person"),
    (0x800986F8, 0x80098978, "names", "class"),
    (0x80098BA0, 0x800990F0, "items", "item_name"),
]

# Strings drawn in another box than the rest of their range (docs/boxes.tsv has every box)
BOX = {
    **dict.fromkeys((0x8001FDC8, 0x8001FDE8), "item_list"), 0x80094A14: "item_actions", 0x80094A24: "sell_question",
    0x80094A50: "item_refused", 0x80020288: "shop_full", 0x8002029C: "shop_poor", 0x800202B0: "shop_question",
    0x800202CC: "shop_amount", 0x80020838: "chest_gold", 0x80020854: "chest_empty", 0x800207EC: "stage_number",
    0x80098030: "weapon_none", 0x80098048: "trade_question", 0x80098068: "trade_refused", 0x80098080: "sell_question",
    0x800980B0: "weapon_refused", 0x80023918: "weapon_users",
    0x80020B1C: "card_failed", 0x80020B50: "card_failed", 0x80020B84: "card_full", 0x80020BE8: "card_no_room",
    0x80020EE8: "card_format", 0x80021044: "card_damaged", 0x80020F3C: "card_formatting", 0x80020F74: "card_missing",
    0x80020F54: "card_format_failed", 0x80020F90: "card_checking", 0x80020FAC: "card_no_file",
    **dict.fromkeys((0x80020E08, 0x80020E30, 0x80020E58, 0x80020E84), "card_question"), 0x80020EB0: "card_yes_no",
    0x80020FD4: "card_busy", 0x80020FF4: "card_busy", 0x80021014: "card_done", 0x8002102C: "card_done",
    **dict.fromkeys((0x800214F8, 0x80021500, 0x80021508, 0x80021510, 0x80021518), "setting_value"),
}

# Bytes inside those ranges that are no text, or that nobody sees: (start, end, why)
NOT_TEXT = [
    (0x8001FE04, 0x8001FE10, "row offsets of a list"),
    (0x8002071C, 0x8002073C, "numbers"),
    (0x80020A74, 0x80020A94, "memory card file names"),
    (0x8002384C, 0x80023858, "F3-F6: bytes the printer has no glyph for (weapon users of enemy-only items)"),
]
UNUSED_NAMES = (0x80099CC8, 0x80099E20)          # a second copy of the person names; nothing points at it

# The number writer 80040220(where, value, digits) writes into these strings. {string: [(offset, digits, calls)]}
NUMBERS = {
    0x8001FD10: [(14, 2, "800335dc")], 0x8001FD28: [(8, 2, "80033558")], 0x8001FD3C: [(10, 2, "800334d4")],
    0x8001FD50: [(10, 2, "80033450")], 0x8001FD64: [(10, 2, "800333cc")], 0x8001FD78: [(14, 2, "80033348")],
    0x8001FDB0: [(8, 3, "800331f8 80033c88")],
    0x8001FE10: [(7, 3, "80033284"), (12, 3, "80033298")], 0x8001FE28: [(3, 3, "80033d68"), (8, 3, "80033d78")],
    0x8002137C: [(1, 3, "80047314 800473f4"), (6, 3, "80047324 80047404")],
    0x800949A4: [(22, 1, "800328a0 80032b14"), (25, 1, "800328b0 80032b24"), (42, 5, "800328c4 80032b38")],
    0x800949DC: [(42, 5, "80032bf0 800345a4")], 0x80094A24: [(0, 4, "8003413c")],
    0x80097BE4: [(25, 1, "800474f0 80047688"), (28, 1, "80047500 80047698")], 0x80098080: [(0, 4, "8004b6c4")],
    # not through the writer: the row of a list, and the second byte of the full-width digits in the card title
    0x800212B4: [(4, 1, "")], 0x800212BC: [(5, 1, "")],
    0x80020A94: [(51, 1, ""), (53, 1, ""), (61, 1, ""), (63, 1, "")],
    0x80020AD8: [(51, 1, ""), (53, 1, ""), (61, 1, ""), (63, 1, "")],
}
# Its other calls put the number behind a string or into a list row of their own: nothing to respect in the text.
APPENDED = """80032750 800398c8 8003991c 80039ccc 80039d08 8003dd64 8003f864 8003ff20 80045164 8004518c 800451b8 80046f64
80046f8c 80046fb8 800471a0 800471d8 80047200 80047224 80047290 8004734c 80047370 8004742c 80047450 8004cb20 8004cba4
8004cbd0 8004ce38 8004cf64 8004cf90 8004d228 8004d384 8004d468 8004d528 8004d5e8 8004d6a8 8004d768 8004d828
8004d8f4""".split()

# The copier 800401C4(to, from, n) takes exactly n bytes. Smallest n per box, or per string where it differs.
COPY = {
    "item_type": 7, "stage_card": 20, "item_name": 16, "person": 10, "class": 10, "item_description": 60,
    "item_effect": 60, 0x8001FDC8: 27, 0x8001FDE8: 28, 0x800206F0: 6, 0x800206F8: 1,
    0x800206FC: 14, 0x8002070C: 14, 0x800207EC: 8, 0x8002080C: 16, 0x8002081C: 32, 0x80020838: 8, 0x80020844: 16,
    0x8002137C: 10, 0x80021430: 2, 0x80021434: 8, 0x800214F8: 6, 0x80021500: 6, 0x80021508: 6, 0x80021510: 6,
    0x80021518: 6, 0x80021520: 6, 0x800980F4: 89, 0x80098104: 14, 0x80098114: 14, 0x800238F8: 30, 0x80023908: 30,
}


@cache
def original(name):
    return (TREE / name).read_bytes()


def ranges(lo, hi):
    """(address, bytes) of the strings in lo-hi of the EXE; every byte that isn't in one is a zero, a jump table or
    listed in NOT_TEXT."""
    a = lo
    while a < hi:
        if skip := next((e for s, e, _ in NOT_TEXT if s <= a < e), 0):
            a = skip
        elif not a & 3 and CODE <= word(a) < CODE_END:
            a += 4
        elif not DATA[a - DELTA]:
            a += 1
        else:
            end = DATA.index(b"\0", a - DELTA) + DELTA
            yield a, DATA[a - DELTA:end - DELTA]
            a = end + 1


def exe_files():
    """{script file: entries} of the EXE's strings."""
    where, out = refs(), {}
    for lo, hi, name, box in GROUPS:
        for a, raw in ranges(lo, hi):
            e = {"id": f"{a:08x}", "refs": where.get(a, []), "box": BOX.get(a, box)}
            if a in NUMBERS:
                e["refs"] += [f"{r}+{o}" for o, _, _ in NUMBERS[a] for r in where.get(a + o, [])]
                e["numbers"] = [[o, n] for o, n, _ in NUMBERS[a]]
            if n := COPY.get(a) or COPY.get(box):
                e["copy"] = n
            if box in ("debug", "card_title"):
                e["status"] = "debug" if box == "debug" else "keep"
            out.setdefault(f"exe/{name}.json", []).append(e | {"jp": decode(raw)})
    return out


# four or more bytes of text up to a NUL; an overlay's code can look like it, so a reference must confirm it
RUN = re.compile(rb"(?:[\x81-\x9f\xe0-\xeb][\x40-\x7e\x80-\xfc]|[\xa1-\xdf\x20-\x7e\n]){4,}(?=\0)")
KANA = re.compile(rb"\x82[\x9f-\xf1]|\x83[\x40-\x96]")


def overlay_strings(name):
    """[(offset, bytes, refs)] of the strings in one BIN/L_* or R_* file."""
    data, base = original(f"BIN/{name}.BIN"), OVERLAY[name[0]]
    where = find_refs(data, base, base + len(data), lambda v: base <= v < base + len(data))
    for a, w in find_refs(data, base, base, lambda v: base <= v < base + len(data)).items():
        where.setdefault(a, []).extend(w)        # code and tables are mixed: look for both everywhere
    return [(m.start(), m[0], where[base + m.start()]) for m in RUN.finditer(data)
            if base + m.start() in where and KANA.search(m[0])]


def overlay_names():
    return sorted(p.stem for p in (TREE / "BIN").glob("[LR]_*.BIN"))


def battle_entries():
    slots = {}
    for name in overlay_names():
        for o, raw, _ in overlay_strings(name):
            slots.setdefault(raw, []).append(f"{name}:{o:04x}")
    return [{"id": "atk_" + s[0][2:].replace(":", "_"), "slots": s, "box": "attack", "jp": decode(raw)}
            for raw, s in slots.items()]


@cache
def faces():
    return json.loads((SCRIPT / "faces.json").read_text(encoding="utf-8"))


def eve_lines(name):
    """[(portrait hash, 0 upper box or 1 lower box, bytes)] of the text lines of EVE/<name>.EVE."""
    out, face = [], None
    for kind, sub, data, _ in eve_parse(original(f"EVE/{name}.EVE")):
        if kind == EVE_FACE:
            face = hashlib.sha1(data).hexdigest()[:8]
        elif kind == EVE_TEXT:
            out.append((face, sub, data[:data.index(b"\0")]))
            face = None
    return out


def eve_files():
    out = {}
    for p in sorted((TREE / "EVE").glob("*.EVE")):
        rows = [{"id": f"{p.stem}_{i:02d}", "speaker": faces()[f], "box": ("event_upper", "event_lower")[sub],
                 "jp": decode(raw)} for i, (f, sub, raw) in enumerate(eve_lines(p.stem), 1)]
        if rows:
            out[f"eve/{p.stem}.json"] = rows
    return out


def extracted():
    return eve_files() | exe_files() | {"battle.json": battle_entries()}


def load():
    """{script file: entries} as they are in script/, the texts the disc has. Not here: the lines the Japanese game only
    speaks, voice.json (in events) and movies.json."""
    return {p.relative_to(SCRIPT).as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(SCRIPT.rglob("*.json")) if p.name not in ("faces.json", "voice.json", "movies.json")}


def dump(force):
    old = {e["id"]: e for rows in load().values() for e in rows}
    new, lost = extracted(), []
    for rows in new.values():
        for i, e in enumerate(rows):
            was = old.pop(e["id"], {})
            if was.get("en") and was["jp"] != e["jp"]:
                lost.append(f"{e['id']}: the Japanese changed under a translation")
            rows[i] = e | {"en": was.get("en", "")} | {k: v for k, v in was.items() if k not in (*GENERATED, "en")}
    lost += [f"{i}: translated, but no longer extracted" for i, e in old.items() if e.get("en")]
    if lost and not force:
        sys.exit("\n".join(lost) + "\nnothing written; --force writes anyway")
    for name, rows in new.items():
        path = SCRIPT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{sum(map(len, new.values()))} strings in {len(new)} files")


def enter(path):
    """Write the English of a TSV (id, text with \\n for a line break) into script/. Refuses unknown ids."""
    new = {}
    for ln in Path(path).read_text(encoding="utf-8").split("\n"):
        if ln and not ln.startswith("#"):
            i, text = ln.split("\t")
            new[i] = text.replace("\\n", "\n")
    n = len(new)
    for name, rows in load().items():
        hit = [e for e in rows if e["id"] in new]
        for e in hit:
            e["en"] = new.pop(e["id"])
        if hit:
            (SCRIPT / name).write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                                       newline="\n")
    if new:
        sys.exit(f"no such id: {', '.join(new)}")
    print(f"{n} strings entered")


def put(data, o, raw, new, who):
    """Overwrite a string where it stands."""
    if len(new) > len(raw):
        raise ValueError(f"{who}: {len(new)} bytes, only {len(raw)} fit in place")
    data[o:o + len(raw)] = new.ljust(len(raw), b"\0")


def event_file(name, rows, field, coder, spoken=lambda chunks: chunks):
    """EVE/<name>.EVE with field of every line that has one; spoken adds the texts of voices that had none."""
    chunks, lines = eve_parse(original(f"EVE/{name}.EVE")), iter(rows)
    for i, (kind, sub, data, _) in enumerate(chunks):
        if kind == EVE_TEXT and (text := (e := next(lines)).get(field)):
            raw = coder(text)
            if len(raw) > EVE_MAX:
                raise ValueError(f"{e['id']}: {len(raw)} bytes, the line buffer holds {EVE_MAX}")
            if raw + b"\0" != data:
                chunks[i] = kind, sub, raw + b"\0", b""
    return eve_build(spoken(chunks))


def original_files(script):
    """{path on disc: bytes} made from the Japanese in script/, every string where it stood: must equal the disc."""
    out = {}
    for name, rows in script.items():
        if name.startswith("eve/"):
            out[f"EVE/{Path(name).stem}.EVE"] = event_file(Path(name).stem, rows, "jp", encode)
            continue
        for e in rows:
            for slot in e.get("slots") or [f"{EXE}:{int(e['id'], 16) - DELTA:x}"]:
                file, o = slot.split(":")
                path, o = file if file == EXE else f"BIN/{file}.BIN", int(o, 16)
                old = original(path)
                put(out.setdefault(path, bytearray(old)), o, old[o:old.index(b"\0", o)], encode(e["jp"]), e["id"])
    return {path: bytes(data) for path, data in out.items()}


def place_all(script):
    """tools/engine.py's place() for the English of script/."""
    import engine
    exe = [e for name, rows in script.items() if name.startswith("exe/") for e in rows]
    overlays = {n: (original(f"BIN/{n}.BIN"), OVERLAY[n[0]], {o: refs for o, _, refs in overlay_strings(n)})
                for n in overlay_names()}
    return engine.place(exe, script.get("battle.json", []), overlays)


def game_files(script):
    """{path on disc: bytes} of the English game: event files, the EXE with the text engine, battle overlays."""
    import boxes_check
    import english
    import spoken
    texts = {Path(name).stem: rows for name, rows in script.items() if name.startswith("eve/")}
    out = {f"EVE/{name}.EVE": event_file(name, texts.get(name, []), "en",
                                         lambda text: english.encode(boxes_check.flow(text, "event_lower")),
                                         lambda chunks, name=name: spoken.add(name, chunks)[0])
           for name in sorted({*texts, *spoken.lines()})}
    exe, overlays, _ = place_all(script)
    return out | {EXE: exe} | {f"BIN/{n}.BIN": data for n, data in overlays.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("dump", "enter", "stats"))
    ap.add_argument("tsv", nargs="?")
    ap.add_argument("--force", action="store_true", help="dump even when translated lines are lost or changed")
    a = ap.parse_args()
    if a.what == "enter":
        enter(a.tsv)
        return
    if a.what == "dump":
        dump(a.force)
        return
    total = [0, 0]
    for name, rows in load().items():
        n = sum(len(re.sub(r"\[[^\]]*\]|\s", "", e["jp"])) for e in rows)
        total = [total[0] + len(rows), total[1] + n]
        print(f"{name:28s} {len(rows):5d} {n:6d}")
    print(f"{'total':28s} {total[0]:5d} {total[1]:6d}")


if __name__ == "__main__":
    main()
