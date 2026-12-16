#!/usr/bin/env python3
"""Checks Hat8 (frame8's variant 26) in G1-Emu with the G1-Mods ROM.

    modules/hat8/check_hat8.py

hat8.pch without its velocity and Open cables: a Keyboard's gate into Trig, Out to both outputs; a
note at 0.1 s strikes it. Each case is compared with the model the module is written after,
Plaits' 808 hi-hat, here in floats at the 24 kHz the module runs it at (each value held for four
samples, as the module's is), with the knobs' laws of build.py and what the module does of its
own (the header of hat8.asm). The oscillators run free, so the two are not the same samples: what
is compared is the level over the first 10 ms, from 20 to 50 ms and from 100 to 200 ms after the
strike (each within 20 %), and the upward zero crossings of the first 50 ms (within 15 %).
- The patch's knobs; Tune 80; Decay 20 and 100; Tone 30 and 127; Noise 127; Level 64.
- The Accent input: a Constant at 127 with the knob at 127 and at 0, and nothing at it.
- The Open input: a Constant at 127 (the longest decay whatever Decay says) and at 64.
- hat8.pch as it is (the key's gate holds the hat open); no note: nothing comes out.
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
BASE = "1 109 8 104 50 80 0 100 100 0 0 "       # Hat8's line in hat8.pch's ParameterDump
RATIOS = (1.0, 1.304, 1.466, 1.787, 1.932, 2.536)


def model(n, tune, decay, tone, noise, accent, level, open_in=0.0, accent_in=0.0):
    """Plaits' HiHat<SquareNoise, SwingVCA, resonance, one-stage envelope>::Render without the sustain mode; n
    samples at FS. The oscillators and the band-pass run for 50 ms before the strike."""
    hz = 20.6017 * 2 ** (tune / 24)
    g = math.tan(math.pi * min(150.0 * 2 ** (tone / 127 * 6), 10800.0) / MODEL)
    rb = 1.0 / (3.0 + 3.0 * tone / 127)
    hb, hh = 1 / (1 + rb * g + g * g), 1 / (1 + 2 * g + g * g)
    op = min(1.0, max(0.0, 4 * open_in))                        # ours: the Open input moves the decay to the longest
    closed, longest = 0.006 * 2 ** (-7 * decay / 127), 0.006 * 2 ** -7
    edc = closed + (longest - closed) * op
    inc = [2 * hz * r / MODEL for r in RATIOS]                  # of a phase from -1 to 1
    ph = [0.0] * 6
    s1 = s2 = t1 = t2 = env = 0.0
    seed, out = 1, []
    for k in range(-MODEL // 20, n * MODEL // FS):
        if k == 0:
            env = (2.0 - 0.5 * decay / 128) * (0.6 + 0.4 * accent / 127 * min(1.0, max(0.0, 4 * accent_in)))      # ours: Plaits' is 0.3 + 0.7 accent
        high = 0
        for i in range(6):
            a = ph[i] + inc[i]
            high += a < 0                                       # a sample late where the phase wraps, as the module
            ph[i] = a - 2 if a >= 1 else a
        x = 0.33 * high - 1.0
        hp = (x - rb * s1 - g * s1 - s2) * hb
        bp = g * hp + s1
        s1 = g * hp + bp
        s2 = s2 + 2 * g * bp
        seed = (seed * 0x0343FD) & 0xFFFFFF                     # ours: plain noise (Plaits': at a clock)
        v = bp + noise / 128 * ((seed - (1 << 24) if seed & 0x800000 else seed) / 2 ** 24 - bp)
        env -= env * edc
        s = v * (4.0 if v > 0 else 0.1)
        y = (s / (1.0 + abs(s)) + 0.1) * env
        hp = (y - 2 * t1 - g * t1 - t2) * hh
        bp = g * hp + t1
        t1 = g * hp + bp
        t2 = t2 + 2 * g * bp
        if k >= 0:
            out += [0.25 * hp * level / 128] * 4                # held, not stepped
    return out, hz


def measure(y):
    """(peak, the level 0-10, 20-50 and 100-200 ms, upward zero crossings a second over the first 50 ms), from
    the first sample that is 5 % of the peak."""
    top = max(abs(v) for v in y)
    if top < 1e-6:
        return None
    y = y[next(i for i, v in enumerate(y) if abs(v) > 0.05 * top):]
    rms = lambda a, b: math.sqrt(sum(v * v for v in y[int(a * FS):int(b * FS)]) / (int(b * FS) - int(a * FS)))
    seg = y[:int(0.05 * FS)]
    return top, rms(0, 0.01), rms(0.02, 0.05), rms(0.1, 0.2), sum(1 for a, b in zip(seg, seg[1:]) if a < 0 <= b) * 20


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
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch]


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    shipped = open(os.path.join(HERE, "hat8.pch")).read()
    assert BASE in shipped
    cables = "0 1 1 0 3 2 1 \n0 1 2 0 3 1 1 \n"            # the Keyboard's velocity, and its gate into Open
    assert cables in shipped
    base = shipped.replace(cables, "")
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= good

    def with_constants(patch, opened=None, accent=None):
        """The patch with a Constant (value, unipolar) into Open (module 4) and into Accent (module 5)."""
        for index, to, c in ((4, 2, opened), (5, 1, accent)):
            if c is None:
                continue
            patch = patch.replace("3 1 0 0 \n[/ModuleDump]", f"3 1 0 0 \n{index} 43 0 {16 + 2 * index} \n[/ModuleDump]", 1)
            patch = patch.replace("0 2 1 0 1 0 1 \n", f"0 2 1 0 1 0 1 \n0 1 {to} 0 {index} 0 1 \n", 1)
            patch = patch.replace("2 4 3 127 0 0 \n", f"2 4 3 127 0 0 \n{index} 43 2 {c[0]} {c[1]} \n", 1)
            patch = patch.replace("3 Keyboard\n", f"3 Keyboard\n{index} Constant\n", 1)
            assert f"{index} 43 2 {c[0]} {c[1]} " in patch and f"0 1 {to} 0 {index} 0 1 " in patch and f"{index} Constant" in patch
        return patch

    with tempfile.TemporaryDirectory() as tmp:
        def case(what, patch=None, open_in=0.0, accent_in=0.0, levels=True, **knobs):
            v = dict(tune=104, decay=50, tone=80, noise=0, accent=100, level=100)
            v.update(knobs)
            line = f"1 109 8 {v['tune']} {v['decay']} {v['tone']} {v['noise']} {v['accent']} {v['level']} 0 0 "
            got = measure(record(rom, xml, (patch or base).replace(BASE, line), tmp, "--note", "60", "--note-at", "0.1", "--seconds", "0.5"))
            ref, hz = model(int(0.35 * FS), open_in=open_in, accent_in=accent_in, **v)
            want = measure([x / 2 for x in ref])
            if got is None:
                report(what, False, "nothing came out")
                return None
            near = lambda a, b: abs(a - b) <= 0.20 * b + 2e-5
            good = not levels or (all(near(a, b) for a, b in zip(got[1:4], want[1:4])) and abs(got[4] / want[4] - 1) < 0.15)
            report(what, good, f"{hz:.0f} Hz: levels {got[1]:.4f} {got[2]:.5f} {got[3]:.6f} (the model {want[1]:.4f} {want[2]:.5f} "
                               f"{want[3]:.6f}), {got[4]} crossings a second ({want[4]}), peak {got[0]:.4f} ({want[0]:.4f})")
            return got

        closed = case("the patch's knobs")
        case("Tune 80", tune=80)
        short, long_ = case("Decay 20", decay=20), case("Decay 100", decay=100)
        dark, bright = case("Tone 30", tone=30), case("Tone 127", tone=127)
        case("Noise 127", noise=127)
        case("Level 64", level=64)
        hard = case("Accent 127, a full level at the Accent input", with_constants(base, accent=(127, 1)), accent=127, accent_in=127 / 128 / 4)
        none = case("Accent 0, a full level at the input", with_constants(base, accent=(127, 1)), accent=0, accent_in=127 / 128 / 4)
        same = case("Accent 127, nothing at the input", accent=127)
        opened = case("a full level at the Open input", with_constants(base, opened=(127, 1)), open_in=127 / 128 / 4)
        case("half a level at the Open input", with_constants(base, opened=(64, 1)), open_in=64 / 128 / 4)
        if closed and short and long_ and dark and bright and hard and none and same and opened:
            report("the knobs do what they say", long_[3] > 20 * short[3] and bright[4] > 3 * dark[4] and hard[1] > 1.4 * closed[1]
                   and abs(same[1] / closed[1] - 1) < 0.15 and abs(none[1] / closed[1] - 1) < 0.15 and opened[3] > 5 * closed[3],
                   f"100 to 200 ms after the strike Decay 100 is {long_[3] / max(short[3], 1e-9):.0f} times Decay 20 and an open hat "
                   f"{opened[3] / closed[3]:.0f} times a closed one; Tone 127 has {bright[4] / dark[4]:.1f} times Tone 30's crossings; a "
                   f"full accent is {hard[1] / closed[1]:.2f} times a plain strike, and the Accent knob alone, or the input with "
                   f"the knob at 0, is one ({same[1] / closed[1]:.2f}, {none[1] / closed[1]:.2f})")
        held = case("hat8.pch itself: held open by the key", shipped, levels=False)
        if held and closed:
            report("and it rings", held[3] > 5 * closed[3], f"100 to 200 ms after the strike {held[3] / closed[3]:.0f} times the closed hat")
        still = record(rom, xml, shipped, tmp, "--note", "-1", "--seconds", "0.5")
        report("no note", max(abs(v) for v in still) < 1e-5, f"peak {max(abs(v) for v in still):.6f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
