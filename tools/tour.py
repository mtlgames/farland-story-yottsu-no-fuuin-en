"""tour.py: every screen with text, English beside the original, as sheets for the visual review (phase 8).

    python -X utf8 tools/tour.py run [--jp] [--only REGEX]    # play the scenes: work/qa/runs/<en|jp>/<scene>/ (about 20 min
                                                              # a disc; a scene is skipped while disc and scripts are the same)
    python -X utf8 tools/tour.py sheets                       # runs -> work/qa/tour/*.png; fails when a line was never shown
    python -X utf8 tools/tour.py cover                        # runs -> work/qa/cover, build/strings.tsv for textcover.py

Scenes: every dialogue event to its end, every movie (English disc only), every scene of tools/debug/scenes.tsv with
text, and stress cases (names x_*: top numbers, the widest names in every list). tools/debug/pages.lua takes the pictures: one
per page of text, when it is complete. A page that shows the same strings as one before it is left out.
In a sheet: English at double size, the original at single size to its right, and for dialogue the text that should
stand there.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CUE = {"en": "build/farland_en.cue", "jp": "rom/Farland Story - Yottsu no Fuuin (Japan).cue"}
RUNS, TOUR, COVER = ROOT / "work/qa/runs", ROOT / "work/qa/tour", ROOT / "work/qa/cover"
PROOF = ["SCENE_FLAG=0x800E7FF0", "SCENE_VAL=1"]
MOVIES = {"movie_op": "SINE01", "movie_prologue": "SINE02", **{f"ev{177 + i}": None for i in range(10)}}
NO_TEXT = {"view", "eve"}
# Stress: pages.lua keeps the party at top numbers with the weapons whose names and texts are the widest
STRESS = ["status", "unit_list", "menu_item", "item_pick", "item_look", "item_sell", "menu_weapon", "weapon_pick",
          "menu_trade", "trade_pick", "shop05_0", "shop_buy2", "shop_buy3", "save_list", "class_change", "chest_gold",
          "fight_hit", "fight_hit_map"]


# Files with lines for other heroes, which one run of the event can't reach: all their lines through the scene 'eve'
BRANCHES = "ST02B ST04C ST04E ST05B ST05C ST05D ST09E ST09J ST11C ST14E ST15D ST15E ST15F ST15G ST17C".split()
# Items of the bag (item_ids), and the strings no scene shows: rare attacks, names of units that never open a window, rare
# messages. The string viewer prints them in a window of the game.
GOODS = [22, 23, 30, 31, 37, 38, 39, 49, 50, 51, 56, 57, 62, 65, 68]
VIEWED = """
atk_BARD_0014 atk_BISHO_0004 atk_BISHO_001c atk_CTHUL_0020 atk_ELEME_0004 atk_ELEME_0018 atk_ELEME_0028 atk_ELEME_003c
atk_FALIY_0004 atk_MEIJI_0054 atk_MEIJI_0068 atk_MEIJI_0084 atk_MEIJI_00a0 atk_PRIES_0004 atk_PRIES_0014 atk_QUEEN_0000
atk_QUEEN_001c atk_SATAN_001c atk_VALKY_0020 atk_WIZAR_0054 atk_WIZAR_0064
800215b0 80021658 80021670 80021b38 80021b54 80020b50 8002102c 80021264 8002126c 80021274 80021284
80023858 8002389c 800238e0 80098584 8009858c 800985e4 8009865c 8009870c 80098774 800987e0 80098854 80098868 800988d0
80098954 80098968 80098970 8001fcb0 8001fd90 8001fdc8 80021508 80021518 80098114 800990e0
atk_CTHUL_0000 atk_SATAN_0000 80021b44
atk_ARIS_0004 atk_BARD_0000 atk_BARD_0020 atk_BKNIG_0004 atk_CTHUL_0034 atk_DEMON_0004 atk_GIRU_0000 atk_GIRU_0014
atk_HARPY_16a4 atk_MAGIC_001c atk_MAGIC_0030 atk_QUEEN_1ce0 atk_SACCU_0004 atk_SATAN_0038 atk_VALKY_0030 atk_WILL_007c
atk_WILL_00c0 atk_YUKIO_0000 atk_YUKIO_0014 80021af8 80021b20 80021b2c
""".split()                          # all attacks and stat lines: which of them a battle shows is chance, and differs by build
SHOTS = 1                            # raise it when a change of pages.lua makes other pictures


@cache
def event_files():
    """({number: name} of the event files, {event: numbers of the files its script opens})"""
    import disc
    names = dict(enumerate(Path(n).stem for *_, n in disc.file_table() if n.startswith("EVE/")))
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/scripts_dis.py"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", check=True)
    opens, event = defaultdict(set), None
    for ln in r.stdout.splitlines():
        if m := re.match(r"== event (\d+) ", ln):
            event = int(m[1])
        elif m := re.match(r"\s+[0-9a-f]{4}: 24 ([0-9a-f]+)", ln):
            opens[event].add(int(m[1], 16))
    return names, opens


@cache
def file_hash(path):
    return hashlib.sha1(path.read_bytes()).hexdigest() if path.is_file() else "original"


@cache
def program_key(which):
    """Everything on the disc that differs from the original, but the event files."""
    import disc
    h = hashlib.sha1((ROOT / "tools/debug/warp.lua").read_bytes() + bytes([SHOTS]))
    if which == "en":
        files = ROOT / "work/build/farland_en/files"
        for p in sorted(files.rglob("*")):
            if p.is_file() and p.suffix != ".EVE":
                data = bytearray(p.read_bytes())
                if p.name.startswith("SLPS"):           # sizes and places of all files: they move with any dialogue line
                    data[disc.TABLE - 0x8000F800:disc.TABLE_END - 0x8000F800] = b""
                h.update(p.name.encode() + data)
    return h.hexdigest()


def run_key(which, name, job):
    """A run counts as long as the program, the graphics and the event files its event opens are the same."""
    names, opens = event_files()
    if m := re.fullmatch(r"ev(\d+)", name):
        eve = [names[i] for i in sorted(opens[int(m[1])])]
    else:
        eve = [name[4:]] if name.startswith("eve_") else []
    if which == "en":
        eve = [file_hash(ROOT / f"work/build/farland_en/files/EVE/{n}.EVE") for n in eve]
    return f"{program_key(which)} {eve} {job}"


@cache
def movie_vars():
    import engine
    return f"MOVIE_VARS=0x{engine.assemble()[1]['movie_vars']:08X}"


@cache
def widest_weapons():
    """Ids of the weapons with the widest name, description and effect (item names stand in one table by id)."""
    import english
    import script
    rows = {e["id"]: e for e in script.load()["exe/items.json"]}
    names = [e for e in rows.values() if e["box"] == "item_name"]
    ids = item_ids()
    order = sorted((e for e in names if ids.get(e["id"], 0) > 31), key=lambda e: -english.width(e["en"], 0))
    return [ids[e["id"]] for e in order[:4]]


@cache
def item_ids():
    """{string id: number of the item or weapon} from the game's table (name pointer at +C of 14-byte rows)."""
    from exeasm import word
    out = {}
    for i in range(1, 140):
        out.setdefault(f"{word(0x800990E4 + 0x14 * i + 0xC):08x}", i)
    return out


