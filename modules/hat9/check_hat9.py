#!/usr/bin/env python3
"""Checks Hat9 (frame8's variant 29) in G1-Emu with the G1-Mods ROM.

    modules/hat9/check_hat9.py

hat9.pch without its velocity cable (and, for the closed hi-hat, without the Keyboard's gate into
Open): a note at 0.1 s strikes it. The module plays its bank as pulses, and nothing in it is
left to chance, so each case is compared sample by sample with the same player written here in
the DSP's own arithmetic, from the first sample that sounds: every sample's sign has to be the
model's (the bank's bits, as they lie in the module's Y data, in order, its loop's words again
and again), and its size the
model's by one factor for the whole case, within 0.5 % and 3 steps of the output (the output's
values come in steps of 32 of the 24 bits). That factor is the way out of the synth, the same
for every module: half (6 dB down) by the output module's 127 of 128, about 0.495.
Any bank: two bits and no loop (as made before 2026-12-14) or three or four bits with a loop;
G1MODS_HAT9_BANK=path checks another than this folder's.
- The closed and the open recording with the patch's knobs, each to its end, and silence after.
- Tune 110 (faster and shorter) and 62 (an octave down); Decay 40 and Open 40 (cut short by the
  envelope of ours); Bright 0 (a pulse of one sample) and 127 (held); Level 64.
- The Accent input: a Constant at 127 with the knob at 127 and at 0.
- No note: nothing comes out.
Exit code 0 when all hold.
"""
import json
import os
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
FS = 96000
BASE = "1 109 8 86 127 127 20 100 100 0 0 "     # Hat9's line in hat9.pch's ParameterDump
ONE = 1 << 23
W = lambda v: round(v * ONE)
mpy = lambda a, b: a * b * 2
top = lambda acc: max(-ONE, min(ONE - 1, acc >> 24))
hz = lambda v: 20.6017 * 2 ** (v / 24)
GAIN = {2: 0.5, 3: 0.586, 4: 0.67}               # build.py's: a bank's levels by its bits


