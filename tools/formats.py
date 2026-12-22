"""The game's file formats: LZSS, EVE event container, and the image files. Notes: docs/re/files.md.

    python -X utf8 tools/formats.py sweep OUTDIR    # render every image on the disc to PNG (graphics survey)

Library: lz_dec, eve_parse / eve_build, sp3_images, img_image, spt_images.
"""
import hashlib
import struct
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parent.parent / "work/disc/tree"
A4 = lambda n: (n + 3) & ~3


def lz_dec(b, o=0, limit=1 << 20):
    """(data, end offset). u24 unpacked size, u8 0 or 1 (the game skips it), then flag bytes LSB first: 1 = literal, 0 = 10-bit window
    position + 4-bit (length - 3) into a 1 KB zero-filled ring written from 0x3EE (exe 0x8005A61C)."""
    size = b[o] | b[o + 1] << 8 | b[o + 2] << 16
    if b[o + 3] > 1 or not 0 < size <= limit:
        raise ValueError(f"no LZ header at {o:#x}")
    o += 4
    ring, r, out, flags = bytearray(1024), 0x3EE, bytearray(), 0
    while len(out) < size:
        flags >>= 1
        if not flags & 0x100:
            flags = b[o] | 0xFF00
            o += 1
        if flags & 1:
            out.append(b[o])
            ring[r] = b[o]
            r = r + 1 & 0x3FF
            o += 1
        else:
            pos, n = b[o] | (b[o + 1] & 0xF0) << 4, (b[o + 1] & 0xF) + 3
            o += 2
            for i in range(n):
                c = ring[pos + i & 0x3FF]
                out.append(c)
                ring[r] = c
                r = r + 1 & 0x3FF
    if len(out) != size:
        raise ValueError(f"LZ overran its size: {len(out):#x} > {size:#x}")
    return bytes(out), o


def eve_parse(b):
    """[(type, sub, data, pad)]: u32 count, then {u16 type, u16 sub, u32 size, data, pad to 4}."""
    n, o, out = struct.unpack_from("<I", b)[0], 4, []
    for _ in range(n):
        t, s, z = struct.unpack_from("<HHI", b, o)
        end = o + 8 + z
        out.append((t, s, b[o + 8:end], b[end:A4(end)]))
        o = A4(end)
    if o != len(b):
        raise ValueError(f"EVE ends at {o:#x}, file is {len(b):#x}")
    return out


def eve_build(chunks):
    out = bytearray(struct.pack("<I", len(chunks)))
    for t, s, d, pad in chunks:
        out += struct.pack("<HHI", t, s, len(d)) + d
        out += pad if len(pad) == A4(len(out)) - len(out) else bytes(A4(len(out)) - len(out))
    return bytes(out)


