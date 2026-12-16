#!/usr/bin/env python3
"""Checks Snare8 (frame8's variant 25) in G1-Emu with the G1-Mods ROM.

    modules/snare8/check_snare8.py

snare8.pch without its Note and velocity cables: a Keyboard's gate into Trig, Out to both outputs; a
note at 0.1 s strikes it. Each case is compared with the model the module is written after,
Plaits' AnalogSnareDrum (its first two modes), here in floats at the 24 kHz the module runs it at
(each value held for four samples, as the module's is), with the knobs' laws of build.py and what
the module does of its own (the header of snare8.asm): the peak, the level over the first 20 ms,
50 to 100 ms and 200 to 300 ms after the strike, and the upward zero crossings from 20 to 120 ms.
- Without the noise (Snappy 0) the two are the same signal: each figure within 6 %, the crossings
  within 10 a second (the count's step). The patch's knobs; Tune 51 (an octave down); Decay 20
  and 127; Tone 0 and 127; Level 64; the Pitch input an octave up and down (a Constant); the
  Accent input, a Constant at 127 with the knob at 127, at 64 and at 0, and nothing at it.
- With the noise the module's generator is not where the model's is, so the levels are compared
  as levels: within 20 %. The patch as it is; Snappy 127 (the noise alone); Decay 127.
- snare8.pch as it is, the note E3; no note: nothing comes out.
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
FS = 96000
MODEL = 24000       # the module runs the model at a quarter of the rate
BASE = "1 109 8 75 64 64 64 100 100 0 0 "       # Snare8's line in snare8.pch's ParameterDump
# Plaits' pulse constants are a sample at 48 kHz: here as areas at 24 kHz (the pulse's tail of 3.8 samples, the
# third of a sample the pulse leaves past its low-pass); the noise at the density it has there, a little more
# for what the rate cuts
PULSE_DECAY, PULSE_LP, NOISE_GAIN = 1.9 / 2.9, 6 / 7, 0.77


def model(n, tune, decay, tone, snappy, accent, level, octaves=0.0, accent_in=0.0):
    """Plaits' AnalogSnareDrum::Render, two modes, without the sustain mode; n samples at FS."""
    hz = min(20.6017 * 2 ** (tune / 24) * 2 ** octaves, 840.0)
    d = decay / 127
    q = 2000.0 * 2 ** (d * (1 + d * (d - 1)) * 7)
    noise_decay = 0.0034 * 2 ** (-d * 55 / 12)                  # ours: Plaits' has Snappy in it too
    tone, sn = tone / 128, snappy / 128
    height = 5.1 + 4.9 * accent / 127 * min(1.0, max(0.0, 4 * accent_in))
    env = height * (0x66 / 128) / 4                             # ours: the accent reaches the noise; Plaits' is 2
    leak = 0.1 * sn * (2 - sn)
    gains = (1.5 + 4.5 * (1 - tone) ** 2, 2 * tone + 0.15)
    modes = []
    for i, ratio in enumerate((1.0, 2.0)):
        g = math.pi * hz * ratio / MODEL                        # not the tangent: flat by up to 1.6 % at the top
        r = 1.0 / (1.0 + hz * ratio / 48000.0 * (q if i == 0 else q / 4))
        modes.append([g, r, 1.0 / (1.0 + r * g + g * g), 0.0, 0.0])
    fn = min(16 * hz / MODEL, 0.3)
    gn = math.tan(math.pi * fn)
    rn = 1.0 / (1.0 + 0.75 * fn)
    hn = 1.0 / (1.0 + rn * gn + gn * gn)
    pr, pulse, plp, n1, n2, seed = 24, 0.0, 0.0, 0.0, 0.0, 1
    out = []
    for _ in range(n * MODEL // FS):
        if pr:
            pr -= 1
            pulse = height if pr else height - 1.0
        else:
            pulse *= PULSE_DECAY
        plp += (pulse - plp) * PULSE_LP
        shell = 0.0
        for i, m in enumerate(modes):
            g, r, h, s1, s2 = m
            exc = (pulse - plp) + 0.006 * pulse if i == 0 else 0.026 * pulse
            hp = (exc - r * s1 - g * s1 - s2) * h
            bp = g * hp + s1
            m[3] = g * hp + bp
            m[4] = s2 + 2 * g * bp
            shell += gains[i] * (bp + exc * leak)
        x = max(-4.0, min(4.0, shell))
        shell = x * (27 + x * x) / (27 + 9 * x * x)
        seed = (seed * 0x0343FD) & 0xFFFFFF
        noise = max(0.0, (seed - (1 << 24) if seed & 0x800000 else seed) / 2 ** 23)
        env -= env * noise_decay
        noise *= env * sn * 2.0 * NOISE_GAIN
        hp = (noise - rn * n1 - gn * n1 - n2) * hn
        bp = gn * hp + n1
        n1 = gn * hp + bp
        n2 = n2 + 2 * gn * bp
        out.append(0.25 * (bp + shell * (1.0 - sn)) * level / 128)
    up = []                     # the output holds each value for its four samples
    for v in out:
        up += [v] * 4
    return up, hz


def measure(y):
    """(peak, the level 0-20, 50-100 and 200-300 ms, upward zero crossings a second from 20 to 120 ms), from the
    first sample that is 2 % of the peak."""
    top = max(abs(v) for v in y)
    if top < 1e-6:
        return None
    y = y[next(i for i, v in enumerate(y) if abs(v) > 0.02 * top):]
    rms = lambda a, b: math.sqrt(sum(v * v for v in y[int(a * FS):int(b * FS)]) / (int(b * FS) - int(a * FS)))
    seg = y[int(0.02 * FS):int(0.12 * FS)]
    return top, rms(0, 0.02), rms(0.05, 0.1), rms(0.2, 0.3), sum(1 for a, b in zip(seg, seg[1:]) if a < 0 <= b) * 10


def record(rom, xml, patch, tmp, *extra):
    pch, wav = (os.path.join(tmp, "s." + e) for e in ("pch", "wav"))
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
    shipped = open(os.path.join(HERE, "snare8.pch")).read()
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
            v = dict(tune=75, decay=64, tone=64, snappy=64, accent=100, level=100)
            v.update(knobs)
            line = f"1 109 8 {v['tune']} {v['decay']} {v['tone']} {v['snappy']} {v['accent']} {v['level']} 0 0 "
            got = measure(record(rom, xml, (patch or base).replace(BASE, line), tmp, "--note", note, "--note-at", "0.1", "--seconds", "0.7"))
            ref, hz = model(int(0.55 * FS), octaves=octaves, accent_in=accent_in, **v)
            want = measure([x / 2 for x in ref])
            if got is None:
                report(what, False, "nothing came out")
                return None
            exact = v["snappy"] == 0
            tol = 0.06 if exact else 0.20
            near = lambda a, b: abs(a - b) <= tol * b + 2e-5
            good = not levels or (all(near(a, b) for a, b in zip(got[1:4], want[1:4]))
                                  and (near(got[0], want[0]) and abs(got[4] - want[4]) <= 10 if exact else abs(got[4] / want[4] - 1) < 0.2))
            report(what, good, f"{hz:.1f} Hz: peak {got[0]:.4f} (the model {want[0]:.4f}), levels {got[1]:.4f} {got[2]:.5f} {got[3]:.6f} "
                               f"({want[1]:.4f} {want[2]:.5f} {want[3]:.6f}), {got[4]} crossings a second ({want[4]})")
            return got

        shell = case("without the noise", snappy=0)
        case("Tune 51, without the noise", snappy=0, tune=51)
        short, long_ = case("Decay 20, without the noise", snappy=0, decay=20), case("Decay 127, without the noise", snappy=0, decay=127)
        low, high = case("Tone 0, without the noise", snappy=0, tone=0), case("Tone 127, without the noise", snappy=0, tone=127)
        case("Level 64, without the noise", snappy=0, level=64)
        case("Pitch an octave up", with_constants(base, pitch=(24, 1)), octaves=1.0, snappy=0)
        case("Pitch an octave down", with_constants(base, pitch=(52, 0)), octaves=-1.0, snappy=0)
        hard = case("Accent 127, a full level at the Accent input", with_constants(base, accent=(127, 1)), accent=127, accent_in=127 / 128 / 4, snappy=0)
        case("Accent 64, a full level at the input", with_constants(base, accent=(127, 1)), accent=64, accent_in=127 / 128 / 4, snappy=0)
        none = case("Accent 0, a full level at the input", with_constants(base, accent=(127, 1)), accent=0, accent_in=127 / 128 / 4, snappy=0)
        same = case("Accent 127, nothing at the input", accent=127, snappy=0)
        both = case("the patch as it is")
        snares = case("Snappy 127: the noise alone", snappy=127)
        case("Decay 127", decay=127)
        loud = case("Accent 127, a full level at the input, with the noise", with_constants(base, accent=(127, 1)), accent=127, accent_in=127 / 128 / 4)
        if shell and short and long_ and low and high and hard and none and same and both and snares and loud:
            report("the knobs do what they say", long_[3] > 20 * short[3] and high[4] > 1.2 * low[4] and hard[0] > 1.3 * shell[0]
                   and abs(same[0] / shell[0] - 1) < 0.01 and abs(none[0] / shell[0] - 1) < 0.01 and snares[4] > 5 * shell[4]
                   and loud[2] > 1.3 * both[2],
                   f"200 ms after the strike Decay 127 is {long_[3] / max(short[3], 1e-9):.0f} times Decay 20; Tone 127 has "
                   f"{high[4] / low[4]:.1f} times Tone 0's crossings; a full accent peaks {hard[0] / shell[0]:.2f} times a plain strike "
                   f"and has {loud[2] / both[2]:.2f} times its noise, and the Accent knob alone, or the input with the knob at 0, "
                   f"changes nothing ({same[0] / shell[0]:.3f}, {none[0] / shell[0]:.3f}); the noise alone has "
                   f"{snares[4] / shell[4]:.0f} times the shell's crossings")
        case("snare8.pch itself, the note E3", shipped, note="52", octaves=-1.0, levels=False)
        still = record(rom, xml, shipped, tmp, "--note", "-1", "--seconds", "0.5")
        report("no note", max(abs(v) for v in still) < 1e-5, f"peak {max(abs(v) for v in still):.6f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
