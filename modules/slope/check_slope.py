#!/usr/bin/env python3
"""Checks the Slope (frame8's variant 40) in G1-Emu with the G1-Mods ROM.

    modules/slope/check_slope.py

slope.pch: a keyboard's gate into Trig; Out, EOR and EOC on outputs 1-3. The note is played with --events.
Times are read off EOR (low while rising) and EOC (high at rest), levels off Out, in the recording's units
(the logic high, 64 units, is 428167).
- Rise and Fall at 0, 64 and 127: the law's 1 ms, 147 ms and 20 s (EOC a tick late), within a tick at 0.
- Shape 0, 64, 127 at Rise 64: the rise's middle at 0.889, 0.5 and 0.111 of the top (1 / (sqrt(r) + 1),
  r = 1/64, 1, 64), a fall the same backwards, and the times the same at every shape.
- Once: the gate held, it rises and falls all the same. A trigger in the fall turns it back up from where it
  is. A trigger in the rise changes nothing.
- Hold: at the top while the gate is high, falls when it goes low; a short gate falls from part way.
- Cycle: the period at Rise = Fall = 64 is the two times; at 0 it is 480 a second; EOC is a pulse each round.
- EOR low on exactly the ticks Out rises; EOC high on exactly the ticks after one where Out was at rest
  (it shows the last tick: up a tick late, and two ticks after Out gets there).
- In (a Constant, turned with --param-at): Out follows at Rise's speed up and Fall's down; In below 0 is 0.
- Both (a Constant): +8 units halves the times, -8 doubles them, +32 is 16 times faster (within 2 %).
- Level 64 is half the height, 0 nothing.
Exit code 0 when all hold.
"""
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
BASE = "3 109 8 32 72 64 0 127 0 0 0 "
H = 428167                     # the logic high in the recording
FS = 96000
TICK = 4 / FS                  # the control rate's tick


def law(v):
    return 0.001 * 20000 ** (v / 127)


def with_constant(patch, value, unipolar, to_input):
    """slope.pch with a Constant (module 4) into one of the Slope's inputs (0 In, 2 Both)."""
    return (patch.replace("3 109 8 2 \n", "3 109 8 2 \n4 43 0 12 \n")
            .replace(BASE + "\n", BASE + "\n4 43 2 %d %d \n" % (value, unipolar))
            .replace("0 2 2 0 3 2 1 \n", "0 2 2 0 3 2 1 \n0 3 %d 0 4 0 1 \n" % to_input)
            .replace("3 Slope\n", "3 Slope\n4 Constant\n"))


