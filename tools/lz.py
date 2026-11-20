"""The package's packing: LZSS, as tools/unlz.s unpacks it at boot.

    pack(data) -> bytes        unpack(packed, length) -> bytes   (the same as unlz.s, for checks)

A flags byte, then eight items, its bits low first: 1 = a literal byte; 0 = a match of two bytes,
big endian, (distance - 1) << 4 | (length - 3): `length` bytes (3-18) copied from `distance`
(1-4096) back in what is already unpacked. The parse is the cheapest one (a literal costs 9 bits,
a match 17: worked back from the end), not the greedy one: some 3 % smaller, which the
package's room needs (system/panel's random). The package is a few KB, so plain.
"""

MIN, MAX, WINDOW = 3, 18, 4096


def _longest(data, i, heads):
    best, at = 0, 0
    for j in reversed(heads.get(data[i:i + MIN], ())):
        if i - j > WINDOW:
            break
        n = 0
        while n < MAX and i + n < len(data) and data[j + n] == data[i + n]:
            n += 1
        if n > best:
            best, at = n, j
            if n == MAX:
                break
    return best, at


def pack(data):
    n = len(data)
    heads, longest = {}, [(0, 0)] * n
    for i in range(n):                          # the longest match at every position
        if i + MIN <= n:
            longest[i] = _longest(data, i, heads)
            heads.setdefault(bytes(data[i:i + MIN]), []).append(i)
    cost, step = [0] * (n + 1), [1] * n         # the fewest bits from i to the end, and how
    for i in range(n - 1, -1, -1):
        cost[i], step[i] = 9 + cost[i + 1], 1
        length = longest[i][0]
        for m in range(MIN, length + 1):
            if 17 + cost[i + m] < cost[i]:
                cost[i], step[i] = 17 + cost[i + m], m
    out, items, flags = bytearray(), bytearray(), 0
    i = k = 0
    while i < n:
        if step[i] >= MIN:
            w = ((i - longest[i][1] - 1) << 4) | (step[i] - MIN)
            items += bytes((w >> 8, w & 0xFF))
        else:
            flags |= 1 << k
            items.append(data[i])
        i += step[i]
        k += 1
        if k == 8:
            out.append(flags)
            out += items
            items, flags, k = bytearray(), 0, 0
    if k:
        out.append(flags)
        out += items
    return bytes(out)


def unpack(packed, length):
    out, p = bytearray(), 0
    while len(out) < length:
        flags = packed[p]
        p += 1
        for bit in range(8):
            if len(out) >= length:
                break
            if flags >> bit & 1:
                out.append(packed[p])
                p += 1
            else:
                w = packed[p] << 8 | packed[p + 1]
                p += 2
                src = len(out) - (w >> 4) - 1
                for k in range((w & 15) + MIN):
                    out.append(out[src + k])
    return bytes(out)
