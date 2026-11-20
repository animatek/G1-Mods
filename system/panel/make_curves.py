#!/usr/bin/env python3
"""The random's rules (ROADMAP.md, "Panel functions", phase 3): for every module type, how Shift + Up
moves each parameter, as NME's Patch Mutator does (Nomad2026, source/model/MutationCategories.cpp,
getMutationCurve: the same rules, by name). On top of them whole categories stay out: the mixers,
In/Out, the Morph, and our MIDI modules (no random CC or note goes out to other gear); in our
other modules, their switches and what sets a pattern up (MODS_SETUP).

    system/panel/make_curves.py [../Nomad2026/data]     # writes system/panel/curves.bin
    system/panel/make_curves.py --list                  # what moves, type by type

curves.bin goes into panel.s (.incbin): 16 bytes, a bit a type (the first type in the first
byte's top bit) set when something of it moves, then an entry for each of those types in order:
the number of parameters (up to the last that moves), then a nibble a parameter, the first in the high nibble: 0 never moved, 1 Linear, 2 FineLow, 3 FineHigh, 4 Centered.
Only needed when NME's modules.xml or these rules change; tests check it is up to date.
"""
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "curves.bin")
NME_DATA = os.path.join(HERE, "..", "..", "..", "Nomad2026", "data")
LEFT_OUT = {"Mixer", "In/Out", "Morph", "Mixer (mods)", "MIDI (mods)"}
# Our own modules: NME's rules are by Clavia's names, so their switches and what sets a pattern up
# stay out by hand.
MODS_SETUP = {"steps", "start", "length", "seed", "poly", "scale", "root", "octave", "type"}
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


def types(data):
    """{type: (name, category, [(parameter name, curve)] by index)} from NME's modules.xml and our layer."""
    out = {}
    for f in ("modules.xml", "mods-modules.xml"):
        for m in ET.parse(os.path.join(data, f)).getroot().iter():
            if m.tag.rsplit("}", 1)[-1] != "module":
                continue
            if m.get("index") is None or m.get("category") is None:
                continue
            params = {}
            for p in m:
                if p.tag.rsplit("}", 1)[-1] != "parameter":
                    continue
                if p.get("class") != "parameter":
                    continue
                span = int(p.get("maxValue", 127)) - int(p.get("minValue", 0))
                c = FIXED if m.get("category") in LEFT_OUT else curve(m.get("name"), p.get("name"), span)
                if m.get("category").endswith("(mods)") and (span <= 1 or p.get("name").lower() in MODS_SETUP):
                    c = FIXED
                params[int(p.get("index"))] = (p.get("name"), c)
            assert sorted(params) == list(range(len(params))), m.get("name")
            out[int(m.get("index"))] = (m.get("name"), m.get("category"), [params[i] for i in sorted(params)])
    return out


def table(ts):
    bits, body = bytearray(16), bytearray()
    for t in range(128):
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
