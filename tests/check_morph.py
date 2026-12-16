#!/usr/bin/env python3
"""Morphs on our types, in G1-Emu: a parameter in a morph group follows the morph as Clavia's own do.

    tests/check_morph.py                 the rack ROM, and the 3.03b (`os =`, skipped without Roms/clavia-original)
    G1_MICRO_IMAGE=os-micro.bin ...       and the Micro Modular's (its `all` image, built once; G1_EMU_BUILD with the Micro model)
    G1MODS_FLASH_IN=flash.bin G1MODS_BOOT_ROM=NMK-1.10-boot-rom.bin tests/check_morph.py
                                         also a flash that an update through a Key's boot ROM left (the
                                         image built from this tree: patch_rom.py all+panel on the 3.03b)
    G1MODS_MORPH_ONLY=Key ...            only the targets whose name has that word (rack, 3.03b, Key)
    G1MODS_MORPH_ALL=1 ...               every parameter of every module in modules/registry.json, by the
                                         words the 68k sends to the DSP (below, 'G1MODS_MORPH_ALL')

Two patches, every morph on group 0 (range as below, group 0 on panel Knob 1), each parameter on one of
the four outputs:
- control: a Constant's value (Clavia's, the reference), Slope's Level (frame8, control rate), Lucy's Fill
  (frame16; Steps 32, x16), Level's Amount (type 42, its own number: a 68k law of ours, no frame); range 127,
  the morph at 64.
- audio: Wave's Pitch (frame8, audio rate, a ratio law; range +12), Wave's Bank (a routine that sends a row
  of words; range +1), the Scale Quantizer's Scale (type 125, a table parameter; range +1), an OscA's coarse
  pitch (Clavia's; range +12); the morph at 127. The keyboard plays C4.
- oscillators: a TZFM's Pitch (range +12); a PLL's Rate from 0 (range +127: at 0 it holds E4, the slave on
  it, an OscSlvE, plays 329.6 Hz; at 127 it locks to its In, an OscA at 138.6 Hz; measured between crossings,
  not by their count, and not compared when the morph is taken off: back at Rate 0 it holds the pitch it found);
  an OscB's coarse pitch (Clavia's; range +12); the morph at 127.
Each patch is played: as it is (the base); with the morph moved by the editor (the $40 message NME sends,
section 2) and, again, with the parameters set by hand to what the morph's law gives there (base +
(m * (2 range + 2)) >> 8, held at the parameter's maximum): the two must sound the same, and not as the
base; with the morph's value in the patch (as a patch loads); with Knob 1 swept (each moves off the base,
and no 68k hang); and with the morph moved and then every assignment taken off (the editor's MorphAssignment,
morph 4): each back at its base (needs the bench's G1_PREPRESS "e" step; skipped without it).
Until 2026-12-15 a type of ours had its donor's morph law (+$10): ClkDiv's gave 0 at every position for
any parameter but the first, the Mixer (3)'s its level curve's DSP words: only the two of Clavia's followed.
Exit code 0 when all hold.
"""
import os
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
RACK = os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN")
CLAVIA = os.path.join(ROOT, "Roms", "clavia-original", "clavia-3.03b-os.bin")
XML = os.path.join(ROOT, "out", "nme-data", "modules.xml")
FS = 96000
FROM, TO = 1.0, 2.0          # the measured window, seconds; every change is at 0.3


def block(tag, rows):
    return f"[{tag}]\n1 \n" + "".join(r + "\n" for r in rows) + f"[/{tag}]\n[{tag}]\n0 \n[/{tag}]\n"


