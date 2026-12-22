"""Width gate: every English line fits the box it is drawn in (docs/boxes.tsv), and every box was measured in the game.

    python -X utf8 tools/boxes_check.py            # pixels and rows of all English in script/
    python -X utf8 tools/boxes_check.py --shots    # also: every text group has a row and a shot (the skill's boxes.py)
    python -X utf8 tools/boxes_check.py --boot     # also: the marker disc builds and boots to the title menu
    python -X utf8 tools/boxes_check.py --widest 3 # the widest strings per box, for stress shots

Without --shots a clone without work/ passes too: shots are not in the repo.
"""
import argparse
import re
import subprocess
import sys
from functools import cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import english  # noqa: E402
import script  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs/boxes.tsv"


@cache
def boxes():
    """{group: {"px", "rows", "font", "centre", "shot"}}"""
    out = {}
    for ln in BOXES.read_text(encoding="utf-8").splitlines():
        if ln and ln[0] != "#":
            group, _, px, shot, _, rows, number, centre = ln.split("\t")
            out[group] = {"px": int(px), "rows": int(rows), "font": int(number), "centre": centre == "1", "shot": shot}
    return out


def flow(text, group):
    """The text as the build writes it: dialogue is kept as running text in script/ and broken into lines here."""
    if not group.startswith("event"):
        return text
    box = boxes()[group]
    return english.wrap(text, box["px"], box["font"])


JAPANESE = re.compile(r"[\u3041-\u30ff\u4e00-\u9fff\uff66-\uff9f\uff10-\uff5a]")


def shown(script_rows):
    """The entries a player can see that hold words, not just layout codes."""
    for rows in script_rows.values():
        for e in rows:
            if e.get("status") not in ("debug", "keep") and (JAPANESE.search(e["jp"]) or e.get("en")):
                yield e


def problems(e, box):
    """What is wrong with the English of one entry."""
    out = []
    if e["box"] == "attack" and not e["en"].startswith("\n[_][_]"):
        out.append(f"{e['id']} (attack): must start with a line break and [_][_], it follows \"X attacks!\"")
    pages = [p for text in (e["en"], *e.get("en_at", {}).values())
             for p in english.layout(flow(text, e["box"]), box["font"])]
    for n, page in enumerate(pages, 1):
        where = f"{e['id']} ({e['box']})" + (f" page {n}" if n > 1 else "")
        if (wide := max(page.values())) > box["px"]:
            out.append(f"{where}: {wide} pixels, the box has {box['px']}")
        used = [r for r, w in page.items() if w]
        if used and max(used) - (0 if box["rows"] > 1 else min(used)) >= box["rows"]:
            out.append(f"{where}: {max(used) + 1} lines, the box has {box['rows']}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--boot", action="store_true")
    ap.add_argument("--widest", type=int, metavar="N")
    a = ap.parse_args()
    table, entries = boxes(), list(shown(script.load()))
    if a.widest:
        for group, box in table.items():
            rows = sorted(((english.width(e["en"], box["font"]), e["id"], e["en"]) for e in entries
                           if e["box"] == group and e.get("en")), reverse=True)
            for w, i, text in rows[:a.widest]:
                print(f"{group}\t{box['px']}\t{w}\t{i}\t{text!r}")
        return 0
    bad = [f"box {g!r} has no row in docs/boxes.tsv" for g in sorted({e["box"] for e in entries} - set(table))]
    for e in entries:
        if e.get("en") and e["box"] in table:
            bad += problems(e, table[e["box"]])
    print("\n".join(bad) or f"boxes ok: {sum(1 for e in entries if e.get('en'))} English strings, {len(table)} boxes")
    if bad:
        return 1
    if a.shots:
        from skill import SKILL
        text = ROOT / "work/build/text.tsv"
        text.parent.mkdir(parents=True, exist_ok=True)
        flat = [[re.sub(r"\[[^\]]*\]", "", e.get(k, "")).replace("\n", "\\n") for k in ("jp", "en")] for e in entries]
        text.write_text("".join(f"{e['id']}\t{e['box']}\t{jp}\t{en}\n" for e, (jp, en) in zip(entries, flat)),
                        encoding="utf-8", newline="\n")
        code = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/boxes.py"), str(text), str(BOXES),
                               "--root", str(ROOT)]).returncode
        if code:
            return code
    if a.boot:
        from skill import SKILL
        for cmd in (["tools/build.py", "--markers"],
                    [str(Path(SKILL) / "scripts/emu.py"), "build/markers.cue", "--out", "work/qa/smoke_markers",
                     "--route", "tools/routes/boot.txt", "--smoke"]):
            if code := subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT).returncode:
                return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
