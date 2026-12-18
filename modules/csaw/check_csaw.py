#!/usr/bin/env python3
"""Checks the CSaw (frame8's variant 16) in G1-Emu with the G1-Mods ROM.

    modules/csaw/check_csaw.py

csaw.pch: a MasterOsc into Master, Out on outputs 1 and 2; the note is C4. Each case plays 1 s and
measures the last half second:
- Pitch 64: the master's note (261.63 Hz) within 3 cents, at an oscillator's level.
- Pitch 76, 52 and 71: an octave up, an octave down and a fifth up, within 3 cents.
- Fine 90 and 38: 26 cents up and down, within 1 cent.
- Width 0 and 127, Clean 0: the wave is held for 3 and for 62 or 63 samples of each period.
- Notch 0, 64 and 127, Clean 0: the held level is what the overdrive makes of -s (s = Notch / 128):
  2 x (0.75 - x^2 / 4) with x = -1.25 s held to -1, times Level, a quarter of the word.
- Level 127 and 64: the peak in that proportion.
- Clean 0, 64 and 127, two octaves up: what is not a harmonic of the note (the steps' aliasing)
  falls with it, by more than 8 dB at 127; the note and the peak unchanged.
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
BASE = "2 109 8 64 64 30 64 100 127 0 0 "
C4 = 440 * 2 ** (-9 / 12)
HALF = 0.5          # g1patchtest's samples are half the DSP's word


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
    """The wave's frequency, from its first and last rising zero crossings (one a period, between samples)."""
    t = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return 96000 * (len(t) - 1) / (t[-1] - t[0])


def held(y):
    """The longest run of equal samples and its value: the notch (the wave is flat nowhere else)."""
    best, at, run = 1, 0, 1
    for i in range(1, len(y)):
        run = run + 1 if y[i] == y[i - 1] else 1
        if run > best:
            best, at = run, i
    return best, y[at]


def inharmonic(y):
    """What of the wave is not at a harmonic of its note, in dB of the whole: the aliasing."""
    f = frequency(y)
    n = int(round(96000 / f * int(len(y) * f / 96000)))
    mean = sum(y[:n]) / n
    total = sum(v * v for v in y[:n]) / n
    at = 0.0
    for k in range(1, int(48000 / f) + 1):
        w = 2 * math.pi * k * f / 96000
        re = sum(y[i] * math.cos(w * i) for i in range(n))
        im = sum(y[i] * math.sin(w * i) for i in range(n))
        at += 2 * (re * re + im * im) / n / n
    return 10 * math.log10(max(total - mean * mean - at, 1e-15) / total)


def cents(f, ref):
    return 1200 * math.log2(f / ref)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "csaw.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(pitch=64, fine=64, width=30, notch=64, level=100, clean=127):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {pitch} {fine} {width} {notch} {level} {clean} 0 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        y = play()
        f = frequency(y)
        report("Pitch 64", abs(cents(f, C4)) < 3 and 0.08 < peak(y) < 0.125,
               f"{f:.2f} Hz, {cents(f, C4):+.1f} cents; peak {peak(y):.4f} (an oscillator's: 0.125)")
        for pitch, semis in ((76, 12), (52, -12), (71, 7)):
            fp = frequency(play(pitch))
            c = cents(fp, C4 * 2 ** (semis / 12))
            report(f"Pitch {pitch}", abs(c) < 3, f"{fp:.2f} Hz, {c:+.1f} cents from {semis:+d} semitones")
        for fine in (90, 38):
            ff = frequency(play(fine=fine))
            c = cents(ff, f) - (fine - 64)
            report(f"Fine {fine}", abs(c) < 1, f"{ff:.2f} Hz, {cents(ff, f):+.1f} cents ({c:+.2f} from {fine - 64:+d})")
        short, long_ = held(play(width=0, clean=0))[0], held(play(width=127, clean=0))[0]
        report("Width", short == 3 and long_ in (62, 63), f"held for {short} samples at 0, {long_} at 127")
        for notch in (0, 64, 127):
            n, v = held(play(notch=notch, clean=0))
            x = max(-1.0, -1.25 * notch / 128)
            want = 2 * x * (0.75 - x * x / 4) * (100 / 128) / 4 * HALF
            report(f"Notch {notch}", abs(v - want) < 0.002, f"held at {v:+.4f} for {n} samples (the overdrive of -s: {want:+.4f})")
        loud, soft = peak(play(level=127)), peak(play(level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"peak {loud:.4f} at 127, {soft:.4f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")
        raw, half, clean = (play(pitch=88, clean=v) for v in (0, 64, 127))
        a0, a1, a2 = inharmonic(raw), inharmonic(half), inharmonic(clean)
        c = cents(frequency(clean), frequency(raw))
        report("Clean", a2 < a1 < a0 and a2 < a0 - 8 and abs(c) < 3 and abs(peak(clean) / peak(raw) - 1) < 0.05,
               f"not a harmonic: {a0:.1f} dB of the wave at 0, {a1:.1f} at 64, {a2:.1f} at 127; {c:+.1f} cents, "
               f"peak {peak(clean):.4f} and {peak(raw):.4f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
