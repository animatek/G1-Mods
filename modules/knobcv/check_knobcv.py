#!/usr/bin/env python3
"""Checks KnobCV (frame8's variant 38) in G1-Emu with the G1-Mods ROM.

    modules/knobcv/check_knobcv.py

A Constant into In, an oscillator (a sine) on the synth's first output, and the panel's knob 1
assigned to the oscillator's coarse pitch (64), so the parameter is heard as semitones.
- In at 0: the pitch as the patch has it.
- In at +16 and -16 units, Amount 127: 31 semitones up and 32 down (the word is rounded down).
- Amount 64: half of that. Amount 0: nothing.
- In at +64 units: the parameter stops at its top, 127.
- Knob set to a knob that is assigned to nothing, and one assigned to another parameter (the fine
  pitch): the coarse pitch stays.
- While it plays: the Constant turned and the pitch follows; Amount turned to 0 and the pitch is
  back; the parameter itself turned (the centre moves) and the pitch is that value and In's share.
- What it no longer turns comes back to its own value: Knob turned to another knob, the module deleted.
- In the common section, turning a parameter of the poly section; with four voices asked for.
- Two in one patch, on two knobs and two modules' parameters.
- Noise in the RAM before the start, three seeds.
- The patch stored in a bank and loaded from it: the parameter is given its value again.
- The main loop's time: the FlipFlop's patch toggling on its clock with a KnobCV beside it that has a
  new value to give at every turn (an audio oscillator into In): the FlipFlop misses no clock edge.
- knobcv.pch as it is.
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


def patch(const=64, amount=127, knob=0, coarse=64, knobs=("1 3 0 0 ",), section=1, voices=1, second=None):
    """1 KnobCV, 2 a Constant (bipolar: 64 is 0) into its In, both in `section` (1 poly, 0 common); in the poly
    section 3 OscA (a sine) and 4 the outputs. second: (knob, const, amount) of a second KnobCV and Constant,
    modules 5 and 6 of the poly section."""
    def block(tag, poly, common=()):
        return (f"[{tag}]\n1 \n" + "".join(r + "\n" for r in poly) + f"[/{tag}]\n"
                f"[{tag}]\n0 \n" + "".join(r + "\n" for r in common) + f"[/{tag}]\n")
    mine = lambda rows: (rows, []) if section == 1 else ([], rows)
    extra = lambda rows: rows if second else []
    parts = []
    for tag, own, rest in (
            ("ModuleDump", ["1 109 0 2 ", "2 43 0 0 "], ["3 7 0 5 ", "4 4 0 11 "] + extra(["5 109 0 13 ", "6 43 0 16 "])),
            ("CableDump", ["1 1 0 0 2 0 1 "], ["0 4 0 0 3 0 1 ", "0 4 1 0 3 0 1 "] + extra(["1 5 0 0 6 0 1 "])),
            ("ParameterDump", [f"1 109 8 {knob} {amount} 0 0 0 0 0 0 ", f"2 43 2 {const} 0 "],
             [f"3 7 10 {coarse} 64 64 64 0 0 0 0 0 0 ", "4 4 3 110 0 0 "]
             + (extra([f"5 109 8 {second[0]} {second[2]} 0 0 0 0 0 0 ", f"6 43 2 {second[1]} 0 "]) if second else [])),
            ("CustomDump", ["1 1 38 "], ["3 1 0 "] + extra(["5 1 38 "])),
            ("NameDump", ["1 KnobCV", "2 CV"], ["3 Osc", "4 Out"] + extra(["5 KnobCV2", "6 CV2"]))):
        poly, common = mine(own)
        parts.append((tag, poly + rest, common))
    text = dict((tag, block(tag, poly, common)) for tag, poly, common in parts)
    return (f"[Header]\nVersion=Nord Modular patch 3.0\n0 127 0 127 2 0 0 {voices} 4000 2 1 1 0 0 0 0 1 1 1 1 1 1 1 \n[/Header]\n"
            + text["ModuleDump"] + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n" + text["CableDump"]
            + text["ParameterDump"]
            + "[MorphMapDump]\n0 0 0 0 \n[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
            "[KnobMapDump]\n" + "".join(k + "\n" for k in knobs) + "[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n"
            + text["CustomDump"] + text["NameDump"])


def pitch(x, a, b):
    """The note (semitones, 69 = 440 Hz) of x between a and b seconds, from its rising zero crossings."""
    seg = x[int(a * FS):int(b * FS)]
    z = [i + seg[i - 1] / (seg[i - 1] - seg[i]) for i in range(1, len(seg)) if seg[i - 1] < 0 <= seg[i]]
    if len(z) < 3:
        return None
    return 69 + 12 * math.log2(FS * (len(z) - 1) / (z[-1] - z[0]) / 440)


def record(rom, xml, text, tmp, seconds, *extra, env=None):
    pch, wav = (os.path.join(tmp, "o." + e) for e in ("pch", "wav"))
    open(pch, "w").write(text)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, "--note", "-1", "--seconds", str(seconds), *extra], check=True,
                   capture_output=True, env={**os.environ, "G1_MODULES_XML": xml, "G1_BOOTMS": os.environ.get("G1_BOOTMS", "4000"), **(env or {})})
    w = wave.open(wav)
    n, c = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    return [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3 * c)]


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
        note = lambda seconds=1.2, *extra, **more: pitch(record(rom, xml, patch(**more), tmp, seconds, *extra), 0.6, seconds - 0.05)
        base = note(const=64)
        report("In at 0", base is not None, f"the pitch as the patch has it, note {base:.2f}")
        rows, good = [], True
        for const, amount, want in ((80, 127, 31), (48, 127, -32), (80, 64, 16), (48, 64, -16), (80, 0, 0), (127, 0, 0)):
            got = note(const=const, amount=amount) - base
            good &= abs(got - want) < 0.05
            rows.append(f"In {const - 64:+d}, Amount {amount}: {got:+.2f} ({want:+d})")
        report("In and Amount", good, "; ".join(rows))
        top = note(const=127, amount=127, coarse=100) - base
        low = note(4.0, const=0, amount=127, coarse=30) - base   # 8 Hz: a longer look
        report("the parameter's ends", abs(top - 63) < 0.05 and abs(low + 64) < 0.05,
               f"coarse 100 with In +63: {top:+.2f} (+63: 127); coarse 30 with In -64: {low:+.2f} (-64: 0)")
        none = note(const=80, knob=5) - base
        other = note(const=80, knob=1, knobs=("1 3 0 0 ", "1 3 1 1 ")) - base
        report("another knob", abs(none) < 0.05 and 0.1 < abs(other) < 1.0,
               f"Knob at a knob assigned to nothing: {none:+.2f}; at one assigned to the fine pitch: {other:+.2f} "
               f"(the coarse pitch stays, the fine one moves)")
        # while it plays: the Constant to +16 at 1 s, Amount to 0 at 2 s
        x = record(rom, xml, patch(const=64), tmp, 3.0, "--param-at", "1.0:1:2:0:80", "--param-at", "2.0:1:1:1:0")
        live = [pitch(x, a, a + 0.4) - base for a in (0.5, 1.5, 2.5)]
        report("the Constant turned, then Amount to 0", abs(live[0]) < 0.05 and abs(live[1] - 31) < 0.05 and abs(live[2]) < 0.05,
               f"{live[0]:+.2f}, {live[1]:+.2f} after the Constant goes to +16, {live[2]:+.2f} after Amount goes to 0")
        # the parameter itself turned while In holds +16: the centre moves
        x = record(rom, xml, patch(const=80), tmp, 2.0, "--param-at", "1.0:1:3:0:52")
        moved = [pitch(x, a, a + 0.4) - base for a in (0.5, 1.5)]
        report("the parameter turned under it", abs(moved[0] - 31) < 0.05 and abs(moved[1] - 19) < 0.05,
               f"{moved[0]:+.2f} with the coarse pitch at 64, {moved[1]:+.2f} after it goes to 52 (+19: 52 and 31 more)")
        # what it no longer turns comes back: Knob turned to a knob assigned to nothing, to another parameter's
        # knob, and the module deleted, each at 1 s with In at +16
        rows, good = [], True
        for what, args, knobs in (("Knob to a knob with nothing", ("--param-at", "1.0:1:1:0:5"), ("1 3 0 0 ",)),
                                  ("Knob to the fine pitch's knob", ("--param-at", "1.0:1:1:0:1"), ("1 3 0 0 ", "1 3 1 1 ")),
                                  ("the module deleted", ("--delete-module-at", "1.0:1:1"), ("1 3 0 0 ",))):
            x = record(rom, xml, patch(const=80, knobs=knobs), tmp, 2.0, *args)
            was, now = pitch(x, 0.5, 0.9) - base, pitch(x, 1.5, 1.9) - base
            good &= abs(was - 31) < 0.05 and abs(now) < (1.0 if "fine" in what else 0.05)
            rows.append(f"{what}: {was:+.2f}, then {now:+.2f}")
        report("what it no longer turns comes back", good, "; ".join(rows))
        # in the common section, turning a parameter of the poly section; with four voices asked for
        common = note(const=80, section=0) - base
        four = note(const=80, section=0, voices=4) - base
        report("in the common section", abs(common - 31) < 0.05 and abs(four - 31) < 0.05,
               f"{common:+.2f} with one voice, {four:+.2f} with four asked for")
        # two of them in one patch, on two knobs: the oscillator's coarse pitch (+16) and the output's level (down)
        K2 = ("1 3 0 0 ", "1 4 0 1 ")
        loud = record(rom, xml, patch(const=80, knobs=K2, second=(1, 64, 127)), tmp, 1.2)
        soft = record(rom, xml, patch(const=80, knobs=K2, second=(1, 24, 127)), tmp, 1.2)
        peak = lambda x: max(abs(v) for v in x[int(0.6 * FS):int(1.15 * FS)])
        notes = [pitch(x, 0.6, 1.15) - base for x in (loud, soft)]
        report("two in one patch", all(abs(n - 31) < 0.05 for n in notes) and peak(soft) < 0.5 * peak(loud),
               f"the first on the pitch: {notes[0]:+.2f} and {notes[1]:+.2f}; the second on the output's level, In 0 and "
               f"-40: the peak {peak(loud):.4f} and {peak(soft):.4f}")
        # noise in the RAM before the start (slots never used hold it on a real G1)
        seeds = [pitch(record(rom, xml, patch(const=80), tmp, 1.2, env={"G1_RAMNOISE": str(seed)}), 0.6, 1.15) - base for seed in (1, 2, 3)]
        report("noise in the RAM", all(abs(v - 31) < 0.05 for v in seeds), " ".join(f"{v:+.2f}" for v in seeds))
        # the patch stored in a bank from the panel and loaded from it (G1-Emu's G1_PREPRESS: Store twice, the dial,
        # Play twice): the OS puts every parameter at its own value, and the module's record where it was
        x = record(rom, xml, patch(const=80), tmp, 2.0, env={"G1_PREPRESS": "0.6,0.6,d1,1.3,1.3", "G1_BOOTMS": "9000"})
        again = pitch(x, 0.3, 0.9) - base, pitch(x, 1.3, 1.9) - base
        report("the patch loaded again from a bank", all(abs(v - 31) < 0.05 for v in again),
               f"{again[0]:+.2f} and {again[1]:+.2f} a second on (+31: In's +16 again)")
        # the main loop has little to spare (the FlipFlop's own test is what shows it): the FlipFlop's patch,
        # toggling on a 48 Hz clock, with a KnobCV in it that is given an audio oscillator, so that it has a
        # new value for its parameter (a Constant's, heard on output 2) every time its turn comes
        import importlib.util
        spec = importlib.util.spec_from_file_location("ff", os.path.join(ROOT, "modules", "flipflop", "check_flipflop.py"))
        ff = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ff)
        t = open(os.path.join(ROOT, "modules", "flipflop", "flipflop-lfo.pch")).read()
        for a, b in (("6 120 1 0 \n", "6 120 1 1 \n7 43 2 64 0 \n8 109 8 0 127 0 0 0 0 0 0 \n"),
                     (ff.LFO_TO_IN, "0 8 0 0 2 0 1 \n"), ("0 5 1 0 3 1 1 \n", "0 5 1 0 7 0 1 \n"),
                     ("6 120 8 12 \n", "6 120 8 12 \n7 43 2 20 \n8 109 2 16 \n"),
                     ("[KnobMapDump]\n", "[KnobMapDump]\n1 7 0 0 \n"),
                     ("[NameDump]\n1 \n", "[CustomDump]\n1 \n8 1 38 \n[/CustomDump]\n[CustomDump]\n0 \n[/CustomDump]\n[NameDump]\n1 \n"),
                     ("6 FlipFlop\n", "6 FlipFlop\n7 Target\n8 KnobCV\n")):
            assert t.count(a) == 1, a
            t = t.replace(a, b)
        os.environ.setdefault("G1_BOOTMS", "4000")       # (the FlipFlop's record takes it from the environment)
        q, target, c, nq = ff.record(rom, xml, t, tmp, "busy")
        e, ch = ff.edges(c), ff.changes(q)
        gives = len(ff.changes(target[ff.SETTLE:]))
        report("a busy KnobCV beside the FlipFlop", abs(len(ch) - len(e)) <= 1 and set(ch) <= set(e) and ff.not_inverse(q, nq) == 0
               and gives > 600,
               f"{len(e)} clock edges, {len(ch)} Q changes, {len([i for i in ch if i not in set(e)])} off an edge; "
               f"the parameter given a new value {gives} times in 6 s ({gives / 6:.0f} a second)")
        x = record(rom, xml, open(os.path.join(HERE, "knobcv.pch")).read(), tmp, 1.2)
        own = pitch(x, 0.7, 1.15) - base
        report("knobcv.pch", abs(own - 23) < 0.05, f"{own:+.2f} from the pitch at 64 (+23: the Constant at +12)")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
