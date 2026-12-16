#!/usr/bin/env python3
"""Checks Organ (frame16's variant 2) in G1-Emu with the G1-Mods ROM.

    modules/organ/check_organ.py

organ.pch: a MasterOsc into Master, a Keyboard's Gate into Gate; a note at 0.1 s. What comes out
is compared with what the module says it does, partial by partial: each partial's level is read
at its own frequency (a full drawbar is a sine of 0.125, less what holding a value for four
samples takes at its frequency; the way out of the synth is 0.495 and Level 100 is 100/128),
its pitch from how its phase moves between two stretches.
- The patch as it is (16', 5 1/3' and 8' out, Perc 2nd): the three partials, level and pitch, and
  nothing at the others' places once the percussion has died.
- Each drawbar alone, the percussion off: its partial at its ratio to the note, the others silent,
  and the sine clean (its third and fifth harmonics).
- The 8' drawbar from 1 to 8: 3 dB a step.
- A high note (C7): the partials above 6 kHz an octave or two lower.
- Perc: on the 4' and on the 2 2/3', normal, soft and slow: the level it starts from and how fast
  it dies.
- Click with no drawbar: a burst at the key, gone in 30 ms, and a smaller one at its release.
- The gate: the note ends within 30 ms of the key's release.
- Pitch 76 (an octave up), Fine 127 (63 cents up), Level 50.
- No note: nothing comes out.
Exit code 0 when all hold.
"""
import math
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
BASE = "1 116 16 8 8 8 0 0 0 0 0 0 1 40 64 64 100 0 0 "     # Organ's line in organ.pch's ParameterDump
RATIO = [0.5, 1.5, 1, 2, 3, 4, 5, 6, 8]
FEET = ["16'", "5 1/3'", "8'", "4'", "2 2/3'", "2'", "1 3/5'", "1 1/3'", "1'"]
BAR = [0, 2920, 4125, 5827, 8231, 11627, 16423, 23198, 32767]
C_A, C_B = 50 / 128, 58 / 128                   # a full drawbar's two levels
# a full drawbar's sine at the module's output: what q (C_A + C_B |q|), q = p (1 - |p|), has at its own frequency
FULL = sum(p * (1 - abs(p)) * (C_A + C_B * abs(p) * (1 - abs(p))) * math.sin(math.pi * p)
           for p in ((i + 0.5) / 2000 - 1 for i in range(4000))) / 2000
held = lambda f: math.sin(math.pi * f / 24000) / (math.pi * f / 24000)     # a value held for four samples, at f Hz
PATH = 0.4951                                   # the way out of the synth: half, by the output module's 127 of 128
PERC = [0, 24000 / 32768, 12000 / 32768]
MODES = [(0, 0, 0.15), (1, 0, 0.15), (0, 1, 0.15), (2, 0, 0.15), (0, 2, 0.15), (1, 0, 0.6), (0, 1, 0.6)]
hz = lambda note: 440 * 2 ** ((note - 69) / 12)


def tone(x, f, start, length):
    """The level and the phase of what x has at f Hz over a stretch (seconds), under a Hann window."""
    a, n = int(start * FS), int(length * FS)
    c = s = 0.0
    w = 2 * math.pi * f / FS
    for i in range(n):
        v = x[a + i] * (0.5 - 0.5 * math.cos(2 * math.pi * i / n))
        c += v * math.cos(w * i)
        s += v * math.sin(w * i)
    return 4 * math.hypot(c, s) / n, math.atan2(-s, c)


def pitch(x, f, start, length, apart):
    """What x has near f Hz, in Hz: from how its phase moves between two stretches `apart` seconds apart."""
    p1, p2 = tone(x, f, start, length)[1], tone(x, f, start + apart, length)[1]
    turn = (p2 - p1 - 2 * math.pi * f * apart) / (2 * math.pi)
    return f + (turn - round(turn)) / apart


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "o." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    return [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3 * ch)]