def jobs(which):
    """{run: [emu.py arguments]}"""
    import english
    import script
    names = re.findall(r"^([a-z]\w*)\t", (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8"), re.M)
    out = {}
    for n in names:
        if n in NO_TEXT:
            continue
        if n in MOVIES:
            if which == "en":
                frames = {"movie_op": "9000", "ev186": "24000"}.get(n)      # the staff roll follows 186 and never ends
                out[n] = [f"SCENE='{n}'", movie_vars(), *([] if frames else ["RUNOUT=1"])], frames or "30000"
        elif n == "ev004":               # its script starts too late for RUNOUT, which would end at once
            out[n] = [f"SCENE='{n}'"], "9000"
        elif re.fullmatch(r"ev\d+", n):
            if int(n[2:]) <= 176:
                out[n] = [f"SCENE='{n}'", "RUNOUT=1", "VOICES=1"], "30000"
        elif n.startswith("staff"):
            if n == "staff_last":
                out[n] = [f"SCENE='{n}'"], "30000"
        else:
            linger = 1000 if n.startswith(("bat", "fight")) else 200
            out[n] = [f"SCENE='{n}'", "SETTLE=10" if linger > 200 else "SETTLE=20", f"LINGER={linger}", *PROOF], "9000"
    if which == "en":
        out["chest_full"][0].append("AFTER=2")
    names = {n: i for i, n in event_files()[0].items()}
    for n in BRANCHES:
        out[f"eve_{n}"] = ["SCENE='eve'", f"EVE='{names[n]}:{stops(n)}'", "RUNOUT=1"], "60000"
    for card in ("st05", "st23", "stress_low05", "stress_max05", "stress_max23"):       # tools/debug/save.py fixtures
        out[f"load_{card}"] = ["SETTLE=20"], "6000"
    if which == "jp":
        return out
    w =",".join(map(str, widest_weapons()))
    for n in STRESS:
        linger = 1000 if n.startswith("fight") else 200
        out[f"x_{n}"] = [f"SCENE='{n}'", f"STRESS={{w={{{w}}}}}", f"LINGER={linger}", "SETTLE=20", *PROOF], "9000"
    for u in (*range(1, 16), 16, 17):
        out[f"x_status{u:02d}"] = ["SCENE='status'", "STAGE=23", f"STRESS={{w={{{w}}},u={u}}}", "LINGER=200", "SETTLE=20",
                                   *PROOF], "9000"
    arms = [i for i in range(1, 100) if i not in GOODS]         # each weapon under the cursor: name, text, users, effect
    for at in range(0, len(arms), 4):
        w = ",".join(map(str, arms[at:at + 4]))
        out[f"x_arms{arms[at]:02d}"] = ["SCENE='menu_weapon'", f"STRESS={{w={{{w}}},keys={{'down','down','down'}}}}",
                                        "LINGER=260", "SETTLE=20", *PROOF], "9000"
    for i in GOODS:                      # each item looked at, and used on Arc, who is hurt
        out[f"x_look{i:02d}"] = ["SCENE='item_look'", f"STRESS={{item={i}}}", "LINGER=100", "SETTLE=20", *PROOF], "9000"
        out[f"x_use{i:02d}"] = ["SCENE='item_use'", f"STRESS={{item={i},keys={{'circle','circle'}}}}", "LINGER=400",
                                "SETTLE=20", *PROOF], "9000"
    out["x_drop"] = ["SCENE='fight_kill'", f"STRESS={{drop={widest_weapons()[0]}}}", "LINGER=1000", "SETTLE=10", *PROOF], "9000"
    for speed in (0, 60, 120):
        out[f"x_settings{speed:03d}"] = ["SCENE='settings'", f"STRESS={{speed={speed}}}", "LINGER=200", "SETTLE=20", *PROOF], "9000"
    rows = {e["id"]: e["en"] for es in script.load().values() for e in es}
    for at in range(0, len(VIEWED), 20):
        # without the line breaks at the end, which would turn the viewer's page
        view = ",".join("=" + english.encode(rows[i]).rstrip(b"\n").hex() for i in VIEWED[at:at + 20])
        out[f"x_view{at // 20 + 1}"] = ["SCENE='view'", f"VIEW='{view}'", "LINGER=60", "SETTLE=20", *PROOF], "15000"
    w = ",".join(map(str, widest_weapons()))
    out["x_unit_list23"] =["SCENE='unit_list'", "STAGE=23", f"STRESS={{w={{{w}}}}}", "LINGER=200", "SETTLE=20", *PROOF], "9000"
    return out


def stops(name):
    """How often a script can ask an event file for its next line: for its texts, and for each voice behind another (a line
    in two sound files, or one without a text). Asking once too often does no harm."""
    from formats import TREE, eve_parse
    kinds = [c[0] for c in eve_parse((TREE / f"EVE/{name}.EVE").read_bytes())]
    return kinds.count(3) + sum(a == b == 0 for a, b in zip(kinds, kinds[1:]))


def played(which, name, job):
    """There is a run of this scene that still counts."""
    mark = RUNS / which / name / "key"
    return mark.is_file() and mark.read_text(encoding="utf-8") == run_key(which, name, job)


def play(item):
    which, name, (variables, frames) = item
    out = RUNS / which / name
    if played(which, name, item[2]):
        return 0
    if out.is_dir():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    scripts = ["warp.lua", *(["untapped.lua"] if name.startswith("eve_") else []), "pages.lua"]
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), CUE[which], "--out", str(out), "--frames", frames]
    if name.startswith("load_"):
        scripts.append("loaded.lua")
        cmd += ["--sav", f"work/saves/{name[5:]}.mcd", "--route", "tools/routes/load.txt"]
    for s in scripts:
        cmd += ["--script", f"tools/debug/{s}"]
    for v in variables:
        cmd += ["--var", v]
    if name.startswith("staff"):
        cmd += ["--shot-every", "60"]
    code = pool.run_cmd(cmd, str(RUNS / which / f"{name}.log"), 1800)
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace") if (out / "log.txt").is_file() else ""
    fine = code == 0 and re.search("^ON THE MAP" if name.startswith("load_") else "^WARP ", log, re.M) and "TIMEOUT" not in log
    fine = fine and ("RUNOUT=1" not in variables or "PLAYED" in log)
    if fine:
        (out / "key").write_text(run_key(which, name, item[2]), encoding="utf-8")
    print(which, name, "ok" if fine else "FAIL", flush=True)
    return 0 if fine else 1


