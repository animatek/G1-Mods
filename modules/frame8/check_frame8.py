#!/usr/bin/env python3
"""Checks the escape frame Frame8 (type 109) and its variants in G1-Emu with the G1-Mods ROM.

    modules/frame8/check_frame8.py

both.pch: the frame twice in one patch, long enough to go in two packets: module 2 with subtype
1 (Fold, an OscA through it to output 1) and module 5 with subtype 2 (TZFM, on a MasterOsc, to
output 2). Each case plays 1 s (the last half second measured):
- Both play, each as it does alone in its own patch (fold.pch, tzfm.pch): the same peaks.
- Subtype 0, a subtype between two the build has (9: frame8's 5-15 are given to no module) and one
  past the last (60): module 5 is the frame itself, silent, and the other module plays on.
- The patch fetched back: its module dump is the one sent (the frame's type, not a variant's).
- Loaded as the frame (subtype 0), then the subtype sent live (the editor's sub-command $42,
  g1patchtest's --custom-at): the variant plays.
- Stored in a bank from the panel (Store, Store) and loaded from it (Load, Load): both play.
- relink.pch: a TZFM as the voice, sent to the common area, and a Fold there (two packets). Where
  the second packet begins moves with the patch's name, so it is sent under names of 1 to 16
  letters: under some of them a subtype comes in the second packet, when the slot is compiled
  already and has to be linked again (it hung there until 2026-12-09). It plays the same under all.
Exit code 0 when all hold. --custom-at is not in G1-Emu's g1patchtest yet: without it that case
is left out and said so.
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
SUB = "5 1 2 \n"         # module 5's custom value in both.pch


def record(rom, xml, patch, tmp, *extra, env=None, name="f"):
    pch, wav = os.path.join(tmp, name + ".pch"), os.path.join(tmp, "f.wav")
    if os.path.exists(wav):
        os.remove(wav)
    open(pch, "w").write(patch)
    r = subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", "1", "--wav", wav, *extra], check=True,
                       capture_output=True, text=True, env=dict(os.environ, G1_MODULES_XML=xml, **(env or {})))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    peak = lambda c: max(abs(v) for v in a[c::ch][n // 2:])
    return peak(0), peak(1), r.stdout + r.stderr


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    both = open(os.path.join(HERE, "both.pch")).read()
    assert SUB in both
    alone = lambda m: open(os.path.join(ROOT, "modules", m, m + ".pch")).read()
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        fold, _, _ = record(rom, xml, alone("fold"), tmp)
        tzfm, _, _ = record(rom, xml, alone("tzfm"), tmp)
        l, r, text = record(rom, xml, both, tmp)
        near = lambda a, b: abs(a / b - 1) < 0.01
        report("both variants", near(l, fold) and near(r, tzfm) and "uploaded in 2 packets" in text,
               f"peaks {l:.4f} and {r:.4f} (alone: {fold:.4f}, {tzfm:.4f}), {re.search(r'uploaded in . packets', text).group(0)}")
        for sub in (0, 9, 60):    # 9 and 60: subtypes no build has, between two it has and past the last
            l, r, _ = record(rom, xml, both.replace(SUB, f"5 1 {sub} \n"), tmp)
            report(f"subtype {sub}", near(l, fold) and r < tzfm / 100, f"peaks {l:.4f} and {r:.6f}")
        _, _, text = record(rom, xml, both, tmp, env={"G1_FETCHCHECK": "1"})
        m = re.search(r"sent type +74 +\d+ bytes (== a reply's start|NO MATCH)", text)
        report("fetched back", bool(m) and m.group(1).startswith("=="), m.group(0) if m else "no module dump")
        usage = subprocess.run([BIN], capture_output=True, text=True)
        if "--custom-at" in usage.stdout + usage.stderr:
            l, r, _ = record(rom, xml, both.replace(SUB, "5 1 0 \n"), tmp, "--custom-at", "0.05:1:5:2")
            report("subtype sent live", near(l, fold) and near(r, tzfm), f"peaks {l:.4f} and {r:.4f}")
        else:
            print("subtype sent live: left out (this g1patchtest has no --custom-at)")
        relink = open(os.path.join(HERE, "relink.pch")).read()
        peaks = [record(rom, xml, relink, tmp, name="n" * n)[0] for n in range(1, 17)]
        middle = sorted(peaks)[8]
        report("a subtype in the second packet", middle > 0.01 and all(near(p, middle) for p in peaks),
               f"under names of 1 to 16 letters the peak is {min(peaks):.4f} to {max(peaks):.4f}")
        l, r, text = record(rom, xml, both, tmp, env={"G1_PREPRESS": "0.6,0.6,d1,1.3,1.3"})
        shown = re.search(r"PREPRESS .*", text)
        report("from a bank", near(l, fold) and near(r, tzfm), f"peaks {l:.4f} and {r:.4f} ({shown.group(0) if shown else 'no panel report'})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
