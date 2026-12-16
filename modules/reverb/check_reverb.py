#!/usr/bin/env python3
"""Checks Reverb (frame8's variant 35) in G1-Emu with the G1-Mods ROM.

    modules/reverb/check_reverb.py

reverb.pch: a Noise through an ADSR in the voice area, to the common area; there a PolyAreaIn
into In L and In R, Left and Right to outputs 1 and 2, and the PolyAreaIn itself to outputs 3
and 4: what went in is recorded beside what came out. A key held for 0.3 s is a burst of noise.
The module is one network of ten lines, written down here once more in floating point (model);
what comes out of the synth is held against what the model makes of the recorded input.
- Mix 0: what went in, a sample later (the module after the PolyAreaIn in the chain).
- Mix 127, Mod 0: the model, left and right, at Size 32, 0 and 127 (rounds of 8, 4 and 19
  samples), at Decay 60 and 120, Bright 30, Diff 20; left and right are not each other.
- Decay: the time the tail takes to fall 60 dB, longer with Decay.
- A Constant into Mod 1 with Mod at 0: the model with that level; the same into Mod 2.
- Mod 127: the model with the two waves (0.5 and 0.3 Hz), their places found from the sound.
- No key: nothing comes out, from the first sample.
- Every knob at the top: the tail falls, and no level stays.
- An Organ's eight voices, a Rotary and the Reverb: the OS grants the eight voices.
Exit code 0 when all hold.
"""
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
FS = 96000
BASE = "1 109 8 32 90 90 80 64 100 0 0 "     # Reverb's line in reverb.pch's ParameterDump
ON, OFF = 0.1, 0.4                                            # the key, seconds
# the lines, as build.py has them, and where two of them are read
LINES = dict(ap1=16, ap2=23, ap3=34, ap4=55, dap1a=218, dap1b=265, dap2b=219, del1=452, dap2a=250, del2=593)
SMEAR, TAP2 = (2, 8, 13), (580, 12)
STEPS = (87, 52)                                              # the waves' steps a sample, of 2^24 a turn
full = lambda v: max(-1.0, min(v, 1.0 - 2 ** -23))


def model(in_l, in_r, size, decay, bright, diff, mix, mod=0, at=0, cv=(0.0, 0.0), place=(0.0, 0.0), stop=None):
    """What the module makes of these inputs, left and right. A round is 4 + Size / 8 samples and begins `at`
    samples in: the two waves and the smear, the diffusers (fed the mean of the inputs since the last round),
    tank 1, tank 2, then the wait; every sample the wet sound goes a step along a line to the round's. cv: the levels at
    Mod 1 and Mod 2; place: where the two waves are as it starts (0 to 1)."""
    n_round = 4 + (size >> 3)
    k, krt, klp, kmix, kmod = diff / 128, decay / 128, bright / 128, mix / 128, mod / 128
    buf = {n: [0.0] * length for n, length in LINES.items()}
    p = dict.fromkeys(LINES, 0)
    lp1 = lp2 = apout = kept = step_l = step_r = sm_l = sm_r = since = 0.0
    one_by = ((0xFFFF // n_round) << 7) / 2 ** 23      # one by a round's samples, as Size's routine writes it
    tri, place = [0.0, 0.0], list(place)
    out_l, out_r = [], []

    def allpass(n, acc, kk):
        b, i = buf[n], p[n]
        tail = b[i]
        v = full(acc + kk * tail)
        b[i] = v
        p[n] = i - 1 if i else len(b) - 1
        return tail - kk * v

    def between(n, far):
        b = buf[n]
        whole = int(far)
        s1, s2 = b[(p[n] + whole) % len(b)], b[(p[n] + whole + 1) % len(b)]
        return s1 + (s2 - s1) * (far - whole)

    for s in range(stop or len(in_l)):
        job = (s - at) % n_round
        if job == 0:
            for w in (0, 1):
                place[w] = (place[w] + n_round * STEPS[w] / 2 ** 24) % 1.0
                x = 2 * place[w] - (2 if place[w] >= 0.5 else 0)
                tri[w] = min(max(abs(x) * kmod + 2 * cv[w], 0.0), 1.0 - 2 ** -23)
            buf["ap1"][(p["ap1"] + SMEAR[2]) % LINES["ap1"]] = full(between("ap1", SMEAR[0] + SMEAR[1] * tri[0]))
        elif job == 1:
            acc, since = since * one_by * 16, 0.0       # the mean of In L and In R over the round, halved
            for n in ("ap1", "ap2", "ap3", "ap4"):
                acc = allpass(n, acc, k)
            apout = full(acc)
        elif job == 2:
            acc = full(between("del2", TAP2[0] + TAP2[1] * tri[1])) * krt + apout
            lp1 = full(lp1 + full(acc - lp1) * klp)
            acc = allpass("dap1b", allpass("dap1a", lp1, -k), k)
            kept, step_l = full(acc), full(full(2 * acc) - sm_l) * one_by   # a line to this round's sound
        elif job == 3:
            b, i = buf["del1"], p["del1"]
            tail, b[i] = b[i], kept
            p["del1"] = i - 1 if i else len(b) - 1
            acc = tail * krt + apout
            lp2 = full(lp2 + full(acc - lp2) * klp)
            acc = allpass("dap2b", allpass("dap2a", lp2, k), -k)
            b, i = buf["del2"], p["del2"]
            b[i] = full(acc)
            p["del2"] = i - 1 if i else len(b) - 1
            step_r = full(full(2 * acc) - sm_r) * one_by
        sm_l += step_l
        sm_r += step_r
        out_l.append(in_l[s] + full(sm_l - in_l[s]) * kmix)
        out_r.append(in_r[s] + full(sm_r - in_r[s]) * kmix)
        since += (in_l[s] + in_r[s]) / 32
    return out_l, out_r


def alike(a, b):
    """How alike two sounds are, -1 to 1 (their correlation)."""
    n = min(len(a), len(b))
    ma, mb = sum(a[:n]) / n, sum(b[:n]) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a[:n]) * sum((y - mb) ** 2 for y in b[:n]))
    return num / den if den else 0.0


