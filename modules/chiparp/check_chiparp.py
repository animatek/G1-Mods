#!/usr/bin/env python3
"""Checks the ChipArp (frame8's variant 33) in G1-Emu with the G1-Mods ROM.

    modules/chiparp/check_chiparp.py

chiparp.pch: Pitch on output 1, Trig on 2, a ClkGen's 4 pulses a beat (8 Hz) on 3, a Constant on 4.
Each case plays 2 s with its own parameters and cables, and reads the pitch in semitones (a
semitone is one unit, 1/64 of the logic high) and where it changes:
- On its own (Rate 50): Note 1, 2, 3 in turn (0, 4, 7 semitones), a step every 1/50 s, Trig high
  for the first half of each.
- Steps 2 and 4: two and four of the notes. Oct 3: the pattern again one and two octaves up.
- The note knobs: 52, 67, 76 and 88 are -12, 3, 12 and 24 semitones.
- Rate 100: twice as fast. Rate 0: it stands still, and Trig is low.
- The clock in Clk, Rate 0: a step on every edge of the clock, and none between. Rate 32 and 127:
  three and eight steps a clock, evenly spread, the first on the edge.
- The clock in Rst (free running): every edge goes back to Note 1, and the next step comes a whole
  step after the edge.
- The clock in both, Steps 4, three steps a clock: Note 1, 2, 3 after every edge, never Note 4.
- The Constant in the N2 input: Note 2 is higher by the Constant's level while it sounds, the
  other notes are not. In the N3 input: Note 3.
- The 4 LEDs: the OS's Meters messages carry one bit, the note's, and nothing else.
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
SETTLE = 9600          # 100 ms at 96 kHz: the patch being set up
HIGH = 428167          # the logic high, 64 units, in the recording
SEMI = HIGH / 64       # a semitone of Pitch
FRAME = 96000 * 2 ** 23 / (350 * 24000)     # samples a step at Rate 1: the accumulator gains 350 a tick
PARAMS = "3 109 8 50 1 64 68 71 76 0 0 "
CABLES = "0 2 2 0 1 1 1 \n"
CLK, RST, N2, N3 = "0 3 0 0 1 1 1 \n", "0 3 1 0 1 1 1 \n", "0 3 2 0 4 0 1 \n", "0 3 3 0 4 0 1 \n"


def record(rom, xml, patch, tmp):
    pch, wav, pc = (os.path.join(tmp, "t." + e) for e in ("pch", "wav", "pc"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "-1", "--seconds", "2", "--wav", wav], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml, G1_PCPORT_LOG=pc))
    record.pc = open(pc, "rb").read()
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [a[k::ch] for k in range(ch)]


def steps(pitch):
    """[(semitones, first sample, samples)] of the pitch after the patch has settled; the first and the
    last are cut steps."""
    out = []
    for i in range(SETTLE, len(pitch)):
        v = round(pitch[i] / SEMI * 4) / 4
        if out and out[-1][0] == v:
            out[-1][2] += 1
        else:
            out.append([v, i, 1])
    return out


def edges(c):
    return [i for i in range(SETTLE, len(c)) if c[i] > HIGH / 2 >= c[i - 1]]


def cycles_of(notes, pattern):
    """The notes are the pattern over and over, from anywhere in it."""
    n = len(pattern)
    return len(notes) > 2 * n and any(all(notes[i] == pattern[(i + k) % n] for i in range(len(notes))) for k in range(n))


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "chiparp.pch")).read()
    assert PARAMS in base and CABLES in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    with tempfile.TemporaryDirectory() as tmp:
        def play(rate=50, stp=1, notes=(64, 68, 71, 76), octs=0, cables=""):
            p = base.replace(PARAMS, f"3 109 8 {rate} {stp} {' '.join(map(str, notes))} {octs} 0 ")
            p = p.replace(CABLES, CABLES + cables)
            pitch, trig, clk, const = record(rom, xml, p, tmp)
            return steps(pitch), trig, clk, const

        s, trig, _, _ = play()
        whole = s[1:-1]
        lens = [n for _, _, n in whole]
        report("Alone, Rate 50", cycles_of([v for v, _, _ in whole], [0, 4, 7])
               and all(abs(n - FRAME / 50) <= 4 for n in lens),
               f"{len(whole)} steps, notes {[v for v, _, _ in whole[:6]]}..., {min(lens)}..{max(lens)} samples "
               f"(a 1/50 s frame is {FRAME / 50:.0f})")
        high = [sum(1 for i in range(at, at + n) if trig[i] > HIGH / 2) / n for _, at, n in whole]
        rise = [any(trig[i] > HIGH / 2 >= trig[i - 1] for i in range(at - 8, at + 9)) for _, at, _ in whole]
        report("Trig", all(abs(h - 0.5) < 0.01 for h in high) and all(rise),
               f"high for {min(high):.3f}..{max(high):.3f} of a step, rising at {sum(rise)} of {len(rise)} steps")

        meters, at = set(), 0
        while (at := record.pc.find(bytes.fromhex("f033500601" "3a"), at)) >= 0:
            if record.pc[at + 18:at + 19] == b"\xf7":     # a whole message (19 bytes): the log
                meters.add(record.pc[at + 7] | record.pc[at + 8] << 7)   # can cut one; B, then A
            at += 1
        report("4 LEDs", meters and meters <= {1, 2, 4} and len(meters) > 1,
               f"the meter carried {sorted(meters)}")

        for stp, octs, want in ((0, 0, [0, 4]), (2, 0, [0, 4, 7, 12]), (1, 2, [0, 4, 7, 12, 16, 19, 24, 28, 31]),
                                (0, 1, [0, 4, 12, 16])):
            s, *_ = play(stp=stp, octs=octs)
            got = [v for v, _, _ in s[1:-1]]
            report(f"Steps {stp + 2}, Oct {octs + 1}", cycles_of(got, want), f"notes {got[:len(want) + 1]}...")

        s, *_ = play(stp=2, notes=(52, 67, 76, 88))
        got = [v for v, _, _ in s[1:-1]]
        report("Notes 52, 67, 76, 88", cycles_of(got, [-12, 3, 12, 24]), f"notes {got[:5]}...")

        s, *_ = play(rate=100)
        lens = [n for _, _, n in s[1:-1]]
        report("Rate 100", cycles_of([v for v, _, _ in s[1:-1]], [0, 4, 7]) and all(abs(n - FRAME / 100) <= 4 for n in lens),
               f"{min(lens)}..{max(lens)} samples a step (1/100 s is {FRAME / 100:.0f})")

        s, trig, _, _ = play(rate=0)
        report("Rate 0", len(s) == 1 and max(trig[SETTLE:]) < HIGH / 2,
               f"{len(s)} value(s) of Pitch in 2 s, Trig at most {max(trig[SETTLE:])}")

        for rate, a_clock in ((0, 1), (32, 3), (127, 8)):
            s, trig, clk, _ = play(rate=rate, cables=CLK)
            e = edges(clk)
            period = (e[-1] - e[0]) / (len(e) - 1)
            # the clock's period is known from its second edge: look from the third on
            changes = [at for _, at, _ in s[1:] if e[2] - 8 <= at < e[-1] - 8]
            per_clock = [sum(1 for c in changes if a - 8 <= c < b - 8) for a, b in zip(e[2:], e[3:])]
            late = [min((c - a) % (period / a_clock), -(c - a) % (period / a_clock))
                    for a, b in zip(e[2:], e[3:]) for c in changes if a - 8 <= c < b - 8]
            on_edge = all(any(abs(c - a) <= 8 for c in changes) for a in e[2:-1])
            report(f"Clocked, Rate {rate}", set(per_clock) == {a_clock} and on_edge and max(late) <= 8
                   and cycles_of([v for v, at, _ in s[1:-1] if at >= e[2] - 8], [0, 4, 7]),
                   f"a clock is {period:.0f} samples; {sorted(set(per_clock))} step(s) a clock, at most "
                   f"{max(late):.0f} samples off an even {a_clock}th of it, one on every edge: {on_edge}")

        s, _, clk, _ = play(cables=RST)
        e = edges(clk)
        after = [next((v, at + n - a) for v, at, n in s if at <= a + 16 < at + n) for a in e[1:-1]]
        report("Rst", all(v == 0 and abs(n - FRAME / 50) <= 8 for v, n in after),
               f"after each of {len(after)} edges: notes {sorted({v for v, _ in after})}, "
               f"the next step {min(n for _, n in after)}..{max(n for _, n in after)} samples after the edge")

        s, _, clk, _ = play(rate=32, stp=2, cables=CLK + RST)
        e = edges(clk)
        got = [[v for v, at, _ in s if a - 8 <= at < b - 8] for a, b in zip(e[2:], e[3:])]
        report("Clk and Rst together", got and all(g == [0, 4, 7] for g in got),
               f"the notes of each clock: {got[:3]}...")

        for name, cable, note in (("N2", N2, 4), ("N3", N3, 7)):
            s, _, _, const = play(cables=cable + "0 2 3 0 4 0 1 \n")
            c = const[-1] / SEMI
            got = sorted({v for v, _, _ in s[1:-1]})
            want = sorted({0.0, 4.0, 7.0} - {float(note)} | {round((note + c) * 4) / 4})
            report(f"The Constant in {name}", got == want and c > 1,
                   f"the Constant is {c:.2f} semitones; notes {got}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
