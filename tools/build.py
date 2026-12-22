"""build.py: rom/ -> build/farland_en.bin + .cue.

    python -X utf8 tools/build.py               # the English disc
    python -X utf8 tools/build.py --identity    # no edits: must equal the original, track by track

Checks the dump against rom.sha1, unpacks it (tools/disc.py), and packs the tree again with mkpsxiso. A changed file
that still fits its sectors stays where it was. One that needs more moves behind the last file of the data track and
leaves zeroed sectors at its old place, so no other file changes its LBA: the patch stays small and savestates stay
valid. The game reads files by LBA from a table in the EXE (docs/re/files.md); every row of a changed file is rewritten.
"""
import argparse
import hashlib
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import check_rom
import disc

ROOT = Path(__file__).resolve().parents[1]
EXE, EXE_BASE = "SLPS_007.97", 0x8000F800      # file offset = address - EXE_BASE
XA = (".STR", ".XA")                           # stored as 2336-byte sectors
MAX_SECTORS = 74 * 60 * 75 - 150               # a 74-minute disc


def sectors(name, size):
    unit = 2336 if name.endswith(XA) else 2048
    return (size + unit - 1) // unit


def patch_table(exe, rows):
    """exe with every file-table row {old LBA: (new LBA, new size)} rewritten; returns (exe, LBAs that had a row)."""
    exe, hit = bytearray(exe), set()
    for o in range(disc.TABLE - EXE_BASE, disc.TABLE_END - EXE_BASE, 8):
        lba = struct.unpack_from("<I", exe, o)[0]
        if lba in rows:
            struct.pack_into("<II", exe, o, *rows[lba])
            hit.add(lba)
    return bytes(exe), hit


def plan(changes):
    """{name: (new LBA, moved?)} for the changed files; moved ones go one after another behind the last file."""
    iso = disc.iso_files()
    unknown = [n for n in changes if n not in iso or n.startswith("DA/")]
    if unknown:
        sys.exit(f"not a data file of the disc: {unknown}")
    end = max(lba + sectors(n, disc.stored_size(n)) for n, (lba, _) in iso.items() if not n.startswith("DA/"))
    out = {}
    for name in sorted(changes):
        lba = iso[name][0]
        if sectors(name, len(changes[name])) > sectors(name, disc.stored_size(name)):
            out[name] = end, True
            end += sectors(name, len(changes[name]))
        else:
            out[name] = lba, False
    return out


def write_layout(changes, places, folder):
    """The mkpsxiso project for this build, in folder/layout.xml; changed files are written to folder/files/."""
    project = ET.parse(disc.TREE.parent / "layout.xml").getroot()
    up = "../" * len(folder.relative_to(ROOT).parts) + disc.TREE.parent.relative_to(ROOT).as_posix() + "/"
    for el in project.iter():
        for key in ("source", "file"):
            if key in el.attrib:
                el.set(key, up + el.get(key))
    tree = project.find("track/directory_tree")
    spots = {}                                  # name -> (parent element, element)
    for el in tree:
        if el.tag == "file":
            spots[el.get("name")] = tree, el
        for sub in el.findall("file"):
            spots[f"{el.get('name')}/{sub.get('name')}"] = el, sub
    # The track ends with 150 empty sectors, then the audio folder: take both off, add the moved files, put them back.
    *_, movies, audio = tree
    tail = movies.findall("dummy")
    if (movies.get("name"), audio.get("name")) != ("STR", "DA") or not tail:
        sys.exit("layout.xml doesn't end with STR, its empty sectors and DA: extract the disc again")
    tree.remove(audio)
    for d in tail:
        movies.remove(d)
    moved = []
    for name in sorted(changes):
        parent, el = spots[name]
        path = folder / "files" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(changes[name])
        el.set("source", f"files/{name}")
        old, new = (sectors(name, n) for n in (disc.stored_size(name), len(changes[name])))
        here = list(parent).index(el)
        if places[name][1]:
            parent[here] = ET.Element("dummy", sectors=str(old), type="0")
            if parent is not tree:
                box = ET.Element("dir", name=parent.get("name"))
                box.append(el)
                el = box
            moved.append(el)
        elif old > new:
            parent.insert(here + 1, ET.Element("dummy", sectors=str(old - new), type="0"))
    tree.extend([*moved, *tail, audio])
    ET.ElementTree(project).write(folder / "layout.xml", encoding="utf-8")


