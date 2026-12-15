#!/usr/bin/env python3
"""Checks Follow (frame8's variant 43) in G1-Emu with the G1-Mods ROM.

    modules/follow/check_follow.py

The patch (made here, as follow.pch is laid out): a MasterOsc a little over C6 (its coarse 88) whose
pitch an LFO's square steps up and down by about an octave (pitch mod 1 at 70: 1505 and 727 Hz); an
OscSlvE on Follow's Mst on output 1, another on the MasterOsc itself on output 2, both at the master's
pitch. Each period of both is measured (from rising zero crossing to rising zero crossing). The direct
slave jumps at each step; at each step the followed one's way still to go (in cents, as a share of the
step) is read, and the times it gets to half and to a tenth are taken (t50, t90). A one-pole in the
pitch has t50 = tau ln 2, t90 = tau ln 10, tau = -1 / (96000 ln(1 - g)), g the share of the way a
sample covers, which Follow's law and follow.asm give (theory() below).
- Follow 127: the followed slave is the master, each period within 1 cent of the direct one's (where
  the direct one is steady: the period a step falls in is neither's pitch).
- Follow 96, 80, 64, 48, 32, 16 and 0: t50 and t90 going up and going down within 10 % of the one-pole's,
  and t90 - t50 (free of where in a period the step fell) up within 5 % of down.
- No stall: at Follow 48 (tau 89 ms) and 0 (1.43 s) the followed slave ends each step no further from
  the direct one than a one-pole leaves by then (and 20 % and 0.05 cent more), going up and going down.
  The Lag this comes from once stopped 0.29 semitone short going up.
- CV: a Constant into CV, CV amt 127. +8 (bipolar) follows as Follow 24 steps (two octaves of the time)
  faster, -8 as 24 slower: t90 - t50 within 10 % of those knob positions'.
- Nothing in Mst: the followed slave plays E4 (within 1 cent), as one with nothing in its master input.
- Follow moved while it glides (--param-at, 64 -> 0 -> 127): no HANG under G1_HANGCHECK, and at 127 it is
  the master again.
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
BIN = os.path.join(EMU, "build", "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
FS = 96000
E4 = 440 * 2 ** (-5 / 12)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import build as follow_build    # noqa: E402  (Follow's law, as the 68k sends it)


def patch(follow=64, amt=0, lfo=60, cv=None, plugged=True):
    """The patch: 1 MasterOsc, 2 Follow, 3 its slave, 4 the direct slave, 5 the LFO (a square), 6 a
    Constant into CV (bipolar, value cv) or nothing, 7 the outputs."""
    cables = ["0 1 0 0 5 0 1", "0 3 0 0 2 0 1", "0 4 0 0 1 0 1", "0 7 0 0 3 0 1", "0 7 1 0 4 0 1"]
    if plugged:
        cables.append("0 2 0 0 1 0 1")
    if cv is not None:
        cables.append("0 2 1 0 6 0 1")
    mods = ["1 97 0 4", "2 109 0 8", "3 13 0 12", "4 13 13 4", "5 26 0 0", "6 43 13 9", "7 4 13 0"]
    params = ["1 97 5 88 64 1 70 0", f"2 109 8 {follow} {amt} 0 0 0 0 0 0", "3 13 4 64 64 0 0", "4 13 4 64 64 0 0",
              f"5 26 6 {lfo} 1 4 0 1 0", f"6 43 2 {64 if cv is None else 64 + cv} 0", "7 4 3 127 0 0"]
    names = ["Master", "Follow", "Trailing", "Direct", "Steps", "CV", "2Output"]

    def block(tag, rows):
        return f"[{tag}]\n1 \n" + "".join(r + " \n" for r in rows) + f"[/{tag}]\n[{tag}]\n0 \n[/{tag}]\n"
    return ("[Header]\nVersion=Nord Modular patch 3.0\n0 127 0 127 2 0 0 1 4000 2 1 1 0 0 0 0 1 1 1 1 1 1 1 \n[/Header]\n"
            + block("ModuleDump", mods) + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n"
            + block("CableDump", cables) + block("ParameterDump", params)
            + "[MorphMapDump]\n0 0 0 0 \n[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
            + "[KnobMapDump]\n1 2 0 0 \n[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n"
            + block("CustomDump", ["1 1 0", "2 1 43", "3 1 0", "4 1 0"])
            + block("NameDump", [f"{i} {n}" for i, n in enumerate(names, 1)]))


def record(rom, xml, text, tmp, seconds, extra=()):
    """Both outputs; (followed, direct, the bench's output)."""
    pch, wav = (os.path.join(tmp, "t." + e) for e in ("pch", "wav"))
    open(pch, "w").write(text)
    if os.path.exists(wav):
        os.remove(wav)
    r = subprocess.run([BIN, rom, pch, "--note", "60", "--seconds", str(seconds), "--wav", wav, *extra],
                       capture_output=True, text=True, errors="replace",
                       env=dict(os.environ, G1_MODULES_XML=xml))
    w = wave.open(wav)
    n, ch = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 2 ** 23 for i in range(0, len(raw), 3)]
    return a[0::ch], a[1::ch], r.stdout + r.stderr


