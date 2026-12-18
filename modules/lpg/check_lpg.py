#!/usr/bin/env python3
"""Checks the LPG (frame8's variant 4) in G1-Emu with the G1-Mods ROM.

    modules/lpg/check_lpg.py

lpg.pch: an OscA's sine into In, a Keyboard's gate into Ping, Out on outputs 1 and 2.
Without a note (the last half second of 1 s measured):
- Level 0: silence. Level 32, 64 and 127: louder each, and 32 far below 64 (the filter is still
  shut there: the cutoff follows the vactrol's fourth power).
- VCA 0 at Level 0: the shut filter alone lets a little through, more than filter and VCA.
With Level 0 and a note at 0.1 s (a ping):
- silence before it, a plucked note after it (Decay 110), still there 0.1 s later and lower;
- Decay 20: gone 50 ms later.
The same with nothing at In (the filter struck by the ping alone):
- Ring 127 still rings 20-40 ms later, Ring 0 does not;
- the Ping knob is its pitch: more zero crossings at 100 than at 32.
A stock Constant at In instead (the output still but for what Level does to it), Level turned from
40 to 70 and back a step each 20 ms: Level glides, so no sample jumps more than 0.00015 from the
one before (0.00034 before Level glided, 2026-12-14; 0.00005 since).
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
BASE = "2 109 8 80 0 127 48 64 0 0 0 "
IN = "0 2 0 0 1 0 1 \n"                         # the cable into In


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "s." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch]


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "lpg.pch")).read()
    assert BASE in base and IN in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    peak = lambda y: max(abs(v) for v in y)
    crossings = lambda y: sum(1 for i in range(1, len(y)) if y[i - 1] < 0 <= y[i])
    part = lambda y, a, b: peak(y[int(a * 96000):int(b * 96000)])

    with tempfile.TemporaryDirectory() as tmp:
        def play(decay=80, level=0, vca=127, ring=48, ping=64, cabled=True, *extra):
            patch = base.replace(BASE, f"2 109 8 {decay} {level} {vca} {ring} {ping} 0 0 0 ")
            return record(rom, xml, patch if cabled else patch.replace(IN, ""), tmp, *extra)

        still = lambda **k: play(k.get("decay", 80), k.get("level", 0), k.get("vca", 127), 48, 64, True,
                                 "--note", "-1", "--seconds", "1")[48000:]
        p0, p32, p64, p127 = (peak(still(level=v)) for v in (0, 32, 64, 127))
        report("Level", p0 < 1e-4 and 20 * p32 < p64 < p127 and abs(p127 / 0.1216 - 1) < 0.05,
               f"peaks {p0:.5f}, {p32:.5f}, {p64:.4f}, {p127:.4f} at 0, 32, 64, 127")
        f0 = peak(still(vca=0))
        report("VCA 0", 3 * p0 < f0 < 1e-3 and f0 < p32, f"peak {f0:.5f} at Level 0 (filter and VCA: {p0:.5f})")

        struck = lambda **k: play(80, 0, 127, 48, 64, True, "--note", "60", "--note-at", "0.1", "--seconds", "0.5") if not k else \
            play(k.get("decay", 80), 0, 127, k.get("ring", 48), k.get("ping", 64), k.get("cabled", True),
                 "--note", "60", "--note-at", "0.1", "--seconds", "0.5")
        y = struck(decay=110)
        steps = [part(y, 0.10, 0.12), part(y, 0.15, 0.17), part(y, 0.30, 0.32)]
        report("Ping", part(y, 0, 0.09) < 1e-4 and steps[0] > 0.01 and steps[0] > steps[1] > 3 * steps[2] > 0,
               f"before {part(y, 0, 0.09):.5f}; then {steps[0]:.4f}, 50 ms later {steps[1]:.4f}, 200 ms later {steps[2]:.4f}")
        short = struck(decay=20)
        report("Decay", part(short, 0.15, 0.17) < 0.05 * steps[1], f"Decay 20: {part(short, 0.15, 0.17):.5f} 50 ms later (Decay 110: {steps[1]:.4f})")

        rings, dull = struck(ring=127, ping=100, cabled=False), struck(ring=0, ping=100, cabled=False)
        report("Ring", part(rings, 0.12, 0.14) > 100 * part(dull, 0.12, 0.14) and part(rings, 0.10, 0.11) > 0.02,
               f"nothing at In: the strike {part(rings, 0.10, 0.11):.4f}; 20-40 ms later {part(rings, 0.12, 0.14):.4f} at Ring 127, {part(dull, 0.12, 0.14):.5f} at Ring 0")
        low = struck(ring=127, ping=32, cabled=False)
        c_low, c_high = crossings(low[9600:19200]), crossings(rings[9600:19200])
        report("the Ping knob", c_high >= 3 * c_low > 0, f"{c_low} zero crossings in 0.1 s at 32, {c_high} at 100")

        # Level glides: a Constant (127, bipolar) at In, Level turned a step each 20 ms from 40 to 70 and back
        dc = base.replace("1 7 0 7 \n", "1 43 0 7 \n").replace("1 7 10 65 64 64 64 0 0 0 0 0 0 \n", "1 43 2 127 0 \n")
        dc = dc.replace("[CustomDump]\n1 \n1 1 0 \n", "[CustomDump]\n1 \n").replace(BASE, "2 109 8 80 40 127 48 64 0 0 0 ")
        turn, t = [], 0.3
        for v in list(range(41, 71)) + list(range(69, 39, -1)):
            turn += ["--param-at", f"{t:.3f}:1:2:1:{v}"]
            t += 0.02
        y = record(rom, xml, dc, tmp, "--note", "-1", "--seconds", f"{t + 0.2:.2f}", *turn)
        jump = max(abs(y[i] - y[i - 1]) for i in range(int(0.3 * 96000), len(y)))
        report("Level glides", 0 < jump < 0.00015 and peak(y[int(0.3 * 96000):]) > 2 * peak(y[int(0.15 * 96000):int(0.3 * 96000)]),
               f"Level turned 40-70-40 on a still In: the largest jump in a sample {jump:.6f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
