"""The original disc: its ISO 9660 directory, the extracted tree and the game's own file table (docs/re/files.md).

    python -X utf8 tools/disc.py extract      # rom/ -> work/disc/tree + layout.xml with dumpsxiso (once, ~550 MB)
    python -X utf8 tools/disc.py table        # the EXE's file table: address, id, LBA, size, name
"""
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
TABLE, TABLE_END = 0x80099E40, 0x8009AEF0   # {u32 LBA, u32 size} per file; the game never uses file names
SECTOR, DATA_AT = 2352, 24


def track1():
    return next((ROOT / "rom").glob("*Track 1).bin"), None)


def stored_size(name):
    """Bytes of a file as extracted and as the EXE's table counts them (STR and XA: 2336 per sector)."""
    return (TREE / name).stat().st_size


def iso_files(image=None):
    """{path: (LBA, size)} from the directory records of the original, or of a built image."""
    with open(image or track1(), "rb") as f:
        def sector(lba):
            f.seek(lba * SECTOR + DATA_AT)
            return f.read(2048)

        out = {}

        def folder(lba, size, path):
            d, o = b"".join(sector(lba + i) for i in range((size + 2047) // 2048)), 0
            while o < len(d):
                n = d[o]
                if not n:
                    o = (o // 2048 + 1) * 2048
                    continue
                at, length = struct.unpack_from("<I", d, o + 2)[0], struct.unpack_from("<I", d, o + 10)[0]
                name = d[o + 33:o + 33 + d[o + 32]]
                if name not in (b"\0", b"\1"):
                    if d[o + 25] & 2:
                        folder(at, length, path + name.decode() + "/")
                    else:
                        out[path + name.decode().split(";")[0]] = (at, length)
                o += n

        root = sector(16)[156:190]
        folder(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0], "")
    return out


def file_table():
    """[(address, LBA, size, name or None)] for every used entry of the EXE's table."""
    from exeasm import word
    names = {lba: name for name, (lba, _) in iso_files().items()}
    rows = [(a, word(a), word(a + 4)) for a in range(TABLE, TABLE_END, 8)]
    return [(a, lba, size, names.get(lba)) for a, lba, size in rows if lba]


def extract():
    if (TREE / "SLPS_007.97").is_file():
        return
    exe = next((ROOT / "tools/mkpsxiso").rglob("dumpsxiso.exe"))
    TREE.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([exe, "-x", "tree", "-s", "layout.xml", next((ROOT / "rom").glob("*.cue"))],
                   cwd=TREE.parent, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    extract()
    if sys.argv[1:] == ["table"]:
        for a, lba, size, name in file_table():
            print(f"{a:08x} {(a - TABLE) // 8:#05x} {lba:6d} {size:9d} {name}")
