#!/usr/bin/env python3
"""Checks the TZFM (frame8's variant 2) in G1-Emu with the G1-Mods ROM.

    modules/tzfm/check_tzfm.py

tzfm.pch: a MasterOsc into Master, an OscA (11 semitones under the note, a sine) into FM and Sync,
Out on outputs 1 and 2; the note is C4. Each case plays 1 s and measures the last half second, but
for Lag's, which follow the pitch through the whole run:
- Pitch 64, Index 0: the master's note (261.63 Hz) within 3 cents, a sine (harmonics 2-5 more
  than 35 dB down), at an oscillator's level (a quarter of the word).
- Pitch 76, 52 and 71: an octave up, an octave down and a fifth up, within 3 cents (the
  routine's table and shifts).
- Fine 90 and 38: 26 cents up and down, within 1 cent (the routine's quadratic).
- Feedback 100: a second harmonic that Feedback 0 does not have, the note unchanged.
- Index 100: the FM input spreads the spectrum (less than half of the level left in the note
  itself), the level unchanged.
- Lag: the master's pitch goes up an octave at 0.4 s and back at 0.9 s (its Coarse, live; the
  MasterOsc smooths a knob's change itself, so at Lag 0 the oscillator, following it at once, is
  within 0.1 semitone of the new note only some 100 ms later). Lag 0 is the reference: there within
  150 ms. Lag 61 (a time constant of 32 ms) arrives late: 50 ms after the step more than a semitone
  further off than Lag 0, within 0.1 semitone 50 to 300 ms after Lag 0, about as late going up as
  going down (the lag is in the pitch: within 30 %). Lag 85 (128 ms) is later still. None goes past
  the new note by more than 0.1 semitone.
- Sync Off: the note (261.6 Hz) is what sounds, as with nothing in Sync. Hard: the output repeats
  with the OscA's period (138.6 Hz; 95 % of its power or more on that period's harmonics, where
  Off has much less). Soft: as near a multiple of it as the note is (1.89 times), it locks to it:
  the strongest harmonic is the second (277.2 Hz), and the note's own frequency is gone.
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
BASE = "2 109 8 64 64 24 0 0 0 0 0 "
C4 = 440 * 2 ** (-9 / 12)
SYNC = C4 * 2 ** (-11 / 12)                       # the OscA: Coarse 53
STEP_UP, STEP_DOWN = 0.4, 0.9                     # the master's octave, live


def record(rom, xml, patch, tmp, seconds=1, extra=(), whole=False):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", str(seconds), "--wav", wav, *extra], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    y = [v / 2 ** 23 for v in a[0::ch]]
    return y if whole else y[n // 2:]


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


def settle(y, at, target, within):
    """Seconds from `at` until the pitch (a period's, between rising crossings) stays within `within`
    semitones of `target`, its distance 50 ms after `at`, and how far it went past the target (semitones,
    the way it moved)."""
    t = crossings(y)
    periods = [((a + b) / 2 / 96000, 96000 / (b - a)) for a, b in zip(t, t[1:]) if a / 96000 > at]
    off = [(s, 12 * math.log2(f / target)) for s, f in periods]
    way = -1 if off[0][1] < 0 else 1            # where it comes from: below (-1) or above
    last_out = max((s for s, d in off if abs(d) > within), default=at)
    at50 = abs(min(off, key=lambda p: abs(p[0] - at - 0.05))[1])
    past = max(0, max(-way * d for _, d in off))
    return last_out - at, at50, past


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "tzfm.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def patch(pitch=64, fine=64, index=0, cv=0, feedback=0, lag=0, sync=0):
            return base.replace(BASE, f"2 109 8 {pitch} {fine} {index} {cv} {feedback} {lag} {sync} 0 ")

        def play(**kw):
            return record(rom, xml, patch(**kw), tmp)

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

        # Lag: the master an octave up at STEP_UP and back at STEP_DOWN
        steps = ("--param-at", f"{STEP_UP}:1:4:0:76", "--param-at", f"{STEP_DOWN}:1:4:0:64")
        runs = {}
        for lag in (0, 61, 85):
            yl = record(rom, xml, patch(lag=lag), tmp, seconds=1.4, extra=steps, whole=True)
            runs[lag] = (settle(yl[:int(STEP_DOWN * 96000)], STEP_UP, 2 * f, 0.1), settle(yl, STEP_DOWN, f, 0.1))
        (up0, up50_0, past_u), (down0, down50_0, past_d) = runs[0]
        report("Lag 0", up0 < 0.15 and down0 < 0.15 and max(past_u, past_d) < 0.1,
               f"within 0.1 semitone {1000 * up0:.0f} ms after the step up, {1000 * down0:.0f} ms after the step down (the MasterOsc's own smoothing)")
        (up, up50, past_u), (down, down50, past_d) = runs[61]
        late_u, late_d = up - up0, down - down0
        report("Lag 61", up50 > up50_0 + 1 and down50 > down50_0 + 1 and 0.05 < late_u < 0.3 and 0.05 < late_d < 0.3
               and abs(late_u / late_d - 1) < 0.3 and max(past_u, past_d) < 0.1,
               f"50 ms after the step {up50:.2f} and {down50:.2f} semitones off (Lag 0: {up50_0:.2f}, {down50_0:.2f}); "
               f"within 0.1 semitone {1000 * late_u:.0f} ms after Lag 0 going up, {1000 * late_d:.0f} ms going down; past it {max(past_u, past_d):.2f}")
        (up85, _, past_u), (down85, _, past_d) = runs[85]
        report("Lag 85", up85 > up + 0.05 and down85 > down + 0.05 and max(past_u, past_d) < 0.1,
               f"within 0.1 semitone {1000 * (up85 - up0):.0f} ms after Lag 0 going up, {1000 * (down85 - down0):.0f} ms going down")

        # Sync: the OscA at 138.6 Hz, the note 1.89 times that
        def on_sync(yy):
            """The share of the power on the OscA's period's harmonics (1-40)."""
            total = sum(v * v for v in yy) / len(yy) * 2
            return sum(harmonic(yy, SYNC, k) ** 2 for k in range(1, 41)) / total

        yo, yh, ys = (play(sync=s) for s in (0, 1, 2))
        report("Sync Off", abs(cents(frequency(yo), C4)) < 3 and on_sync(yo) < 0.5,
               f"{frequency(yo):.2f} Hz; {100 * on_sync(yo):.0f} % on the sync's harmonics")
        report("Sync Hard", on_sync(yh) > 0.95, f"{100 * on_sync(yh):.1f} % on the sync's harmonics")
        h = [harmonic(ys, SYNC, k) for k in range(1, 6)]
        report("Sync Soft", on_sync(ys) > 0.95 and max(range(5), key=lambda k: h[k]) == 1 and harmonic(ys, C4, 1) < 0.2 * h[1],
               f"{100 * on_sync(ys):.1f} % on the sync's harmonics, its 1-5 at " + " ".join(f"{db(v / h[1]):.0f}" for v in h)
               + f" dB; at the note itself {db(harmonic(ys, C4, 1) / h[1]):.0f} dB")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
