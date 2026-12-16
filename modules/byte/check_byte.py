#!/usr/bin/env python3
"""Checks the Byte (frame8's variant 18) in G1-Emu with the G1-Mods ROM.

    modules/byte/check_byte.py

byte.pch: a MasterOsc into Master, Out on outputs 1 and 2. Each case plays 2 s and looks at the
second one:
- Every formula, at two settings of Rate, A and B: the values that come out, one after the other,
  are those of the formula worked out here (200 of them in a row found in its sequence; a
  formula that gives fewer than 20 different steps in that second: the same set of values).
- The level: 8 bits, 0 at the bottom and 255 at the top of an oscillator's level.
- Rate: t = the saw (formula 8, A 1, B 0) steps at the note's pitch times 2^Rate.
- Master: an octave up, it steps twice as fast.
- Nothing at Master: it steps at E4's pitch, 329.6 Hz, whatever the note (as a slave oscillator's
  master reads).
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
BASE = "2 109 8 1 4 42 10 0 0 0 0 "
MASTER = "0 2 2 0 4 0 1 \n"         # the MasterOsc's cable in byte.pch
C4 = 440 * 2 ** (-9 / 12)
M = 0xFFFFFF


def formula(n, t, a, b):
    """The module's sixteen, on 24 bits as the DSP has them."""
    if n == 0:
        v = t & (t >> b)
    elif n == 1:
        v = t * (a & t >> b)
    elif n == 2:
        v = (t * 5 & M & t >> b) | (t * 3 & M & t >> (b + 3))
    elif n == 3:
        v = t * ((t >> (b + 4) | t >> b) & a & t >> 4)
    elif n == 4:
        v = (t >> b | t | t >> ((t >> 16) & 15)) * a + (t >> 11 & 7)
    elif n == 5:
        v = (t * (a & t >> b)) | t >> 3
    elif n == 6:
        v = (t >> b ^ t >> (b + 2)) * a
    elif n == 7:
        v = t ^ (t >> b) * a
    elif n == 8:
        v = (t * a & M) >> b
    elif n == 9:
        v = (t * a) ^ (t >> b)
    elif n == 10:
        v = t * (a | t >> b)
    elif n == 11:
        v = (t >> b) * a | t
    elif n == 12:
        v = (t * t & M) >> b
    elif n == 13:
        v = t * (a & 15) & (t >> b)
    elif n == 14:
        v = t ^ ((t * a & M) >> b)
    else:
        v = (t & a) * (t >> b)
    return v & 255


def record(rom, xml, patch, tmp, note=60):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", str(note), "--seconds", "2", "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return a[0::ch][n // 2:]


def steps(y):
    """The values as they come, each once (a value held is one step)."""
    out = []
    for v in y:
        if not out or out[-1] != v:
            out.append(v)
    return out


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "byte.pch")).read()
    assert BASE in base and MASTER in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(form, rate, a, b, note=60, patch=base):
            return record(rom, xml, patch.replace(BASE, f"2 109 8 {form} {rate} {a} {b} 0 0 0 0 "), tmp, note)

        # the scale: the saw's lowest and highest samples are the values 0 and 255
        saw = play(8, 0, 1, 0)
        low, high = min(saw), max(saw)
        unit = (high - low) / 255
        value = lambda s: round((s - low) / unit)
        level = high / 2 ** 23
        report("level", len(set(saw)) == 256 and abs(level / (0.125 * 127 / 128) - 1) < 0.02,
               f"{len(set(saw))} values, the top one {level:.4f} (an oscillator's: 0.125)")
        bad = []
        for n in range(16):
            for rate, a, b in ((4, 42, 10), (2, 10, 6)):
                got = [value(s) for s in steps(play(n, rate, a, b))]
                want, last = [], None
                for t in range(1 << 17):
                    v = formula(n, t, a, b)
                    if v != last:
                        want.append(v)
                        last = v
                key = got[len(got) // 3:len(got) // 3 + 200]
                if len(got) < 20:
                    good = set(got) <= set(want)
                else:
                    text, find = bytes(want), bytes(key)
                    good = len(key) >= 20 and find in text
                if not good:
                    bad.append(f"{n} (Rate {rate}, A {a}, B {b})")
        report("the sixteen formulas", not bad, "as worked out here, at two settings each" if not bad else "not as worked out: " + ", ".join(bad))
        rates = {r: (len(steps(play(8, r, 1, 0))) - 1) for r in (0, 2, 4)}
        good = all(abs(n / (C4 * 2 ** r) - 1) < 0.01 for r, n in rates.items())
        report("Rate", good, ", ".join(f"Rate {r}: {n} steps a second ({C4 * 2 ** r:.0f})" for r, n in rates.items()))
        up = len(steps(play(8, 0, 1, 0, note=72))) - 1
        report("Master", abs(up / rates[0] / 2 - 1) < 0.01, f"an octave up: {up} steps a second ({rates[0]} at C4)")
        alone = [len(steps(play(8, 0, 1, 0, note=n, patch=base.replace(MASTER, "")))) - 1 for n in (60, 72)]
        e4 = 440 * 2 ** (-5 / 12)
        report("nothing at Master", all(abs(n / e4 - 1) < 0.01 for n in alone), f"{alone[0]} and {alone[1]} steps a second at C4 and C5 (E4: {e4:.0f})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
