#!/usr/bin/env python3
"""Checks Lucy (frame16's variant 3) in G1-Emu with the G1-Mods ROM. Every patch has four Lucys, a lane each, on
one ClkGen (its first output, 24 pulses a beat, into every Lucy's Clk).

    modules/lucy/check_lucy.py          the checks
    modules/lucy/check_lucy.py --pch    writes lucy.pch (the patch the first check plays)

The four lanes on the synth's four outputs, read as edges and levels.
- The patch as it is, 120 beats a minute: a beat, eighths, sixteenths with triplet swing, and 3 in
  8; the four on one grid.
- The clock at another tempo, Rate from /2 to x48; the steps that fall on a pulse are on it; the clock
  stopped and started; nothing in Clk.
- Swing 0, 28 and 63: where the pair's second step starts.
- The pattern: Steps and Fill (3, 5 and 7 in 8, 5 in 16, 2 in 5, none, all) and Rot, each against a
  channel that marks the pattern's first step; and Fill and Rot turned while it runs.
- Prob 64: about half of the steps; 0: none.
- Wave: Down, Up, Tri and Sine at three places of a step, Rnd held through a step and new at the
  next; Width 32; Phase 64.
- Chaos and Glide: each step's value is r z (1 - z) of the step before's, r from Width; two values
  in turn at Width 0, many at 127; Glide goes straight from one step's value to the next's.
- Chaos and Glide in a pattern of 3 in 8: the value moves at the steps that sound and stays through
  the others, never 0.
- Rnd with Prob 64: a new value at about half of the steps, over the whole range (its throw is not
  Prob's), kept through the others.
- Loop: with it on, every round of a pattern has the same random values, the same dice and the same
  chaos; another number, another round; off, no two alike.
- Rst: the ClkGen's Sync into every Lucy's Rst; the clock switched off and on: the four start their
  patterns together; without the cable they go on where they were.
Exit code 0 when all hold.
"""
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
TOP = 0x7F / 128 * 0x7F / 128 * 0.25 * 0.4951   # a sounding step's top at the synth's output
# keys: steps a BEAT (the knob shows them against sixteenths since 2026-12-16: x4 here is the knob's x1)
RATES = {"/2": 6, "x1": 8, "x2": 10, "x3": 11, "x4": 12, "x8": 14, "x16": 16, "x24": 17, "x48": 19}
PER_BEAT = {"/2": 0.5, "x1": 1, "x2": 2, "x3": 3, "x4": 4, "x8": 8, "x16": 16, "x24": 24, "x48": 48}


def ch(rate="x1", wave=0, width=64, phase=0, swing=0, steps=16, fill=16, rot=0, prob=127, loop=0):
    return (RATES[rate], wave, width, phase, swing, steps - 1, fill, rot, prob, loop)


CLOCK = 7          # the ClkGen's module; Lucys are 1 to 4, the two Outs 5 and 6


def patch(chans, loop=None, clock=64, cabled=True, rst=False):
    """Four Lucys on the synth's four outputs, a ClkGen (120 beats a minute at 64) into every Clk; with rst, its
    Sync into every Rst. loop, when given, is every lane's Loop."""
    lanes = [c if loop is None else c[:9] + (loop,) for c in chans]
    block = lambda tag, rows: f"[{tag}]\n1 \n" + "".join(r + "\n" for r in rows) + f"[/{tag}]\n[{tag}]\n0 \n[/{tag}]\n"
    lucys = range(1, 5)
    cables = [f"1 5 0 0 1 0 1 ", "1 5 1 0 2 0 1 ", "1 6 0 0 3 0 1 ", "1 6 1 0 4 0 1 "]
    cables += [f"1 {k} 0 0 {CLOCK} 0 1 " for k in lucys] if cabled else []
    cables += [f"1 {k} 1 0 {CLOCK} 3 1 " for k in lucys] if rst else []
    return ("[Header]\nVersion=Nord Modular patch 3.0\n0 127 0 127 2 0 0 1 4000 2 1 1 0 0 0 0 1 1 1 1 1 1 1 \n[/Header]\n"
            + block("ModuleDump", [f"{k} 116 0 {(k - 1) * 7} " for k in lucys]
                    + ["5 4 18 0 ", "6 4 18 3 ", f"{CLOCK} 68 18 7 "])
            + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n"
            + block("CableDump", cables)
            + block("ParameterDump", [f"{k} 116 16 " + " ".join(str(v) for v in c) + " 0 0 0 0 0 0 "
                                      for k, c in zip(lucys, lanes)]
                    + ["5 4 3 127 0 0 ", "6 4 3 127 1 0 ", f"{CLOCK} 68 2 {clock} 1 "])
            + "[MorphMapDump]\n0 0 0 0 \n[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
            "[KnobMapDump]\n[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n"
            + block("CustomDump", [f"{k} 1 3 " for k in lucys])
            + block("NameDump", [f"{k} Lucy {k}" for k in lucys] + ["5 Out 1 2", "6 Out 3 4", f"{CLOCK} Clock"]))


