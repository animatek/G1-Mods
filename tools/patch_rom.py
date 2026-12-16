#!/usr/bin/env python3
"""Builds the new module types into a copy of the user's G1 ROM (rack OS 3.03).

    tools/patch_rom.py all ../G1-Emu/Roms/NORD-MODULAR-RACK-VER-3.03.BIN Roms/rom-all.bin
    tools/patch_rom.py flipflop,mux8 <rom> Roms/rom-mine.bin     # just these modules
    tools/patch_rom.py all <Micro updater .exe, or its extracted image> Roms/os-micro.bin   # the Micro Modular's OS
    tools/patch_rom.py all <rack 3.03b updater .exe, or its extracted image> Roms/os-303b-all.bin   # on Clavia's 3.03b
    tools/patch_rom.py all+panel <rom or 3.03b> out.bin     # and the panel functions (system/panel)
    tools/patch_rom.py --list

Each module is a folder in modules/ (its module.json, its build.py, its DSP code and its tests);
modules/registry.json gives each its type, for ever, and the order they are laid out in. An
experiment either changes DSP words in place (with the word expected there checked first) or
adds new module types: their data go into the RAM the OS leaves untouched, one registration
routine registers them all, and the registration list's last call is pointed at it. On any
other ROM it stops instead of writing. The ROM itself never enters the repo, and neither does
the result. The parts every module uses are in g1rom.py; how it all works: NOTES.md.
"""
import hashlib
import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g1rom as G  # noqa: E402  (the target, the package's place and its room change with what is brought)
import g1update  # noqa: E402
import packos  # noqa: E402
from g1rom import Build, Param, audio_type, ram_to_rom  # noqa: E402,F401

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MODULES = os.path.join(ROOT, "modules")
SYSTEM = os.path.join(ROOT, "system")


class Module:
    """A module's folder: its module.json (meta) and its build.py's build(b, type)."""

    def __init__(self, folder):
        self.folder = folder
        self.dir = os.path.join(MODULES, folder)
        self.meta = json.load(open(os.path.join(self.dir, "module.json")))
        # A frame's variant (module.json: "frame", the frame's folder, and "sub") has no type number of its
        # own in a patch: its type is the internal one (g1rom, "Escape frames"). A frame says "frame_params".
        self.variant = None
        if "frame" in self.meta:
            frames = registry()["frames"]
            ftype = next(int(t) for t, f in frames.items() if f == self.meta["frame"])
            self.variant = (ftype, self.meta["sub"])
            wide = registry().get("wide", {})
            index = sorted(int(t) for t, f in frames.items() for _ in range(wide.get(f, 1))).index(ftype)
            self.type = 128 + 32 * index + self.meta["sub"] - 1
        else:
            self.type = self.meta["type"]
        spec = importlib.util.spec_from_file_location(f"g1mod_{folder.replace('-', '_')}",
                                                      os.path.join(self.dir, "build.py"))
        self.code = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.code)

    def add(self, b):
        self.code.build(b, self.type)


def registry():
    return json.load(open(os.path.join(MODULES, "registry.json")))


def modules(order="build"):
    """Every module, in the registry's build (or nme) order; each one's type checked against it."""
    reg = registry()
    out = [Module(f) for f in reg[order]]
    frames, variants = reg.get("frames", {}), reg.get("variants", {})
    for m in out:
        if m.variant:
            assert variants[m.meta["frame"]].get(str(m.variant[1])) == m.folder, f"{m.folder}: not that frame's subtype {m.variant[1]}"
            assert m.variant[1] not in reg.get("retired", {}).get(m.meta["frame"], ()), f"{m.folder}: subtype {m.variant[1]} is not given again"
        elif "frame_params" in m.meta:
            assert frames.get(str(m.type)) == m.folder, f"{m.folder}: type {m.type} is not given to it as a frame"
        else:
            assert reg["given"].get(str(m.type)) == m.folder, f"{m.folder}: type {m.type} not given to it"
    assert sorted(m.folder for m in out) == sorted(list(reg["given"].values()) + list(frames.values())
                                                   + [f for v in variants.values() for f in v.values()])
    return out


