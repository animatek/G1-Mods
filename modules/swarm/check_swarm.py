#!/usr/bin/env python3
"""Checks the Swarm (frame8's variant 17) in G1-Emu with the G1-Mods ROM.

    modules/swarm/check_swarm.py

swarm.pch: a MasterOsc into Master, Out on outputs 1 and 2; the note is C4. Each case plays 1 s and
measures the last half second:
- Detune 0: the seven saws are one note, the master's (261.63 Hz) within 3 cents, at an
  oscillator's level; Pitch 76, 52 and 71 an octave up, an octave down and a fifth up within 3
  cents; Fine 90 and 38 26 cents up and down within 1 cent.
- Detune 127: the outermost saws, 3 * 0.047 * (127/128)^2 of the note above and below it, are
  there at about the middle one's level; at Detune 0 there is next to nothing there.
- HP 127 against 0: the note's fundamental falls by more than 12 dB (the highpass is at ten
  times the note).
- Drive 127 against 0: the wave is fuller (its RMS more than half as much again).
- Level 127 and 64: the peak in that proportion.
- Clean on against off, two octaves up and Drive 0 (the overdrive makes aliasing of its own): what
  is not a harmonic of the note (the wraps' aliasing) falls by more than 6 dB.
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
BASE = "2 109 8 64 64 40 20 30 100 1 0 "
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
    fundamental's phase. (Seven saws cross zero more than once a period.)"""
    n = len(y) // 2
    def like(lag):
        return sum(y[i] * y[i + lag] for i in range(n))
    mid = 96000 / near
    lags = range(int(mid * 0.96), int(mid * 1.04) + 2)
    c = {lag: like(lag) for lag in lags}
    best = max(lags[1:-1], key=lambda lag: c[lag])
    a, b, d = c[best - 1], c[best], c[best + 1]
    f = 96000 / (best + 0.5 * (a - d) / (a - 2 * b + d))
    # then by its fundamental's phase in the first and the second half: how far it turns in between
    half = len(y) // 2
    for _ in range(2):
        w = 2 * math.pi * f / 96000
        turn = [math.atan2(sum(y[k + i] * math.sin(w * (k + i)) for i in range(half)),
                           sum(y[k + i] * math.cos(w * (k + i)) for i in range(half))) for k in (0, half)]
        d = (turn[0] - turn[1] + math.pi) % (2 * math.pi) - math.pi
        f += d / (2 * math.pi) * 96000 / half
    return f


def level(y, f):
    """The level at the frequency f (a correlation with it over the whole half second)."""
    w = 2 * math.pi * f / 96000
    re = sum(v * math.cos(w * i) for i, v in enumerate(y))
    im = sum(v * math.sin(w * i) for i, v in enumerate(y))
    return 2 * math.hypot(re, im) / len(y)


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
    base = open(os.path.join(HERE, "swarm.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(pitch=64, fine=64, detune=0, hp=20, drive=30, level=100, clean=1):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {pitch} {fine} {detune} {hp} {drive} {level} {clean} 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        rms = lambda y: math.sqrt(sum(v * v for v in y) / len(y))
        y = play()
        f = frequency(y, C4)
        report("Pitch 64", abs(cents(f, C4)) < 3 and 0.06 < peak(y) < 0.125,
               f"{f:.2f} Hz, {cents(f, C4):+.1f} cents; peak {peak(y):.4f} (an oscillator's: 0.125)")
        for pitch, semis in ((76, 12), (52, -12), (71, 7)):
            ref = C4 * 2 ** (semis / 12)
            fp = frequency(play(pitch), ref)
            report(f"Pitch {pitch}", abs(cents(fp, ref)) < 3, f"{fp:.2f} Hz, {cents(fp, ref):+.1f} cents from {semis:+d} semitones")
        for fine in (90, 38):
            ff = frequency(play(fine=fine), f * 2 ** ((fine - 64) / 1200))
            c = cents(ff, f) - (fine - 64)
            report(f"Fine {fine}", abs(c) < 1, f"{ff:.2f} Hz, {cents(ff, f):+.1f} cents ({c:+.2f} from {fine - 64:+d})")
        wide = play(detune=127)
        out = 3 * 0x060000 / 2 ** 23 * (127 / 128) ** 2
        up, down, mid = (db(level(wide, f * (1 + k * out))) for k in (1, -1, 0))
        none = db(level(y, f * (1 + out))) - db(level(y, f))
        report("Detune 127", abs(up - mid) < 8 and abs(down - mid) < 8 and none < -20,
               f"the outermost saws {out:+.1%} from the note: {up - mid:+.1f} and {down - mid:+.1f} dB of the middle one's "
               f"(Detune 0: {none:+.1f} dB there)")
        thin = db(level(play(hp=127), f)) - db(level(play(hp=0), f))
        report("HP 127", thin < -12, f"the fundamental {thin:+.1f} dB from HP 0's")
        full, plain = rms(play(drive=127)), rms(play(drive=0))
        report("Drive 127", full > 1.5 * plain, f"RMS {full:.4f} (Drive 0: {plain:.4f})")
        loud, soft = peak(play(level=127)), peak(play(level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"peak {loud:.4f} at 127, {soft:.4f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")
        on = play(pitch=88, drive=0)
        f2 = frequency(on, C4 * 4)
        a0, a1 = inharmonic(play(pitch=88, drive=0, clean=0), f2), inharmonic(on, f2)
        report("Clean", a1 < a0 - 6, f"not a harmonic: {a0:.1f} dB of the wave off, {a1:.1f} on")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