def periods(y):
    """[(the period's middle in seconds, its frequency)], from rising crossing to rising crossing."""
    t = [i - 1 + y[i - 1] / (y[i - 1] - y[i]) for i in range(1, len(y)) if y[i - 1] < 0 <= y[i]]
    return [((a + b) / 2 / FS, FS / (b - a)) for a, b in zip(t, t[1:])]


def at(ps, t):
    """The frequency of the period in ps whose middle is nearest to t."""
    return min(ps, key=lambda p: abs(p[0] - t))[1]


def steady(pf, pd):
    """[(t, cents of the followed slave from the direct one)] where the direct slave is steady (the same
    pitch 3 ms before and after: away from its steps)."""
    return [(t, cents(f, at(pd, t))) for t, f in pf
            if abs(cents(at(pd, t - 0.003), at(pd, t + 0.003))) < 1]


def cents(f, ref):
    return 1200 * math.log2(f / ref)


def theory(follow, cv_steps=0):
    """tau in seconds, from Follow's L (less cv_steps twelfths of an octave) as follow.asm makes g."""
    lw = max(0, min(follow_build.law(0), follow_build.law(follow) - cv_steps * follow_build.STEP))
    s, f = lw >> 18, (lw & (1 << 18) - 1) / (1 << 18)
    g = min(1 - 2 ** -23, math.floor((1 - f / 2) * 2 ** -s * 2 ** 23) / 2 ** 23)
    return -1 / (FS * math.log(1 - g))


def steps(followed, direct):
    """Each step of the direct slave: (when, up, cents from the old pitch to the new, [(t, the followed
    slave's way still to go as a share of the step)] until the next step, the old and new pitch)."""
    pd, pf = periods(direct), periods(followed)
    jumps = [i for i in range(1, len(pd)) if abs(cents(pd[i][1], pd[i - 1][1])) > 300]
    jumps = [i for k, i in enumerate(jumps) if k == 0 or i > jumps[k - 1] + 2]
    out = []
    for k, i in enumerate(jumps):
        if i < 20:
            continue
        old, new = pd[i - 5][1], pd[i + 3][1]
        t0 = (pd[i - 1][0] + pd[i][0]) / 2              # the step fell in the period between the two
        end = pd[jumps[k + 1] - 2][0] if k + 1 < len(jumps) else pd[-1][0]
        way = [(t - t0, cents(f, new) / cents(old, new)) for t, f in pf if t0 <= t <= end]
        out.append((t0, new > old, cents(new, old), way, old, new, end))
    return out


def crossing(way, share):
    """When the way still to go first falls to `share` (between the two periods around it)."""
    for (t1, w1), (t2, w2) in zip(way, way[1:]):
        if w1 > share >= w2:
            return t1 + (t2 - t1) * (w1 - share) / (w1 - w2)
    return None


