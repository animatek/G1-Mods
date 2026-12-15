#!/usr/bin/env python3
"""Checks Follow (frame8's variant 43) in G1-Emu with the G1-Mods ROM.

    modules/follow/check_follow.py

The patch (made here, as follow.pch is laid out): a MasterOsc a little over C6 (its coarse 88) whose
pitch an LFO's square steps up and down by about an octave (pitch mod 1 at 70: 1505 and 727 Hz); an
OscSlvE on Follow's Mst on output 1, another on the MasterOsc itself on output 2, both at the master's
pitch. Each period of both is measured (from rising zero crossing to rising zero crossing). The direct
slave jumps at each step; at a step the followed one's way still to go (in cents, as a share of the
step) is read until the next step, and tau is fitted to it (a straight line through its logarithm, from
97 % to 3 %); t50 and t90 are the times it gets to half and to a tenth. A one-pole in the pitch has
t50 = tau ln 2, t90 = tau ln 10, tau = -1 / (96000 ln(1 - g)), g the share of the way a sample covers,
which Follow's law and follow.asm give (theory() below). Each step is taken in a run of its own with
Follow at 127 until 50 ms before it, so the follower starts from the master's old pitch however slow
it then is; the LFO is slowed (to a half period of up to 5.8 s) for the slow positions.
- Follow 127: the followed slave is the master, each period within 1 cent of the direct one's (where
  the direct one is steady: the period a step falls in is neither's pitch).
- Follow 96 down to 1: tau going up and going down each within 5 % of the one-pole's, up within 2 % of
  down; no stall: what is left at the end of the step is no more than a one-pole leaves by then (and
  20 % and 0.05 cent more). The Lag this comes from once stopped 0.29 semitone short going up.
- Follow 0 holds: set 50 ms before a step up, the followed slave stays within 0.05 cent of where it
  was for a second; Follow 64 then lets it glide on from there, at Follow 64's tau, to the new pitch.
- Follow and CV down to the hold: Follow 24 with a Constant at -40 (CV amt 127: ten octaves of the
  time more, past the hold) holds as Follow 0 does; the Constant back to 0 and it glides on at Follow
  24's tau.
- CV: +8 (bipolar) at Follow 48 follows as Follow 72 (two octaves of the time faster), -8 as Follow 24:
  tau within 5 % of those positions'.
- Nothing in Mst: the followed slave plays E4 (within 1 cent), as one with nothing in its master input.
- Follow moved while it glides (--param-at, 64 -> 0 -> 96 -> 127): no HANG under G1_HANGCHECK, and at
  127 it is the master again.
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
    """tau in seconds, from Follow's L (less cv_steps twelfths of an octave) as follow.asm makes g: s and F
    from L, g = (1 - F / 2) 2^-s with 1 - F / 2 cut to 24 bits; None where it holds."""
    lw = max(0, follow_build.law(follow) - cv_steps * follow_build.STEP)
    if lw >= follow_build.HOLD:
        return None
    s, f = lw >> 18, (lw & (1 << 18) - 1) / (1 << 18)
    g = min(1 - 2 ** -23, math.floor((1 - f / 2) * 2 ** 23) / 2 ** 23) * 2 ** -s
    return -1 / (FS * math.log(1 - g))


def half_period(lfo):
    """The LFO's half period at a rate (its range Lo), in seconds."""
    return 1 / (2 * 440 * 2 ** ((lfo - 177) / 12))