PCH = [ch("x1"), ch("x2"), ch("x4", swing=28), ch("x4", steps=8, fill=3)]      # lucy.pch


def record(rom, xml, text, tmp, seconds, *extra):
    pch, wav = (os.path.join(tmp, "o." + e) for e in ("pch", "wav"))
    open(pch, "w").write(text)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, "--note", "-1", "--seconds", str(seconds), *extra], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml, G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000")))
    w = wave.open(wav)
    n, c = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    return [[int.from_bytes(raw[i + 3 * k:i + 3 * k + 3], "little", signed=True) / 2 ** 23
             for i in range(0, len(raw), 3 * c)] for k in range(4)]


def edges(x, level=TOP / 2):
    """The times (s) at which x goes above the level, and below it."""
    up = [i / FS for i in range(1, len(x)) if x[i] > level >= x[i - 1]]
    down = [i / FS for i in range(1, len(x)) if x[i] <= level < x[i - 1]]
    return up, down


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    near = lambda a, b, tol=0.0004: abs(a - b) < tol
    with tempfile.TemporaryDirectory() as tmp:
        play = lambda chans, seconds=2.6, *extra, **more: record(rom, xml, patch(chans, **more), tmp, seconds, *extra)
        gaps = lambda t: [b - a for a, b in zip(t, t[1:])]

        # the patch as it is
        x = record(rom, xml, open(os.path.join(HERE, "lucy.pch")).read(), tmp, 4.2)
        up = [edges(c)[0] for c in x]
        down = [edges(c)[1] for c in x]
        swung = gaps(up[2])
        report("lucy.pch at 120 beats a minute",
               all(near(g, 0.5) for g in gaps(up[0])) and all(near(g, 0.25) for g in gaps(up[1]))
               and {round(g, 3) for g in swung} == {0.083, 0.167} and sorted(round(g, 3) for g in gaps(up[3])[:3]) == [0.25, 0.375, 0.375]
               and near(next(d for d in down[0] if d > up[0][0]) - up[0][0], 0.25) and near(max(x[0]), TOP, 0.001),
               f"Out 1 every {gaps(up[0])[0]:.4f} s, high for {next(d for d in down[0] if d > up[0][0]) - up[0][0]:.4f}, its top "
               f"{max(x[0]):.4f} ({TOP:.4f}); Out 2 every {gaps(up[1])[0]:.4f}; Out 3 {swung[0]:.4f} and {swung[1]:.4f}; "
               f"Out 4 {' '.join(f'{g:.3f}' for g in gaps(up[3])[:3])}")
        grid = all(min(abs(t - u) for c in (1, 2, 3) for u in up[c]) < 0.0002 for t in up[0])
        report("the four on one grid", grid, f"every beat of Out 1 has an edge of each of the others within 0.2 ms: {grid}")

        # the clock's tempo and Rate
        rows, good = [], True
        x = play([ch("x1"), ch("x2"), ch("x4"), ch("x8")], 5.2)
        g = gaps(edges(x[0])[0])[-1]
        good &= near(g, 0.5, 0.0005)
        rows.append(f"a beat {g:.4f} s (0.5000)")
        x = play([ch("x1"), ch("x24"), ch("x4"), ch("x8")], 5.2, clock=80)      # another tempo: a beat is 24 pulses
        beat = gaps(edges(x[0])[0])[-1]
        pulse = sum(gaps(edges(x[1], TOP / 2)[0])[-48:]) / 48      # (a pulse lands on a channel's tick: the mean of 48)
        good &= near(beat, 24 * pulse, 0.0005) and not near(beat, 0.5, 0.01)
        rows.append(f"the clock at 80: a pulse {pulse:.5f} s, a beat {beat:.4f} s (24 of them: {24 * pulse:.4f})")
        x = play([ch("/2"), ch("x3"), ch("x16"), ch("x48")], 5.2)
        for c, rate in enumerate(("/2", "x3", "x16", "x48")):
            g = gaps(edges(x[c])[0])[2:]                 # (after the first beat: the clock's pace is being found)
            good &= all(near(v, 0.5 / PER_BEAT[rate], 0.0003) for v in g) and len(g) > 1
            rows.append(f"{rate}: {min(g):.5f} to {max(g):.5f} s ({0.5 / PER_BEAT[rate]:.5f})")
        report("The clock and Rate", good, "; ".join(rows))
        # every step that falls on a pulse is on it: x24 is the pulses themselves, and x1, x3, x8 start with one
        x = play([ch("x24"), ch("x1"), ch("x3"), ch("x8")], 3.2)
        pulse_at = edges(x[0])[0]
        off = max(min(abs(t - u) for u in pulse_at) for c in (1, 2, 3) for t in edges(x[c])[0][1:])
        report("steps on the pulses", off < 0.0002, f"x1, x3 and x8: every step within {off * 1e6:.0f} microseconds of a pulse")
        # the clock stopped: everything stands; started again: it goes on
        x = play([ch("x4"), ch("x4", wave=2), ch("x8"), ch("x16")], 4.0, "--param-at", f"1.5:1:{CLOCK}:1:0", "--param-at", f"2.5:1:{CLOCK}:1:1")
        up = edges(x[0])[0]
        during = [t for t in up if 1.56 < t < 2.5]
        still = max(x[1][int(1.7 * FS):int(2.45 * FS)]) - min(x[1][int(1.7 * FS):int(2.45 * FS)])
        report("the clock stopped and started", not during and still < 1e-4 and len([t for t in up if t > 2.5]) > 8,
               f"{len([t for t in up if t < 1.5])} steps before, {len(during)} while it stands (a ramp moves {still:.5f}), "
               f"{len([t for t in up if t > 2.5])} after")
        x = play([ch("x4"), ch("x8"), ch("x16"), ch("x1")], 1.5, cabled=False)
        n = sum(len(edges(c)[0]) for c in x)
        report("no clock", n <= 4, f"{n} edges with nothing in Clk (each channel's first step at the start, and no more)")

        # Swing
        rows, good = [], True
        x = play([ch("x4", swing=0), ch("x4", swing=28), ch("x4", swing=63), ch("x2")])
        pairs = edges(x[3])[0]                       # eighths: where each pair of sixteenths starts
        for c, swing in enumerate((0, 28, 63)):
            up = edges(x[c])[0]
            second = [u - p for p in pairs[1:-1] for u in up if 0.01 < u - p < 0.24]
            want = 0.25 * (1 + swing * 0.75 / 63) / 2
            good &= len(second) > 3 and all(near(s, want, 0.0003) for s in second)
            rows.append(f"Swing {swing}: the second step {second[0]:.4f} s into the pair ({want:.4f})")
        report("Swing", good, "; ".join(rows))

        # the pattern, against a channel that marks its first step
        def pattern(steps, fill, rot, seconds=None, *extra):
            mark = ch("x16", steps=steps, fill=1)
            x = play([mark, ch("x16", steps=steps, fill=fill, rot=rot), mark, mark], seconds or 0.2 + steps * 0.07, *extra)
            starts, hits = edges(x[0])[0], edges(x[1])[0]
            a, b = starts[-2], starts[-1]            # the last whole round of the pattern
            return sorted({round((h - a) / 0.03125) for h in hits if a - 0.001 < h < b - 0.001})
        rule = lambda steps, fill, rot: [i for i in range(steps) if ((i + rot) * fill) % steps < fill]
        rows, good = [], True
        for steps, fill, rot in ((8, 3, 0), (8, 5, 0), (8, 7, 0), (16, 5, 0), (5, 2, 0), (8, 3, 1), (8, 3, 5), (16, 5, 7),
                                 (12, 0, 0)):
            got = pattern(steps, fill, rot)
            good &= got == rule(steps, fill, rot)
            rows.append(f"{fill} in {steps}" + (f", Rot {rot}" if rot else "") + f": {got}")
        x = play([ch("x16", steps=8, fill=8), ch("x16", steps=8, fill=20), ch("x16"), ch("x16")], 1.0)
        all_on = [len(edges(c)[0]) for c in x[:2]]
        good &= all(30 <= n <= 33 for n in all_on)
        rows.append(f"8 in 8 and 20 in 8: {all_on[0]} and {all_on[1]} steps in a second, of 32")
        report("Steps, Fill and Rot", good, "; ".join(rows))
        live = pattern(8, 3, 0, 2.0, "--param-at", "0.5:1:2:6:5", "--param-at", "0.5:1:2:7:2")
        report("Fill turned to 5 and Rot to 2 while it runs", live == rule(8, 5, 2), f"{live} ({rule(8, 5, 2)})")

        # Prob
        x = play([ch("x16", prob=64), ch("x16", prob=0), ch("x16", prob=127), ch("x16", prob=20)], 4.2)
        n = [len(edges(c)[0]) for c in x]
        report("Prob", 0.3 * n[2] < n[0] < 0.7 * n[2] and n[1] == 0 and n[3] < n[0] and n[2] > 120,
               f"of {n[2]} steps: {n[0]} at Prob 64, {n[1]} at 0, {n[3]} at 20")

        # Wave
        x = play([ch("x1", wave=1), ch("x1", wave=2), ch("x1", wave=3), ch("x1", wave=4)], 2.2)
        beat = edges(x[1], TOP / 100)[0]             # Up starts each step from 0, and is a hundredth up 5 ms on
        t0 = beat[1] - 0.005
        at = lambda c, f: x[c][int((t0 + f * 0.5) * FS)] / TOP * (0x7F / 128)
        def sine(f):                                 # the parabola's half sine, a cycle a step: 0 at the step's ends
            p = (2 * f - 0.5 + 1) % 2 - 1
            return min(0.5 + 2 * p * (1 - abs(p)), 1.0)
        want = {0: lambda f: 0x7F / 128 - f, 1: lambda f: f, 2: lambda f: 0x7F / 128 - abs(2 * f - 1), 3: sine}
        rows, good = [], True
        for c, name in enumerate(("Down", "Up", "Tri", "Sine")):
            got = [at(c, f) for f in (0.25, 0.5, 0.75)]
            good &= all(abs(g - want[c](f)) < 0.01 for g, f in zip(got, (0.25, 0.5, 0.75)))
            rows.append(f"{name}: {' '.join(f'{g:.3f}' for g in got)}")
        x = play([ch("x2", wave=5), ch("x2"), ch("x2", width=32), ch("x2", phase=64)], 4.2)
        steps = edges(x[1])[0]
        held = [(x[0][int((s + 0.02) * FS)], x[0][int((s + 0.22) * FS)]) for s in steps[:-1]]
        good &= all(abs(a - b) < 1e-6 for a, b in held) and len({round(a, 5) for a, _ in held}) > len(held) // 2
        rows.append(f"Rnd: {len({round(a, 5) for a, _ in held})} values in {len(held)} steps, each held")
        up, down = edges(x[2])
        high = next(d for d in down if d > up[1]) - up[1]
        late = min(u - steps[1] for u in edges(x[3])[0] if u > steps[1] - 0.001)
        good &= near(high, 0.0625) and near(late, 0.125)
        rows.append(f"Width 32: high for {high:.4f} s of 0.25; Phase 64: {late:.4f} s after the others")
        x = play([ch("x2"), ch("x2", phase=32), ch("x2", phase=96), ch("x2", phase=127)], 4.2)
        steps = edges(x[0])[0]
        later = [min(u - steps[2] for u in edges(x[c])[0] if u > steps[2] - 0.001) for c in (1, 2, 3)]
        good &= near(later[0], 0.0625) and near(later[1], 0.1875) and near(later[2], 0.2480, 0.0006)
        rows.append(f"Phase 32, 96 and 127: {later[0]:.4f}, {later[1]:.4f} and {later[2]:.4f} s after (a step is 0.25)")
        report("Wave, Width, Phase", good, "; ".join(rows))

        # Chaos and Glide: the logistic map a step on at every step, r from Width
        unit = TOP / (0x7F / 128)                    # the chaos's 1 at the synth's output
        r_of = lambda width: 3.25 + 0.75 * width / 128
        x = play([ch("x16", wave=6, width=127), ch("x16", wave=6, width=0), ch("x16"), ch("x16")], 2.6)
        steps = edges(x[3])[0][8:-1]
        z = [[x[c][int((t + 0.012) * FS)] / unit for t in steps] for c in (0, 1)]
        law = lambda v, width: max(abs(b - r_of(width) * a * (1 - a)) for a, b in zip(v, v[1:]))
        two = max(abs(a - b) for a, b in zip(z[1][20:], z[1][22:]))
        y = play([ch("x2", wave=7, width=100), ch("x2"), ch("x2"), ch("x2")], 4.2)   # long steps: a tick is little of one
        long = edges(y[1])[0][1:]
        line = [(y[0][int((t + 0.25 * (u - t)) * FS)] / unit, y[0][int((t + 0.75 * (u - t)) * FS)] / unit)
                for t, u in zip(long, long[1:])]     # a quarter and three quarters into each step
        ends = [(q - (h - q) / 2, h + (h - q) / 2) for q, h in line]         # a step's first and last value
        joined = max(abs(a[1] - b[0]) for a, b in zip(ends, ends[1:]))
        glide = law([e[1] for e in ends], 100)
        report("Chaos and Glide", law(z[0], 127) < 0.002 and len({round(v, 3) for v in z[0]}) > len(z[0]) // 2
               and law(z[1], 0) < 0.002 and two < 0.002 and abs(z[1][20] - z[1][21]) > 0.2
               and len(ends) > 10 and joined < 0.003 and glide < 0.006,
               f"Width 127: each of {len(z[0])} steps within {law(z[0], 127):.5f} of 3.994 z (1 - z) of the one before, "
               f"{len({round(v, 3) for v in z[0]})} values, {min(z[0]):.3f} to {max(z[0]):.3f}; Width 0: {z[1][20]:.3f} and "
               f"{z[1][21]:.3f} in turn (within {two:.5f}); Glide: each of {len(ends)} steps ends within {joined:.5f} of where the next starts, "
               f"its ends within {glide:.5f} of the map")

        # Chaos and Glide through the steps that do not sound: the value stays, and the chaos with it
        x = play([ch("x16", wave=6, width=127, steps=8, fill=3), ch("x16", steps=8, fill=3),
                  ch("x16", wave=7, width=127, steps=8, fill=3), ch("x16")], 2.6)
        steps = edges(x[3])[0][8:-1]
        pairs = list(zip(steps, steps[1:]))
        sounds = [x[1][int((t + 0.004) * FS)] > TOP / 2 for t, _ in pairs]
        z = [x[0][int((t + 0.012) * FS)] / unit for t, _ in pairs]
        moved = max(abs(b - r_of(127) * a * (1 - a)) for a, b, on in zip(z, z[1:], sounds[1:]) if on)
        stayed = max(abs(b - a) for a, b, on in zip(z, z[1:], sounds[1:]) if not on)
        g = [(x[2][int((t + 0.25 * (u - t)) * FS)] / unit, x[2][int((t + 0.75 * (u - t)) * FS)] / unit) for t, u in pairs]
        flat = max(abs(a - b) for (a, b), on in zip(g, sounds) if not on)
        slope = min(abs(a - b) for (a, b), on in zip(g, sounds) if on)
        report("Chaos and Glide in a pattern of 3 in 8", 0.3 < sum(sounds) / len(sounds) < 0.45 and moved < 0.002
               and stayed < 1e-5 and min(z) > 0.005 and flat < 1e-5 and min(min(p) for p in g) > 0.005 and slope > 1e-4,
               f"{sum(sounds)} of {len(sounds)} steps sound; Chaos at those within {moved:.5f} of the map on the value "
               f"before, at the others within {stayed:.6f} of it, lowest {min(z):.3f}; Glide flat within {flat:.6f} "
               f"through the others, lowest {min(min(p) for p in g):.3f}")

        # Rnd with Prob 64: a throw of its own (the whole range), kept through the steps that do not sound
        x = play([ch("x16", wave=5, prob=64), ch("x16"), ch("x16"), ch("x16")], 4.2)
        steps = edges(x[1])[0][8:-1]
        v = [x[0][int((t + 0.012) * FS)] / unit for t in steps]
        new = sum(1 for a, b in zip(v, v[1:]) if abs(a - b) > 1e-6)
        values = sorted({round(q, 5) for q in v})
        high = sum(1 for q in values if q > 0.5)
        report("Rnd with Prob 64", 0.3 < new / len(v) < 0.7 and max(v) > 0.85 and min(v) < 0.15
               and 0.25 < high / len(values) < 0.75,
               f"a new value at {new} of {len(v)} steps, kept through the others; {len(values)} values from "
               f"{min(v):.3f} to {max(v):.3f}, {high} of them over a half")

        # Loop: a round of the pattern throws the same dice every time
        def rounds(loop):
            x = play([ch("x16", wave=5, steps=8), ch("x16", prob=64, steps=8), ch("x16", steps=8, fill=1),
                      ch("x16", wave=6, steps=8)], 1.6, loop=loop)
            starts = edges(x[2])[0][1:4]             # three whole rounds of eight sixteenths
            values = [[round(x[0][int((t + i * 0.03125 + 0.012) * FS)], 5) for i in range(8)] for t in starts]
            hits = [[x[1][int((t + i * 0.03125 + 0.004) * FS)] > TOP / 2 for i in range(8)] for t in starts]
            chaos = [[round(x[3][int((t + i * 0.03125 + 0.012) * FS)], 5) for i in range(8)] for t in starts]
            return values, hits, chaos
        free, five, six = rounds(0), rounds(5), rounds(6)
        same = lambda r: all(part[0] == part[1] == part[2] for part in r)
        report("Loop", same(five) and same(six) and not same(free) and five[0][0] != six[0][0] and five[2][0] != six[2][0]
               and free[2][0] != free[2][1] and len(set(five[0][0])) > 5 and len(set(five[2][0])) > 5
               and 1 <= sum(five[1][0]) <= 7,
               f"Loop 5: three rounds of eight the same, Rnd's values, Prob's dice ({sum(five[1][0])} of 8 sound) and "
               f"the chaos: {same(five)}; Loop 6: the same again, and other values than 5's: "
               f"{same(six) and five[0][0] != six[0][0] and five[2][0] != six[2][0]}; "
               f"Loop 0: no two rounds alike: {not same(free)}")

        # Rst: the clock's Sync (a pulse when it is switched on) into every Rst starts the four patterns together
        def restart(rst):
            x = play([ch("x16", steps=n, fill=1) for n in (3, 5, 7, 8)], 2.6, "--param-at", f"1.5:1:{CLOCK}:1:0",
                     "--param-at", f"2.0:1:{CLOCK}:1:1", rst=rst)
            return [next(t for t in edges(c)[0] if t > 1.99) for c in x]
        first, free = restart(True), restart(False)
        report("Rst", max(first) - min(first) < 0.0002 and 2.0 <= min(first) < 2.05 and max(free) - min(free) > 0.02,
               f"Sync into Rst, the clock on again at 2 s: the four patterns start at {min(first):.4f} s, within "
               f"{(max(first) - min(first)) * 1e6:.0f} microseconds of each other; without the cable "
               f"{max(free) - min(free):.4f} s apart")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if sys.argv[1:] == ["--pch"]:
        open(os.path.join(HERE, "lucy.pch"), "w").write(patch(PCH))
    else:
        main()
