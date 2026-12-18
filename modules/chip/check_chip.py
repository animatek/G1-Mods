#!/usr/bin/env python3
"""Checks the Chip (frame8's variant 22) in G1-Emu with the G1-Mods ROM.

    modules/chip/check_chip.py

chip.pch: a MasterOsc into Master, Out on outputs 1 and 2; the note is C4. Each case plays 1 s and
measures the last half second:
- Mode 0, the pulse: the master's note within 3 cents, at an oscillator's level, two levels only;
  high for 12.5, 25, 50 and 75 % of the period at Shape 10, 40, 70 and 110. Pitch 76 and 52,
  Fine 90 and 38 as the other slave oscillators.
- Mode 4, the SID's pulse: high for Shape / 128 of the period, at 32 and 96.
- Mode 3, the stepped triangle: 16 levels, 30 changes a period (32 steps; the top and the bottom
  last two each).
- Mode 1, the waves: Shape 40 (the third wave, a square) has two levels, Shape 8 (a triangle) sixteen and
  Shape 56 (a sine) twelve or more, and the three differ.
- Mode 2, the noise: two levels; in the short mode (Shape 100) it repeats every 93 steps, 93/32
  of the note's period; in the long one (Shape 20) it does not.
- Mode 7, the SID's noise: more than a hundred levels.
- Modes 5 and 6, the combined waves: more than two levels, silent while the pulse is low, and
  not the same as each other.
- Level 127 and 64: the peak in that proportion.
Exit code 0 when all hold.
"""
import math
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
BASE = "2 109 8 64 64 0 64 100 0 0 0 "
C4 = 440 * 2 ** (-9 / 12)


def record(rom, xml, patch, tmp):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", "1", "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [v / 2 ** 23 for v in a[0::ch]][n // 2:]


def frequency(y):
    """A pulse's frequency, from its first and last rising edges."""
    t = [i for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return 96000 * (len(t) - 1) / (t[-1] - t[0])


def cents(f, ref):
    return 1200 * math.log2(f / ref)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "chip.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(mode=0, shape=64, pitch=64, fine=64, level=100):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {pitch} {fine} {mode} {shape} {level} 0 0 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        high = lambda y: sum(v > 0 for v in y) / len(y)
        levels = lambda y: len(set(y))
        steps = lambda y: sum(a != b for a, b in zip(y, y[1:]))
        y = play()
        f = frequency(y)
        duty = {s: high(play(shape=s)) for s in (10, 40, 70, 110)}
        report("Mode 0", abs(cents(f, C4)) < 3 and levels(y) == 2 and abs(peak(y) / (0.125 * 100 / 128) - 1) < 0.02
               and all(abs(duty[s] - d) < 0.01 for s, d in zip((10, 40, 70, 110), (0.125, 0.25, 0.5, 0.75))),
               f"{f:.2f} Hz, {cents(f, C4):+.1f} cents; {levels(y)} levels, peak {peak(y):.4f}; high for "
               + ", ".join(f"{duty[s]:.3f}" for s in (10, 40, 70, 110)) + " of the period at Shape 10, 40, 70, 110")
        for pitch, semis in ((76, 12), (52, -12)):
            fp = frequency(play(pitch=pitch))
            c = cents(fp, C4 * 2 ** (semis / 12))
            report(f"Pitch {pitch}", abs(c) < 3, f"{fp:.2f} Hz, {c:+.1f} cents from {semis:+d} semitones")
        for fine in (90, 38):
            ff = frequency(play(fine=fine))
            c = cents(ff, f) - (fine - 64)
            report(f"Fine {fine}", abs(c) < 1.5, f"{ff:.2f} Hz, {cents(ff, f):+.1f} cents ({c:+.2f} from {fine - 64:+d})")
        pw = {s: high(play(mode=4, shape=s)) for s in (32, 96)}
        report("Mode 4", all(abs(pw[s] - s / 128) < 0.01 for s in pw), ", ".join(f"Shape {s}: high for {pw[s]:.3f}" for s in pw))
        tri = play(mode=3)
        per = steps(tri) / (len(tri) / 96000 * f)
        report("Mode 3", levels(tri) == 16 and abs(per - 30) < 0.5, f"{levels(tri)} levels, {per:.1f} changes a period")
        waves = {s: play(mode=1, shape=s) for s in (8, 40, 56)}
        n = {s: levels(w) for s, w in waves.items()}
        differ = len({tuple(round(v, 5) for v in sorted(set(w))) + (steps(w),) for w in waves.values()}) == 3
        report("Mode 1", n[40] == 2 and n[8] == 16 and 12 <= n[56] <= 16 and differ,
               f"levels: {n[8]} at Shape 8, {n[40]} at 40, {n[56]} at 56; the three differ: {differ}")
        loop = round(93 / 32 * 96000 / f)
        same = lambda y: sum(a == b for a, b in zip(y, y[loop:])) / (len(y) - loop)
        short, long_ = play(mode=2, shape=100), play(mode=2, shape=20)
        report("Mode 2", levels(short) == 2 and levels(long_) == 2 and same(short) > 0.95 and same(long_) < 0.7,
               f"two levels; the same {loop} samples later (93 steps): {same(short):.2f} of the time in the short mode, {same(long_):.2f} in the long")
        sid = play(mode=7)
        report("Mode 7", levels(sid) > 100, f"{levels(sid)} levels")
        ps, pt = play(mode=5, shape=64), play(mode=6, shape=64)
        low = lambda y: sum(v == min(y) for v in y) / len(y)
        report("Modes 5 and 6", levels(ps) > 2 and levels(pt) > 2 and low(ps) >= 0.49 and low(pt) >= 0.49 and ps != pt,
               f"{levels(ps)} and {levels(pt)} levels, at the bottom for {low(ps):.2f} and {low(pt):.2f} of the period (the pulse is low for half)")
        loud, soft = peak(play(level=127)), peak(play(level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"peak {loud:.4f} at 127, {soft:.4f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
