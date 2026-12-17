#!/usr/bin/env python3
"""Checks the modules built into the Micro Modular's OS, in G1-Emu's Micro model.

    tests/check_micro.py

Builds the Micro's OS image with every module that is on the Micro (patch_rom.py --micro all), boots it in
g1boot's Micro model and reads the RAM after boot, then plays every module's example patch in g1patchtest:

- every type the build says it made has an entry in the type table (moved, $1E5000, as on the rack: a build with
  escape frames) that is not the plain OS's, its internal types (frame variants, 128-255) one each, and none of the
  others changed;
- the OS says 3.09 (the move.b #9 at the translated address is in the loaded OS);
- every example patch of a module that is on the Micro is taken by the OS and sounds as on the rack: the same
  patch in the rack build (the same modules, patch_rom.py all); the Micro's Out 1 carries the rack's Out 1 and 3,
  its Out 2 the rack's 2 and 4 (as_on_rack), and at least one of them sounds (G1-Emu gives the Micro no Out 3/4,
  G1-Emu's #83);
- the image fits what an update erases, and a module with "micro": false is not in it;
- after each patch (G1_RAMDUMP) the RAM the build lays out is as it should be: the package at MICRO_RUN byte for byte
  what the flash holds but in readx.s's cache, the type table as after the boot, and the free RAM around them
  ($17DD76 to the package, its end to the table, $1E8000-$1EFEE4) untouched.

G1_MICRO_IMAGE / G1_RACK_IMAGE: images built already (patch_rom.py all, the Micro's and the rack ROM's) instead of
building them here: one image for every run (they must be this tree's).

The bench must have G1-Emu's Micro model (G1_MODEL=micro, G1_OS in g1boot; upstream main since 2026-10-29):
one that lacks it boots the rack's OS whatever it is told, so the plain Micro OS is booted first and has to say
3.03 at the Micro's version address, or the check stops (FAILED). G1_EMU_BUILD=<build dir> picks the bench
(default G1-Emu/build next to G1-Mods).

It needs the Micro's 3.03b OS image (G1-Emu/Roms/Micro/micro-os.bin, from Clavia's updater with
G1-Emu/Roms/Micro/extract-os.py) and says so, and stops without failing, when it is not there.
"""
import concurrent.futures
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EMU = os.path.join(ROOT, "..", "G1-Emu")
MICRO_OS = os.path.join(EMU, "Roms", "Micro", "micro-os.bin")
RACK_ROM = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
BUILD = os.environ.get("G1_EMU_BUILD", os.path.join(EMU, "build"))
BOOT = os.path.join(BUILD, "tools", "g1boot")
PATCHTEST = os.path.join(BUILD, "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
TABLE = 0x17C09C - 0x100000     # the Micro's type table in RAM (the rack's is at $1C3B00)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.environ["G1MODS_TARGET"] = "micro"
import g1rom  # noqa: E402
import patch_rom  # noqa: E402
VERSION = 0x10486E - 0x100000


def entries(ram, at=TABLE, n=128):
    return [ram[at + t * 0x30:at + (t + 1) * 0x30] for t in range(n)]


def ram_ok(ram, booted, image, package_len):
    """What is wrong with the RAM after a patch (an empty list when nothing is): see the docstring."""
    run, table = g1rom.MICRO_RUN - 0x100000, g1rom.TABLE_AT_TOP - 0x100000
    pkg = image[g1rom.MICRO_PKG_FLASH - 0x300020:g1rom.MICRO_PKG_FLASH - 0x300020 + package_len]
    cache = pkg.find(READX)
    # the polls' state, at the end of each (Note Out's, Ctrl Send's, KnobCV's), is theirs to write
    kept = [(cache, cache + len(READX_FULL))] if cache >= 0 else []
    for tail, state in POLLS:
        at = pkg.find(tail)
        if at >= 0:
            kept.append((at + len(tail), at + len(tail) + state))
    gate = pkg.find(GATE)       # the polls' gate (g1rom's _poll_gate): the tick it last let them run, at its end
    if gate >= 0:
        kept.append((gate - 10 + 36, gate - 10 + 40))
    bad = []
    changed = [i for i in range(package_len) if ram[run + i] != pkg[i] and not any(lo <= i < hi for lo, hi in kept)]
    if changed:
        bad.append(f"the package changed at ${0x100000 + run + changed[0]:06X} ({len(changed)} bytes)")
    if ram[table:table + 256 * 0x30] != booted[table:table + 256 * 0x30]:
        bad.append("the type table changed")
    for lo, hi in ((0x17DD76, g1rom.MICRO_RUN), (g1rom.MICRO_RUN + package_len, g1rom.TABLE_AT_TOP), (0x1E8000, 0x1EFEE5)):
        if any(ram[lo - 0x100000:hi - 0x100000]):
            bad.append(f"${lo:06X}-${hi:06X} written")
    return bad


READX_FULL = g1rom.relocate_code(open(os.path.join(ROOT, "tools", "readx.m68k"), "rb").read())


def poll_state(source):
    """The size of a poll's state (its .s: state: .fill S_ENTRIES+MAX*E_SIZE at the end)."""
    equ = dict(re.findall(r"^\s+\.equ\s+(\w+),\s+(\w+)", open(source).read(), re.M))
    return int(equ["S_ENTRIES"], 0) + int(equ["MAX"], 0) * int(equ["E_SIZE"], 0)


# Each poll as the Micro's package holds it: the last 32 bytes of its code (no OS address there), then its state
POLLS = []
for _folder, _name in (("note-out", "noteout"), ("ctrl-send", "ctrlsend"), ("knobcv", "knobcv")):
    _src = os.path.join(ROOT, "modules", _folder, f"{_name}_poll.s")
    _code = g1rom.relocate_code(open(os.path.join(ROOT, "modules", _folder, f"{_name}_poll-micro.m68k"), "rb").read())
    _state = poll_state(_src)
    POLLS.append((_code[len(_code) - _state - 32:len(_code) - _state], _state))   # the code's last 32 bytes
GATE = bytes.fromhex("2200 9290 0c81") + g1rom.POLL_TICKS.to_bytes(4, "big")
READX = READX_FULL[:64]


def boot(os_image, dump):
    subprocess.run([BOOT, RACK_ROM, "600"], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODEL="micro", G1_OS=os_image, G1_RAMDUMP=dump))
    return open(dump, "rb").read()


