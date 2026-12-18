#!/usr/bin/env python3
"""Checks the StrikeFold (frame8's variant 3) in G1-Emu with the G1-Mods ROM.

    modules/strikefold/check_strikefold.py

strikefold.pch: an OscA's sine into In, a Keyboard's gate into Strike, Out on outputs 1 and 2.
Without a note (the last half second of 1 s measured):
- Fold 0: silence.
- Fold 19 and 38, the VCA below the folds: the sine at half and at full level, unfolded (the same
  zero crossings); full is the level Fold lets through at its 0.
- Fold 100: folded, three times the zero crossings.
- Fold 127: past the last fold, the wave flattens: far more of it sits at its peak than at 100.
- Mode 1 (wrap) at Fold 100: the wave jumps (a step of more than half its peak from one sample to
  the next), where folded it never does.
With Fold 0 and a note at 0.1 s (a strike):
- silence before it, the full level right after it, and less and less after (Decay 96);
- the attack: no step at the strike (the largest step from a sample to the next in its first 0.5 ms, the VCA's
  opening, under a tenth of its peak), the level rising over the attack's 2 ms (half the peak 10 to 400 samples after the first sound);
- Decay 70 is gone 0.2 s later, Decay 115 still rings after 0.9 s.
Symm, an offset after the hold over a whole period of the fold: at Fold 127 Symm 64 is the wave of Symm 0
turned over, sample for sample. Symm CV (a Constant into it, Symm amt 127): +1/32 gives Symm 16's wave and
-1/32 Symm 112's (the values the wave takes, sorted, within 3 % of the peak); Symm amt 0 lets none through.
The glide: with a constant at In (the output at rest, the DC blocker having taken it out), Fold stepped 60
to 80 and then Symm 30 to 50, a step every 20 ms: no sample moves more than 0.0002 from the one before
(without the glide a Fold step jumped 0.009 at this level, a Symm step 0.0005).
The library: its words are at the top of every DSP's program memory, and the module's code
calls it there (`jsr (r1)` in the chain, fold_core's address, Mode 0's word, in that DSP's X memory).
Exit code 0 when all hold.
"""
import os
import re
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
BASE = "2 109 8 0 0 0 127 96 0 0 0 "
# Out's scale against a plain fraction (build.py's OUT_SCALE / 2^16): since 2026-12-14 the module puts out its full
# swing at a quarter at Out 110, as Clavia's oscillators do; the levels below were measured before at value / 128
LEVEL = round(2 ** 21 / 110) / 2 ** 16


