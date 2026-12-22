"""The game's LZSS compressor: Haruhiko Okumura's LZSS.C (1989) with a 1 KB ring, which is what the developers used.

    from lzss import lz_enc            # lz_enc(data) -> header + stream; formats.lz_dec is the way back

The binary search tree is kept exactly as in LZSS.C, because its order decides which of several equal matches is
taken: that is what makes repacked blocks byte-identical to the disc's.
"""
N, F, THRESHOLD = 1024, 18, 2
NIL = N


def lz_enc(data, flag=0):
    """u24 size, u8 `flag` (the game skips it; the disc has 0 and 1), then the stream."""
    out = bytearray(len(data).to_bytes(3, "little") + bytes([flag]))
    buf = bytearray(N + F - 1)
    left, right, dad = [NIL] * (N + 1), [NIL] * (N + 257), [NIL] * (N + 1)
    match_pos = match_len = 0

    def insert(r):
        nonlocal match_pos, match_len
        key = buf[r:r + F]
        p, cmp = N + 1 + key[0], 1
        left[r] = right[r] = NIL
        match_len = 0
        while True:
            side = right if cmp >= 0 else left
            if side[p] == NIL:
                side[p] = r
                dad[r] = p
                return
            p = side[p]
            i = 1
            while i < F:
                cmp = key[i] - buf[p + i]
                if cmp:
                    break
                i += 1
            if i > match_len:
                match_pos, match_len = p, i
                if i >= F:
                    break
        left[r], right[r], dad[r] = left[p], right[p], dad[p]
        dad[left[p]] = dad[right[p]] = r
        if right[dad[p]] == p:
            right[dad[p]] = r
        else:
            left[dad[p]] = r
        dad[p] = NIL

    def delete(p):
        if dad[p] == NIL:
            return
        if right[p] == NIL:
            q = left[p]
        elif left[p] == NIL:
            q = right[p]
        else:
            q = left[p]
            if right[q] != NIL:
                while right[q] != NIL:
                    q = right[q]
                right[dad[q]] = left[q]
                dad[left[q]] = dad[q]
                left[q] = left[p]
                dad[left[p]] = q
            right[q] = right[p]
            dad[right[p]] = q
        dad[q] = dad[p]
        if right[dad[p]] == p:
            right[dad[p]] = q
        else:
            left[dad[p]] = q
        dad[p] = NIL

    s, r, at = 0, N - F, min(F, len(data))
    buf[r:r + at] = data[:at]
    n = at
    if not n:
        return bytes(out)
    for i in range(1, F + 1):
        insert(r - i)
    insert(r)
    code, mask = bytearray(1), 1
    while n > 0:
        match_len = min(match_len, n)
        if match_len <= THRESHOLD:
            match_len = 1
            code[0] |= mask
            code.append(buf[r])
        else:
            code += bytes((match_pos & 0xFF, match_pos >> 4 & 0xF0 | match_len - THRESHOLD - 1))
        mask <<= 1
        if mask == 0x100:
            out += code
            code, mask = bytearray(1), 1
        for _ in range(match_len):
            delete(s)
            if at < len(data):
                buf[s] = data[at]
                if s < F - 1:
                    buf[s + N] = data[at]
                at += 1
            else:
                n -= 1
            s, r = s + 1 & N - 1, r + 1 & N - 1
            if n:
                insert(r)
    if mask > 1:
        out += code
    return bytes(out)
