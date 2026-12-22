"""check.py: the repo's one-command check (the pre-commit hook runs it).

    python -X utf8 tools/check.py [TEST ...]      # e.g. test_build test_lzss: only those, side by side

Runs every tests/test_*.py in its own process, several at once, beside `batches.py lint` and `boxes_check.py` once
those exist. Each job's output is printed only when it fails. Exit 1 on any failure, or when no test ran.
Tests that need the original disc skip themselves when rom/ is missing.
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKERS = max(2, min(6, (os.cpu_count() or 4) // 2))
LINTS = (["tools/batches.py", "lint"], ["tools/boxes_check.py"])


def run(job):
    name, args = job
    t = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return name, r.returncode, time.time() - t, r.stdout + r.stderr


def main():
    only = sys.argv[1:]
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    missing = set(only) - {p.stem for p in tests}
    if missing or not tests:
        print(f"check FAILED: no such test: {sorted(missing) or 'tests/test_*.py'}")
        return 1
    jobs = [(p.stem, ["-m", "unittest", f"tests/{p.name}"]) for p in tests if not only or p.stem in only]
    if not only:
        jobs += [(" ".join(c), c) for c in LINTS if (ROOT / c[0]).is_file()]
    ok = True
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, code, secs, out in pool.map(run, jobs):
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name} ({secs:.1f}s)")
            if code:
                ok = False
                print(out)
    print("check ok" if ok else "check FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