SILENCE = -100.0       # dBFS: below this an output is silent


def play(rom, pch, env, xml):
    """Each of the four outputs' (peak dBFS, Hz), None for silence, of a patch played 4 s with a note, whether the
    OS took it, a HANG line if the bench's G1_HANGCHECK saw one, and the set of messages its MIDI OUT sent."""
    run = subprocess.run([PATCHTEST, rom, pch, "--note", "60", "--seconds", "4"], capture_output=True, text=True,
                         env=dict(os.environ, G1_MODULES_XML=xml, **env))
    out = run.stdout
    hang = next((l for l in (out + run.stderr).splitlines() if "HANG" in l), None)
    took = ("uploaded in" in out and "pid=-1" not in out and not hang
            and not any(w in out.lower() for w in ("reject", "unfinished", "error", "not confirmed")))
    if env.get("G1_MODEL") == "micro":     # the OS that answered is ours on a Micro: 3.09, and the IAm's last byte 02
        took &= bool(re.search(r"IAm -> f0 33 00 06 \w\w 03 09 (\w\w ){3}02 f7", out))   # (the rack's says 01)
    m = re.search(r"^MIDI OUT: \d+ bytes(.*)$", out, re.M)
    b = [int(x, 16) for x in m[1].split() if x != "..."] if m else []
    midi = {tuple(b[i:i + 3]) for i in range(0, len(b) - len(b) % 3, 3)}
    outs = []
    for n in (1, 2, 3, 4):
        m = re.search(rf"output {n}: (silence|peak\s+(-?[\d.]+) dBFS.*?~([\d.]+) Hz)", out)
        outs.append((float(m.group(2)), float(m.group(3))) if m and m.group(2) and float(m.group(2)) >= SILENCE else None)
    return took, outs, hang, midi


