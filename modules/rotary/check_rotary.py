#!/usr/bin/env python3
"""Checks Rotary (frame8's variant 31) in G1-Emu with the G1-Mods ROM.

    modules/rotary/check_rotary.py

rotary.pch: a MasterOsc into a TZFM (a sine of a quarter of the scale), the TZFM into In, Left
and Right to the outputs; the TZFM's Pitch sets the sine. What comes out is followed in short
stretches: its level (the tremolo) and its phase against a steady sine (the pitch's rise and fall).
- Stopped, Doppler and Tremolo 0: the sine as it went in, the same left and right.
- Tremolo alone, fast: a high sine (the horn) swells 6.7 times a second between 1 and 1 less the
  tremolo (20 dB at 127), left and right opposite; a low one (the drum) 5.8 times, less deep (0.53
  of the horn's dB), the same in both.
- Doppler alone, fast: the high sine's pitch swings by the delay's swing (by the root of the knob),
  left and right opposite; the low one's by the drum's share.
- Slow: 0.8 turns a second. Rate 0 and 127: half and one and a half of fast.
- Speed from slow to fast while it plays: the horn's speed after 0.37 s is 63 % of the way, the
  drum's after 1.5 s; Accel halves the time each 32 steps: the horn's 1.49 s at 0, the drum's 0.38 s
  at 127.
- A high level at Fast with Speed at stop: fast.
- Horn 0 and Drum 0: only the other half, at what a split at 800 Hz leaves of the sine.
- No note off needed; nothing in In: silence.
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
BASE = "1 109 8 1 64 64 50 64 100 100 0 "       # Rotary's line in rotary.pch's ParameterDump
SINE = "5 109 8 64 64 0 0 0 0 0 0 "             # the TZFM's
PATH = 0.4951                                   # the way out of the synth: half, by the output module's 127 of 128
hz = lambda note: 440 * 2 ** ((note - 69) / 12)
fall = lambda v, share=1: 1 - 10 ** (-share * 20 * v / 127 / 20)     # Tremolo: the level's fall, horn (share 1) or drum
swing_of = lambda v: 0.45 * math.sqrt(v / 127) * 64                   # Doppler: the horn's delay's swing in samples
accel_s = lambda v: 0.3734 * 2 ** ((64 - v) / 32)                     # Accel: the horn's time (the drum's four times)
HIGH, LOW = 64 + 45, 64 - 15                    # the TZFM's Pitch for a sine in the horn (3520 Hz) and in the drum (110 Hz)
tone_hz = lambda knob: hz(60) * 2 ** ((knob - 64) / 12)


def share(f):
    """What the split gives the horn and the drum of a sine of f Hz: lo += k (x - lo), k = 1 - e^(-2 pi 800 / 96000),
    and the rest."""
    import cmath
    k = 1 - math.exp(-2 * math.pi * 800 / FS)
    low = k / (1 - (1 - k) * cmath.exp(-2j * math.pi * f / FS))
    return abs(1 - low), abs(low)


def follow(x, f, hop=0.004):
    """x at f Hz in stretches of `hop` seconds (a whole number of the sine's cycles is not needed: a Hann
    window of two hops): the level and the phase against a steady sine of f, a pair each hop."""
    n = int(2 * hop * FS)
    win = [0.5 - 0.5 * math.cos(2 * math.pi * i / n) for i in range(n)]
    out = []
    for a in range(0, len(x) - n, n // 2):
        c = s = 0.0
        for i in range(n):
            v = x[a + i] * win[i]
            ang = 2 * math.pi * f * (a + i) / FS
            c += v * math.cos(ang)
            s += v * math.sin(ang)
        out.append((4 * math.hypot(c, s) / n, math.atan2(-s, c)))
    return out


def seen(rate, hop):
    """How much of a swing of `rate` a second is left by follow()'s window of two hops (a Hann window's answer)."""
    x = rate * 2 * hop
    return math.sin(math.pi * x) / (math.pi * x) / (1 - x * x)


def swings(values, hop):
    """A slow wave's turns a second, from where it crosses its middle upwards, and its least and most."""
    lo, hi = min(values), max(values)
    mid = (lo + hi) / 2
    ups = [i + (mid - a) / (b - a) for i, (a, b) in enumerate(zip(values, values[1:])) if a < mid <= b]
    rate = (len(ups) - 1) / ((ups[-1] - ups[0]) * hop) if len(ups) > 1 else 0.0
    return rate, lo, hi


