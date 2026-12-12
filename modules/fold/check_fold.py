#!/usr/bin/env python3
"""Checks the Fold (type 119) in G1-Emu with the G1-Mods ROM.

    modules/fold/check_fold.py

fold.pch: an OscA's sine into In, Out on outputs 1 and 2. Each case plays 1 s and measures
the last half second, the harmonics against the sine's own frequency:
- Fold 0: the sine comes through, its harmonics more than 40 dB down.
- Fold 32: the tops start to fold: a third harmonic, and a higher peak.
- Fold 64: the sine folded back once on each side: three times the zero crossings.
- Fold 127: more folds: the fifth and seventh harmonics above Fold 64's.
- Out 127, 64 and 0: 6 dB less at 64 (a fraction, value / 128), silence at 0.
- Symm 100 at Fold 96: a second harmonic that Symm 0 does not have, and no DC at the output
  (the DC blocker).
- Mode 1 (wrap) at Fold 64: what passes the top comes back from the bottom, so the wave jumps (a
  step of more than half its peak from one sample to the next), where folded at Fold 64 it never
  does; at Fold 0 the sine comes through clean, about 3.4 dB below the folded one (the fold's rounded
  tips, 1.5 v - 0.5 v^3, are 1.5 steep at the middle; the wrap passes at 1); and with Symm 100 no DC.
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
BIN = os.path.join(EMU, "build", "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
BASE = "2 109 8 80 40 0 110 0 0 0 0 "


def record(rom, xml, patch, tmp):
    pch, wav = (os.path.join(tmp, "f." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", "1", "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [v / 2 ** 23 for v in a[0::ch]][n // 2:]


def crossings(y):
    return sum(1 for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]) * 2


def frequency(y):
    """A clean wave's frequency, from its first and last rising zero crossings (between samples)."""
    t = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return 96000 * (len(t) - 1) / (t[-1] - t[0])


def harmonic(y, f0, k):
    """The level of the k-th harmonic of f0 (a correlation with it over whole periods)."""
    n = int(round(96000 / f0 * int(len(y) * f0 / 96000)))
    w = 2 * math.pi * k * f0 / 96000
    re = sum(y[i] * math.cos(w * i) for i in range(n))
    im = sum(y[i] * math.sin(w * i) for i in range(n))
    return 2 * math.hypot(re, im) / n


def db(v):
    return 20 * math.log10(max(v, 1e-9))


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "fold.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(fold=0, symm=0, cv=0, out=127, mode=0):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {fold} {symm} {cv} {out} {mode} 0 0 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        y0 = play()
        f0, c0 = frequency(y0), crossings(y0)
        rel = lambda y, ks: db(math.sqrt(sum(harmonic(y, f0, k) ** 2 for k in ks)) / harmonic(y, f0, 1))
        report("Fold 0", peak(y0) > 0.01 and rel(y0, range(2, 8)) < -40,
               f"{f0:.2f} Hz, peak {peak(y0):.3f}, harmonics 2-7 {rel(y0, range(2, 8)):.1f} dB")
        y32, y64, y127 = play(32), play(64), play(127)
        report("Fold 32", rel(y32, (3,)) > -40 and peak(y32) > 1.5 * peak(y0),
               f"third harmonic {rel(y32, (3,)):.1f} dB, peak {peak(y32):.3f}")
        report("Fold 64", abs(crossings(y64) - 3 * c0) <= 6,
               f"{crossings(y64)} zero crossings in {len(y64) / 96000:.1f} s (Fold 0: {c0})")
        report("Fold 127", rel(y127, (5, 7)) > rel(y64, (5, 7)) + 6,
               f"fifth and seventh harmonics {rel(y127, (5, 7)):.1f} dB (Fold 64: {rel(y64, (5, 7)):.1f} dB)")
        p127, p64, p0 = peak(play(96)), peak(play(96, out=64)), peak(play(96, out=0))
        report("Out 64", abs(db(p64 / p127) + 6) < 0.5, f"{db(p64 / p127):.2f} dB against Out 127")
        report("Out 0", p0 < p127 / 1000, f"peak {db(p0):.1f} dB (Out 127: {db(p127):.1f} dB)")

        ya, yb = play(96), play(96, symm=100)
        e = [harmonic(y, f0, 2) / harmonic(y, f0, 1) for y in (ya, yb)]
        report("Symm 100", e[1] > 10 * e[0] and db(e[1]) > -30,
               f"second harmonic {db(e[1]):.1f} dB (Symm 0: {db(e[0]):.1f} dB)")
        mean = sum(yb) / len(yb)
        report("DC blocker", abs(mean) < peak(yb) / 100, f"mean {mean:+.6f} of a peak of {peak(yb):.4f}")

        jumps = lambda y: sum(1 for i in range(1, len(y)) if abs(y[i] - y[i - 1]) > peak(y) / 2)
        yw0, yw64, yws = play(0, mode=1), play(64, mode=1), play(96, symm=100, mode=1)
        report("Wrap 0", -3.7 < db(peak(yw0) / peak(y0)) < -3.0 and rel(yw0, range(2, 8)) < -40,
               f"peak {db(peak(yw0) / peak(y0)):+.2f} dB against folded, harmonics 2-7 {rel(yw0, range(2, 8)):.1f} dB")
        report("Wrap 64", jumps(yw64) > 2 * len(yw64) * f0 / 96000 and jumps(y64) == 0,
               f"{jumps(yw64)} jumps in {len(yw64) / 96000:.1f} s at {f0:.0f} Hz (folded: {jumps(y64)})")
        mean = sum(yws) / len(yws)
        report("Wrap DC", abs(mean) < peak(yws) / 100, f"mean {mean:+.6f} of a peak of {peak(yws):.4f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
