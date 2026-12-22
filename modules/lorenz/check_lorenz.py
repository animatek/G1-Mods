#!/usr/bin/env python3
"""Checks the Lorenz (frame8's variant 39) in G1-Emu with the G1-Mods ROM.

    modules/lorenz/check_lorenz.py

lorenz.pch: a Lorenz alone, X to output 1 and Z to output 2. Each case plays 2 s and measures the
last second.
- Rate 127: chaos at an audio rate: X changes wing hundreds of times a second, at uneven times (the
  longest stay on a wing more than twice the shortest), and stays well inside the word.
- Rate 119 and 111, an octave and two below: half and a quarter as many loops (Z's peaks), within 10 %.
- Rate 0: still moving (the step is a millionth of a word's last bit, kept in the states' low words).
- Rho 30 (rho 15, below chaos): X settles on a wing's centre, sqrt(beta (rho - 1)), within 3 %, and Z on
  its centre, rho - 1, which Z out takes away: 0.
- Rho 0: everything settles on 0.
- Rho 127 and Sigma 127, the most: still chaotic and inside the word.
- Level 64 against 100: 0.64 of the peak, within 5 %; Level 0 silence.
- Z out about its centre: its mean less than a quarter of its peak. Y (output 1 moved to it): both signs.
- Rst: an LFO (LFOA's sine, its rising crossings of 0 the edges) into Rst and to output 2, X at Rate 90 to output 1:
  after each edge X is the same, sample for sample (at the best of a few samples' shift), for 0.2 s; without
  the reset two such stretches differ.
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
BASE = "1 109 8 90 56 80 100 0 0 0 0 "
GAIN = 4 * 0.5                  # Out is four times the state at Level 128; the bench reads 6 dB down


def record(rom, xml, patch, tmp, seconds=2):
    pch, wav = (os.path.join(tmp, "l." + e) for e in ("pch", "wav"))
    open(pch, "w", newline="").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", str(seconds), "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch][n // 2:], a[1::ch][n // 2:]


def switches(x):
    return [i for i in range(1, len(x)) if (x[i - 1] < 0) != (x[i] < 0)]


def rises(v):
    return [i for i in range(1, len(v)) if v[i - 1] <= 0 < v[i]]


def same_after(x, edges, n):
    """The largest difference between X's n samples after each edge and after the first one, at the best shift
    of -8..8 samples (an LFO at control rate, recorded through the bench)."""
    first = edges[0]
    worst = 0.0
    for e in edges[1:]:
        if e + n + 8 >= len(x):
            break
        worst = max(worst, min(max(abs(x[first + i] - x[e + d + i]) for i in range(n)) for d in range(-8, 9)))
    return worst


def with_reset(base, rst=True):
    """lorenz.pch with an LFOA (module 3, its sine at its Out, connector 1; 0 is Slv) to output 2 and, when rst, into the Lorenz's Rst."""
    p = base.replace("1 109 0 1 \n2 4 0 5 \n", "1 109 0 1 \n2 4 0 5 \n3 24 0 9 \n")
    p = p.replace("[CableDump]\n1 \n0 2 0 0 1 0 1 \n0 2 1 0 1 2 1 \n",
                  "[CableDump]\n1 \n0 2 0 0 1 0 1 \n0 2 1 0 3 1 1 \n" + ("0 1 1 0 3 1 1 \n" if rst else ""))
    p = p.replace("[ParameterDump]\n1 \n1 109 8 90 56 80 100 0 0 0 0 \n2 4 3 127 0 0 \n",
                  "[ParameterDump]\n1 \n1 109 8 90 56 80 100 0 0 0 0 \n2 4 3 127 0 0 \n3 24 8 64 1 0 0 0 0 64 0 \n")
    p = p.replace("[NameDump]\n1 \n1 Lorenz\n2 2Output\n", "[NameDump]\n1 \n1 Lorenz\n2 2Output\n3 LFOA\n")
    assert p.count("3 24 ") == 2 and "3 LFOA" in p, "lorenz.pch is not what with_reset expects"
    return p


