#!/usr/bin/env python3
"""Checks, on the images you bring, the table that turns the rack ROM's OS addresses into the Micro's.

    tools/micro_check.py <rack ROM> <Micro 3.03b OS image> [--more]

g1rom.py names OS routines and data in the rack ROM's coordinates and, for the Micro, looks them up in
MICRO_ADDR. This lines the two OSes up (every 24-byte run that is in both exactly once, kept in order),
reads each address of the table off the nearest run, and says whether it is the one in MICRO_ADDR and
whether the code there starts the same. It also prints where the Micro's type table and the end of its OS
are. --more also reads off where the OS addresses that only the rack builds use (RACK303B_ADDR, not in
MICRO_ADDR: the escape frames', the panel's, Note Out's hooks...) would be, and how many of their first 16 bytes
are the same: a lead for the next ones to bring to the Micro, not a check (an operand that names another
routine differs by itself). Nothing of Clavia's is written anywhere. NOTES.md, "The Micro Modular".
"""
import bisect
import collections
import os
import sys

os.environ["G1MODS_TARGET"] = "micro"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g1rom  # noqa: E402

W = 24


def landmarks(a, b):
    def unique(img):
        d = collections.defaultdict(list)
        for i in range(len(img) - W):
            d[img[i:i + W]].append(i)
        return {k: v[0] for k, v in d.items() if len(v) == 1}
    ua, ub = unique(a), unique(b)
    pairs = sorted((ua[k], ub[k]) for k in ua if k in ub)
    tails, idx, prev = [], [], [-1] * len(pairs)
    for n, (_, y) in enumerate(pairs):          # the longest run of them that keeps the order
        p = bisect.bisect_left(tails, y)
        if p == len(tails):
            tails.append(y)
            idx.append(n)
        else:
            tails[p] = y
            idx[p] = n
        prev[n] = idx[p - 1] if p else -1
    chain, n = [], idx[-1]
    while n != -1:
        chain.append(pairs[n])
        n = prev[n]
    return chain[::-1]


def main():
    more = "--more" in sys.argv
    if more:
        sys.argv.remove("--more")
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    rom = open(sys.argv[1], "rb").read()
    micro = open(sys.argv[2], "rb").read()
    rack = rom[g1rom.ram_to_rom(0x100000):g1rom.ram_to_rom(0x100000) + 0x5E000]
    chain = landmarks(rack, micro)
    keys = [a for a, _ in chain]
    print(f"{len(chain)} landmarks, the Micro's OS {len(micro):#x} bytes, ending at ${0x100000 + len(micro):06X}")
    def where(addr):
        i = addr - 0x100000
        k = bisect.bisect_right(keys, i) - 1
        a, b = chain[k]
        return 0x100000 + b + (i - a)

    def explained(addr, got, n=16):
        """The first n bytes at both places: how many are equal, and whether every one that differs is in an
        operand that names another place of the OS (a long the alignment or MICRO_RAM turns into the Micro's
        long there, or a branch's displacement whose two targets line up)."""
        r, m = rack[addr - 0x100000:addr - 0x100000 + n + 4], micro[got - 0x100000:got - 0x100000 + n + 4]
        diff = {j for j in range(n) if r[j] != m[j]}
        covered = set()
        for j in range(0, n, 2):
            rl, ml = int.from_bytes(r[j:j + 4], "big"), int.from_bytes(m[j:j + 4], "big")
            if 0x100000 <= rl < 0x100000 + len(rack) and where(rl) == ml or g1rom.MICRO_RAM.get(rl) == ml:
                covered |= {j, j + 1, j + 2, j + 3}
            if j >= 2 and r[j - 2] & 0xF0 == 0x60 and r[j - 1] == 0 and r[j - 2:j] == m[j - 2:j]:   # bcc.w / bra.w
                rd, md = int.from_bytes(r[j:j + 2], "big", signed=True), int.from_bytes(m[j:j + 2], "big", signed=True)
                if where(addr + j + rd) == got + j + md:
                    covered |= {j, j + 1}
        return n - len(diff), not (diff - covered)

    bad = 0
    for addr, want in sorted(g1rom.MICRO_ADDR.items()):
        got = where(addr)
        same, operands = explained(addr, got)
        # (12 of 16 as the first 20 were checked: 8 of their first 12; $10B252's 11 are its slot pointer and a call)
        ok = got == want and (same >= 11 or operands)
        bad += not ok
        print(f"${addr:06X} -> ${got:06X} {'==' if got == want else '!='} ${want:06X}, first bytes equal {same}/16"
              f"{', the rest operands that line up' if same < 16 and operands else ''}  {'ok' if ok else 'WRONG'}")
    # The OS's RAM (MICRO_RAM): every long in the rack's OS that names the variable, read at its place in the Micro's
    # OS. A place counts where it is certain: a landmark within 64 bytes before it, or the 4 bytes before and after the
    # long the same in both. There the Micro names the variable too (agree), or names another address in RAM there
    # (against: that would be a wrong offset), or names none, its code being other (one DSP: $122D5E, the rack reading
    # the DSPs' count where the Micro does not). All that are certain agree or name none, at least 4 agree.
    for addr, want in sorted(g1rom.MICRO_RAM.items()):
        agree = against = none = 0
        v = addr.to_bytes(4, "big")
        i = rack.find(v)
        while i >= 0:
            if i % 2 == 0:
                k = bisect.bisect_right(keys, i) - 1
                site = where(0x100000 + i) - 0x100000
                if i - chain[k][0] <= 64 or (rack[i - 4:i] == micro[site - 4:site] and rack[i + 4:i + 8] == micro[site + 4:site + 8]):
                    got = int.from_bytes(micro[site:site + 4], "big")
                    agree += got == want
                    against += got != want and 0x150000 <= got < 0x200000
                    none += got != want and not 0x150000 <= got < 0x200000
            i = rack.find(v, i + 1)
        ok = agree >= 4 and not against
        bad += not ok
        print(f"RAM ${addr:06X} -> ${want:06X}: {agree} uses agree, {against} against, {none} where the Micro names none"
              f"  {'ok' if ok else 'WRONG'}")
    if more:
        print("\nonly in the rack builds (not translated for the Micro):")
        for addr in sorted(g1rom.RACK303B_ADDR - set(g1rom.MICRO_ADDR) - set(g1rom.MICRO_RAM)):
            i = addr - 0x100000
            if i >= len(rack):
                print(f"${addr:06X} past the OS (RAM)")
                continue
            k = bisect.bisect_right(keys, i) - 1
            a, b = chain[k]
            got = 0x100000 + b + (i - a)
            same = sum(1 for x, y in zip(rack[i:i + 16], micro[got - 0x100000:got - 0x100000 + 16]) if x == y)
            print(f"${addr:06X} -> ${got:06X}?  {i - a} bytes after the nearest landmark, first bytes equal {same}/16")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
