#!/usr/bin/env python3
"""Checks Kick8 (frame8's variant 24) in G1-Emu with the G1-Mods ROM.

    modules/kick8/check_kick8.py

kick8.pch without its Note and velocity cables: a Keyboard's gate into Trig, Out to both outputs; a
note at 0.1 s strikes it. Each case is compared with the model the module is written after,
Plaits' AnalogBassDrum, here in floats at the 24 kHz the module runs it at (each value held
for four samples, as the module's is), with the knobs' laws of build.py: the peak, the
level 100, 300 and 600 ms after the strike (each within 6 %), and the pitch counted over 200 ms
from 50 ms on (within 5 Hz of the model's count, which goes in steps of 5).
- The patch as it is; Tune 60; Decay 30 and 127; Punch and Bend at 0 (the plain decaying sine at
  Tune's own pitch) and at 127; Tone 0 and 127; Level 64; Accent 0 and 127 with nothing at the
  Accent input, which have to be the same strike.
- The Pitch input: a Constant an octave up (24, unipolar: half a semitone a step) and an octave
  down (52, bipolar: a semitone a step from 64), against the model at twice and half the pitch.
- The Accent input: a Constant at 127 (a full control level) with the knob at 127 (the hardest
  strike), at 64 and at 0 (no accent at all); a Constant at 64 with the knob at 127 (half of it).
- kick8.pch as it is, the note E3: an octave under Tune's pitch (the Keyboard's Note is 0 at E4).
- No note: nothing comes out.
G1-Emu's output is half the module's (6 dB down), as for every module.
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
BASE = "1 109 8 36 80 64 64 64 100 100 0 "
FS = 96000
MODEL = 24000       # the module runs the model at a quarter of the rate, 1.2 times the strike to keep its level


def diode(x):
    if x >= 0.0:
        return x
    x *= 2.0
    return 0.7 * x / (1.0 + abs(x))


def model(n, tune, decay, tone, punch, bend, accent, level, octaves=0.0, accent_in=0.0):
    """Plaits' AnalogBassDrum (analog_bass_drum.h, Emilie Gillet, MIT) without its sustain mode, its times
    kept in seconds and its level as at 48 kHz; the knobs as build.py turns them into its parameters, the
    Pitch input in octaves and the Accent input as a control level (1/4 is a full accent). A plain strike is
    the model's accent 0.3; an accent adds the knob's share of the rest."""
    f0_hz = min(20.6017 * 2 ** (tune / 24) * 2.0 ** octaves, 840.0)
    decay, tone = decay / 127, tone / 127
    accent = 0.3 + 0.7 * accent / 127 * min(1.0, 4.0 * max(0.0, accent_in))
    attack_fm, self_fm = punch / 128, bend / 128
    k_trig, k_fm = int(1.0e-3 * MODEL), int(6.0e-3 * MODEL)
    k_pulse_decay, k_pulse_filter, k_retrig = 0.2e-3 * MODEL, 0.1e-3 * MODEL, 0.05 * MODEL
    f0 = f0_hz / MODEL
    scale = 1.2 * 0.001 / (f0_hz / 48000.0)
    q = 1500.0 * 2.0 ** (decay * 80.0 / 12.0)
    tone_f = min(4.0 * f0 * 2.0 ** (tone * 9.0), 1.0)
    leak = 0.08 * (tone + 0.25)
    pr, fr, height = k_trig, k_fm, 3.0 + 7.0 * accent
    pulse_ = pulse_lp = fm_lp = retrig = lp_out = tone_lp = s1 = s2 = 0.0
    out = []
    for _ in range(n * MODEL // FS):
        if pr:
            pr -= 1
            pulse = height if pr else height - 1.0
            pulse_ = pulse
        else:
            pulse_ *= 1.0 - 1.0 / k_pulse_decay
            pulse = pulse_
        pulse_lp += (pulse - pulse_lp) / k_pulse_filter
        pulse = diode((pulse - pulse_lp) + pulse * 0.044)
        if fr:
            fr -= 1
            fm_pulse = 1.0
            retrig = 0.0 if fr else -0.8
        else:
            fm_pulse = 0.0
            retrig *= 1.0 - 1.0 / k_retrig
        fm_lp += (fm_pulse - fm_lp) / k_pulse_filter
        punch_ = 0.7 + diode(10.0 * lp_out - 1.0)
        f = f0 * (1.0 + fm_lp * 1.7 * attack_fm + punch_ * 0.08 * self_fm)
        g = math.pi * f
        r = 1.0 / (1.0 + q * (f * MODEL / 48000.0))
        h = 1.0 / (1.0 + r * g + g * g)
        hp = ((pulse - retrig * 0.2) * scale - r * s1 - g * s1 - s2) * h
        bp = g * hp + s1
        s1 = g * hp + bp
        lp_out = g * bp + s2
        s2 = g * bp + lp_out
        tone_lp += (pulse * leak + bp - tone_lp) * tone_f
        out.append(0.25 * tone_lp * level / 128)
    up = []                     # the output holds each value for its four samples
    for v in out:
        up += [v] * 4
    return up, f0_hz


def measure(y):
    """(peak, upward zero crossings a second over 200 ms from 50 ms on, the levels at 100, 300, 600 ms),
    from the first sample that is 2 % of the peak."""
    top = max(abs(v) for v in y)
    if top < 1e-6:
        return None
    y = y[next(i for i, v in enumerate(y) if abs(v) > 0.02 * top):]
    seg = y[int(0.05 * FS):int(0.25 * FS)]
    pitch = sum(1 for a, b in zip(seg, seg[1:]) if a < 0 <= b) * 5
    env = lambda t: max(abs(v) for v in y[int(t * FS):int((t + 0.03) * FS)])
    return top, pitch, env(0.1), env(0.3), env(0.6)


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "k." + e) for e in ("pch", "wav"))
    open(pch, "w").write(patch)
    if os.path.exists(wav):
        os.remove(wav)
    subprocess.run([BIN, rom, pch, "--wav", wav, *extra], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch]


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    shipped = open(os.path.join(HERE, "kick8.pch")).read()
    assert BASE in shipped
    cables = "0 1 1 0 3 2 1 \n0 1 2 0 3 0 1 \n"            # the Keyboard's velocity and Note
    assert cables in shipped
    base = shipped.replace(cables, "")
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def with_constants(patch, pitch=None, accent=None):
        """The patch with a Constant (value, unipolar) into Pitch (module 4) and into Accent (module 5)."""
        for index, to, c in ((4, 2, pitch), (5, 1, accent)):
            if c is None:
                continue
            patch = patch.replace("3 1 0 0 \n[/ModuleDump]", f"3 1 0 0 \n{index} 43 0 {16 + 2 * index} \n[/ModuleDump]", 1)
            patch = patch.replace("0 2 1 0 1 0 1 \n", f"0 2 1 0 1 0 1 \n0 1 {to} 0 {index} 0 1 \n", 1)
            patch = patch.replace("2 4 3 127 0 0 \n", f"2 4 3 127 0 0 \n{index} 43 2 {c[0]} {c[1]} \n", 1)
            patch = patch.replace("3 Keyboard\n", f"3 Keyboard\n{index} Constant\n", 1)
            assert f"{index} 43 2 {c[0]} {c[1]} " in patch and f"0 1 {to} 0 {index} 0 1 " in patch and f"{index} Constant" in patch
        return patch

    with tempfile.TemporaryDirectory() as tmp:
        def case(what, patch=None, note="60", octaves=0.0, accent_in=0.0, levels=True, **knobs):
            v = dict(tune=36, decay=80, tone=64, punch=64, bend=64, accent=100, level=100)
            v.update(knobs)
            line = f"1 109 8 {v['tune']} {v['decay']} {v['tone']} {v['punch']} {v['bend']} {v['accent']} {v['level']} 0 "
            got = measure(record(rom, xml, (patch or base).replace(BASE, line), tmp, "--note", note, "--note-at", "0.1", "--seconds", "1"))
            ref, hz = model(int(0.85 * FS), octaves=octaves, accent_in=accent_in, **v)
            want = measure([x / 2 for x in ref])
            if got is None:
                report(what, False, "nothing came out")
                return None
            near = lambda a, b: abs(a - b) <= 0.06 * b + 2e-5
            good = abs(got[1] - want[1]) <= 5 and (not levels or near(got[0], want[0]) and all(near(a, b) for a, b in zip(got[2:], want[2:])))
            report(what, good, f"{hz:.1f} Hz: peak {got[0]:.4f} (the model {want[0]:.4f}), {got[1]} Hz ({want[1]}), "
                               f"at 100, 300, 600 ms {got[2]:.4f} {got[3]:.4f} {got[4]:.5f} ({want[2]:.4f} {want[3]:.4f} {want[4]:.5f})")
            return got

        case("the patch as it is")
        case("Tune 60", tune=60)
        short, long_ = case("Decay 30", decay=30), case("Decay 127", decay=127)
        plain = case("Punch 0, Bend 0", punch=0, bend=0)
        case("Punch 127, Bend 127", punch=127, bend=127)
        soft, same = case("Accent 0, nothing at the input", accent=0), case("Accent 127, nothing at the input", accent=127)
        case("Tone 0", tone=0)
        case("Tone 127", tone=127)
        case("Level 64", level=64)
        case("Pitch an octave up", with_constants(base, pitch=(24, 1)), octaves=1.0)
        case("Pitch an octave down", with_constants(base, pitch=(52, 0)), octaves=-1.0)
        hard = case("Accent 127, a full level at the Accent input", with_constants(base, accent=(127, 1)), accent=127, accent_in=127 / 128 / 4)
        case("Accent 64, a full level at the input", with_constants(base, accent=(127, 1)), accent=64, accent_in=127 / 128 / 4)
        none = case("Accent 0, a full level at the input", with_constants(base, accent=(127, 1)), accent=0, accent_in=127 / 128 / 4)
        case("Accent 127, half a level at the input", with_constants(base, accent=(64, 1)), accent=127, accent_in=64 / 128 / 4)
        if short and long_ and plain and soft and same and hard and none:
            report("the knobs do what they say", long_[3] > 20 * short[3] and plain[1] in (55, 60) and hard[0] > 1.5 * soft[0]
                   and abs(same[0] / soft[0] - 1) < 0.01 and abs(none[0] / soft[0] - 1) < 0.01,
                   f"300 ms after the strike Decay 127 is {long_[3] / max(short[3], 1e-9):.0f} times Decay 30; without Punch and Bend "
                   f"the pitch is {plain[1]} Hz; a full accent peaks {hard[0] / soft[0]:.2f} times a plain strike, and the Accent "
                   f"knob alone, or the input with the knob at 0, changes nothing ({same[0] / soft[0]:.3f}, {none[0] / soft[0]:.3f})")
        case("kick8.pch itself, the note E3", shipped, note="52", octaves=-1.0, levels=False)
        still = record(rom, xml, shipped, tmp, "--note", "-1", "--seconds", "0.5")
        report("no note", max(abs(v) for v in still) < 1e-5, f"peak {max(abs(v) for v in still):.6f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