def loops(z):
    return sum(1 for i in range(1, len(z) - 1) if z[i - 1] < z[i] >= z[i + 1] and z[i] > 0)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if not os.environ.get("G1MODS_NOBUILD"):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True,
                       capture_output=True)
    base = open(os.path.join(HERE, "lorenz.pch"), newline="").read()
    assert BASE in base
    ok = True

    def check(what, good):
        nonlocal ok
        print(f"{what} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(rate=127, rho=56, sigma=80, level=100, y=False):
            p = base.replace(BASE, f"1 109 8 {rate} {rho} {sigma} {level} 0 0 0 0 ")
            if y:
                p = p.replace("0 2 1 0 1 2 1 ", "0 2 1 0 1 1 1 ")
            return record(rom, xml, p, tmp)

        x, z = play()
        sw = switches(x)
        gaps = [b - a for a, b in zip(sw, sw[1:])]
        peak = max(map(abs, x))
        check(f"Rate 127: {len(sw)} changes of wing, stays {min(gaps)} to {max(gaps)} samples, peak {peak:.3f}",
              len(sw) > 200 and max(gaps) > 2 * min(gaps) and 0.1 < peak < 0.45)
        zmean, zpeak = sum(z) / len(z), max(map(abs, z))
        check(f"Z out about its centre: mean {zmean:.4f}, peak {zpeak:.4f}", abs(zmean) < zpeak / 4)
        n0 = loops(z)
        for rate, k in ((119, 2), (111, 4)):
            n = loops(play(rate)[1])
            check(f"Rate {rate}: {n} loops against {n0} at 127, 1/{k} of them", abs(n * k / n0 - 1) < 0.1)
        x0, _ = play(0)
        check(f"Rate 0: X moves {max(x0) - min(x0):.5f} in a second", max(x0) - min(x0) > 1e-4)
        x, z = play(rho=30)
        centre = math.sqrt(8 / 3 * 14) / 128 * GAIN * 100 / 128
        check(f"Rho 30 (rho 15): X held at {x[-1]:.4f} (moves {max(x) - min(x):.6f}), the centre "
              f"{centre:.4f}; Z at {z[-1]:.5f}",
              max(x) - min(x) < 1e-4 and abs(abs(x[-1]) / centre - 1) < 0.03 and abs(z[-1]) < 0.002)
        x, _ = play(rho=0)
        check(f"Rho 0: X settles at {max(map(abs, x)):.5f}", max(map(abs, x)) < 0.001)
        x, _ = play(rho=127, sigma=127)
        check(f"Rho and Sigma 127: {len(switches(x))} changes of wing, peak {max(map(abs, x)):.3f}",
              len(switches(x)) > 200 and max(map(abs, x)) < 0.9)
        p64 = max(map(abs, play(level=64)[0]))
        check(f"Level 64: peak {p64:.4f}, {p64 / peak:.3f} of Level 100's", abs(p64 / peak / 0.64 - 1) < 0.05)
        x, z = play(level=0)
        check("Level 0: silence", max(map(abs, x + z)) == 0)
        _, y = play(y=True)
        check(f"Y: {min(y):.3f} .. {max(y):.3f}", min(y) < -0.1 and max(y) > 0.1)
        n = 19200      # 0.2 s at 96 kHz
        for rst in (True, False):
            x, lfo = record(rom, xml, with_reset(base, rst), tmp, seconds=8)
            edges = rises(lfo)
            worst = same_after(x, edges, n) if len(edges) >= 2 else None
            if rst:
                check(f"Rst: {len(edges)} edges in 4 s; X after each as after the first, within {worst}",
                      len(edges) >= 2 and worst is not None and worst < 1e-6)
            else:
                check(f"no Rst: X after the edges differs by up to {worst}", worst is not None and worst > 0.01)
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
