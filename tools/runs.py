"""Several debug scenes at once, for looking at or to prove that they play to their end: one emulator each.

    python -X utf8 tools/runs.py OUT SCENE:FRAMES:EVERY[:NAME=LUA..] ..   # -> OUT/<scene>/f*.png (every N frames), log.txt
    python -X utf8 tools/runs.py OUT --events [--cue CUE]                 # every event with dialogue, untouched, to its
                                                                          # end; prints the ones that hang; OUT/length.json
    options: --cue build/markers.cue   --hold (press circle on after the scene is reached)

emu.py itself caps how many emulators run at a time. Exit code 1 when a run or a scene failed.
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SKILL  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LONGEST = 30000                         # frames: more than any event takes


def one(a, spec):
    scene, frames, every, *more = spec.split(":")
    out = Path(a.out) / scene
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), a.cue, "--out", str(out), "--script",
           "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--frames", frames, *(["--shot-every", every] if int(every) else [])]
    for v in [*more, *(["HOLD=1"] if a.hold else [])]:
        cmd += ["--var", v]
    if (ROOT / out).is_dir():
        for old in (ROOT / out).glob("*.png"):
            old.unlink()
    code = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace").returncode
    log = (ROOT / out / "log.txt").read_text(encoding="utf-8", errors="replace") if (ROOT / out / "log.txt").exists() else ""
    marks = [ln.strip() for ln in log.splitlines() if re.search("WARP|PLAYED|FAIL|TIMEOUT", ln)]
    return scene, code, marks


def events():
    """Scenes of the events that show dialogue: all but the ones warp.lua calls silent, and the shop greetings."""
    names = re.findall(r"^(ev\d+)\t", (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8"), re.M)
    return [n for n in names if int(n[2:]) <= 176]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("specs", nargs="*")
    ap.add_argument("--events", action="store_true")
    ap.add_argument("--cue", default="build/farland_en.cue")
    ap.add_argument("--hold", action="store_true")
    a = ap.parse_args()
    specs = [f"{n}:{LONGEST}:0:RUNOUT=1" for n in events()] if a.events else a.specs
    bad, length = 0, {}
    with ThreadPoolExecutor(16) as pool:
        for scene, code, marks in pool.map(lambda s: one(a, s), specs):
            if a.events and any("FAIL" in m or "TIMEOUT" in m for m in marks) or a.events and not any("PLAYED" in m for m in marks):
                _, code, marks = one(a, f"{scene}:{LONGEST}:0:RUNOUT=1")         # a busy machine: once more
            end = next((m for m in marks if "PLAYED" in m), "")
            fail = code != 0 or not any(m.startswith("WARP") for m in marks) or any("FAIL" in m for m in marks)
            fail |= a.events and not end
            if end:
                length[scene] = [int(n) for n in re.findall(r"(\d+) (?:frames|lines)", end)]
            if fail or not a.events:
                print(f"{scene}: exit {code}; {'; '.join(marks) or 'scene not reached'}")
            bad += bool(fail)
    if a.events:
        (ROOT / a.out / "length.json").write_text(json.dumps(length), encoding="utf-8")
        print(f"{len(length)} of {len(specs)} events played to their end")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
