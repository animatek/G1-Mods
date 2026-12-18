#!/usr/bin/env python3
"""Checks the Triple (frame8's variant 21) in G1-Emu with the G1-Mods ROM.

    modules/triple/check_triple.py

triple.pch: a MasterOsc into Master, Out on outputs 1 and 2; the note is C4. Each case plays 1 s
and measures the last half second. With Int2 and Int3 at 127 the second and third oscillators are
exactly two octaves up, so everything is a harmonic of the note:
- The note: the master's (261.63 Hz) within 3 cents; Pitch 76 and 52 an octave up and down, Fine
  90 and 38 26 cents up and down within 1 cent.
- The shapes, by the note's second and third harmonics (the first oscillator's): a saw has both
  (1/2 and 1/3), a square and a triangle no second (a square's third 1/3, a triangle's 1/9), a
  sine neither.
- The intervals: at 127 the fourth harmonic (the other two oscillators) is stronger than the
  first; at 0 the tone two octaves under the note is; at the table's fifth (+7 semitones) there
  is a tone a fifth above the note, and none at Int 127.
- Level 127 and 64: the peak in that proportion.
- Clean on against off, saws, ten, twelve and fourteen semitones up: what is not a harmonic of
  the note falls by more than 6 dB, on the three's average.
- Clean's level: a band-limited saw and square within half a dB of the plain ones.
Exit code 0 when all hold.
"""
import importlib.util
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
BASE = "2 109 8 64 64 0 66 62 100 1 0 "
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


def frequency(y, near):
    """The wave's frequency within 4 % of `near`: the lag where it is most like itself, then its
    fundamental's phase in the first and the second half (how far it turns in between)."""
    n = len(y) // 2
    mid = 96000 / near
    lags = range(int(mid * 0.96), int(mid * 1.04) + 2)
    c = {lag: sum(y[i] * y[i + lag] for i in range(n)) for lag in lags}
    best = max(lags[1:-1], key=lambda lag: c[lag])
    a, b, d = c[best - 1], c[best], c[best + 1]
    f = 96000 / (best + 0.5 * (a - d) / (a - 2 * b + d))
    for _ in range(2):
        w = 2 * math.pi * f / 96000
        turn = [math.atan2(sum(y[k + i] * math.sin(w * (k + i)) for i in range(n)),
                           sum(y[k + i] * math.cos(w * (k + i)) for i in range(n))) for k in (0, n)]
        d = (turn[0] - turn[1] + math.pi) % (2 * math.pi) - math.pi
        f += d / (2 * math.pi) * 96000 / n
    return f


def level(y, f):
    """The level at the frequency f, in dB (a correlation over whole periods of f)."""
    n = int(round(96000 / f * int(len(y) * f / 96000)))
    w = 2 * math.pi * f / 96000
    re = sum(y[i] * math.cos(w * i) for i in range(n))
    im = sum(y[i] * math.sin(w * i) for i in range(n))
    return 20 * math.log10(max(2 * math.hypot(re, im) / n, 1e-9))


def inharmonic(y, f):
    """What of the wave is not at a harmonic of f, in dB of the whole: the aliasing."""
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
    base = open(os.path.join(HERE, "triple.pch")).read()
    assert BASE in base
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    spec = importlib.util.spec_from_file_location("triple_build", os.path.join(HERE, "build.py"))
    table = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(table)
    fifth = 2 * table.INTERVALS.index(round(7 / 12 * 2 ** 19))      # the knob at the table's +7 semitones
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(pitch=64, fine=64, shape=0, int2=127, int3=127, level=100, clean=1):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {pitch} {fine} {shape} {int2} {int3} {level} {clean} 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        y = play()
        f = frequency(y, C4)
        report("the note", abs(cents(f, C4)) < 3 and 0.06 < peak(y) < 0.125,
               f"{f:.2f} Hz, {cents(f, C4):+.1f} cents; peak {peak(y):.4f} (an oscillator's: 0.125)")
        for pitch, semis in ((76, 12), (52, -12)):
            ref = C4 * 2 ** (semis / 12)
            fp = frequency(play(pitch), ref)
            report(f"Pitch {pitch}", abs(cents(fp, ref)) < 3, f"{fp:.2f} Hz, {cents(fp, ref):+.1f} cents from {semis:+d} semitones")
        for fine in (90, 38):
            ff = frequency(play(fine=fine), f * 2 ** ((fine - 64) / 1200))
            c = cents(ff, f) - (fine - 64)
            report(f"Fine {fine}", abs(c) < 1, f"{ff:.2f} Hz, {cents(ff, f):+.1f} cents ({c:+.2f} from {fine - 64:+d})")
        want = {0: (-6.0, -9.5), 1: (None, -9.5), 2: (None, -19.1), 3: (None, None)}
        names = ["saw", "square", "triangle", "sine"]
        for shape in range(4):
            s = play(shape=shape)
            got = [level(s, k * f) - level(s, f) for k in (2, 3)]
            good = all((g < -35) if w is None else abs(g - w) < 2 for g, w in zip(got, want[shape]))
            report(f"Shape {shape}", good, f"a {names[shape]}: the second and third harmonics {got[0]:+.1f} and {got[1]:+.1f} dB of the first")
        up = level(y, 4 * f) - level(y, f)
        down_y = play(int2=0, int3=0)
        down = level(down_y, f / 4) - level(down_y, f)
        fy = play(int2=fifth, int3=fifth)
        at = [level(v, f * 2 ** (7 / 12)) - level(v, f) for v in (fy, y)]
        report("the intervals", up > 0 and down > 0 and at[0] > 0 and at[1] < -30,
               f"Int 127: two octaves up {up:+.1f} dB of the note; Int 0: two octaves down {down:+.1f} dB; "
               f"Int {fifth}: a fifth up {at[0]:+.1f} dB (Int 127: {at[1]:+.1f})")
        loud, soft = peak(play(shape=3, level=127)), peak(play(shape=3, level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"peak {loud:.4f} at 127, {soft:.4f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")
        # at three pitches: how much one of them shows moves a dB either way with where the oscillators stand
        # when the note comes (5.8 to 7.4 over nine builds at Pitch 76 alone)
        pairs = []
        for knob in (74, 76, 78):
            on = play(pitch=knob)
            f2 = frequency(on, C4 * 2 ** ((knob - 64) / 12))
            pairs.append((inharmonic(play(pitch=knob, clean=0), f2), inharmonic(on, f2)))
        a0, a1 = (sum(v) / len(v) for v in zip(*pairs))
        report("Clean", a1 < a0 - 6, f"not a harmonic, the mean of Pitch 74, 76 and 78: {a0:.1f} dB of the wave off, {a1:.1f} on "
                                     f"(each: {', '.join(f'{x - y:.1f}' for x, y in pairs)} dB better)")
        # a band-limited saw and square are as loud as the plain ones (a little apart, so no fixed phase counts): the
        # shapes' harmonics above do not tell a shape that has lost half its level
        rms = lambda y: math.sqrt(sum(v * v for v in y) / len(y))
        levels = [20 * math.log10(rms(play(shape=shape, int2=66, int3=62, clean=1)) / rms(play(shape=shape, int2=66, int3=62, clean=0)))
                  for shape in (0, 1)]
        report("Clean's level", all(abs(v) < 0.5 for v in levels),
               f"band-limited against plain: a saw {levels[0]:+.2f} dB, a square {levels[1]:+.2f} dB")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
