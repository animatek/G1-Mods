#!/usr/bin/env python3
"""Runs every module's own checks on the Micro Modular, in G1-Emu's Micro model, against one image built once.

    G1_EMU_BUILD=<a G1-Emu build with the Micro model> tests/check_micro_modules.py <the Micro's `all` image> [module ...]

Each module that is on the Micro (module.json without "micro": false) has its checks (module.json "tests") run one at
a time with G1_MODEL=micro and G1_OS=<image>: the bench boots that OS on the rack ROM's boot ROM, so the ROM a check
builds is not built at all (G1MODS_PREBUILT gives it the rack ROM, nothing else). The note goes through the MIDI port
(G1_MIDINOTE=1: the Micro's OS plays no note sent as NME's keyboard message). A check's own words are its verdict; this
prints each one's exit code and its failing lines. What a check cannot hold on a Micro is said by the check's lines,
not hidden. A patch's Out 3/4 are measured as tests/micro_bench.py says (the Micro adds them into its 1 and 2: two
runs put together). G1_MICRO_RACK=<the rack's `all` image> runs the same checks on the rack instead, the same bench.
tests/check_micro.py plays the demo patches.
"""
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RACK_ROM = os.path.join(ROOT, "..", "G1-Emu", "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")


def main():
    if len(sys.argv) < 2 or not os.environ.get("G1_EMU_BUILD"):
        sys.exit(__doc__)
    image, only = os.path.abspath(sys.argv[1]), set(sys.argv[2:])
    real = os.path.join(os.environ["G1_EMU_BUILD"], "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
    rack = os.environ.get("G1_MICRO_RACK")       # an image of the rack (patch_rom.py all): the same checks on the rack
    # (both modes keep their image as out/rom-all.bin, as a check does: G1MODS_BUILD is also the build name a check
    # that builds an older tree passes on, so run one mode at a time)
    if rack:
        env = dict(os.environ, G1MODS_PREBUILT=os.path.abspath(rack), G1MODS_NOBUILD="1")
    else:
        # the four outputs as the Micro plays them, put together (tests/micro_bench.py)
        env = dict(os.environ, G1_MODEL="micro", G1_OS=image, G1_MIDINOTE="1", G1MODS_PREBUILT=os.path.abspath(RACK_ROM),
                   G1MODS_NOBUILD="1", G1_BENCH_BIN=os.path.join(HERE, "micro_bench.py"), G1_MICRO_REAL_BENCH=real)
    # the modules' descriptions once, for the checks that do not build them themselves (G1MODS_NOBUILD)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.join(ROOT, "out", "nme-data")],
                   check=True, capture_output=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", RACK_ROM,
                    os.path.join(ROOT, "out", "rom-all.bin")], check=True, capture_output=True, env=env)
    todo = []
    for f in sorted(glob.glob(os.path.join(ROOT, "modules", "*", "module.json"))):
        folder = os.path.basename(os.path.dirname(f))
        meta = json.load(open(f))
        if not meta.get("micro", True) or (only and folder not in only):
            continue
        todo += [(folder, test) for test in meta.get("tests", [])]
    logs = os.environ.get("G1_MICRO_LOGS")         # a folder: each check's whole output, <module>-<check>.log

    def one(item):
        folder, test = item
        t0 = time.time()
        run = subprocess.run([sys.executable, os.path.join(ROOT, "modules", folder, test)], capture_output=True,
                             text=True, env=env, cwd=ROOT)
        out = run.stdout + run.stderr
        if logs:
            os.makedirs(logs, exist_ok=True)
            open(os.path.join(logs, f"{folder}-{test}.log"), "w").write(out)
        bad = [l.strip() for l in out.splitlines() if any(w in l for w in ("FAIL", "WRONG", "Traceback", "Error", "HANG"))]
        print(f"{folder}/{test}: exit {run.returncode} ({time.time() - t0:.0f} s)"
              + "".join(f"\n    {l}" for l in bad[:8]), flush=True)
        return folder, test, run.returncode, bad

    # G1_MICRO_JOBS checks at once (each runs its bench runs one after the other)
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("G1_MICRO_JOBS", "1"))) as pool:
        results = list(pool.map(one, todo))
    passed = sum(1 for r in results if r[2] == 0)
    print(f"{passed} of {len(results)} checks pass on the {'rack' if rack else 'Micro'}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
