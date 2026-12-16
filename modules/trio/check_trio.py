#!/usr/bin/env python3
"""Checks Trio (frame8's variant 30) in G1-Emu with the G1-Mods ROM.

    modules/trio/check_trio.py

trio.pch: a MasterOsc into Master, a note at 0.1 s. The three oscillators run on without a
start, so what comes out is compared line by line with what each wave has at its harmonics
(worked out here from the wave's own rule), at the oscillator's pitch and level: the intervals
are set so that no two oscillators' lines fall together.
- Each of the sets without Ring, Sync and noise: every sounding oscillator's first three
  harmonics, level and place.
- The pulse at PW 100 and 20, and with a Constant at its input; a narrow pulse leaves no mean.
- Sync: oscillator 2 a fifth above, restarted by oscillator 1: the sum repeats at oscillator
  1's pitch, with the harmonics two such saws have, and nothing at oscillator 2's own pitch.
- Ring: the triangle turned over by oscillator 3 a fifth above: the two lines beside
  oscillator 3's pitch and nothing at the triangle's own.
- The other sets with Sync or Ring (SYNCP, SYNC3, RING3, R+S, R+SP): the lines their waves give.
- Noise: its level, and that it is darker with Int3 lower.
- Int2 and Int3 at their ends, Detune 50, Pitch 76, Fine 127, Level 50.
- No Master: E4.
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
FS = 96000
BASE = "1 109 8 0 24 12 6 64 64 64 100 "        # Trio's line in trio.pch's ParameterDump
PATH = 0.4951                                   # the way out of the synth: half, by the output module's 127 of 128
G3, G2, G1 = 11000, 15000, 24000
SETS = {0: ("saw saw saw", (G3, G3, G3)), 1: ("pls pls pls", (G3, G3, G3)), 2: ("pls pls tri", (G3, G3, G3 + 3000)),
        3: ("saw saw tri", (G3, G3, G3 + 3000)), 4: ("tri tri tri", (G3 + 2000,) * 3),
        5: ("st st tri", (G3 + 3000, G3 + 3000, G3)), 6: ("ps ps tri", (G3 + 3000, G3 + 3000, G3))}
hz = lambda note: 440 * 2 ** ((note - 69) / 12)


def shape(name, p, width):
    """A wave's value at the phase p (-1..1 a cycle), as trio.asm makes it; width: where the pulse falls."""
    if name == "saw":
        return p / 2
    if name == "tri":
        return abs(p) - 0.5
    if name == "pls":
        return 0.5 if p < width else -0.5
    if name == "ps":
        return 0.0 if p < width else p / 4 + 0.25
    bits = int((p + 1) / 2 * 2 ** 24) & 0xFFFFFF           # st: the saw ANDed with the triangle, as 24 bits
    tri = ((~bits if bits & 0x800000 else bits) << 1) & 0xFFFFFF
    return (bits & tri) / 2 ** 24 - 0.125


def harmonics(wave_of, count=3, points=8192):
    """The levels of a cycle's first harmonics; wave_of(t), t from 0 to 1."""
    xs = [wave_of((i + 0.5) / points) for i in range(points)]
    return [2 / points * math.hypot(sum(x * math.cos(2 * math.pi * h * (i + 0.5) / points) for i, x in enumerate(xs)),
                                    sum(x * math.sin(2 * math.pi * h * (i + 0.5) / points) for i, x in enumerate(xs)))
            for h in range(1, count + 1)]


def tone(x, f, start=0.25, length=1.0):
    """The level and the phase of what x has at f Hz over a stretch (seconds), under a Hann window."""
    a, n = int(start * FS), int(length * FS)
    c = s = 0.0
    w = 2 * math.pi * f / FS
    for i in range(n):
        v = x[a + i] * (0.5 - 0.5 * math.cos(2 * math.pi * i / n))
        c += v * math.cos(w * i)
        s += v * math.sin(w * i)
    return 4 * math.hypot(c, s) / n, math.atan2(-s, c)


