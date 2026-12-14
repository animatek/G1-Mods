#!/usr/bin/env python3
"""Checks Monk (frame8's variant 32) in G1-Emu with the G1-Mods ROM.

    modules/monk/check_monk.py

monk.pch: a MasterOsc into Master, a note at 0.1 s. The voice is a strike every period into five
resonators, so what comes out is known line by line: the period is a whole number of samples,
and each harmonic's level is what the five resonators, with the coefficients the module's slow
jobs work out (written here again in floats), give at its frequency. Each case compares the
harmonics that count (those above a twentieth of the strongest, up to 6 kHz).
- The patch as it is (Breath 0 here and below, the voice alone): the period, and the harmonics.
- Vowel 0, 32, 96 and 127; Head 0 and 127.
- Breath: a noise into all five resonators. The voice repeats every period exactly, so a sample
  less the one a period before is the noise's alone (twice its power): with Breath 0 nothing;
  at oo, ah and ee its level against the voice, about half of it at Breath 64 (the high resonators'
  part by the square: their strike and the noise both follow the knob); it follows the vowel
  (at 600 Hz, oo's second formant, louder at oo than at ee; at 2950 Hz, ee's third, louder at ee);
  the breath's high resonators hiss at 4950 Hz.
- The Vowel input: a Constant, with Vowel at 0 and Vowel CV at 127.
- Pitch 76 and 52, Fine 127, Level 50; nothing in Master: E4.
Exit code 0 when all hold.
"""
import cmath
import math
import os
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.path.join(EMU, "build", "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
FS = 96000
BASE = "1 109 8 64 0 64 64 64 64 100 0 "        # Monk's line in monk.pch's ParameterDump
BREATH_DB = (-6, 6)                             # Breath 127's noise against the voice, at Pitch 64, oo, ah and ee
PATH = 0.4951                                   # the way out of the synth: half, by the output module's 127 of 128
hz = lambda note: 440 * 2 ** ((note - 69) / 12)


def harmonics(vowel, head, breath, level, period, count):
    """What the module's five resonators give each harmonic of a strike every `period` samples, by the
    coefficients its slow jobs work out: build.py's tables and laws, monk.asm's sums."""
    import build as B
    tabs = B.tables()
    scale = 2 * (0.375 + head * round(0.25 / 127 * 2 ** 23) / 2 ** 23)
    place = min(vowel, 127 / 128) * 32
    idx, fr = int(place), place - int(place)
    res = []
    for f in range(3):
        th = (tabs[f][idx] + (tabs[f][idx + 1] - tabs[f][idx]) * fr) * scale
        u, r = th * th, B.loss(B.BANDWIDTH[f])
        res.append((th * B.STRIKE / 4, r * (1 - u / 32 + u * u / 6144), r * r))
    for (f, bw), top in zip(B.BREATH, (B.STRIKE * math.sin(2 * math.pi * f / FS) for f, _ in B.BREATH)):
        r = B.loss(bw)
        res.append((breath * round(top / 127 * 2 ** 23) / 2 ** 23, r * math.cos(2 * math.pi * f / FS), r * r))
    out = []
    for k in range(1, count + 1):
        z = cmath.exp(-2j * math.pi * k / period)
        h = sum(be / (1 - 2 * ah * z + ab * z * z) for be, ah, ab in res)
        dc = (1 - z) / (1 - (1 - 2 * math.pi * 5 / FS) * z)
        out.append(2 / period * abs(h * dc) * level / 128 * 2 * PATH)
    return out


def measured(x, period, count, start=0.4):
    """The levels of the first harmonics of a wave that repeats every `period` samples: over a whole number of
    periods, so each harmonic is read at its own place and nowhere else."""
    a = int(start * FS)
    n = (len(x) - a) // period * period
    seg = x[a:a + n]
    out = []
    for k in range(1, count + 1):
        w = 2 * math.pi * k / period
        c = sum(v * math.cos(w * i) for i, v in enumerate(seg))
        s = sum(v * math.sin(w * i) for i, v in enumerate(seg))
        out.append(2 * math.hypot(c, s) / n)
    return out


def period_of(x, near, start=0.4):
    """The whole number of samples after which x repeats best, within 3 of `near`."""
    a = int(start * FS)
    seg = x[a:a + 20000]
    def miss(n):
        return sum((p - q) ** 2 for p, q in zip(seg, seg[n:]))
    return min(range(near - 3, near + 4), key=miss)


def comb(x, period, start=0.4):
    """x less x a period before: a voice that repeats every period leaves nothing, a noise twice its power."""
    a = int(start * FS)
    return [x[i] - x[i - period] for i in range(a, len(x))]


def rms(x):
    return math.sqrt(sum(v * v for v in x) / len(x))


def band(x, f, q=4.0):
    """The RMS of x through a band-pass at f Hz (a biquad, 0 dB at f)."""
    w = 2 * math.pi * f / FS
    al = math.sin(w) / (2 * q)
    b0, a1, a2 = al / (1 + al), -2 * math.cos(w) / (1 + al), (1 - al) / (1 + al)
    y1 = y2 = x1 = x2 = 0.0
    acc = 0.0
    for v in x:
        y = b0 * (v - x2) - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, y
        acc += y * y
    return math.sqrt(acc / len(x))


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "m." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    return [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3 * ch)]


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    shipped = open(os.path.join(HERE, "monk.pch")).read()
    assert BASE in shipped
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def with_constant(patch, value):
        """The patch with a Constant (value, unipolar) into Vowel, as module 5."""
        patch = patch.replace("3 1 0 0 \n[/ModuleDump]", "3 1 0 0 \n5 43 0 26 \n[/ModuleDump]", 1)
        patch = patch.replace("0 1 0 0 4 0 1 \n", "0 1 0 0 4 0 1 \n0 1 1 0 5 0 1 \n", 1)
        patch = patch.replace("2 4 3 127 0 0 \n", f"2 4 3 127 0 0 \n5 43 2 {value} 1 \n", 1)
        patch = patch.replace("3 Keyboard\n", "3 Keyboard\n5 Constant\n", 1)
        assert f"5 43 2 {value} 1 " in patch and "0 1 1 0 5 0 1 " in patch and "5 Constant" in patch and "5 43 0 26 " in patch
        return patch

    with tempfile.TemporaryDirectory() as tmp:
        def case(what, vowel=64, cv=0, head=64, breath=0, pitch=64, fine=64, level=100, patch=None, f=hz(60), sung=None):
            """sung: the vowel the module is to end at, 0..1 (the knob's alone unless its input moves it)."""
            line = f"1 109 8 {vowel} {cv} {head} {breath} {pitch} {fine} {level} 0 "
            x = record(rom, xml, (patch or shipped).replace(BASE, line), tmp, "--note", "60", "--note-at", "0.1", "--seconds", "1.2")
            want_period = int(FS / f)
            period = period_of(x, want_period)
            count = int(6000 * period / FS)
            want = harmonics(vowel / 128 if sung is None else sung, head, breath, level, period, count)
            got = measured(x, period, count)
            floor = max(want) / 20
            off = max(abs(g / w - 1) for g, w in zip(got, want) if w > floor)
            strongest = max(range(count), key=lambda k: got[k]) + 1
            report(what, period in (want_period, want_period - 1) and off < 0.03,
                   f"a period of {period} samples ({FS / period:.2f} Hz for {f:.2f}); the {sum(w > floor for w in want)} harmonics "
                   f"that count are off by at most {off * 100:.2f} %; the strongest is harmonic {strongest}, {strongest * FS / period:.0f} Hz")

        case("the patch as it is")
        for v in (0, 32, 96, 127):
            case(f"Vowel {v}", vowel=v)
        case("Head 0", head=0)
        case("Head 127", head=127)
        # Breath: the noise, by the comb (a sample less the one a period before)
        db = lambda v: 20 * math.log10(max(v, 1e-12))
        play = lambda vowel, breath: record(rom, xml, shipped.replace(BASE, f"1 109 8 {vowel} 0 64 {breath} 64 64 100 0 "), tmp,
                                            "--note", "60", "--note-at", "0.1", "--seconds", "1.2")
        period = int(FS / hz(60))
        noise = {}
        for vowel, name in ((0, "oo"), (64, "ah"), (127, "ee")):
            voice = play(vowel, 0)
            left = rms(comb(voice, period)) / rms(voice[int(0.4 * FS):])
            d127, d64 = comb(play(vowel, 127), period), comb(play(vowel, 64), period)
            noise[name] = d127
            got, half = db(rms(d127) / math.sqrt(2) / rms(voice[int(0.4 * FS):])), db(rms(d64) / rms(d127))
            report(f"Breath at {name}", left < 1e-3 and BREATH_DB[0] < got < BREATH_DB[1] and -8 < half < -5.5,
                   f"Breath 0 leaves {db(left):.0f} dB of the voice past the comb; Breath 127's noise {got:+.1f} dB against the "
                   f"voice; Breath 64's {half:+.1f} dB against 127's")
        at600, at2950 = (db(band(noise["oo"], f, 8) / band(noise["ee"], f, 8)) for f in (600, 2950))
        hiss = db(band(noise["ah"], 4950) / band(noise["ah"], 6500))
        report("Breath follows the vowel", at600 > 6 and at2950 < -6 and hiss > 3,
               f"at 600 Hz oo's noise is {at600:+.1f} dB against ee's, at 2950 Hz {at2950:+.1f} dB; at ah, 4950 Hz is "
               f"{hiss:+.1f} dB against 6500 Hz")
        # a Constant of 64 is 64/128 of a quarter; the input counts four times, by Vowel CV's 127/128
        case("Vowel 0, Vowel CV 127, a Constant of 64 at the input", vowel=0, cv=127, patch=with_constant(shipped, 64),
             sung=64 / 128 * 127 / 128)
        case("Pitch 76", pitch=76, f=hz(72))
        case("Pitch 52", pitch=52, f=hz(48))
        case("Fine 127", fine=127, f=hz(60) * 2 ** (63 / 1200))
        case("Level 50", level=50)
        case("nothing in Master", patch=shipped.replace("0 1 0 0 4 0 1 \n", ""), f=329.628)

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
