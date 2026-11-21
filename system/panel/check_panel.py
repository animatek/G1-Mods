#!/usr/bin/env python3
"""The panel functions in G1-Emu. Phase 1: on the patch screen, Assign + each navigator key writes
its text on the display's second line, and Shift + Assign is the random; without Assign, in Edit
mode, Shift + a navigator key and Shift + a slot, the OS does what Clavia's does. Phase 2: a variation stored, a pitch changed with the dial, the variation
recalled: the note is back at its pitch and the editor is told; the morph values come back too; an
empty variation and one of another patch (a module added since) are refused. Phase 3: six randoms
move the oscillator's pitch (the generator starts the same at every power-on, so it is always the
sixth), the undo after them brings back the fifth's; curves.bin is what make_curves.py makes of
NME's data now (when ../Nomad2026 is there). Builds `all+panel` on the 3.03b (Roms/clavia-original/clavia-3.03b-os.bin, the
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
OSC = os.path.join(EMU, "SimpleOSC.pch")       # one OscA into the output: middle C at 262 Hz
STORE_A = "h2.6,1.5,u2.6,0.2"                   # Assign + Left, then A
RECALL_A = "h2.6,1.7,u2.6,0.2"
PITCH_UP = "1.2,1.6,d12,1.3"                    # Edit, the OscA's first parameter, 12 detents, Play
# Shift + Assign; Assign + Down. While Shift is held the OS has its voices line up (and draws it
# again as the parameters change): "Random 1" comes once Shift is let go (SHIFT_ASSIGN).
RANDOM, UNDO = "h2.7,2.6,u2.7", "h2.6,1.6,u2.6"

# (what is pressed, what is held through it): the display's second line while it is pressed
CASES = [
    ("1.4", True, "Random 1        "),
    ("1.5", True, "Store var: A-D  "),
    ("1.6", True, "Nothin~ to undo "),        # no random yet ('~': the bench's g, p, y)
    ("1.7", True, "Recall var: A-D "),
]
# the same in our OS as in Clavia's: the whole report (display before, pressed, after)
SAME = [("1.7", False), ("1.2,1.6,h2.6,1.7", False), ("0.3", "2.7"), ("1.5", "2.7"), ("1.4", "2.7")]


def press(os_image, keys, shift):
    env = dict(os.environ, G1_OS=os_image, G1_PRESS=keys)
    if shift:
        env["G1_HOLD"] = "2.6" if shift is True else shift   # True: Assign
    out = subprocess.run([BIN, ROM, PATCH, "--note", "-1", "--seconds", "0.1"], env=env,
                         capture_output=True, text=True, timeout=300).stdout
    line = next(l for l in out.splitlines() if l.startswith("PRESS"))
    return line.split("  LEDs")[0]


def run(env, patch, *args):
    return subprocess.run([BIN, ROM, patch] + list(args), env=dict(os.environ, **env),
                          capture_output=True, text=True, timeout=300).stdout


def hz(os_image, keys):
    out = run({"G1_OS": os_image, "G1_PREPRESS": keys}, OSC, "--note", "60", "--seconds", "1")
    line = next(l for l in out.splitlines() if "output 1:" in l)
    return float(line.split("~")[1].split(" Hz")[0])


def to_editor(os_image, keys, tmp):
    """The display after keys, and the parameter messages ($40) the OS sent the editor."""
    log = os.path.join(tmp, "pc.bin")
    out = run({"G1_OS": os_image, "G1_PRESS": keys, "G1_PCPORT_LOG": log}, PATCH,
              "--note", "-1", "--seconds", "0.1")
    shown = next(l for l in out.splitlines() if l.startswith("PRESS")).split("  LEDs")[0].split(" -> ")[-1]
    sent = [m[5:9] for m in open(log, "rb").read().split(b"\xf0") if len(m) > 9 and m[4] == 0x40]
    return shown, sent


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
            print(f"{'ok ' if good else 'BAD'} {'Assign' if shift is True else 'Shift'} + {keys}: {got}")
        got = press(ours, "2.6", "2.7").split(" -> ")[2]
        good = got.endswith("|Random 1        ]")
        ok &= good
        print(f"{'ok ' if good else 'BAD'} Shift + Assign, Shift let go: {got}")
        for keys, shift in SAME:
            a, b = press(ours, keys, shift), press(CLAVIA, keys, shift)
            ok &= a == b
            print(f"{'ok ' if a == b else 'BAD'} as Clavia's: {a}" + ("" if a == b else f"\n    Clavia's: {b}"))
        # phase 2: variations
        base, up, back = hz(ours, "0.2"), hz(ours, STORE_A + "," + PITCH_UP), \
            hz(ours, STORE_A + "," + PITCH_UP + "," + RECALL_A)
        good = abs(base - 262) < 2 and up > 2 * base and abs(back - base) < 2
        ok &= good
        print(f"{'ok ' if good else 'BAD'} pitch: {base:.1f} Hz, {up:.1f} Hz edited, {back:.1f} Hz recalled")
        shown, sent = to_editor(ours, STORE_A + ",1.2,d5,1.3," + RECALL_A, tmp)   # morph group 1 up 5
        good = "Var A recalled" in shown and sent[-2:] == [bytes([2, 1, 0, 10]), bytes([2, 1, 0, 0])]
        ok &= good
        print(f"{'ok ' if good else 'BAD'} morph: {shown}, to the editor {[m.hex(' ') for m in sent]}")
        shown, _ = to_editor(ours, "h2.6,1.7,u2.6,0.3", tmp)
        good = "Var B is em" in shown
        ok &= good
        print(f"{'ok ' if good else 'BAD'} empty: {shown}")
        out = run({"G1_OS": ours, "G1_PREPRESS": STORE_A, "G1_PRESS": RECALL_A}, PATCH, "--note", "-1",
                  "--seconds", "0.5", "--add-module-at", "0.1:51:20:5:0")
        shown = next(l for l in out.splitlines() if l.startswith("PRESS")).split("  LEDs")[0].split(" -> ")[-1]
        good = "Var A: other" in shown
        ok &= good
        print(f"{'ok ' if good else 'BAD'} another patch: {shown}")
        # phase 3: random and undo
        five, six = (hz(ours, ",".join(["0.2"] + [RANDOM] * n)) for n in (5, 6))
        undone = hz(ours, ",".join(["0.2"] + [RANDOM] * 6 + [UNDO]))
        good = abs(six - five) > 3 and abs(undone - five) < 2
        ok &= good
        print(f"{'ok ' if good else 'BAD'} random: {five:.1f} Hz after five, {six:.1f} Hz after six, "
              f"{undone:.1f} Hz undone")
    nme = os.path.join(ROOT, "..", "Nomad2026", "data")
    if os.path.isdir(nme):
        sys.path.insert(0, HERE)
        import make_curves
        good = make_curves.table(make_curves.types(nme)) == open(make_curves.OUT, "rb").read()
        ok &= good
        print(f"{'ok ' if good else 'BAD'} curves.bin " + ("as NME's data make it" if good else
                                                            "is stale: system/panel/make_curves.py"))
    print("PANEL OK" if ok else "PANEL FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