def vca_test(b, new_type=56):
    """An audio-rate test type: Out = In * Level (the fraction (v << 16) + (v << 9))."""
    audio_type(b, new_type, "vca_test.asm", (0x7FFE00,),
               [Param("Level", 127, 0, "2002 4840 4240 2202 e181 d281 d081")])


# name: (what it shows, the new types (a callable each, given the Build), or the DSP words to
# change in place). Any comma-separated list of modules' folders is an experiment too.
EXPERIMENTS = {
    "mixer3-silent": (
        "Mixer (3): the rounding multiply-accumulate becomes clr a, so the module is mute",
        None, [(0x1493CE + 5 * 4, 0x2000A3, 0x200013)],
    ),
    "stringtest": (
        "type 56 alone, the Osc String (as it was made, before it was known to fit with the rest)",
        [lambda b: Module("osc-string").add(b)], [],
    ),
    "audiotest": (
        "an audio-rate test type 56, a VCA: Out = In * Level",
        [vca_test], [],
    ),
}


def _all():
    """Every module, or on the Micro the ones that are on it (a module's "micro": false in its module.json)."""
    mods = [m for m in modules() if G.TARGET != "micro" or m.meta.get("micro", True)]
    EXPERIMENTS["all"] = ("every module in modules/" + (" that is on the Micro" if G.TARGET == "micro" else "") + ": " +
                          ", ".join(f"{m.type} ({m.meta['name']})" for m in mods), [m.add for m in mods], [])


_all()


def system_part(folder):
    """A part of system/ (not a module type: system/panel, the panel functions), as a callable given the Build."""
    spec = importlib.util.spec_from_file_location(f"g1sys_{folder}", os.path.join(SYSTEM, folder, "build.py"))
    code = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(code)
    return code.build


class BuildError(Exception):
    """A ROM the build cannot go into: not the 3.03, or not as expected where it writes."""


def identify(src):
    """What was brought: ("rack", the 512 KB ROM) or ("micro", the Micro's 3.03b OS image). The Micro has
    no ROM to bring: its OS is Clavia's update image, which can come as it is, extracted from the updater
    (`Nord Micro Modular OS v3.03b Update.exe`), or in a .zip that holds the updater."""
    data = bytes(src)
    if data[:2] == b"PK":                                  # a zip: the updater inside it
        import io
        import zipfile
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
            names = [n for n in z.namelist() if n.lower().endswith(".exe")]
            data = z.read(names[0]) if names else b""
        except zipfile.BadZipFile:
            data = b""
        if not data:
            raise BuildError("that zip has no Clavia updater (.exe) in it")
    if data[:2] == b"MZ":                                  # an updater: its payload is the OS
        try:
            model, major, minor, image = g1update.extract_updater(data)
        except ValueError as e:
            raise BuildError(f"that program has no Clavia OS update in it ({e})")
        data = image                                       # the rack's 3.03b or the Micro's, told apart below
    if len(data) == G.ROM_SIZE and hashlib.sha256(data).hexdigest().startswith(G.ROM_SHA256):
        return "rack", data
    if len(data) == G.MICRO_OS_SIZE and hashlib.sha256(data).hexdigest().startswith(G.MICRO_OS_SHA256):
        return "micro", data
    if len(data) == G.RACK303B_OS_SIZE and hashlib.sha256(data).hexdigest().startswith(G.RACK303B_OS_SHA256):
        return "rack303b", data
    raise BuildError("not the rack OS 3.03 ROM, the rack's 3.03b OS, nor the Micro Modular's 3.03b OS "
                     "(Clavia's updater, or the image)")


