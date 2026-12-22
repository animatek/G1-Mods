#!/usr/bin/env python3
"""The panel functions (system/panel) and the escape frames in one build, in G1-Emu.

    tests/check_panel_frames.py

Builds `all+panel` on the 3.03b (Roms/clavia-original/clavia-3.03b-os.bin, the user's own: skipped
if it is not there) and plays modules/frame8/both.pch, two variants (Fold, TZFM) among Clavia's
modules:
- The build: the moved type table ends where the variations start, and the panel's code reads the
  moved table (no pointer into the OS's own table is left in it).
- A variation stored: the variants are in it as their internal types (128, 129) with the frame's
  eight parameters, and both still play as without the panel's keys.
- Randoms 1, 2 and 3 (issue #24): Clavia's modules move, and so do the variants, under their internal
  types: over the three, each variant moves some of the parameters curves.bin lets move and never one it
  keeps (Fold's Out and Mode) nor the frame's padding past its own parameters, every value within its
  maximum (NME's maxValue); both still play, and three steps down are the patch again.
- The moved type table is the same before and after all of it.
- A variation recalled: the display says so.
Exit code 0 when all hold.
"""
import os
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
ROM = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
CLAVIA = os.path.join(ROOT, "Roms", "clavia-original", "clavia-3.03b-os.bin")
PATCH = os.path.join(ROOT, "modules", "frame8", "both.pch")
STORE_A, RECALL_A = "h2.6,1.5,u2.6,0.2", "h2.6,1.7,u2.6,0.2"     # as system/panel/check_panel.py
UP, DOWN = "h2.6,1.4,u2.6", "h2.6,1.6,u2.6"
# the variations in a RAM dump (system/panel/build.py): above the moved type table, or, the table at the top (the default), below it
VARS = (0x1DB000 if (os.environ.get("G1MODS_TABLE") or "top") == "top" else 0x1DE000) - 0x100000

sys.path.insert(0, os.path.join(ROOT, "tools"))


def entries(block):
    """A variation's modules: {(section, index): (type, values)} (panel.s: V_LEN, V_DATA)."""
    end, at, out = int.from_bytes(block[4:6], "big"), 10, {}
    while at < end:
        section, index, kind, count = block[at:at + 4]
        out[section, index] = (kind, block[at + 4:at + 4 + count])
        at += 4 + count
    return out


