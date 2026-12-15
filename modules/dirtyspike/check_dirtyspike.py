#!/usr/bin/env python3
"""Checks DirtySpike (frame8's variant 42) in G1-Emu with the G1-Mods ROM.

    modules/dirtyspike/check_dirtyspike.py

dirtyspike.pch: an OscA's sine into In, an LFO into CV, Out on outputs 1 and 2. The cases take the LFO's cable
out (or put a Constant in its place) and measure the output over its last 0.5 s: the harmonics by a DFT over
whole periods (the period from the sine's zero crossings), the share of the sound in the 5th harmonic and
up ("high"), and the peak.
- Shape 0: the input's sine itself, at the OscA's own level (an OscA straight to the output, within 0.5 %),
  every harmonic below -60 dB.
- Shape 0, 16, 32, 48, 64: the high share grows at each step, and at 64, the spike, more than half the sound
  is in the 5th harmonic and up, at the sine's peak (within 1 %).
- Shape 127, the glitched triangle: a peak of 0.6 to 0.8 of the sine's, a notch at each tip (six turning
  points a period where the sine has two), high share between the sine's and the spike's.
- The phase reversal: the 5th harmonic is in phase with the fundamental at 64 and turned over at 127, and
  between them (at 111) the high share dips below both 96's and 127's.
- CV: Shape 0 with a Constant into CV at CV amt 127 reaches the spike, and Shape 64 with the Constant as far
  below 0 goes back to the sine (the CV is bipolar); the most negative CV at Shape 0 is the sine, at its
  level; CV amt 0 lets nothing through.
- Level: 0 silent, 64 at 64/110 of 110's peak.
- The glide: with a Constant at In, Shape stepped 0 to 64 and Level 110 to 60, a step every 20 ms: no sample
  moves more than 0.002 from the one before (without the glide a Shape step jumped 0.03 at this level).
- The demo patch: as the LFO moves Shape, the high share goes from below 0.15 to above 0.3.
- Into StrikeFold (dirtyspike-strikefold.pch), an LFO sweeping its Symm over two periods of the fold each way:
  each period of the OscA, the duty (the part above the mean) goes from below 0.2 to above 0.8, and the peak
  is found in the middle of each half of the cycle (at the spike, about 85 deg, and at the turned-over one,
  about 265 deg), at least a fifth of the periods each: deep pulse width modulation, and the spike moved by
  half a cycle and back, not a glide round the cycle.
- The other way round (dirtyspike-angle.pch): the OscA's triangle into StrikeFold, its Symm swept, DirtySpike after it.
  The spikes now glide: each one followed from period to period goes more than 60 deg (about 85 measured) before it
  is gone (81 and 101 measured). With the triangle they move in pairs, apart and together (steps both with the CV
  and against it, a fifth of them at least each way: a pulse width in time); with the OscA's saw they all move one
  way (more than 90 % of the steps), each about a quarter of the cycle, the next one taking over.
Exit code 0 when all hold.
"""
import math
import os
import subprocess
import sys
import tempfile
import wave
from wave import open as wave_open

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.path.join(EMU, "build", "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
BASE = "2 109 8 32 64 110 0 0 0 0 0 "
LFO_CABLE = "0 2 1 0 4 1 1 \n"
FS = 96000


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "s." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml, G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000")))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch]


def period(y):
    """The period in samples and the first rising zero crossing, from the crossings (interpolated)."""
    c = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return (c[-1] - c[0]) / (len(c) - 1), c[0]


def harmonics(y, per, start, count=15):
    """[(amplitude, phase)] of harmonics 1..count, over the whole periods from start."""
    n = int((len(y) - start - 1) // per * per)
    out = []
    for k in range(1, count + 1):
        s = c = 0.0
        w = 2 * math.pi * k / per
        for i in range(n):
            v = y[int(start) + i]
            s += v * math.sin(w * i)
            c += v * math.cos(w * i)
        out.append((2 * math.hypot(s, c) / n, math.atan2(c, s)))
    return out


def high(h):
    """The share of the sound (rms) in the 5th harmonic and up."""
    return math.sqrt(sum(a * a for a, _ in h[4:])) / math.sqrt(sum(a * a for a, _ in h))


def turns(y, per):
    """Turning points a period (where the slope changes sign), over whole periods."""
    n = int(len(y) // per * per)
    d = [y[i] - y[i - 1] for i in range(1, n)]
    d = [v for v in d if abs(v) > 1e-7]
    return sum(1 for i in range(1, len(d)) if (d[i] > 0) != (d[i - 1] > 0)) / (n / per)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if not os.environ.get("G1MODS_NOBUILD"):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True,
                       capture_output=True)
    base = open(os.path.join(HERE, "dirtyspike.pch")).read()
    assert BASE in base and LFO_CABLE in base
    plain = base.replace(LFO_CABLE, "")
    # a Constant (type 43, bipolar) in the LFO's place on CV
    const = lambda v: (base.replace("4 24 0 0 \n", "4 24 0 0 \n5 43 0 25 \n")
                       .replace(LFO_CABLE, "0 2 1 0 5 0 1 \n")
                       .replace("4 24 8 60 1 0 0 0 0 64 0 \n", f"4 24 8 60 1 0 0 0 0 64 0 \n5 43 2 {v} 0 \n")
                       .replace("4 LFOA\n", "4 LFOA\n5 Constant\n"))
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    peak = lambda y: max(abs(v) for v in y)
    db = lambda a, ref: 20 * math.log10(max(a, 1e-12) / ref)

    with tempfile.TemporaryDirectory() as tmp:
        def play(shape, amt=0, level=110, patch=None, seconds=0.6, extra=()):
            p = (patch or plain).replace(BASE, f"2 109 8 {shape} {amt} {level} 0 0 0 0 0 ")
            return record(rom, xml, p, tmp, "--note", "-1", "--seconds", f"{seconds}", *extra)

        still = lambda *a, **k: play(*a, **k)[int(0.1 * FS):]
        direct = record(rom, xml, plain.replace("0 3 0 0 2 0 1 \n0 3 1 0 2 0 1 \n", "0 3 0 0 1 0 1 \n0 3 1 0 1 0 1 \n"),
                        tmp, "--note", "-1", "--seconds", "0.6")[int(0.1 * FS):]
        y0 = still(0)
        per, start = period(y0)
        h = {0: harmonics(y0, per, start)}
        worst = max(db(a, h[0][0][0]) for a, _ in h[0][1:])
        report("Shape 0", abs(peak(y0) / peak(direct) - 1) < 0.005 and worst < -60,
               f"peak {peak(y0):.5f} (an OscA straight out: {peak(direct):.5f}), the loudest harmonic above the 1st {worst:.1f} dB")

        ys = {0: y0}
        for s in (16, 32, 48, 64, 96, 111, 127):
            ys[s] = still(s)
            h[s] = harmonics(ys[s], per, start)
        steps = [high(h[s]) for s in (0, 16, 32, 48, 64)]
        report("Shape 0 to 64", all(b > a for a, b in zip(steps, steps[1:])) and steps[-1] > 0.5 and abs(peak(ys[64]) / peak(y0) - 1) < 0.01,
               "the high share at 0, 16, 32, 48, 64: " + ", ".join(f"{v:.3f}" for v in steps) + f"; the spike's peak {peak(ys[64]) / peak(y0):.3f} of the sine's")
        report("Shape 64, the spike's harmonics", True,
               "3rd to 15th against the 1st: " + " ".join(f"{db(a, h[64][0][0]):.1f}" for a, _ in h[64][2::2]) + " dB")
        t127, t0 = turns(ys[127], per), turns(y0, per)
        report("Shape 127", 0.6 < peak(ys[127]) / peak(y0) < 0.8 and abs(t127 - 6) < 0.1 and abs(t0 - 2) < 0.1 and high(h[0]) < high(h[127]) < high(h[64]),
               f"peak {peak(ys[127]) / peak(y0):.3f} of the sine's, {t127:.2f} turning points a period (the sine {t0:.2f}), high share {high(h[127]):.3f}")
        rel = lambda hh: ((hh[4][1] - 5 * hh[0][1]) + math.pi) % (2 * math.pi) - math.pi   # the 5th's phase against the 1st's
        report("Phase reversal", abs(rel(h[64])) < 0.2 and abs(abs(rel(h[127])) - math.pi) < 0.2 and high(h[111]) < min(high(h[96]), high(h[127])),
               f"the 5th's phase against the 1st's {rel(h[64]):.2f} at 64, {rel(h[127]):.2f} at 127; high share 96 {high(h[96]):.3f}, 111 {high(h[111]):.3f}, 127 {high(h[127]):.3f}")

        # CV: a Constant's 96 is +0.125, a quarter of the CV the range takes (CV amt 127: Shape + CV amt x CV x 4)
        up = still(0, 127, patch=const(96))
        down = still(64, 127, patch=const(32))
        floor = still(0, 127, patch=const(0))
        none = still(0, 0, patch=const(127))
        hu, hd = harmonics(up, per, start), harmonics(down, per, start)
        report("CV", abs(high(hu) - high(h[64])) < 0.03 and high(hd) < 0.03 and abs(peak(floor) / peak(y0) - 1) < 0.005 and high(harmonics(floor, per, start)) < 0.001 and high(harmonics(none, per, start)) < 0.001,
               f"Shape 0 and CV +1/8: high share {high(hu):.3f} (Shape 64: {high(h[64]):.3f}); Shape 64 and CV -1/8: {high(hd):.3f}; "
               f"Shape 0 and the lowest CV: peak {peak(floor):.5f} (no CV: {peak(y0):.5f}); CV amt 0: {high(harmonics(none, per, start)):.4f}")

        quiet, half = still(0, level=0), still(0, level=64)
        report("Level", peak(quiet) < 1e-6 and abs(peak(half) / peak(y0) - 64 / 110) < 0.01,
               f"0: peak {peak(quiet):.7f}; 64: {peak(half) / peak(y0):.4f} of 110's (64/110 = {64 / 110:.4f})")

        # the glide: a Constant (64 units, an eighth) at In, in place of the OscA
        held = plain.replace("1 7 0 7", "1 43 0 7").replace("1 7 10 65 64 64 64 0 0 0 0 0 0", "1 43 2 112 0")
        steps = [a for i in range(16) for a in ("--param-at", f"{0.3 + 0.02 * i:.2f}:1:2:0:{4 * i + 4}")]
        steps += [a for i in range(10) for a in ("--param-at", f"{0.7 + 0.02 * i:.2f}:1:2:2:{105 - 5 * i}")]
        yg = play(0, patch=held, seconds=1.0, extra=steps)[int(0.25 * FS):]
        jump = max(abs(yg[i] - yg[i - 1]) for i in range(1, len(yg)))
        report("Glide", jump < 0.002 and abs(yg[-1]) < 0.8 * abs(yg[0]),
               f"the largest step from a sample to the next {jump:.6f} (the output from {yg[0]:.4f} to {yg[-1]:.4f})")

        demo = record(rom, xml, base, tmp, "--note", "-1", "--seconds", "3.1")[int(0.1 * FS):]
        win = int(4 * per)
        shares = [high(harmonics(demo[i:i + win + 2], per, 0)) for i in range(0, len(demo) - win - 2, int(0.1 * FS))]
        report("The demo", min(shares) < 0.15 and max(shares) > 0.3,
               f"the high share every 0.1 s as the LFO moves Shape: {min(shares):.3f} to {max(shares):.3f}")

        # Into StrikeFold, its Symm swept by an LFO (dirtyspike-strikefold.pch at Symm amt 127, so the LFO's swing
        # is two periods of the fold each way; a 4Output takes StrikeFold, the LFO and the OscA): each period of the
        # OscA, where in it the output peaks and how much of it lies above its mean (the duty)
        pair = (open(os.path.join(HERE, "dirtyspike-strikefold.pch")).read()
                .replace("5 109 8 60 0 0 110 96 0 64 0 \n", "5 109 8 60 0 0 110 96 0 127 0 \n")
                .replace("3 4 0 25 \n", "3 3 0 25 \n").replace("3 4 3 127 0 0 \n", "3 3 4 127 127 127 127 \n")
                .replace("0 3 1 0 5 0 1 \n", "0 3 1 0 4 1 1 \n0 3 2 0 1 0 1 \n").replace("3 2Output\n", "3 4Output\n"))
        assert pair.count("3 3 4 127") == 1, "dirtyspike-strikefold.pch's layout changed"
        pch, wav = (os.path.join(tmp, "p." + e) for e in ("pch", "wav"))
        open(pch, "w").write(pair)
        subprocess.run([BIN, rom, pch, "--wav", wav, "--note", "-1", "--seconds", "3.2"], check=True, capture_output=True,
                       env=dict(os.environ, G1_MODULES_XML=xml, G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000")))
        w = wave.open(wav)
        raw, ch = w.readframes(w.getnframes()), w.getnchannels()
        a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
        out, osc = a[0::ch], a[2::ch]
        ups = [i for i in range(int(0.2 * FS), len(osc)) if osc[i - 1] < 0 <= osc[i]]
        where, duty = [], []
        for s, e in zip(ups, ups[1:]):
            cyc = out[s:e]
            m = sum(cyc) / len(cyc)
            where.append(360 * max(range(len(cyc)), key=lambda i: cyc[i]) / len(cyc))
            duty.append(sum(1 for v in cyc if v > m) / len(cyc))
        first = sum(1 for d in where if 45 <= d < 135) / len(where)
        second = sum(1 for d in where if 225 <= d < 315) / len(where)
        report("Into StrikeFold, Symm swept", min(duty) < 0.2 and max(duty) > 0.8 and first > 0.2 and second > 0.2,
               f"over {len(where)} periods: the duty from {min(duty):.2f} to {max(duty):.2f}; the peak in the first half's "
               f"middle (45-135 deg) {first:.0%} of them, in the second's (225-315) {second:.0%}, elsewhere {1 - first - second:.0%}")

        # The other way round (dirtyspike-angle.pch): the OscA's triangle into StrikeFold (Fold 88, just past its first
        # folds), its Symm swept by the LFO (Symm amt 127 here), and DirtySpike's spike made of what comes out. Each
        # period of the OscA, the spikes (the points where the output is above half its peak and highest around)
        # are followed from one period to the next (the nearest of the same sign, within 15 deg): how far one goes
        # (the span of its way), and whether they move with the CV or against it. Then the same with the OscA's saw.
        def angle(wave):
            p = (open(os.path.join(HERE, "dirtyspike-angle.pch")).read()
                 .replace("5 109 8 88 0 0 110 96 0 64 0 \n", "5 109 8 88 0 0 110 96 0 127 0 \n")
                 .replace("1 7 10 65 64 64 64 1 0 0 0 0 0 \n", f"1 7 10 65 64 64 64 {wave} 0 0 0 0 0 \n")
                 .replace("3 4 0 20 \n", "3 3 0 20 \n").replace("3 4 3 127 0 0 \n", "3 3 4 127 127 127 127 \n")
                 .replace("0 3 1 0 2 0 1 \n", "0 3 1 0 4 1 1 \n0 3 2 0 1 0 1 \n").replace("3 2Output\n", "3 4Output\n"))
            assert p.count("3 3 4 127") == 1 and f"64 64 64 {wave} 0" in p, "dirtyspike-angle.pch's layout changed"
            open(pch, "w").write(p)
            subprocess.run([BIN, rom, pch, "--wav", wav, "--note", "-1", "--seconds", "3.2"], check=True, capture_output=True,
                           env=dict(os.environ, G1_MODULES_XML=xml, G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000")))
            w = wave_open(wav)
            raw, ch = w.readframes(w.getnframes()), w.getnchannels()
            a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
            out, lfo, osc = a[0::ch], a[1::ch], a[2::ch]
            top = max(abs(v) for v in out)
            ups = [i for i in range(int(0.2 * FS), len(osc)) if osc[i - 1] < 0 <= osc[i]]
            near = lambda d: (d + 180) % 360 - 180
            ways, ended, along, against, last, last_cv = [], [], 0, 0, None, None
            for s, e in zip(ups, ups[1:]):
                c = [v / top for v in out[s:e]]
                n = len(c)
                m = [abs(v) for v in c]
                at = [(360 * i / n, c[i] > 0) for i in range(n) if m[i] >= 0.5 and m[i] >= m[i - 1] and m[i] >= m[(i + 1) % n]]
                cv = sum(lfo[s:e]) / (e - s)
                kept = []
                for pos, up in at:
                    same = [w_ for w_ in ways if w_[1] == up and abs(near(pos - w_[0])) < 15]
                    if same:
                        w_ = min(same, key=lambda w_: abs(near(pos - w_[0])))
                        d = near(pos - w_[0])
                        if abs(d) > 0.3 and abs(cv - last_cv) > 1e-5:
                            along, against = (along + 1, against) if (d > 0) == (cv > last_cv) else (along, against + 1)
                        w_[2] += d
                        w_[3], w_[4] = min(w_[3], w_[2]), max(w_[4], w_[2])
                        w_[0] = pos
                        ways.remove(w_)
                        kept.append(w_)
                    else:
                        kept.append([pos, up, 0.0, 0.0, 0.0])
                ended += ways
                ways, last_cv = kept, cv
            spans = sorted(w_[4] - w_[3] for w_ in ended + ways)
            return spans[-1], along / max(1, along + against), len(ups) - 1

        span_t, with_t, periods = angle(1)
        span_s, with_s, _ = angle(2)
        report("Angle the other way round", span_t > 60 and 0.2 < with_t < 0.8 and span_s > 60 and min(with_s, 1 - with_s) < 0.1,
               f"over {periods} periods, a spike goes {span_t:.0f} deg at most from the triangle and {span_s:.0f} from the saw "
               f"before it is gone; with the triangle {with_t:.0%} of the steps go with the CV (the spikes come in pairs that "
               f"move apart and together: a pulse width in time), with the saw {with_s:.0%} (all one way: the spikes march "
               f"round, each about a quarter of the cycle, the next taking over)")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