def new_build(rom, types):
    """A Build with these types (callables given the Build) added to it, the frames and the aliases with them."""
    # escape frames: on when a frame or a variant is among the modules built (g1rom, "Escape frames")
    mods = [a.__self__ for a in types if isinstance(getattr(a, "__self__", None), Module)]
    if any(m.variant or "frame_params" in m.meta for m in mods):
        reg = registry()
        params = {f: json.load(open(os.path.join(MODULES, f, "module.json")))["frame_params"] for f in reg["frames"].values()}
        G.set_frames([(int(t), params[f]) for t, f in reg["frames"].items() for _ in range(reg.get("wide", {}).get(f, 1))])
    else:
        G.set_frames(None)
    # the frames' type table: below the panel functions' variations, or without them at the top of the free RAM
    G.set_table(any(getattr(a, "__module__", "") == "g1sys_panel" for a in types))
    b = Build(rom)
    for add in types:
        add(b)
    b.aliases = {}          # an alias's internal type: the module's folder
    if G.FRAMES:
        # aliases (registry.json): modules with a type of their own that are a frame's variants as well
        built = {m.folder: m for m in mods}
        for f, subs in registry().get("aliases", {}).items():
            if f in built:
                for s, folder in sorted(subs.items(), key=lambda kv: int(kv[0])):
                    if folder in built:
                        t = G.variant_type(built[f].type, int(s))
                        b.alias(built[folder].type, t)
                        b.aliases[t] = folder
    return b


def patch(src, types, in_place=()):
    """What was brought (identify) with these types (callables given the Build) and in-place words; the new
    ROM as bytes (for the Micro, a ROM-shaped buffer holding its OS: g1update.from_rom turns it into the image).
    What the command line and the web builder (web/) both call."""
    target, data = identify(src)
    G.set_target(target)
    if target != "rack":
        # Put where the rack ROM keeps its OS, so every address below works as it does for the rack.
        rom = bytearray(b"\xff" * G.ROM_SIZE)
        rom[ram_to_rom(0x100000):ram_to_rom(0x100000) + len(data)] = data
    else:
        rom = bytearray(data)
    if types:
        in_place = list(in_place) + [G.VERSION_MARK]   # an OS with modules says so (3.09)
    for addr, old, new in in_place:
        o = ram_to_rom(addr)
        if rom[o:o + 4] != old.to_bytes(4, "big"):
            raise BuildError(f"unexpected word at ${addr:06X}: {rom[o:o + 4].hex()}")
        rom[o:o + 4] = new.to_bytes(4, "big")
    if types:
        b = new_build(bytes(rom), types)
        blocks, (addr, old, new), installable = b.finish()
        for at, data in blocks:
            o = ram_to_rom(at)
            if rom[o:o + len(data)] != b"\xff" * len(data):
                raise BuildError(f"${at:06X} is not free in this ROM")
            rom[o:o + len(data)] = data
        o = ram_to_rom(addr)
        if rom[o:o + 4] != old:
            raise BuildError(f"unexpected hook at ${addr:06X}: {rom[o:o + 4].hex()}")
        rom[o:o + 4] = new
        for addr, old, new in b.edits:          # the frames' own changes to the OS
            o = ram_to_rom(addr)
            if rom[o:o + len(old)] != old:
                raise BuildError(f"unexpected bytes at ${addr:06X}: {rom[o:o + len(old)].hex()}")
            rom[o:o + len(new)] = new
        for addr, old, new in b.patches():      # the OS's calls a module takes over
            o = ram_to_rom(addr)
            if rom[o - 2:o] != b"\x4e\xb9" or rom[o:o + 4] != old:
                raise BuildError(f"unexpected call at ${addr - 2:06X}: {rom[o - 2:o + 4].hex()}")
            rom[o:o + 4] = new
        if b.stored:    # the OS packed (tools/packos.py), the package and the modules' data after it in the flash
            start, o = ram_to_rom(0x100000), ram_to_rom(G.STAGE)
            (boot_at, boot), = blocks
            # (the knobs' LEDs as a bar while it unpacks: the rack's; the Micro has none)
            flash = packos.compose(bytes(rom[start:o]), b.stored, after=(boot_at, boot), leds=G.HELLO and target != "micro")
            rom[start:] = flash + b"\xff" * (len(rom) - start - len(flash))
            data = sum(len(d) for _, d in b.flash_blocks)
            pkg = b.stored[0][0]
            print(f"new types {b.types}: the OS packed (room for it to ${pkg:06X}); "
                  f"the package {b.at - G.RUN} bytes at ${pkg:06X}, copied to ${G.RUN:06X}; "
                  + (f"{data} bytes of data left in the flash from ${G.DATA_FLASH:06X}" if target != "micro" else
                     "nothing left in the flash"))
            return bytes(rom)
        packed = installable and blocks[0][0] in (G.STAGE, G.SECTOR6) and len(blocks[0][1]) < b.at - G.RUN
        six = installable and blocks[0][0] == G.SECTOR6
        where = (f"stored at ${blocks[0][0]:06X}{' packed, ' + str(len(blocks[0][1])) + ' bytes' if packed else ''}"
                 + (": in the flash's sector 6, an OS update that erases it too (g1update.py build)" if six else
                    ": fits an OS update") if installable else
                 f"too big for an OS update ({G.ROOM} bytes): G1-Emu only")
        print(f"new types {b.types}, {b.at - G.RUN} bytes, {where}, run at ${G.RUN:06X}")
    return bytes(rom)


