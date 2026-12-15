#!/usr/bin/env python3
"""Morphs on our types, in G1-Emu: a parameter in a morph group follows the morph as Clavia's own do.

    tests/check_morph.py                 the rack ROM, and the 3.03b (`os =`, skipped without Roms/clavia-original)
    G1MODS_FLASH_IN=flash.bin G1MODS_BOOT_ROM=NMK-1.10-boot-rom.bin tests/check_morph.py
                                         also a flash that an update through a Key's boot ROM left (the
                                         image built from this tree: patch_rom.py all+panel on the 3.03b)
    G1MODS_MORPH_ONLY=Key ...            only the targets whose name has that word (rack, 3.03b, Key)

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
BIN = os.path.join(EMU, "build", "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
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


def main():
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    with tempfile.TemporaryDirectory() as tmp:
        rom = os.path.join(tmp, "rom.bin")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all", RACK, rom],
                       check=True, capture_output=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(XML)], check=True, capture_output=True)
        targets = [("rack 3.03", rom, {})]
        if os.path.exists(CLAVIA):
            ours = os.path.join(tmp, "os.bin")
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), "all+panel", CLAVIA, ours],
                           check=True, capture_output=True)
            targets.append(("3.03b (os =)", RACK, {"G1_OS": ours}))
        else:
            print("3.03b: skipped, no Clavia 3.03b image in Roms/clavia-original")
        if os.environ.get("G1MODS_FLASH_IN") and os.environ.get("G1MODS_BOOT_ROM"):
            targets.append(("3.03b flashed through the Key's boot ROM", os.environ["G1MODS_BOOT_ROM"],
                            {"G1_FLASH_IN": os.environ["G1MODS_FLASH_IN"], "G1_BOOTMS": "8000", "G1_BOOTREADY": "500"}))

        only = os.environ.get("G1MODS_MORPH_ONLY")      # a word of a target's name: that one alone
        for target, image, env in [t for t in targets if not only or only in t[0]]:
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
