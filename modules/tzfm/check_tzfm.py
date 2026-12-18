#!/usr/bin/env python3
"""Checks the TZFM (frame8's variant 2) in G1-Emu with the G1-Mods ROM.

    modules/tzfm/check_tzfm.py

tzfm.pch: a MasterOsc into Master, an OscA (11 semitones under the note, a sine) into FM and Sync,
Out on outputs 1 and 2; the note is C4. Each case but the last plays it without the Sync cable, 1 s,
and measures the last half second:
- Pitch 64, Index 0: the master's note (261.63 Hz) within 3 cents, a sine (harmonics 2-5 more
  than 35 dB down), at an oscillator's level (a quarter of the word).
- Pitch 76, 52 and 71: an octave up, an octave down and a fifth up, within 3 cents (the
  routine's table and shifts).
- Fine 90 and 38: 26 cents up and down, within 1 cent (the routine's quadratic).
- Feedback 100: a second harmonic that Feedback 0 does not have, the note unchanged.
- Index 100: the FM input spreads the spectrum (less than half of the level left in the note
  itself), the level unchanged.
- Sync: with the cable, the output repeats with the OscA's period (138.6 Hz, the note 1.89 times
  that): 95 % of its power or more on that period's harmonics, where without it there is next to
  none.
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
BASE = "2 109 8 64 64 24 0 0 0 0 0 "
C4 = 440 * 2 ** (-9 / 12)
SYNC = C4 * 2 ** (-11 / 12)                       # the OscA: Coarse 53
SYNC_CABLE = "0 2 3 0 1 0 1 \n"                  # the OscA into Sync


def record(rom, xml, patch, tmp):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", "1", "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    y = [v / 2 ** 23 for v in a[0::ch]]
    return y[n // 2:]


def crossings(y):
    """The rising zero crossings, between samples."""
    return [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]


def frequency(y):
    """A clean wave's frequency, from its first and last rising zero crossings (between samples)."""
    t = crossings(y)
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


def cents(f, ref):
    return 1200 * math.log2(f / ref)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    demo = open(os.path.join(HERE, "tzfm.pch")).read()
    assert BASE in demo and SYNC_CABLE in demo
    base = demo.replace(SYNC_CABLE, "")
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(pitch=64, fine=64, index=0, cv=0, feedback=0, sync=False):
            return record(rom, xml, (demo if sync else base).replace(BASE, f"2 109 8 {pitch} {fine} {index} {cv} {feedback} 0 0 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        rel = lambda y, f, ks: db(math.sqrt(sum(harmonic(y, f, k) ** 2 for k in ks)) / harmonic(y, f, 1))
        y = play()
        f = frequency(y)
        report("Pitch 64", abs(cents(f, C4)) < 3 and rel(y, f, range(2, 6)) < -35 and abs(peak(y) / 0.125 - 1) < 0.03,
               f"{f:.2f} Hz, {cents(f, C4):+.1f} cents; harmonics 2-5 {rel(y, f, range(2, 6)):.1f} dB; peak {peak(y):.4f}")
        for pitch, semis in ((76, 12), (52, -12), (71, 7)):
            fp = frequency(play(pitch=pitch))
            c = cents(fp, C4 * 2 ** (semis / 12))
            report(f"Pitch {pitch}", abs(c) < 3, f"{fp:.2f} Hz, {c:+.1f} cents from {semis:+d} semitones")
        for fine in (90, 38):
            ff = frequency(play(fine=fine))
            c = cents(ff, f) - (fine - 64)
            report(f"Fine {fine}", abs(c) < 1, f"{ff:.2f} Hz, {cents(ff, f):+.1f} cents ({c:+.2f} from {fine - 64:+d})")
        yf = play(feedback=100)
        ffb = frequency(yf)
        report("Feedback 100", rel(yf, ffb, (2,)) > rel(y, f, (2,)) + 20 and abs(cents(ffb, f)) < 3,
               f"second harmonic {rel(yf, ffb, (2,)):.1f} dB (Feedback 0: {rel(y, f, (2,)):.1f} dB), {cents(ffb, f):+.1f} cents")
        ym = play(index=100)
        left = harmonic(ym, f, 1) / harmonic(y, f, 1)
        report("Index 100", left < 0.5 and abs(peak(ym) / peak(y) - 1) < 0.03,
               f"{left:.2f} of the level left at the note, peak {peak(ym):.4f}")

        # Sync: the OscA at 138.6 Hz, the note 1.89 times that
        def on_sync(yy):
            """The share of the power on the OscA's period's harmonics (1-40)."""
            total = sum(v * v for v in yy) / len(yy) * 2
            return sum(harmonic(yy, SYNC, k) ** 2 for k in range(1, 41)) / total

        ys = play(sync=True)
        report("Sync", on_sync(ys) > 0.95 and on_sync(y) < 0.1,
               f"{100 * on_sync(ys):.1f} % of the power on the sync's harmonics (without the cable {100 * on_sync(y):.1f} %)")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
