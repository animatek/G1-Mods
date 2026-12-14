#!/usr/bin/env python3
"""Checks that NME's data and the OS agree on every new type.

    tests/check_nme_data.py

For each new type the ROM is built with, NME's layer (../Nomad2026/data/mods-modules.xml, as
it is on disk) must have the same parameters, each with the same maximum (NME packs a patch's
parameters by it, the OS unpacks them by the ROM's: a mismatch shifts every parameter after it),
and the same number of inputs and outputs. The layer must be what tools/make_nme_data.py --layer
writes now (not stale); NME's ParameterEncoder must have no case of its own for the type, so the
width comes from that maximum (setWidthsFromData); and its fmtScaleName as many names as the
Scale Quantizer has scales (it shows them by their order). No emulator is needed.
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import patch_rom  # noqa: E402


NME = os.path.join(ROOT, "..", "Nomad2026")


def encoder_cases():
    """The types NME's ParameterEncoder switch has a case for."""
    src = open(os.path.join(NME, "source", "protocol", "ParameterEncoder.cpp"), encoding="utf-8").read()
    return {int(t) for t in re.findall(r"\bcase (\d+):", src)}


def main():
    rom = open(os.path.join(ROOT, "..", "G1-Emu", "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), "rb").read()
    layer = os.path.join(NME, "data", "mods-modules.xml")
    xml = open(layer, encoding="utf-8").read()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        "--layer", tmp], check=True, capture_output=True)
        fresh = open(os.path.join(tmp, "mods-modules.xml"), encoding="utf-8").read()
    ok = xml == fresh
    print(f"NME's layer as make_nme_data.py --layer writes it now -> {'ok' if ok else 'STALE'}")
    b = patch_rom.new_build(rom, patch_rom.EXPERIMENTS["all"][1])
    cases = encoder_cases()
    frames = patch_rom.G.FRAMES or []
    for t, (maxima, inputs, outputs) in sorted(b.specs.items()):
        if t in b.aliases:      # a module under a second name (registry.json, "aliases"): NME has it by its own type
            print(f"type {t}: {b.aliases[t]} as a variant, an alias -> not in NME's data")
            continue
        # a frame's variant is in NME's data as frame * 1000 + subtype (make_nme_data.py)
        index = t if t < 128 else frames[(t - 128) >> 5][0] * 1000 + t - 128 - 32 * frames.index(frames[(t - 128) >> 5]) + 1
        m = re.search(r'\n  <module component-id="m%d" .*?\n  </module>' % index, xml, re.S)
        if not m:
            print(f"type {t}: not in modules.xml -> WRONG")
            ok = False
            continue
        entry = m.group(0)
        nme_max = [int(re.search(r'maxValue="(\d+)"', p).group(1)) if "maxValue" in p else 127
                   for p in re.findall(r'<parameter [^>]*class="parameter"[^>]*/>', entry)]
        nme_in = len(re.findall(r'type="input"', entry))
        nme_out = len(re.findall(r'type="output"', entry))
        if 'role="frame"' in entry:     # a frame's connectors are the most a variant may have, not the stub's
            nme_in, nme_out = inputs, outputs
        good = (nme_max, nme_in, nme_out) == (maxima, inputs, outputs) and t not in cases
        print(f"type {t}: OS {maxima} {inputs} in {outputs} out, NME {nme_max} {nme_in} in {nme_out} out,"
              f" encoder {'its own case' if t in cases else 'from data'}"
              f" -> {'ok' if good else 'WRONG'}")
        ok &= good
    fmt = open(os.path.join(NME, "source", "format", "ValueFormatters.cpp"), encoding="utf-8").read()
    m = re.search(r"fmtScaleName \(int value\)\s*\{\s*static const char\* names\[\] = \{([^}]*)\}", fmt)
    names = re.findall(r'"([^"]*)"', m.group(1)) if m else []
    scales = patch_rom.Module("scale-quantizer").code.SCALES
    good = len(names) == len(scales)
    print(f"scale names: NME {len(names)}, OS {len(scales)} -> {'ok' if good else 'WRONG'}")
    ok &= good
    # Triple's interval knobs are shown by NME's fmtTripleInterval, from its own copy of the module's table
    m = re.search(r"TRIPLE_INTERVALS\[65\] = \{([^}]*)\}", fmt)
    nme_table = tuple(int(w, 16) for w in re.findall(r"0x([0-9A-Fa-f]+)", m.group(1))) if m else ()
    table = patch_rom.Module("triple").code.INTERVALS
    good = nme_table == tuple(table)
    print(f"Triple's intervals: NME's fmtTripleInterval {len(nme_table)}, the module's {len(table)}"
          f" -> {'the same' if good else 'WRONG'}")
    ok &= good
    # a module's presets (module.json "presets", written into its entry as <preset>): one value a parameter of
    # its own, each within that parameter's range
    for entry in re.findall(r'\n  <module .*?\n  </module>', xml, re.S):
        presets = re.findall(r'<preset name="([^"]*)" values="([^"]*)"', entry)
        if not presets:
            continue
        params = [p for p in re.findall(r'<parameter [^>]*class="parameter"[^>]*/>', entry) if 'name="unused' not in p]
        lo = [int(re.search(r'minValue="(\d+)"', p).group(1)) if "minValue" in p else 0 for p in params]
        hi = [int(re.search(r'maxValue="(\d+)"', p).group(1)) if "maxValue" in p else 127 for p in params]
        module = re.search(r' name="([^"]*)"', entry).group(1)
        for pname, values in presets:
            v = [int(x) for x in values.split()]
            good = len(v) == len(params) and all(a <= x <= b for a, x, b in zip(lo, v, hi))
            print(f"{module}'s preset {pname}: {len(v)} values for {len(params)} parameters"
                  f" -> {'ok' if good else 'WRONG'}")
            ok &= good
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