def build(changes, name):
    """Pack the disc with {path on disc: new bytes}; returns the .bin. The EXE may be among the changes."""
    check_rom.check()
    disc.extract()
    folder, out = ROOT / "work/build" / name, ROOT / "build"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    out.mkdir(exist_ok=True)
    changes = {n: b for n, b in changes.items() if b != (disc.TREE / n).read_bytes()}
    iso, places = disc.iso_files(), plan(changes)
    rows = {iso[n][0]: (lba, len(changes[n])) for n, (lba, _) in places.items() if n != EXE}
    if rows:
        exe, hit = patch_table(changes.get(EXE, (disc.TREE / EXE).read_bytes()), rows)
        lost = [n for n, (_, moved) in places.items() if moved and n not in (EXE, "SYSTEM.CNF") and iso[n][0] not in hit]
        if lost:
            sys.exit(f"moved, but the game's file table has no row for it: {lost}")
        changes[EXE] = exe
        places = plan(changes)
    write_layout(changes, places, folder)
    image = out / f"{name}.bin"
    tool = next((ROOT / "tools/mkpsxiso").rglob("mkpsxiso.exe"))
    r = subprocess.run([tool, "-y", "-o", image, "-c", image.with_suffix(".cue"), folder / "layout.xml"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not image.is_file():
        sys.exit(f"mkpsxiso failed ({r.returncode}):\n{r.stdout[-3000:]}{r.stderr[-3000:]}")
    got = disc.iso_files(image)
    for n, (lba, _) in iso.items():
        want = places[n][0] if n in places else lba
        if not n.startswith("DA/") and got[n][0] != want:
            sys.exit(f"{n}: packed at LBA {got[n][0]}, the file table says {want}")
    if image.stat().st_size // disc.SECTOR > MAX_SECTORS:
        sys.exit("the image no longer fits a 74-minute disc")
    return image


def track_hashes(image, sizes):
    """SHA-1 of consecutive pieces of the image, plus anything left over after them."""
    out = []
    with open(image, "rb") as f:
        for size in sizes:
            h = hashlib.sha1()
            while size and (b := f.read(min(size, 1 << 20))):
                h.update(b)
                size -= len(b)
            out.append(h.hexdigest())
        if f.read(1):
            out.append("extra data")
    return out


def differs_from_original(image):
    """The original tracks (file names) the image doesn't reproduce; [] = byte-identical."""
    listed = [ln.split(None, 1) for ln in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()]
    want = {n.strip().lstrip("*"): h for h, n in (x for x in listed if len(x) == 2 and x[1].strip().endswith(".bin"))}
    tracks = sorted(want)
    got = track_hashes(image, [(ROOT / t).stat().st_size for t in tracks])
    return [t for t, h in zip(tracks, got) if h != want[t]] + got[len(tracks):]


def english(markers=False):
    """{path on disc: bytes} of every file with text or redrawn graphics, English where script/ has it.
    markers: ids for the strings without English, and the original graphics."""
    disc.extract()                      # script reads the EXE when it is imported
    import script
    rows = script.load()
    if markers:
        from markers import fill_script
        fill_script(rows)
        return script.game_files(rows)
    import gfx
    out = script.game_files(rows)
    return out | gfx.files(out[EXE])


def grown():
    """Every file the table lists, movies and streamed music aside, one zeroed sector longer than it was."""
    out = {}
    for _, _, _, name in disc.file_table():
        if not name.endswith(XA):
            data = (disc.TREE / name).read_bytes()
            out[name] = data + bytes(-len(data) % 2048 + 2048)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="pack without edits and compare with the original")
    ap.add_argument("--moved", action="store_true", help="test disc build/moved.cue: every file but the movies and "
                    "streamed music grown and moved, to prove the game finds files only through its table")
    ap.add_argument("--markers", action="store_true", help="test disc build/markers.cue: every string without English "
                    "shows its id and fills its box (tools/markers.py)")
    a = ap.parse_args()
    if a.markers:
        print(build(english(markers=True), "markers").relative_to(ROOT).as_posix())
        return 0
    if a.moved:
        print(build(grown(), "moved").relative_to(ROOT).as_posix())
        return 0
    if a.identity:
        image = build({}, "identity")
        bad = differs_from_original(image)
        print(f"DIFFERENT: {bad}" if bad else f"identical: {image.relative_to(ROOT).as_posix()} equals all original tracks")
        return 1 if bad else 0
    image = build(english(), "farland_en")
    with open(image, "rb") as f:
        print(f"{image.relative_to(ROOT).as_posix()} sha1 {hashlib.file_digest(f, 'sha1').hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