def pitch(x, f):
    """What x has near f Hz, in Hz: from how its phase moves between two stretches half a second apart."""
    p1, p2 = tone(x, f, 0.25, 0.4)[1], tone(x, f, 0.75, 0.4)[1]
    turn = (p2 - p1 - 2 * math.pi * f * 0.5) / (2 * math.pi)
    return f + (turn - round(turn)) / 0.5


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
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
    shipped = open(os.path.join(HERE, "trio.pch")).read()
    assert BASE in shipped
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def with_constant(patch, value):
        """The patch with a Constant (value, unipolar) into PW, as module 5."""
        patch = patch.replace("3 1 0 0 \n[/ModuleDump]", "3 1 0 0 \n5 43 0 26 \n[/ModuleDump]", 1)
        patch = patch.replace("0 1 0 0 4 0 1 \n", "0 1 0 0 4 0 1 \n0 1 1 0 5 0 1 \n", 1)
        patch = patch.replace("2 4 3 127 0 0 \n", f"2 4 3 127 0 0 \n5 43 2 {value} 1 \n", 1)
        patch = patch.replace("3 Keyboard\n", "3 Keyboard\n5 Constant\n", 1)
        assert f"5 43 2 {value} 1 " in patch and "0 1 1 0 5 0 1 " in patch and "5 Constant" in patch
        return patch

    with tempfile.TemporaryDirectory() as tmp:
        def play(wave_set=0, int2=38, int3=28, detune=0, pw=64, pitch_knob=64, fine=64, level=100, note=60, patch=None,
                 seconds=1.3):
            line = f"1 109 8 {wave_set} {int2} {int3} {detune} {pw} {pitch_knob} {fine} {level} "
            return record(rom, xml, (patch or shipped).replace(BASE, line), tmp, "--note", str(note), "--note-at", "0.1",
                          "--seconds", str(seconds))

        def places(int2, int3, detune, f=hz(60)):
            return (f, f * 2 ** ((int2 - 24) / 12 + detune / 1200), f * 2 ** ((int3 - 24) / 12 - detune / 1200))

        def lines(x, wave_set, int2=38, int3=28, detune=0, width=0.0, level=100, f=hz(60)):
            """For each oscillator of a set: its first three harmonics' levels over the wave's own, and how far
            the first is from its place, in cents. The worst of each."""
            names, gains = SETS[wave_set][0].split(), SETS[wave_set][1]
            worst_level = worst_cents = 0.0
            for name, g, fo in zip(names, gains, places(int2, int3, detune, f)):
                want = harmonics(lambda t: shape(name, 2 * t - 1, width))
                for h, w in enumerate(want, 1):
                    if w < 0.01:                       # a line the wave does not have
                        continue
                    got = tone(x, fo * h)[0] / (g / 32768 / 2 * level / 128 * PATH)
                    worst_level = max(worst_level, abs(got / w - 1))
                worst_cents = max(worst_cents, abs(1200 * math.log2(pitch(x, fo) / fo)))
            return worst_level, worst_cents

        # the sets of three plain waves: oscillator 2 fourteen semitones up, oscillator 3 four (no line of one within 50 Hz of another's)
        for wave_set, name in ((0, "SAW3"), (1, "PLS3"), (2, "PPT"), (3, "SST"), (4, "TRI3"), (5, "S&T"), (6, "P&S")):
            x = play(wave_set)
            off, cents = lines(x, wave_set)
            report(f"{name} ({SETS[wave_set][0]})", off < 0.02 and cents < 0.5,
                   f"the harmonics' levels are off by at most {off * 100:.2f} %, the pitches by {cents:.2f} cents")
        # the pulse's width
        for pw, patch, width, what in ((100, None, (100 - 64) / 64, "PW 100"), (20, None, (20 - 64) / 64, "PW 20"),
                                       (64, with_constant(shipped, 32), 4 * 32 / 128 / 4, "PW 64, a Constant of 32 at its input")):
            x = play(1, pw=pw, patch=patch)
            off, cents = lines(x, 1, width=width)
            mean = sum(x[int(0.3 * FS):]) / len(x[int(0.3 * FS):])
            report(what, off < 0.02 and cents < 0.5 and abs(mean) < 2e-4,
                   f"a pulse high for {(width + 1) / 2 * 100:.1f} % of its cycle: the harmonics' levels are off by at most "
                   f"{off * 100:.2f} %; the mean is {mean:+.5f}")
        # Sync: one cycle of oscillator 1 holds oscillator 2's saw started again
        x = play(9, int2=31)
        f, r = hz(60), 2 ** (7 / 12)
        g1, g2 = (G2 - 5000) / 32768 / 2, (G2 + 5000) / 32768 / 2
        want = harmonics(lambda t: g1 * (2 * t - 1) / 2 + g2 * (2 * ((r * t) % 1) - 1) / 2, count=6)
        got = [tone(x, f * h)[0] / (100 / 128 * PATH) for h in range(1, 7)]
        own = tone(x, f * r)[0] / (100 / 128 * PATH)
        off = max(abs(g / w - 1) for g, w in zip(got, want))
        report("SYNC, oscillator 2 a fifth up", off < 0.04 and own < 0.1 * want[0],
               f"the first six harmonics of oscillator 1's pitch are off by at most {off * 100:.2f} % from two such saws'; "
               f"at oscillator 2's own pitch {own / want[0] * 100:.1f} % of the first")
        # Ring: the triangle by a square of oscillator 3's pitch
        x = play(12, int3=31)
        tri = 8 / math.pi ** 2 * 0.5 * G1 / 32768 / 2 * 100 / 128 * PATH      # the triangle's first harmonic
        side = 2 / math.pi * tri
        low, high, own = tone(x, f * r - f)[0], tone(x, f * r + f)[0], tone(x, f)[0]
        report("RING, oscillator 3 a fifth up", abs(low / side - 1) < 0.03 and abs(high / side - 1) < 0.03 and own < 0.03 * tri,
               f"the lines a note below and above oscillator 3's pitch are {low / side:.3f} and {high / side:.3f} of what a "
               f"triangle by a square gives; at the triangle's own pitch {own / tri * 100:.1f} % of it")
        # the other sets with Sync or Ring: SYNCP, SYNC3, RING3, R+S, R+SP (oscillator 2 a fifth up, 3 four semitones)
        f3 = f * 2 ** (4 / 12)
        unit = 100 / 128 * PATH
        saw, pls = (lambda t: (2 * t - 1) / 2), (lambda t: shape("pls", 2 * t - 1, 0.0))
        tri1 = 8 / math.pi ** 2 * 0.5                            # a triangle's first harmonic
        for wave_set, name, w, (a1, a2, a3), ring in ((10, "SYNCP", pls, (G2 - 5000, G2 + 5000, 0), False),
                                                      (11, "SYNC3", saw, (G3 - 3000, G3 + 4000, G3), False),
                                                      (13, "RING3", None, (G2 + 2000, 0, G2 - 3000), True),
                                                      (14, "R+S", saw, (G2 + 2000, G2, 0), True),
                                                      (15, "R+SP", pls, (G2 + 2000, G2, 0), True)):
            x = play(wave_set, int2=31, int3=28)
            a1, a2, a3 = (a / 32768 / 2 for a in (a1, a2, a3))
            off = []
            if w:                # oscillator 2 restarted by oscillator 1 (and oscillator 1 itself, unless it is the ring's)
                want = harmonics(lambda t: (0 if ring else a1 * w(t)) + a2 * w((r * t) % 1), count=4)
                # (a line the waves leave almost none of says nothing by its ratio: it is held to the strongest)
                off += [(tone(x, f * h)[0] / unit - want[h - 1]) / max(want[h - 1], 0.2 * max(want)) for h in range(1, 5)]
            if ring:             # the triangle by oscillator 3's square: the lines beside oscillator 3's pitch
                off += [tone(x, f3 + d)[0] / unit / (2 / math.pi * tri1 * a1) - 1 for d in (-f, f)]
            if a3:               # oscillator 3's own triangle
                off.append(tone(x, f3)[0] / unit / (tri1 * a3) - 1)
            worst = max(abs(o) for o in off)
            report(name, worst < 0.03, f"{len(off)} lines, off by at most {worst * 100:.2f} % from what the set's waves give")
        # noise
        def noise(int3):
            x = play(8, int3=int3)
            body = x[int(0.3 * FS):]
            rms = math.sqrt(sum(v * v for v in body) / len(body))
            turns = sum(1 for a, b in zip(body, body[1:]) if (a < 0) != (b < 0)) / (len(body) / FS)
            return rms, turns
        (rms, turns), (_, slow) = noise(48), noise(12)
        want = 0.5 / math.sqrt(3) * G1 / 32768 / 2 * 100 / 128 * PATH        # values spread evenly over -1/2..1/2
        report("NOIS", abs(rms / want - 1) < 0.1 and turns > 4 * slow,
               f"Int3 48: {rms / want:.3f} of an even spread's level, {turns:.0f} changes of sign a second; Int3 12: {slow:.0f}")
        x = play(7, int3=48)
        off, _ = lines(x, 1, int3=48)       # P+N's pulse is oscillator 1's, at G2: PLS3's lines by G2 / G3
        pulse = tone(x, hz(60))[0] / (G2 / 32768 / 2 * 100 / 128 * PATH) / harmonics(lambda t: shape("pls", 2 * t - 1, 0.0))[0]
        report("P+N", abs(pulse - 1) < 0.05, f"the pulse's first harmonic is {pulse:.3f} of its own under the noise")
        # the knobs' ends
        for what, kw, f1 in (("Int2 0 and Int3 48, Detune 50", dict(int2=0, int3=48, detune=50), hz(60)),
                             ("Pitch 76", dict(pitch_knob=76), hz(72)), ("Fine 127", dict(fine=127), hz(60) * 2 ** (63 / 1200)),
                             ("Level 50", dict(level=50), hz(60))):
            x = play(0, **kw)
            args = {k: v for k, v in kw.items() if k in ("int2", "int3", "detune", "level")}
            off, cents = lines(x, 0, f=f1, **args)
            report(what, off < 0.02 and cents < 0.5, f"the levels are off by at most {off * 100:.2f} %, the pitches by {cents:.2f} cents")
        # no Master: E4
        x = play(0, patch=shipped.replace("0 1 0 0 4 0 1 \n", ""))
        off, cents = lines(x, 0, f=329.628)
        report("nothing in Master", off < 0.02 and cents < 1, f"at E4: levels off by at most {off * 100:.2f} %, pitches by {cents:.2f} cents")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
