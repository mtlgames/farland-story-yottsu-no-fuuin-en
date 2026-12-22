"""campaign.py: the whole game played in a row by a bot (tools/debug/campaign.lua), New Game to the staff roll.

    python -X utf8 tools/campaign.py run                 # one go, about 10-20 min; states of every stage's first turn in
                                                         # work/qa/campaign/stNN.sstate (starts for the playtesters)
    python -X utf8 tools/campaign.py run --start 10      # go on from the state of stage 10 (after a run that stopped there)
    python -X utf8 tools/campaign.py run --stages 7,12  # only these stages, side by side, from the states of a run
    python -X utf8 tools/campaign.py check               # exit 0 when every stage was won on this very disc, the last one led
                                                         # to the staff roll, and docs/bugs.md has no open line

The tour (tools/tour.py) starts every scene by warp, with the developers' party. This shows what it can't: that each stage
leads to the next, with the party, items and story variables a player has by then.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

CUE, OUT, WON = "build/farland_en.cue", ROOT / "work/qa/campaign", ROOT / "work/qa/campaign/won.json"
LAST = 24


def disc():
    h = hashlib.sha1()
    with open(ROOT / CUE.replace(".cue", ".bin"), "rb") as f:
        while data := f.read(1 << 24):
            h.update(data)
    return h.hexdigest()


def play(folder, *more):
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "emu.txt", "w", encoding="utf-8") as log:
        code = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", CUE, "--out", str(folder), "--script",
                               "tools/debug/campaign.lua", "--shot-every", "600", *more], cwd=ROOT, stdout=log,
                              stderr=log).returncode
    text = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
    stages = [int(n) for n in re.findall(r"^STAGE f\d+ (\d+)", text, re.M)]
    won = [a for a, b in zip(stages, stages[1:]) if b == a + 1]
    if stages and stages[-1] == LAST and re.search(r"^EVENT f\d+ 186$", text, re.M):
        won.append(LAST)
    bad = re.findall(r"^(?:STUCK|BOT_FAIL|GAMEOVER).*", text, re.M)
    return code, won, bad


def run(stages, start=None):
    sha = disc()
    old = json.loads(WON.read_text(encoding="utf-8")) if WON.is_file() else {}
    won = set(old["won"]) if old.get("disc") == sha else set()
    if stages:
        def one(n):
            more = [] if n == LAST else ["--var", f"UNTIL={n + 1}"]
            return play(OUT / f"only{n:02d}", "--state-in", str(OUT / f"st{n:02d}.sstate"), "--var", "RESUME=1", "--frames",
                        "120000", *more)
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(one, stages))
    elif start is not None:
        folder = OUT / f"from{start:02d}"
        results = [play(folder, "--state-in", str(OUT / f"st{start:02d}.sstate"), "--var", "RESUME=1", "--frames", "900000",
                        "--timeout", "5400")]
        for p in folder.glob("st*.sstate"):
            p.replace(OUT / p.name)
    else:
        shutil.rmtree(OUT, ignore_errors=True)
        won, results = set(), [play(OUT, "--frames", "900000", "--timeout", "5400")]
    for _, new, bad in results:
        won |= set(new)
        for ln in bad:
            print(ln)
    WON.write_text(json.dumps({"disc": sha, "won": sorted(won)}), encoding="utf-8")
    return check()


def check():
    if not WON.is_file():
        print("no campaign yet: tools/campaign.py run")
        return 1
    d = json.loads(WON.read_text(encoding="utf-8"))
    problems = [] if d["disc"] == disc() else ["the campaign was played on another build"]
    problems += [f"stage {n} was not won" for n in range(LAST + 1) if n not in d["won"]]
    bugs = ROOT / "docs/bugs.md"
    if not bugs.is_file():
        problems.append("no docs/bugs.md: the playtesters' reports are missing")
    else:
        problems += [f"open in docs/bugs.md: {ln[:150]}" for ln in bugs.read_text(encoding="utf-8").splitlines()
                     if ln.startswith("- [ ]")]
    print("\n".join(problems) or f"stages 0-{LAST} won in a row, up to the staff roll; every line of docs/bugs.md is settled")
    return int(bool(problems))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["run", "check"])
    ap.add_argument("--stages", help="stage numbers, with commas")
    ap.add_argument("--start", type=int, metavar="N", help="go on from the state of stage N, to the end")
    a = ap.parse_args()
    return check() if a.what == "check" else run([int(n) for n in a.stages.split(",")] if a.stages else [], a.start)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
