#!/usr/bin/env python3
"""Checks the Wave (frame8's variant 36) in G1-Emu with the G1-Mods ROM.

    modules/wave/check_wave.py

wave.pch: a MasterOsc into Master, Out on outputs 1 and 2; the note is C4. A case plays 1 s and
measures the last half second. What the module should give is worked out here from the bank file
the build used (model: two samples of each of two waves and the way between them, as the code has
it), and a case holds when each of the wave's first twelve harmonics is the model's within 0.5 % of
the model's largest.
- Pitch 64, bank 0's sine: the master's note (261.63 Hz) within 3 cents, at an oscillator's level;
  Pitch 76, 52 and 71; Fine 90 and 38; nothing in Master: E4.
- Every bank built, its first and its last wave (Wave 0 and 7).
- Wave 3; Position 64 (the fifth wave exactly), Position 8 (halfway from the first wave to the
  second), Wave 7 with Position 24 (past the eighth wave: halfway from the first to the second),
  Wave 4 with Position 8 (halfway between two waves that are a full swing apart in places).
- The Position CV: a Constant of 64 with CV amount 127 and with 64. The Wave CV: a Constant of 48
  steps three whole waves.
- Level 127 and 64: the peak in that proportion.
- Bank past the last one built: the last one.
- Bank changed while the note sounds: the wave is the new bank's from then on, how many samples
  the change takes, and the note is not interrupted.
- Sixteen voices asked for: the synth gives eight, two a DSP (a voice's 714 X words are half of what
  a DSP has), counted by the words each DSP was sent; the Micro (G1_MODEL=micro, one DSP) two.
Exit code 0 when all hold.
"""
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
BASE = "2 109 8 64 64 0 0 0 100 0 0 "
C4 = 440 * 2 ** (-9 / 12)
HALF = 0.5          # g1patchtest's samples are half the DSP's word
OUT = 127 / 128     # the patch's 2Output, its level at 127
# the image with every module in it takes longer to start than the bench waits by itself
ENV = dict(os.environ, G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000"))


def record(rom, xml, patch, tmp, seconds=1.0, extra=(), note="60", whole=False, verbose=False):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    out = subprocess.run([BIN, rom, pch, "--note", note, "--seconds", str(seconds), "--wav", wav, *extra], check=True,
                         capture_output=True, env=dict(ENV, G1_MODULES_XML=xml, **({"G1_VERBOSE": "1"} if verbose else {})))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    y = [v / 2 ** 23 for v in a[0::ch]]
    return (y, out.stdout.decode(errors="replace")) if whole else y[n // 2:]


def frequency(y):
    """The wave's frequency, from its first and last rising zero crossings (one a period, between samples)."""
    t = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return 96000 * (len(t) - 1) / (t[-1] - t[0])


def cents(f, ref):
    return 1200 * math.log2(f / ref)


def model(waves, f, n, wave=0, position=0, amount=0, level=100, cv=0.0, wave_cv=0.0):
    """n samples of what the module gives at f Hz from a bank's eight waves (signed bytes), as g1patchtest
    records them. cv, wave_cv: the inputs, as fractions of the word."""
    p = min(1.0, position / 128 + amount / 128 * min(1.0, max(0.0, 4 * cv)))
    at = 8 * p * (1 - 2 ** -23)
    first = (wave + int(at) + int(8 * max(0.0, 4 * wave_cv))) % 8
    lower, upper, between = waves[first], waves[(first + 1) % 8], at - int(at)
    out = []
    for i in range(n):
        x = 256 * (i * f / 96000 % 1)
        k, g = int(x), x - int(x)
        lo = lower[k] + g * (lower[(k + 1) % 256] - lower[k]) if k < 255 else lower[255] + g * (upper[0] - lower[255])
        after = waves[(first + 2) % 8]
        hi = upper[k] + g * (upper[(k + 1) % 256] - upper[k]) if k < 255 else upper[255] + g * (after[0] - upper[255])
        out.append((lo + between * (hi - lo)) / 256 * level / 128 / 2 * HALF * OUT)
    return out


def harmonics(y, f, count=12):
    """The first harmonics' sizes over a whole number of periods."""
    n = int(round(96000 / f * int(len(y) * f / 96000)))
    got = []
    for k in range(1, count + 1):
        w = 2 * math.pi * k * f / 96000
        re = sum(y[i] * math.cos(w * i) for i in range(n))
        im = sum(y[i] * math.sin(w * i) for i in range(n))
        got.append(2 * math.hypot(re, im) / n)
    return got


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "wave.pch")).read()
    assert BASE in base
    banks = json.load(open(os.environ.get("G1MODS_WAVE_BANKS") or os.path.join(HERE, "banks.json")))["banks"]
    signed = lambda h: [b - 256 if b > 127 else b for b in bytes.fromhex(h)]
    banks = [[signed(w) for w in b["waves"]] for b in banks]
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def setting(pitch=64, fine=64, wave=0, position=0, amount=0, level=100, bank=0):
            return base.replace(BASE, f"2 109 8 {pitch} {fine} {wave} {position} {amount} {level} {bank} 0 ")

        def play(patch=None, **knobs):
            return record(rom, xml, (patch or setting)(**knobs) if callable(patch or setting) else patch, tmp)

        def with_constant(patch, value, connector):
            """The patch with a Constant (value, unipolar) into the Position CV (1) or the Wave CV (2), as module 5."""
            patch = patch.replace("3 4 0 21 \n[/ModuleDump]", "3 4 0 21 \n5 43 0 26 \n[/ModuleDump]", 1)
            patch = patch.replace("0 3 1 0 2 0 1 \n", f"0 3 1 0 2 0 1 \n1 2 {connector} 0 5 0 1 \n", 1)
            patch = patch.replace("3 4 3 127 0 0 \n", f"3 4 3 127 0 0 \n5 43 2 {value} 1 \n", 1)
            patch = patch.replace("3 2Output\n", "3 2Output\n5 Constant\n", 1)
            assert f"5 43 2 {value} 1 " in patch and f"1 2 {connector} 0 5 0 1 " in patch and "5 Constant" in patch and "5 43 0 26 " in patch
            return patch

        peak = lambda y: max(abs(v) for v in y)
        y = play()
        f = frequency(y)
        want = 127 / 256 * 100 / 128 / 2 * HALF * OUT
        report("Pitch 64", abs(cents(f, C4)) < 3 and abs(peak(y) / want - 1) < 0.02,
               f"{f:.2f} Hz, {cents(f, C4):+.1f} cents; peak {peak(y):.4f} (a full wave at Level 100: {want:.4f}; an oscillator's is 0.125)")
        for pitch, semis in ((76, 12), (52, -12), (71, 7)):
            fp = frequency(play(pitch=pitch))
            c = cents(fp, C4 * 2 ** (semis / 12))
            report(f"Pitch {pitch}", abs(c) < 3, f"{fp:.2f} Hz, {c:+.1f} cents from {semis:+d} semitones")
        for fine in (90, 38):
            ff = frequency(play(fine=fine))
            c = cents(ff, f) - (fine - 64)
            report(f"Fine {fine}", abs(c) < 1, f"{ff:.2f} Hz, {cents(ff, f):+.1f} cents ({c:+.2f} from {fine - 64:+d})")
        alone = "0 2 0 0 4 0 1 \n"
        assert alone in base
        fe = frequency(play(patch=setting().replace(alone, "")))
        report("Nothing in Master", abs(cents(fe, 329.63)) < 5, f"{fe:.2f} Hz (E4 is 329.63)")

        def case(what, y, bank=0, limit=0.005, **m):
            got, should = harmonics(y, f), harmonics(model(banks[bank], f, len(y), **m), f)
            worst = max(abs(a - b) for a, b in zip(got, should)) / max(should)
            report(what, worst < limit, f"the first twelve harmonics within {100 * worst:.2f} % of the model's largest "
                                        f"({max(should):.4f}; the wave's peak {peak(y):.4f})")

        for b in range(len(banks)):
            for w in (0, 7):
                case(f"Bank {b}, Wave {w}", play(bank=b, wave=w), bank=b, wave=w)
        case("Wave 3", play(wave=3), wave=3)
        case("Position 64: the fifth wave", play(position=64), position=64)
        case("Position 8: halfway to the second wave", play(position=8), position=8)
        case("Wave 7, Position 24: round to the first wave and halfway on", play(wave=7, position=24), wave=7, position=24)
        case("Wave 4, Position 8: halfway from a sawtooth to the square, far apart", play(wave=4, position=8), wave=4, position=8)
        # a Constant of v is v/128 of a quarter of the word; the inputs count four times
        case("Position CV: a Constant of 64, CV amount 127", play(patch=with_constant(setting(amount=127), 64, 1)),
             amount=127, cv=64 / 128 / 4)
        case("Position CV: a Constant of 64, CV amount 64", play(patch=with_constant(setting(amount=64), 64, 1)),
             amount=64, cv=64 / 128 / 4)
        case("Wave CV: a Constant of 48, three waves on", play(patch=with_constant(setting(), 48, 2)), wave_cv=48 / 128 / 4)
        loud, soft = peak(play(level=127)), peak(play(level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"peak {loud:.4f} at 127, {soft:.4f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")
        last = len(banks) - 1
        case(f"Bank 15, past the last one built ({last})", play(bank=15, wave=7), bank=last, wave=7)

        # the bank changed while the note sounds: the bank's routine sends its 688 words
        to = min(5, last)
        y, _ = record(rom, xml, setting(), tmp, seconds=1.5, extra=("--param-at", f"0.5:1:2:6:{to}"), whole=True)
        period = 96000 / f
        old = lambda i: y[i - int(round(period * 20))]          # 20 periods back, to within a sample's step
        step = max(abs(y[i] - y[i - 1]) for i in range(30000, 40000))
        first = next(i for i in range(40000, len(y)) if abs(y[i] - old(i)) > 2 * step)
        settled = next(i for i in range(first, len(y) - 4000)
                       if all(abs(y[j] - y[j + int(round(period * 8))]) < 2 * step for j in range(i, i + 800, 7)))
        quiet = min(max(abs(v) for v in y[k:k + 480]) for k in range(first - 960, settled + 960, 240))
        case(f"Bank 0 to {to} while the note sounds: the new bank", y[len(y) - 48000:], bank=to)
        report("... and the change itself", settled - first < 960 and quiet > 0.02 and len(y) > 1.49 * 96000,
               f"begins {first / 96:.1f} ms in, the wave is the new one {(settled - first) / 96:.1f} ms later; "
               f"no 5 ms of it below {quiet:.3f}; {len(y) / 96:.0f} ms recorded")

        # sixteen voices asked for: how many the synth gives, by the X words the loader sent each DSP (host
        # command $B2, its vector $64): 714 a voice
        head = "0 127 0 127 2 0 0 1 4000"
        assert head in base
        y, said = record(rom, xml, setting().replace(head, "0 127 0 127 2 0 0 16 4000"), tmp, whole=True, verbose=True)
        sent = [int(m) for m in re.findall(r"^DSP\d  vectors:.*?\$64=(\d+)", said, re.M)]
        _, said = record(rom, xml, setting().replace("2 109 0 13 \n", "").replace("0 2 0 0 4 0 1 \n0 3 0 0 2 0 1 \n0 3 1 0 2 0 1 \n", ""),
                         tmp, whole=True, verbose=True)        # the same patch without the Wave
        empty = [int(m) for m in re.findall(r"^DSP\d  vectors:.*?\$64=(\d+)", said, re.M)]
        voices = [(a - b) / 714 for a, b in zip(sent, empty)]
        dsps = 1 if os.environ.get("G1_MODEL") == "micro" else 4     # the Micro Modular has one DSP
        report("Sixteen voices asked for", len(voices) == dsps and all(abs(v - 2) < 0.05 for v in voices) and peak(y[48000:]) > 0.05,
               "a voice's words sent to each DSP " + ", ".join(f"{v:.2f}" for v in voices) +
               f" times: {2 * dsps} voices, two a DSP (peak {peak(y[48000:]):.4f})")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