def as_on_rack(micro, rack):
    """The Micro's Out 1 (2) against the rack's Out 1 and 3 (2 and 4): the Micro's OS sends a patch's Out 3/4 to its
    one stereo pair too (counter8.pch: the rack's Out 3, 48 Hz, and 4, 2 Hz, are the Micro's 1 and 2). Silent where
    both are; else a peak from 1 dB under the louder one to 1 dB over both summed, and when only one sounds, its
    frequency within 10 % (seq5-ctrlseq.pch: the rack's Out 2, 48 Hz, and 4, 9 Hz, are the Micro's Out 2 at their
    summed peak, 6 dB over each)."""
    if rack[0] is None and rack[1] is None:
        return micro is None
    if micro is None:
        return False
    top = max((r for r in rack if r), key=lambda r: r[0])
    summed = 20 * math.log10(sum(10 ** (r[0] / 20) for r in rack if r))
    alone = sum(1 for r in rack if r) == 1
    return top[0] - 1 <= micro[0] <= summed + 1 and (not alone or abs(micro[1] - top[1]) <= 0.1 * max(top[1], 1))


def samples(wav, channels=(0,)):
    w = wave.open(wav)
    n, ch, sw = w.getnframes(), w.getnchannels(), w.getsampwidth()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + sw], "little", signed=True) / 2 ** (8 * sw - 1) for i in range(0, len(raw), sw)]
    return [sum(a[i + c] for c in channels) for i in range(0, len(a) - ch + 1, ch)]


def pitches(y, win=24000):
    """Per quarter second, a recording's zero crossings as Hz: what a patch plays over time."""
    return [sum(1 for i in range(s + 1, s + win) if y[i - 1] < 0 <= y[i]) * 96000 / win for s in range(0, len(y) - win, win)]


def loudness(y, win=24000):
    """Per quarter second, the RMS in dB."""
    return [10 * math.log10(sum(v * v for v in y[s:s + win]) / win + 1e-30) for s in range(0, len(y) - win, win)]