def main():
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                    os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                    os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}", flush=True)
        ok &= good

    def lfo_for(tau):
        """An LFO rate whose half period holds 9 tau and a second (rate 60: about 1 s)."""
        half = max(1.0, 9 * tau)
        return min(60, math.floor(177 - 12 * math.log2(2 * 440 * half)))

    with tempfile.TemporaryDirectory() as tmp:
        def glide(follow, cv=None, cv_steps=0):
            tau = theory(follow, cv_steps)
            lfo = lfo_for(tau)
            half = 1 / (2 * 440 * 2 ** ((lfo - 177) / 12))
            fo, di, _ = record(rom, xml, patch(follow, 127 if cv is not None else 0, lfo, cv), tmp, 0.6 + 2.6 * half)
            res = {}
            for t0, up, size, way, old, new, end in steps(fo, di):
                t50, t90 = crossing(way, 0.5), crossing(way, 0.1)
                if t50 is not None and t90 is not None and up not in res:
                    tail = [w for t, w in way if t > end - t0 - 0.05]
                    res[up] = (t50, t90, size, abs(tail[-1] * size) if tail else None, end - t0)
            return tau, res

        # Follow 127: the master itself
        fo, di, _ = record(rom, xml, patch(127), tmp, 2.6)
        pf, pd = periods(fo), periods(di)
        worst = max(abs(c) for t, c in steady(pf, pd) if t > 0.2)
        report("Follow 127", worst < 1 and len(steps(fo, di)) >= 2,
               f"each period within {worst:.3f} cent of the direct slave's, through {len(steps(fo, di))} steps")

        taus = {}
        for follow in (96, 80, 64, 48, 32, 16, 0):
            tau, res = glide(follow)
            if True not in res or False not in res:
                report(f"Follow {follow}", False, f"no whole step up and down ({sorted(res)})")
                continue
            (u50, u90, us, utail, _), (d50, d90, ds, dtail, _) = res[True], res[False]
            tol = 0.10
            near = all(abs(m / (tau * math.log(k)) - 1) < tol for m, k in ((u50, 2), (d50, 2), (u90, 10), (d90, 10)))
            same = abs((u90 - u50) / (d90 - d50) - 1) < 0.05
            taus[follow] = ((u90 - u50) + (d90 - d50)) / 2 / math.log(5)
            report(f"Follow {follow}", near and same,
                   f"tau {1000 * tau:.1f} ms (t50 {1000 * tau * math.log(2):.1f}, t90 {1000 * tau * math.log(10):.1f}); "
                   f"up {us:+.0f} cents: t50 {1000 * u50:.1f} ms, t90 {1000 * u90:.1f}; "
                   f"down {ds:+.0f}: t50 {1000 * d50:.1f}, t90 {1000 * d90:.1f}; "
                   f"t90 - t50 up/down {(u90 - u50) / (d90 - d50):.3f}")
            if follow in (48, 0):
                # what a one-pole leaves of the step by then, and a little more (the measure's own error)
                left = {u: abs(res[u][2]) * math.exp(-res[u][4] / tau) * 1.2 + 0.05 for u in res}
                report(f"Follow {follow}, no stall", utail is not None and dtail is not None
                       and utail < left[True] and dtail < left[False],
                       f"{res[True][4]:.2f} s after the step up {utail:.3f} cent off the direct slave "
                       f"(a one-pole: {left[True] - 0.05:.3f}), {res[False][4]:.2f} s after the step down {dtail:.3f} "
                       f"cent ({left[False] - 0.05:.3f})")

        for cv, steps_ in ((8, 24), (-8, -24)):
            _, res = glide(48, cv=cv, cv_steps=steps_)
            ref = 48 + steps_
            if ref not in taus:
                _, rr = glide(ref)
                taus[ref] = sum(rr[u][1] - rr[u][0] for u in rr) / len(rr) / math.log(5)
            got = sum(res[u][1] - res[u][0] for u in res) / len(res) / math.log(5) if res else float("nan")
            report(f"CV {cv:+d} at Follow 48", bool(res) and abs(got / taus[ref] - 1) < 0.10,
                   f"tau {1000 * got:.1f} ms, Follow {ref}'s {1000 * taus[ref]:.1f} ms")

        fo, _, _ = record(rom, xml, patch(64, plugged=False), tmp, 1.5)
        f = [f for t, f in periods(fo) if t > 1.0]
        fe = sum(f) / len(f)
        report("nothing in Mst", abs(cents(fe, E4)) < 1, f"{fe:.2f} Hz, {cents(fe, E4):+.2f} cents from E4")

        fo, di, out = record(rom, xml, patch(64), tmp, 3.0,
                             ("--param-at", "0.7:1:2:0:0", "--param-at", "1.3:1:2:0:96", "--param-at", "2.0:1:2:0:127"))
        hang = [ln for ln in out.splitlines() if ln.startswith("HANG")]
        pd = periods(di)
        late = [abs(c) for t, c in steady(periods(fo), pd) if t > 2.1]
        report("Follow moved while it glides", not hang and late and max(late) < 1,
               (hang[0] if hang else "no HANG") + f"; at 127 again within {max(late):.3f} cent of the master")

    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
