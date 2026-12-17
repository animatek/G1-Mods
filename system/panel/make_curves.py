#!/usr/bin/env python3
"""The random's rules (ROADMAP.md, "Panel functions", phase 3): for every module type, how Shift + Up
moves each parameter, as NME's Patch Mutator does (Nomad2026, source/model/MutationCategories.cpp,
getMutationCurve: the same rules, by name). On top of them whole categories stay out: the mixers,
In/Out, the Morph, and our MIDI modules (no random CC or note goes out to other gear); in our
other modules, their switches and what sets them up (MODS_SETUP).

    system/panel/make_curves.py [<NME's data>]          # writes system/panel/curves.bin
    system/panel/make_curves.py --list                  # what moves, type by type

Clavia's types come from NME's modules.xml (only that file is read from the data folder); ours from
their own folders here (modules/<name>/nme-modules.xml, the source NME's layer is written from), each
under the type the OS knows it by: a frame's variant under its internal type (128-255), with its own
parameters only, so the frame's padding never moves.

curves.bin goes into panel.s (.incbin): 32 bytes, a bit a type 0-255 (the first type in the first
byte's top bit) set when something of it moves, then an entry for each of those types in order:
the number of parameters (up to the last that moves), then a nibble a parameter, the first in the high nibble: 0 never moved, 1 Linear, 2 FineLow, 3 FineHigh, 4 Centered.
Only needed when NME's modules.xml or these rules change; tests check it is up to date.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "curves.bin")
NME_DATA = os.path.join(HERE, "..", "..", "..", "Nomad2026", "data")   # Clavia's modules.xml in it
LEFT_OUT = {"Mixer", "In/Out", "Morph", "Mixer (mods)", "MIDI (mods)"}
# Our own modules: NME's rules are by Clavia's names, so their switches and what sets them up stay out
# by hand: what sets a pattern up, what picks the data a module plays (a bank, a phrase, a path), what
# it listens to (a panel knob). A mode is out by NME's rules. Op4's algorithm and Byte's formula move:
# a random that changes what a voice is, is the point (Fredrik, 2026-12-17).
MODS_SETUP = {"steps", "start", "length", "seed", "poly", "scale", "root", "octave", "type",
              "bank", "phrase", "path", "knob"}
FIXED, LINEAR, FINE_LOW, FINE_HIGH, CENTERED = range(5)
NAMES = ["fixed", "linear", "finelow", "finehigh", "centered"]

FIXED_NAMES = {
    "mute", "bypass", "on/off", "active", "act", "mon", "monitor", "record", "play",
    "pause", "loop", "mono", "unipolar", "uni", "invert", "inv", "inv 1", "inv 2",
    "keyboard assignment", "destination", "dest", "gain control",
    "sidechain activation", "sidechain monitor", "high freq emphasis", "-6db",
    "+6db", "-3oct", "shift", "edit position", "currentstep", "step count",
    "stepcount", "cont", "partials", "quant off", "sampling off", "lfo",
    "low delta", "col", "sym", "in", "out", "in level", "inlevel",
    "in amplification", "limiter", "ref level", "pad", "reset", "trig", "kbg",
}


def curve(module_name, name, span):
    """getMutationCurve, for a parameter of class "parameter"."""
    n = name.lower().strip()
    if span <= 0:
        return FIXED
    if (n in FIXED_NAMES or n.startswith("mode") or (n.startswith("osc") and n.endswith(" mute"))
            or (n.endswith("kbt") and span <= 4) or (n == "range" and span <= 4)):
        return FIXED
    if n.startswith("fm"):
        return FINE_LOW
    if n.endswith(" mod") or " mod " in n or n.startswith("mod"):
        return LINEAR
    if ("fine" in n or "coarse" in n or "detune" in n or n.endswith("tune") or n == "pitch"
            or n == "transpose" or n.startswith("pan") or n in ("left gain", "right gain")
            or "decay" in n or n == "d" or n[:1].isdigit()
            or (n == "gain" and "eq" in module_name.lower())):
        return CENTERED
    if (n.startswith("attack") or n == "a" or n.startswith("release") or n == "hold" or n == "h"
            or n.startswith("time") or n.startswith("feedback") or n == "ratio"
            or n == "filter sweep" or n.startswith("glide") or n.startswith("portamento")):
        return FINE_LOW
    if ((n.startswith("osc") and n.endswith(" level")) or n in ("click", "noise", "mlevel", "slevel")):
        return FINE_HIGH
    return LINEAR


def entry(m, data_file=None):
    """(index, name, category, [(parameter name, curve)] by index) of one <module> element."""
    params = {}
    for p in m:
        if p.tag.rsplit("}", 1)[-1] != "parameter" or p.get("class") != "parameter":
            continue
        span = int(p.get("maxValue", 127)) - int(p.get("minValue", 0))
        c = FIXED if m.get("category") in LEFT_OUT else curve(m.get("name"), p.get("name"), span)
        if m.get("category").endswith("(mods)") and (span <= 1 or p.get("name").lower() in MODS_SETUP):
            c = FIXED
        params[int(p.get("index"))] = (p.get("name"), c)
    assert sorted(params) == list(range(len(params))), m.get("name")
    return m.get("name"), m.get("category"), [params[i] for i in sorted(params)]


def types(data):
    """{type: (name, category, [(parameter name, curve)] by index)}: Clavia's from NME's modules.xml,
    ours from their folders. An escape frame (modules/registry.json, "frames") is a type no module runs
    as: nothing of it moves; its variants are their internal types."""
    out = {}
    for m in ET.parse(os.path.join(data, "modules.xml")).getroot().iter():
        if m.tag.rsplit("}", 1)[-1] == "module" and m.get("index") is not None and m.get("category") is not None:
            out[int(m.get("index"))] = entry(m)
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
    import patch_rom
    frames = set(patch_rom.registry().get("frames", {}).values())
    for folder in patch_rom.registry()["nme"]:
        mod = patch_rom.Module(folder)
        xml = open(os.path.join(mod.dir, "nme-modules.xml"), encoding="utf-8").read()
        name, category, params = entry(ET.fromstring(xml))
        if folder in frames:
            params = [(n, FIXED) for n, _ in params]
        assert mod.type not in out, f"{folder}: type {mod.type} twice"
        out[mod.type] = (name, category, params)
    return out


def table(ts):
    bits, body = bytearray(32), bytearray()
    for t in range(256):
        if t not in ts or not any(c for _, c in ts[t][2]):
            continue
        bits[t >> 3] |= 0x80 >> (t & 7)
        cs = [c for _, c in ts[t][2]]
        while not cs[-1]:
            cs.pop()                            # the fixed ones at the end: left out
        body.append(len(cs))
        cs += [0] * (len(cs) & 1)
        body += bytes(cs[i] << 4 | cs[i + 1] for i in range(0, len(cs), 2))
    return bytes(bits + body)


def main():
    args = [a for a in sys.argv[1:] if a != "--list"]
    ts = types(args[0] if args else NME_DATA)
    if "--list" in sys.argv:
        for t, (name, cat, ps) in sorted(ts.items()):
            moved = [f"{n} ({NAMES[c]})" for n, c in ps if c]
            print(f"{t:3} {name} [{cat}]: {', '.join(moved) if moved else '-'}")
        return
    data = table(ts)
    open(OUT, "wb").write(data)
    print(f"{OUT}: {len(data)} bytes, {sum(1 for _, _, ps in ts.values() for _, c in ps if c)} parameters move")


if __name__ == "__main__":
    main()
