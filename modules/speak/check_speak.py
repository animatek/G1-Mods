#!/usr/bin/env python3
"""Checks the Speak (frame8's variant 37) in G1-Emu with the G1-Mods ROM.

    modules/speak/check_speak.py

The test's patch: a Constant into Trig, at 0 when the patch loads and raised 0.2 s into the
recording (a Trig at the load would be over before the recording starts), Out on both outputs.
What the module should give is the decoder worked out in floats (model.py) on the phrase file the
build used; a case holds when the recording, laid over the model's where they fit best, is the
model's with a correlation of 0.99 or more and has its level within 3 %.
- Each phrase built, at Speed 64 and Pitch 64.
- No Trig: silence.
- Speed 76 and 52: the phrase at twice and at half the speed.
- Pitch 76 and 52: the voice an octave up and down, the frames as they were.
- The Pitch CV: a Constant of 24 (12 units, a semitone each) is an octave up, within 3 cents.
- Loop, at Speed 76: the phrase again after its end; without Loop silence.
- Level 127 and 64: the level in that proportion.
- Phrase past the last one built: the last one.
- Phrase changed before the Trig, while the patch runs: the new phrase.
- A second Trig in the middle of the phrase: it starts again (its loudness over time, 5 ms by
  5 ms, is the first start's).
Exit code 0 when all hold.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import model

BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
BASE = "1 109 8 0 64 64 0 100 0 0 0 "
HALF = 0.5          # g1patchtest's samples are half the DSP's word
OUT = 127 / 128     # the patch's 2Output, its level at 127
TRIG = 0.2          # when the Constant is raised
# the image with every module in it takes longer to start than the bench waits by itself
ENV = dict(os.environ, G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000"))


def record(rom, xml, patch, tmp, seconds, extra=()):
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--note", "-1", "--seconds", str(seconds), "--wav", wav, *extra], check=True,
                   capture_output=True, env=dict(ENV, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [v / 2 ** 23 for v in a[0::ch]]


def onset(y, floor=1e-4):
    return next((i for i, v in enumerate(y) if abs(v) > floor), None)


def fit(y, m):
    """The recording against the model: where they fit best (the model's start moved to the recording's first
    sound, then a few samples either way), the correlation there and the levels' ratio."""
    a, b = onset(y), onset(m)
    if a is None or b is None:
        return 0.0, 0.0, 0
    best = (-2.0, 0)
    for d in range(-30, 31):
        ya, mb = y[a + d:a + d + 60000:3], m[b:b + 60000:3]
        n = min(len(ya), len(mb))
        r = sum(p * q for p, q in zip(ya, mb)) / math.sqrt(sum(p * p for p in ya[:n]) * sum(q * q for q in mb[:n]) + 1e-30)
        best = max(best, (r, d))
    d = best[1]
    ya, mb = y[a + d:], m[b:]
    n = min(len(ya), len(mb))
    sy, sm = sum(p * p for p in ya[:n]), sum(q * q for q in mb[:n])
    return sum(p * q for p, q in zip(ya, mb)) / math.sqrt(sy * sm + 1e-30), math.sqrt(sy / (sm + 1e-30)), a + d


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    shipped = open(os.path.join(HERE, "speak.pch")).read()
    assert BASE in shipped
    # the test's patch: the Keyboard out, a Constant (module 5, at 0) into Trig; another (module 6) for the Pitch CV
    base = shipped.replace("3 1 0 0 \n", "5 43 0 0 \n6 43 2 0 \n").replace("1 1 0 0 3 1 1 \n1 1 1 0 3 0 1 \n", "1 1 0 0 5 0 1 \n1 1 1 0 6 0 1 \n")
    base = base.replace("2 4 3 127 0 0 \n", "2 4 3 127 0 0 \n5 43 2 0 1 \n6 43 2 0 1 \n").replace("3 Keyboard\n", "5 Trig\n6 PitchCV\n")
    assert all(t in base for t in ("5 43 0 0 \n", "1 1 0 0 5 0 1 \n", "1 1 1 0 6 0 1 \n", "5 43 2 0 1 \n", "6 43 2 0 1 \n")) and "3 1 0 0" not in base
    phrases = json.load(open(os.environ.get("G1MODS_SPEAK_PHRASES") or os.path.join(HERE, "phrases.json")))["phrases"]
    phrases = [[int(p["words"][i:i + 6], 16) for i in range(0, 3000, 6)] if isinstance(p["words"], str) else p["words"] for p in phrases]
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(seconds=2.4, phrase=0, speed=64, pitch=64, loop=0, level=100, cv=0, trig=True, extra=()):
            patch = base.replace(BASE, f"1 109 8 {phrase} {speed} {pitch} {loop} {level} 0 0 0 ")
            patch = patch.replace("6 43 2 0 1 \n", f"6 43 2 {cv} 1 \n")
            more = ("--param-at", f"{TRIG}:1:5:0:100") if trig else ()
            return record(rom, xml, patch, tmp, seconds, (*more, *extra))

        def should(seconds, phrase=0, level=100, **m):
            return [v * level / 128 / 4 * HALF * OUT for v in model.decode(phrases[phrase], seconds, **m)]

        rms = lambda y: math.sqrt(sum(v * v for v in y) / max(1, len(y)))

        def case(what, y, m, limit=0.99):
            r, level, at = fit(y, m)
            report(what, r >= limit and abs(level - 1) < 0.03,
                   f"correlation {r:.4f} with the model, level {level:.3f} of its; first sound {at / 96:.1f} ms in")

        for p in range(len(phrases)):
            case(f"Phrase {p}", play(phrase=p), should(2.2, phrase=p))
        quiet = play(seconds=1.0, trig=False)
        report("No Trig", max(abs(v) for v in quiet) < 1e-5, f"peak {max(abs(v) for v in quiet):.6f}")
        for speed, ratio in ((76, 2.0), (52, 0.5)):
            case(f"Speed {speed}: {ratio} times", play(seconds=0.4 + 2 / ratio, speed=speed), should(0.2 + 2 / ratio, speed=ratio))
        for pitch, ratio in ((76, 2.0), (52, 0.5)):
            case(f"Pitch {pitch}: the voice {ratio} times", play(pitch=pitch), should(2.2, pitch=ratio))
        # the Pitch CV: a Constant of 24 is 12 units; which pitch fits the first 0.6 s best, a cent at a time
        y = play(seconds=0.9, cv=24)
        r, c = max((fit(y, should(0.7, pitch=2.0 * 2 ** (c / 1200)))[0], c) for c in range(-6, 7))
        report("Pitch CV: a Constant of 24, an octave up", r >= 0.99 and abs(c) <= 3,
               f"fits the model best {c:+d} cents from an octave (correlation {r:.4f} over 0.6 s)")
        y, m = play(seconds=2.6, speed=76, loop=1), should(2.4, speed=2.0, loop=True)
        case("Loop, Speed 76: the phrase again and again", y, m)
        y = play(seconds=2.6, speed=76)
        tail = y[int((TRIG + 1.3) * 96000):]
        report("... and without Loop", rms(tail) < 1e-4 and rms(y[int(TRIG * 96000):int((TRIG + 0.9) * 96000)]) > 0.003,
               f"rms {rms(tail):.6f} from 1.3 s after the Trig (the phrase is over after 0.9 s at this speed)")
        loud, soft = rms(play(seconds=1.2, level=127)), rms(play(seconds=1.2, level=64))
        report("Level", abs(loud / soft / (127 / 64) - 1) < 0.01, f"rms {loud:.5f} at 127, {soft:.5f} at 64: {loud / soft:.3f} (127/64 = {127 / 64:.3f})")
        last = len(phrases) - 1
        case(f"Phrase 15, past the last one built ({last})", play(phrase=15), should(2.2, phrase=last))
        to = min(1, last)
        case(f"Phrase 0 to {to} while the patch runs, then Trig", play(extra=("--param-at", f"0.1:1:1:0:{to}")), should(2.2, phrase=to))
        # a second Trig in the middle: the Constant down at 0.5 s, up again at 0.8 s
        hiss = min(2, last)
        y = play(seconds=2.9, phrase=hiss, extra=("--param-at", "0.5:1:5:0:0", "--param-at", "0.8:1:5:0:100"))
        first = onset(y)
        loud = lambda at: [rms(y[at + 480 * k:at + 480 * (k + 1)]) for k in range(80)]      # 0.4 s in steps of 5 ms
        mean = lambda v: sum(v) / len(v)

        def alike(a, b):
            cov = sum((p - mean(a)) * (q - mean(b)) for p, q in zip(a, b))
            return cov / math.sqrt(sum((p - mean(a)) ** 2 for p in a) * sum((q - mean(b)) ** 2 for q in b) + 1e-30)

        a = loud(first + 3840)                         # from two frames in: by then the coefficients are the frame's
        r, d = max((alike(a, loud(first + 3840 + int(0.6 * 96000) + d)), d) for d in range(-1920, 1921, 96))
        b = loud(first + 3840 + int(0.6 * 96000) + d)
        report("A second Trig 0.6 s after the first", r > 0.95 and abs(mean(b) / mean(a) - 1) < 0.1,
               f"the loudness of the 0.4 s after it against the first start's: correlation {r:.3f}, level {mean(b) / mean(a):.3f}, "
               f"{600 + d / 96:.0f} ms after the first")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
