#!/usr/bin/env python3
"""Checks the Source (frame8's variant 34) in G1-Emu with the G1-Mods ROM.

    modules/source/check_source.py

source.pch: a ClkGen (48 Hz) into Clk; X1 on output 1, X2 on 2, Smooth on 3, the clock on 4. Each
case plays 4 s with its own parameters and cables and reads the byte X1 holds at the end of each
clock period (the level in 1/256 of the logic high):
- Prob 0, Length 8: the bytes repeat every 8 clocks, each is the one before moved down a bit with
  the new bit on top, and X1 only changes on a clock's edge. Length 3 and 16: every 3, every 16.
- Prob 127: every bit comes back flipped: a byte is the inverse of the one 8 clocks before.
- Prob 64: no repeat, many different bytes, the same moving of bits.
- X2 is X1 eight clocks later.
- Gate (output 3 moved to it): high while the clock is, and then just when the newest bit is 1.
- Bits 3: only the top 3 bits of a byte are left.
- Bias and Spread, on the locked loop (the same bits every time): each level is the formula's for
  its byte, at Bias 0 and 127 and Spread 0, 32 and 127.
- Slew 64: Smooth goes 63 % of the way to X1 in 256 ticks (1024 samples). Slew 0: Smooth is X1.
- Mode Data with the clock in Data: every new bit is 1. Mode Xor: the loop comes back flipped.
- The clock in Rst: new bits every clock, Prob 0 or not.
- A Constant in Prob CV at Prob 0: the loop is no longer locked. In Bias CV: the levels rise.
- The 8 LEDs: the OS's Meters messages carry the newest 8 bits, every one a byte that was played.
Exit code 0 when all hold.
"""
import os
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
SETTLE = 9600          # 100 ms at 96 kHz: the patch being set up
HIGH = 428167          # the logic high, 64 units, in the recording
LSB = HIGH / 256       # X1 is the byte << 13: 256 of them make the high
PARAMS = "3 109 8 64 7 64 64 0 0 5 0 "
SMOOTH, CLKGEN = "0 2 2 0 3 2 1 \n", "1 68 2 64 1 \n"
DATA, RST, PCV, BCV = "0 3 2 0 1 0 1 \n", "0 3 1 0 1 0 1 \n", "0 3 3 0 4 0 1 \n", "0 3 4 0 4 0 1 \n"


def record(rom, xml, patch, tmp):
    pch, wav, pc = (os.path.join(tmp, "t." + e) for e in ("pch", "wav", "pc"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "-1", "--seconds", "4", "--wav", wav], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml, G1_PCPORT_LOG=pc))
    record.pc = open(pc, "rb").read()
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [a[k::ch] for k in range(ch)]


def edges(c):
    return [i for i in range(SETTLE, len(c)) if c[i] > HIGH / 2 >= c[i - 1]]


def repeats(b, n):
    return len(b) > 2 * n and all(b[i] == b[i + n] for i in range(len(b) - n))


def moved(b):
    """Each byte is the one before moved down a bit, with a new bit on top."""
    return all(b[i + 1] & 0x7F == b[i] >> 1 for i in range(len(b) - 1))


