#!/usr/bin/env python3
"""A patch with a type the running OS does not have is refused, and the next patch is taken.

    tests/check_unknown_type.py

A build does not hold every type there is: a rack, Key or Micro build may be made of fewer modules than the
patches its owner keeps (and the Micro's left out Note Out, Ctrl Send and KnobCV until 2026-12-17). NME offers every module to a synth that
says 3.09, so it can send such a patch. What the OS must do is what Clavia's own OS does with a type it lacks:
answer the packet with error 5 ("Stream execute error"), slot unchanged, and take the next patch as usual.

Each case uploads modules/ctrl-send/ctrlsend-lfo.pch (an LFO and a Ctrl Send, type 122) to slot A, then
the same patch without the Ctrl Send (an LFOA alone, stock), in one boot (g1patchtest's G1_BEFORE):

- Clavia's plain Micro OS and plain rack ROM (the reference; neither has type 122): error 5, then the stock patch
  taken;
- a Micro build and a rack build without Ctrl Send (patch_rom.py flipflop, built here): the same;
- our Micro image and a rack build with it (G1_MICRO_IMAGE, G1_RACK_IMAGE, or patch_rom.py all built here): the
  Ctrl Send patch taken (it is the absence that is refused, not the patch).

"Taken" is the OS's ACK with a pid; "refused" is its answer 7E 05 and no pid. G1_EMU_BUILD picks the bench (it must
have G1-Emu's Micro model); G1_MODULES_XML the modules' descriptions (default out/nme-data/modules.xml, from
tools/make_nme_data.py). Measured 2026-12-16 (R25, when the Micro's all had no Ctrl Send): as above; the "every later upload rejected" seen
in NME after the error was its status line, which keeps the last error (the next patch fetched back from the synth
was the one sent).
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EMU = os.path.join(ROOT, "..", "G1-Emu")
MICRO_OS = os.path.join(EMU, "Roms", "Micro", "micro-os.bin")
RACK_ROM = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
BUILD = os.environ.get("G1_EMU_BUILD", os.path.join(EMU, "build"))
PATCHTEST = os.path.join(BUILD, "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
ABSENT = os.path.join(ROOT, "modules", "ctrl-send", "ctrlsend-lfo.pch")    # type 122


def stock_patch(path):
    """The same patch without its Ctrl Send (module 2, its cable, parameters and name): an LFOA, stock only."""
    keep = [l for l in open(ABSENT).read().split("\n")
            if not (l.startswith("2 122 ") or l == "0 2 0 0 1 1 1 " or l == "2 CCOut")]
    text = "\n".join(keep).replace("[CableDump]\n1 \n[/CableDump]", "[CableDump]\n0 \n[/CableDump]")
    open(path, "w").write(text)
    return path


def upload_pair(rom, env, xml, good):
    """(the absent-type patch's pid, whether the OS answered it with error 5, the stock patch's pid)."""
    run = subprocess.run([PATCHTEST, rom, good, "--seconds", "1"], capture_output=True, text=True,
                         env=dict(os.environ, **dict(env, G1_MODULES_XML=xml, G1_BEFORE=ABSENT, G1_VERBOSE="1")))
    out = run.stdout
    before = re.search(r'^before: .*; pid=(-?\d+)', out, re.M)
    after = re.search(r'^patch .* uploaded in \d+ packets; pid=(-?\d+)', out, re.M)
    first = out[:before.start()] if before else ""
    error5 = bool(re.search(r"-> f0 33 5\w 06 \w\w 7e 05", first))
    return (int(before.group(1)) if before else None, error5, int(after.group(1)) if after else None)


def main():
    for f in (MICRO_OS, RACK_ROM, PATCHTEST):
        if not os.path.exists(f):
            print(f"missing {f}: skipped")
            return
    fails = 0
    with tempfile.TemporaryDirectory() as tmp:
        xml = os.environ.get("G1_MODULES_XML") or os.path.join(ROOT, "out", "nme-data", "modules.xml")
        if not os.path.exists(xml):
            print(f"no NME data at {xml} (tools/make_nme_data.py, or G1_MODULES_XML): skipped")
            return
        good = stock_patch(os.path.join(tmp, "lfo.pch"))
        micro = os.environ.get("G1_MICRO_IMAGE")
        if not micro:
            micro = os.path.join(tmp, "os-micro.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "--micro", "all",
                            MICRO_OS, micro], check=True, capture_output=True)
        rack_all = os.environ.get("G1_RACK_IMAGE")
        if not rack_all:
            rack_all = os.path.join(tmp, "rack-all.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", RACK_ROM,
                            rack_all], check=True, capture_output=True)
        micro_few = os.path.join(tmp, "micro-flipflop.bin")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "--micro", "flipflop",
                        MICRO_OS, micro_few], check=True, capture_output=True)
        rack_few = os.path.join(tmp, "rack-flipflop.bin")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "flipflop", RACK_ROM,
                        rack_few], check=True, capture_output=True)
        boot = {"G1_BOOTMS": os.environ.get("G1_BOOTMS", "8000")}    # a packed OS starts late
        micro_env = lambda img: dict(boot, G1_MODEL="micro", G1_OS=img)
        cases = (("Clavia's Micro OS", RACK_ROM, micro_env(MICRO_OS), False),
                 ("a Micro build without Ctrl Send", RACK_ROM, micro_env(micro_few), False),
                 ("our Micro image, with Ctrl Send", RACK_ROM, micro_env(micro), True),
                 ("Clavia's rack ROM", RACK_ROM, boot, False),
                 ("a rack build without Ctrl Send", rack_few, boot, False),
                 ("a rack build with Ctrl Send", rack_all, boot, True))
        for name, rom, env, has in cases:
            pid1, error5, pid2 = upload_pair(rom, env, xml, good)
            first_ok = (pid1 is not None and pid1 >= 0) if has else (pid1 == -1 and error5)
            ok = first_ok and pid2 is not None and pid2 >= 0
            fails += not ok
            what = "taken" if has else "refused with error 5"
            print(f"{'ok  ' if ok else 'FAIL'} {name}: Ctrl Send patch pid={pid1} error5={error5} (should be {what}),"
                  f" then the stock patch pid={pid2}")
    print("FAILED" if fails else "all ok")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