class Patch:
    """modules [(index, type, x, y, params, subtype or None, name)], cables [(to, input, from, output)], morphs
    [(module, param, range, maximum)] on group 0; the four outputs read by `measure` [(name, kind)]."""

    def __init__(self, modules, cables, morphs, measure, note):
        self.modules, self.cables, self.morphs, self.measure, self.note = modules, cables, morphs, measure, note

    def text(self, morph0=0, morphs=True, values=None):
        values = values or {}
        params = []
        for i, t, _, _, ps, _, _ in self.modules:
            ps = [values.get((i, k), v) for k, v in enumerate(ps)]
            params.append(f"{i} {t} {len(ps)} " + " ".join(map(str, ps)) + " ")
        return ("[Header]\nVersion=Nord Modular patch 3.0\n0 127 0 127 2 0 0 1 4000 2 1 1 0 0 0 0 1 1 1 1 1 1 1 \n[/Header]\n"
                + block("ModuleDump", [f"{i} {t} {x} {y} " for i, t, x, y, _, _, _ in self.modules])
                + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n"
                + block("CableDump", [f"0 {a} {b} 0 {c} {d} 1 " for a, b, c, d in self.cables])
                + block("ParameterDump", params)
                + f"[MorphMapDump]\n{morph0} 0 0 0 \n"
                + ("".join(f"1 {m} {p} 0 {r} " for m, p, r, _ in self.morphs) + "\n" if morphs else "")
                + "[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
                + "[KnobMapDump]\n2 1 0 0 \n[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n"
                + block("CustomDump", [f"{i} 1 {s} " for i, _, _, _, _, s, _ in self.modules if s is not None])
                + block("NameDump", [f"{i} {n}" for i, _, _, _, _, _, n in self.modules]))

    def law(self, m):
        """{(module, param): the value the morph's law gives at m} ($115602, the OS's)."""
        out = {}
        for mod, p, r, maximum in self.morphs:
            base = next(ps[p] for i, _, _, _, ps, _, _ in self.modules if i == mod)
            r = min(r, maximum - base)
            out[mod, p] = base + ((m * (2 * r + 2)) >> 8)
        return out


LUCY = [16, 0, 64, 0, 0, 31, 0, 0, 127, 0] + [0] * 6        # x16, Gate, 32 steps, Fill 0
CONTROL = Patch(
    [(1, 43, 0, 0, [0, 0], None, "Const"), (2, 109, 0, 3, [0, 0, 64, 2, 0, 0, 0, 0], 40, "Slope"),
     (3, 116, 0, 8, LUCY, 3, "Lucy"), (4, 42, 0, 14, [0, 0, 0, 127], None, "Level"),
     (5, 43, 0, 18, [127, 0], None, "ConstA"), (6, 3, 10, 0, [127], None, "Out"), (7, 68, 10, 6, [64, 1], None, "Clock")],
    [(6, 0, 1, 0), (6, 1, 2, 0), (6, 2, 3, 0), (6, 3, 4, 0), (3, 0, 7, 0), (4, 0, 5, 0)],
    [(1, 0, 127, 127), (2, 4, 127, 127), (3, 6, 127, 32), (4, 1, 127, 127)],
    [("Constant's value (Clavia's)", "mean"), ("Slope's Level (frame8, control)", "peak"),
     ("Lucy's Fill (frame16)", "edges"), ("Level's Amount (type 42)", "mean")], note=-1)
AUDIO = Patch(
    [(1, 97, 0, 0, [64, 64, 64, 0, 0], None, "Master"), (2, 109, 0, 3, [64, 64, 0, 0, 0, 100, 0, 0], 36, "WaveA"),
     (3, 109, 0, 9, [64, 64, 0, 0, 0, 100, 0, 0], 36, "WaveB"), (4, 125, 0, 15, [0, 0, 4], None, "Quant"),
     (5, 43, 0, 19, [68, 0], None, "F#"), (6, 7, 6, 0, [64, 64, 64, 64, 0, 0, 0, 0, 0, 0], None, "OscA"),
     (7, 3, 12, 0, [127], None, "Out")],
    [(2, 0, 1, 0), (3, 0, 1, 0), (4, 0, 5, 0), (7, 0, 2, 0), (7, 1, 3, 0), (7, 2, 4, 0), (7, 3, 6, 0)],
    [(2, 0, 12, 127), (3, 6, 1, 15), (4, 1, 1, 15), (6, 0, 12, 127)],
    [("Wave's Pitch (frame8, audio, ratio law)", "hz"), ("Wave's Bank (a row of words)", "shape"),
     ("the Scale Quantizer's Scale (type 125, a table)", "mean"), ("OscA's pitch (Clavia's)", "hz")], note=60)
