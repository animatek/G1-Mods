#!/usr/bin/env python3
"""Checks the Divider (frame40's variant 1) in G1-Emu with the G1-Mods ROM.

    modules/divider/check_divider.py

divider.pch: a ClkGen (48 Hz) into Clk; A on output 1, B on 2, Logic on 3, the clock on 4. Each case
plays 4 s with its own buttons, knobs and cables, reads on every clock which outputs are high, and
compares with what the module is meant to do (model(), below: division d fires when the count of
clocks is a multiple of d; the count the recording starts at is found by trying):
- One button a lane (/2 on A, /3 on B): every 2nd and every 3rd clock, and Logic (AND) every 6th.
  The gates rise three ticks (12 samples) after the clock's edge, all at once, and fall with it.
- Several buttons on a lane: the clocks where any of them fires.
- Rot 1, 5 and 15, Span 16; Span 4 with a button above it; Span 1: which division a button hears.
- A Constant in Rot A's CV: two turns for each of its units.
- The six kinds of Logic, against the two lanes as recorded.
- Val (output 3 moved to it): the level the formula gives on every clock, for OR, AND and NOR.
- A's gate into Rst, A on /4: everything starts over every 4 clocks, so B (/3) has a period of 4.
- The three LEDs: the OS's Meters messages carry A, B and Logic as bits 0, 1 and 2.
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
SETTLE = 9600          # 100 ms at 96 kHz: the patch being set up
HIGH = 428167          # the logic high, 64 units, in the recording
PARAMS = "3 119 40 0 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 15 0 0 0 0 "
THIRD = "0 2 2 0 3 2 1 \n"
RST, CVA = "0 3 1 0 3 0 1 \n", "0 3 2 0 4 0 1 \n"
OPS = [lambda a, b: a & b, lambda a, b: a | b, lambda a, b: a ^ b]


def record(rom, xml, patch, tmp):
    pch, wav, pc = (os.path.join(tmp, "t." + e) for e in ("pch", "wav", "pc"))
    open(pch, "w").write(patch)
    subprocess.run([BIN, rom, pch, "--note", "-1", "--seconds", "4", "--wav", wav], check=True, capture_output=True,
                   env=dict(os.environ, G1_MODULES_XML=xml, G1_PCPORT_LOG=pc))
    record.pc = open(pc, "rb").read()
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [a[k::ch] for k in range(ch)]


def rises(c):
    return [i for i in range(SETTLE, len(c)) if c[i] > HIGH / 2 >= c[i - 1]]


def lane(n, buttons, rot, span):
    """The lane's marked divisions that fire on clock n, as bits (bit k: division k + 1)."""
    fired = sum(1 << k for k in range(16) if n % (k + 1) == 0)
    mask = (1 << span) - 1
    low, r = fired & mask, rot % span
    turned = ((low >> r) | (low << (span - r))) & mask | (fired & ~mask)
    return turned & sum(1 << (d - 1) for d in buttons)