def run(which, only, workers):
    todo = {n: (which, n, j) for n, j in jobs(which).items() if re.search(only, n)}
    (RUNS / which).mkdir(parents=True, exist_ok=True)
    if which == "en" and (ROOT / "work/build/farland_en/layout.xml").stat().st_mtime > (ROOT / "build/farland_en.bin").stat().st_mtime:
        sys.exit("build/farland_en.bin is older than its files: run tools/build.py")
    program_key(which), event_files()
    done =pool.run_pool(sorted(todo), lambda n: play(todo[n]), workers=workers)
    bad = [n for n, r in done.items() if r != "ok"]
    print(f"{which}: {len(done) - len(bad)} of {len(done)} scenes played" + (f"; failed: {' '.join(bad)}" if bad else ""))
    return bool(bad)


# ---------------------------------------------------------------- reading the runs
def shown_bytes(raw):
    """The bytes as warp.lua logs them: blanks as 20."""
    return raw.replace(b"\x1c", b" ").replace(b"\x1b", b"")


@cache
def lines():
    """[(id, English as shown, Japanese)] of all dialogue, spoken-only lines included, and {bytes: [index]} for each disc."""
    import boxes_check
    import english
    import script
    import spoken
    from formats import TREE, eve_parse
    rows, by = [], {"en": defaultdict(list), "jp": defaultdict(list)}
    for name, entries in script.load().items():
        if not name.startswith("eve/"):
            continue
        for e in entries:
            text = boxes_check.flow(e["en"], "event_lower")
            by["en"][shown_bytes(english.encode(text))].append(len(rows))
            by["jp"][script.encode(e["jp"])].append(len(rows))
            rows.append((e["id"], text, e["jp"]))
    for name in spoken.lines():
        for group, _, _, text in spoken.add(name, eve_parse((TREE / f"EVE/{name}.EVE").read_bytes()))[1]:
            text = boxes_check.flow(text, "event_lower")
            by["en"][shown_bytes(english.encode(text))].append(len(rows))
            rows.append((group[0]["id"], text, ""))
    return rows, by