OSC = Patch(
    [(1, 97, 0, 0, [64, 64, 64, 0, 0], None, "Master"), (2, 109, 0, 3, [64, 64, 0, 0, 0, 0, 0, 0], 2, "TZFM"),
     (3, 109, 0, 8, [0, 0, 0, 0, 0, 0, 0, 0], 41, "PLL"), (4, 13, 0, 11, [64, 64, 0, 0], None, "OscSlvE"),
     (5, 7, 6, 0, [53, 64, 64, 64, 0, 0, 0, 0, 0, 0], None, "OscA"), (6, 7, 6, 6, [64, 64, 64, 64, 0, 0, 0, 0, 0, 0], None, "OscB"),
     (7, 3, 12, 0, [127], None, "Out")],
    [(2, 0, 1, 0), (3, 0, 5, 0), (4, 0, 3, 0), (7, 0, 2, 0), (7, 1, 4, 0), (7, 2, 6, 0)],
    [(2, 0, 12, 127), (3, 0, 127, 127), (6, 0, 12, 127)],
    [("TZFM's Pitch (frame8, audio, a ratio law)", "hz"), ("the PLL's Rate (frame8, audio; an OscSlvE on its Mst)", "held"),
     ("OscB's pitch (Clavia's)", "hz")], note=60)
CASES = ((CONTROL, 64), (AUDIO, 127), (OSC, 127))


def measure(x, kind):
    s = x[int(FROM * FS):int(TO * FS)]
    if kind == "mean":
        return sum(s) / len(s)
    if kind == "peak":
        return max(s)
    if kind == "edges":
        top = max(s)
        return sum(1 for i in range(1, len(s)) if s[i] > top / 2 >= s[i - 1]) if top > 0.01 else 0
    if kind == "hz":
        return sum(1 for i in range(1, len(s)) if s[i] > 0 >= s[i - 1]) / (TO - FROM)
    if kind in ("pitch", "held"):     # hz between the first and the last rising crossing, not counted in whole crossings
        t = [i - 1 + s[i - 1] / (s[i - 1] - s[i]) for i in range(1, len(s)) if s[i - 1] < 0 <= s[i]]
        return FS * (len(t) - 1) / (t[-1] - t[0]) if len(t) > 1 else 0.0
    return (sum(abs(v) for v in s) / len(s), max(s))          # shape: its mean level and its peak


def same(kind, a, b):
    if kind == "edges":
        return abs(a - b) <= 1
    if kind == "shape":
        return all(abs(p - q) <= 0.005 * max(abs(q), 1e-3) for p, q in zip(a, b))
    return abs(a - b) <= 0.005 * max(abs(b), 0.01)


# ---- G1MODS_MORPH_ALL=1: every parameter of every module of ours and Javier's, by the words the 68k sends ----
#
# The measured outputs above need a reading made for each parameter. For all of them the measure is what the
# module is given: every word the 68k writes to a DSP after the patch is in (G1_HPTRACE, the host port's
# accesses, read as the kernel's commands: read_writes), and for an address one run writes and the other
# does not, the word the run left there (G1_DUMP). A parameter's value reaches its module only as such
# words (through our routine or Clavia's), and a word the DSP keeps for itself (a phase, a noise register,
# the kernel's buffers) is never written, so the comparison is free of the module's own motion. The morph is
# right when its words are the words the same values give when set by hand. Each patch (the modules of
# registry.json, frames' variants included and the bare frames not, packed by their NME load with at most
# 25 morph assignments, all on group 0; each parameter from its default, or 0 when the default is its
# maximum, with the range up to its maximum) is played:
#   base                       as it is, and without its morphs (the hand's runs have none)
#   by hand lo/hi              every parameter set at 0.3 s to what the law gives at the morph's 48/127
#   by hand lo/hi, later, odd  the same values reached another way: first the other position's at 0.3 s and
#                              these at 0.4 s; these at 0.3 s and one of them again at 0.35 s: a word that
#                              differs between the three is not a parameter's alone and is left out
#   the morph moved lo/hi      the editor's morph message at 0.3 s
#   coded                      ten runs that set by hand a parameter's top value or leave it at its base
#                              by the bits of its number and their complement: a word that moved in
#                              exactly one parameter's runs is that parameter's, so a word is named by the
#                              parameter it belongs to, and a parameter none is found for is reported as
#                              not seen (its value moves no DSP word, or only together with another's)
# A module is ok when every word the morph left at lo and at hi is as by hand.
#   G1MODS_MORPH_PATCHES=1,6   only those patches;  G1MODS_MORPH_CODED=word  the coded runs on those targets
#   G1MODS_MORPH_JOBS=2        bench processes at once;  G1MODS_MORPH_SHOW=n  words shown of a failure

