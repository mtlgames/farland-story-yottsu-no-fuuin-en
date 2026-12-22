"""qa.py: is the build in build/ looked at from end to end? The check of phase 8.

    python -X utf8 tools/qa.py            # under a minute; exit 0 only when every line says ok
    python -X utf8 tools/qa.py --init     # after tour.py run / sheets / cover: enter the sheets into the gate's manifest

    smoke      the disc boots to the title menu
    tour       every scene was played and every edited save loaded on this very disc, and no line or subtitle is missing
               from the sheets or wiped before its end
    sheets     every sheet has an "ok" or "fixed" from the reviewer (qa_gate.py), and docs/polish.md is ticked
    coverage   every string was shown at least once, or docs/text_unshown.tsv says why it can't be (textcover.py)
    boxes      choices stand under their highlight, centred titles in the middle (tools/centred.py)
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import tour  # noqa: E402
from skill import SKILL  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MANIFEST, VERDICTS = "work/qa/manifest.tsv", "work/qa/verdicts"
GATE = f"{SKILL}/scripts/qa_gate.py"


def call(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def tour_done():
    old = [f"{w} {n}" for w in tour.CUE for n, j in tour.jobs(w).items() if not tour.played(w, n, j)]
    left = tour.TOUR / "problems.txt"
    told = left.read_text(encoding="utf-8").strip() if left.is_file() else "no sheets"
    return bool(old or told), "\n".join([*(f"not played on this disc: {n}" for n in old), told]).strip()


CHECKS = {
    "smoke": lambda: call(f"{SKILL}/scripts/emu.py", tour.CUE["en"], "--out", "work/qa/smoke", "--route",
                          "tools/routes/boot.txt", "--smoke"),
    "tour": tour_done,
    "sheets": lambda: call(GATE, "check", MANIFEST, VERDICTS, "--polish", "docs/polish.md"),
    "coverage": lambda: call(f"{SKILL}/scripts/textcover.py", "work/qa/cover", "build/strings.tsv", "--waive",
                             "docs/text_unshown.tsv"),
    "boxes": lambda: call("tools/centred.py"),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--init", action="store_true")
    a = ap.parse_args()
    if a.init:
        code, text = call(GATE, "init", MANIFEST, "work/qa/tour", "--glob", "*.png", "--build", "build/farland_en.bin")
        print(text[-1500:])
        return code
    tour.program_key("en"), tour.program_key("jp"), tour.event_files()          # once, before the threads
    with ThreadPoolExecutor() as ex:
        results = dict(zip(CHECKS, ex.map(lambda f: f(), CHECKS.values())))
    for name, (code, text) in results.items():
        print(f"{'FAIL' if code else 'ok  '} {name}" + (f"\n{text[-3000:]}" if code else ""))
    return int(any(code for code, _ in results.values()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
