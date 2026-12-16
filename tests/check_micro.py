#!/usr/bin/env python3
"""Checks the modules built into the Micro Modular's OS, in G1-Emu's Micro model.

    tests/check_micro.py

Builds the Micro's OS image with every module that is on the Micro (patch_rom.py --micro all), boots it in
g1boot's Micro model and reads the RAM after boot, then plays every module's example patch in g1patchtest:

- every type the build says it made has an entry in the Micro's type table that is not the empty one, and
  none of the others changed;
- the OS says 3.09 (the move.b #9 at the translated address is in the loaded OS);
- every example patch of a module that is on the Micro is taken by the OS and sounds as on the rack: the same
  patch in the rack build (the same modules, patch_rom.py all); the Micro's Out 1 carries the rack's Out 1 and 3,
  its Out 2 the rack's 2 and 4 (as_on_rack), and at least one of them sounds (G1-Emu gives the Micro no Out 3/4,
  G1-Emu's #83);
- the image fits what an update erases, and a module with "micro": false is not in it.

The bench must have G1-Emu's Micro model (G1_MODEL=micro, G1_OS in g1boot; upstream main since 2026-10-29):
one that lacks it boots the rack's OS whatever it is told, so the plain Micro OS is booted first and has to say
3.03 at the Micro's version address, or the check stops (FAILED). G1_EMU_BUILD=<build dir> picks the bench
(default G1-Emu/build next to G1-Mods).

It needs the Micro's 3.03b OS image (G1-Emu/Roms/Micro/micro-os.bin, from Clavia's updater with
G1-Emu/Roms/Micro/extract-os.py) and says so, and stops without failing, when it is not there.
"""
import concurrent.futures
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EMU = os.path.join(ROOT, "..", "G1-Emu")
MICRO_OS = os.path.join(EMU, "Roms", "Micro", "micro-os.bin")
RACK_ROM = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
BUILD = os.environ.get("G1_EMU_BUILD", os.path.join(EMU, "build"))
BOOT = os.path.join(BUILD, "tools", "g1boot")
PATCHTEST = os.path.join(BUILD, "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
TABLE = 0x17C09C - 0x100000     # the Micro's type table in RAM (the rack's is at $1C3B00)
VERSION = 0x10486E - 0x100000


def entries(ram):
    return [ram[TABLE + t * 0x30:TABLE + (t + 1) * 0x30] for t in range(128)]


def boot(os_image, dump):
    subprocess.run([BOOT, RACK_ROM, "400"], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODEL="micro", G1_OS=os_image, G1_RAMDUMP=dump))
    return open(dump, "rb").read()


SILENCE = -100.0       # dBFS: below this an output is silent


def play(rom, pch, env, xml):
    """Each of the four outputs' (peak dBFS, Hz), None for silence, of a patch played 4 s with a note, and
    whether the OS took it."""
    out = subprocess.run([PATCHTEST, rom, pch, "--note", "60", "--seconds", "4"], capture_output=True, text=True,
                         env=dict(os.environ, G1_MODULES_XML=xml, **env)).stdout
    took = ("uploaded in" in out and "pid=-1" not in out
            and not any(w in out.lower() for w in ("reject", "unfinished", "error", "not confirmed")))
    if env.get("G1_MODEL") == "micro":     # the OS that answered is ours on a Micro: 3.09, and the IAm's last byte 02
        took &= bool(re.search(r"IAm -> f0 33 00 06 \w\w 03 09 (\w\w ){3}02 f7", out))   # (the rack's says 01)
    outs = []
    for n in (1, 2, 3, 4):
        m = re.search(rf"output {n}: (silence|peak\s+(-?[\d.]+) dBFS.*?~([\d.]+) Hz)", out)
        outs.append((float(m.group(2)), float(m.group(3))) if m and m.group(2) and float(m.group(2)) >= SILENCE else None)
    return took, outs


def as_on_rack(micro, rack):
    """The Micro's Out 1 (2) against the rack's Out 1 and 3 (2 and 4): the Micro's OS sends a patch's Out 3/4 to its
    one stereo pair too (counter8.pch: the rack's Out 3, 48 Hz, and 4, 2 Hz, are the Micro's 1 and 2). Silent where
    both are; else a peak from 1 dB under the louder one to 1 dB over both summed, and when only one sounds, its
    frequency within 10 % (seq5-ctrlseq.pch: the rack's Out 2, 48 Hz, and 4, 9 Hz, are the Micro's Out 2 at their
    summed peak, 6 dB over each)."""
    if rack[0] is None and rack[1] is None:
        return micro is None
    if micro is None:
        return False
    top = max((r for r in rack if r), key=lambda r: r[0])
    summed = 20 * math.log10(sum(10 ** (r[0] / 20) for r in rack if r))
    alone = sum(1 for r in rack if r) == 1
    return top[0] - 1 <= micro[0] <= summed + 1 and (not alone or abs(micro[1] - top[1]) <= 0.1 * max(top[1], 1))


