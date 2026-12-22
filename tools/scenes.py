"""scenes.py: prove the debug tool. Regenerate the savestate and proof shot of every scene in tools/debug/scenes.tsv,
each from its own cold boot, and boot-check the edited saves in work/saves/.

    python -X utf8 tools/scenes.py [--rom CUE] [--jobs N] [--only REGEX] [--fresh]

Wraps the skill's scene_states.py. Exit 0 only when every scene and every save passes. A scene is skipped when its
state was made by the same disc, warp.lua and scenes.tsv row (work/states/keys.json); --fresh makes them all again.
Misses get one more run, since an emulator now and then fails to start on a busy machine. The saves are written by
tools/debug/save.py; when work/saves/ is empty, it makes them first.
"""
import argparse
import glob
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
WARP, SCENES = ROOT / "tools/debug/warp.lua", ROOT / "tools/debug/scenes.tsv"
JP = "rom/Farland Story - Yottsu no Fuuin (Japan).cue"
# title menu: start twice, "continue", then the first save slot, "yes"
LOAD = (ROOT / "tools/routes/load.txt")


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=JP)
    ap.add_argument("--out", default="work/states")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--only", help="regex on scene names: a partial run, for work on warp.lua")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    rom, out = ROOT / a.rom, ROOT / a.out
    track = rom.parent / re.search(r'FILE "([^"]+)"', rom.read_text(encoding="utf-8")).group(1)
    base = sha1(track) + sha1(WARP)
    rows = [ln.split("#")[0].strip() for ln in SCENES.read_text(encoding="utf-8").splitlines()]
    rows = [ln for ln in rows if ln and (not a.only or re.search(a.only, ln.split()[0]))]
    want = {ln.split()[0]: hashlib.sha1((base + ln).encode()).hexdigest() for ln in rows}
    out.mkdir(parents=True, exist_ok=True)
    keyfile = out / "keys.json"
    keys = {} if a.fresh or not keyfile.exists() else json.loads(keyfile.read_text())
    for name, key in want.items():
        if keys.get(name) != key:
            for old in glob.glob(f"{glob.escape(str(out / name))}.*"):
                Path(old).unlink()
    todo = out / "_scenes.tsv"
    todo.write_text("\n".join(rows) + "\n", encoding="utf-8")
    saves = ROOT / "work/saves"
    if not list(saves.glob("*.mcd")):
        subprocess.run([sys.executable, "-X", "utf8", "tools/debug/save.py", "fixtures"], cwd=ROOT, check=True)
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/scene_states.py"), "regen", str(todo),
           "--rom", str(rom), "--warp", str(WARP), "--out", str(out), "--jobs", str(a.jobs), "--frames", "9000",
           "--resume"]
    if not a.only:
        route = ";".join(ln.split("#")[0].strip() for ln in LOAD.read_text(encoding="utf-8").splitlines()
                         if ln.split("#")[0].strip())
        cmd += ["--sav-cases", str(saves / "*.mcd"), "--sav-route", route, "--sav-flag", "800E7FF1=01"]
    code = 1
    for _ in range(2):
        code = subprocess.run(cmd, cwd=ROOT).returncode
        states = {p.stem for p in out.glob("*") if p.is_file() and p.suffix not in (".png", ".json", ".tsv")}
        keys = {**keys, **{n: k for n, k in want.items() if n in states}}
        keyfile.write_text(json.dumps(keys, indent=0))
        if code == 0:
            break
    return code


if __name__ == "__main__":
    sys.exit(main())
