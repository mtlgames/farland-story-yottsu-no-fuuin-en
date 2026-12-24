"""human_text.py: names the strings a human play session showed (the skill's humanqa.py --text-convert).

    humanqa.py serve --orca --rom build/farland_en.cue --play-arg=--strings=build/strings.tsv
        --play-arg=--hook=tools/debug/humantext.lua --play-arg=--text-convert=tools/human_text.py:convert

convert(in_dir, out_dir): each log.txt with humantext.lua's lines "TXT <address> <bytes in hex>" becomes a log.txt with
"TEXT <key>" lines, the keys of build/strings.tsv (made by `tools/tour.py cover`). Matching is the same as there: by
address, then by the bytes shown.
"""
import re
import sys
from collections import defaultdict
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))


@cache
def index():
    """({id: key}, {address: ids}, {id: bytes as shown}, {bytes of a dialogue line: ids})"""
    import engine
    import english
    import script
    import tour
    table = (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines()
    keys = {i: int(k, 16) for i, k in (ln.split("\t") for ln in table)}
    rows = script.load()
    exe, _, _ = script.place_all(rows)
    place, content = defaultdict(set), {}
    for name, entries in rows.items():
        if name.startswith("eve/"):
            continue
        for e in entries:
            if not e.get("en") or e.get("status") in ("debug", "keep"):
                continue
            for i, text in enumerate([e["en"], *e.get("en_at", {}).values()]):
                ident, raw = e["id"] + (f"/{i}" if i else ""), english.encode(text)
                content[ident] = tour.shown_bytes(raw)
                at = exe.find(raw + b"\0", engine.DIRECT_LO - 0x8000F800)
                while at >= 0:
                    place[at + 0x8000F800].add(ident)
                    at = exe.find(raw + b"\0", at + 1)
                if name.startswith("exe/"):
                    place[int(e["id"], 16)].add(ident)
    said, by = tour.lines()
    dialogue = {raw: {said[i][0] for i in found} for raw, found in by["en"].items()}
    return keys, place, content, dialogue


@cache
def ids(address, raw):
    _, place, content, dialogue = index()
    if raw in dialogue:
        return dialogue[raw]
    return (place.get(address, set())
            | {k for k, v in content.items() if v == raw or (len(v.strip()) >= 4 and v.rstrip(b"\n") in raw)})


def convert(in_dir, out_dir):
    keys = index()[0]
    for log in Path(in_dir).rglob("log.txt"):
        found = {}
        for a, raw in re.findall(r"^TXT ([0-9a-f]{8}) ([0-9a-f]*)", log.read_text(encoding="utf-8", errors="replace"), re.M):
            for i in sorted(ids(int(a, 16), bytes.fromhex(raw))):
                if i in keys:
                    found[keys[i]] = None
        out = Path(out_dir) / log.relative_to(in_dir)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(f"TEXT {k:X}\n" for k in found), encoding="utf-8")


if __name__ == "__main__":
    convert(*sys.argv[1:3])
