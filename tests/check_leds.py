#!/usr/bin/env python3
"""The modules' LEDs, in G1-Emu with the G1-Mods ROM.

    tests/check_leds.py [module ...]

Each module with one LED (a light in its nme-modules.xml) plays its own patch (modules/<name>/<patch>.pch)
for a few seconds with a note held, and the OS's Lights messages on the PC Port (NMInfo $39) are read:
every LED is a 2-bit field, three to a byte after the message's first index. The module's own LED is
found as NME finds it (LightMeterLayout): the poly section's modules first, then the common's, each by
its index, every module taking as many LEDs as its theme has `led` lights (Clavia's from
classic-theme.xml: an LFO in the patch has one). The patch is played twice: with a note held, the LED
has to be seen lit; with no note, it has to be seen dark and never lit (a trigger or a gate that comes
from the keyboard), unless the patch clocks the module by itself (an LFO into its trigger: CLOCKED), when
the LED has to be seen both lit and dark with the note; the PLL's (locked) is dark with its In unplugged.
Exit code 0 when all hold.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.environ.get("G1MODS_BUILD", "all")
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
FRAMES = {"frame8": 109, "frame16": 116, "frame40": 119}
CLOCKED = {"lucy", "flipflop", "lorenz"}     # their patches clock them (an LFO or a ClkGen), or they run by themselves
# the PLL's LED says it is locked to its In, which its patch feeds from a free-running OscA: dark is that
# patch without the cable into In (note or none)
UNPLUGGED = {"pll": "0 2 0 0 1 0 1 \n"}
# the patch each module plays (its own test's), and how long
PATCH = {"lucy": "lucy.pch", "organ": "organ.pch",
         "hat8": "hat8.pch", "hat9": "hat9.pch", "kick8": "kick8.pch", "kick9": "kick9.pch", "snare8": "snare8.pch",
         "snare9": "snare9.pch", "speak": "speak.pch", "strikefold": "strikefold.pch", "strike": "strike.pch",
         "lpg": "lpg.pch", "flipflop": "flipflop-lfo.pch", "lorenz": "lorenz.pch", "slope": "slope.pch",
         "pll": "pll.pch"}


def led_index(name, patch):
    """The module's own LED's index in the patch, as NME counts (the poly section first, then the common,
    each by module index; every module as many as its theme's `led` lights)."""
    stock = open(os.path.join(ROOT, "..", "Nomad2026", "data", "classic-theme.xml")).read()
    leds_of = {int(m[1]): m[2].count('type="led"')
               for m in re.finditer(r'<module component-id="m(\d+)"[^>]*>(.*?)</module>', stock, re.S)}
    spec = json.load(open(os.path.join(ROOT, "modules", name, "module.json")))
    if spec.get("frame"):
        own, sub = FRAMES[spec["frame"]], spec["sub"]
    else:
        nme = open(os.path.join(ROOT, "modules", name, "nme-modules.xml")).read()
        own, sub = int(re.search(r'<module [^>]*index="(\d+)"', nme)[1]), None
    dumps = {int(a): b for a, b in re.findall(r"\[ModuleDump\]\s*\n(\d+)\s*\n(.*?)\[/ModuleDump\]", patch, re.S)}
    customs = {int(a): b for a, b in re.findall(r"\[CustomDump\]\s*\n(\d+)\s*\n(.*?)\[/CustomDump\]", patch, re.S)}
    at = 0
    for sec in (1, 0):
        rows = sorted(tuple(map(int, l.split()[:2])) for l in dumps.get(sec, "").strip().splitlines() if l.strip())
        for idx, typ in rows:
            v = re.search(rf"^{idx} 1 (\d+)", customs.get(sec, ""), re.M)
            if typ == own and (sub is None or (v and int(v[1]) == sub)):
                return at
            at += 0 if typ in FRAMES.values() else leds_of.get(typ, 0)     # another of ours: none of them in a test patch
    raise AssertionError(f"{name}: not in its patch")


def leds(pc):
    """{LED index: the values it was seen with} from a PC Port log."""
    seen, at = {}, 0
    while (at := pc.find(bytes.fromhex("f033"), at)) >= 0:
        end = pc.find(b"\xf7", at)
        msg = pc[at:end]
        at += 1
        if len(msg) < 8 or msg[3] != 0x06 or msg[4] != 0x01 or msg[5] != 0x39:
            continue
        if b"\xf0" in msg[1:]:      # broken off by another message (the OS sends it again whole): not a Lights message
            continue
        first = msg[6]
        for k, byte in enumerate(msg[7:-1]):        # the last byte is the checksum
            for j in range(3):
                seen.setdefault(first + 3 * k + j, set()).add((byte >> (2 * j)) & 3)   # l2 l1 l0, l0 lowest
    return seen


def play(rom, xml, patch, tmp, name, seconds=4, note="60"):
    pch, wav, pc = (os.path.join(tmp, name + e) for e in (".pch", ".wav", ".pc"))
    open(pch, "w", newline="").write(patch)
    subprocess.run([BIN, rom, pch, "--note", note, "--seconds", str(seconds), "--wav", wav], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml, G1_PCPORT_LOG=pc))
    return leds(open(pc, "rb").read()) if os.path.exists(pc) else {}


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if not os.environ.get("G1MODS_NOBUILD"):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True,
                       capture_output=True)
    names = sys.argv[1:] or sorted(PATCH)
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        for name in names:
            patch = open(os.path.join(ROOT, "modules", name, PATCH[name]), newline="").read()
            mine = led_index(name, patch)
            held = play(rom, xml, patch, tmp, name).get(mine, set())
            if name in CLOCKED:
                good, quiet = {0, 1} <= held, None
            elif name in UNPLUGGED:
                quiet = play(rom, xml, patch.replace(UNPLUGGED[name], ""), tmp, name + "-quiet").get(mine, set())
                good = 1 in held and 1 not in quiet
            else:
                quiet = play(rom, xml, patch, tmp, name + "-quiet", note="-1").get(mine, set())
                good = 1 in held and 1 not in quiet
            print(f"{name}: its LED {mine} with a note {sorted(held)}"
                  + ("" if quiet is None else f", with none {sorted(quiet)}") + f" -> {'ok' if good else 'WRONG'}")
            ok &= good
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
