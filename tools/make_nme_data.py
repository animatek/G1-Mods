#!/usr/bin/env python3
"""Adds the modules' types to NME's data: modules.xml and the classic theme.

    tools/make_nme_data.py ../Nomad2026/data out/nme-data      # copies, in out/
    tools/make_nme_data.py --layer ../Nomad2026/data           # NME's layer files, see below

Each module's folder has its entries whole (nme-modules.xml and nme-theme.xml); each is placed
right after the type its module.json names (nme_after), in modules/registry.json's nme order, so
the rest of each file stays byte for byte as NME has it. A type already in a file is replaced by
the fresh entry, so running it twice changes nothing and a changed definition reaches the file.
That merged copy is what G1-Emu's g1patchtest reads in the tests (G1_MODULES_XML).

--layer writes NME's own files instead, mods-modules.xml and mods-theme.xml: the modules alone,
which NME loads on top of Clavia's and offers only to a synth whose OS has them (its IAm says
3.09). Clavia's files are left untouched.
"""
import os
import re
import sys
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_rom  # noqa: E402

MODULES_ENTRY = r'\n  <module component-id="m{t}" index="{t}" .*?\n  </module>'
THEME_ENTRY = r'\n\t<module component-id="m{t}" .*?\n\t</module>'


def editor_index(m):
    """The index NME knows a module by: its type, or for a frame's variant frame * 1000 + subtype, which no
    patch carries (NME writes the frame's type and puts the subtype in the module's custom value 0)."""
    return m.variant[0] * 1000 + m.variant[1] if m.variant else m.type


CYCLES_A_PERCENT = 7.82     # of a DSP, as NME's own figures have it (the OscC: 39 cycles, 4.9873 %)


def with_load(m, mods):
    """The entry with its load, NME's `cycles` (per cent of a DSP), worked out from the module's code as the
    OS is told it (g1rom.cycles): audio-rate code every sample, control-rate code one sample in four, as
    NME's own figures count Clavia's. A written figure is a guess, and a patch that is over a DSP's cycles
    gets no voice at all: the meter has to say so before the synth does."""
    sources = [f for f in sorted(os.listdir(m.dir)) if f.endswith(".asm")]
    if len(sources) != 1:
        return mods
    path = os.path.join(m.dir, sources[0])
    text = open(path).read()
    # `jsr name`, or `jsr (r1)` with the entries named after "@to" in its comment (g1rom.cycles)
    called = re.search(r"^\s+jsr\s+(?:(\w+)|\(r\d\)\s*;.*?@to\s+(\w+))", text, re.M)
    library = None
    if called:
        lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")
        library = next((os.path.join(lib, f) for f in sorted(os.listdir(lib))
                        if re.search(rf"@{called[1] or called[2]}\b", open(os.path.join(lib, f)).read())), None)
    n = patch_rom.G.declared(path, library)
    per_cent = n / CYCLES_A_PERCENT / (1 if m.meta.get("kind") == "audio" else 4)
    mods, done = re.subn(r'(<attribute name="cycles" type="double" value=")[^"]*(")', rf"\g<1>{per_cent:.1f}\g<2>", mods)
    assert done == 1, m.folder
    return mods


def patch_values(m, path):
    """The module's own parameter values in one of its patches: the ParameterDump line of the one instance
    of its type (for a frame's variant, the frame's type with the subtype in its custom value 0)."""
    dumps, part = {"ParameterDump": [], "CustomDump": []}, None
    for line in open(path, encoding="latin-1").read().splitlines():
        line = line.strip()
        if line.strip("[/]") in dumps and line.startswith("[/"):
            part = None
        elif line.strip("[]") in dumps:
            part = line.strip("[]")
            dumps[part].append({})          # a section's dump: the poly section's first, then the common one's
        elif part and line:
            row = [int(v) for v in line.split()]
            if len(row) > 1:                # (the dump's first line is its section alone)
                dumps[part][-1][row[0]] = row[1:]
    wire, sub = m.variant if m.variant else (m.type, None)
    found = []
    for params, custom in zip(dumps["ParameterDump"], dumps["CustomDump"]):
        for index, (t, count, *values) in params.items():
            if t == wire and (sub is None or custom.get(index, [0, None])[1] == sub):
                found.append(values[:count])
    assert len(found) == 1, f"{path}: {len(found)} instances of {m.meta['name']}, a preset needs one"
    own = len(re.findall(r'<parameter [^>]*class="parameter"', open(os.path.join(m.dir, "nme-modules.xml")).read()))
    return found[0][:own]


def with_presets(m, mods):
    """The entry with the presets module.json names (its "presets": a patch in the folder -> a name), each a
    <preset name values> of the module's own parameters in their order, read from that patch: NME offers
    them as the module's factory presets. The patch is the one source; the line is written from it."""
    presets = m.meta.get("presets") or {}
    if not presets:
        return mods
    lines = "".join(f'\n    <preset name="{name}" values="{" ".join(map(str, patch_values(m, os.path.join(m.dir, f))))}" />'
                    for f, name in presets.items())
    at = mods.index("\n    <!-- custom attributes -->")
    return mods[:at] + "\n    <!-- preset(s), from the module's patches (module.json, \"presets\") -->" + lines + mods[at:]


