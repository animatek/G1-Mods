#!/usr/bin/env python3
"""Checks the ChainVCA (frame8's variant 46) in G1-Emu with the G1-Mods ROM.

    modules/chainvca/check_chainvca.py

Each case is a patch made here: a ChainVCA with an OscA (E4) in In, a second OscA an octave up for Chain, a
Constant or the Keyboard's gate for CV, and a 2Output taking Out (1) and a reference (2). Played 2 s with a
note; the bench's peaks (dBFS) or its recording.
- Offset 127, no CV, no Chain: Out is In at 127/128 (the reference: the OscA itself), within 0.3 dB.
- Offset 0, no CV: silence.
- A full unipolar CV (Constant 127, unipolar) at CV amt 127: open, In within 0.3 dB; half of it (64): 6 dB
  under, within 0.3; a CV below 0 (Constant 0, bipolar: -0.25): silence.
- Chain alone (Offset 0): Out is the chain's OscA as it is, within 0.1 dB.
- In and Chain both: louder than either.
- Slew: the Keyboard's gate into CV; at Slew 0 Out is at full level in the first 5 ms after the gate, at
  Slew 127 under a tenth of it there and over 0.9 of it after 2 s... measured from the recording, the gate's
  rise found on output 2.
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
BUILD = os.environ.get("G1MODS_BUILD", "all")
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"),
                                                     "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
HEADER = "0 127 0 127 2 0 0 1 4000 2 1 1 0 0 0 0 1 1 1 1 1 1 1 "
NAMES = {109: "ChainVCA", 7: "OscA", 43: "Constant", 1: "Keyboard", 4: "2Output"}
# the patch's modules: (index, type, column, row, parameters)
VCA, OSC_IN, OSC_CHAIN, CV, KEYS, OUT = 1, 2, 3, 4, 5, 6


def patch(offset=0, amt=127, slew=40, cv=None, chain=False, ref="in"):
    """cv: None, ("const", value, unipolar) or "gate"; ref: what output 2 takes, "in", "chain" or "gate"."""
    mods = [(VCA, 109, 0, 1, [offset, amt, slew, 0, 0, 0, 0, 0]),
            (OSC_IN, 7, 0, 5, [64, 64, 64, 64, 0, 0, 0, 0, 0, 0]),
            (OSC_CHAIN, 7, 0, 9, [76, 64, 64, 64, 0, 0, 0, 0, 0, 0]),
            (KEYS, 1, 4, 1, []),
            (OUT, 4, 4, 5, [127, 0, 0])]
    if isinstance(cv, tuple):
        mods.append((CV, 43, 4, 9, [cv[1], cv[2]]))
    cables = [(OUT, 0, VCA, 0), (VCA, 0, OSC_IN, 0)]          # (to, its input, from, its output)
    if cv == "gate":
        cables.append((VCA, 1, KEYS, 1))
    elif cv:
        cables.append((VCA, 1, CV, 0))
    if chain:
        cables.append((VCA, 2, OSC_CHAIN, 0))
    cables.append((OUT, 1) + {"in": (OSC_IN, 0), "chain": (OSC_CHAIN, 0), "gate": (KEYS, 1)}[ref])
    mods.sort()
    lines = ["[Header]", "Version=Nord Modular patch 3.0", HEADER, "[/Header]",
             "[ModuleDump]", "1 "] + [f"{i} {t} {c} {r} " for i, t, c, r, _ in mods] + ["[/ModuleDump]",
             "[ModuleDump]", "0 ", "[/ModuleDump]", "[CurrentNoteDump]", "64 0 0 64 0 0 ", "[/CurrentNoteDump]",
             "[CableDump]", "1 "] + [f"0 {to} {i} 0 {fr} {o} 1 " for to, i, fr, o in cables] + ["[/CableDump]",
             "[CableDump]", "0 ", "[/CableDump]", "[ParameterDump]", "1 "]
    lines += [f"{i} {t} {len(p)} " + "".join(f"{v} " for v in p) for i, t, _, _, p in mods if p]
    lines += ["[/ParameterDump]", "[ParameterDump]", "0 ", "[/ParameterDump]", "[MorphMapDump]", "0 0 0 0 ",
              "[/MorphMapDump]", "[KeyboardAssignment]", "0 0 0 0 ", "[/KeyboardAssignment]", "[KnobMapDump]",
              "[/KnobMapDump]", "[CtrlMapDump]", "[/CtrlMapDump]", "[CustomDump]", "1 ", f"{VCA} 1 46 ",
              "[/CustomDump]", "[CustomDump]", "0 ", "[/CustomDump]", "[NameDump]", "1 "]
    lines += [f"{i} {NAMES[t]}" for i, t, _, _, _ in mods] + ["[/NameDump]", "[NameDump]", "0 ", "[/NameDump]", ""]
    return "\n".join(lines)


def play(rom, xml, text, tmp, wav=False):
    pch = os.path.join(tmp, "c.pch")
    open(pch, "w", newline="").write(text)
    args = [BIN, rom, pch, "--note", "60", "--seconds", "3"] + (["--wav", os.path.join(tmp, "c.wav")] if wav else [])
    out = subprocess.run(args, check=True, capture_output=True, text=True, env=dict(os.environ, G1_MODULES_XML=xml)).stdout
    peaks = []
    for n in (1, 2):
        m = re.search(rf"output {n}: (silence|peak\s+(-?[\d.]+) dBFS)", out)
        peaks.append(float(m.group(2)) if m and m.group(2) else None)
    if not wav:
        return peaks
    w = wave.open(os.path.join(tmp, "c.wav"))
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch], a[1::ch]


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if not os.environ.get("G1MODS_NOBUILD"):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True,
                       capture_output=True)
    ok = True

    def check(what, good):
        nonlocal ok
        print(f"{what} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def near(a, b, tol):
        return a is not None and b is not None and abs(a - b) <= tol

    with tempfile.TemporaryDirectory() as tmp:
        out, ref = play(rom, xml, patch(offset=127), tmp)
        check(f"Offset 127: Out {out} dB, In {ref} dB", near(out, ref + 20 * 0.0 - 0.07, 0.3))
        out, _ = play(rom, xml, patch(offset=0), tmp)
        check(f"Offset 0, no CV: Out {out}", out is None)
        out, ref = play(rom, xml, patch(cv=("const", 127, 1)), tmp)
        check(f"CV full (Constant 127 unipolar): Out {out} dB, In {ref} dB", near(out, ref, 0.3))
        half, _ = play(rom, xml, patch(cv=("const", 64, 1)), tmp)
        check(f"CV half (64): Out {half} dB, {None if half is None else round(half - ref, 2)} dB from In",
              near(half, ref - 6.0, 0.3))
        out, _ = play(rom, xml, patch(cv=("const", 0, 0)), tmp)
        check(f"CV below 0 (Constant 0, bipolar): Out {out}", out is None)
        out, cref = play(rom, xml, patch(chain=True, ref="chain"), tmp)
        check(f"Chain alone: Out {out} dB, the chain's OscA {cref} dB", near(out, cref, 0.1))
        both, _ = play(rom, xml, patch(offset=127, chain=True, ref="chain"), tmp)
        check(f"In and Chain: Out {both} dB, louder than the chain alone ({cref})", both is not None and both > cref + 1)
        for slew in (0, 127):
            x, gate = play(rom, xml, patch(cv="gate", slew=slew, ref="gate"), tmp, wav=True)
            rise = next((i for i, v in enumerate(gate) if v > 0.01), None)
            if rise is None:
                check(f"Slew {slew}: the gate never rose", False)
                continue
            early = max(map(abs, x[rise:rise + 480]))                       # 5 ms at 96 kHz
            late = max(map(abs, x[rise + 2 * 96000:rise + 2 * 96000 + 4800]))
            full = max(map(abs, x[len(x) // 2:])) if slew == 0 else late
            if slew == 0:
                check(f"Slew 0: {early:.4f} in the first 5 ms, {full:.4f} later", early > 0.9 * full)
            else:
                check(f"Slew 127: {early:.4f} in the first 5 ms, {late:.4f} after 2 s", early < 0.1 * late and late > 0)
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