def _pal(b, o, n):
    out = []
    for i in range(n):
        c = struct.unpack_from("<H", b, o + i * 2)[0]
        out.append((c & 31, c >> 5 & 31, c >> 10 & 31))
    return [tuple(x * 255 // 31 for x in c) for c in out]


def img_image(b, o=0):
    """MAP*.IMG and EVE type-1 chunks: u32 0, u16 width in VRAM words, u16 height, 256 colours, LZ (8bpp)."""
    w, h = struct.unpack_from("<HH", b, o + 4)
    return w * 2, h, 8, _pal(b, o + 8, 256), lz_dec(b, o + 0x208)[0]


def sp3_images(b):
    """SP3: u32 sprite-table offset, u32 image offset; there s16 n16, u16 n256, the CLUTs, u16 count, then
    {u16 tpage, u8 x, y, w (VRAM words), h (0 = 256), LZ}. Returns (cluts16, cluts256, [(page, x, y, w, h, data)])."""
    o = struct.unpack_from("<I", b, 4)[0]
    n4, n8 = struct.unpack_from("<HH", b, o)
    o += 4
    c4 = [_pal(b, o + i * 32, 16) for i in range(n4)]
    o += n4 * 32
    c8 = [_pal(b, o + i * 512, 256) for i in range(n8)]
    o += n8 * 512
    n, o, out = struct.unpack_from("<H", b, o)[0], o + 2, []
    for _ in range(n):
        page, x, y, w, h = struct.unpack_from("<HBBBB", b, o)
        d, o = lz_dec(b, o + 6)
        out.append((page, x, y, w, h or 256, d))
    return c4, c8, out


def spt_images(b):
    """SPT/DAT/PAC sheets, found by content: u8 height + an LZ block of exactly height * 248 bytes (exe 0x800648FC)."""
    out, o = [], 0
    while o < len(b) - 8:
        h = b[o]
        if h and b[o + 4] < 2 and b[o + 1] | b[o + 2] << 8 | b[o + 3] << 16 == h * 248:
            try:
                d, e = lz_dec(b, o + 1)
                out.append((o, 248, h, d))
                o = e
                continue
            except (ValueError, IndexError):
                pass
        o += 1
    return out


def lz_blocks(name, b):
    """[(bytes, offset)] of every LZ block in a file of the disc, chosen by its extension (EVE: inside the chunk)."""
    ext = name.rsplit(".")[-1]
    if ext == "EVE":
        return [(d, 0x208) for t, _, d, _ in eve_parse(b) if t == 1]
    if ext == "IMG":
        return [(b, 0x208)]
    if name.endswith("MAP.DAT"):
        return [(b, o) for o in struct.unpack_from("<32I", b) if o < len(b)]
    if ext in ("SPT", "DAT", "PAC"):
        return [(b, o + 1) for o, _, _, _ in spt_images(b)]
    if ext != "SP3":
        return []
    o, out = struct.unpack_from("<I", b, 4)[0], []
    n4, n8 = struct.unpack_from("<HH", b, o)
    o += 4 + n4 * 32 + n8 * 512
    n, o = struct.unpack_from("<H", b, o)[0], o + 2
    for _ in range(n):
        out.append((b, o + 6))
        o = lz_dec(b, o + 6)[1]
    return out


def picture(w, h, bpp, pal, d):
    from PIL import Image
    if bpp == 4:
        d = bytes(x for c in d for x in (c & 15, c >> 4))
        w *= 2
    im = Image.new("P", (w, h))
    im.putdata(d[:w * h].ljust(w * h, b"\0"))
    im.putpalette([v for c in pal for v in c])
    return im.convert("RGB")


def sweep(outdir):
    out, seen, n = Path(outdir), {}, 0
    out.mkdir(parents=True, exist_ok=True)
    grey4, grey8 = [(i * 17,) * 3 for i in range(16)], [(i,) * 3 for i in range(256)]
    for f in sorted(TREE.rglob("*")):
        if f.suffix not in (".SP3", ".IMG", ".EVE", ".SPT", ".DAT", ".PAC") or not f.is_file():
            continue
        b, name, pics = f.read_bytes(), f.name.replace(".", "_"), []
        try:
            if f.suffix == ".SP3":
                c4, c8, im = sp3_images(b)
                for i, (page, x, y, w, h, d) in enumerate(im):
                    pics.append((f"{i}_4", w * 2, h, 4, max(c4, key=lambda p: len(set(p)), default=grey4), d))
                    pics.append((f"{i}_8", w * 2, h, 8, c8[0] if c8 else grey8, d))
            elif f.suffix == ".IMG":
                pics.append(("", *img_image(b)))
            elif f.suffix == ".EVE":
                pics = [(str(i), *img_image(c[2])) for i, c in enumerate(eve_parse(b)) if c[0] == 1]
            else:
                pal = _pal(b, 8, 256) if len(b) > 520 else grey8
                pics = [(f"{o:x}", w, h, 8, pal, d) for o, w, h, d in spt_images(b)]
        except (ValueError, IndexError, struct.error) as e:
            print(f"{f.name}: {e}")
        for tag, w, h, bpp, pal, d in pics:
            k = hashlib.sha1(d + bytes([bpp])).digest()
            if k in seen:
                continue
            seen[k] = name
            picture(w, h, bpp, pal, d).save(out / f"{name}_{tag}.png")
            n += 1
        if not pics:
            print(f"{f.name}: no images")
    print(n, "distinct images")


if __name__ == "__main__":
    if sys.argv[1:2] == ["sweep"] and len(sys.argv) == 3:
        sweep(sys.argv[2])
    else:
        sys.exit(__doc__)