ALL_LO, ALL_HI = 48, 127
ALL_SECONDS = 0.8
ALL_LIMIT = 25                  # morph assignments in a patch
ALL_LOAD = {"cycles": 90, "x-mem": 95, "y-mem": 95, "prog-mem": 95, "zero-page": 95, "dyn-mem": 95}


def all_modules():
    """[(name, author, type, subtype or None, padded count, [(index, name, default, maximum)], load, height)]"""
    import json
    import re
    reg = json.load(open(os.path.join(ROOT, "modules", "registry.json")))
    frames = {name: int(t) for t, name in reg["frames"].items()}
    given = {name: int(t) for t, name in reg["given"].items()}

    def xml_params(name):
        text = open(os.path.join(ROOT, "modules", name, "nme-modules.xml")).read()
        out = []
        for tag in re.findall(r"<parameter [^>]*>", text):
            a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
            if a.get("class") == "parameter":
                out.append((int(a["index"]), a["name"], int(a.get("defaultValue", 0)), int(a.get("maxValue", 127))))
        load = {k: float(v) for k, v in re.findall(r'<attribute name="([\w-]+)" type="double" value="([\d.]+)"', text)}
        h = re.search(r'<attribute name="height" type="integer" value="(\d+)"', text)
        return sorted(out), load, int(h.group(1)) if h else 4

    out = []
    for name in reg["build"]:
        if name in frames:
            continue                                   # the bare carriers
        info = json.load(open(os.path.join(ROOT, "modules", name, "module.json")))
        params, load, height = xml_params(name)
        if info.get("frame"):
            t, sub, count = frames[info["frame"]], info["sub"], len(xml_params(info["frame"])[0])
        else:
            t, sub, count = given[name], None, len(params)
        out.append((name, info.get("author", "?"), t, sub, count, params, load, height))
    return out


def all_patches(mods):
    """Modules packed into patches: [[(module record, [its parameter indexes in this patch])]]."""
    patches, cur, n, load = [], [], 0, dict.fromkeys(ALL_LOAD, 0.0)
    for m in mods:
        params, mload = m[5], m[6]
        if not params:
            continue
        chunks = [params[i:i + ALL_LIMIT] for i in range(0, len(params), ALL_LIMIT)]
        for ch in chunks:
            fits = n + len(ch) <= ALL_LIMIT and all(load[k] + mload.get(k, 0) <= ALL_LOAD[k] for k in ALL_LOAD)
            if cur and not fits:
                patches.append(cur)
                cur, n, load = [], 0, dict.fromkeys(ALL_LOAD, 0.0)
            cur.append((m, [p[0] for p in ch]))
            n += len(ch)
            for k in ALL_LOAD:
                load[k] += mload.get(k, 0)
    if cur:
        patches.append(cur)
    return patches


def all_patch(entries):
    """(Patch, [(module index, record, parameter, base, range, maximum)])"""
    modules, morphs, y = [], [], 0
    for i, (m, which) in enumerate(entries, 1):
        name, _, t, sub, count, params, _, height = m
        values = [0] * count
        for idx, _, default, maximum in params:
            values[idx] = default
        for idx, pname, default, maximum in params:
            if idx in which:
                base = default if default < maximum else 0
                values[idx] = base
                morphs.append((i, m, idx, base, maximum - base, maximum))
        modules.append((i, t, 0, y, values, sub, name[:16]))
        y += height + 1
    return Patch(modules, [], [(i, p, r, mx) for i, _, p, _, r, mx in morphs], [], note=60), morphs


def read_dump(d):
    """X, Y and P of every DSP at the end of the run: {(area, DSP k * 4096 + address): word}."""
    words = {}
    for k in range(8):
        for area in "xyp":
            f = os.path.join(d, f"dsp{k}_{area}.hex")
            if os.path.exists(f):
                for a, v in enumerate(open(f).read().split()):
                    words[area, k * 4096 + a] = int(v, 16)
    return words


