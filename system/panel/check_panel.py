#!/usr/bin/env python3
"""The panel functions in G1-Emu. Phase 1: on the patch screen, Assign + each navigator key writes
its text on the display's second line, and Shift + Assign is the random; without Assign, in Edit
mode, Shift + a navigator key and Shift + a slot, the OS does what Clavia's does. Phase 2: a variation stored, a pitch changed with the dial, the variation
recalled: the note is back at its pitch and the editor is told; the morph values come back too; an
empty variation and one of another patch (a module added since) are refused. Phase 3: the randoms
as a row (Assign + Up and Down): the first that moves the oscillator's pitch, then one up and back
down to it gives the same pitch, and down to 0 the patch's own; another patch starts again at 0; Shift + Assign jumps to one; curves.bin is what make_curves.py makes of
NME's modules.xml (when ../Nomad2026 is there) and our modules' folders now. The frames' variants under the random:
tests/check_panel_frames.py. Builds `all+panel` on the 3.03b (Roms/clavia-original/clavia-3.03b-os.bin, the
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
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
ROM = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
CLAVIA = os.path.join(ROOT, "Roms", "clavia-original", "clavia-3.03b-os.bin")
PATCH = os.path.join(ROOT, "modules", "random", "random.pch")
OSC = os.path.join(EMU, "SimpleOSC.pch")       # one OscA into the output: middle C at 262 Hz
STORE_A = "h2.6,1.5,u2.6,0.2"                   # Assign + Left, then A
RECALL_A = "h2.6,1.7,u2.6,0.2"
PITCH_UP = "1.2,1.6,d12,1.3"                    # Edit, the OscA's first parameter, 12 detents, Play
# Assign + Up, the next random; Assign + Down, the one before (0: the patch as it was).
UP, DOWN = "h2.6,1.4,u2.6", "h2.6,1.6,u2.6"

# (what is pressed, what is held through it): the display's second line while it is pressed
CASES = [
    ("1.4", True, "Random 1        "),
    ("1.5", True, "Store var: A-D  "),
    ("1.6", True, "Random 0        "),        # no random yet: still the patch itself
    ("1.7", True, "Recall var: A-D "),
]
# the same in our OS as in Clavia's: the whole report (display before, pressed, after)
SAME = [("1.7", False), ("1.2,1.6,h2.6,1.7", False), ("0.3", "2.7"), ("1.5", "2.7"), ("1.4", "2.7")]


def press(os_image, keys, shift, boot_ms=None):
    env = dict(os.environ, G1_OS=os_image, G1_PRESS=keys)
    if boot_ms:
        env["G1_BOOTMS"] = str(boot_ms)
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
        n = got.split("|Random ")[-1].split()[0] if "|Random " in got else "0"
        good = n.isdigit() and 1 <= int(n) <= 999                            # a jump: 1-999
        ok &= good
        print(f"{'ok ' if good else 'BAD'} Shift + Assign, Shift let go: {got}")
        for keys, shift in SAME:
            a, b = press(ours, keys, shift), press(CLAVIA, keys, shift)
            when = ""
            if a != b:
                # The middle display is read 450 ms after the press, and what the OS shows then depends on
                # where its own loop is: Clavia's OS gives either, by a few ms of boot. A bigger package boots
                # a little later, so ours is the same when Clavia's shows it at one of these boot times.
                when = next((f" (Clavia's booted {ms - 6000} ms later)" for ms in (6050, 6100, 6200)
                             if press(CLAVIA, keys, shift, ms) == a), "")
            ok &= a == b or bool(when)
            print(f"{'ok ' if a == b or when else 'BAD'} as Clavia's{when}: {a}" + ("" if a == b or when else f"\n    Clavia's: {b}"))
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
        # phase 3: the randoms as a row. Where they lead is compared as variation A stored there (its
        # values, byte for byte): a pitch measured can differ when a random moved a modulation.
        def values(*keys):
            dump = os.path.join(tmp, "ram.bin")
            run({"G1_OS": ours, "G1_PREPRESS": ",".join(["0.2", *keys, STORE_A]), "G1_RAMDUMP": dump},
                PATCH, "--note", "-1", "--seconds", "0.1")
            at = 0xDB000 if (os.environ.get("G1MODS_TABLE") or "top") == "top" else 0xDE000     # the variations (build.py)
            return open(dump, "rb").read()[at:at + 0x800]
        orig, one, two = values(), values(UP), values(UP, UP)
        good = orig[:4] == b"G1MV" and len({orig, one, two}) == 3 \
            and values(UP, UP, DOWN) == one and values(UP, DOWN, UP) == one and values(UP, UP, DOWN, DOWN) == orig
        ok &= good
        print(f"{'ok ' if good else 'BAD'} randoms: 1 and 2 differ from the patch; 1 is the same after 2 and "
              f"down, and after 0 and up; down to 0 is the patch")
        for keys, want in (("1.4", "Random 1"), ("1.6", "Random 0")):   # another patch: its row from 0
            out = run({"G1_OS": ours, "G1_PREPRESS": ",".join(["0.2", UP, UP, UP]), "G1_PRESS": keys,
                       "G1_HOLD": "2.6"}, PATCH,
                      "--note", "-1", "--seconds", "0.5", "--add-module-at", "0.1:51:20:5:0")
            shown = next(l for l in out.splitlines() if l.startswith("PRESS")).split("  LEDs")[0].split(" -> ")[-1]
            good = f"|{want} " in shown
            ok &= good
            print(f"{'ok ' if good else 'BAD'} at random 3, another patch, then Assign + {keys}: {shown}")
        up = hz(ours, ",".join(["0.2"] + [UP] * 3))
        good = abs(up - 262) > 3
        ok &= good
        print(f"{'ok ' if good else 'BAD'} random 3 moves the pitch: {up:.1f} Hz")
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