def unwrap(phases):
    out, add = [phases[0]], 0.0
    for a, b in zip(phases, phases[1:]):
        if b - a > math.pi:
            add -= 2 * math.pi
        elif b - a < -math.pi:
            add += 2 * math.pi
        out.append(b + add)
    return out


def level_out(values):
    """The values less the straight line through them: a sine a hair off its place turns its phase steadily."""
    n = len(values)
    mx, my = (n - 1) / 2, sum(values) / n
    slope = sum((i - mx) * (v - my) for i, v in enumerate(values)) / sum((i - mx) ** 2 for i in range(n))
    return [v - my - slope * (i - mx) for i, v in enumerate(values)]


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "r." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    side = lambda k: [int.from_bytes(raw[i + 3 * k:i + 3 * k + 3], "little", signed=True) / 2 ** 23
                      for i in range(0, len(raw), 3 * ch)]
    return side(0), side(1)


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    shipped = open(os.path.join(HERE, "rotary.pch")).read()
    assert BASE in shipped and SINE in shipped
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def with_constant(patch, value):
        """The patch with a Constant (value, unipolar) into Fast, as module 6."""
        patch = patch.replace("2 4 0 14 \n[/ModuleDump]", "2 4 0 14 \n6 43 0 26 \n[/ModuleDump]", 1)
        patch = patch.replace("0 1 1 0 5 0 1 \n", "0 1 1 0 5 0 1 \n0 1 0 0 6 0 1 \n", 1)
        patch = patch.replace("2 4 3 127 0 0 \n", f"2 4 3 127 0 0 \n6 43 2 {value} 1 \n", 1)
        patch = patch.replace("2 2Output\n", "2 2Output\n6 Constant\n", 1)
        assert f"6 43 2 {value} 1 " in patch and "0 1 0 0 6 0 1 " in patch and "6 Constant" in patch
        return patch

    with tempfile.TemporaryDirectory() as tmp:
        def play(tone, speed=2, rate=64, accel=64, doppler=0, tremolo=0, horn=127, drum=127, seconds=2.0, patch=None, extra=(),
                 skip=0.4):
            p = (patch or shipped).replace(BASE, f"1 109 8 {speed} {rate} {accel} {doppler} {tremolo} {horn} {drum} 0 ")
            p = p.replace(SINE, f"5 109 8 {tone} 64 0 0 0 0 0 0 ")
            left, right = record(rom, xml, p, tmp, "--note", "60", "--note-at", "0.05", "--seconds", str(seconds), *extra)
            skip = int(skip * FS)                      # the note and the patch settle, or a rotor comes to its speed
            return left[skip:], right[skip:]

        full = 0.25 * PATH * 127 / 128                 # the sine through a half at 127
        # stopped, nothing moving
        for tone in (HIGH, LOW):
            left, right = play(tone, speed=0, seconds=1.0)
            f = tone_hz(tone)
            lv, rv = [v for v, _ in follow(left, f, 0.02)], [v for v, _ in follow(right, f, 0.02)]
            flat = max(max(lv) / min(lv), max(rv) / min(rv)) - 1
            report(f"stopped, Doppler and Tremolo 0, a sine of {f:.0f} Hz",
                   abs(sum(lv) / len(lv) / full - 1) < 0.02 and abs(sum(rv) / len(rv) / full - 1) < 0.02 and flat < 0.005,
                   f"left {sum(lv) / len(lv) / full:.3f} and right {sum(rv) / len(rv) / full:.3f} of the sine that went in, "
                   f"steady within {flat * 100:.2f} %")
        # the rotors start at slow and take five times their time to be at fast (the horn's 0.37 s, the drum's 1.48 s)
        settled = dict(horn=dict(seconds=4.6, skip=2.4), drum=dict(seconds=10.0, skip=7.8))
        # the tremolo: horn (the drum's level at 0) and drum (the horn's at 0)
        for tone, horn, drum, want_rate, depth, name, hop in ((HIGH, 127, 0, 6.7, fall(127), "horn", 0.004),
                                                             (LOW, 0, 127, 5.8, fall(127, 0.53), "drum", 0.02)):
            left, right = play(tone, tremolo=127, horn=horn, drum=drum, **settled[name])
            f = tone_hz(tone)
            part = share(f)[0 if name == "horn" else 1]
            lv, rv = [v for v, _ in follow(left, f, hop)], [v for v, _ in follow(right, f, hop)]
            rate, lo, hi = swings(lv, hop)
            rate_r, lo_r, hi_r = swings(rv, hop)
            # the level is 1 - d/2 + d/2 cos: the window leaves seen() of the cosine's part
            d = depth * seen(want_rate, hop)
            want_lo, want_hi = (1 - depth / 2 - d / 2) / (1 - depth / 2 + d / 2), (1 - depth / 2 + d / 2)
            # left against right: opposite for the horn (one is at its most where the other is at its least), alike for the drum
            mean_l, mean_r = sum(lv) / len(lv), sum(rv) / len(rv)
            together = sum((a - mean_l) * (b - mean_r) for a, b in zip(lv, rv)) / math.sqrt(
                sum((a - mean_l) ** 2 for a in lv) * sum((b - mean_r) ** 2 for b in rv))
            want_together = -1 if name == "horn" else 1
            report(f"Tremolo 127, fast, the {name} alone ({f:.0f} Hz)",
                   abs(rate / (want_rate * 1.004) - 1) < 0.02 and abs(hi / (full * part * want_hi) - 1) < 0.03
                   and abs(lo / hi - want_lo) < 0.02 and abs(together - want_together) < 0.05 and abs(hi_r / hi - 1) < 0.02,
                   f"{rate:.2f} swells a second, from {lo / hi:.3f} of its most ({want_lo:.3f} through this window, "
                   f"{1 - depth:.3f} in truth), its most {hi / (full * part * want_hi):.3f} of its share; left and right go "
                   f"together by {together:+.2f}")
        # the Doppler: the phase against a steady sine is the delay's swing
        for tone, horn, drum, want_rate, swing, name, hop in ((HIGH, 127, 0, 6.7, swing_of(50), "horn", 0.004),
                                                             (LOW, 0, 127, 5.8, swing_of(50) * 0.46, "drum", 0.02)):
            left, right = play(tone, doppler=50, horn=horn, drum=drum, **settled[name])
            f = tone_hz(tone)
            swing_seen = swing * seen(want_rate, hop)
            pl, pr = (level_out(unwrap([p for _, p in follow(side, f, hop)])) for side in (left, right))
            rate, lo, hi = swings(pl, hop)
            got = (hi - lo) / 2 / (2 * math.pi * f) * FS            # the delay's swing in samples, each way
            _, lo_r, hi_r = swings(pr, hop)
            got_r = (hi_r - lo_r) / 2 / (2 * math.pi * f) * FS
            mean_l, mean_r = sum(pl) / len(pl), sum(pr) / len(pr)
            together = sum((a - mean_l) * (b - mean_r) for a, b in zip(pl, pr)) / math.sqrt(
                sum((a - mean_l) ** 2 for a in pl) * sum((b - mean_r) ** 2 for b in pr))
            want_together = -1 if name == "horn" else 1
            level = [v for v, _ in follow(left, f, 0.002 if name == "horn" else hop)]
            report(f"Doppler 50, fast, the {name} alone ({f:.0f} Hz)",
                   abs(rate / (want_rate * 1.004) - 1) < 0.02 and abs(got / swing_seen - 1) < 0.04 and abs(got_r / swing_seen - 1) < 0.04
                   and abs(together - want_together) < 0.05 and max(level) / min(level) < 1.02,
                   f"the delay swings {got / seen(want_rate, hop):.2f} samples each way ({swing:.2f}), {rate:.2f} times a second: the pitch by "
                   f"{2 * math.pi * rate * got / FS * 100:.2f} %; left and right go together by {together:+.2f}; the level "
                   f"moves by {(max(level) / min(level) - 1) * 100:.2f} %")
        hop = 0.004
        # slow, and Rate
        left, _ = play(HIGH, speed=1, tremolo=127, drum=0, seconds=4.6)
        slow = swings([v for v, _ in follow(left, tone_hz(HIGH), hop)], hop)[0]
        rates = []
        for knob in (0, 127):
            left, _ = play(HIGH, rate=knob, tremolo=127, drum=0, **settled["horn"])
            rates.append(swings([v for v, _ in follow(left, tone_hz(HIGH), hop)], hop)[0])
        report("slow; Rate 0 and 127", abs(slow / (0.8 * 1.004) - 1) < 0.03 and abs(rates[0] / (6.7 * 0.5) - 1) < 0.03
               and abs(rates[1] / (6.7 * 1.5) - 1) < 0.03,
               f"the horn at slow: {slow:.3f} turns a second; fast at Rate 0: {rates[0]:.2f}, at 127: {rates[1]:.2f}")
        # from slow to fast while it plays (the recording's first 0.4 s are left out: the change is 0.6 s into the rest)
        for tone, horn, drum, slow_hz, fast_hz, accel, name in ((HIGH, 127, 0, 0.8, 6.7, 64, "horn"), (LOW, 0, 127, 0.7, 5.8, 64, "drum"),
                                                                (HIGH, 127, 0, 0.8, 6.7, 0, "horn"), (LOW, 0, 127, 0.7, 5.8, 127, "drum")):
            seconds = accel_s(accel) * (1 if name == "horn" else 4)
            left, _ = play(tone, speed=1, accel=accel, tremolo=127, horn=horn, drum=drum, seconds=1.0 + 2 * seconds + 1.6,
                           extra=("--param-at", "1.0:1:1:0:2"))
            hop = 0.004 if name == "horn" else 0.02
            lv = [v for v, _ in follow(left, tone_hz(tone), hop)]
            mid = (min(lv) + max(lv)) / 2
            ups = [(i + (mid - a) / (b - a)) * hop + 0.4 for i, (a, b) in enumerate(zip(lv, lv[1:])) if a < mid <= b]
            # the speed between two crossings, at the time between them; the one nearest `seconds` after the change
            speeds = [(0.5 * (a + b), 1 / (b - a)) for a, b in zip(ups, ups[1:])]
            at, got = min(speeds, key=lambda s: abs(s[0] - (1.0 + seconds)))
            want = (slow_hz + (fast_hz - slow_hz) * (1 - math.exp(-(at - 1.0) / seconds))) * 1.004
            end_at, end = speeds[-1]
            want_end = (slow_hz + (fast_hz - slow_hz) * (1 - math.exp(-(end_at - 1.0) / seconds))) * 1.004
            report(f"Speed from slow to fast, the {name}, Accel {accel}", abs(got / want - 1) < 0.08 and abs(end / want_end - 1) < 0.04,
                   f"{at - 1.0:.2f} s after the change {got:.2f} turns a second ({want:.2f} with {seconds:.2f} s); "
                   f"{end_at - 1.0:.2f} s after it {end:.2f} ({want_end:.2f})")
        hop = 0.004
        # Fast
        left, _ = play(HIGH, speed=0, tremolo=127, drum=0, patch=with_constant(shipped, 127), **settled["horn"])
        fast = swings([v for v, _ in follow(left, tone_hz(HIGH), hop)], hop)[0]
        report("Speed at stop, a Constant of 127 at Fast", abs(fast / (6.7 * 1.004) - 1) < 0.02, f"{fast:.2f} turns a second")
        # the halves' levels
        for tone in (HIGH, LOW):
            f = tone_hz(tone)
            for horn, drum, part, name in ((127, 0, share(f)[0], "the horn alone"), (0, 127, share(f)[1], "the drum alone")):
                left, right = play(tone, speed=0, horn=horn, drum=drum, seconds=1.0)
                lv = [v for v, _ in follow(left, f, 0.02)]
                got = sum(lv) / len(lv) / full
                report(f"{name}, a sine of {f:.0f} Hz", abs(got / part - 1) < 0.01, f"{got:.3f} of the sine ({part:.3f})")
        left, right = play(HIGH, patch=shipped.replace("0 1 1 0 5 0 1 \n", ""), seconds=1.0)
        report("nothing in In", max(abs(v) for v in left + right) == 0, f"peak {max(abs(v) for v in left + right)}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