def model(bank, n, tune, decay, opened_knob, bright, accent, level, opened=False, accent_in=0.0):
    """hat9.asm, turn by turn, from the turn after the one that sets a strike's recording up; n samples of the
    module's output."""
    seg = bank["open" if opened else "closed"]
    bits = bank.get("bits", 2)
    words, levels = seg["words"], [round(v * GAIN[bits]) for v in seg["levels"]]
    play, loop = seg.get("play", len(words)), seg.get("loop", 0)
    mask, half = ((1 << bits) - 1) << (24 - bits), 1 << (23 - bits)
    rate_word = W(seg["rate"] / 96000 / (hz(86) / 3000) / 4)
    inc = min(0x3F0000, top(mpy(rate_word, W(hz(tune) / 3000)) << 2))
    dce = W(0.002 * 2 ** (-10 * (opened_knob if opened else decay) / 127))
    duty = (bright >> 3) + 1
    acc = min(ONE - 1, max(0, W(accent_in)) * 4)
    den = top(mpy(accent * round(0.4 / 127 * ONE), acc)) + W(0.6)
    lev = target = levels[0]
    lptr, lcnt, ptr, left, nbit, sr = 1, 256, 0, play, 0, 0
    phase, val, pcnt, due = 0x3F0000, 0, 0, False
    out = []
    for k in range(n):
        if k % 2 == 0:                                   # turn E
            a = phase + inc
            new = a >= ONE // 2
            phase = a - ONE // 2 if new else a
            if new:
                if nbit == 0:                            # no sample: the end, or the turn before the first word
                    val, pcnt = 0, 0
                else:
                    nbit -= 1
                    s = sr & mask
                    sample = (s - (1 << 24) if s & 0x800000 else s) + half
                    sr = (sr << bits) & 0xFFFFFF
                    a = lcnt - 1
                    if a <= 0:
                        due, a = True, 256               # turn T fetches the next level
                    lcnt = a
                    val = top(mpy(level << 16, top(mpy(den, top(mpy(sample, lev))))))
                    pcnt = duty
        elif nbit == 0 and left:                         # turn T does one thing: the next word of samples,
            left, sr, ptr, nbit = left - 1, words[ptr], ptr + 1, 24 // bits
            if ptr == len(words):                        # past the stored words: back by the loop's
                ptr -= loop
        elif due:                                        # or the next level,
            target, lptr, due = levels[lptr], lptr + 1, False
        else:                                            # or the level and the envelope move
            lev = top((lev << 24) + (((target - lev) << 24) >> 9))
            den = top((den << 24) - mpy(dce, den))
        out.append(val if pcnt > 0 else 0)
        pcnt = max(pcnt - 1, 0)
    return out


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "h." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    return [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3 * ch)]


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    bank = json.load(open(os.environ.get("G1MODS_HAT9_BANK") or os.path.join(HERE, "bank.json")))
    shipped = open(os.path.join(HERE, "hat9.pch")).read()
    assert BASE in shipped
    velocity, gate_to_open = "0 1 1 0 3 2 1 \n", "0 1 2 0 3 1 1 \n"
    assert velocity in shipped and gate_to_open in shipped
    opened_patch = shipped.replace(velocity, "")
    closed_patch = opened_patch.replace(gate_to_open, "")
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def with_accent(patch, value):
        """The patch with a Constant (value, unipolar) into Accent, as module 5."""
        patch = patch.replace("3 1 0 0 \n[/ModuleDump]", "3 1 0 0 \n5 43 0 26 \n[/ModuleDump]", 1)
        patch = patch.replace("0 2 1 0 1 0 1 \n", "0 2 1 0 1 0 1 \n0 1 1 0 5 0 1 \n", 1)
        patch = patch.replace("2 4 3 127 0 0 \n", f"2 4 3 127 0 0 \n5 43 2 {value} 1 \n", 1)
        patch = patch.replace("3 Keyboard\n", "3 Keyboard\n5 Constant\n", 1)
        assert f"5 43 2 {value} 1 " in patch and "0 1 1 0 5 0 1 " in patch and "5 Constant" in patch
        return patch

    with tempfile.TemporaryDirectory() as tmp:
        def case(what, opened=False, patch=None, accent_in=0.0, **knobs):
            v = dict(tune=86, decay=127, opened_knob=127, bright=20, accent=100, level=100)
            v.update(knobs)
            line = f"1 109 8 {v['tune']} {v['decay']} {v['opened_knob']} {v['bright']} {v['accent']} {v['level']} 0 0 "
            got = record(rom, xml, (patch or (opened_patch if opened else closed_patch)).replace(BASE, line), tmp,
                         "--note", "60", "--note-at", "0.1", "--seconds", "1.2")
            first = next((i for i, x in enumerate(got) if x), None)
            if first is None:
                report(what, False, "nothing came out")
                return None
            got = got[first:]
            want = model(bank, len(got) + 16, opened=opened, accent_in=accent_in, **v)
            want = want[next(i for i, x in enumerate(want) if x):][:len(got)]
            got = got[:len(want)]
            loud = sorted(a / b for a, b in zip(got, want) if abs(b) > 20000)
            factor = loud[len(loud) // 2] if loud else 0.0
            signs = sum((a > 0) - (a < 0) != (b > 0) - (b < 0) for a, b in zip(got, want) if abs(b) > 400)
            sizes = max((abs(a - factor * b) - 96) / (abs(factor * b) + 1) for a, b in zip(got, want))
            pulses = sum(1 for a, b in zip([0] + want, want) if b and not a)
            last = max(i for i, x in enumerate(got) if abs(x) > 64) / FS
            good = signs == 0 and sizes < 0.005 and 0.49 < factor < 0.50
            report(what, good, f"{len(got)} samples from the first that sounds: {signs} of another sign than the model's, the "
                               f"largest difference in size {max(sizes, 0) * 100:.2f} % past 3 steps, at {factor:.4f} of the model; "
                               f"{pulses} pulses, the last {last:.3f} s in, peak {max(abs(x) for x in got) / ONE:.4f}")
            return max(abs(x) for x in got) / ONE, last, sum(abs(x) for x in got) / ONE

        closed = case("the closed recording")
        opened = case("the open recording", opened=True)
        fast, slow = case("Tune 110", tune=110), case("Tune 62", tune=62)
        short = case("Decay 40", decay=40)
        case("Open 40, the open recording", opened=True, opened_knob=40)
        thin, held = case("Bright 0", bright=0), case("Bright 127", bright=127)
        case("Level 64", level=64)
        hard = case("Accent 127, a full level at the Accent input", patch=with_accent(closed_patch, 127), accent=127, accent_in=127 / 128 / 4)
        none = case("Accent 0, a full level at the input", patch=with_accent(closed_patch, 127), accent=0, accent_in=127 / 128 / 4)
        if closed and opened and fast and slow and short and thin and held and hard and none:
            report("the knobs do what they say", opened[1] > 3 * closed[1] and fast[1] < 0.6 * closed[1] and slow[1] > 1.8 * closed[1]
                   and short[2] < 0.7 * closed[2] and held[2] > 3 * thin[2] and 1.6 < hard[0] / closed[0] < 1.72
                   and abs(none[0] / closed[0] - 1) < 0.01,
                   f"the closed recording lasts {closed[1]:.3f} s and the open one {opened[1]:.3f} s; at Tune 110 {fast[1]:.3f} s, "
                   f"at 62 {slow[1]:.3f} s; Decay 40 leaves {short[2] / closed[2] * 100:.0f} % of it; held pulses carry "
                   f"{held[2] / thin[2]:.1f} times one-sample ones; a full accent is {hard[0] / closed[0]:.2f} times a plain "
                   f"strike and the input with the knob at 0 changes nothing ({none[0] / closed[0]:.3f})")
        still = record(rom, xml, shipped, tmp, "--note", "-1", "--seconds", "0.5")
        report("no note", max(abs(x) for x in still) == 0, f"peak {max(abs(x) for x in still)}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
