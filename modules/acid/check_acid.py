#!/usr/bin/env python3
"""Checks the Acid (frame8's variant 19) in G1-Emu with the G1-Mods ROM.

    modules/acid/check_acid.py

acid.pch: an OscA's saw into In, a Keyboard's note into CV, Out on output 1 and the saw as it is
on output 2. Each case plays 1 s and measures the last half second, harmonic by harmonic of the
saw, the filter's gain being output 1 against output 2:
- Cutoff 127, Reso 0: the first harmonic comes through within 1.5 dB and the gain falls evenly from
  there, by 8 to 12 dB at the eighth (2.8 kHz): this ladder's stages load each other, so without
  resonance it rolls off long before its cutoff, which is where the resonance sits.
- Cutoff 30 (350 Hz): the gain falls by more than 40 dB from the first harmonic to the eighth.
- Reso 110: the filter lifts the harmonic nearest its cutoff, 100 Hz * 2^(7.644 * Cutoff / 127),
  at Cutoff 50, 64 and 80 (the harmonic lifted most is that one, or its neighbour), by more
  than 10 dB against Reso 0.
- KBT 127: an octave up the note, the same harmonic is lifted (the cutoff followed the note);
  at KBT 0 it is the harmonic half as high.
- Drive 127 against 0: more than half as much RMS again (the soft clip holds it).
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
BASE = "2 109 8 64 40 0 0 0 0 0 0 "


def record(rom, xml, patch, tmp, note=60):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", str(note), "--seconds", "1", "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch][n // 2:], a[1::ch][n // 2:]


def frequency(y):
    """A saw's frequency, from its first and last rising zero crossings (between samples)."""
    t = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return 96000 * (len(t) - 1) / (t[-1] - t[0])


def harmonics(y, f0, count=16):
    """The levels of the first harmonics of f0, in dB (a correlation over whole periods)."""
    n = int(round(96000 / f0 * int(len(y) * f0 / 96000)))
    out = []
    for k in range(1, count + 1):
        w = 2 * math.pi * k * f0 / 96000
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
    base = open(os.path.join(HERE, "acid.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(cutoff=64, reso=0, kbt=0, drive=0, note=64):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {cutoff} {reso} {kbt} {drive} 0 0 0 0 "), tmp, note)

        rms = lambda y: math.sqrt(sum(v * v for v in y) / len(y))
        cut = lambda v: 100 * 2 ** (7.644 * v / 127)

        def gain(f, count=16, **knobs):
            out, saw = play(**knobs)
            return [a - b for a, b in zip(harmonics(out, f, count), harmonics(saw, f, count))]

        through, saw = play(cutoff=127)
        f0 = frequency(saw)
        g = gain(f0, 8, cutoff=127)
        report("Cutoff 127", abs(g[0]) < 1.5 and all(a > b for a, b in zip(g, g[1:])) and -12 < g[7] < -8,
               f"the saw at {f0:.1f} Hz; the gain at harmonics 1-8: " + " ".join(f"{v:+.1f}" for v in g) + " dB")
        low = gain(f0, 8, cutoff=30)
        report("Cutoff 30", low[7] - low[0] < -40, f"the gain {low[0]:+.1f} dB at the first harmonic, {low[7]:+.1f} at the eighth ({cut(30):.0f} Hz)")
        for v in (50, 64, 80):
            lift = [a - b for a, b in zip(gain(f0, cutoff=v, reso=110), gain(f0, cutoff=v))]
            most = max(range(16), key=lambda k: lift[k]) + 1
            want = cut(v) / f0
            report(f"Reso 110, Cutoff {v}", abs(most - want) <= 1 and lift[most - 1] > 10,
                   f"harmonic {most} lifted most, {lift[most - 1]:+.1f} dB (the cutoff {cut(v):.0f} Hz: harmonic {want:.1f})")
        where = {}
        for kbt in (127, 0):
            for note in (64, 76):
                f = f0 * 2 ** ((note - 64) / 12)
                (wet, saw_w), (dry, saw_d) = play(reso=110, kbt=kbt, note=note), play(kbt=kbt, note=note)
                plain = harmonics(dry, f)
                lift = [(a - b) - (c - d) for a, b, c, d in zip(harmonics(wet, f), harmonics(saw_w, f), plain, harmonics(saw_d, f))]
                # a harmonic the filter leaves under -100 dB is its own noise, which resonance raises as well:
                # at E5 the sixteenth read 20 dB "lifted", -109 against -129, level with the second's real 20
                heard = [k for k in range(16) if plain[k] > -100]
                where[kbt, note] = max(heard, key=lambda k: lift[k]) + 1
        good = where[127, 76] == where[127, 64] and abs(where[0, 76] - where[0, 64] / 2) <= 1 and where[0, 76] < where[0, 64]
        report("KBT", good, f"the harmonic lifted most at E4 and E5: {where[127, 64]} and {where[127, 76]} at KBT 127, "
                            f"{where[0, 64]} and {where[0, 76]} at KBT 0")
        loud, plain = rms(play(cutoff=127, drive=127)[0]), rms(through)
        report("Drive 127", loud > 1.5 * plain, f"RMS {loud:.4f} (Drive 0: {plain:.4f})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
