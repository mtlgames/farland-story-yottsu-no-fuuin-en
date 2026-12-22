"""translated.py: is the translation complete and reviewed? (the check of phase 6 in docs/status.json)

    python -X utf8 tools/translated.py      # exit 0 only when all of it holds

- every Japanese line has English that passes the lint (tools/batches.py lint) and fits its box (tools/boxes_check.py)
- every chapter of docs/synopsis.md, as the script is now, has a story-pass verdict ok or fixed (work/qa/story/, not in git)
- every row of the graphics survey (docs/re/graphics.md) says done
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

STORY = "work/qa/story"
GATE = str(Path(SKILL) / "scripts/qa_gate.py")


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def story():
    """The chapters are written anew, so a line changed since its chapter's verdict makes that verdict void."""
    code, out = run("tools/batches.py", "chapters")
    if code:
        return code, out
    code, out = run(GATE, "init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt")
    return (code, out) if code else run(GATE, "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts")


def graphics():
    rows = re.findall(r"^\| (G\d+) \|(.*)\|$", (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8"), re.M)
    left = [n for n, rest in rows if "done" not in rest.rsplit("|", 1)[-1]]
    return (1, f"not redrawn: {left or 'no rows found'}") if left or not rows else (0, f"{len(rows)} rows done")


def main():
    jobs = {"lint": lambda: run("tools/batches.py", "lint"), "boxes": lambda: run("tools/boxes_check.py"), "story pass": story,
            "graphics": graphics}
    bad = 0
    with ThreadPoolExecutor(len(jobs)) as pool:
        for name, (code, out) in zip(jobs, pool.map(lambda f: f(), jobs.values())):
            print(f"{'FAIL' if code else 'ok  '} {name}: {out if code else out.splitlines()[-1] if out else ''}")
            bad += bool(code)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