def model(n, a, b, rot_a=0, rot_b=0, logic=0, span=16):
    """(A, B, Logic as 0 or 1, Val as a fraction of the logic high) on clock n."""
    ha, hb = lane(n, a, rot_a, span), lane(n, b, rot_b, span)
    ga, gb = int(ha != 0), int(hb != 0)
    g = OPS[logic % 3](ga, gb) ^ (logic >= 3)
    bits = OPS[logic % 3](ha, hb) ^ (0xFFFF if logic >= 3 else 0)
    val = sum(2.0 ** -(k + 1) for k in range(16) if bits >> k & 1)
    return ga, gb, g, val


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    base = open(os.path.join(HERE, "divider.pch")).read()
    assert PARAMS in base and THIRD in base
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    with tempfile.TemporaryDirectory() as tmp:
        def play(a=(2,), b=(3,), rot_a=0, rot_b=0, logic=0, span=16, cables="", third=2):
            buttons = [int(d in a) for d in range(1, 17)] + [int(d in b) for d in range(1, 17)]
            p = base.replace(PARAMS, "3 119 40 " + " ".join(map(str, buttons + [rot_a, rot_b, logic, span - 1])) + " 0 0 0 0 ")
            p = p.replace(THIRD, f"0 2 2 0 3 {third} 1 \n" + cables)
            oa, ob, o3, clk = record(rom, xml, p, tmp)
            e = rises(clk)[:-1]
            return oa, ob, o3, clk, e

        def gates(ch, e):
            """On each clock: is the output high 100 samples after the edge."""
            return [int(ch[i + 100] > HIGH / 2) for i in e]

        def fits(e, got, **kw):
            """The count the first clock had, if the outputs are the model's from some count on."""
            for n0 in range(1, 5040):
                if all(tuple(g) == model(n0 + i, **kw)[:len(g)] for i, g in enumerate(got)):
                    return n0
            return None

        oa, ob, ol, clk, e = play()
        ga, gb, gl = gates(oa, e), gates(ob, e), gates(ol, e)
        n0 = fits(e, list(zip(ga, gb, gl)), a=(2,), b=(3,))
        report("/2 on A, /3 on B", n0 is not None and sum(ga) > 80 and sum(gl) > 25,
               f"{len(e)} clocks: A on {sum(ga)}, B on {sum(gb)}, Logic (AND) on {sum(gl)}, as the model from clock {n0}")
        ups = [[i for i in rises(ch) if e[0] <= i < e[-1]] for ch in (oa, ob, ol)]
        late = sorted({min(i - x for x in e if x <= i) for ch in ups for i in ch})
        falls = [i for i in range(e[0], e[-1]) if clk[i] <= HIGH / 2 < clk[i - 1]]
        down = sorted({min(i - x for x in falls if x <= i) for ch in (oa, ob, ol)
                       for i in range(falls[0], e[-1]) if ch[i] <= HIGH / 2 < ch[i - 1]})
        report("The gates' edges", late == [12] and down and max(down) <= 4,
               f"they rise {late} samples after the clock's edge and fall {down} after its fall")

        meters, at = set(), 0
        while (at := record.pc.find(bytes.fromhex("f033500601" "3a"), at)) >= 0:
            if record.pc[at + 18:at + 19] == b"\xf7":     # a whole message (19 bytes): the log
                meters.add(record.pc[at + 7] | record.pc[at + 8] << 7)   # can cut one; B, then A
            at += 1
        report("3 LEDs", meters and meters <= {0, 1, 2, 7} and len(meters) >= 3,
               f"the meter carried {sorted(meters)} (A is 1, B 2, all three 7)")

        for a, b in (((3, 4), (1,)), ((2, 5, 16), (7, 8))):
            oa, ob, ol, _, e = play(a=a, b=b)
            got = list(zip(gates(oa, e), gates(ob, e), gates(ol, e)))
            n0 = fits(e, got, a=a, b=b)
            report(f"A {a}, B {b}", n0 is not None, f"A on {sum(g[0] for g in got)} of {len(e)} clocks, B on {sum(g[1] for g in got)}, as the model from clock {n0}")

        for rot_a, rot_b, span, a, b in ((1, 0, 16, (2,), (3,)), (5, 15, 16, (2,), (3, 4)), (3, 1, 4, (2, 8), (1,)),
                                         (9, 9, 1, (1,), (2,)), (2, 7, 6, (1, 3), (6, 12))):
            oa, ob, ol, _, e = play(a=a, b=b, rot_a=rot_a, rot_b=rot_b, span=span)
            got = list(zip(gates(oa, e), gates(ob, e), gates(ol, e)))
            n0 = fits(e, got, a=a, b=b, rot_a=rot_a, rot_b=rot_b, span=span)
            report(f"Rot A {rot_a}, Rot B {rot_b}, Span {span}, A {a}, B {b}", n0 is not None,
                   f"A on {sum(g[0] for g in got)} of {len(e)} clocks, B on {sum(g[1] for g in got)}, as the model from clock {n0}")

        oa, ob, ol, _, e = play(cables=CVA + "0 2 2 0 4 0 1 \n", third=9)     # output 3: the Constant
        units = ol[-1] / (HIGH / 64)
        got = list(zip(gates(oa, e), gates(ob, e)))
        n0 = fits(e, got, a=(2,), b=(3,), rot_a=round(2 * units))
        report("A Constant in Rot A's CV", n0 is not None and units >= 1,
               f"the Constant is {units:.2f} units: A as with Rot A at {round(2 * units)}, from clock {n0}")

        for logic, name in enumerate(("AND", "OR", "XOR", "NAND", "NOR", "XNOR")):
            oa, ob, ol, _, e = play(a=(2, 3), b=(3, 4), logic=logic)
            ga, gb, gl = gates(oa, e), gates(ob, e), gates(ol, e)
            want = [OPS[logic % 3](x, y) ^ (logic >= 3) for x, y in zip(ga, gb)]
            report(f"Logic {name}", gl == want and 0 < sum(gl) < len(gl), f"high on {sum(gl)} of {len(e)} clocks")

        for logic, name in ((1, "OR"), (0, "AND"), (4, "NOR")):
            la, lb = (1, 2, 3), (1, 2, 5)
            *_, val, _, e = play(a=la, b=lb, logic=logic, third=3)
            got = [val[i + 100] / HIGH for i in e]
            # the count of the first clock: the one from which every level is the formula's
            n0 = next((n for n in range(1, 5040)
                       if all(abs(g - model(n + k, la, lb, logic=logic)[3]) < 0.002 for k, g in enumerate(got))), None)
            levels = sorted({round(g, 3) for g in got})
            report(f"Val, {name}", n0 is not None and len(levels) >= 2,
                   f"{len(levels)} levels {levels[:6]}..., each within 0.002 of the high of the formula, from clock {n0}")

        oa, ob, ol, _, e = play(a=(4,), b=(3,), cables=RST)
        ga, gb = gates(oa, e), gates(ob, e)
        per = lambda g, n: all(g[i] == g[i + n] for i in range(8, len(g) - n))
        report("A into Rst", per(ga, 4) and per(gb, 4) and not per(gb, 3) and sum(gb) > 30,
               f"A on {sum(ga)} of {len(e)} clocks, B on {sum(gb)}: both repeat every 4 clocks")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
