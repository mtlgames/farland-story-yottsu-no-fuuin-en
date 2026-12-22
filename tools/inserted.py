"""inserted.py: is everything on the disc, and nothing else? (the check of phase 7 in docs/status.json)

    python -X utf8 tools/inserted.py      # exit 0 only when all of it holds; about a minute

- the disc builds from script/ and gfx/, and differs from the original only where it may (tools/limits.py)
- it boots to the title menu (emu.py --smoke)
- tools/check.py: every test (engine, graphics, spoken lines, subtitles), the text lint and the box widths
- no subtitle is too fast to read (tools/subtitles.py)
- every point of docs/polish.md is ticked
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

IMAGE = "build/farland_en"


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def smoke():
    return run(str(Path(SKILL) / "scripts/emu.py"), f"{IMAGE}.cue", "--out", "work/qa/smoke", "--route",
               "tools/routes/boot.txt", "--smoke")


def speed():
    code, out = run("tools/subtitles.py")
    slow = [ln for ln in out.splitlines() if "letters a second" in ln]
    return code or len(slow), "\n".join(slow) if slow else out


def polish():
    lines = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    left, done = ([ln for ln in lines if ln.startswith(mark)] for mark in ("- [ ]", "- [x]"))
    return len(left) or not done, "\n".join(left) or f"{len(done)} points ticked"


def main():
    code, out = run("tools/build.py")
    print(f"{'FAIL' if code else 'ok  '} build: {out if code else out.splitlines()[-1]}", flush=True)
    if code:
        return 1
    jobs = {"limits": lambda: run("tools/limits.py", f"{IMAGE}.bin"), "smoke": smoke, "tests": lambda: run("tools/check.py"),
            "subtitle speed": speed, "polish": polish}
    bad = 0
    with ThreadPoolExecutor(len(jobs)) as pool:
        for name, (code, out) in zip(jobs, pool.map(lambda f: f(), jobs.values())):
            print(f"{'FAIL' if code else 'ok  '} {name}: {out if code else out.splitlines()[-1] if out else ''}", flush=True)
            bad += bool(code)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
