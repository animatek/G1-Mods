#!/usr/bin/env python3
"""Checks DirtySpike B (frame8's variant 44, DirtySpkB) in G1-Emu with the G1-Mods ROM, and against DirtySpike.

    modules/dirtyspike-b/check_dirtyspike_b.py

B is DirtySpike with another protection for a moved spike (dirtyspike-b.asm's header; the float reference
tools/dirtyspike_b_model.py in the work repo). Its cases are DirtySpike's (check_dirtyspike.py), on B's patches:
dirtyspike-b.pch (an OscA's sine into In, an LFO into CV, Out on outputs 1 and 2, Angle 127, Drive 0) and
dirtyspike-b-ab.pch (one OscA into B, module 2, and into a DirtySpike, module 6, an LFO on both Angle CVs, B on
output 1 and DirtySpike on 2), where the angle cases put a 4Output (1 B, 2 the LFO or a Constant, 3 the OscA).
- Shape 0 to 127, the phase reversal, CV, Level, the glides, the demo: as DirtySpike's (Angle 127, Drive 0).
- The first DirtySpike: at Angle 127 (and Drive 0) B's output is the first DirtySpike's (G1-Mods 3558474, built
  from Git into a scratch ROM, its subtype 42) word for word, Shape 0, 32, 64, 96, 111, 127 and the demo with its
  LFO. G1MODS_NOFIRST=1 leaves it out (no Git).
- B against DirtySpike in the same ROM (dirtyspike-b-ab.pch): word for word at Angle 127 for Shape 0-127 and with
  Angle CV pushing past the top; below it they differ only where a spike is moved.
- The formula: for Shape 0, 32, 64, 100, 127 and Angle 127, 96, 64, 20, 0 the output is B's formula for the OscA's
  own samples (shaper() here: the model's spike_b() as the code makes it, R a sample late, e held to 1, R to
  1/256..1), within 1 % of the full level.
- Angle swept (the sine and the saw), Angle CV both ways, Drive, the saw for the record, knobs moving (both
  modules of dirtyspike-b-ab.pch, no HANG): as DirtySpike's, a spike being a point above 0.3 of the output's peak
  (B's moved spike is lower). With the saw only where the spikes are is held: B's step follower takes the saw's
  jump and holds it up for about 125 samples, and a moved spike in them is rounded away (printed: the periods
  with both spikes and where the positive one was seen).
- No noise: an OscA's sine at 82, 330 and 1319 Hz at Shape 64, and at 330 Hz at Shape 32 and 127, each at Angle
  127, 100 and 70: the energy off the harmonics no more than 4 dB over B's formula's for a pure sine, and under
  -40 dB at 330 Hz below Angle 127; printed beside it DirtySpike's in the bench (the same patch, subtype 42) and
  the first formula's (no protection), and the moved spike's peak, B's and DirtySpike's.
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
BASE = "2 109 8 32 64 110 127 0 0 0 0 "
LFO_CABLE = "0 2 1 0 4 1 1 \n"
FS = 96000


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "s." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    return channels(rom, xml, patch, tmp, *extra)[0]


def record_ch(rom, xml, patch, tmp, c, seconds="0.9"):
    return channels(rom, xml, patch, tmp, "--note", "-1", "--seconds", seconds)[c]


words = lambda y: [round(v * 2 ** 23) for v in y[int(0.1 * FS):]]


def channels(rom, xml, patch, tmp, *extra):
    """Every output channel of a run (G1_HANGCHECK on: a HANG ends the run with exit code 3, and so the check)."""
    pch, wav = (os.path.join(tmp, "s." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    r = subprocess.run([BIN, rom, pch, "--wav", wav, *extra], capture_output=True,
                       env=dict(os.environ, G1_MODULES_XML=xml, G1_HANGCHECK="1",
                                G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000")))
    if r.returncode or b"HANG" in r.stdout + r.stderr:
        raise SystemExit(f"g1patchtest: exit {r.returncode}: {(r.stdout + r.stderr).decode(errors='replace')[-800:]}")
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return [a[c::ch] for c in range(ch)]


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


NOISE_N = 1 << 17


def fft(x):
    """An in-place radix-2 FFT of a list of complex numbers (its length a power of 2)."""
    n, j = len(x), 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            x[i], x[j] = x[j], x[i]
    size = 2
    while size <= n:
        half = size // 2
        w = [complex(math.cos(2 * math.pi * k / size), -math.sin(2 * math.pi * k / size)) for k in range(half)]
        for start in range(0, n, size):
            for k in range(half):
                a, b = x[start + k], x[start + k + half] * w[k]
                x[start + k], x[start + k + half] = a + b, a - b
        size *= 2
    return x


def exact_period(y):
    """The period in samples, to a small fraction of a sample: the least-squares line through every rising zero
    crossing (interpolated) of the run."""
    c = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    n = len(c)
    mk, mc = (n - 1) / 2, sum(c) / n
    return sum((k - mk) * (v - mc) for k, v in enumerate(c)) / sum((k - mk) ** 2 for k in range(n))


def off_harmonic(y, f0):
    """dB of the sound (mean taken out, Blackman window) more than 4 bins from every harmonic k f0, k >= 1
    (tools/dirtyspike_aa_model.py's measure; f0 must be exact, or the high harmonics count as noise)."""
    n = len(y)
    m = sum(y) / n
    win = [0.42 - 0.5 * math.cos(2 * math.pi * i / (n - 1)) + 0.08 * math.cos(4 * math.pi * i / (n - 1)) for i in range(n)]
    x = fft([complex((v - m) * w) for v, w in zip(y, win)])
    on = off = 0.0
    for b in range(1, n // 2 + 1):
        f, e = b * FS / n, abs(x[b]) ** 2
        k = round(f / f0)
        if abs(f - max(k, 1) * f0) < 4 * FS / n:
            on += e
        else:
            off += e
    return 10 * math.log10(max(off, 1e-30) / (on + off))


def turns(y, per):
    """Turning points a period (where the slope changes sign), over whole periods."""
    n = int(len(y) // per * per)
    d = [y[i] - y[i - 1] for i in range(1, n)]
    d = [v for v in d if abs(v) > 1e-7]
    return sum(1 for i in range(1, len(d)) if (d[i] > 0) != (d[i - 1] > 0)) / (n / per)


# ---- Angle, Drive, knobs moving (dirtyspike-b-ab.pch) ----

ANGLE_TOP, ANGLE_SCALE = 0x100800, 16545  # build.py's: Angle's word tau / 512, tau = (ANGLE_TOP - value * ANGLE_SCALE) / 2^23
# a spike is a point above this share of the output's peak: B's moved spike is lower than DirtySpike's (half its
# full height at 350 Hz, where DirtySpike's is 0.6), so the half DirtySpike's check takes would miss it
SPIKE = 0.3
AB = "dirtyspike-b-ab.pch"
TRIANGLE = (0.617, 0.2167, -0.1209, 0.2474)


# the moved spike's protection (build.py's, from tools/dirtyspike_b_model.py in the work repo, the float reference)
P, DEC, RMIN = 16.0, 1 - 1 / 32, 2 ** -8


def shaper(us, s, L, protect=True):
    """B's formula (dirtyspike-b.asm's header; the model's spike_b() and shape()) in floats over a run of samples
    us (u before the limiter), s = Shape / 127, L Angle's level, held; as the code makes it: the step's peak
    (doubled) held to 1, e = p stepP2, R = r / 256 from one Newton step a sample (held to 1/256..1, the Huber
    taking the sample before's), s = min(1, w r). protect=False: the first formula (p = 0), the first DirtySpike's."""
    t, cc = min(max(2 * s, 0.0), 1.0), min(max(2 * s - 1, 0.0), 1.0)
    alpha = t * t
    p = min(1.0, P * (1 - abs(L))) if protect else 0.0
    out, u1, peak2, R = [], None, 0.0, 1.0
    for u in us:
        u = max(-1.0, min(1.0, u))
        step = abs(u - u1) if u1 is not None else 0.0
        u1 = u
        peak2 = min(1.0, max(2 * step, peak2 * DEC))
        e = p * peak2
        R0 = R
        R = min(1.0, max(RMIN, R0 * (2 - 4 * min(1.0, 128 * e * R0))))

        def f(d):
            v = max(0.0, 1 - abs(d))
            w = max(0.0, v + e - 1)
            vk = v - w * min(1.0, 256 * w * R0)
            return v * (1 - alpha * (1 - vk * vk)) ** 15
        big_s = f(u - L) - f(u + L)
        tri = sum(c * u ** k for c, k in zip(TRIANGLE, (1, 3, 7, 15)))
        out.append(big_s + cc * (tri - 1.5 * big_s))
    return out


def level_of(angle, amt=0, cv=0.0):
    """L for Angle's value, Angle amt and the CV word, held to -1..1 as the limiter holds -L."""
    tau = ((ANGLE_TOP - angle * ANGLE_SCALE) >> 9 << 9) / 2 ** 23      # Angle's glide stops at 512 times its word
    return max(-1.0, min(1.0, 8 * (amt / 128 * cv - tau)))


def model_spikes(saw, L):
    """[(degrees, positive)] where the formula puts the spikes: u = L positive, u = -L negative (the sine's u
    is sin of the phase from its rising zero crossing, the saw's -1 to 1 from its jump)."""
    if saw:
        return [((L + 1) * 180, True), ((1 - L) * 180, False)]
    a, b = math.degrees(math.asin(L)), math.degrees(math.asin(-L))
    return [(a % 360, True), ((180 - a) % 360, True), (b % 360, False), ((180 - b) % 360, False)]


near = lambda d: (d + 180) % 360 - 180


def angle_patch(wave=0, shape=64, angle=64, amt=64, drive=0, cv_const=None, gain=None):
    """dirtyspike-b-ab.pch with a 4Output: 1 B, 2 the LFO (or a Constant), 3 the OscA; the OscA's waveform
    (0 sine, 2 saw) and B's knobs as given; an Amplifier (gain) before In (B's alone: DirtySpike keeps the OscA)."""
    p = (open(os.path.join(HERE, AB)).read()
         .replace("3 4 0 19 \n", "3 3 0 19 \n").replace("3 4 3 127 0 0 \n", "3 3 4 127 127 127 127 \n")
         .replace("0 3 1 0 6 0 1 \n", "0 3 1 0 4 1 1 \n0 3 2 0 1 0 1 \n")
         .replace("1 7 10 65 64 64 64 0 0", f"1 7 10 65 64 64 64 {wave} 0")
         .replace("2 109 8 64 0 110 64 64 0 0 0 \n", f"2 109 8 {shape} 0 110 {angle} {amt} {drive} 0 0 \n"))
    assert p.count("3 3 4 127") == 1 and f"110 {angle} {amt} {drive} 0 0" in p, "dirtyspike-b-ab.pch's layout changed"
    if cv_const is not None:      # a Constant (bipolar) in the LFO's place on Angle CV and on output 2
        p = (p.replace("[/ModuleDump]", "7 43 1 0 \n[/ModuleDump]", 1).replace("0 2 2 0 4 1 1 \n", "0 2 2 0 7 0 1 \n")
             .replace("0 3 1 0 4 1 1 \n", "0 3 1 0 7 0 1 \n")
             .replace("[/ParameterDump]", f"7 43 2 {cv_const} 0 \n[/ParameterDump]", 1)
             .replace("6 DirtySpike\n", "6 DirtySpike\n7 Constant\n"))
    if gain is not None:          # an Amplifier (x 2^((gain - 64) / 32)) between the OscA and In
        p = (p.replace("[/ModuleDump]", "8 81 1 6 \n[/ModuleDump]", 1)
             .replace("0 2 0 0 1 0 1 \n", "0 8 0 0 1 0 1 \n0 2 0 0 8 0 1 \n", 1)
             .replace("[/ParameterDump]", f"8 81 1 {gain} \n[/ParameterDump]", 1)
             .replace("6 DirtySpike\n", "6 DirtySpike\n8 Amplifier\n"))
    return p


def periods(osc, saw, skip=int(0.2 * FS)):
    """The starts of the OscA's periods: the sine's rising zero crossings, the saw's jumps."""
    if not saw:
        return [i for i in range(skip, len(osc)) if osc[i - 1] < 0 <= osc[i]]
    pp, starts = max(osc) - min(osc), []
    for i in range(skip, len(osc)):
        if osc[i] - osc[i - 2] < -0.5 * pp and (not starts or i - starts[-1] > 10):
            starts.append(i)
    return starts


def spikes(out, a, b, top):
    """[(degrees, positive, height)]: the points of a period above SPIKE of the output's peak and highest around."""
    c = out[a:b]
    n, m = len(c), [abs(v) for v in c]
    return [(360 * i / n, c[i] > 0, m[i] / top) for i in range(n) if m[i] >= SPIKE * top and m[i] >= m[i - 1] and m[i] >= m[(i + 1) % n]]


def angle_cases(rom, xml, tmp, report):
    run = lambda *a, seconds=0.4, extra=(), **k: channels(rom, xml, angle_patch(*a, **k), tmp, "--note", "-1",
                                                           "--seconds", f"{seconds}", *extra)

    # The formula, the OscA's own samples through it (the outputs read the word times g, about a half: g from
    # the OscA's peak, which is a quarter of the word; Out is a sample after the OscA)
    worst, where = 0.0, None
    for shape in (0, 32, 64, 100, 127):
        for angle in (127, 96, 64, 20, 0):
            out, _, osc = run(0, shape, angle, 0)[:3]
            g = max(osc) / 0.25
            ref = shaper([4 * v / g for v in osc], shape / 127, level_of(angle))
            e = max(abs(out[i] - g * 0.25 * ref[i - 1]) for i in range(int(0.1 * FS), len(out))) / (g * 0.25)
            if e > worst:
                worst, where = e, (shape, angle)
    report("The formula", worst < 0.01,
           f"Shape 0-127 by Angle 127-0, 25 runs: the output within {worst:.4f} of the full level of the formula's "
           f"(the worst at Shape {where[0]}, Angle {where[1]})")

    # Angle swept by the LFO (Angle 64, Angle amt 64: L from -1 to 1), with the sine and with the saw
    for saw in (False, True):
        out, lfo, osc = run(2 if saw else 0, seconds=3.2)[:3]
        top = max(abs(v) for v in out)
        starts = periods(osc, saw)
        rows = []
        for a, b in zip(starts, starts[1:]):
            L = level_of(64, 64, 2 * sum(lfo[a:b]) / (b - a))       # the CV word: the output reads half of it
            pk = spikes(out, a, b, top)
            if saw:
                # the jump crosses every level, and its step widens the bumps of the samples it is the step
                # of (the jump's and the next, Out a sample later): a wide bump there, left out
                pk = [p for p in pk if 6 < p[0] < 356]
            rows.append((L, pk))
        err, count_ok, inner, steps, together, apart = 0.0, 0, 0, [], 0, 0
        for L, pk in rows:
            if 0.05 < abs(L) < 0.97:
                inner += 1
                count_ok += len(pk) == (2 if saw else 4) and sum(s for _, s, _ in pk) == (1 if saw else 2)
                for d, s, _ in pk:
                    err = max(err, min(abs(near(d - m)) for m, ms in model_spikes(saw, L) if ms == s))
        for (l0, p0), (l1, p1) in zip(rows, rows[1:]):
            for d, s, _ in p1:
                c = [near(d - e) for e, t, _ in p0 if t == s]
                if c:
                    step = min(c, key=abs)
                    if abs(step) < 20:
                        steps.append(abs(step))
                        # the sine's first positive spike (the one before 90 deg while L > 0) and the saw's
                        # positive one move with L; the sine's other moves against it (the pair apart)
                        if s and abs(l1 - l0) > 1e-4 and abs(step) > 0.2 and 0.05 < l1 < 0.97 and (saw or d < 90):
                            together += (step > 0) == (l1 > l0)
                            apart += (step > 0) != (l1 > l0)
        pos = [d for _, pk in rows for d, s, _ in pk if s]
        heights = {}
        for L, pk in rows:
            if pk:
                heights.setdefault(round(L * 4) / 4, []).append(max(h for _, _, h in pk))
        name = "saw" if saw else "sine"
        # the saw: B's step follower takes the jump (about 1 a sample over three samples) and holds it up, so a
        # moved spike in the samples after the jump (about 125 at 1/32 a sample) is rounded away: printed, held to
        # nothing but its place (B's limit, module.json's notes)
        good = err < 5 and max(steps) < 6 and together > 0.9 * (together + apart)
        report(f"Angle swept, the {name}", good and (saw or (count_ok > 0.95 * inner and min(pos) < 10 and max(pos) > 350)),
               f"{len(rows)} periods: every spike within {err:.1f} deg of where the formula puts it; "
               f"{count_ok} of {inner} periods with L in 0.05-0.97 have {'one spike of each sign' if saw else 'two of each sign'}; "
               f"the positive spikes seen from {min(pos):.0f} to {max(pos):.0f} deg; the largest move from a period to the "
               f"next {max(steps):.1f} deg; {together} of {together + apart} steps of the {'positive spike' if saw else 'first spike of the positive pair'} "
               f"go with L; the peak against L: " + " ".join(f"{k:+.2f} {min(v):.2f}" for k, v in sorted(heights.items())))

    # Angle CV both ways, held: a Constant beyond the range is the top's or the bottom's words; half way, the spike
    # where the formula puts it; Angle amt 0 nothing
    def same(x, y):
        """Word for word, at the lag (a few samples) the two runs' starts differ by: the boot does not put the
        OscA's phase at the same sample in every run."""
        x, y = words(x), words(y)
        n = min(len(x), len(y))      # slices of one length at every lag (a positive lag cut y's short)
        return any(x[16:n - 16] == y[16 + lag:n - 16 + lag] for lag in range(-8, 9))
    top_, bottom, mid = (run(0, 64, a, 0, cv_const=64)[0] for a in (127, 0, 64))   # the Constant at 0
    over = run(0, 64, 64, 127, cv_const=127)[0]
    under = run(0, 64, 64, 127, cv_const=0)[0]
    none = run(0, 64, 64, 0, cv_const=127)[0]
    out, cvw, osc = run(0, 64, 64, 64, cv_const=96)[:3]
    cv = 2 * sum(cvw[int(0.1 * FS):]) / len(cvw[int(0.1 * FS):])
    half = level_of(64, 64, cv)
    s0 = periods(osc, False)
    first = [min((d for d, s, _ in spikes(out, a, b, max(abs(v) for v in out)) if s), default=None) for a, b in zip(s0, s0[1:])]
    report("Angle CV", same(over, top_) and same(under, bottom) and same(none, mid)
           and all(f is not None and abs(near(f - model_spikes(False, half)[0][0])) < 5 for f in first),
           f"Angle 64 with a Constant +1/4 at Angle amt 127 is Angle 127 word for word, -1/4 Angle 0, Angle amt 0 Angle 64; "
           f"+1/8 at Angle amt 64 takes L to {half:+.3f}: the first spike at {min(first):.1f}-{max(first):.1f} deg "
           f"(the formula: {model_spikes(False, half)[0][0]:.1f})")

    # The saw, for the record: its jump crosses every level in a sample, so it aliases whatever the spike does
    rows = []
    for angle in (127, 100, 70):
        out, _, osc = run(2, 64, angle, 0, seconds=0.2 + NOISE_N / FS)[:3]
        out, osc = out[-NOISE_N:], osc[-NOISE_N:]
        f0 = FS / exact_period(osc)
        rows.append(f"Angle {angle} {off_harmonic(out, f0):.1f}")
    report("The saw", True, f"an OscA's saw at {f0:.1f} Hz into Shape 64, off the harmonics (dB): " + ", ".join(rows)
           + f"; the saw itself {off_harmonic(osc, f0):.1f}")

    # Drive: an Amplifier before In at 25, 50, 75, 100, 150 %, the spike at Drive 0 and at the Drive that fills
    full = run(0, 64, 127, 0, gain=64)
    per, start = period(full[2][int(0.1 * FS):])
    spike = lambda y: (max(abs(v) for v in y[int(0.1 * FS):]), high(harmonics(y[int(0.1 * FS):], per, start)))
    ref = spike(full[0])
    rows, good = [], True
    for pct, gain in ((25, 0), (50, 32), (75, 51), (100, 64), (150, 83)):
        p = 2 ** ((gain - 64) / 32)
        drive = max(0, min(127, math.ceil(127 * (1 / p - 1) / 3)))
        flat, driven = spike(run(0, 64, 127, 0, gain=gain)[0]), spike(run(0, 64, 127, 0, gain=gain, drive=drive)[0])
        rows.append(f"{pct} %: Drive 0 peak {flat[0] / ref[0]:.2f} high {flat[1]:.2f}, Drive {drive} peak {driven[0] / ref[0]:.2f} high {driven[1]:.2f}")
        if pct < 100:
            good &= abs(driven[0] / ref[0] - 1) < 0.05 and abs(driven[1] - ref[1]) < 0.05
        if pct <= 50:
            good &= flat[0] / ref[0] < 0.2
        if pct > 100:
            good &= driven[0] <= ref[0] * 1.001
    report("Drive", good, f"the full level's spike: high share {ref[1]:.2f}; " + "; ".join(rows))

    # Knobs moving, both DirtySpikes, every 50 ms for 2 s (the six parameters round), the LFO on Angle CV
    rnd, moves = 12345, []
    for k in range(40):
        for module in (2, 6):
            rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
            moves += ["--param-at", f"{0.3 + 0.05 * k:.2f}:1:{module}:{k % 6}:{rnd % 128}"]
    moves += [a for module in (2, 6) for a in ("--param-at", f"2.35:1:{module}:2:110", "--param-at", f"2.35:1:{module}:5:0",
                                               "--param-at", f"2.35:1:{module}:0:64")]
    chans = channels(rom, xml, open(os.path.join(HERE, AB)).read(), tmp, "--note", "-1",
                     "--seconds", "3.0", *moves)
    tail = [max(abs(v) for v in c[int(2.6 * FS):]) for c in chans[:2]]
    report("Knobs moving", min(tail) > 0.02,
           f"{len(moves) // 2} knob moves on B and DirtySpike over 2 s with the LFO on Angle CV: no HANG, and after them "
           f"both still sound (peaks {tail[0]:.3f}, {tail[1]:.3f})")


FIRST = "3558474"                        # the first DirtySpike with Angle (R16), before the protection


def first_case(rom, xml, tmp, report, plain, base):
    """Angle 127: the first DirtySpike's words, from its commit built into a scratch ROM (git archive)."""
    if os.environ.get("G1MODS_NOFIRST"):
        return
    old = os.path.join(tmp, "first")
    os.mkdir(old)
    tree = subprocess.run(["git", "-C", ROOT, "archive", FIRST], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", old], input=tree, check=True)
    index = os.path.join(ROOT, "out", "dspasm-index.txt")
    if os.path.exists(index):
        os.symlink(os.path.realpath(index), os.path.join(old, "out", "dspasm-index.txt"))
    old_rom = os.path.join(old, "out", "rom-first.bin")
    subprocess.run([sys.executable, "-I", os.path.join(old, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), old_rom], check=True, capture_output=True)

    def differ(patch):
        """Samples that differ at the best lag (the boots put the OscA's phase some samples apart)."""
        x, y = ([round(v * 2 ** 23) for v in record(r, xml, p, tmp, "--note", "-1", "--seconds", "0.9")[int(0.1 * FS):]]
                for r, p in ((rom, patch), (old_rom, patch.replace("2 1 44 \n", "2 1 42 \n"))))
        return min(sum(a != b for a, b in zip(x[64 + lag:len(x) - 64 + lag], y[64:len(y) - 64])) for lag in range(-64, 65))
    rows = [(f"Shape {sh}", differ(plain.replace(BASE, f"2 109 8 {sh} 0 110 127 0 0 0 0 "))) for sh in (0, 32, 64, 96, 111, 127)]
    rows.append(("the demo", differ(base)))
    report("The first DirtySpike", all(d == 0 for _, d in rows),
           f"Angle 127, Drive 0 against {FIRST}'s ROM, samples that differ over 0.8 s: "
           + ", ".join(f"{w} {d}" for w, d in rows))


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if not os.environ.get("G1MODS_NOBUILD"):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True,
                       capture_output=True)
    base = open(os.path.join(HERE, "dirtyspike-b.pch")).read()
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
        def play(shape, amt=0, level=110, patch=None, seconds=0.6, extra=(), angle=127):
            p = (patch or plain).replace(BASE, f"2 109 8 {shape} {amt} {level} {angle} 0 0 0 0 ")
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
        # Drive stepped from 0 to 126 at Shape 0, In held: u from 0.75 up to the top (held at 1), no step (it glides)
        steps = [a for i in range(21) for a in ("--param-at", f"{0.3 + 0.02 * i:.2f}:1:2:5:{6 * i + 6}")]
        yd = play(0, patch=held, seconds=1.0, extra=steps)[int(0.25 * FS):]
        djump = max(abs(yd[i] - yd[i - 1]) for i in range(1, len(yd)))
        # Angle stepped from 127 to 0 at Shape 0 (u = 0.75: the level passes it, the wave turned over) and at
        # Shape 64 (both spikes pass the held u, at L = u and L = -u)
        steps = [a for i in range(32) for a in ("--param-at", f"{0.3 + 0.02 * i:.2f}:1:2:3:{124 - 4 * i}")]
        yo = play(0, patch=held, seconds=1.0, extra=steps)[int(0.25 * FS):]
        ya = play(64, patch=held, seconds=1.0, extra=steps)[int(0.25 * FS):]
        ajump = max(abs(y[i] - y[i - 1]) for y in (yo, ya) for i in range(1, len(y)))
        report("Glide", jump < 0.002 and abs(yg[-1]) < 0.8 * abs(yg[0]) and djump < 0.002 and yd[-1] > 1.2 * yd[0] > 0
               and ajump < 0.002 and abs(yo[-1] + yo[0]) < 0.01 * abs(yo[0])
               and max(ya) > 0.9 * peak(y0) and min(ya) < -0.9 * peak(y0),
               f"Shape and Level stepped: the largest step from a sample to the next {jump:.6f} (the output from "
               f"{yg[0]:.4f} to {yg[-1]:.4f}); Drive stepped 0 to 126: {djump:.6f} (from {yd[0]:.4f} to {yd[-1]:.4f}); "
               f"Angle stepped 127 to 0: {ajump:.6f}, at Shape 0 from {yo[0]:.4f} to {yo[-1]:.4f} (turned over), at "
               f"Shape 64 the spikes passing at {max(ya) / peak(y0):.3f} and {min(ya) / peak(y0):.3f} of the full level")

        demo = record(rom, xml, base, tmp, "--note", "-1", "--seconds", "3.1")[int(0.1 * FS):]
        win = int(4 * per)
        shares = [high(harmonics(demo[i:i + win + 2], per, 0)) for i in range(0, len(demo) - win - 2, int(0.1 * FS))]
        report("The demo", min(shares) < 0.15 and max(shares) > 0.3,
               f"the high share every 0.1 s as the LFO moves Shape: {min(shares):.3f} to {max(shares):.3f}")

        # No noise: the energy off the sine's harmonics, the OscA straight into In and onto output 2, against the
        # formula's for a pure sine at the OscA's pitch
        straight = plain.replace("0 3 1 0 2 0 1 \n", "0 3 1 0 1 0 1 \n")
        rows, good, peaks = [], True, []
        for pitch, shape in ((40, 64), (64, 64), (88, 64), (64, 32), (64, 127)):
            row = []
            for angle in (127, 100, 70):
                p = straight.replace("1 7 10 65 64", f"1 7 10 {pitch} 64").replace(BASE, f"2 109 8 {shape} 0 110 {angle} 0 0 0 0 ")
                res = {}
                for sub in (44, 42):
                    out, osc = channels(rom, xml, p.replace("2 1 44 \n", f"2 1 {sub} \n"), tmp, "--note", "-1",
                                        "--seconds", f"{0.2 + NOISE_N / FS:.2f}")[:2]
                    out, osc = out[-NOISE_N:], osc[-NOISE_N:]
                    f0 = FS / exact_period(osc)
                    res[sub] = (off_harmonic(out, f0), max(abs(v) for v in out) / max(abs(v) for v in osc))
                sine = [math.sin(2 * math.pi * f0 * i / FS) for i in range(NOISE_N)]
                bench, ideal = res[44][0], off_harmonic(shaper(sine, shape / 127, level_of(angle)), f0)
                first = off_harmonic(shaper(sine, shape / 127, level_of(angle), False), f0)
                good &= bench < ideal + 4 and (bench < -40 or angle == 127 or pitch != 64)
                row.append(f"Angle {angle} {bench:.1f} ({ideal:.1f}; DirtySpike {res[42][0]:.1f}; first {first:.1f})")
                if shape == 64 and angle < 127:
                    peaks.append(f"{f0:.0f} Hz Angle {angle} {res[44][1]:.2f}/{res[42][1]:.2f}")
            rows.append(f"Shape {shape} {f0:.1f} Hz (the OscA itself {off_harmonic(osc, f0):.1f}): " + ", ".join(row))
        report("No noise", good, "off the harmonics, dB, B in the bench (B's formula's; DirtySpike in the bench; the first "
               "formula's): " + "; ".join(rows))
        report("The moved spike's peak", True, "the output's peak against the OscA's, Shape 64, B/DirtySpike: " + ", ".join(peaks))

        # B against DirtySpike in the same ROM (dirtyspike-b-ab.pch: B on output 1, DirtySpike on 2, one OscA):
        # word for word at the top of Angle, also with Angle CV pushing past it; below it a moved spike differs
        ab = open(os.path.join(HERE, AB)).read()
        both = lambda knobs: ab.replace("2 109 8 64 0 110 64 64 0 0 0 \n", f"2 109 8 {knobs} 0 0 \n").replace(
            "6 109 8 64 0 110 64 64 0 0 0 \n", f"6 109 8 {knobs} 0 0 \n")
        rows, good = [], True
        for knobs in ("0 0 110 127 0 0", "32 0 110 127 0 0", "64 0 110 127 0 0", "96 0 110 127 0 0", "111 0 110 127 0 0",
                      "127 0 110 127 0 0", "64 0 110 127 127 0", "64 0 110 100 0 0", "64 0 110 70 0 0"):
            bo, do = (record_ch(rom, xml, both(knobs), tmp, c) for c in (0, 1))
            n = sum(x != y for x, y in zip(words(bo), words(do)))
            top = knobs.split()[3] == "127" and knobs.split()[4] == "0"    # Angle amt 127: the LFO takes it below
            good &= (n == 0) == top
            rows.append(f"{knobs}: {n}")
        report("B against DirtySpike", good, "Shape, CV amt, Level, Angle, Angle amt, Drive (the LFO on both Angle CVs): "
               "the same at the top of Angle, different where a spike is moved; samples that differ of "
               f"{len(words(bo))}: " + "; ".join(rows))

        first_case(rom, xml, tmp, report, plain, base)
        angle_cases(rom, xml, tmp, report)

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