def shaped(byte, bias, spread):
    """The level, in 1/256 of the high, the module gives a byte (source.asm's formula)."""
    u = byte / 256
    k = max(-1.0, min(1.0, (bias - 64) / 64))
    d = u + k * u * (1 - u) - 0.5
    if spread > 64:
        x = 0.5 + d * spread / 64
    else:
        t = (64 - spread) / 64
        c = 2 * d * abs(d)
        x = 0.5 + d + t * (2 * c * abs(c) - d)
    return 256 * max(0.0, min(1.0, x))


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "source.pch")).read()
    assert PARAMS in base and SMOOTH in base and CLKGEN in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    with tempfile.TemporaryDirectory() as tmp:
        def play(prob=0, length=7, spread=64, bias=64, slew=0, mode=0, bits=5, cables="", third=2, slow=False):
            p = base.replace(PARAMS, f"3 109 8 {prob} {length} {spread} {bias} {slew} {mode} {bits} 0 ")
            p = p.replace(SMOOTH, f"0 2 2 0 3 {third} 1 \n" + cables)
            if slow:    # the ClkGen's 4 pulses a beat (8 Hz) where its 24 were
                p = p.replace("0 3 0 0 1 0 1 \n", "0 3 0 0 1 1 1 \n").replace("0 2 3 0 1 0 1 \n", "0 2 3 0 1 1 1 \n")
            x1, x2, third, clk = record(rom, xml, p, tmp)
            e = edges(clk)
            return x1, x2, third, clk, e

        def bytes_of(x, e):
            return [round(x[i - 2] / LSB) for i in e]

        x1, x2, _, clk, e = play()
        b = bytes_of(x1, e)
        es = set(e)
        off = [i for i in range(SETTLE, len(x1)) if x1[i] != x1[i - 1] and not any(j in es for j in range(i - 8, i + 1))]
        report("Prob 0, Length 8", repeats(b, 8) and moved(b) and len(set(b)) > 2 and not off,
               f"{len(b)} clocks, bytes {b[:9]}..., {len(off)} changes off a clock's edge")
        locked = b

        meters, at = set(), 0
        while (at := record.pc.find(bytes.fromhex("f033500601" "3a"), at)) >= 0:
            if record.pc[at + 18:at + 19] == b"\xf7":     # a whole message (19 bytes): the log
                meters.add(record.pc[at + 7] | record.pc[at + 8] << 7)   # can cut one; B, then A
            at += 1
        report("8 LEDs", len(meters) > 2 and meters <= set(b),
               f"the meter carried {sorted(meters)}, the bytes played {sorted(set(b))}")

        b2 = bytes_of(x2, e)
        report("X2", b2[8:] == b[:-8], f"X2 {b2[8:14]}..., X1 eight clocks before {b[:6]}...")

        for length, n in ((2, 3), (15, 16)):
            x1, *_, e = play(length=length)
            b = bytes_of(x1, e)
            report(f"Length {n}", repeats(b, n) and moved(b) and (n == 3 or not repeats(b, 8)), f"bytes {b[:n + 1]}...")

        x1, *_, e = play(prob=127)
        b = bytes_of(x1, e)
        inv = sum(1 for i in range(len(b) - 8) if b[i + 8] == 255 - b[i])
        report("Prob 127", inv == len(b) - 8 and moved(b), f"{inv} of {len(b) - 8} bytes are the inverse of 8 clocks before")

        x1, *_, e = play(prob=64)
        b = bytes_of(x1, e)
        report("Prob 64", moved(b) and not repeats(b, 8) and not repeats(b, 16) and len(set(b)) > 60,
               f"{len(set(b))} different bytes in {len(b)} clocks")

        x1, _, gate, clk, e = play(prob=64, third=3)
        bad = [i for i in range(e[1], len(gate) - 8)
               if (gate[i] > HIGH / 2) != (clk[i] > HIGH / 2 and round(x1[i] / LSB) >= 128)
               and not any(abs(j - i) <= 8 for j in e)]
        gates = sum(1 for i in range(e[1], len(gate)) if gate[i] > HIGH / 2 >= gate[i - 1])
        report("Gate", not bad and gates > 20, f"{gates} gates, {len(bad)} samples where it is not the newest bit and Clk")

        x1, *_, e = play(prob=64, bits=0)
        b = bytes_of(x1, e)
        report("Bits 3", all(v % 32 == 0 for v in b) and len(set(b)) == 8, f"bytes {sorted(set(b))}")

        for bias, spread in ((0, 64), (127, 64), (64, 0), (64, 32), (64, 127), (100, 20)):
            x1, *_, e = play(bias=bias, spread=spread)
            got = [x1[i - 2] / LSB for i in e]
            n = min(len(got), len(locked))
            worst = max(abs(g - shaped(v, bias, spread)) for g, v in zip(got[:n], locked[:n]))
            report(f"Bias {bias}, Spread {spread}", worst < 0.5 and n > 100,
                   f"{n} levels, at most {worst:.2f} of a byte's step off the formula "
                   f"({sorted({round(g) for g in got[:n]})[:5]}...)")

        x1, _, sm, clk, e = play(prob=64, slew=64, slow=True)
        part = []
        for a, nxt in zip(e[2:], e[3:]):
            before, after = sm[a - 2], x1[a + 16]
            if abs(after - before) > 20 * LSB:
                part.append((sm[a + 4 + 1024] - before) / (after - before))
        report("Slew 64", part and all(abs(p - 0.632) < 0.02 for p in part),
               f"{len(part)} steps: {min(part):.3f}..{max(part):.3f} of the way after 256 ticks (1 - 1/e is 0.632)")
        x1, _, sm, *_ = play(prob=64, slew=0)
        diff = max(abs(a - b) for a, b in zip(x1[SETTLE:], sm[SETTLE:]))
        report("Slew 0", diff == 0, f"Smooth and X1 differ by at most {diff}")

        x1, *_, e = play(mode=1, cables=DATA)
        b = bytes_of(x1, e)
        report("Mode Data, the clock in Data", set(b[16:]) == {255}, f"bytes {b[:10]}... then {sorted(set(b[16:]))}")
        x1, *_, e = play(mode=2, cables=DATA)
        b = bytes_of(x1, e)
        inv = sum(1 for i in range(len(b) - 8) if b[i + 8] == 255 - b[i])
        report("Mode Xor, the clock in Data", inv == len(b) - 8, f"{inv} of {len(b) - 8} bytes are the inverse of 8 clocks before")

        x1, *_, e = play(cables=RST)
        b = bytes_of(x1, e)
        report("The clock in Rst", not moved(b) and len(set(b)) > 60, f"{len(set(b))} different bytes in {len(b)} clocks")

        x1, *_, e = play(cables=PCV)
        b = bytes_of(x1, e)
        same = sum(1 for i in range(len(b) - 8) if b[i] == b[i + 8])
        report("A Constant in Prob CV", moved(b) and not repeats(b, 8) and same < 0.5 * len(b),
               f"{same} of {len(b) - 8} bytes as 8 clocks before (all of them without it)")
        x1, *_, e = play(cables=BCV)
        got = [x1[i - 2] / LSB for i in e]
        n = min(len(got), len(locked))
        higher = sum(1 for g, v in zip(got[:n], locked[:n]) if g > v + 0.5)
        mid = sum(1 for v in locked[:n] if 8 < v < 248)
        report("A Constant in Bias CV", higher >= mid and mid > 50, f"{higher} of {n} levels higher than their byte ({mid} are not at an end)")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
