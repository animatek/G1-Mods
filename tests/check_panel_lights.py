#!/usr/bin/env python3
"""Checks that every module's NME panel has the lights its OS type sends.

    tests/check_panel_lights.py

The synth streams the LEDs of a patch's modules as one list and the meters as another, in wire order;
NME gives each module its places from the module's panel (nme-theme.xml): one place for each `led` light,
a meter pair for a `meter`, a `led-array` or a button with `led-step`. A module whose OS type sends a light
its panel does not have shifts every module after it: StrikeFold sent its Strike LED with no light on its
panel, and an AD-Env after it blinked with StrikeFold's strikes (2026-12-15). This reads what each of our
modules' build.py declares to the OS (`led=`, `steps=`, `bits=`) and what its panel draws, and wants them to
agree. Modules with no build.py (Animatek's own types) are not ours to build and are left out. No emulator.
"""
import glob
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def declared(build):
    """(LEDs, meter) the type asks the OS for: led= is one LED, steps= or bits= a meter."""
    src = open(build).read()
    led = len(re.findall(r"[,(]\s*led\s*=\s*(?!None\b)[^,\)\s]", src))      # keyword arguments only
    meter = bool(re.search(r"[,(]\s*(steps|bits)\s*=\s*(?!None\b)[^,\)\s]", src))
    return min(led, 1), meter


def drawn(theme):
    """(LEDs, meter) the panel gives places to."""
    src = open(theme).read()
    led = len(re.findall(r'<light\b[^>]*type="led"', src))
    meter = bool(re.search(r'<light\b[^>]*type="(meter|led-array)"', src) or re.search(r'<button\b[^>]*led-step=', src))
    return min(led, 1), meter


def main():
    bad = 0
    seen = 0
    for build in sorted(glob.glob(os.path.join(ROOT, "modules", "*", "build.py"))):
        folder = os.path.dirname(build)
        theme = os.path.join(folder, "nme-theme.xml")
        if not os.path.exists(theme):
            continue
        seen += 1
        name = os.path.basename(folder)
        want, have = declared(build), drawn(theme)
        if want != have:
            bad += 1
            print(f"BAD {name}: the OS type sends LED {want[0]}, meter {want[1]}; the panel has LED {have[0]}, meter {have[1]}")
    print(f"{seen} panels, {bad} that do not match their type's lights")
    print("PANEL LIGHTS OK" if not bad else "PANEL LIGHTS FAILED")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
