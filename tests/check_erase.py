#!/usr/bin/env python3
"""A module's data left in the flash (G1MODS_PACKOS=data) and the patch store's erase, in G1-Emu.

    tests/check_erase.py

Needs a g1patchtest whose flash can take its time (G1_FLASH_ERASE_MS, G1_FLASH_CHIP, a "w" step
in G1_PREPRESS): without it the test says so and leaves everything out, since an erase that ends
at once shows nothing.

The store is filled with dead pages, so that the next store has to make room: it erases a sector,
writes, and erases another, which the OS starts and leaves running. While an erase runs the chip
gives its status to every read. modules/frame8/both.pch is stored from the panel (Store, Store);
then, with an erase of 3 s, on the AMD's command set and on the Intel's:
- loaded from the bank 4 s later, while the second erase runs;
- its second variant asked for from the editor 12 s later, long after the erase has ended (the
  Intel keeps giving its status until it is told to read the array, which nothing does).
Each with the store as Clavia has it (G1MODS_ERASE_WAITS=0), where the fault has to show (reads of
$300020-$35FFFF answered with the status, and the patch not playing as it should: if it does not
show, the bench is not testing anything; with G1MODS_PARAMS=shared the OS itself stops there, its
parameter tables being in the flash too, and nothing is recorded), and with the 13 calls pointed at the
erase that waits,
where both outputs have to be as with no store at all and no such read may happen.
Exit code 0 when all hold.
"""
import os
import re
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
ROM = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
PATCH = os.path.join(ROOT, "modules", "frame8", "both.pch")
SUB = "5 1 2 \n"        # module 5's subtype in both.pch
STORE = "0.6,0.6"


def main():
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True, capture_output=True)
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(rom, patch, *extra, **env):
            wav = os.path.join(tmp, "f.wav")
            if os.path.exists(wav):
                os.remove(wav)
            out = subprocess.run([BIN, rom, patch, "--note", "60", "--seconds", "1", "--wav", wav, *extra],
                                 env=dict(os.environ, G1_MODULES_XML=xml, G1_BOOTMS="4000", **env),
                                 capture_output=True, text=True, timeout=900).stdout
            # a bench with G1_HANGCHECK ends the run where a real G1's CPU would stop: no recording at all.
            # With G1MODS_PARAMS=shared the store as Clavia has it does that (the parameter tables read as
            # the chip's status), which is its fault showing; for the erase that waits it is a failure.
            hang = re.search(r"^HANG .*", out, re.M)
            if hang:
                return 0.0, 0.0, None, hang.group(0)
            w = wave.open(wav)
            n, ch = w.getnframes(), w.getnchannels()
            raw = w.readframes(n)
            a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
            # no frame at all: the OS stopped (a routine's address read from the flash as the chip's status)
            peak = lambda c: max((abs(v) for v in a[c::ch][n // 2:]), default=0.0)
            m = re.search(r"FLASH: (\d+) sectors erased, (\d+) bytes programmed, \d+ reads answered with the chip's status, (\d+) of them", out)
            return peak(0), peak(1), tuple(int(x) for x in m.groups()) if m else None, None

        live = os.path.join(tmp, "live.pch")
        text = open(PATCH).read()
        assert SUB in text
        open(live, "w").write(text.replace(SUB, "5 1 0 \n"))
        roms, flashes = {}, {}
        for name, waits in (("as Clavia's", "0"), ("waiting", "1")):
            roms[name] = os.path.join(tmp, f"rom{waits}.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", ROM, roms[name]],
                           env=dict(os.environ, G1MODS_PACKOS="data", G1MODS_ERASE_WAITS=waits), check=True, capture_output=True)
        first = os.path.join(tmp, "first.bin")
        l0, r0, flash, hang = play(roms["waiting"], PATCH, G1_FLASH_OUT=first, G1_FLASH_ERASE_MS="0")
        assert not hang, hang
        if flash is None:
            print("left out: this g1patchtest's flash erases at once (no G1_FLASH_ERASE_MS)")
            return
        _, r1, _, hang = play(roms["waiting"], live, "--custom-at", "0.05:1:5:2", G1_FLASH_ERASE_MS="0")
        assert not hang, hang
        for name, rom in roms.items():      # each OS with a store whose sectors 7-14 are dead pages, 15 free
            f = bytearray(open(first, "rb").read())
            f[0x20:0x70000] = open(rom, "rb").read()[0xC800:0xC800 + 0x70000 - 0x20]
            for o in range(7 * 0x10000, 15 * 0x10000, 128):
                if f[o:o + 2] == b"\xff\xff":
                    f[o:o + 4] = bytes([0, 1, 0, 0])        # an id, and word 1 programmed to 0: deleted
            flashes[name] = os.path.join(tmp, f"flash-{len(flashes)}.bin")
            open(flashes[name], "wb").write(f)
        near = lambda a, b: b and abs(a / b - 1) < 0.01
        for chip in ("amd", "intel"):
            for what, patch, keys, extra, ref in (
                    ("loaded from the bank 4 s after the store", PATCH, STORE + ",w4000,d1,1.3,1.3", (), r0),
                    ("the variant asked for 12 s after the store", live, STORE + ",w12000", ("--custom-at", "0.05:1:5:2"), r1)):
                res = {}
                for name in roms:
                    res[name] = play(roms[name], patch, *extra, G1_FLASH_IN=flashes[name], G1_FLASH_CHIP=chip,
                                     G1_FLASH_ERASE_MS="3000", G1_PREPRESS=keys)
                (lc, rc, fc, hc), (lw, rw, fw, hw) = res["as Clavia's"], res["waiting"]
                # the AMD reads its contents again by itself once the erase has ended: nothing to show 12 s later
                expected = not (chip == "amd" and "12 s" in what)
                if hc:
                    report(f"{chip}, {what}, the store as Clavia has it", expected,
                           f"the OS stopped: {hc} (the fault, as it has to show)")
                else:
                    shown = fc[2] > 0 and not (near(lc, l0) and near(rc, ref))
                    report(f"{chip}, {what}, the store as Clavia has it", shown == expected and fc[0] == 2,
                           f"{fc[0]} sectors erased, {fc[2]} reads of $300020-$35FFFF given the status, peaks {lc:.4f} and {rc:.4f}"
                           f" ({'the fault, as it has to show' if shown else 'no fault' + ('' if expected else ', as this chip reads again by itself')})")
                if hw:
                    report(f"{chip}, {what}, the erase waiting", False, f"the OS stopped: {hw}")
                else:
                    report(f"{chip}, {what}, the erase waiting", fw[2] == 0 and fw[0] == 2 and near(lw, l0) and near(rw, ref),
                           f"{fw[0]} sectors erased, {fw[2]} such reads, peaks {lw:.4f} and {rw:.4f} (with no store: {l0:.4f}, {ref:.4f})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
