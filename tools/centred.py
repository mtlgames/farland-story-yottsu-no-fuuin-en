"""centred.py: do choices stand in the middle of their highlight, and centred lines in the middle of their window? Measured
in the pictures of the tour (work/qa/runs/en), where a few pixels don't show by eye.

    python -X utf8 tools/centred.py [-v]      # -v prints every measurement

Yes / No: the highlight covers the left or the right half of the window, so each word belongs in the middle of its half.
Centred lines: stage titles, "Saving...", "Loading...", "Formatting...", "Not used" (docs/boxes.tsv, centre; the last one computed).
Exit 1 when a word is off by more than TOLERANCE pixels, or one of the texts was not found in any picture.
"""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import english  # noqa: E402
import script  # noqa: E402
import tour  # noqa: E402

TOLERANCE = 3
ROW = 16                                 # line height of the big font
CENTRED = ("Saving...", "Loading...", "Formatting...")
SLOT = "80020df8", 178                   # "Not used" and its window's width: that window still slides when it is logged


def ink(im, x0, x1, y0, y1):
    """First and last column of the letters' white in the rectangle, or None."""
    px = im.load()
    xs = [x for x in range(max(x0, 0), min(x1, im.width)) if any(min(px[x, y]) >= 224 for y in range(y0, min(y1, im.height)))]
    return (xs[0], xs[-1]) if xs else None


def wanted(raw, box):
    """[(what, left edge, right edge, line)]: the spans in whose middle a piece of this text belongs."""
    x, _, w, _ = box
    out = []
    for row, line in enumerate(raw.split(b"\n")):
        text = re.sub(rb"\x1f[^\n]?(?=[A-Z])|/[^/]*/", b"", line).decode("latin-1").strip()     # the log drops a position of 1B
        if re.search(r"Yes\W*No$", text):
            out += [("Yes", x + 1, x + w // 2, row), ("No", x + w // 2, x + w - 1, row)]
        elif text in CENTRED or box == (48, 80, 162, 32) and row == 1 and text:
            out.append((text, x + 1, x + w - 1, row))
    return out


def measure():
    """{(text, window): off by this many pixels, the smallest of all pictures}"""
    from PIL import Image
    found = {}
    for d in sorted((tour.RUNS / "en").iterdir()):
        if not (d / "key").is_file():
            continue
        for pic, _, texts, _ in tour.Run("en", d.name).pages():
            for what, lo, hi, row, box in {(*w, t[3]) for t in texts if t[3][0] != 70 for w in wanted(t[2], t[3])}:
                key = what, box
                hit = ink(Image.open(pic).convert("RGB"), lo, hi, box[1] + ROW * row, box[1] + ROW * row + 15)
                # as wide as the word: not covered by another window, and no white of the map beside it
                if hit and abs(hit[1] - hit[0] + 1 - english.width(what, 0)) <= 2:
                    off = ((hit[0] - lo) - (hi - 1 - hit[1])) / 2
                    if key not in found or abs(off) < abs(found[key][0]):
                        found[key] = off, d.name
    return found


def main():
    found = measure()
    bad = [f"{t!r} in window {b}: {off:+.1f} pixels off the middle ({scene})" for (t, b), (off, scene) in found.items()
           if abs(off) > TOLERANCE]
    windows = {b for t, b in found if t == "Yes"}
    bad += [f"no Yes / No measured in a window {w} pixels wide" for w in (98, 114, 146, 226) if w not in {b[2] for b in windows}]
    bad += [f"never measured: {t}" for t in CENTRED if t not in {k for k, _ in found}]
    lines = [(e["en"], SLOT[1]) for e in script.load()["exe/save.json"] if e["id"] == SLOT[0]]
    lines += [(e["en"], 162) for e in script.load()["exe/stages.json"] if e["en"].startswith("[@")]
    if len(lines) != 26:
        bad.append(f"{len(lines) - 1} of 25 stage titles in the script")
    for text, w in lines:                # white of the map beside a title spoils some pictures: computed as well
        at, word = re.fullmatch(r"\n?\[@(\d+)\](.*)", text).groups()
        off = int(at) + english.width(word, 0) / 2 - w / 2
        if abs(off) > TOLERANCE:
            bad.append(f"{word!r}: computed {off:+.1f} pixels off the middle")
    titles = sum(b == (48, 80, 162, 32) for _, b in found)
    if titles < 20:
        bad.append(f"only {titles} of 25 stage titles measured")
    if "-v" in sys.argv:
        for (t, b), (off, scene) in found.items():
            print(f"{off:+5.1f} {t} {b} {scene}")
    print("\n".join(bad) or f"{len(found)} texts in the middle")
    return bool(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