def fit_tau(way):
    """tau from a straight line through ln(the way still to go) against time, where it is 3 % to 97 %."""
    pts = [(t, math.log(w)) for t, w in way if 0.03 < w < 0.97]
    if len(pts) < 10:
        return None
    n = len(pts)
    mt, ml = sum(t for t, _ in pts) / n, sum(l for _, l in pts) / n
    slope = sum((t - mt) * (l - ml) for t, l in pts) / sum((t - mt) ** 2 for t, _ in pts)
    return -1 / slope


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

    RATES = (60, 48, 40, 34, 30)        # the LFO's rates: half periods of 0.98, 1.96, 3.1, 4.4 and 5.8 s

    def lfo_for(tau):
        """The slowest needed: a half period that holds 9 tau, or the slowest there is."""
        return next((r for r in RATES if half_period(r) >= 9 * tau), RATES[-1])

    with tempfile.TemporaryDirectory() as tmp:
        edges = {}

        def edges_at(lfo):
            """[(when, up)] of the direct slave's steps at an LFO rate, from a run at Follow 127 (the same
            every run: the LFO runs from the patch's load)."""
            if lfo not in edges:
                fo, di, _ = record(rom, xml, patch(127, lfo=lfo), tmp, 0.4 + 3.5 * half_period(lfo))
                edges[lfo] = [(t0, up) for t0, up, *_ in steps(fo, di)]
            return edges[lfo]

        def glide(follow, up, cv=None, extra=(), lfo=None):
            """One step (up or down), with Follow at 127 until 50 ms before it (so the follower starts from
            where the master was) and at `follow` from then on: (the step's way, its size in cents, how long
            it lasts, the old and new pitch), measured to the next step."""
            lfo = lfo or lfo_for(theory(follow, 0) or 10)
            es = edges_at(lfo)
            k = next(i for i, (t, u) in enumerate(es) if u == up and i + 1 < len(es))
            t0, t1 = es[k][0], es[k + 1][0]
            fo, di, out = record(rom, xml, patch(127, 127 if cv is not None else 0, lfo, cv), tmp, t1 - 0.01,
                                 ("--param-at", f"{t0 - 0.05:.3f}:1:2:0:{follow}", *extra))
            st = min(steps(fo, di), key=lambda x: abs(x[0] - t0))
            _, _, size, way, old, new, end = st
            return way, size, end - st[0], old, new, fo, di, st[0], out

        # Follow 127: the master itself
        fo, di, _ = record(rom, xml, patch(127), tmp, 2.6)
        worst = max(abs(c) for t, c in steady(periods(fo), periods(di)) if t > 0.2)
        report("Follow 127", worst < 1 and len(steps(fo, di)) >= 2,
               f"each period within {worst:.3f} cent of the direct slave's, through {len(steps(fo, di))} steps")

        taus = {}
        for follow in (96, 80, 72, 64, 48, 32, 24, 20, 16, 12, 8, 4, 1):
            tau = theory(follow)
            got = {}
            for up in (True, False):
                way, size, span, old, new, *_ = glide(follow, up)
                t50, t90, ft = crossing(way, 0.5), crossing(way, 0.1), fit_tau(way)
                left = abs(way[-1][1] * size)
                got[up] = (ft, t50, t90, size, span, left)
            (fu, u50, u90, us, uspan, uleft), (fd, d50, d90, ds, dspan, dleft) = got[True], got[False]
            good = fu is not None and fd is not None and abs(fu / tau - 1) < 0.05 and abs(fd / tau - 1) < 0.05 \
                and abs(fu / fd - 1) < 0.02
            # no stall: what is left at the end is no more than a one-pole leaves (and 20 % and 0.05 cent)
            stall = all(got[u][5] < abs(got[u][3]) * math.exp(-got[u][4] / tau) * 1.2 + 0.05 for u in got)
            taus[follow] = (fu + fd) / 2 if good else None
            ms = lambda v: "-" if v is None else (f"{1000 * v:.1f} ms" if v < 1 else f"{v:.2f} s")
            report(f"Follow {follow}", good and stall,
                   f"tau {ms(tau)}; up {us:+.0f} cents: tau {ms(fu)}, t50 {ms(u50)}, t90 {ms(u90)}, {uleft:.3f} cent left "
                   f"after {uspan:.1f} s; down: tau {ms(fd)}, t50 {ms(d50)}, t90 {ms(d90)}, {dleft:.3f} cent left; "
                   f"up/down {fu / fd if fu and fd else float('nan'):.4f}")

        # Follow 0 holds: set 50 ms before a step, the follower stays where it was; Follow 64 a second after
        # the step lets it glide on from there
        lfo = 40
        t0 = next(t for t, u in edges_at(lfo) if u)
        way, size, span, old, new, fo, di, ts, out = glide(0, True, lfo=lfo, extra=("--param-at", f"{t0 + 1.0:.3f}:1:2:0:64"))
        held = [abs(w * size) for t, w in way if 0.01 < t < 0.99]
        after = [w for t, w in way if t > 1.0]
        moved = fit_tau([(t - 1.0, w / after[0]) for t, w in way if t > 1.0]) if after else None
        report("Follow 0 holds", max(abs(size - h) for h in held) < 0.05 and after and abs(after[-1] * size) < 1
               and moved and abs(moved / theory(64) - 1) < 0.05,
               f"for the second after the step within {max(abs(size - h) for h in held):.3f} cent of where it was "
               f"({size:+.0f} cents from the master); Follow 64 then: on from there, tau {1000 * moved:.1f} ms "
               f"(Follow 64's {1000 * theory(64):.1f}), {abs(after[-1] * size):.3f} cent left")

        # the CV to the hold: Follow 24 with -40 at CV amt 127 is 10 octaves of the time more, past the hold;
        # the Constant back to 0 a second after the step, and it glides on as Follow 24 does
        way, size, span, old, new, fo, di, ts, out = glide(24, True, cv=-40, lfo=lfo,
                                                           extra=("--param-at", f"{t0 + 1.0:.3f}:1:6:0:64"))
        held = [abs(w * size) for t, w in way if 0.01 < t < 0.99]
        after = [w for t, w in way if t > 1.0]
        moved = fit_tau([(t - 1.0, w / after[0]) for t, w in way if t > 1.0]) if after else None
        report("Follow and CV down to the hold", max(abs(size - h) for h in held) < 0.05 and moved
               and abs(moved / theory(24) - 1) < 0.05,
               f"for the second after the step within {max(abs(size - h) for h in held):.3f} cent of where it was; "
               f"the CV back to 0: on from there, tau {1000 * moved:.1f} ms (Follow 24's {1000 * theory(24):.1f})")

        for cv, steps_ in ((8, 24), (-8, -24)):
            ref = 48 + steps_
            way, *_ = glide(48, True, cv=cv, lfo=lfo_for(theory(ref)))
            got = fit_tau(way)
            report(f"CV {cv:+d} at Follow 48", got is not None and taus.get(ref) is not None and abs(got / taus[ref] - 1) < 0.05,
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
