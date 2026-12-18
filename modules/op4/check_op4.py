#!/usr/bin/env python3
"""Checks Op4 (frame40's variant 2) in G1-Emu with the G1-Mods ROM.

    modules/op4/check_op4.py

A MasterOsc into Master, a Keyboard's Gate into Gate; a note (E4, the note the patch stands on, so
the operators' steps are in place when the key comes) at 0.1 s. What comes out is compared with
the module worked out here in floats, as its source says it works: four phases 48,000 times a
second, the parabola made a sine, a full operator moving another's phase two cycles each way,
the output held for two samples. A line of the spectrum is read at its own frequency.
- One operator heard alone: its level, its pitch, how clean the sine is.
- Ratio, Fine and Detune: where the operator's line is.
- Level: half a decibel a step; 0 is silence.
- The eight algorithms, each with the four operators at ratios 1, 2, 3 and 5: the spectrum's
  lines against the model's.
- Feedback on operator 4 alone, at 40, 80 and 127: the lines against the model's.
- Bright at 127, 64 and 0, and a Constant in its input, on a pair.
- An envelope: Attack's time to the top, Decay's 60 dB, Sustain's level, Release's 60 dB; the
  key let go while it rises.
- Velocity: a Constant in Vel at 0, 64 and 127 with the knob at 127, and the knob at 64.
- In 1: a second Op4's sine into the first one's phase, against the model's lines.
- Out 3: operator 3 alone on its own output.
- No note: nothing comes out. The demonstration patch: it sounds and dies away.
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
NOTE = 64
F0 = 440 * 2 ** ((NOTE - 69) / 12)
PATH = 0.4951                                   # the way out of the synth: half, by the output module's 127 of 128
KB, KA = 0x73 / 128, 0x63 / 128                 # the sine's two parts, as the levels' job has them
LEVEL = [0.0] + [10 ** (-(127 - v) * 0.5 / 20) for v in range(1, 128)]
ATTACK_S = [0.0005 * 20000 ** (v / 127) for v in range(128)]
FALL_S = [0.005 * 6000 ** (v / 127) for v in range(128)]
WAYS = ("M34", "M23", "M24", "M12", "M13", "M14")
ALGORITHMS = [({"M34", "M23", "M12"}, {1}), ({"M24", "M23", "M12"}, {1}), ({"M14", "M23", "M12"}, {1}),
              ({"M34", "M13", "M12"}, {1}), ({"M34", "M12"}, {1, 3}), ({"M34", "M24", "M14"}, {1, 2, 3}),
              ({"M34"}, {1, 2, 3}), (set(), {1, 2, 3, 4})]
#        Ratio Fine Detune Level Attack Decay Sustain Release Velocity
SILENT = (1, 0, 64, 0, 0, 0, 127, 20, 0)
HELD = (1, 0, 64, 127, 0, 0, 127, 20, 0)        # at once at the top, and there while the key is down


def op(ratio=1, fine=0, detune=64, level=127, attack=0, decay=0, sustain=127, release=20, velocity=0):
    return (ratio, fine, detune, level, attack, decay, sustain, release, velocity)


def patch(ops, algorithm=7, feedback=0, bright=127, level=100, second=None, constant=None, out3=False, voices=1):
    """The patch: MasterOsc (4), Keyboard (3), Op4 (1), 2Output (2). second: another Op4 (5), its operators,
    whose Out goes into the first one's In 1. constant: (value, input of Op4) for a Constant (6) there.
    out3: Op4's second output on the 2Output's right."""
    line = lambda n, o, a, f, b, lv: (f"{n} 119 40 " + " ".join(str(v) for k in (1, 2, 3, 4) for v in o[k])
                                      + f" {a} {f} {b} {lv} ")
    mods = ["4 97 0 2 ", "1 119 0 5 ", "2 4 0 16 ", "3 1 0 0 "]
    cables = ["0 1 0 0 4 0 1 ", "0 1 1 0 3 1 1 ", "0 2 0 0 1 0 1 ", f"0 2 1 0 1 {1 if out3 else 0} 1 "]
    params = ["4 97 5 64 64 64 0 0 ", line(1, ops, algorithm, feedback, bright, level), "2 4 3 127 0 0 "]
    customs, names = ["4 1 0 ", "1 1 2 "], ["1 Op4", "2 2Output", "3 Keyboard", "4 MasterOsc"]
    if second:
        mods.append("5 119 1 5 ")
        cables += ["0 5 0 0 4 0 1 ", "0 5 1 0 3 1 1 ", "0 1 4 0 5 0 1 "]
        params.append(line(5, second, 7, 0, 127, 100))
        customs.append("5 1 2 ")
        names.append("5 Op4b")
    if constant:
        mods.append("6 43 1 0 ")
        cables.append(f"1 1 {constant[1]} 0 6 0 1 ")
        params.append(f"6 43 2 {constant[0]} 1 ")
        names.append("6 Constant")
    block = lambda tag, rows: f"[{tag}]\n1 \n" + "".join(r + "\n" for r in rows) + f"[/{tag}]\n[{tag}]\n0 \n[/{tag}]\n"
    return ("[Header]\nVersion=Nord Modular patch 3.0\n"
            f"0 127 0 127 2 0 0 {voices} 4000 2 1 1 0 0 0 0 1 1 1 1 1 1 1 \n[/Header]\n"
            + block("ModuleDump", mods) + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n"
            + block("CableDump", cables) + block("ParameterDump", params)
            + "[MorphMapDump]\n0 0 0 0 \n[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
            "[KnobMapDump]\n[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n"
            + block("CustomDump", customs) + block("NameDump", names))


def model(ops, algorithm=7, feedback=0, bright=127 / 128, level=100, seconds=0.5, f=F0, velocity=0.0, into1=None, third=False):
    """The module in floats, every envelope at its Sustain: the samples it gives, 96,000 a second. into1: what
    comes into In 1, a function of the time. third: operator 3's own output instead."""
    ways, heard = ALGORITHMS[algorithm]
    gain = {w: (bright if w in ways else 0.0) for w in WAYS}
    lv, inc = {}, {}
    for k in (1, 2, 3, 4):
        ratio, fine, detune, lev, _, _, sustain, _, vs = ops[k]
        lv[k] = LEVEL[lev] * LEVEL[sustain] * (1 - vs / 128 * (0x7F / 128 - velocity))
        inc[k] = 4 * f / FS * (ratio or 0.5) * (1 + fine / 128) * 2 ** ((detune - 64) / 1200)
    fbg = feedback * 0.25 / 127
    wrap = lambda p: (p + 1) % 2 - 1

    def sine(p, lev):
        q = p * (1 - abs(p))
        return q * lev * (KA + KB * abs(q))

    pha = {k: 0.0 for k in (1, 2, 3, 4)}
    f4, out = 0.0, []
    for n in range(int(seconds * FS / 2)):
        o = {}
        for k in (4, 3, 2, 1):
            pha[k] = wrap(pha[k] + inc[k])
            pm = (fbg * f4 if k == 4 else gain["M34"] * o[4] if k == 3 else gain["M23"] * o[3] + gain["M24"] * o[4]
                  if k == 2 else gain["M12"] * o[2] + gain["M13"] * o[3] + gain["M14"] * o[4])
            if k == 1 and into1:
                pm += into1(2 * n / FS)
            o[k] = sine(wrap(pha[k] + 16 * pm), lv[k])
            if k == 4:
                f4 = (f4 + o[4]) / 2
        v = o[3] if third else sum(o[k] for k in heard) * level / 128
        out += [v, v]
    return out