rms = lambda x: math.sqrt(sum(v * v for v in x) / len(x)) if x else 0.0


def fall(x, start):
    """Seconds for the level to fall 60 dB, from the stretch where it is 5 to 35 dB under what it was at
    `start` (seconds), in pieces of 20 ms."""
    step = int(0.02 * FS)
    levels = [rms(x[a:a + step]) for a in range(int(start * FS), len(x) - step, step)]
    db = [20 * math.log10(v / levels[0]) for v in levels if v > 0]
    pts = [(i * 0.02, d) for i, d in enumerate(db) if -35 <= d <= -5]
    if len(pts) < 3:
        return float("inf")
    mt, md = sum(t for t, _ in pts) / len(pts), sum(d for _, d in pts) / len(pts)
    slope = sum((t - mt) * (d - md) for t, d in pts) / sum((t - mt) ** 2 for t, _ in pts)
    return -60 / slope if slope < 0 else float("inf")


def record(rom, xml, patch, tmp, *extra, said=False):
    pch, wav = (os.path.join(tmp, "r." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    done = subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                          env=dict(os.environ, G1_MODULES_XML=xml, **({"G1_VERBOSE": "1"} if said else {})))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    sides = [[int.from_bytes(raw[i + 3 * k:i + 3 * k + 3], "little", signed=True) / 2 ** 23
              for i in range(0, len(raw), 3 * ch)] for k in range(4)]
    return (sides, done.stdout.decode(errors="replace")) if said else sides


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    shipped = open(os.path.join(HERE, "reverb.pch")).read()
    assert BASE in shipped
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def with_constant(patch, value, mod_input):
        """The patch with a Constant (value, unipolar) in the common area into Mod 1 or Mod 2 (input 2 or 3)."""
        for old, new in (("9 4 0 13 \n[/ModuleDump]", "9 4 0 13 \n4 43 0 17 \n[/ModuleDump]"),
                         ("0 9 1 0 7 1 1 \n", f"0 9 1 0 7 1 1 \n0 1 {mod_input} 0 4 0 1 \n"),
                         ("9 4 3 127 1 0 \n", f"9 4 3 127 1 0 \n4 43 2 {value} 1 \n"),
                         ("9 Outs 3-4\n", "9 Outs 3-4\n4 Constant\n")):
            assert patch.count(old) == 1, old
            patch = patch.replace(old, new)
        return patch

    with tempfile.TemporaryDirectory() as tmp:
        def play(size=32, decay=90, bright=90, diff=80, mix=127, mod=0, seconds=2.0, patch=None, key=True):
            p = (patch or shipped).replace(BASE, f"1 109 8 {size} {decay} {bright} {diff} {mix} {mod} 0 0 ")
            notes = ("--note", "60", "--note-at", str(ON), "--note-off-at", str(OFF)) if key else ("--note", "-1")
            left, right, in_l, in_r = record(rom, xml, p, tmp, *notes, "--seconds", str(seconds))
            # what went in reaches the module a sample after it reaches the outputs' module
            return left, right, [0.0] + in_l[:-1], [0.0] + in_r[:-1]

        def fit(left, right, in_l, in_r, knobs, **more):
            """The model against the recording: the round's start found on the burst's first 0.15 s, then all
            of it. Returns how alike left and right are to the model's, and the model's two sides."""
            stop = int((ON + 0.15) * FS)
            n_round = 4 + (knobs[0] >> 3)
            at = max(range(n_round), key=lambda a: alike(left[:stop], model(in_l, in_r, *knobs, at=a, stop=stop, **more)[0]))
            ml, mr = model(in_l, in_r, *knobs, at=at, **more)
            return alike(left, ml), alike(right, mr), ml, mr

        # Mix 0: what went in
        left, right, in_l, in_r = play(mix=0, seconds=1.0)
        if os.environ.get("G1_MODEL") == "micro":
            # The Micro adds Out 3/4 into 1/2, so its bench (tests/micro_bench.py) records them in a run of their
            # own, and the burst's start can move a few samples from one run to the next: sample for sample, each
            # side of the module and what went into it are taken in one run, on Out 1 and 2 (the 3/4 cables off)
            plain = shipped.replace("0 9 0 0 7 0 1 \n0 9 1 0 7 1 1 \n", "")
            assert plain != shipped
            left, in_l, _, _ = play(mix=0, seconds=1.0, patch=plain.replace("0 8 1 0 1 1 1 ", "0 8 1 0 7 0 1 "))
            in_r, right, _, _ = play(mix=0, seconds=1.0, patch=plain.replace("0 8 0 0 1 0 1 ", "0 8 0 0 7 1 1 "))
            in_l, in_r = [0.0] + in_l[:-1], [0.0] + in_r[:-1]
        worst = max(max(abs(a - b) for a, b in zip(left, in_l)), max(abs(a - b) for a, b in zip(right, in_r)))
        report("Mix 0", worst < 2 ** -20 and rms(in_l) > 0.005,
               f"what comes out is what went in a sample before, within {worst:.7f} (it is {rms(in_l[int(ON * FS):int(OFF * FS)]):.4f} while the key is held)")

        # Mix 127, Mod 0: the model
        falls = {}
        for what, knobs, seconds in (("Size 32, Decay 90, Bright 90, Diff 80", (32, 90, 90, 80, 127, 0), 2.5),
                                     ("Size 0 (a round of 4 samples)", (0, 90, 90, 80, 127, 0), 2.0),
                                     ("Size 127 (a round of 19)", (127, 90, 90, 80, 127, 0), 4.0),
                                     ("Decay 60", (32, 60, 90, 80, 127, 0), 2.0),
                                     ("Decay 120", (32, 120, 90, 80, 127, 0), 6.0),
                                     ("Bright 30", (32, 90, 30, 80, 127, 0), 2.0),
                                     ("Diff 20", (32, 90, 90, 20, 127, 0), 2.5)):
            left, right, in_l, in_r = play(*knobs, seconds=seconds)
            a, b, ml, mr = fit(left, right, in_l, in_r, knobs)
            both = alike(left, right)
            falls[knobs] = (fall(left, OFF + 0.02), fall(ml, OFF + 0.02))
            report(f"Mix 127, Mod 0, {what}", a > 0.999 and b > 0.999 and abs(both) < 0.9 and rms(left) > 0.003,
                   f"left is the model's by {a:.5f}, right by {b:.5f}; left and right are each other's by {both:+.2f}; "
                   f"the tail falls 60 dB in {falls[knobs][0]:.2f} s")
        times = [falls[(32, d, 90, 80, 127, 0)] for d in (60, 90, 120)]
        report("Decay 60, 90, 120 (Size 32)",
               times[0][0] < times[1][0] < times[2][0] and all(abs(t / m - 1) < 0.03 for t, m in times),
               "the tail falls 60 dB in " + ", ".join(f"{t:.2f} s" for t, _ in times)
               + " (the model: " + ", ".join(f"{m:.2f}" for _, m in times) + ")")
        t_small, t_large = falls[(0, 90, 90, 80, 127, 0)][0], falls[(127, 90, 90, 80, 127, 0)][0]
        report("Size 0 and 127", abs(t_large / t_small / (19 / 4) - 1) < 0.25,
               f"the tail falls 60 dB in {t_small:.2f} s and {t_large:.2f} s: {t_large / t_small:.2f} times as long, "
               f"for rounds 19 / 4 = {19 / 4:.2f} times as long")

        # the Mod inputs: a Constant's level (value / 128 of a quarter) moves the place by twice that
        for mod_input, name in ((2, "Mod 1"), (3, "Mod 2")):
            knobs = (32, 90, 90, 80, 127, 0)
            level = 100 / 128 * 0.25
            cv = (level, 0.0) if mod_input == 2 else (0.0, level)
            left, right, in_l, in_r = play(*knobs, seconds=2.0, patch=with_constant(shipped, 100, mod_input))
            a, b, _, _ = fit(left, right, in_l, in_r, knobs, cv=cv)
            a0, b0, _, _ = fit(left, right, in_l, in_r, knobs)
            report(f"a Constant of 100 into {name}, Mod 0", a > 0.999 and b > 0.999 and min(a0, b0) < 0.9,
                   f"the model with that level: left {a:.5f}, right {b:.5f} (the model without it: {a0:.3f}, {b0:.3f})")

        # Mod 127: the two waves, their places found from the sound. The burst's first 45 ms are before del2
        # is heard (580 rounds), so only wave 1 (the smear) is in them; then wave 2 (where tank 1 reads del2).
        # A wave's place and its mirror give the same triangle for a moment: a longer stretch tells them apart.
        knobs = (32, 90, 90, 80, 127, 127)
        left, right, in_l, in_r = play(*knobs, seconds=3.0)
        first, then, long = (int((ON + t) * FS) for t in (0.045, 0.5, 1.5))

        def how(at, places, stop):
            ml, mr = model(in_l, in_r, *knobs, at=at, place=places, stop=stop)
            return alike(left[:stop], ml) + alike(right[:stop], mr)

        def finer(place, width, f):
            """The place near `place` (within `width`) that f likes best: three grids, each a sixth of the last."""
            for _ in range(3):
                place = max(((place + (i - 8) * width / 8) % 1.0 for i in range(17)), key=f)
                width /= 6
            return place
        grid = sorted(((how(a, (i / 64, 0.0), first), a, i / 64) for a in range(8) for i in range(64)), reverse=True)
        at = grid[0][1]
        p1 = max((finer(p, 1 / 64, lambda v: how(at, (v, 0.0), first)) for _, a, p in grid[:4] if a == at),
                 key=lambda v: how(at, (v, 0.0), first))
        p1, p2 = max(((q, j / 32) for q in (p1, (1 - p1) % 1.0) for j in range(32)), key=lambda c: how(at, c, then))
        p2 = finer(p2, 1 / 32, lambda v: how(at, (p1, v), then))
        p2 = max((p2, (1 - p2) % 1.0), key=lambda v: how(at, (p1, v), long))
        ml, mr = model(in_l, in_r, *knobs, at=at, place=(p1, p2))
        a, b = alike(left, ml), alike(right, mr)
        still = alike(left, model(in_l, in_r, 32, 90, 90, 80, 127, 0, at=at)[0])
        report("Mod 127", a > 0.99 and b > 0.99 and still < 0.95,
               f"the model with waves of 0.5 and 0.3 Hz, at {p1:.3f} and {p2:.3f} of their turns as it starts, over 3 s: "
               f"left {a:.4f}, right {b:.4f} (the model without the waves: {still:.3f})")

        # no key: nothing
        left, right, in_l, in_r = play(mix=64, mod=100, seconds=1.0, key=False)
        most = max(max(abs(v) for v in side) for side in (left, right))
        if os.environ.get("G1_MODEL") == "micro" and most:
            # On the Micro the PolyAreaIn gives the network something at the patch's start (In cut, it stays 0), and the
            # network's tail ends in a level of 63 of the bench's words (-102 dB) that never goes: the rack's Reverb
            # does the same after any sound (30 s after a key: -63 on every sample). So here: that level and no more
            steady = len(set(left[int(0.1 * FS):])) == 1 and len(set(right[int(0.1 * FS):])) == 1
            report("no key (the Micro)", most <= 64 / 2 ** 23 and steady and max(abs(v) for v in in_l) == 0.0,
                   f"the most that comes out in 1 s is {most * 2 ** 23:.0f} of the bench's words, "
                   f"{'the same on every sample' if steady else 'not steady'}")
        else:
            report("no key", most == 0.0 and max(abs(v) for v in in_l) == 0.0, f"the most that comes out in 1 s is {most}")

        # every knob at the top
        for size in (0, 127):
            left, right, in_l, in_r = play(size, 127, 127, 127, 127, 127, seconds=9.0)
            early, late = rms(left[int(1.0 * FS):int(2.0 * FS)]), rms(left[int(8.0 * FS):int(9.0 * FS)])
            level = abs(sum(left[int(8.0 * FS):]) / FS)
            # "level": the mean of the last second, against the tail's own size. A tail that still rings has
            # some mean over a second (its slowest parts; 2.7 % was met in a build with more modules, where
            # the burst is another stretch of the noise); an offset that stays would be all of it.
            report(f"every knob at 127, Size {size}", 0 < late < early and level < 0.1 * late + 1e-6,
                   f"left is {early:.4f} a second after the burst and {late:.4f} seven seconds on; what stays level "
                   f"is {level:.6f}")

        # with an Organ's voices and a Rotary before it: the OS grants the voices (its VoiceCount message)
        poly = shipped
        for old, new in (("5 31 0 3 \n", "5 97 0 3 \n10 116 0 14 \n"),
                         ("0 6 0 0 5 0 1 \n", "0 10 0 0 5 0 1 \n0 10 1 0 3 1 1 \n0 6 0 0 10 0 1 \n"),
                         ("5 31 1 0 \n", "5 97 5 64 64 64 0 0 \n10 116 16 8 8 8 0 0 0 0 0 0 2 40 64 64 100 0 0 \n"),
                         ("[CustomDump]\n1 \n[/CustomDump]", "[CustomDump]\n1 \n5 1 0 \n10 1 2 \n[/CustomDump]"),
                         ("5 Noise\n", "5 MasterOsc\n10 Organ\n"),
                         ("0 127 0 127 2 0 0 1 4000", "0 127 0 127 2 0 0 8 4000"),
                         ("1 109 0 4 \n8 4 0 9 \n", "1 109 0 4 \n11 109 0 21 \n8 4 0 9 \n"),
                         ("0 1 0 0 7 0 1 \n0 1 1 0 7 1 1 \n", "0 11 1 0 7 0 1 \n0 1 0 0 11 0 1 \n0 1 1 0 11 1 1 \n"),
                         ("7 127 1 0 \n", "7 127 1 0 \n11 109 8 1 64 64 50 64 100 100 0 \n"),
                         ("[CustomDump]\n0 \n1 1 35 \n", "[CustomDump]\n0 \n1 1 35 \n11 1 31 \n"),
                         ("7 PolyAreaIn\n", "7 PolyAreaIn\n11 Rotary\n")):
            assert poly.count(old) == 1, old
            poly = poly.replace(old, new)
        (left, right, _, _), said = record(rom, xml, poly, tmp, "--note", "60", "--note-at", str(ON),
                                           "--note-off-at", str(OFF), "--seconds", "1.5", said=True)
        counts = re.findall(r"f0 33 50 06 [0-9a-f]{2} 05 ([0-9a-f]{2})", said)
        voices = int(counts[-1], 16) if counts else -1
        if os.environ.get("G1_MODEL") == "micro":
            # The Micro has one DSP for the common area and every voice: eight Organ voices do not fit it. What the
            # OS grants is held against the same patch without the Reverb (the Rotary straight to the outputs): the
            # Reverb may cost one voice there (161 cycles, 895 X and 1,295 Y words on that one DSP), no more
            bare = poly
            for old, new in (("0 1 0 0 11 0 1 \n0 1 1 0 11 1 1 \n", ""),
                             ("0 8 0 0 1 0 1 \n0 8 1 0 1 1 1 \n", "0 8 0 0 11 0 1 \n0 8 1 0 11 1 1 \n")):
                assert bare.count(old) == 1, old
                bare = bare.replace(old, new)
            for pat in (r"\n1 109 0 4 ", r"\n1 109 8 [^\n]*", r"\n1 1 35 ", r"\n1 Reverb"):
                assert len(re.findall(pat, bare)) == 1, pat
                bare = re.sub(pat, "", bare, count=1)
            _, said = record(rom, xml, bare, tmp, "--note", "60", "--note-at", str(ON), "--note-off-at", str(OFF),
                             "--seconds", "1.5", said=True)
            counts = re.findall(r"f0 33 50 06 [0-9a-f]{2} 05 ([0-9a-f]{2})", said)
            alone = int(counts[-1], 16) if counts else -1
            report("Organ voices, a Rotary and the Reverb on the Micro's one DSP",
                   1 <= voices and alone - 1 <= voices <= alone and rms(left) > 0.002 and rms(right) > 0.002,
                   f"the OS grants {voices} voices ({alone} without the Reverb); left {rms(left):.4f}, right {rms(right):.4f}")
        else:
            report("eight voices of an Organ, a Rotary and the Reverb", voices == 8 and rms(left) > 0.002 and rms(right) > 0.002,
                   f"the OS grants {voices} voices; left {rms(left):.4f}, right {rms(right):.4f}")
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