def main():
    if not os.path.exists(CLAVIA):
        print("skipped: no Clavia 3.03b image in Roms/clavia-original")
        return
    import g1rom
    import patch_rom
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        ours, xml = os.path.join(tmp, "os.bin"), os.path.join(ROOT, "out", "nme-data", "modules.xml")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all+panel",
                        CLAVIA, ours], check=True, capture_output=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)],
                       check=True, capture_output=True)

        g1rom.set_target("rack303b")
        frames = patch_rom.registry().get("frames")
        g1rom.set_table(True)               # as the build's: the place G1MODS_TABLE asks for, if it does
        table = g1rom.TABLE_MOVED - 0x100000
        code = g1rom.relocate_code(open(os.path.join(ROOT, "system", "panel", "panel.m68k"), "rb").read())
        g1rom.set_frames([(int(t), 8) for t in frames])
        moved = g1rom.relocate_code(open(os.path.join(ROOT, "system", "panel", "panel.m68k"), "rb").read())
        g1rom.set_frames(None)
        old = [(g1rom.table_base() + off).to_bytes(4, "big") for off in (0x18, 0x1C)]
        new = [(g1rom.TABLE_MOVED + off).to_bytes(4, "big") for off in (0x18, 0x1C)]
        report("the build", (table + 256 * 0x30 <= VARS or VARS + 20 * 2048 <= table) and all(o in code and o not in moved for o in old)
               and all(n in moved for n in new),
               f"the table ${g1rom.TABLE_MOVED:06X}-${g1rom.TABLE_MOVED + 256 * 0x30:06X}, the variations from "
               f"${VARS + 0x100000:06X}; the panel's two pointers into the table follow it")

        def play(*keys, press=None):
            wav, dump = os.path.join(tmp, "f.wav"), os.path.join(tmp, "ram.bin")
            env = dict(os.environ, G1_OS=ours, G1_MODULES_XML=xml, G1_RAMDUMP=dump)
            if keys:
                env["G1_PREPRESS"] = ",".join(keys)
            if press:
                env["G1_PRESS"] = press
            out = subprocess.run([BIN, ROM, PATCH, "--note", "60", "--seconds", "1", "--wav", wav], env=env,
                                 capture_output=True, text=True, timeout=600).stdout
            w = wave.open(wav)
            n, ch = w.getnframes(), w.getnchannels()
            raw = w.readframes(n)
            a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
            peak = lambda c: max(abs(v) for v in a[c::ch][n // 2:])
            ram = open(dump, "rb").read()
            return peak(0), peak(1), ram[VARS:VARS + 2048], ram[table:table + 256 * 0x30], out

        l0, r0, _, table0, _ = play()
        l, r, var, table1, _ = play("0.2", STORE_A)
        mods = entries(var) if var[:4] == b"G1MV" else {}
        variants = {k: v for k, v in mods.items() if v[0] >= 128}
        near = lambda a, b: abs(a / b - 1) < 0.01
        report("a variation stored", sorted((v[0], len(v[1])) for v in variants.values()) == [(128, 8), (129, 8)]
               and near(l, l0) and near(r, r0),
               f"{len(mods)} modules, the variants {sorted((v[0], len(v[1])) for v in variants.values())} "
               f"(type, parameters); peaks {l:.4f} and {r:.4f} (untouched: {l0:.4f}, {r0:.4f})")

        # what each variant may move: its own parameters by curves.bin's rules (make_curves.py), the rest
        # (setup ones, the frame's padding) never
        sys.path.insert(0, os.path.join(ROOT, "system", "panel"))
        import make_curves
        import xml.etree.ElementTree as ET
        rules = {t: make_curves.types(os.path.join(ROOT, "..", "Nomad2026", "data"))[t][2] for t in (128, 129)}
        maxima = {}
        for t, folder in ((128, "fold"), (129, "tzfm")):
            m = ET.parse(os.path.join(ROOT, "modules", folder, "nme-modules.xml")).getroot()
            maxima[t] = [int(p.get("maxValue", 127)) for p in m if p.tag == "parameter" and p.get("class") == "parameter"]
        moved, wrong, clavia = {t: set() for t in rules}, [], set()
        for k in (1, 2, 3):
            l, r, rnd, table2, _ = play("0.2", *[UP] * k, STORE_A)
            after = entries(rnd) if rnd[:4] == b"G1MV" else {}
            clavia |= {key for key in mods if mods[key][0] < 128 and after.get(key) != mods[key]}
            for key, (t, values) in variants.items():
                new_t, new_values = after.get(key, (None, b""))
                for i, (a, b) in enumerate(zip(values, new_values)):
                    free = i < len(rules[t]) and rules[t][i][1]
                    if a != b and free and b <= maxima[t][i]:
                        moved[t].add(rules[t][i][0])
                    elif a != b:
                        wrong.append((k, t, i, a, b))
                if new_t != t or len(new_values) != len(values):
                    wrong.append((k, t, "entry", new_t, len(new_values)))
            if k == 3:
                l3, r3 = l, r
        report("randoms 1-3", bool(clavia) and all(moved.values()) and not wrong and l3 > l0 / 10 and r3 > r0 / 10,
               f"{len(clavia)} of Clavia's modules moved; Fold moved {sorted(moved[128])}, TZFM {sorted(moved[129])}; "
               f"kept: Fold's {[n for n, c in rules[128] if not c]} and the padding"
               + (f"; WRONG moves (random, type, parameter, from, to): {wrong}" if wrong else "")
               + f"; peaks after 3 {l3:.4f} and {r3:.4f}")
        _, _, back, table3, _ = play("0.2", UP, UP, UP, DOWN, DOWN, DOWN, STORE_A)
        report("and down again", back == var, "the patch as it was" if back == var else "not the patch as it was")
        report("the moved type table", table0 == table1 == table2 == table3 and table0[128 * 0x30 + 0x18] == 8,
               f"the same after all of it; type 128 has {table0[128 * 0x30 + 0x18]} parameters there")
        _, _, _, _, out = play("0.2", STORE_A, press=RECALL_A)
        shown = next((x for x in out.splitlines() if x.startswith("PRESS")), "").split("  LEDs")[0].split(" -> ")[-1]
        report("recalled", "Var A recalled" in shown, shown)

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