def record(rom, xml, patch, tmp, *extra, env=None):
    pch, wav = (os.path.join(tmp, "s." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml, **(env or {})))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch]


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if not os.environ.get("G1MODS_NOBUILD"):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "strikefold.pch")).read()
    assert BASE in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    peak = lambda y: max(abs(v) for v in y)
    crossings = lambda y: sum(1 for i in range(1, len(y)) if y[i - 1] < 0 <= y[i])
    at_peak = lambda y: sum(1 for v in y if abs(v) > 0.97 * peak(y)) / len(y)

    with tempfile.TemporaryDirectory() as tmp:
        def play(fold=0, decay=96, *extra, mode=0):
            return record(rom, xml, base.replace(BASE, f"2 109 8 {fold} 0 0 127 {decay} {mode} 0 0 "), tmp, *extra)

        still = lambda fold: play(fold, 96, "--note", "-1", "--seconds", "1")[48000:]
        y0, y19, y38, y100, y127 = (still(f) for f in (0, 19, 38, 100, 127))
        report("Fold 0", peak(y0) < 1e-5, f"peak {peak(y0):.6f}")
        # unfolded, both cross zero as often as the wave; two recordings start at different phases of it, so
        # their counts may differ by the one crossing at the window's edge (a fold adds hundreds: Fold 100)
        report("Fold 19 and 38", abs(peak(y19) / peak(y38) - 0.5) < 0.03 and abs(crossings(y19) - crossings(y38)) <= 1 and abs(peak(y38) / (0.179 * LEVEL) - 1) < 0.03,
               f"peaks {peak(y19):.4f} and {peak(y38):.4f}, {crossings(y19)} and {crossings(y38)} zero crossings")
        report("Fold 100", abs(crossings(y100) - 3 * crossings(y38)) <= 3, f"{crossings(y100)} zero crossings (unfolded: {crossings(y38)})")
        report("Fold 127", at_peak(y127) > 3 * at_peak(y100) and abs(peak(y127) / peak(y100) - 1) < 0.02,
               f"{at_peak(y127):.2f} of the wave at its peak (Fold 100: {at_peak(y100):.2f}), the same peak {peak(y127):.4f}")

        jumps = lambda y: sum(1 for i in range(1, len(y)) if abs(y[i] - y[i - 1]) > peak(y) / 2)
        yw = play(100, 96, "--note", "-1", "--seconds", "1", mode=1)[48000:]
        report("Wrap 100", jumps(yw) > crossings(y38) and jumps(y100) == 0,
               f"{jumps(yw)} jumps in 0.5 s (folded: {jumps(y100)}; {crossings(y38)} zero crossings unfolded)")

        struck = lambda decay: play(0, decay, "--note", "60", "--note-at", "0.1", "--seconds", "1.2")
        part = lambda y, a, b: peak(y[int(a * 96000):int(b * 96000)])
        y = struck(96)
        steps = [part(y, 0.10, 0.12), part(y, 0.70, 0.72), part(y, 1.10, 1.12)]
        report("Strike", part(y, 0, 0.09) < 1e-5 and steps[0] > 0.45 * LEVEL and steps[0] > 2 * steps[1] > 4 * steps[2] > 0,
               f"before {part(y, 0, 0.09):.6f}; then {steps[0]:.3f}, 0.6 s later {steps[1]:.3f}, 1 s later {steps[2]:.4f}")
        # the attack (build.py): the envelope rises from 0 to 1 in 2 ms, so the VCA opens over its first 0.6 ms and
        # the level does not step at the strike (it did, to wherever the wave was, in one sample, until 2026-12-16)
        on = next(i for i, v in enumerate(y) if abs(v) > 1e-6)
        step = max(abs(y[i] - y[i - 1]) for i in range(on, on + 48))
        full = next(i for i in range(on, on + 960) if abs(y[i]) > 0.5 * steps[0]) - on
        report("Attack", step < 0.1 * steps[0] and 10 <= full <= 400,
               f"the largest step from a sample to the next in the strike's first 0.5 ms {step / steps[0]:.3f} of its "
               f"peak; half the peak {full} samples ({full / 96:.2f} ms) after the first sound")
        short, long = struck(70), struck(115)
        report("Decay", part(short, 0.30, 0.32) < 0.01 * LEVEL and part(long, 1.10, 1.12) > 0.45 * LEVEL,
               f"Decay 70: {part(short, 0.30, 0.32):.4f} after 0.2 s; Decay 115: {part(long, 1.10, 1.12):.3f} after 1 s")

        # Symm, an offset after the hold, over a whole period of the fold (0 to 4): at Fold 127, past the last
        # fold, Symm 64 is the wave of Symm 0 turned over, sample for sample
        sym = lambda fold, symm, amt=0, patch=base: record(rom, xml, patch.replace(BASE, f"2 109 8 {fold} {symm} 0 127 96 0 {amt} 0 "),
                                                         tmp, "--note", "-1", "--seconds", "1")[48000:]
        ya, yh = sym(127, 0), sym(127, 64)
        turned = max(abs(a + b) for a, b in zip(ya, yh))
        report("Symm 64", turned < peak(ya) / 50 and at_peak(ya) > 0.2,
               f"at Fold 127 Symm 0 and Symm 64 added: at most {turned:.5f} of a peak of {peak(ya):.4f} ({at_peak(ya):.2f} of the wave held at its peak)")
        # Symm CV: a Constant (type 43, bipolar: 72 is +1/32, 56 -1/32) into it, Symm amt 127: Symm 16's offset up and
        # Symm 112's down (an eighth of a period below 0 is seven eighths above it); Symm amt 0: none
        withcv = lambda v: (base.replace("4 1 0 0 \n", "4 1 0 0 \n5 43 0 30 \n")
                            .replace("0 3 0 0 2 0 1 \n", "0 2 3 0 5 0 1 \n0 3 0 0 2 0 1 \n")
                            .replace("3 4 3 127 0 0 \n", f"3 4 3 127 0 0 \n5 43 2 {v} 0 \n")
                            .replace("4 Keyboard\n", "4 Keyboard\n5 Constant\n"))
        assert withcv(72).count("5 43") == 2, "strikefold.pch's layout changed"
        # (a Constant more in the patch may start the sound at another phase: compared by the values a wave takes,
        # sorted, which do not depend on where it starts)
        same = lambda a, b: max(abs(x - y) for x, y in zip(sorted(a), sorted(b))) / peak(b)
        up, down, none = sym(100, 0, 127, withcv(72)), sym(100, 0, 127, withcv(56)), sym(100, 0, 0, withcv(127))
        y16, y112, y0 = sym(100, 16), sym(100, 112), sym(100, 0)
        report("Symm CV", same(up, y16) < 0.03 and same(down, y112) < 0.03 and same(none, y0) < 0.01 < 0.1 < same(y16, y0),
               f"at Fold 100, CV +1/32 against Symm 16: {same(up, y16):.4f} of the peak apart; CV -1/32 against Symm 112: "
               f"{same(down, y112):.4f}; Symm amt 0 against no CV: {same(none, y0):.4f} (Symm 16 against Symm 0: {same(y16, y0):.3f})")

        # a Constant (type 43, at 127: about 1) in place of the OscA
        still = base.replace("1 7 0 7", "1 43 0 7").replace("1 7 10 65 64 64 64 0 0 0 0 0 0", "1 43 2 127 0")
        steps = [a for i in range(20) for a in ("--param-at", f"{0.5 + 0.02 * i:.2f}:1:2:0:{61 + i}")]
        steps += [a for i in range(20) for a in ("--param-at", f"{0.95 + 0.02 * i:.2f}:1:2:1:{31 + i}")]
        ys = record(rom, xml, still.replace(BASE, "2 109 8 60 30 0 127 96 0 0 0 "), tmp, "--note", "-1",
                    "--seconds", "1.4", *steps)[int(0.45 * 96000):]
        jump = max(abs(ys[i] - ys[i - 1]) for i in range(1, len(ys)))
        report("Glide", jump < 0.0002, f"the largest step from a sample to the next {jump:.6f}")

        dump = os.path.join(tmp, "dump")
        os.mkdir(dump)
        record(rom, xml, base.replace(BASE, "2 109 8 60 0 0 127 96 0 0 0 "), tmp, "--note", "-1", "--seconds", "0.3", env={"G1_DUMP": dump})
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import dspasm
        lib = dspasm.assemble(os.path.join(ROOT, "lib", "foldcore.asm"))[0]
        dsps = 1 if os.environ.get("G1_MODEL") == "micro" else 4     # the Micro Modular has one DSP
        mem = [[int(x, 16) for x in re.findall(r"\b[0-9a-f]{6}\b", open(os.path.join(dump, f"dsp{k}_p.hex")).read())] for k in range(dsps)]
        # (and nothing else up there: the library is in a DSP once, not once a module that names it)
        there = [m[0x1000 - len(lib):] == list(lib) and all(w == 0x00000C for w in m[0xF00:0x1000 - len(lib)]) for m in mem]
        # the call is `jsr (r1)`, r1 from Mode's X word: the entry's address (build.py), fold_core's at Mode 0,
        # which is the library's first word
        call, entry = 0x0BE180, 0x1000 - len(lib)
        xmem = [[int(x, 16) for x in re.findall(r"\b[0-9a-f]{6}\b", open(os.path.join(dump, f"dsp{k}_x.hex")).read())] for k in range(dsps)]
        called = [call in m[:0x1000 - len(lib)] and entry in x for m, x in zip(mem, xmem)]
        report("the library", all(there) and any(called),
               f"{len(lib)} words at P:${0x1000 - len(lib):03X} on DSP 0-{dsps - 1}: {there}; the call ${call:06X} in a chain "
               f"and the entry ${entry:06X} in its X memory: {called}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