class Run:
    def __init__(self, which, name):
        self.which, self.dir = which, RUNS / which / name
        self.ok = (self.dir / "key").is_file()
        log = (self.dir / "log.txt").read_text(encoding="utf-8", errors="replace") if self.ok else ""
        self.warp = int(m[1]) if (m := re.search(r"^WARP \S+ frame (\d+)", log, re.M)) else 0
        self.files = {name[4:]}             # event files this run plays
        if name.startswith("eve_"):
            self.warp = 0                   # the scene plays them before it says that it is there
        elif re.fullmatch(r"ev\d+", name):
            self.files = {event_files()[0][i] for i in event_files()[1][int(name[2:])]}
        self.wiped = [int(n) for n in re.findall(r"^CUT (\d+)", log, re.M)]
        self.chunks = defaultdict(dict)     # {event file: {so many chunks loaded: from this frame on}}
        for f, n, frame in re.findall(r"^CHUNK (\d+) (\d+) (\d+)", log, re.M):
            self.chunks[event_files()[0].get(int(f))].setdefault(int(n), int(frame))
        self.tokens = re.findall(r"^TEXT ([0-9a-f]{8})", log, re.M)
        self.texts = []                     # (frame, address, bytes, (x, y, w, h))
        if self.ok:
            for ln in (self.dir / "text.tsv").read_text(encoding="utf-8").splitlines():
                n, a, raw, box, *_ = ln.split("\t")
                self.texts.append((int(n), int(a, 16), bytes.fromhex(raw), tuple(map(int, box.split(",")))))

    def pages(self):
        """[(picture, frame, texts of the page, part)]"""
        out = []
        if not self.ok:
            return out
        for ln in (self.dir / "pages.tsv").read_text(encoding="utf-8").splitlines():
            page, frame, lo, hi, part = map(int, ln.split("\t"))
            row = self.dir / f"p{page:04d}.png", frame, self.texts[lo - 1:hi], part
            if out and out[-1][0] == row[0]:
                out[-1] = row
            else:
                out.append(row)
        return out

    def dialogue(self):
        """{(line index, part): (picture, box)}: the last picture of each page of each line, after the warp."""
        out, last, text = {}, -1, None
        rows, by = lines()
        for pic, frame, texts, part in self.pages():
            if frame <= self.warp or not texts or texts[-1][3][0] != 70:
                continue
            found = by[self.which].get(texts[-1][2])
            if not found:
                out[f"unknown {texts[-1][2][:40]!r}", part] = pic, texts[-1][3]
                continue
            found = [i for i in found if rows[i][0].split("_")[0] in self.files]
            if not found:                   # the stage's own opening, before the event
                continue
            if texts[-1][0] != text:        # a new line; the same words can come twice in a file
                last, text = next((i for i in found if i > last), found[0]), texts[-1][0]
            out[last, part] = pic, texts[-1][3]
        return out

    def cut(self):
        """Lines wiped before their last letter was drawn."""
        rows, by = lines()
        for n in self.wiped:
            frame, _, raw, _ = self.texts[n - 1]
            ours = [rows[i][0] for i in by[self.which].get(raw, []) if rows[i][0].split("_")[0] in self.files]
            if frame > self.warp and ours:
                yield ours[0]