def main():
    # G1MODS_PREBUILT=<image>: that file is the output, nothing is built (a module's check run against one image built
    # once: the Micro's checks give the rack ROM here, as the boot ROM for G1_OS)
    if os.environ.get("G1MODS_PREBUILT") and len(sys.argv) == 4:
        import shutil
        tmp = f"{sys.argv[3]}.{os.getpid()}.tmp"      # (checks run side by side copy to the same place)
        shutil.copyfile(os.environ["G1MODS_PREBUILT"], tmp)
        os.replace(tmp, sys.argv[3])
        print(f"G1MODS_PREBUILT: {os.environ['G1MODS_PREBUILT']} as {sys.argv[3]}, nothing built")
        return
    if sys.argv[1:] == ["--list"]:
        for name, (what, _, _) in EXPERIMENTS.items():
            print(f"{name}: {what}")
        return
    micro = "--micro" in sys.argv         # optional: says that what is brought must be the Micro's
    if micro:
        sys.argv.remove("--micro")
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    name, src, dst = sys.argv[1:]
    panel = name == "panel" or name.endswith("+panel")   # the panel functions (system/panel), on top
    name = "" if name == "panel" else name.removesuffix("+panel")
    brought = open(src, "rb").read()
    try:
        target = identify(brought)[0]
    except BuildError as e:
        sys.exit(str(e))
    if micro and target != "micro":
        sys.exit("--micro, but what was brought is the rack's ROM")
    G.set_target(target)                  # "all" is every module that is on this target
    _all()
    if panel and target == "micro":
        sys.exit("the panel functions are not on the Micro yet")
    if not name:
        EXPERIMENTS[name] = ("", [], [])
    elif name not in EXPERIMENTS:
        mods = {m.folder: m for m in modules()}
        if any(n not in mods for n in name.split(",")):
            sys.exit(f"no experiment or module '{name}' (--list)")
        EXPERIMENTS[name] = (name, [mods[n].add for n in name.split(",")], [])
    try:
        types, in_place = EXPERIMENTS[name][1:]
        rom = patch(brought, list(types) + ([system_part("panel")] if panel else []), in_place)
    except BuildError as e:
        sys.exit(str(e))
    if target != "rack":
        try:
            rom = g1update.from_rom(rom)     # the OS image (the 3.03b's or the Micro's), the modules in it
        except SystemExit as e:
            sys.exit(str(e))
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    open(dst + ".tmp", "wb").write(rom)
    os.replace(dst + ".tmp", dst)   # never a half-written ROM for an emulator starting meanwhile
    print(f"{'+'.join(n for n in (name, 'panel' if panel else '') if n)}: written {dst}")


if __name__ == "__main__":
    main()
