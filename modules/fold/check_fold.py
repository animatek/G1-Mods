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
  (the DC blocker). Symm's range is a whole period of the fold (an offset of 0 to 4): Symm 64 is the wave
  of Symm 0 turned over, sample for sample.
- Symm CV (a Constant into it, Symm amt 127): +1/32 gives Symm 16's offset and -1/32 Symm 112's (an eighth
  of a period below 0 is seven eighths above it), second harmonic within 1 dB and peak within 2 %; Symm amt 0
  lets none through.
- Mode 1 (wrap) at Fold 64: what passes the top comes back from the bottom, so the wave jumps (a
  step of more than half its peak from one sample to the next), where folded at Fold 64 it never
  does; at Fold 0 the sine comes through clean, about 3.4 dB below the folded one (the fold's rounded
  tips, 1.5 v - 0.5 v^3, are 1.5 steep at the middle; the wrap passes at 1); and with Symm 100 no DC.
- The level: a default Fold (Fold 40, Symm 0, Out 110) peaks as the OscA's sine does through the same
  output, within 0.5 dB (Out 110 puts the fold's full swing out at a quarter, as Clavia's oscillators).
- The glide: with a constant at In (the output at rest, the DC blocker having taken it out), Fold stepped
  40 to 60 and then Symm 30 to 50, a step every 20 ms: no sample moves more than 0.0002 from the one before
  (without the glide a Fold step jumped 0.005 at this level, a Symm step 0.0006).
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
BASE = "2 109 8 80 40 0 110 0 0 0 0 "


def record(rom, xml, patch, tmp, *extra, seconds=1):
    """The second half of the recording."""
    pch, wav = (os.path.join(tmp, "f." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", str(seconds), "--wav", wav, *extra], check=True,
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
        # Symm's range is a whole period of the fold: at 64 (half of it) the wave is the one at 0 turned over
        yh = play(96, symm=64)
        turned = max(abs(a + b) for a, b in zip(ya, yh))
        report("Symm 64", turned < peak(ya) / 50, f"Symm 0 and Symm 64 added: at most {turned:.5f} of a peak of {peak(ya):.4f}")

        # Symm CV: a Constant (type 43, bipolar: 72 is +1/32, 56 -1/32) into it, Symm amt 127: the offset of
        # Symm 16 up and of Symm 112 (an eighth of a period below 0, the same as seven above) down; Symm amt 0:
        # none. Compared by the second harmonic against the peak (where the fundamental all but goes, at Symm 32,
        # a ratio to it says little)
        def cv(value, amt, symm=0):
            p = (base.replace("2 109 0 19 \n", "2 109 0 19 \n4 43 0 27 \n")
                 .replace("0 3 0 0 2 0 1 \n", "0 2 2 0 4 0 1 \n0 3 0 0 2 0 1 \n")
                 .replace("2 109 8 80 40 0 110 0 0 0 0 \n", f"2 109 8 96 {symm} 0 127 0 {amt} 0 0 \n4 43 2 {value} 0 \n")
                 .replace("2 Fold\n", "2 Fold\n4 Constant\n"))
            assert p.count("4 43") == 2, "fold.pch's layout changed"
            return record(rom, xml, p, tmp)
        h2 = lambda y: db(harmonic(y, f0, 2) / peak(y))
        up, down, none = cv(72, 127), cv(56, 127), cv(127, 0)
        y16, y112 = play(96, symm=16), play(96, symm=112)
        report("Symm CV", abs(h2(up) - h2(y16)) < 1 and abs(peak(up) / peak(y16) - 1) < 0.02
               and abs(h2(down) - h2(y112)) < 1 and abs(peak(down) / peak(y112) - 1) < 0.02 and h2(none) < -60,
               f"second harmonic against the peak: CV +1/32 {h2(up):.1f} dB (Symm 16: {h2(y16):.1f}), CV -1/32 "
               f"{h2(down):.1f} dB (Symm 112: {h2(y112):.1f}), Symm amt 0 {h2(none):.1f} dB")

        jumps = lambda y: sum(1 for i in range(1, len(y)) if abs(y[i] - y[i - 1]) > peak(y) / 2)
        yw0, yw64, yws = play(0, mode=1), play(64, mode=1), play(96, symm=100, mode=1)
        report("Wrap 0", -3.7 < db(peak(yw0) / peak(y0)) < -3.0 and rel(yw0, range(2, 8)) < -40,
               f"peak {db(peak(yw0) / peak(y0)):+.2f} dB against folded, harmonics 2-7 {rel(yw0, range(2, 8)):.1f} dB")
        report("Wrap 64", jumps(yw64) > 2 * len(yw64) * f0 / 96000 and jumps(y64) == 0,
               f"{jumps(yw64)} jumps in {len(yw64) / 96000:.1f} s at {f0:.0f} Hz (folded: {jumps(y64)})")
        mean = sum(yws) / len(yws)
        report("Wrap DC", abs(mean) < peak(yws) / 100, f"mean {mean:+.6f} of a peak of {peak(yws):.4f}")

        # the OscA straight into the output, the Fold left with nothing at In
        osc = base.replace("0 2 1 0 1 0 1 \n", "").replace("0 3 0 0 2 0 1 \n0 3 1 0 2 0 1 \n", "0 3 0 0 1 0 1 \n0 3 1 0 1 0 1 \n")
        po, pd = peak(record(rom, xml, osc, tmp)), peak(play(40, 0, 0, 110))
        report("Level", abs(db(pd / po)) < 0.5, f"default Fold {db(pd):.1f} dBFS, the OscA {db(po):.1f} dBFS")

        # a Constant (type 43, at 127: about 1) in place of the OscA; the steps in the second half of 2 s
        still = base.replace("1 7 0 13", "1 43 0 13").replace("1 7 10 65 64 64 64 0 0 0 0 0 0", "1 43 2 127 0")
        steps = [a for i in range(20) for a in ("--param-at", f"{1.05 + 0.02 * i:.2f}:1:2:0:{41 + i}")]
        steps += [a for i in range(20) for a in ("--param-at", f"{1.5 + 0.02 * i:.2f}:1:2:1:{31 + i}")]
        ys = record(rom, xml, still.replace(BASE, "2 109 8 40 30 0 110 0 0 0 0 "), tmp, *steps, seconds=2)
        jump = max(abs(ys[i] - ys[i - 1]) for i in range(1, len(ys)))
        report("Glide", jump < 0.0002, f"the largest step from a sample to the next {jump:.6f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