def voices(names):
    """Voices that come later behind their line than in the original, or never: no picture shows that. Only a voice right
    behind a text, which the original starts at once with it."""
    from formats import TREE, eve_parse
    out, count = [], 0

    def delays(run, name, path):
        """{number of the voice: frames behind its text, None = never}, for the lines this run reached."""
        got, found, number = run.chunks[name], {}, 0
        kinds = [c[0] for c in eve_parse(path.read_bytes())]
        for i, kind in enumerate(kinds):
            number += kind == 0
            if kind == 0 and i and kinds[i - 1] == 3 and i in got:
                found[number] = got[i + 1] - got[i] if i + 1 in got else None
        return found

    for name in names:
        en, jp = Run("en", name), Run("jp", name)
        for f in sorted(jp.chunks.keys() & en.files):
            built = ROOT / f"work/build/farland_en/files/EVE/{f}.EVE"
            old = delays(jp, f, TREE / f"EVE/{f}.EVE")
            new = delays(en, f, built if built.is_file() else TREE / f"EVE/{f}.EVE")
            for number, wait in old.items():
                if wait is None or wait > 15:
                    continue
                count += 1
                now = new.get(number)
                if now is None or now > wait + 24:              # the disc may take 20 frames where the files are longer
                    out.append(f"{name} {f}: voice {number} starts {now} frames behind its line, in the original {wait}")
    if not count:
        out.append("no voice measured")
    print(f"voices: {count} start with their line in the original, {len(out)} don't in English")
    return out


