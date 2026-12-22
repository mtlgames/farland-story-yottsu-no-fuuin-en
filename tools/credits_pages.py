"""Render the staff roll as the game lays it out: script 186 (and its copy in 187) writes MAP8 cells with op 33.

    python -X utf8 tools/credits_pages.py OUTDIR    # one PNG per page (the 32x32-cell map just before each long wait)
"""
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
from exeasm import word  # noqa: E402
from formats import TREE, img_image, picture  # noqa: E402
from scripts_dis import SCRIPTS, Vm, walk  # noqa: E402

SET, FILL, WAIT, SCROLL = 0x33, 0x65, 0x0A, 0x2D


def pages(event):
    """[(scroll x, y, wait frames, {(x, y): cell})]"""
    base, nxt = word(SCRIPTS + 4 * event), word(SCRIPTS + 4 * event + 4)
    rows, ok = walk(Vm(), base, nxt)
    assert ok, f"event {event} does not decode"
    grid, scroll, out = {}, (0, 0), []
    for _, op, a, _ in rows:
        if op == SET:
            grid[a[0], a[1]] = a[2]
        elif op == FILL:
            grid = {}
        elif op == SCROLL:
            scroll = tuple(a)
        elif op == WAIT and a[0] >= 200 and grid:
            out.append((*scroll, a[0], dict(grid)))
    return out


def main(outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    sheet = picture(*img_image((TREE / "MAP/MAP8.IMG").read_bytes()))
    ids = struct.unpack("<2560H", (TREE / "MAP/MAP8.CEL").read_bytes()[4:])
    for event in (186, 187):
        ps = pages(event)
        for n, (sx, sy, wait, grid) in enumerate(ps):
            im = Image.new("RGB", (320, 240))
            for (x, y), c in grid.items():
                for q in range(4):
                    t = ids[c * 4 + q]
                    tile = sheet.crop((t // 32 * 8, t % 32 * 8, t // 32 * 8 + 8, t % 32 * 8 + 8))
                    im.paste(tile, ((x - sx) * 16 + q % 2 * 8, (y - sy) * 16 + q // 2 * 8))
            im.save(out / f"credits_{event}_{n:02d}.png")
        print(f"event {event}: {len(ps)} pages, waits {[p[2] for p in ps]}, scroll {[p[:2] for p in ps]}")


if __name__ == "__main__":
    main(sys.argv[1])