def main():
    if not os.path.exists(MICRO_OS):
        print(f"no Micro OS image at {MICRO_OS}: skipped (extract it from Clavia's Micro updater)")
        return
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        image = os.path.join(tmp, "os-micro.bin")
        log = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "--micro", "all",
                              MICRO_OS, image], check=True, capture_output=True, text=True).stdout
        made = json.loads(log.split("new types ")[1].split("]")[0] + "]")
        size = os.path.getsize(image)
        print(f"image {size} bytes, types {sorted(made)}")
        ok &= size <= 0x60000 - 0x20
        mods = [json.load(open(f)) for f in glob.glob(os.path.join(ROOT, "modules", "*", "module.json"))]
        left_out = [m["type"] for m in mods if not m.get("micro", True) and "type" in m]   # frame variants have no type of their own
        out_ok = not set(left_out) & set(made)
        ok &= out_ok
        print(f"left out {left_out}: {'not in the build: ok' if out_ok else 'IN THE BUILD: WRONG'}")

        plain = boot(MICRO_OS, os.path.join(tmp, "plain.ram"))
        if plain[VERSION:VERSION + 6].hex() != "157c00030008":
            print(f"the bench {BOOT} did not boot the Micro's OS (no 3.03 at its version address): it has no Micro "
                  "model; give one that has (G1_EMU_BUILD=<G1-Emu build dir>)\nFAILED")
            sys.exit(1)
        built = boot(image, os.path.join(tmp, "built.ram"))
        a, b = entries(plain), entries(built)
        changed = [t for t in range(128) if a[t] != b[t]]
        good = sorted(changed) == sorted(made)
        ok &= good
        print(f"type table: changed {changed}: {'ok' if good else 'WRONG, expected ' + str(sorted(made))}")
        mark = built[VERSION:VERSION + 6].hex() == "157c00090008"
        ok &= mark
        print(f"version in the loaded OS: {'3.09 ok' if mark else 'WRONG'}")

        # the bench writes a patch as NME does, from module descriptions: without ours it would leave our modules'
        # parameters out (mux8.pch was silent on the rack too)
        xml = os.path.join(tmp, "nme-data", "modules.xml")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True, capture_output=True)
        rack = os.path.join(tmp, "rack.bin")       # the same modules for the rack: what each patch should sound like
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", RACK_ROM, rack],
                       check=True, capture_output=True)
        on_micro = {os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(ROOT, "modules", "*", "module.json"))
                    if json.load(open(f)).get("micro", True)}
        pchs = [p for p in sorted(glob.glob(os.path.join(ROOT, "modules", "*", "*.pch")))
                if os.path.basename(os.path.dirname(p)) in on_micro]     # only the patches of modules that are on the Micro
        # the note through the MIDI port on channel 1 (G1_MIDINOTE), on both: the Micro's OS, Clavia's own too, plays no
        # note sent as NME's keyboard message on the PC Port (an OscA on the Keyboard stays at E4, the patch's note)
        runs = ([(p, RACK_ROM, {"G1_MODEL": "micro", "G1_OS": image, "G1_MIDINOTE": "1"}) for p in pchs]
                + [(p, rack, {"G1_MIDINOTE": "1"}) for p in pchs])
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            res = list(pool.map(lambda r: play(r[1], r[0], r[2], xml), runs))
        db = lambda v: "silence" if v is None else f"{v[0]:.1f} dB {v[1]:g} Hz"
        for i, pch in enumerate(pchs):
            (took, mo), (rtook, ro) = res[i], res[len(pchs) + i]
            loud = mo[0] is not None or mo[1] is not None
            same = as_on_rack(mo[0], (ro[0], ro[2])) and as_on_rack(mo[1], (ro[1], ro[3]))
            good = took and rtook and loud and same
            ok &= good
            why = ("" if good else " NOT TAKEN" if not (took and rtook) else " SILENT (says nothing)" if not loud
                   else " NOT AS ON THE RACK")
            print(f"{os.path.basename(pch)}: {'ok' if good else 'WRONG:'}{why}\n    Micro 1/2: {db(mo[0])} | {db(mo[1])}"
                  f"\n    rack 1-4:  {' | '.join(db(v) for v in ro)}")
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
