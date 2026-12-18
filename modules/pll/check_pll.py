#!/usr/bin/env python3
"""Checks the PLL (frame8's variant 41) in G1-Emu with the G1-Mods ROM.

    modules/pll/check_pll.py

pll.pch: an OscA (a saw at the note) into the PLL's In, its Mst into an OscSlvE (a sine), the slave on
output 1 and the OscA on output 2; the note is C4. The PLL starts at E4. Each case plays 2 s:
- Rate 64: the slave is at the OscA's pitch within 1 cent over the last second, steady (the pitch of
  each of its periods within 1 cent of it), and gets within 0.1 semitone in less than 100 ms.
- Rate 16: it gets there too, but more than three times later than at Rate 64.
- Rate 0: it holds E4 (within 3 cents) and never moves to the OscA.
- Rate 0 with a Constant into CV: the CV adds to Rate, and it locks.
- The slave a fifth up (its coarse 71): a tempered fifth over the OscA, within 1 cent.
- The OscA an octave up at 0.8 s (live): the slave follows, at its new pitch within 1 cent over the
  last half second.
- Nothing in In: the slave stays at E4 (within 3 cents), as one with nothing in its master input.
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
PLL = "2 109 8 64 0 0 0 0 0 0 0 "                 # the PLL's line in pll.pch's ParameterDump
SLAVE = "3 13 4 64 64 0 0 "                       # the OscSlvE's
IN = "0 2 0 0 1 0 1 \n"                           # the OscA into In
E4 = 440 * 2 ** (-5 / 12)
FS = 96000


def record(rom, xml, patch, tmp, extra=()):
    """Both outputs, 2 s."""
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", "2", "--wav", wav, *extra], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch], a[1::ch]


def crossings(y):
    return [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]


def frequency(y, start):
    """The frequency from the first and last rising zero crossings after `start` seconds."""
    t = [c for c in crossings(y) if c > start * FS]
    return FS * (len(t) - 1) / (t[-1] - t[0])


def periods(y, start=0.0):
    """(time, frequency) of each period from rising crossing to rising crossing."""
    t = [c for c in crossings(y) if c > start * FS]
    return [((a + b) / 2 / FS, FS / (b - a)) for a, b in zip(t, t[1:])]


def cents(f, ref):
    return 1200 * math.log2(f / ref)


def arrival(y, target, within=100):
    """When the slave's pitch stays within `within` cents of `target` from then on."""
    return max((s for s, f in periods(y) if abs(cents(f, target)) > within), default=0.0)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "pll.pch")).read()
    assert PLL in base and SLAVE in base and IN in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(rate=64, slave=64, cv=None, plugged=True, extra=()):
            p = base.replace(PLL, f"2 109 8 {rate} 0 0 0 0 0 0 0 ").replace(SLAVE, f"3 13 4 {slave} 64 0 0 ")
            if not plugged:
                p = p.replace(IN, "")
            if cv is not None:      # a Constant (bipolar, its value) into CV
                p = (p.replace("4 4 0 15 \n", "4 4 0 15 \n5 43 6 0 \n")
                      .replace(IN, IN + "0 2 1 0 5 0 1 \n")
                      .replace("4 4 3 127 0 0 \n", f"4 4 3 127 0 0 \n5 43 2 {cv} 0 \n")
                      .replace("4 2Output\n", "4 2Output\n5 Const\n"))
            return record(rom, xml, p, tmp, extra)

        slave, osc = play()
        fo, fs = frequency(osc, 1.0), frequency(slave, 1.0)
        spread = max(abs(cents(f, fo)) for _, f in periods(slave, 1.0))
        t64 = arrival(slave, fo, 10)
        report("Rate 64", abs(cents(fs, fo)) < 1 and spread < 1 and t64 < 0.1,
               f"the slave {fs:.2f} Hz, the OscA {fo:.2f} Hz ({cents(fs, fo):+.2f} cents; each period within {spread:.2f}); "
               f"within 0.1 semitone after {1000 * t64:.0f} ms")
        slave, _ = play(rate=16)
        t16 = arrival(slave, fo, 10)
        report("Rate 16", abs(cents(frequency(slave, 1.5), fo)) < 1 and t16 > 3 * t64,
               f"within 0.1 semitone after {1000 * t16:.0f} ms, {cents(frequency(slave, 1.5), fo):+.2f} cents at the end")
        slave, _ = play(rate=0)
        f0 = frequency(slave, 0.0)
        report("Rate 0", abs(cents(f0, E4)) < 3, f"{f0:.2f} Hz the whole run, {cents(f0, E4):+.1f} cents from E4")
        slave, _ = play(rate=0, cv=127)
        fc = frequency(slave, 1.0)
        report("Rate 0, CV", abs(cents(fc, fo)) < 1, f"{fc:.2f} Hz, {cents(fc, fo):+.2f} cents from the OscA")
        slave, _ = play(slave=71)
        f5 = frequency(slave, 1.0)
        report("a fifth up", abs(cents(f5, fo * 2 ** (7 / 12))) < 1, f"{f5:.2f} Hz, {cents(f5, fo * 2 ** (7 / 12)):+.2f} cents from a fifth over the OscA")
        slave, osc = play(extra=("--param-at", "0.8:1:1:0:76"))
        fo2, fs2 = frequency(osc, 1.5), frequency(slave, 1.5)
        report("the OscA up an octave", abs(cents(fs2, fo2)) < 1 and abs(cents(fo2, 2 * fo)) < 3,
               f"the slave {fs2:.2f} Hz, the OscA {fo2:.2f} Hz ({cents(fs2, fo2):+.2f} cents)")
        slave, _ = play(plugged=False)
        fe = frequency(slave, 0.0)
        report("nothing in In", abs(cents(fe, E4)) < 3, f"{fe:.2f} Hz, {cents(fe, E4):+.1f} cents from E4")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