def with_credits(m, mods):
    """The entry with who made the module and what it is based on (module.json's "author" and "based_on"),
    as two string attributes at its end: NME's Inspector shows them as By and Based on. An empty based_on
    is left out."""
    lines = "".join(f'\n    <attribute name="{k}" type="string" value="{escape(m.meta[k], {chr(34): "&quot;"})}" />'
                    for k in ("author", "based_on") if m.meta.get(k))
    at = mods.rindex("\n  </module>")
    return mods[:at] + lines + mods[at:]


def entries(m):
    """A module's two entries for NME, (modules.xml's, the theme's), each starting with a newline.
    A frame's variant keeps its own entries as they would be for a module of its own, and gets here what
    makes it a variant: its index and the frame's type and its subtype (frame="..." subtype="..."), the
    frame's parameter count (its own parameters first, then unused ones, so a dump of it is the frame's as
    it stands) and the custom parameter that holds the subtype."""
    read = lambda f: "\n" + open(os.path.join(m.dir, f), encoding="utf-8").read().rstrip("\n")
    mods, theme = read("nme-modules.xml"), read("nme-theme.xml")
    mods = with_credits(m, with_presets(m, with_load(m, mods)))
    if not m.variant:
        return mods, theme
    frame, sub = m.variant
    index = editor_index(m)
    mods, n = re.subn(r'<module component-id="m\d+" index="\d+" ',
                      f'<module component-id="m{index}" index="{index}" frame="{frame}" subtype="{sub}" ', mods, 1)
    assert n == 1, m.folder
    theme, n = re.subn(r'<module component-id="m\d+" ', f'<module component-id="m{index}" ', theme, 1)
    assert n == 1, m.folder
    own = len(re.findall(r'<parameter [^>]*class="parameter"', mods))
    frames = patch_rom.registry()["frames"]
    total = patch_rom.Module(frames[str(frame)]).meta["frame_params"]
    assert own <= total, f"{m.folder}: {own} parameters in a frame of {total}"
    last = list(re.finditer(r'\n    <parameter [^>]*class="parameter"[^>]*/>', mods))[-1].end()
    pads = "".join(f'\n    <parameter component-id="p{k + 1}" index="{k}" name="unused {k + 1}" class="parameter" defaultValue="0" />'
                   for k in range(own, total))
    mods = mods[:last] + pads + mods[last:]
    custom = (f'\n    <!-- custom parameter(s) -->\n    <parameter component-id="pc1" index="0" name="subtype" class="custom" role="ui" '
              f'defaultValue="{sub}" minValue="{sub}" maxValue="{sub}">\n      <attribute name="custom" type="boolean" value="yes" />\n    </parameter>')
    at = mods.index("\n    <!-- parameter(s) -->")
    return mods[:at] + custom + mods[at:], theme


def place(text, pattern, donor, new, block):
    """Puts a whole entry right after the donor's, replacing an earlier one of the same type."""
    old = re.search(pattern.format(t=new), text, re.S)
    if old:
        text = text[:old.start()] + text[old.end():]
    m = re.search(pattern.format(t=donor), text, re.S)
    if not m:
        sys.exit(f"type {donor} not found")
    return text[:m.end()] + block + text[m.end():]


LAYER_HEAD = ("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n"
              "<!-- The G1-Mods layer: the module types a modified OS adds, loaded on top of\n"
              "     {file}. Written by G1-Mods' tools/make_nme_data.py (its layer mode), from its\n"
              "     modules/ folders: change them there, not here. GPL-3.0-only. -->\n")


def layer(dst):
    """NME's layer files: each module's entries, in the registry's nme order."""
    mods = [patch_rom.Module(f) for f in patch_rom.registry()["nme"]]
    both = [entries(m) for m in mods]
    with open(os.path.join(dst, "mods-modules.xml"), "w", encoding="utf-8") as out:
        out.write(LAYER_HEAD.format(file="modules.xml") + "<ModuleDescriptions>\n<body>\n"
                  + "".join(e[0].lstrip("\n") + "\n" for e in both) + "</body>\n</ModuleDescriptions>\n")
    with open(os.path.join(dst, "mods-theme.xml"), "w", encoding="utf-8") as out:
        out.write(LAYER_HEAD.format(file="classic-theme.xml") + "<modules>\n"
                  + "".join(e[1].lstrip("\n") + "\n" for e in both) + "</modules>\n")
    print(f"written {dst}: mods-modules.xml, mods-theme.xml, modules {[editor_index(m) for m in mods]}")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--layer":
        return layer(sys.argv[2])
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1:]
    os.makedirs(dst, exist_ok=True)
    mods = open(os.path.join(src, "modules.xml"), encoding="utf-8").read()
    theme = open(os.path.join(src, "classic-theme.xml"), encoding="utf-8").read()
    added = []
    for m in patch_rom.modules("nme"):
        # a variant goes right after its frame, under the index NME knows it by
        after = m.variant[0] if m.variant else m.meta["nme_after"]
        e_mods, e_theme = entries(m)
        mods = place(mods, MODULES_ENTRY, after, editor_index(m), e_mods)
        theme = place(theme, THEME_ENTRY, after, editor_index(m), e_theme)
        added.append(editor_index(m))
    for name, text in (("modules.xml", mods), ("classic-theme.xml", theme)):   # whole or not at all: checks run side by side
        tmp = os.path.join(dst, f".{name}.{os.getpid()}")
        open(tmp, "w", encoding="utf-8").write(text)
        os.replace(tmp, os.path.join(dst, name))
    print(f"written {dst}: types {added}")


if __name__ == "__main__":
    main()
