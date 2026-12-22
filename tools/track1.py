"""track1.py: the built disc as a player has it: a patched track 1 beside their own tracks 2-5. (a step of release.py)

    python -X utf8 tools/track1.py            # -> build/player/: track 1 in English, the other tracks, the original .cue;
                                              # exit 0 when it boots to the title menu
    python -X utf8 tools/track1.py --no-boot

build/farland_en.bin holds all five tracks in one file. A patch against it would carry the music, so the patch is made for
track 1 alone. This cuts track 1 off and checks that the rest is the original's four audio tracks, byte for byte.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

NAME = "Farland Story - Yottsu no Fuuin (Japan)"
IMAGE, OUT = ROOT / "build/farland_en.bin", ROOT / "build/player"
TRACK1 = f"build/player/{NAME} (Track 1).bin"
CHUNK = 1 << 24


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-boot", action="store_true")
    a = ap.parse_args()
    audio = [ROOT / f"rom/{NAME} (Track {n}).bin" for n in range(2, 6)]
    size = IMAGE.stat().st_size - sum(p.stat().st_size for p in audio)
    if size <= 0 or size % 2352:
        return f"track 1 would be {size} bytes: not whole sectors"
    OUT.mkdir(parents=True, exist_ok=True)
    with open(IMAGE, "rb") as f:
        with open(ROOT / TRACK1, "wb") as out:
            left = size
            while left:
                data = f.read(min(CHUNK, left))
                out.write(data)
                left -= len(data)
        for p in audio:
            with open(p, "rb") as g:
                while data := g.read(CHUNK):
                    if f.read(len(data)) != data:
                        return f"{IMAGE.name} differs from {p.name}"
    for p in [*audio, ROOT / f"rom/{NAME}.cue"]:
        to = OUT / p.name
        to.unlink(missing_ok=True)
        try:
            os.link(p, to)
        except OSError:
            shutil.copy(p, to)
    print(f"{TRACK1}: {size:,} bytes; tracks 2-5 are the original's")
    if a.no_boot:
        return 0
    return subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", str(OUT / f"{NAME}.cue"), "--out",
                           "work/qa/smoke_player", "--route", "tools/routes/boot.txt", "--smoke"], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
