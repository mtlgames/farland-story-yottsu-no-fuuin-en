"""review.py: independent reviews by the review agent (D7), several at once.

    python -X utf8 tools/review.py batches [b001 ..]    # work/review/<batch>.txt (batches.py pairs) -> work/review/<batch>.md
    python -X utf8 tools/review.py story [CHAPTER ..]   # chapters without a current verdict -> work/qa/story/reports/<chapter>.md,
                                                        # its verdict file, and the Minors in docs/polish.md

A report that is newer than its input is kept. Briefs: docs/reviewer-brief.md, docs/story-reviewer-brief.md.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

AGENT = "claude:claude-opus-5-6:high"
AT_ONCE = 4
STORY = ROOT / "work/qa/story"


def ask(brief, given, report):
    if report.is_file() and report.stat().st_mtime > given.stat().st_mtime:
        return 0
    report.parent.mkdir(parents=True, exist_ok=True)
    prompt = (f"{(ROOT / brief).read_text(encoding='utf-8')}\n\n## Dispatch\nRepo root: {ROOT.as_posix()}\n"
              f"Review this file, all of it: {given.relative_to(ROOT).as_posix()}\nYour last message is the report, in the form above.\n")
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT, "--out", str(report)],
                       input=prompt, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"{given.stem}: {'report in ' + report.relative_to(ROOT).as_posix() if r.returncode == 0 else 'FAILED ' + r.stderr[-400:]}",
          flush=True)
    return r.returncode


def gate(*args):
    return subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), *args], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("batches", "story"):
        sys.exit(__doc__)
    which = sys.argv[2:]
    if sys.argv[1] == "batches":
        given = [ROOT / f"work/review/{b}.txt" for b in which] or sorted((ROOT / "work/review").glob("b[0-9]*.txt"))
        with ThreadPoolExecutor(AT_ONCE) as pool:
            return max(pool.map(lambda p: ask("docs/reviewer-brief.md", p, p.with_suffix(".md")), given), default=1)
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "chapters"], cwd=ROOT, check=True)
    r = gate("init", "work/qa/story/manifest.tsv", "work/qa/story/chapters", "--glob", "*.txt")
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    listed = gate("todo", "work/qa/story/manifest.tsv", "work/qa/story/verdicts", "--size", "1").stdout
    given = [p for p in sorted((STORY / "chapters").glob("*.txt")) if (p.stem in which if which else p.stem in listed)]
    with ThreadPoolExecutor(AT_ONCE) as pool:
        codes = list(pool.map(lambda p: ask("docs/story-reviewer-brief.md", p, STORY / f"reports/{p.stem}.md"), given))
    for p, code in zip(given, codes):
        if not code:
            r = gate("verdict", f"work/qa/story/reports/{p.stem}.md", f"work/qa/story/verdicts/{p.stem}.tsv", "--polish", "docs/polish.md")
            print(p.stem, (r.stdout + r.stderr).strip()[-300:])
            codes.append(r.returncode if r.returncode > 1 else 0)
    return max(codes, default=0)


if __name__ == "__main__":
    sys.exit(main())
