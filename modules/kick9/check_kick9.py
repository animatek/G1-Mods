#!/usr/bin/env python3
"""Checks Kick9 (frame8's variant 27) in G1-Emu with the G1-Mods ROM.

    modules/kick9/check_kick9.py

kick9.pch without its Note and velocity cables: a Keyboard's gate into Trig, Out to both outputs;
a note at 0.1 s strikes it. Each case is compared with the model the module is written after,
Plaits' SyntheticBassDrum, here in floats at the 24 kHz the module runs it at (each value held
for four samples, as the module's is), with the knobs' laws of build.py and what the module does
of its own (the header of kick9.asm): the peak, the level at the strike, 100 and 300 ms after it
(each within 8 %: the attack noise is not where the model's is), and the pitch counted over
200 ms from 30 ms on (within 5 Hz of the model's count, which goes in steps of 5).
- The patch as it is; Tune 60; Decay 30 and 110; Punch 0 and 127; Bend 0 and 127; Tone 0 and
  127; Dirt 127; Level 64.
- The Pitch input: a Constant an octave up and an octave down.
- The Accent input: a Constant at 127 with the knob at 127, at 64 and at 0, and nothing at it.
- kick9.pch as it is, the note E3; no note: nothing comes out.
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
BASE = "1 109 8 36 64 64 76 64 0 100 100 "      # Kick9's line in kick9.pch's ParameterDump
two = lambda c: 1 - (1 - c) ** 2                # Plaits' one-pole a sample at 48 kHz, a step at 24 kHz
G5 = math.tan(math.pi * 5000 / MODEL)
H5 = 1 / (1 + 0.5 * G5 + G5 * G5)


def model(n, tune, decay, tone, punch, bend, dirt, accent, level, octaves=0.0, accent_in=0.0):
    """Plaits' SyntheticBassDrum::Render without the sustain mode; n samples at FS."""
    hz = min(20.6017 * 2 ** (tune / 24) * 2 ** octaves, 840.0)
    body_decay = 2 / (0.02 * 48000) * 2 ** (-(decay / 127) ** 2 * 5)
    fm_decay = 2 / (0.008 * (1 + (bend / 127) ** 2 * 4) * 48000)
    tone_f = min(4 * hz / MODEL * 2 ** (tone / 127 * 9), 1.0)
    dirt = dirt / 128 * (1 - hz / 6000)
    fm = 1.0
    body_env = tr_env = 0.6 + 0.4 * accent / 127 * min(1.0, max(0.0, 4 * accent_in))       # ours: Plaits' is 0.3 + 0.7 accent
    bw, fw = 24, 31                                                                         # 1 ms and 1.3 ms
    p = pn = fm_lp = be_lp = te_lp = tone_lp = clp = chp = s1 = s2 = an = 0.0
    seed, out = 1, []
    for _ in range(n * MODEL // FS):
        seed = (seed * 0x0343FD) & 0xFFFFFF
        noise = (seed - (1 << 24) if seed & 0x800000 else seed) / 2 ** 23
        pn += two(0.002) * (noise * 0.5 - pn)
        if fw:
            fw -= 1
            p = -0.5                                    # a phase from -1 to 1: a quarter turn
        else:
            fm -= fm * fm_decay
            p += 2 * hz / MODEL * (1 + punch / 127 * 3.5 * fm_lp)
            if p >= 1:
                p -= 2
        if bw:
            bw -= 1
        else:
            body_env -= body_env * body_decay
            tr_env -= tr_env * 2 / (0.005 * 48000)
        be_lp += two(0.1) * (body_env - be_lp)
        te_lp += two(0.1) * (tr_env - te_lp)
        fm_lp += two(0.1) * (fm - fm_lp)
        q = p + 2 * pn * dirt
        q = q - 2 if q >= 1 else q + 2 if q < -1 else q
        tri = 1 - 2 * abs(q)
        clean = tri * (1.5706 + tri * tri * (-0.6432 + tri * tri * 0.0727))     # sin(pi tri / 2)
        body = clean + dirt * (tri - clean)             # ours: the dirty wave is the triangle (Plaits': a rounder one)
        x = 0.0 if bw else 1.0
        clp += (two(0.5) if x > clp else two(0.1)) * (x - clp)
        chp += two(0.04) * (clp - chp)
        hp = ((clp - chp) - 0.5 * s1 - G5 * s1 - s2) * H5
        bp = G5 * hp + s1
        s1 = G5 * hp + bp
        lp = G5 * bp + s2
        s2 = G5 * bp + lp
        an += two(0.05) * (noise * 0.5 * math.sqrt(0.5) - an)                   # ours: noise about 0, no high-pass
        s = (body - 0.6) * be_lp
        mix = -(3 * s / (2 + abs(s)) + be_lp * 0.3) - (lp + an) * te_lp * tone / 128
        tone_lp += tone_f * (mix - tone_lp)
        out += [0.25 * tone_lp * level / 128] * 4       # held, not stepped
    return out, hz


def measure(y):
    """(peak, upward zero crossings a second over 200 ms from 30 ms on, the levels at 0, 100, 300 ms), from the
    first sample that is 2 % of the peak."""
    top = max(abs(v) for v in y)
    if top < 1e-6:
        return None
    y = y[next(i for i, v in enumerate(y) if abs(v) > 0.02 * top):]
    seg = y[int(0.03 * FS):int(0.23 * FS)]
    pitch = sum(1 for a, b in zip(seg, seg[1:]) if a < 0 <= b) * 5
    env = lambda t: max(abs(v) for v in y[int(t * FS):int((t + 0.03) * FS)])
    return top, pitch, env(0.0), env(0.1), env(0.3)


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
    shipped = open(os.path.join(HERE, "kick9.pch")).read()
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
            v = dict(tune=36, decay=64, tone=64, punch=76, bend=64, dirt=0, accent=100, level=100)
            v.update(knobs)
            line = f"1 109 8 {v['tune']} {v['decay']} {v['tone']} {v['punch']} {v['bend']} {v['dirt']} {v['accent']} {v['level']} "
            got = measure(record(rom, xml, (patch or base).replace(BASE, line), tmp, "--note", note, "--note-at", "0.1", "--seconds", "0.8"))
            ref, hz = model(int(0.65 * FS), octaves=octaves, accent_in=accent_in, **v)
            want = measure([x / 2 for x in ref])
            if got is None:
                report(what, False, "nothing came out")
                return None
            near = lambda a, b: abs(a - b) <= 0.08 * b + 2e-5
            good = abs(got[1] - want[1]) <= 5 and (not levels or near(got[0], want[0]) and all(near(a, b) for a, b in zip(got[2:], want[2:])))
            report(what, good, f"{hz:.1f} Hz: peak {got[0]:.4f} (the model {want[0]:.4f}), {got[1]} Hz ({want[1]}), "
                               f"at 0, 100, 300 ms {got[2]:.4f} {got[3]:.4f} {got[4]:.5f} ({want[2]:.4f} {want[3]:.4f} {want[4]:.5f})")
            return got

        plain = case("the patch as it is")
        case("Tune 60", tune=60)
        short, long_ = case("Decay 30", decay=30), case("Decay 110", decay=110)
        flat, deep = case("Punch 0", punch=0), case("Punch 127", punch=127)
        case("Bend 0", bend=0)
        slow = case("Punch 127, Bend 127", punch=127, bend=127)
        case("Tone 0", tone=0)
        case("Tone 127", tone=127)
        case("Dirt 127", dirt=127)
        case("Level 64", level=64)
        case("Pitch an octave up", with_constants(base, pitch=(24, 1)), octaves=1.0)
        case("Pitch an octave down", with_constants(base, pitch=(52, 0)), octaves=-1.0)
        hard = case("Accent 127, a full level at the Accent input", with_constants(base, accent=(127, 1)), accent=127, accent_in=127 / 128 / 4)
        case("Accent 64, a full level at the input", with_constants(base, accent=(127, 1)), accent=64, accent_in=127 / 128 / 4)
        none = case("Accent 0, a full level at the input", with_constants(base, accent=(127, 1)), accent=0, accent_in=127 / 128 / 4)
        same = case("Accent 127, nothing at the input", accent=127)
        if plain and short and long_ and flat and deep and slow and hard and none and same:
            report("the knobs do what they say", long_[4] > 20 * short[4] and flat[1] in (55, 60) and slow[1] > flat[1] + 10
                   and hard[0] > 1.15 * plain[0] and abs(same[0] / plain[0] - 1) < 0.02 and abs(none[0] / plain[0] - 1) < 0.02,
                   f"300 ms after the strike Decay 110 is {long_[4] / max(short[4], 1e-9):.0f} times Decay 30; without Punch the "
                   f"pitch is {flat[1]} Hz, with all of it and a slow Bend {slow[1]} over the same 200 ms; a full accent peaks "
                   f"{hard[0] / plain[0]:.2f} times a plain strike, and the Accent knob alone, or the input with the knob at 0, "
                   f"changes nothing ({same[0] / plain[0]:.3f}, {none[0] / plain[0]:.3f})")
        case("kick9.pch itself, the note E3", shipped, note="52", octaves=-1.0, levels=False)
        still = record(rom, xml, shipped, tmp, "--note", "-1", "--seconds", "0.5")
        report("no note", max(abs(v) for v in still) < 1e-5, f"peak {max(abs(v) for v in still):.6f}")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