def tone(x, f, start, length):
    """The level of what x has at f Hz over a stretch (seconds), under a Hann window."""
    a, n = int(start * FS), int(length * FS)
    c = s = 0.0
    w = 2 * math.pi * f / FS
    for i in range(n):
        v = x[a + i] * (0.5 - 0.5 * math.cos(2 * math.pi * i / n))
        c += v * math.cos(w * i)
        s += v * math.sin(w * i)
    return 4 * math.hypot(c, s) / n


def phase(x, f, start, length):
    a, n = int(start * FS), int(length * FS)
    c = s = 0.0
    w = 2 * math.pi * f / FS
    for i in range(n):
        v = x[a + i] * (0.5 - 0.5 * math.cos(2 * math.pi * i / n))
        c += v * math.cos(w * i)
        s += v * math.sin(w * i)
    return math.atan2(-s, c)


def pitch(x, f, start=0.3, length=0.1, apart=0.1):
    """What x has near f Hz, in Hz: from how its phase moves between two stretches `apart` seconds apart."""
    turn = (phase(x, f, start + apart, length) - phase(x, f, start, length) - 2 * math.pi * f * apart) / (2 * math.pi)
    return f + (turn - round(turn)) / apart


def record(rom, xml, text, tmp, *extra, right=False):
    pch, wav = (os.path.join(tmp, "o." + e) for e in ("pch", "wav"))
    open(pch, "w").write(text)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml, G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000")))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    at = 3 if right else 0
    return [int.from_bytes(raw[i + at:i + at + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3 * ch)]


def lines_of(want, top=10, floor=0.003):
    """The frequencies a model's samples have something at: the multiples of half the note up to 12 kHz
    with at least `floor` of the strongest."""
    found = []
    for h in range(1, int(12000 / (F0 / 2))):
        found.append((tone(want, h * F0 / 2, 0.15, 0.2), h * F0 / 2))
    found.sort(reverse=True)
    return [f for a, f in found[:top] if a > floor * found[0][0]]


def against(got, want, freqs=None):
    """The worst difference, in dB, between the lines of a recording and of the model, and the lines."""
    freqs = freqs or lines_of(want)
    worst, rows = 0.0, []
    for f in sorted(freqs):
        g, w = tone(got, f, 0.3, 0.2) / PATH, tone(want, f, 0.15, 0.2)
        d = 20 * math.log10(max(g, 1e-9) / max(w, 1e-9))
        worst = max(worst, abs(d))
        rows.append(f"{f:.0f} Hz {20 * math.log10(max(w, 1e-9)):.1f} ({d:+.2f})")
    return worst, "; ".join(rows)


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

    with tempfile.TemporaryDirectory() as tmp:
        def play(ops, seconds=0.55, off=None, note=NOTE, right=False, **more):
            extra = ["--note", str(note), "--note-at", "0.1", "--seconds", str(seconds)]
            return record(rom, xml, patch(ops, **more), tmp, *extra, *(["--note-off-at", str(off)] if off else []),
                          right=right)

        only = lambda k, o=HELD: {j: (o if j == k else SILENT) for j in (1, 2, 3, 4)}
        held = lambda f: math.sin(math.pi * f / 48000) / (math.pi * f / 48000)     # a value held for two samples
        # a full operator's sine at the output: what q (KA + KB |q|), q = p (1 - |p|), has at its own frequency
        full = sum(p * (1 - abs(p)) * (KA + KB * abs(p) * (1 - abs(p))) * math.sin(math.pi * p)
                   for p in ((i + 0.5) / 2000 - 1 for i in range(4000))) / 2000

        # one operator heard alone, each in turn
        worst_level = worst_cents = worst_harm = 0.0
        for k in (1, 2, 3, 4):
            x = play(only(k))
            a = tone(x, F0, 0.3, 0.2) / (full * PATH * 100 / 128 * held(F0))
            worst_level = max(worst_level, abs(a - 1))
            worst_cents = max(worst_cents, abs(1200 * math.log2(pitch(x, F0) / F0)))
            worst_harm = max(worst_harm, max(tone(x, F0 * h, 0.3, 0.2) for h in (2, 3, 5)) / tone(x, F0, 0.3, 0.2))
        report("each operator alone (algorithm 8)", worst_level < 0.02 and worst_cents < 1 and worst_harm < 0.006,
               f"its level is off by at most {worst_level * 100:.2f} % of a quarter of the word by Level 100, its pitch "
               f"by {worst_cents:.2f} cents; its second, third and fifth harmonics at most "
               f"{20 * math.log10(max(worst_harm, 1e-9)):.0f} dB under it")

        # Ratio, Fine, Detune
        rows, good = [], True
        for what, o, mult in (("Ratio 0", op(ratio=0), 0.5), ("Ratio 2", op(ratio=2), 2), ("Ratio 7", op(ratio=7), 7),
                              ("Ratio 31", op(ratio=31), 31), ("Fine 64", op(fine=64), 1.5),
                              ("Ratio 3, Fine 127", op(ratio=3, fine=127), 3 * (1 + 127 / 128)),
                              ("Detune 127", op(detune=127), 2 ** (63 / 1200)), ("Detune 0", op(detune=0), 2 ** (-64 / 1200))):
            x = play(only(1, o))
            f = F0 * mult
            cents = 1200 * math.log2(pitch(x, f) / f)
            a = tone(x, f, 0.3, 0.2) / (full * PATH * 100 / 128 * held(f))
            good &= abs(cents) < 1.5 and abs(a - 1) < 0.03
            rows.append(f"{what}: {f:.1f} Hz {cents:+.2f} cents, level {a:.3f}")
        report("Ratio, Fine, Detune", good, "; ".join(rows))

        # Level
        rows, good = [], True
        for v in (117, 107, 87, 67):
            x = play(only(1, op(level=v)))
            db = 20 * math.log10(tone(x, F0, 0.3, 0.2) / (full * PATH * 100 / 128 * held(F0)))
            good &= abs(db + (127 - v) / 2) < 0.2
            rows.append(f"{v}: {db:.2f} dB")
        x = play(only(1, op(level=0)))
        good &= max(abs(v) for v in x) == 0
        report("Level", good, "; ".join(rows) + f"; 0: peak {max(abs(v) for v in x)}")

        # the eight algorithms
        four = {1: op(ratio=1, level=127), 2: op(ratio=2, level=100), 3: op(ratio=3, level=104), 4: op(ratio=5, level=96)}
        for a in range(8):
            x = play(four, algorithm=a)
            worst, rows = against(x, model(four, algorithm=a))
            report(f"algorithm {a + 1}", worst < 0.5, f"the model's lines, dB (and what the module has more): {rows}")

        # Feedback
        for fb in (40, 80, 127):
            x = play(only(4), feedback=fb)
            worst, rows = against(x, model(only(4), feedback=fb))
            report(f"Feedback {fb} on operator 4 alone", worst < 0.6, rows)

        # Bright, and its input
        pair = {1: op(ratio=1), 2: op(ratio=2, level=108), 3: SILENT, 4: SILENT}
        for b, constant in ((127, None), (64, None), (0, None), (0, (64, 3))):
            x = play(pair, algorithm=4, bright=b, constant=constant)
            now = min(0x7FFFFF / 2 ** 23, b / 128 + (4 * constant[0] / 128 * 0.25 if constant else 0))
            want = model(pair, algorithm=4, bright=now)
            worst, rows = against(x, want, lines_of(model(pair, algorithm=4))[:6])
            report(f"Bright {b}" + (f" and a Constant of {constant[0]} in its input" if constant else ""), worst < 0.5 or
                   (b == 0 and not constant and tone(x, 2 * F0, 0.3, 0.2) < 1e-4 * tone(x, F0, 0.3, 0.2)), rows)

        # an envelope
        def level_at(x, t, f=F0, length=0.004):
            return tone(x, f, t, length)
        x = play(only(1, op(attack=70)), seconds=0.1 + ATTACK_S[70] * 1.6)
        first = next(i for i, v in enumerate(x) if v) / FS
        top = level_at(x, first + ATTACK_S[70] * 1.4)
        half = next(t for t in (first + i * 0.0005 for i in range(4000)) if level_at(x, t) >= top / 2) + 0.002 - first
        report("Attack 70", abs(half / (ATTACK_S[70] / 2) - 1) < 0.05,
               f"the first sound {first - 0.1:.4f} s after the key's message, half the level {half:.4f} s after it, "
               f"of {ATTACK_S[70]:.4f} s to the top")
        d = FALL_S[55]
        x = play(only(1, op(decay=55, sustain=0)), seconds=0.1 + d * 0.8)
        a, b = level_at(x, 0.1 + d * 0.2), level_at(x, 0.1 + d * 0.6)
        fall = 20 * math.log10(a / b) / 0.4
        report("Decay 55 to Sustain 0", abs(fall / 60 - 1) < 0.05, f"{fall:.1f} dB in {d:.3f} s, of 60")
        x = play(only(1, op(decay=20, sustain=107)), seconds=0.6)
        s = 20 * math.log10(tone(x, F0, 0.35, 0.2) / (full * PATH * 100 / 128 * held(F0)))
        report("Sustain 107", abs(s + 10) < 0.25, f"{s:.2f} dB, of -10")
        r = FALL_S[45]
        x = play(only(1, op(release=45)), seconds=0.3 + r * 0.8, off=0.3)
        a, b = level_at(x, 0.3 + r * 0.2), level_at(x, 0.3 + r * 0.6)
        fall = 20 * math.log10(a / b) / 0.4
        report("Release 45", abs(fall / 60 - 1) < 0.05, f"{fall:.1f} dB in {r:.3f} s, of 60")

        # the key let go while the envelope rises: down from where it was
        t = ATTACK_S[90]
        x = play(only(1, op(attack=90, release=20)), seconds=0.1 + t / 2 + 0.2, off=0.1 + t / 2)
        first = next(i for i, v in enumerate(x) if v) / FS
        reached = level_at(x, 0.1 + t / 2 - 0.006) / (full * PATH * 100 / 128 * held(F0))
        want = (0.1 + t / 2 - 0.004 - first) / t
        after = level_at(x, 0.1 + t / 2 + 0.1) / (full * PATH * 100 / 128 * held(F0))
        report("the key let go half way up Attack 90", abs(reached / want - 1) < 0.06 and after < 0.002,
               f"{reached:.3f} of the level at the release ({want:.3f} by the time it had), {after:.5f} 100 ms later")

        # Velocity
        rows, good = [], True
        for knob, constant in ((127, 0), (127, 64), (127, 127), (64, 0)):
            x = play(only(1, op(velocity=knob)), constant=(constant, 2))
            a = tone(x, F0, 0.3, 0.2) / (full * PATH * 100 / 128 * held(F0))
            want = 1 - knob / 128 * max(0.0, 0x7F / 128 - constant / 128)
            good &= abs(a - want) < 0.02
            rows.append(f"knob {knob}, a Constant of {constant}: {a:.3f} of the level, {want:.3f} by the rule")
        report("Velocity", good, "; ".join(rows))

        # In 1: another Op4's sine, off the note's harmonics so that no two lines meet
        other = only(1, op(ratio=2, fine=37, level=100))
        index = LEVEL[100] * full / 0.25 * 0.25 * 100 / 128          # the other's sine at this one's input
        fm = F0 * 2 * (1 + 37 / 128)
        x = play(only(1), second=other)
        want = model(only(1), into1=lambda t: index * math.sin(2 * math.pi * fm * t) * held(fm))
        freqs = [f for f in (F0 + n * fm for n in range(-3, 4)) if 40 < abs(f) < 12000]
        worst, rows = against(x, want, [abs(f) for f in freqs])
        report("In 1 from a second Op4", worst < 0.6, rows)

        # Out 3
        pairs = {1: SILENT, 2: SILENT, 3: op(ratio=1), 4: op(ratio=3, level=100)}
        x = play(pairs, algorithm=4, out3=True, right=True)
        worst, rows = against(x, model(pairs, algorithm=4, third=True))
        report("Out 3: operator 3 with 4 into it", worst < 0.5, rows)

        # no note; the demonstration patch
        x = record(rom, xml, patch(four, algorithm=0), tmp, "--note", "-1", "--seconds", "0.4")
        report("no note", max(abs(v) for v in x) == 0, f"peak {max(abs(v) for v in x)}")
        shipped = open(os.path.join(HERE, "op4.pch")).read()
        x = record(rom, xml, shipped, tmp, "--note", "60", "--note-at", "0.1", "--note-off-at", "0.6", "--seconds", "1.2")
        peak = lambda a, b: max(abs(v) for v in x[int(a * FS):int(b * FS)])
        report("op4.pch", peak(0.1, 0.2) > 0.02 and peak(0.1, 0.2) > 2 * peak(0.5, 0.6) and peak(1.0, 1.2) < 1e-4,
               f"peak {peak(0.1, 0.2):.4f} in the first 100 ms, {peak(0.5, 0.6):.4f} before the release, "
               f"{peak(1.0, 1.2):.6f} at the end")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
