#!/usr/bin/env python3
"""Checks the Circles (frame8's variant 23) in G1-Emu with the G1-Mods ROM.

    modules/circles/check_circles.py

drive.pch: an OscA's saw an octave under the note, through a Mixer at 36 (a sustained saw at full
level makes the resonators clip; at 20, as until 2026-12-14, the weakest partials sink under the
last bit), into In; a
MasterOsc into Master; Out on outputs 1 and 2; the note is C4. So the saw's harmonics k = 1, 2,
3... are at k * 130.8 Hz and the resonator's partials n at n * 261.6 Hz: the even k are on a
partial (n = k / 2), the odd ones between two. Each case plays 1.5 s and measures the last half:
- The partials: with Structure 0 the saw's even harmonics come out more than 15 dB above their
  odd neighbours, for partials 1 to 6.
- Pitch 76: the partials are an octave up, so now every fourth harmonic stands out.
- Structure 100: the partials are where the law puts them, f_n = f0 n (1 + 3.84 s^2 (n/16)^2): the
  fourth and the sixth stand out at the saw's harmonics 9 and 16, and harmonic 8, the fourth's
  place as a string, no longer does.
- Brightness 0, 64 and 127: the eighth partial rises with it against the first, by more than 8 dB
  over the knob. (By its gain's law, 1 - 2 (n / 16) (1 - b), it is silent at 0, and since
  2026-12-14 it is: until then the resonators clipped inside, and what was heard there was the
  clipping's.)
- Damping 110 against 30: the first partial's peak is more than 10 dB higher (it rings longer).
- Position 127 (struck in the middle): the second partial falls more than 10 dB against the
  first, compared with Position 30.
- Level 127 and 64: the peak in that proportion.
- The level, against Clavia's own: circles.pch (noise through an envelope, struck once, at its own
  knobs) peaks within 4 dB under to 1 dB over drive.pch's stock OscA alone on the outputs (since
  2026-12-14: -1.3 dB; until then the resonators clipped inside, 10 dB over).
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
BASE = "2 109 8 64 0 100 90 30 100 0 0 "
SAW = 440 * 2 ** (-21 / 12)         # the exciter: C3


def record(rom, xml, patch, tmp, whole=False, at=None):
    """at: the note that many seconds into the recording (else before it starts); the strike is then all in it on
    any road the note takes (with G1_MIDINOTE, the Micro's, an untimed note comes in early enough that the first
    part of the noise burst is before the recording)."""
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    timed = ["--note-at", str(at)] if at is not None else []
    subprocess.run([BIN, rom, pch, "--note", "60", *timed, "--seconds", "1.5", "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [v / 2 ** 23 for v in a[0::ch]][0 if whole else n // 2:]


def harmonics(y, count=20):
    """The levels of the saw's harmonics 1..count, in dB (index 0 unused)."""
    n = int(round(96000 / SAW * int(len(y) * SAW / 96000)))
    out = [0.0]
    for k in range(1, count + 1):
        w = 2 * math.pi * k * SAW / 96000
        re = sum(y[i] * math.cos(w * i) for i in range(n))
        im = sum(y[i] * math.sin(w * i) for i in range(n))
        out.append(20 * math.log10(max(2 * math.hypot(re, im) / n, 1e-9)))
    return out


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "drive.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(pitch=64, structure=0, brightness=100, damping=90, position=30, level=100):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {pitch} {structure} {brightness} {damping} {position} {level} 0 0 "), tmp)

        peak = lambda y: max(abs(v) for v in y)
        over = lambda h, k: h[k] - max(h[k - 1], h[k + 1])     # a harmonic above its two neighbours
        y = play()
        h = harmonics(y)
        stand = [over(h, 2 * n) for n in range(1, 7)]
        report("the partials", min(stand) > 15, "partials 1-6 above the harmonics next to them: " + " ".join(f"{v:+.0f}" for v in stand) + " dB")
        up = harmonics(play(pitch=76))
        four = [over(up, 4 * n) for n in (1, 2, 3)]
        between = [over(up, 4 * n + 2) for n in (1, 2, 3)]
        report("Pitch 76", min(four) > 15 and max(between) < 6,
               "harmonics 4, 8, 12 above their neighbours " + " ".join(f"{v:+.0f}" for v in four) + " dB, 6, 10, 14 " + " ".join(f"{v:+.0f}" for v in between))
        # Structure 100: by the law f_n = f0 n (1 + 3.84 s^2 (n/16)^2), s = 100/128, the fourth partial is at the
        # saw's harmonic 9.2 and the sixth at 16.0 (they were at 8 and 12 as a string's): those two stand out, and
        # the eighth harmonic, where the fourth partial was, does not
        place = lambda n: 2 * n * (1 + 3.84 * (100 / 128) ** 2 * (n / 16) ** 2)
        bell = harmonics(play(structure=100))
        fourth, sixth = round(place(4)), round(place(6))
        report("Structure 100", over(bell, 2) > 10 and over(bell, fourth) > 6 and over(bell, sixth) > 6 and over(bell, 8) < 0,
               f"the first partial still {over(bell, 2):+.0f} dB above its neighbours; the fourth, by the law at harmonic "
               f"{place(4):.1f}: harmonic {fourth} {over(bell, fourth):+.0f} dB; the sixth, at {place(6):.1f}: harmonic {sixth} "
               f"{over(bell, sixth):+.0f} dB; harmonic 8, the fourth's place as a string, {over(bell, 8):+.0f} dB")
        rel = [hh[16] - hh[2] for hh in (harmonics(play(brightness=v)) for v in (0, 64, 127))]
        report("Brightness", rel[0] < rel[1] < rel[2] and rel[2] - rel[0] > 8,
               "the eighth partial against the first at 0, 64, 127: " + " ".join(f"{v:+.1f}" for v in rel) + " dB")
        ring = harmonics(play(damping=110))[2] - harmonics(play(damping=30))[2]
        report("Damping", ring > 10, f"the first partial {ring:+.1f} dB at 110 from 30")
        mid = harmonics(play(position=127))
        drop = (mid[4] - mid[2]) - (h[4] - h[2])
        report("Position 127", drop < -10, f"the second partial against the first: {drop:+.1f} dB from Position 30")
        loud, soft = peak(play(damping=30, level=127)), peak(play(damping=30, level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"peak {loud:.4f} at 127, {soft:.4f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")

        stock = peak(record(rom, xml, base.replace("0 3 0 0 2 0 1 \n0 3 1 0 2 0 1 \n", "0 3 0 0 1 0 1 \n0 3 1 0 1 0 1 \n"), tmp))
        # circles.pch strikes with a burst of noise, so each strike's peak is that noise's: -18.7 to -27.4 dB over six
        # strike times on either model (2026-12-16). The loudest of six strikes is the patch's level
        strikes = [peak(record(rom, xml, open(os.path.join(HERE, "circles.pch")).read(), tmp, True, at=at))
                   for at in (0.05, 0.061, 0.073, 0.088, 0.097, 0.113)]
        rel = 20 * math.log10(max(strikes) / stock)
        report("the level", -4 < rel < 1, f"circles.pch peaks {rel:+.1f} dB against a stock OscA alone (the loudest of six "
               f"strikes; the softest {20 * math.log10(min(strikes) / stock):+.1f} dB)")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
