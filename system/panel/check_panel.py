#!/usr/bin/env python3
"""The panel functions, phase 1, in G1-Emu: on the patch screen, Shift + each navigator key writes
its text on the display's second line; without Shift, in Edit mode and Shift + a slot, the OS does
what Clavia's does. Builds `all+panel` on the 3.03b (Roms/clavia-original/clavia-3.03b-os.bin, the
user's own: skipped if it is not there).

    system/panel/check_panel.py
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.path.join(EMU, "build", "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
ROM = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
CLAVIA = os.path.join(ROOT, "Roms", "clavia-original", "clavia-3.03b-os.bin")
PATCH = os.path.join(ROOT, "modules", "random", "random.pch")

# (what is pressed, Shift held through it): the display's second line while it is pressed
CASES = [
    ("1.4", True, "Random          "),
    ("1.5", True, "Store var: A-D  "),
    ("1.6", True, "Undo            "),
    ("1.7", True, "Recall var: A-D "),
]
# the same in our OS as in Clavia's: the whole report (display before, pressed, after)
SAME = [("1.7", False), ("1.2,1.6,h2.7,1.7", False), ("0.3", True)]


def press(os_image, keys, shift):
    env = dict(os.environ, G1_OS=os_image, G1_PRESS=keys)
    if shift:
        env["G1_HOLD"] = "2.7"
    out = subprocess.run([BIN, ROM, PATCH, "--note", "-1", "--seconds", "0.1"], env=env,
                         capture_output=True, text=True, timeout=300).stdout
    line = next(l for l in out.splitlines() if l.startswith("PRESS"))
    return line.split("  LEDs")[0]


def main():
    if not os.path.exists(CLAVIA):
        print("skipped: no Clavia 3.03b image in Roms/clavia-original")
        return
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        ours = os.path.join(tmp, "os.bin")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all+panel",
                        CLAVIA, ours], check=True, capture_output=True)
        for keys, shift, want in CASES:
            got = press(ours, keys, shift).split(" -> ")[1]
            good = got.endswith("|" + want + "]")
            ok &= good
            print(f"{'ok ' if good else 'BAD'} Shift + {keys}: {got}")
        for keys, shift in SAME:
            a, b = press(ours, keys, shift), press(CLAVIA, keys, shift)
            ok &= a == b
            print(f"{'ok ' if a == b else 'BAD'} as Clavia's: {a}" + ("" if a == b else f"\n    Clavia's: {b}"))
    print("PANEL OK" if ok else "PANEL FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