def split_pages(text):
    return [p.strip("\n") for p in re.split(r"\[c\]", text)]


# ---------------------------------------------------------------- sheets
def picture(path, zoom, crop=None):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    return im.resize((im.width * zoom, im.height * zoom), Image.Resampling.NEAREST)


def cell(label, en, jp, crop=None, expected=""):
    """One page: English twice as large, right of it the original and the text."""
    from PIL import Image, ImageDraw
    big = picture(en, 2, crop)
    small = picture(jp, 1, crop) if jp else None
    im = Image.new("RGB", (776, big.height + 14), (40, 40, 40))
    draw = ImageDraw.Draw(im)
    draw.text((2, 1), label, fill=(255, 255, 0))
    im.paste(big, (0, 14))
    if small:
        im.paste(small, (516, 14))
    else:
        draw.text((520, 40), "(stress test)" if label.startswith("x_") else "(not shown in the original)", fill=(170, 170, 170))
    y = 14 + (small.height if small else 80) + 2
    if expected:
        draw.multiline_text((518, y), expected, fill=(255, 255, 255), spacing=1)
    return im


def write_sheets(prefix, cells, cols, rows):
    """cells: [(image)] of one size -> <prefix>_NNN.png"""
    from PIL import Image
    n = 0
    for at in range(0, len(cells), cols * rows):
        part = cells[at:at + cols * rows]
        w, h = max(c.width for c in part) + 4, max(c.height for c in part) + 4
        sheet = Image.new("RGB", (w * min(cols, len(part)), h * -(-len(part) // cols)), (0, 0, 0))
        for i, c in enumerate(part):
            sheet.paste(c, (i % cols * w, i // cols * h))
        n += 1
        new = TOUR / f"{prefix}_{n:03d}.png"
        sheet.save(new)
    return n


def dialogue_sheets(names):
    rows, seen, problems = lines()[0], set(), []
    cells = []
    for name in names:
        en, jp = Run("en", name), Run("jp", name)
        pages, twin = en.dialogue(), jp.dialogue() if jp.ok else {}
        problems += [f"{name}: {i} wiped before its last letter" for i in en.cut()]
        for (i, part), (pic, box) in pages.items():
            if isinstance(i, str):
                problems.append(f"{name}: a line the script doesn't have: {i}")
                continue
            if (i, part) in seen:
                continue
            seen.add((i, part))
            ident, text, _ = rows[i]
            want = split_pages(text)
            if want[part - 1:part] == [""]:                 # the original clears the box behind this line, too
                continue
            crop = 0, box[1] - 8, 256, box[1] + 72
            other = twin.get((i, part), (None,))[0]
            shown = re.sub(r"\[[^\]]*\]", "", want[part - 1]) if part <= len(want) else "(no such page)"
            cells.append(cell(f"{name} {ident} page {part} of {len(want)}", pic, other, crop, shown))
    for i, (ident, text, _) in enumerate(rows):
        for part, page in enumerate(split_pages(text), 1):
            if page and (i, part) not in seen:
                problems.append(f"{ident} page {part}: never shown")
    return write_sheets("dialogue", cells, 2, 8), problems


def screen_sheets(names):
    """Full screens. The pages of the two discs are matched by where their windows stand."""
    groups, seen = defaultdict(list), set()
    for name in names:
        en, jp = Run("en", name), Run("jp", name)
        battle = re.match(r"(x_)?(bat|fight)", name)
        a = [p for p in en.pages() if p[2]]
        b = [p for p in jp.pages() if p[2]] if jp.ok else []
        where = [[tuple(t[3][:2] for t in p[2]) for p in x] for x in (a, b)]
        twin = {}
        for tag, i1, i2, j1, j2 in SequenceMatcher(None, *where, autojunk=False).get_opcodes():
            if tag in ("equal", "replace"):
                twin |= {i: j for i, j in zip(range(i1, i2), range(j1, j2))}
        for i, (pic, _, texts, part) in enumerate(a):
            what = tuple((t[2], t[3]) for t in texts) + (part,)
            if what in seen or texts[-1][3][0] == 70:
                continue
            seen.add(what)
            small = name.startswith("bat") and texts[-1][3] == (2, 186, 254, 38)      # class battles: the message window
            groups["message" if small else "battle" if battle else "screen"].append(
                (f"{name} {pic.stem}", pic, b[twin[i]][0] if i in twin else None, *([(0, 176, 256, 234)] if small else [])))
        if not battle:
            groups["screen"].append((f"{name} end", en.dir / "final.png", jp.dir / "final.png" if jp.ok else None))
    return sum(write_sheets(g, [cell(*c) for c in cells], 2, 10 if g == "message" else 3) for g, cells in groups.items())


def movie_sheets():
    import subtitles
    from PIL import Image, ImageDraw
    cells, problems, found = [], [], set()
    known = {(m, subtitles.frame(e["start"])): e for m, rows in subtitles.entries().items() for e in rows}
    for name in MOVIES:
        run_ = Run("en", name)
        pics = sorted(run_.dir.glob("m*.png"))
        starts = {int(p.stem[1:]) for p in pics}
        movie = max({m for m, _ in known}, key=lambda m: len({s for k, s in known if k == m} & starts)) if starts else None
        for p in [*pics, *sorted(run_.dir.glob("c*.png"))]:
            e = known.get((movie, int(p.stem[1:]))) if p.stem[0] == "m" else {"id": "title card", "en": "The Four Seals"}
            if not e:
                problems.append(f"{name} {p.stem}: no such subtitle in {movie}")
                continue
            found.add(e["id"])
            big = picture(p, 2)
            im = Image.new("RGB", (big.width, big.height + 26), (40, 40, 40))
            draw = ImageDraw.Draw(im)
            draw.text((2, 1), f"{name} {e['id']}", fill=(255, 255, 0))
            draw.text((2, 13), e["en"][:84], fill=(255, 255, 255))
            im.paste(big, (0, 26))
            cells.append(im)
    problems += [f"{e['id']}: subtitle never shown" for e in known.values() if e["id"] not in found]
    return write_sheets("movie", cells, 3, 3), problems


def staff_sheets():
    """The staff roll, a picture for each page: the middle one of the shots that show the same letters."""
    from PIL import ImageChops
    out = {}
    for which in ("en", "jp"):
        run_, pages = Run(which, "staff_last"), []          # [letters, shots]
        for p in sorted(run_.dir.glob("f[0-9]*.png")):
            im = picture(p, 1).convert("L")
            top = im.getextrema()[1]
            if int(p.stem[1:]) <= 2000 or top < 255 or im.getpixel((2, 2)):     # fading, or still the map
                continue
            letters = im.point(lambda v, top=top: 255 * (v > top * 0.6))
            other = ImageChops.difference(letters, pages[-1][0]).histogram()[255] if pages else 9999
            if other > letters.histogram()[255] / 2:
                pages.append([letters, [p]])
            else:
                pages[-1][1].append(p)
        out[which] = [shots[len(shots) // 2] for _, shots in pages]
    cells = [cell(f"staff roll {i + 1}", p, out["jp"][i] if i < len(out["jp"]) else None) for i, p in enumerate(out["en"])]
    return write_sheets("staff", cells, 2, 3), len(out["en"]), len(out["jp"])


def sheets():
    names = list(jobs("en"))
    missing = [f"{w} {n}" for w in CUE for n, j in jobs(w).items() if not played(w, n, j)]
    if TOUR.is_dir():
        shutil.rmtree(TOUR)
    TOUR.mkdir(parents=True)
    ev = [n for n in names if re.fullmatch(r"ev\d+|eve_\w+", n) and n not in MOVIES]
    n, problems = dialogue_sheets(ev)
    m, more = movie_sheets()
    k = screen_sheets([x for x in names if x not in ev and x not in MOVIES and not x.startswith("staff")])
    s = staff_sheets()
    problems += more + voices(ev) + [f"not played: {x}" for x in missing]
    print("\n".join(problems))
    (TOUR / "problems.txt").write_text("\n".join(problems), encoding="utf-8")
    print(f"sheets: {n} dialogue, {m} movies, {k} screens, {s[0]} staff roll ({s[1]} pages, original {s[2]}); "
          f"{len(problems)} problems")
    return bool(problems)


# ---------------------------------------------------------------- coverage
def cover():
    """A number for every string with English, and for each run the numbers of the strings it showed."""
    import engine
    import english
    import script
    script_rows = script.load()
    exe, _, _ = script.place_all(script_rows)
    ids, place, content = {}, defaultdict(set), {}
    pool_lo = engine.DIRECT_LO - 0x8000F800
    for name, rows in script_rows.items():
        if name.startswith("eve/"):
            continue
        for e in rows:
            if not e.get("en") or e.get("status") in ("debug", "keep"):
                continue
            for i, text in enumerate([e["en"], *e.get("en_at", {}).values()]):
                key = e["id"] + (f"/{i}" if i else "")
                ids[key] = len(ids) + 1
                raw = english.encode(text)
                content[key] = shown_bytes(raw)
                at = exe.find(raw + b"\0", pool_lo)
                while at >= 0:
                    place[at + 0x8000F800].add(key)
                    at = exe.find(raw + b"\0", at + 1)
                if name.startswith("exe/"):
                    place[int(e["id"], 16)].add(key)
    for ident, _, _ in lines()[0]:
        ids[ident] = len(ids) + 1
    if COVER.is_dir():
        shutil.rmtree(COVER)
    long = {k: v.rstrip(b"\n") for k, v in content.items() if len(v.strip()) >= 4}
    for d in sorted((RUNS / "en").iterdir()):
        if not (d / "key").is_file():
            continue
        r, hit = Run("en", d.name), set()
        for a in [int(t, 16) for t in r.tokens] + [t[1] for t in r.texts]:
            hit |= place.get(a, set())
        for raw in {t[2] for t in r.texts}:
            hit |= {k for k, v in long.items() if v in raw} | {k for k, v in content.items() if v == raw}
        hit |= {lines()[0][i][0] for i, _ in r.dialogue() if not isinstance(i, str)} if d.name.startswith("ev") else set()
        (COVER / d.name).mkdir(parents=True)
        (COVER / d.name / "log.txt").write_text("".join(f"TEXT {ids[k]:x}\n" for k in sorted(hit)), encoding="utf-8")
    table = "".join(f"{k}\t{n:x}\n" for k, n in ids.items())
    for path in (ROOT / "build/strings.tsv", COVER / "strings.tsv"):
        path.write_text(table, encoding="utf-8")
    print(f"{len(ids)} strings; now: textcover.py work/qa/cover build/strings.tsv --waive docs/text_unshown.tsv")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("run", "sheets", "cover", "jobs"))
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--only", default=".", metavar="REGEX")
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    if a.what == "run":
        return run("jp" if a.jp else "en", a.only, a.jobs)
    if a.what == "jobs":
        print(json.dumps({n: j for n, j in jobs("en").items() if re.search(a.only, n)}, indent=0))
        return 0
    return {"sheets": sheets, "cover": cover}[a.what]()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
