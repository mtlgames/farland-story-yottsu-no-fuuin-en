"""Text for the voices the Japanese game plays without any (script/voice.json, D16), packed into the event files.

    python -X utf8 tools/spoken.py            # the lines as they will be shown: side, height, label, text

An event file is a row of chunks. Script op 25 plays the next stop: portrait + text + voice, or one voice. In front of a
voice without text go a portrait and a text; the voice, a stop of its own before, gets CHAIN in its second half-word, and
asm/engine.asm (chain_state) plays it together with them. So the scripts stay as they are.

- A speaker who has a portrait somewhere on the disc gets it, on the side it is drawn for, at the other height than the
  portrait it faces. Whoever stood on that side in the original is put back with the next line. The others are named in the text ("Knight: ..."), except where the game hides who speaks (LABEL).
- Voices that follow each other without a stop for something else are shown as one text, as far as one page holds them.
"""
import hashlib
import json
import sys
from functools import cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import boxes_check  # noqa: E402
import english  # noqa: E402
from formats import TREE, eve_parse  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VOICE, FACE, MUSIC, TEXT = 0, 1, 2, 3
CHAIN = 0x4000                          # asm/engine.asm
UPPER, LOWER = 0, 1                     # second half-word of a text; a portrait's is side + 2 * height, side 1 = right

# No portrait on the disc: the name in front of the text. Shopkeepers stand on the map alone, and the voice of ST20A is not
# meant to be known yet: the portrait follows later in that scene.
LABEL = {"黒騎士": "Black Knight", "騎士": "Knight", "雪の精霊": "Snow Spirit", "イマイラ": "Imaira", "店の人": "", "ディヴァ": ""}
UNKNOWN = {"ST24E": "???"}              # Imaira speaks out of nowhere and only gives the name in the last line


@cache
def lines():
    """{event file: {number of the voice: entry}}"""
    out = {}
    for e in json.loads((ROOT / "script/voice.json").read_text(encoding="utf-8")):
        out.setdefault(e["file"], {})[e["voice"]] = e
    return out


@cache
def portraits():
    """{speaker: (side, portrait chunk)}: the first on the disc for each."""
    names, out = json.loads((ROOT / "script/faces.json").read_text(encoding="utf-8")), {}
    for path in sorted((TREE / "EVE").glob("*.EVE")):
        for kind, sub, data, _ in eve_parse(path.read_bytes()):
            if kind == FACE:
                out.setdefault(names[hashlib.sha1(data).hexdigest()[:8]], (sub & 1, data))
    return out


def label(e):
    if e["speaker"] in LABEL:
        name = UNKNOWN.get(e["file"], LABEL[e["speaker"]]) if e["speaker"] == "イマイラ" else LABEL[e["speaker"]]
        return f"{name}: " if name else ""
    if e["speaker"] not in portraits():
        raise ValueError(f"{e['id']}: {e['speaker']} has no portrait: add a name to LABEL")
    return ""


def fits(text):
    """One page of the dialogue box holds it."""
    box = boxes_check.boxes()["event_lower"]
    return "[c]" not in text and not boxes_check.problems({"id": "", "box": "event_lower", "en": text}, box)


def joined(entries):
    """[[entries shown as one text]] of voices that follow each other."""
    out = []
    for e in entries:
        if out and out[-1][0]["speaker"] == e["speaker"] and fits(label(e) + " ".join(x["en"] for x in (*out[-1], e))):
            out[-1].append(e)
        else:
            out.append([e])
    return out


def add(name, chunks):
    """(chunks of EVE/<name>.EVE with the added texts, [(entries, side or None, height, text)])"""
    known, out, shown, heights = lines().get(name, {}), [], [], {}
    voice, first = 0, {}
    runs, last = [], None               # voices without text, those next to each other together
    for i, (kind, *_) in enumerate(chunks):
        if kind == VOICE:
            voice += 1
            if voice in known:
                runs = runs if last == i - 1 else [*runs, []]
                runs[-1].append(known[voice])
                last = i
    if missing := set(known) - {e["voice"] for r in runs for e in r}:
        raise ValueError(f"{name}: no voice number {missing}")
    for run in runs:
        for group in joined(run):
            first[group[0]["voice"]] = group
    voice = 0
    was, now = {}, {}                   # {side: portrait}: in the original, and with the added lines
    for kind, sub, data, pad in chunks:
        if kind in (FACE, TEXT):        # an added speaker took somebody's side: put that portrait back
            for side in was:
                if now[side] != was[side] and not (kind == FACE and sub & 1 == side):
                    now[side] = was[side]
                    heights[side] = was[side][0] >> 1
                    out.append((FACE, *was[side], b""))
        if kind == FACE:
            was[sub & 1] = now[sub & 1] = sub, data
            heights[sub & 1] = sub >> 1
        voice += kind == VOICE
        if kind == VOICE and voice in first:
            group = first[voice]
            side, face = portraits().get(group[0]["speaker"], (None, None)) if group[0]["speaker"] not in LABEL else (None, None)
            if side is None:            # no portrait: where the last one is not
                height = LOWER if UPPER in heights.values() or not heights else UPPER
            else:
                height = {UPPER: LOWER, LOWER: UPPER}[heights.get(1 - side, LOWER)]
                heights[side] = height
                now[side] = side + 2 * height, face
                out.append((FACE, side + 2 * height, face, b""))
            text = label(group[0]) + " ".join(e["en"] for e in group)
            out.append((TEXT, height, english.encode(boxes_check.flow(text, "event_lower")) + b"\0", b""))
            shown.append((group, side, height, text))
            sub |= CHAIN
        out.append((kind, sub, data, pad))
    return out, shown


def problems():
    """What is wrong with the lines as shown (label included)."""
    out, box = [], boxes_check.boxes()["event_lower"]
    for name in lines():
        for group, _, _, text in add(name, eve_parse((TREE / f"EVE/{name}.EVE").read_bytes()))[1]:
            out += boxes_check.problems({"id": group[0]["id"], "box": "event_lower", "en": text}, box)
    return out


def main():
    for name in lines():
        print(f"# {name}")
        for group, side, height, text in add(name, eve_parse((TREE / f"EVE/{name}.EVE").read_bytes()))[1]:
            where = f"{('left', 'right')[side] if side is not None else '-'} {('upper', 'lower')[height]}"
            voices = "-".join(str(e["voice"]) for e in (group[0], group[-1])[:len(group)])
            print(f"  {voices:6s} {where:12s} {text}")
    print("\n".join(problems()) or "all fit")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
