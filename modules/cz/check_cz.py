#!/usr/bin/env python3
"""Checks the CZ (frame8's variant 20) in G1-Emu with the G1-Mods ROM.

    modules/cz/check_cz.py

cz.pch: a MasterOsc into Master, Out on outputs 1 and 2; the note is C4. Each case plays 1 s and
measures the last half second:
- DCW 0: every wave is a sine (waves 0-4: harmonics 2-6 more than 35 dB down; Wave 3, a cycle in
  each half, an octave up), the master's note within 3 cents, at an oscillator's level.
- Pitch 76, 52 and 71, Fine 90 and 38: as the other slave oscillators.
- DCW 127: Wave 0 is a saw (its harmonics 2-6 within 3 dB of 1/k), Wave 1 a square (the odd
  harmonics within 3 dB of 1/k, the even ones more than 30 dB under the first).
- Wave 5, the resonance: the harmonic near 1 + 16 DCW times the note is the strongest above the
  fifth, at DCW 64 and 127.
- Wave B: with Wave A 0 and Wave B 4 (the DblSine) the two take turns, so the wave repeats every
  two periods: there is a tone an octave under the note, and none with Wave B 0.
- Window 4 (silent in the second half) leaves half of Window 0's power or less; Windows 1, 2, 3
  and 5 less than Window 0's too.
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
BASE = "2 109 8 64 64 0 0 0 64 100 0 "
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
    """A sine's frequency, from its first and last rising zero crossings (between samples)."""
    t = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return 96000 * (len(t) - 1) / (t[-1] - t[0])


def level(y, f):
    """The level at the frequency f, in dB (a correlation over whole periods of f)."""
    n = int(round(96000 / f * int(len(y) * f / 96000)))
    w = 2 * math.pi * f / 96000
    re = sum(y[i] * math.cos(w * i) for i in range(n))
    im = sum(y[i] * math.sin(w * i) for i in range(n))
    return 20 * math.log10(max(2 * math.hypot(re, im) / n, 1e-9))


def cents(f, ref):
    return 1200 * math.log2(f / ref)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "cz.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(pitch=64, fine=64, a=0, b=0, window=0, dcw=0, level=100):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {pitch} {fine} {a} {b} {window} {dcw} {level} 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        power = lambda y: sum(v * v for v in y) / len(y)
        harm = lambda y, f, ks: [level(y, k * f) - level(y, f) for k in ks]
        y = play()
        f = frequency(y)
        worst = max(max(harm(play(a=a), f * (2 if a == 3 else 1), range(2, 7))) for a in range(5))
        report("DCW 0", abs(cents(f, C4)) < 3 and worst < -35 and 0.08 < peak(y) < 0.125,
               f"{f:.2f} Hz, {cents(f, C4):+.1f} cents; waves 0-4: harmonics 2-6 at most {worst:.1f} dB; peak {peak(y):.4f}")
        for pitch, semis in ((76, 12), (52, -12), (71, 7)):
            fp = frequency(play(pitch))
            c = cents(fp, C4 * 2 ** (semis / 12))
            report(f"Pitch {pitch}", abs(c) < 3, f"{fp:.2f} Hz, {c:+.1f} cents from {semis:+d} semitones")
        for fine in (90, 38):
            ff = frequency(play(fine=fine))
            c = cents(ff, f) - (fine - 64)
            report(f"Fine {fine}", abs(c) < 1, f"{ff:.2f} Hz, {cents(ff, f):+.1f} cents ({c:+.2f} from {fine - 64:+d})")
        saw = harm(play(a=0, dcw=127), f, range(2, 7))
        off = [v + 20 * math.log10(k) for k, v in zip(range(2, 7), saw)]
        report("Wave 0, DCW 127", all(abs(v) < 3 for v in off), "a saw: harmonics 2-6 against 1/k " + " ".join(f"{v:+.1f}" for v in off) + " dB")
        sq = harm(play(a=1, dcw=127), f, range(2, 8))
        odd = [sq[k - 2] + 20 * math.log10(k) for k in (3, 5, 7)]
        even = [sq[k - 2] for k in (2, 4, 6)]
        report("Wave 1, DCW 127", all(abs(v) < 3 for v in odd) and max(even) < -30,
               "a square: harmonics 3, 5, 7 against 1/k " + " ".join(f"{v:+.1f}" for v in odd) + f" dB, the even ones at most {max(even):.1f} dB")
        for dcw in (64, 127):
            r = play(a=5, dcw=dcw)
            hs = {k: level(r, k * f) for k in range(6, 25)}
            top = max(hs, key=hs.get)
            want = 1 + 16 * dcw / 128
            report(f"Wave 5, DCW {dcw}", abs(top - want) <= 1.5, f"harmonic {top} the strongest above the fifth (1 + 16 DCW: {want:.1f})")
        two, one = play(a=0, b=4, dcw=127), play(a=0, b=0, dcw=127)
        under = [level(v, f / 2) - level(v, f) for v in (two, one)]
        report("Wave B", under[0] > -20 and under[1] < -50, f"an octave under the note: {under[0]:+.1f} dB of the note with Wave B 4, {under[1]:+.1f} with Wave B 0")
        w = [power(play(a=5, window=k, dcw=90)) for k in range(6)]
        report("Window", w[4] < 0.5 * w[0] and all(w[k] < w[0] for k in (1, 2, 3, 5)),
               "the power of Window 0's: " + ", ".join(f"{k}: {w[k] / w[0]:.2f}" for k in range(1, 6)))
        loud, soft = peak(play(level=127)), peak(play(level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"peak {loud:.4f} at 127, {soft:.4f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