def folded(f):
    while f > 6000:
        f /= 2
    return f


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    shipped = open(os.path.join(HERE, "organ.pch")).read()
    assert BASE in shipped
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    with tempfile.TemporaryDirectory() as tmp:
        def play(bars="888000000", perc=0, click=0, pitch_knob=64, fine=64, level=100, note=60, seconds=0.75, off=None, at=0.1):
            line = "1 116 16 " + " ".join(bars) + f" {perc} {click} {pitch_knob} {fine} {level} 0 0 "
            extra = ["--note", str(note), "--note-at", str(at), "--seconds", str(seconds)]
            return record(rom, xml, shipped.replace(BASE, line), tmp, *extra, *(["--note-off-at", str(off)] if off else []))

        def partials(x, note, start=0.3, length=0.2, scale=1.0, mult=1.0):
            """Each partial's level of a full drawbar's, and how far its pitch is from its place, in cents."""
            out = []
            for r in RATIO:
                f = folded(hz(note) * r * mult)
                level = tone(x, f, start, length)[0] / (FULL * PATH * scale * held(f))
                cents = 1200 * math.log2(pitch(x, f, start, 0.1, 0.1) / f) if level > 0.02 else 0.0
                out.append((level, cents))
            return out

        # the patch as it is: three drawbars and the percussion on the 4', died away by 0.9 s
        x = record(rom, xml, shipped, tmp, "--note", "60", "--note-at", "0.1", "--seconds", "1.5")
        got = partials(x, 60, start=1.2, scale=100 / 128)
        want = [1, 1, 1, 0, 0, 0, 0, 0, 0]
        report("the patch: 16', 5 1/3' and 8' out", all(abs(g - w) < 0.015 and abs(c) < 1 for (g, c), w in zip(got, want)),
               "levels " + " ".join(f"{g:.3f}" for g, _ in got) + "; cents " + " ".join(f"{c:+.2f}" for g, c in got if g > 0.02))
        # each drawbar alone
        worst_level = worst_cents = worst_other = worst_harm = 0.0
        for k in range(9):
            x = play(bars="".join("8" if i == k else "0" for i in range(9)))
            got = partials(x, 60, scale=100 / 128)
            f = hz(60) * RATIO[k]
            harm = max(tone(x, f * h, 0.3, 0.2)[0] for h in (2, 3, 5)) / tone(x, f, 0.3, 0.2)[0]
            worst_level = max(worst_level, abs(got[k][0] - 1))
            worst_cents = max(worst_cents, abs(got[k][1]))
            worst_other = max([worst_other] + [g for i, (g, _) in enumerate(got) if i != k and RATIO[i] not in
                                               (RATIO[k] * 2, RATIO[k] * 3, RATIO[k] * 5)])
            worst_harm = max(worst_harm, harm)
        report("each drawbar alone", worst_level < 0.015 and worst_cents < 1 and worst_other < 0.002 and worst_harm < 0.004,
               f"its partial's level is off by at most {worst_level * 100:.2f} %, its pitch by {worst_cents:.2f} cents; the "
               f"others are at most {worst_other:.4f} of a drawbar; its second, third and fifth harmonics at most "
               f"{20 * math.log10(worst_harm):.0f} dB under it")
        # the 8' drawbar's nine places
        steps = []
        for n in range(1, 9):
            x = play(bars=f"00{n}000000", seconds=0.55)
            steps.append(tone(x, hz(60), 0.3, 0.2)[0] / (FULL * PATH * 100 / 128 * held(hz(60))))
        report("the 8' drawbar from 1 to 8", all(abs(s / (BAR[n] / 32767) - 1) < 0.02 for n, s in zip(range(1, 9), steps)),
               " ".join(f"{20 * math.log10(s):.1f}" for s in steps) + " dB")
        # C7: 1 1/3' (12.6 kHz) and 1' (16.7 kHz) fold down
        x = play(bars="888888888", note=96)
        got = partials(x, 96, scale=100 / 128)
        # two partials can come to the same place: there the levels add by their phases, so only the pitch counts
        places = [round(folded(hz(96) * r)) for r in RATIO]
        alone = [places.count(p) == 1 for p in places]
        report("C7, all drawbars out", all((abs(g - 1) < 0.03 or not a) and abs(c) < 1 for (g, c), a in zip(got, alone)),
               "at " + " ".join(str(p) for p in places) + " Hz: levels " + " ".join(f"{g:.3f}" for g, _ in got)
               + "; cents " + " ".join(f"{c:+.2f}" for _, c in got))
        # the percussion
        for mode, (on3, on4, seconds) in enumerate(MODES):
            if not mode:
                continue
            k = 3 if on3 else 4
            x = play(bars="000000000", perc=mode, seconds=0.6)
            f = hz(60) * RATIO[k]
            early, late = tone(x, f, 0.11, 0.06)[0], tone(x, f, 0.11 + seconds / 2, 0.06)[0]
            start = early / (FULL * PATH * 100 / 128 * held(f)) * math.exp(0.04 / seconds)
            fall = math.log(early / late) / (seconds / 2) * seconds          # 1 if it dies as it should
            other = tone(x, hz(60) * RATIO[7 - k], 0.11, 0.06)[0] / early
            name = ["", "2nd", "3rd", "2nd soft", "3rd soft", "2nd slow", "3rd slow"][mode]
            report(f"Perc {name}", abs(start / PERC[on3 or on4] - 1) < 0.06 and abs(fall - 1) < 0.05 and other < 0.01,
                   f"on the {FEET[k]}: it starts at {start:.3f} of a drawbar and dies in {seconds / fall:.3f} s; the other "
                   f"partial has {other:.4f} of it")
        # the click
        # The click is noise, so its loudness in 4 ms is the noise's there: 0.0018-0.0027 rms over six key times on
        # either model (2026-12-16). Three keys at other times, their clicks' mean; the release's window from the
        # release's first sound (the note's road, the PC Port's or MIDI's, takes 4.4 ms or 0.9 ms to it).
        took = []
        for at in (0.1, 0.107, 0.117):
            x = play(bars="000000000", click=127, seconds=0.8, off=at + 0.4, at=at)
            rms = lambda a, b: math.sqrt(sum(v * v for v in x[int(a * FS):int(b * FS)]) / ((b - a) * FS))
            first = next(i for i, v in enumerate(x) if v) / FS
            rel = next(i for i in range(int((first + 0.1) * FS), len(x)) if x[i]) / FS
            took.append((first, rms(first, first + 0.004), rms(first + 0.03, first + 0.1), rms(rel, rel + 0.006),
                         rms(rel + 0.05, 0.8)))
        first = took[0][0]
        on, after, off, end = (sum(t[k] for t in took) / len(took) for k in (1, 2, 3, 4))
        report("Click 127, no drawbar", 0.002 < on < 0.012 and after < on / 50 and on / 8 < off < on / 1.5 and end < on / 50,
               f"the key at {first:.4f} s (and two later): {on:.4f} rms in its first 4 ms, {after:.5f} from 30 ms on; at "
               f"the release {off:.4f}, then {end:.5f} (the mean of three keys)")
        x = play(bars="000000000", click=0, seconds=0.4)
        report("Click 0, no drawbar", max(abs(v) for v in x) < 1e-4, f"peak {max(abs(v) for v in x):.6f}")
        # the gate
        x = play(off=0.5)
        loud, gone = max(abs(v) for v in x[int(0.4 * FS):int(0.5 * FS)]), max(abs(v) for v in x[int(0.53 * FS):])
        first = next(i for i, v in enumerate(x) if v) / FS
        start = next(i for i, v in enumerate(x) if abs(v) > loud / 2) / FS
        report("the gate", start - first < 0.004 and gone < loud / 200, f"half the level {start - first:.4f} s after the "
               f"first sound; peak {loud:.4f} while the key is held, {gone:.5f} from 30 ms after its release")
        # Pitch, Fine, Level
        x = play(bars="008000000", pitch_knob=76)
        up = partials(x, 60, scale=100 / 128, mult=2)[2]
        x = play(bars="008000000", fine=127)
        fine = 1200 * math.log2(pitch(x, hz(60) * 2 ** (63 / 1200), 0.3, 0.1, 0.1) / hz(60))
        x = play(bars="008000000", level=50)
        quiet = partials(x, 60, scale=50 / 128)[2]
        report("Pitch 76, Fine 127, Level 50", abs(up[0] - 1) < 0.015 and abs(up[1]) < 1 and abs(fine - 63) < 1
               and abs(quiet[0] - 1) < 0.015,
               f"an octave up: level {up[0]:.3f}, {up[1]:+.2f} cents; Fine 127 is {fine:.1f} cents up; at Level 50 the "
               f"level is {quiet[0]:.3f} of 50/128")
        still = record(rom, xml, shipped, tmp, "--note", "-1", "--seconds", "0.5")
        report("no note", max(abs(v) for v in still) == 0, f"peak {max(abs(v) for v in still)}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