def shifted(micro, rack, seconds=8):
    """For a patch whose 4 s measure differs: what each plays over time, the Micro's and the rack's (Out 1 + 3 there),
    at the best time shift of the two (whole quarter seconds, up to half the recording): the share of quarter seconds
    within 5 % (or 2 Hz) of each other, and the shift. The phase of anything that runs from the OS's start (a packed OS
    starts later than a plain one: quant.pch's 2 Hz LFO is the same sequence, a quarter of its cycle on) moves a
    recording's start, never what it plays."""
    a, b = pitches(samples(micro)), pitches(samples(rack, (0, 2)))
    best = (0, 0)
    for lag in range(-len(a) // 2, len(a) // 2 + 1):
        pairs = [(a[i], b[i + lag]) for i in range(len(a)) if 0 <= i + lag < len(b)]
        share = sum(1 for x, y in pairs if abs(x - y) <= max(2, 0.05 * max(x, y))) / max(len(pairs), 1)
        best = max(best, (share, lag), key=lambda t: (t[0], -abs(t[1])))
    return best


def same_loudness(micro, rack):
    """A patch driven by noise (circles.pch: a Noise burst into Circles) plays other zero crossings each time it is
    played, the noise being another; what it must keep is its loudness over time. The share of the quarter seconds
    where either is above -60 dB (a resonator's residual after the burst, -64 to -73 dB, is another each time on
    either) whose RMS is within 1.5 dB of the other's, and how many such quarter seconds."""
    a, b = loudness(samples(micro)), loudness(samples(rack, (0, 2)))
    loud = [(x, y) for x, y in zip(a, b) if max(x, y) > -60]
    return sum(1 for x, y in loud if abs(x - y) <= 1.5) / max(len(loud), 1), len(loud)


def main():
    if not os.path.exists(MICRO_OS):
        print(f"no Micro OS image at {MICRO_OS}: skipped (extract it from Clavia's Micro updater)")
        return
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        image = os.environ.get("G1_MICRO_IMAGE") or os.path.join(tmp, "os-micro.bin")
        rack = os.environ.get("G1_RACK_IMAGE") or os.path.join(tmp, "rack.bin")   # the same modules for the rack
        if not os.environ.get("G1_MICRO_IMAGE"):
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "--micro", "all",
                            MICRO_OS, image], check=True, capture_output=True, text=True)
        if not os.environ.get("G1_RACK_IMAGE"):
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", RACK_ROM, rack],
                           check=True, capture_output=True)
        # what the build has: every module on the Micro, its type (a frame variant's internal one) and the package
        patch_rom._all()
        mods = [m for m in patch_rom.modules() if m.meta.get("micro", True)]
        made = sorted(m.type for m in mods)
        left_out = sorted(m.folder for m in patch_rom.modules() if not m.meta.get("micro", True))
        size = os.path.getsize(image)
        print(f"image {size} bytes, types {made}")
        ok &= size <= 0x60000 - 0x20

        plain = boot(MICRO_OS, os.path.join(tmp, "plain.ram"))
        if plain[VERSION:VERSION + 6].hex() != "157c00030008":
            print(f"the bench {BOOT} did not boot the Micro's OS (no 3.03 at its version address): it has no Micro "
                  "model; give one that has (G1_EMU_BUILD=<G1-Emu build dir>)\nFAILED")
            sys.exit(1)
        built = boot(image, os.path.join(tmp, "built.ram"))
        a, b = entries(plain), entries(built, g1rom.TABLE_AT_TOP - 0x100000, 256)
        changed = [t for t in range(256) if (a[t] if t < 128 else bytes(0x30)) != b[t]]
        good = changed == made
        ok &= good
        print(f"type table (moved): changed {changed}: {'ok' if good else 'WRONG, expected ' + str(made)}")
        built_left = sorted(m.type for m in patch_rom.modules() if m.folder in left_out and m.type in changed)
        ok &= not built_left
        print(f"left out {left_out}: {'not in the build: ok' if not built_left else 'IN THE BUILD: WRONG ' + str(built_left)}")
        mark = built[VERSION:VERSION + 6].hex() == "157c00090008"
        ok &= mark
        print(f"version in the loaded OS: {'3.09 ok' if mark else 'WRONG'}")
        # the package's length: what the bootstrap copies (lea the flash's,a0 / lea MICRO_RUN,a1 / move.l #length,d0),
        # in the packed image's tail
        img = open(image, "rb").read()
        copy = bytes.fromhex(f"41f9{g1rom.MICRO_PKG_FLASH:08x}43f9{g1rom.MICRO_RUN:08x}203c")
        assert img.count(copy) == 1, "no bootstrap of the Micro's layout in the image"
        at = img.index(copy) + len(copy)
        package_len = int.from_bytes(img[at:at + 4], "big")
        bad = ram_ok(built, built, img, package_len)
        ok &= not bad
        print(f"RAM after the boot (package {package_len} bytes at ${g1rom.MICRO_RUN:06X}): {'ok' if not bad else 'WRONG: ' + '; '.join(bad)}")

        # the bench writes a patch as NME does, from module descriptions: without ours it would leave our modules'
        # parameters out (mux8.pch was silent on the rack too)
        xml = os.path.join(tmp, "nme-data", "modules.xml")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True, capture_output=True)
        on_micro = {m.folder for m in mods}
        only = os.environ.get("G1_MICRO_ONLY")      # a comma-separated list of module folders: only their patches
        pchs = [p for p in sorted(glob.glob(os.path.join(ROOT, "modules", "*", "*.pch")))
                if os.path.basename(os.path.dirname(p)) in on_micro
                and (not only or os.path.basename(os.path.dirname(p)) in only.split(","))]
        # the note through the MIDI port on channel 1 (G1_MIDINOTE), on both: the Micro's OS, Clavia's own too, plays no
        # note sent as NME's keyboard message on the PC Port (an OscA on the Keyboard stays at E4, the patch's note)
        runs = ([(p, RACK_ROM, {"G1_MODEL": "micro", "G1_OS": image, "G1_MIDINOTE": "1",
                                "G1_RAMDUMP": os.path.join(tmp, f"p{i}.ram")}) for i, p in enumerate(pchs)]
                + [(p, rack, {"G1_MIDINOTE": "1"}) for p in pchs])
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            res = list(pool.map(lambda r: play(r[1], r[0], r[2], xml), runs))
        db = lambda v: "silence" if v is None else f"{v[0]:.1f} dB {v[1]:g} Hz"
        for i, pch in enumerate(pchs):
            (took, mo, hang, mmidi), (rtook, ro, rhang, rmidi) = res[i], res[len(pchs) + i]
            # a patch that only sends MIDI (Note Out's, Ctrl Send's) says it there: the same messages as the rack's
            # (how many in 4 s depends on when the patch starts, which the packed OS puts later)
            loud = mo[0] is not None or mo[1] is not None or bool(mmidi)
            # the same kinds of message on the same channels (a CC's value or a note follows an LFO's phase)
            same = (as_on_rack(mo[0], (ro[0], ro[2])) and as_on_rack(mo[1], (ro[1], ro[3]))
                    and {m[0] for m in mmidi} == {m[0] for m in rmidi})
            dump = os.path.join(tmp, f"p{i}.ram")
            rbad = ram_ok(open(dump, "rb").read(), built, img, package_len) if os.path.exists(dump) else ["no RAM dump"]
            note = ""
            if took and rtook and loud and not same:
                # the 4 s measure differs: what each plays over 8 s, at the best shift (shifted())
                wm, wr = os.path.join(tmp, f"m{i}.wav"), os.path.join(tmp, f"r{i}.wav")
                for rom, env, w in ((RACK_ROM, {"G1_MODEL": "micro", "G1_OS": image}, wm), (rack, {}, wr)):
                    subprocess.run([PATCHTEST, rom, pch, "--note", "60", "--seconds", "8", "--wav", w], capture_output=True,
                                   env=dict(os.environ, G1_MODULES_XML=xml, G1_MIDINOTE="1", **env))
                share, lag = shifted(wm, wr)
                lshare, nloud = same_loudness(wm, wr)
                same = share >= 0.8 or (lshare >= 0.9 and nloud >= 4)
                note = (f" (the 4 s measure differs; over 8 s the pitch of {share:.0%} of quarter seconds as on the rack, "
                        f"{lag / 4:+g} s on; the loudness of {lshare:.0%} of {nloud} loud ones)")
            good = took and rtook and loud and same and not rbad
            ok &= good
            why = (" " + hang if hang else " NOT TAKEN" if not (took and rtook) else " SILENT (says nothing)" if not loud
                   else " NOT AS ON THE RACK" if not same else " RAM: " + "; ".join(rbad) if rbad else "") + note
            print(f"{os.path.relpath(pch, os.path.join(ROOT, 'modules'))}: {'ok' if good else 'WRONG:'}{why}"
                  f"\n    Micro 1/2: {db(mo[0])} | {db(mo[1])}\n    rack 1-4:  {' | '.join(db(v) for v in ro)}")
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