def read_writes(f):
    """The 68k's writes to the DSPs after the first event (G1_HPTRACE): {(area, DSP k * 4096 + address): the
    last word written}. The word is TXH (the low byte of the write at +4) and TXM:TXL (+6); the kernel's
    host commands (docs/os-internals.md, 'Linker'): $BF sets the address (r0) from it, $B2/$B3/$B4 write
    it to X/Y/P:(r0)+, $B5/$B6/$B7 the same without the increment; the rest read or start things."""
    tx, addr, mem = {}, {}, {}
    area = {0xB2: ("x", 1), 0xB3: ("y", 1), 0xB4: ("p", 1), 0xB5: ("x", 0), 0xB6: ("y", 0), 0xB7: ("p", 0)}
    for ln in open(f):
        rw, d, reg, v = ln.split()[:4]
        if rw != "w":
            continue
        d, reg, v = int(d), int(reg), int(v, 16)
        hi, lo = tx.get(d, (0, 0))
        if reg == 4:
            tx[d] = (v & 0xFF, lo)
        elif reg == 6:
            tx[d] = (hi, v & 0xFFFF)
        elif reg == 1:
            if v == 0xBF:
                addr[d] = (hi << 16 | lo) & 0xFFF
            elif v in area:
                mem[area[v][0], d * 4096 + addr[d]] = hi << 16 | lo
                addr[d] = (addr[d] + area[v][1]) & 0xFFF
    return mem