def record(rom, xml, patch, tmp, seconds, *args):
    pch, wav = (os.path.join(tmp, "s." + e) for e in ("pch", "wav"))
    open(pch, "w", newline="").write(patch)
    note = ["--note", "60"] if "--events" in args else ["--note", "-1"]
    subprocess.run([BIN, rom, pch, *note, "--seconds", str(seconds), "--wav", wav, *args], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [a[k::ch] for k in range(ch)]


def ups(x, start=0):
    return [i for i in range(max(1, start), len(x)) if x[i] >= H / 2 > x[i - 1]]


def downs(x, start=0):
    return [i for i in range(max(1, start), len(x)) if x[i] < H / 2 <= x[i - 1]]


def slope_times(out, eor, eoc):
    """The first rise (EOR low to high) and the fall after it (to EOC high), in seconds."""
    s = downs(eor)[0]
    t = ups(eor, s)[0]
    e = ups(eoc, t)[0]
    return s, t, e, (t - s) / FS, (e - t) / FS


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if not os.environ.get("G1MODS_NOBUILD"):
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True,
                       capture_output=True)
    base = open(os.path.join(HERE, "slope.pch"), newline="").read()
    assert BASE in base
    ok = True

    def check(what, good):
        nonlocal ok
        print(f"{what} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    with tempfile.TemporaryDirectory() as tmp:
        def play(seconds, rise=32, fall=72, shape=64, mode=0, level=127, patch=None, *args):
            p = (patch or base).replace(BASE, f"3 109 8 {rise} {fall} {shape} {mode} {level} 0 0 0 ")
            return record(rom, xml, p, tmp, seconds, *args)

        # the times
        for rise, fall in ((0, 0), (64, 64), (127, 0)):
            out, eor, eoc, _ = play(0.3 + law(rise) + law(fall) + 0.3, rise, fall, 64, 0, 127, None, "--events", "+0.3,-0.31")
            *_, rt, ft = slope_times(out, eor, eoc)
            tol = lambda v: max(0.002 * law(v), 1.5 * TICK)
            check(f"Rise {rise}: {rt * 1000:.3f} ms (law {law(rise) * 1000:.3f}); Fall {fall}: {ft * 1000:.3f} ms "
                  f"(law {law(fall) * 1000:.3f}, EOC a tick later)",
                  abs(rt - law(rise)) <= tol(rise) and abs(ft - TICK - law(fall)) <= tol(fall))
        # the shape
        for shape, mid in ((0, 0.889), (64, 0.5), (127, 0.111)):
            out, eor, eoc, _ = play(0.8, 64, 64, shape, 0, 127, None, "--events", "+0.3,-0.31")
            s, t, e, rt, ft = slope_times(out, eor, eoc)
            rmid, fmid = out[(s + t) // 2] / H, out[t + (e - t) // 2] / H
            check(f"Shape {shape}: the rise's middle at {rmid:.3f} of the top, the fall's at {fmid:.3f} (both {mid}); "
                  f"rise {rt * 1000:.2f} ms, fall {ft * 1000:.2f} ms",
                  abs(rmid - mid) < 0.01 and abs(fmid - mid) < 0.01 and abs(rt / law(64) - 1) < 0.005
                  and abs((ft - TICK) / law(64) - 1) < 0.005)
        # Once: a gate held; a trigger in the fall; a trigger in the rise
        out, eor, eoc, _ = play(1.2, 64, 64, 64, 0, 127, None, "--events", "+0.3,-1.1")
        at = lambda x, sec: x[int(sec * FS)]
        check(f"Once, the gate held: at the top {max(out) / H:.3f}, at 0 again by 0.65 s ({at(out, 0.65)}), EOC high "
              f"({at(eoc, 0.65)})", max(out) == H and at(out, 0.65) == 0 and at(eoc, 0.65) == H)
        out, eor, eoc, _ = play(1.2, 64, 80, 64, 0, 127, None, "--events", "+0.3,-0.31,+0.6,-0.61")
        i = int(0.6 * FS)
        before = max(out[i - 400:i + 8])
        turned = min(range(i, i + 2000), key=lambda j: out[j])
        jump = max(abs(out[j] - out[j - 1]) for j in range(i - 400, i + 2000))
        check(f"Once, a trigger in the fall: from {out[i - 8] / H:.3f} of the top it turns up within "
              f"{(turned - i) / FS * 1000:.2f} ms, the largest step {jump / H:.4f} (a tick's at Rise 64: "
              f"{TICK / law(64):.4f}), EOR low", out[turned] >= 0.97 * out[i - 8] and (turned - i) <= 0.02 * FS
              and jump <= 1.1 * H * TICK / law(64) and at(eor, 0.62) == 0 and out[i + 4000] > before)
        out1, *_ = play(0.8, 64, 64, 64, 0, 127, None, "--events", "+0.3,-0.31")
        out2, *_ = play(0.8, 64, 64, 64, 0, 127, None, "--events", "+0.3,-0.31,+0.35,-0.36")
        check("Once, a trigger in the rise changes nothing", out1 == out2)
        # Hold
        out, eor, eoc, _ = play(1.3, 64, 64, 64, 1, 127, None, "--events", "+0.3,-0.8")
        check(f"Hold: at the top at 0.6 s ({at(out, 0.6) / H:.3f}, EOR {at(eor, 0.6)}, EOC {at(eoc, 0.6)}), falling at "
              f"0.85 s ({at(out, 0.85) / H:.3f}), at rest at 1.2 s (EOC {at(eoc, 1.2)})",
              at(out, 0.6) == H and at(eor, 0.6) == H and at(eoc, 0.6) == 0 and 0.2 < at(out, 0.85) / H < 0.9
              and at(out, 1.2) == 0 and at(eoc, 1.2) == H)
        out, *_ = play(0.8, 64, 64, 64, 1, 127, None, "--events", "+0.3,-0.35")
        pk = max(out)
        check(f"Hold, a gate of 50 ms: up to {pk / H:.3f} (50 / 147 of the way), then down",
              abs(pk / H - 0.05 / law(64)) < 0.02 and out[-1] == 0)
        # Cycle
        for v, want in ((64, 2 * law(64)), (0, 1 / 480)):
            out, eor, eoc, _ = play(1.6 if v else 0.6, v, v, 64, 2)
            e = ups(eoc)[1:]
            per = (e[-1] - e[0]) / (len(e) - 1) / FS
            width = {next(j for j in range(i, len(eoc)) if eoc[j] < H / 2) - i for i in e[:-1]}
            check(f"Cycle at {v}: a period of {per * 1000:.3f} ms ({1 / per:.1f} a second; want {want * 1000:.3f}), "
                  f"EOC pulses of {sorted(width)} samples, Out {min(out[FS // 2:])}..{max(out[FS // 2:])}",
                  abs(per / want - 1) < 0.01 and width == {4} and min(out[FS // 2:]) == 0 and max(out) == H)
        # EOR and EOC against Out
        out, eor, eoc, _ = play(0.8, 48, 64, 64, 0, 127, None, "--events", "+0.3,-0.31")
        bad = [i for i in range(FS // 5, len(out)) if (eor[i] < H / 2) != (out[i] > out[i - 4])]
        rest = [i for i in range(FS // 5, len(out)) if (eoc[i] >= H / 2) != (out[i - 8] == out[i - 4] == 0)]
        check(f"EOR low on just the ticks Out rises: {len(bad)} samples not; EOC high on just the ticks after one "
              f"at rest: {len(rest)} not", not bad and not rest)
        # In: a slew
        p = with_constant(base, 0, 1, 0)
        out, eor, eoc, _ = play(2.5, 64, 80, 64, 0, 127, p, "--param-at", "0.5:1:4:0:127", "--param-at", "1.5:1:4:0:0")
        a = next(i for i in range(int(0.45 * FS), len(out)) if out[i] >= 0.1 * H)
        b = next(i for i in range(a, len(out)) if out[i] >= 0.9 * H)
        c = next(i for i in range(int(1.45 * FS), len(out)) if out[i] <= 0.9 * H)
        d = next(i for i in range(c, len(out)) if out[i] <= 0.1 * H)
        up, dn = (b - a) / FS, (d - c) / FS
        check(f"In from 0 to the top and back: 10-90 % up in {up * 1000:.1f} ms (0.8 Rise {0.8 * law(64) * 1000:.1f}), "
              f"down in {dn * 1000:.1f} ms (0.8 Fall {0.8 * law(80) * 1000:.1f}); EOR low going up, EOC high at the end",
              abs(up / (0.8 * law(64)) - 1) < 0.02 and abs(dn / (0.8 * law(80)) - 1) < 0.02 and eor[(a + b) // 2] == 0
              and eoc[-1] == H)
        out, *_ = play(0.6, 32, 72, 64, 0, 127, with_constant(base, 0, 0, 0))
        check(f"In at -64 units: Out stays {min(out)}..{max(out)}", min(out) == max(out) == 0)
        # Both
        rate = {}
        for units in (0, 8, -8, 32):
            out, eor, eoc, _ = play(2.0 if units >= 0 else 3.0, 64, 64, 64, 2, 127, with_constant(base, 64 + units, 0, 2))
            e = ups(eoc)[1:]
            rate[units] = (e[-1] - e[0]) / (len(e) - 1) / FS
        r = {u: rate[0] / rate[u] for u in rate}
        check(f"Both +8: {r[8]:.3f} times as fast, -8: {r[-8]:.3f}, +32: {r[32]:.2f} (2, 0.5, 16)",
              abs(r[8] / 2 - 1) < 0.02 and abs(r[-8] / 0.5 - 1) < 0.02 and abs(r[32] / 16 - 1) < 0.02)
        # Level
        peak = {lv: max(play(0.5, 40, 40, 64, 2, lv)[0]) for lv in (127, 64, 0)}
        check(f"Level 64: {peak[64] / peak[127]:.4f} of 127's height (64 / 127 = {64 / 127:.4f}); Level 0: {peak[0]}",
              abs(peak[64] / peak[127] - 64 / 127) < 0.002 and peak[0] == 0)
    print("OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