def morph_all(targets, tmp):
    import concurrent.futures
    import shutil
    import threading
    import time
    t0 = time.time()
    mods = all_modules()
    patches = all_patches(mods)
    if os.environ.get("G1MODS_MORPH_PATCHES"):            # "1,6": only those patches (counted from 1)
        keep = {int(v) for v in os.environ["G1MODS_MORPH_PATCHES"].split(",")}
        patches = [p for k, p in enumerate(patches, 1) if k in keep]
        mods = [m for m in mods if any(m is e for p in patches for e, _ in p)]
    coded = os.environ.get("G1MODS_MORPH_CODED", "all")        # the targets the coded runs are made on ("all", or a word)
    nparams = sum(len(m[5]) for m in mods)
    print(f"{len(mods)} modules, {nparams} parameters, in {len(patches)} patches")
    counter = iter(range(1 << 30))
    lock = threading.Lock()
    verdicts = {}                                       # (target, module) -> [lines]
    ok_all = True

    def run(target, image, env, text, args):
        with lock:
            k = next(counter)
        d = os.path.join(tmp, f"r{k}")
        os.makedirs(d)
        pch = os.path.join(d, "m.pch")
        open(pch, "w").write(text)
        hp = os.path.join(d, "hp.txt")
        e = dict(os.environ, G1_MODULES_XML=XML, G1_DUMP=d, G1_HPTRACE=hp, **env)
        e.pop("G1_HPTRACE_BOOT", None)
        e.setdefault("G1_BOOTMS", "4000")
        r = subprocess.run(["nice", "-n", "19", BIN, image, pch, "--note", "60", "--seconds", str(ALL_SECONDS), *args],
                           env=e, capture_output=True, text=True, errors="replace", timeout=900)
        out = r.stdout + r.stderr
        words = read_dump(d)
        writes = read_writes(hp) if os.path.exists(hp) else {}
        shutil.rmtree(d)
        hang = next((ln for ln in out.splitlines() if ln.startswith("HANG")), None)
        bad = hang or (None if words else f"no DSP dump (exit {r.returncode})")
        return (words, writes), bad

    for target, image, env in targets:
        jobs = {}
        with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("G1MODS_MORPH_JOBS", "2"))) as pool:
            for pi, entries in enumerate(patches):
                patch, morphs = all_patch(entries)
                lo, hi = patch.law(ALL_LO), patch.law(ALL_HI)
                hand = lambda vals, at: [a for (mod, p), v in vals.items() for a in ("--param-at", f"{at}:1:{mod}:{p}:{v}")]
                runs = {"base": (patch.text(), []),
                        "base plain": (patch.text(morphs=False), []),
                        "hand lo": (patch.text(morphs=False), hand(lo, 0.3)),
                        "hand lo later": (patch.text(morphs=False), hand(hi, 0.3) + hand(lo, 0.4)),
                        "hand lo odd": (patch.text(morphs=False), hand(lo, 0.3) + hand(dict([next(iter(lo.items()))]), 0.35)),
                        "morph lo": (patch.text(), ["--param-at", f"0.3:2:1:0:{ALL_LO}"]),
                        "hand hi": (patch.text(morphs=False), hand(hi, 0.3)),
                        "hand hi later": (patch.text(morphs=False), hand(lo, 0.3) + hand(hi, 0.4)),
                        "hand hi odd": (patch.text(morphs=False), hand(hi, 0.3) + hand(dict([next(iter(hi.items()))]), 0.35)),
                        "morph hi": (patch.text(), ["--param-at", f"0.3:2:1:0:{ALL_HI}"])}
                if coded == "all" or coded in target:
                    for bit in range(5):
                        for c in (0, 1):
                            sel = {(mod, p): v for j, ((mod, p), v) in enumerate(hi.items()) if ((j + 1) >> bit & 1) != c}
                            runs[f"code {bit} {c}"] = (patch.text(morphs=False), hand(sel, 0.3))
                for name, (text, args) in runs.items():
                    jobs[pi, name] = pool.submit(run, target, image, env, text, args)
        print(f"{target}: {len(jobs)} runs, {time.time() - t0:.0f} s since the start")
        for pi, entries in enumerate(patches):
            patch, morphs = all_patch(entries)
            res = {name: jobs[key].result() for key in jobs if key[0] == pi for name in [key[1]]}
            bad = [f"{n}: {b}" for n, (_, b) in res.items() if b]
            mods_here = [m for m, _ in entries]
            if bad:
                for m in mods_here:
                    verdicts.setdefault((target, m[0]), []).append("WRONG: the bench run failed: " + "; ".join(bad[:3]))
                ok_all = False
                continue
            dump = {n: r[0][0] for n, r in res.items()}
            wr = {n: r[0][1] for n, r in res.items()}
            base = dump["base plain"]
            # what the module got from the 68k: the last word written to each X address after the patch was
            # in, else what the load left there (the end's dump: DSP state words are never written, so only
            # an address one run writes and the other does not reads the dump)
            val = lambda n, a: wr[n].get(a, dump[n][a])
            # an address whose word differs between ways of setting the same values (other times, other
            # messages before) is not a parameter's: left out
            timed = {a for pos in ("lo", "hi") for var in ("later", "odd")
                     for a in set(wr[f"hand {pos}"]) | set(wr[f"hand {pos} {var}"])
                     if val(f"hand {pos}", a) != val(f"hand {pos} {var}", a)}
            keys = list(patch.law(ALL_HI))                     # [(module index, parameter)] in code order
            names = {(i, idx): f"{m[0]}.{pname}" for i, (m, _) in enumerate(entries, 1) for idx, pname, _, _ in m[5]}
            owners = {}                                         # address -> the parameters its moves fit
            if "code 0 0" in wr:
                for a in set().union(*(wr[f"code {bit} {c}"] for bit in range(5) for c in (0, 1))) - timed:
                    d = {(bit, c): val(f"code {bit} {c}", a) != base[a] for bit in range(5) for c in (0, 1)}
                    if not any(d.values()):
                        continue
                    # each parameter that moves the word moves it in the runs its bits select; a word of one
                    # parameter moves in exactly its runs, a word of several in the union of theirs
                    fits = [k for j, k in enumerate(keys) if all(d[bit, 1 - ((j + 1) >> bit & 1)] for bit in range(5))]
                    union = {(bit, c) for j, k in enumerate(keys) if k in fits for bit in range(5) for c in (0, 1)
                             if ((j + 1) >> bit & 1) != c}
                    owners[a] = fits if fits and union == {x for x, v in d.items() if v} else []
            own = {k: [a for a, f in owners.items() if f == [k]] for k in keys}
            shared = {k: [a for a, f in owners.items() if k in f and len(f) > 1] for k in keys}
            wrong = {}                                          # parameter or None -> [(position, address, base, hand, morph)]
            for pos in ("lo", "hi"):
                for a in sorted((set(wr[f"hand {pos}"]) | set(wr[f"morph {pos}"])) - timed):
                    h, m_ = val(f"hand {pos}", a), val(f"morph {pos}", a)
                    if h == m_:
                        continue
                    for k in owners.get(a) or [None]:
                        wrong.setdefault(k, []).append((pos, a, base[a], h, m_))
            moved = sum(1 for a in set(wr["hand hi"]) - timed if val("hand hi", a) != base[a])
            at = lambda a: f"DSP{a[1] // 4096} {a[0].upper()}:${a[1] % 4096:03x}"
            law_lo, law_hi = patch.law(ALL_LO), patch.law(ALL_HI)
            for i, (m, which) in enumerate(entries, 1):
                lines = []
                for idx in which:
                    k = (i, idx)
                    tag = f"{names[k].split('.', 1)[1]} (p{idx}, {law_lo[k]}/{law_hi[k]})"
                    if wrong.get(k):
                        pos, a, b, h, m_ = wrong[k][0]
                        how = "the morph left the base" if m_ == b else "the morph gave another value"
                        alone = "its own" if owners.get(a) == [k] else "shared with " + ", ".join(names[q] for q in owners[a] if q != k)
                        lines.append(f"WRONG {tag}: {len(wrong[k])} words differ ({alone}), first {pos} {at(a)}: "
                                     f"morph ${m_:06x}, by hand ${h:06x}, base ${b:06x}: {how}")
                    elif "code 0 0" in wr and not own[k] and not shared[k]:
                        lines.append(f"not seen: {tag}: no DSP word moves with it alone")
                    elif "code 0 0" in wr and not own[k]:
                        lines.append(f"seen only in words shared with others: {tag}")
                verdicts.setdefault((target, m[0]), []).extend(lines)
            if None in wrong:
                ok_all = False
                where = ", ".join(f"{pos} {at(a)} morph ${m_:06x} hand ${h:06x} base ${b:06x}" for pos, a, b, h, m_ in wrong[None][:int(os.environ.get("G1MODS_MORPH_SHOW", "4"))])
                verdicts.setdefault((target, None), []).append(
                    f"WRONG in patch {patches.index(entries) + 1} ({', '.join(m[0] for m, _ in entries)}): {len(wrong[None])} "
                    f"words no parameter's moves explain differ (without the coded runs no word is named): {where}")
            print(f"  patch {patches.index(entries) + 1}: {', '.join(m[0] for m, _ in entries)}: {len(morphs)} parameters, "
                  f"{moved} words moved by hand, {len(owners)} named, {len(timed)} timed left out, "
                  f"{sum(len(v) for v in wrong.values())} differ")

    print()
    for target, _, _ in targets:
        for m in mods:
            name, author = m[0], m[1]
            if not m[5]:
                print(f"{target}: {name} ({author}): no parameters")
                continue
            lines = verdicts.get((target, name), ["WRONG: not run"])
            wrongs = [ln for ln in lines if ln.startswith("WRONG")]
            ok_all &= not wrongs
            head = "WRONG" if wrongs else "ok"
            print(f"{target}: {name} ({author}, {len(m[5])} parameters): {head}")
            for ln in lines:
                print(f"    {ln}")
        for ln in verdicts.get((target, None), []):
            print(f"{target}: {ln}")
    print(f"{time.time() - t0:.0f} s")
    return ok_all


def main():
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    only = os.environ.get("G1MODS_MORPH_ONLY")      # a word of a target's name: that one alone (only it is built)
    wanted = lambda name: not only or only in name
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(XML)], check=True, capture_output=True)
        targets = []
        if wanted("rack 3.03"):
            rom = os.path.join(tmp, "rom.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", RACK, rom],
                           check=True, capture_output=True)
            targets.append(("rack 3.03", rom, {}))
        if not wanted("3.03b (os =)"):
            pass
        elif os.path.exists(CLAVIA):
            ours = os.path.join(tmp, "os.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all+panel", CLAVIA, ours],
                           check=True, capture_output=True)
            targets.append(("3.03b (os =)", RACK, {"G1_OS": ours}))
        else:
            print("3.03b: skipped, no Clavia 3.03b image in Roms/clavia-original")
        # G1_MICRO_IMAGE=<the Micro's `all` image, built once>: the Micro Modular too, in G1-Emu's Micro model (the bench
        # from G1_EMU_BUILD must have it), its note through the MIDI port (G1_MIDINOTE: its OS ignores the PC Port's)
        if os.environ.get("G1_MICRO_IMAGE") and wanted("micro"):
            targets.append(("micro", RACK, {"G1_MODEL": "micro", "G1_OS": os.environ["G1_MICRO_IMAGE"], "G1_MIDINOTE": "1",
                                            "G1_BOOTMS": os.environ.get("G1_BOOTMS", "8000")}))
        if os.environ.get("G1MODS_FLASH_IN") and os.environ.get("G1MODS_BOOT_ROM"):
            targets.append(("3.03b flashed through the Key's boot ROM", os.environ["G1MODS_BOOT_ROM"],
                            {"G1_FLASH_IN": os.environ["G1MODS_FLASH_IN"], "G1_BOOTMS": "8000", "G1_BOOTREADY": "500"}))
        targets = [t for t in targets if wanted(t[0])]
        if os.environ.get("G1MODS_MORPH_ALL"):
            ok = morph_all(targets, tmp)
            print("OK" if ok else "FAILED")
            sys.exit(0 if ok else 1)
        for target, image, env in targets:
            for patch, m in CASES:
                def play(text, *args, prepress=None):
                    pch, wav = os.path.join(tmp, "m.pch"), os.path.join(tmp, "m.wav")
                    open(pch, "w").write(text)
                    if os.path.exists(wav):
                        os.remove(wav)
                    e = dict(os.environ, G1_MODULES_XML=XML, **env)
                    e.setdefault("G1_BOOTMS", "4000")
                    e.pop("G1_PREPRESS", None)
                    if prepress:
                        e["G1_PREPRESS"] = prepress
                    note = ["--note", str(patch.note)]
                    r = subprocess.run([BIN, image, pch, "--wav", wav, *note, "--seconds", str(TO), *args], env=e,
                                       capture_output=True, text=True, errors="replace", timeout=900)
                    out = r.stdout + r.stderr
                    hang = next((ln for ln in out.splitlines() if ln.startswith("HANG")), None)
                    if not os.path.exists(wav):
                        return None, hang or f"no recording (exit {r.returncode})", out
                    w = wave.open(wav)
                    n, c = w.getnframes(), w.getnchannels()
                    raw = w.readframes(n)
                    x = [[int.from_bytes(raw[i + 3 * k:i + 3 * k + 3], "little", signed=True) / 2 ** 23
                          for i in range(0, len(raw), 3 * c)] for k in range(4)]
                    return [measure(x[k], kind) for k, (_, kind) in enumerate(patch.measure)], hang, out

                law = patch.law(m)
                move = ["--param-at", f"0.3:2:1:0:{m}"]
                runs = {"base": play(patch.text()),
                        "by hand": play(patch.text(morphs=False), *[a for (mod, p), v in law.items()
                                                                    for a in ("--param-at", f"0.3:1:{mod}:{p}:{v}")]),
                        "the morph moved": play(patch.text(), *move),
                        "the morph in the patch": play(patch.text(morph0=m)),
                        "Knob 1 swept": play(patch.text(), "--knob-at", "0.3:1")}
                off = ",".join(f"e5c:6403{mod:02x}{p:02x}040000" for mod, p, _, _ in patch.morphs)
                runs["at the morph, then taken off"] = play(patch.text(morph0=m), prepress=off)
                if "not understood" in runs["at the morph, then taken off"][2]:
                    del runs["at the morph, then taken off"]
                    print(f"{target}: taking a morph off skipped (this bench has no G1_PREPRESS 'e' step)")
                for name, (got, hang, _) in runs.items():
                    report(f"{target}, {name}: no hang", got is not None and not hang, hang or "played to the end")
                if any(got is None for got, _, _ in runs.values()):
                    continue
                base, hand = runs["base"][0], runs["by hand"][0]
                fmt = lambda v: "(" + ", ".join(f"{q:.4f}" for q in v) + ")" if isinstance(v, tuple) else f"{v:.4f}"
                for k, (what, kind) in enumerate(patch.measure):
                    report(f"{target}, {what}: by hand differs from the base", not same(kind, hand[k], base[k]),
                           f"{fmt(hand[k])} against {fmt(base[k])}")
                    for name in ("the morph moved", "the morph in the patch"):
                        got = runs[name][0][k]
                        report(f"{target}, {what}, {name} to {m}: as by hand", same(kind, got, hand[k]),
                               f"{fmt(got)} ({fmt(hand[k])} by hand)")
                    got = runs["Knob 1 swept"][0][k]
                    report(f"{target}, {what}, Knob 1 swept: off the base", not same(kind, got, base[k]),
                           f"{fmt(got)} (base {fmt(base[k])})")
                    if "at the morph, then taken off" in runs and kind == "held":
                        print(f"{target}, {what}, the morph taken off: not compared (Rate 0 holds the pitch the morph's Rate found)")
                    elif "at the morph, then taken off" in runs:
                        got = runs["at the morph, then taken off"][0][k]
                        report(f"{target}, {what}, the morph taken off: the base again", same(kind, got, base[k]),
                               f"{fmt(got)} (base {fmt(base[k])})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
