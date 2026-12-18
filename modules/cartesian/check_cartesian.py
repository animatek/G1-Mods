#!/usr/bin/env python3
"""Checks Cartesian (frame40's variant 4) in G1-Emu with the G1-Mods ROM.

    modules/cartesian/check_cartesian.py           the checks
    modules/cartesian/check_cartesian.py --pch     writes cartesian.pch (the demo patch)
    modules/cartesian/check_cartesian.py --nobuild the checks on the ROM and NME data out/ has

Every cell has a value of its own (8 c + 4 for cell c), so Out says which cell the sequencer is on. The
clocks are a ClkGen (Clk X), LFOs and ClkDivs; the four channels of a 4Output carry what each case reads.
A model of the module (model(), below: the paths, the switches, the arming, one event a tick, Rst then Y
then X) gives the cell after every edge, which is compared with Out a little after it.
- XY (Path 0), Clk X alone: along row 0, round and round; Clk Y alone: down column 0; both, unrelated: the
  model, cell by cell; X and Y the cell's column and row, 32 units each.
- Switches: a cell that is off is skipped along the row and down the column; a row all off holds X (no gate).
- Path 1-16: each of the sixteen paths visits its cells in its order (four Cartesians a run, Out on each
  channel); with cells off, the path without them.
- A path and Clk Y: the next path at every Y edge, the same step on it (the model); from Path 16 round to
  Path 1, never to XY.
- Rst: the first cell that is on, at once; the next clock plays it; on a path, Path's own path again.
- Two clocks on one edge (the ClkGen into both): Y first, then X, a tick apart (X first does not fit).
- Gate: high from a move that found a cell, while that clock is high; low on a hold.
- Range: Out scales with it; Out is the value as a unipolar Constant has it (value / 128 of 0.25).
- Every cell off: nothing moves, Gate stays low.
- Wait (Off 1): every cell in order, on or off (X and Y say so); the model's gate (none on an off cell) and Out
  (the last cell that was on); with Clk Y, XY and a path; Rst to the first cell even when it is off, and a rest
  there; every cell off: it walks, silent. Off and a switch turned while it plays.
- Switches turned while it plays (the switches' routine on the 68k): the path without the cells, then with one
  back; a value turned: Out follows.
- The step LEDs: the OS's meter carries the cell, 0-15.
- The demo, cartesian.pch, is what demo() writes, and it sounds.
Exit code 0 when all hold.
"""
import os
import bisect
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools")]
from build import PATHS  # noqa: E402

BUILD = os.environ.get("G1MODS_BUILD", "all")   # which modules the ROM has (patch_rom.py)
EMU = os.path.join(ROOT, "..", "G1-Emu")
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(EMU, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
FS = 96000
SETTLE = 9600              # 100 ms: the patch being set up
VALUES = [8 * c + 4 for c in range(16)]
CART = 3                   # the Cartesian's module (the first of them)
OUT4 = 2                   # the 4Output


def params(on=(1,) * 16, values=VALUES, path=0, rng=127, off=0):
    """A Cartesian's 40 parameters: path is the knob, 0 XY, 1-16 the paths; off 0 Skip, 1 Wait."""
    return list(values) + list(on) + [path, rng, off] + [0] * 5


def patch(carts, others=(), cables=(), outs=(), name="Cartesian"):
    """carts: each Cartesian's 40 parameters (modules 3, 4...); others: (index, type, params); cables: (to
    module, its input, from module, its output); outs: the 4Output's four inputs, (module, output)."""
    mods = [(1, 68, [64, 1])] + [(OUT4, 3, [100])] + [(CART + k, 119, p) for k, p in enumerate(carts)] + list(others)
    block = lambda tag, rows: f"[{tag}]\n1 \n" + "".join(r + "\n" for r in rows) + f"[/{tag}]\n[{tag}]\n0 \n[/{tag}]\n"
    rows = [f"0 {to} {i} 0 {fr} {o} 1 " for to, i, fr, o in cables]
    rows += [f"0 {OUT4} {k} 0 {fr} {o} 1 " for k, (fr, o) in enumerate(outs)]
    names = {68: "ClkGen", 3: "4Output", 119: name, 25: "LFOB", 69: "ClkDiv", 43: "Constant"}
    return ("[Header]\nVersion=Nord Modular patch 3.0\n0 127 0 127 2 0 0 1 4000 2 0 0 0 0 15 2 1 1 1 1 1 1 1 \n"
            "[/Header]\n"
            + block("ModuleDump", [f"{i} {t} {2 + 9 * (k % 3)} {2 + 12 * (k // 3)} " for k, (i, t, _) in enumerate(mods)])
            + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n"
            + block("CableDump", rows)
            + block("ParameterDump", [f"{i} {t} {len(p)} " + " ".join(map(str, p)) + " " for i, t, p in mods])
            + "[MorphMapDump]\n0 0 0 0 \n[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
            "[KnobMapDump]\n[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n"
            + block("CustomDump", [f"{i} 1 4 " for i, t, _ in mods if t == 119])
            + block("NameDump", [f"{i} {names.get(t, 'M')}{i}" for i, t, _ in mods]))


# the demo (cartesian.pch): sixteenths from a ClkGen into Clk X, every fifth of them (a ClkDiv) into Clk Y, so the
# row's four cells play while the rows go by in fives; Out through a Scale Quantizer (C major) into an OscA, Gate
# into an AD-Env
DEMO_VALUES = [0, 8, 14, 18, 24, 18, 28, 32, 4, 14, 22, 10, 36, 30, 24, 16]
DEMO_ON = [1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0]


def demo():
    block = lambda tag, rows: f"[{tag}]\n1 \n" + "".join(r + "\n" for r in rows) + f"[/{tag}]\n[{tag}]\n0 \n[/{tag}]\n"
    mods = [(1, 68, 0, 0, [64, 1]), (2, 69, 0, 4, [4]), (3, 119, 1, 0, params(DEMO_ON, DEMO_VALUES)),
            (4, 125, 2, 0, [0, 1, 4]), (5, 7, 2, 2, [40, 64, 64, 64, 2, 127, 0, 0, 0, 0]), (6, 84, 2, 8, [0, 60, 0]),
            (7, 4, 2, 11, [110, 0, 0])]
    cables = ["1 3 0 0 1 1 1 ", "1 2 0 0 1 1 1 ", "1 3 1 0 2 0 1 ", "1 4 0 0 3 0 1 ", "1 5 2 0 4 0 1 ",
              "1 6 0 0 3 1 1 ", "0 6 1 0 5 0 1 ", "0 7 0 0 6 1 1 ", "0 7 1 0 6 1 1 "]
    names = ["Clock", "Div5", "Cartesian", "Scale", "Osc", "Env", "Out"]
    return ("[Header]\nVersion=Nord Modular patch 3.0\n0 127 0 127 2 0 0 1 4000 2 0 0 0 0 15 2 1 1 1 1 1 1 1 \n"
            "[/Header]\n" + block("ModuleDump", [f"{i} {t} {x} {y} " for i, t, x, y, _ in mods])
            + "[CurrentNoteDump]\n64 0 0 64 0 0 \n[/CurrentNoteDump]\n" + block("CableDump", cables)
            + block("ParameterDump", [f"{i} {t} {len(p)} " + " ".join(map(str, p)) + " " for i, t, _, _, p in mods])
            + "[MorphMapDump]\n0 0 0 0 \n[/MorphMapDump]\n[KeyboardAssignment]\n0 0 0 0 \n[/KeyboardAssignment]\n"
            "[KnobMapDump]\n[/KnobMapDump]\n[CtrlMapDump]\n[/CtrlMapDump]\n" + block("CustomDump", ["3 1 4 "])
            + block("NameDump", [f"{i} {n}" for (i, *_), n in zip(mods, names)]))


def record(rom, xml, text, tmp, seconds=3, *extra):
    pch, wav, pc = (os.path.join(tmp, "o." + e) for e in ("pch", "wav", "pc"))
    open(pch, "w").write(text)
    for f in (wav, pc):
        if os.path.exists(f):
            os.remove(f)
    subprocess.run([BIN, rom, pch, "--wav", wav, "--note", "-1", "--seconds", str(seconds), *extra], check=True,
                   capture_output=True, env=dict(os.environ, G1_MODULES_XML=xml, G1_PCPORT_LOG=pc,
                                                    G1_BOOTMS=os.environ.get("G1_BOOTMS", "4000")))
    record.pc = open(pc, "rb").read() if os.path.exists(pc) else b""
    w = wave.open(wav)
    n, c = w.getnframes(), w.getnchannels()
    raw = w.readframes(n)
    return [[int.from_bytes(raw[i + 3 * k:i + 3 * k + 3], "little", signed=True)
             for i in range(0, len(raw), 3 * c)] for k in range(4)]


HIGH = 428167             # the logic high in the recording ($200000 through the 4Output at 100)


def edges(x):
    """The samples at which x goes above 0 (a logic input's edge), after the patch has settled."""
    return [i for i in range(SETTLE, len(x)) if x[i] > 0 >= x[i - 1]]


def cell_xy(x, y):
    """The cell X and Y put out (a quarter of a logic high a column, a row), or None."""
    c, r = x / (HIGH / 4), y / (HIGH / 4)
    good = all(abs(v - round(v)) < 0.01 and 0 <= round(v) < 4 for v in (c, r))
    return 4 * round(r) + round(c) if good else None


def cell_of(v, rng=127):
    """The cell whose value Out is at, or None."""
    f = (v / HIGH * 128 / (rng / 127) - 4) / 8
    return round(f) if abs(f - round(f)) < 0.1 and 0 <= round(f) < 16 else None


class Model:
    """The module as its texts say it works, one event at a time (no ticks): the cell, the step, Clk Y's paths
    and the arming (Rst arms, and the module stays armed until a clock finds a cell). In Wait (wait) a clock
    lands on every cell, on or off. move() returns None when nothing moved, else whether the cell it moved to is
    on (its gate). vcell is the cell Out plays: the last one moved to that is on (None: not known yet)."""

    def __init__(self, on, mode, path, cell=0, s=0, yoff=0, arm=True, wait=False):
        self.on, self.mode, self.path, self.wait = on, mode, path, wait
        self.cell, self.s, self.yoff, self.arm = cell, s, yoff, arm
        self.vcell = None

    def land(self, s, cell):
        self.s, self.cell = s, cell
        if self.on[cell]:
            self.vcell = cell
        return bool(self.on[cell])

    def find(self, cells, q):
        for i in range(16):
            t = (q + 1 + i) % 16
            if self.wait or self.on[cells[t]]:
                return t
        return None

    def first(self):
        """Rst's search: the first step on the path (a path), the first cell in rows (XY)."""
        p = (self.path + self.yoff) % 16 if self.mode else 0
        t = self.find(PATHS[p][1], 15)
        return None if t is None else self.land(t, PATHS[p][1][t])

    def move(self, kind):
        if kind == "R":
            self.yoff, self.arm = 0, True
            self.first()
            return None
        if self.arm:
            got = self.first()
            self.arm = got is None
            return got
        r, c = divmod(self.cell, 4)
        if self.mode == 0:
            # along the row (Clk X) or down the column (Clk Y): the path restricted to them
            cells = [4 * r + (c + 1 + i) % 4 for i in range(4)] if kind == "X" else [4 * ((r + 1 + i) % 4) + c for i in range(4)]
            nxt = next((x for x in cells if self.wait or self.on[x]), None)
            if nxt is None:
                return None
            return self.land(nxt if kind == "X" else 4 * (nxt % 4) + nxt // 4, nxt)
        if kind == "Y":
            self.yoff = (self.yoff + 1) % 16
        cells = PATHS[(self.path + self.yoff) % 16][1]
        t = self.find(cells, self.s if kind == "X" else (self.s - 1) % 16)
        return None if t is None else self.land(t, cells[t])


def events(order="RYX", **inputs):
    """The edges of the recorded inputs ({"X": channel, ...}) in the order the module takes them: by time, and
    within a tick (four samples) Rst, then Clk Y, then Clk X."""
    return sorted(((i, k) for k, ch in inputs.items() for i in edges(ch)), key=lambda e: (e[0] // 4, order.index(e[1])))


def fit(evs, cells, on, mode, path, arm_states=(False, True), wait=False, key="cell"):
    """The model's start (cell, step, Y's paths, armed) from which its cell (key "vcell": the cell Out plays)
    after every event is the one read (cells, None where nothing could be read), or None."""
    for cell in range(16):
        for s in range(16):
            for yoff in (range(16) if mode else (0,)):
                for arm in arm_states:
                    m = Model(on, mode, path, cell, s, yoff, arm, wait)
                    for (_, k), want in zip(evs, cells):
                        m.move(k)
                        if want is not None and getattr(m, key) not in (want, None if key == "vcell" else -1):
                            break
                    else:
                        return (cell, s, yoff, arm)
    return None


def after(evs, n, ch, wait=200):
    """ch read a little after each event: before the next one, at most wait samples on; None for an event with
    the next within 16 samples (two edges at once: only the last one's cell is read)."""
    nxt = [e[0] for e in evs[1:]] + [n]
    return [None if j - i <= 16 else ch[min(i + wait, j - 2)] for (i, _), j in zip(evs, nxt)]


def main():
    if "--pch" in sys.argv:
        open(os.path.join(HERE, "cartesian.pch"), "w").write(demo())
        return
    rom = os.path.join(ROOT, "out", f"rom-{BUILD}.bin")
    xml = os.path.join(ROOT, "out", "nme-data", "modules.xml")
    if "--nobuild" not in sys.argv:
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "patch_rom.py"), BUILD,
                        os.path.join(EMU, "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"), rom], check=True)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "make_nme_data.py"),
                        os.path.join(ROOT, "..", "Nomad2026", "data"), os.path.dirname(xml)], check=True)
    ok = True

    def report(what, good, detail):
        nonlocal ok
        print(f"{what}: {detail} -> {'ok' if good else 'WRONG'}")
        ok &= bool(good)

    lfo = lambda i, rate, rng=1: (i, 25, [rate, rng, 64, 0, 1, 0, 0, 64])
    with tempfile.TemporaryDirectory() as tmp:
        play = lambda *a, seconds=2, extra=(), **k: record(rom, xml, patch(*a, **k), tmp, seconds, *extra)
        play_text = lambda text, seconds: record(rom, xml, text, tmp, seconds)

        def run(what, on=(1,) * 16, mode=0, path=0, y=None, rst=None, others=(), rec=("gate", "X", "Y"),
                seconds=2, fits=True, rng=127, wires=(), off=0, start=None):
            """One Cartesian, Clk X from the ClkGen (48 Hz), Clk Y and Rst from what is given ((module, output)).
            Out on channel 1, what rec names on the others (gate, X, Y, R, xo, yo, or a (module, output)).
            The model is fitted to the cells read after the events of the inputs recorded. mode and path are the
            model's: mode 0 is XY (the knob at 0), else path 0-15 is the knob at path + 1. With X and Y (xo, yo)
            recorded the cells are read from them, else from Out (not in Wait, off 1, where Out holds on an off
            cell); in Wait Out is checked against the model's last cell that is on. start: the model's start, from
            a run before of the same patch (the bench is the same every run), instead of a fit."""
            cables = [(CART, 0, 1, 0)] + ([(CART, 1, *y)] if y else []) + ([(CART, 2, *rst)] if rst else []) + list(wires)
            src = {"X": (1, 0), "Y": y, "R": rst, "gate": (CART, 1), "xo": (CART, 2), "yo": (CART, 3)}
            wait = bool(off)
            out, *chans = play([params(on=on, path=path + 1 if mode else 0, rng=rng, off=off)], others, cables,
                               [(CART, 0)] + [src[r] if isinstance(r, str) else r for r in rec], seconds=seconds)
            ch = dict(zip([r if isinstance(r, str) else "other" for r in rec], chans))
            res = dict(out=out, pc=record.pc, **ch)
            if not fits:
                return res
            assert (not y or "Y" in ch) and (not rst or "R" in ch)
            evs = events(**{k: ch[k] for k in "XYR" if k in ch})
            from_out = not ("xo" in ch and "yo" in ch)
            if not from_out:
                cells = [None if v is None else cell_xy(*v)
                         for v in after(evs, len(out), list(zip(ch["xo"], ch["yo"])))]
            else:
                cells = [None if v is None else cell_of(v, rng) for v in after(evs, len(out), out)]
            kinds = ", ".join(f"{sum(e[1] == k for e in evs)} {k}" for k in "XYR" if k in ch)
            if start is None:
                start = fit(evs, cells, on, mode, path, wait=wait, key="vcell" if wait and from_out else "cell")
                unread = sum(c is None for c, v in zip(cells, after(evs, len(out), out)) if v is not None)
                report(what, start is not None and unread < len(cells) // 10 and len(set(cells)) > 2,
                       f"{len(evs)} events ({kinds}), {len(set(cells) - {None})} cells, as the model from {start}")
            res.update(evs=evs, cells=cells, start=start)
            for c, place in (("xo", lambda cell: cell % 4), ("yo", lambda cell: cell // 4)):
                if start is not None and c in ch and from_out:
                    # one of X and Y, in a run again with a start known: the cell's column (row) after each event
                    m, n, bad = Model(on, mode, path, *start, wait=wait), 0, 0
                    for (_, k), v in zip(evs, after(evs, len(out), ch[c])):
                        m.move(k)
                        if v is not None:
                            n += 1
                            bad += abs(v - place(m.cell) * HIGH / 4) > 40
                    report(f"{what}: {c[0].upper()}", n > 20 and bad == 0,
                           f"{n} events, {bad} not the model's cell's {'column' if c == 'xo' else 'row'}")
            if start is not None and wait:
                m, n, bad = Model(on, mode, path, *start, wait=True), 0, 0
                for (_, k), v in zip(evs, after(evs, len(out), out)):
                    m.move(k)
                    if v is not None and m.vcell is not None:
                        n += 1
                        bad += cell_of(v, rng) != m.vcell
                report(f"{what}: Out", n > 20 and bad == 0,
                       f"{n} events, Out {bad} times not the value of the model's last cell that is on")
            if start is not None and "gate" in ch:
                m, gs, flags = Model(on, mode, path, *start, wait=wait), None, []
                for _, k in evs:
                    if gs == k or k == "R":
                        gs = None
                    got = m.move(k)
                    if got is not None:
                        gs = k if got else None
                    flags.append(gs)
                # the gate as the model has it, read every 50 samples but near an edge or a clock's fall
                near = sorted({i for c in ("X", "Y", "R") if c in ch for i in range(SETTLE, len(out))
                               if (ch[c][i] > 0) != (ch[c][i - 1] > 0)})
                bad = n = 0
                k = -1
                for i in range(evs[0][0] + 20, len(out) - 1, 50):
                    while k + 1 < len(evs) and evs[k + 1][0] <= i:
                        k += 1
                    j = bisect.bisect_left(near, i - 16)
                    if j < len(near) and near[j] <= i + 4:
                        continue
                    want = flags[k] is not None and ch[flags[k]][i] > 0
                    n += 1
                    bad += (ch["gate"][i] > HIGH / 2) != want
                report(f"{what}: Gate", bad == 0 and n > 100, f"{n} readings, {bad} not as the model's gate")
            return res

        # XY
        res = run("XY, Clk X and an LFO in Clk Y", y=(10, 0), others=[lfo(10, 100)])
        meters, at = set(), 0
        while (at := res["pc"].find(bytes.fromhex("f033500601" "3a"), at)) >= 0:
            # a whole message (19 bytes) only: the OS breaks a meter message off to send another first (its ACK of a
            # patch packet) and sends it again from its start, and the byte after "3a 00" is then that one's $F0
            if res["pc"][at + 18:at + 19] == b"\xf7":
                meters.add(res["pc"][at + 7])
            at += 1
        report("Step LEDs", meters <= set(range(16)) and len(meters) >= 10, f"the meter carried cells {sorted(meters)}")
        r = run("X and Y", y=(10, 0), others=[lfo(10, 100)], rec=("xo", "yo", "X"), fits=False)
        pts = [(cell_of(r["out"][i]), r["xo"][i], r["yo"][i]) for i in range(SETTLE, len(r["out"]), 97)]
        good = [abs(x - c % 4 * HIGH / 4) < 40 and abs(yv - c // 4 * HIGH / 4) < 40 for c, x, yv in pts if c is not None]
        report("X and Y outputs", len(good) > 1000 and all(good) and len({c for c, *_ in pts}) > 8,
               f"{sum(good)} of {len(good)} readings the cell's column and row, a quarter of a logic high each")
        off = [1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1, 1, 1, 0]
        r = run("XY with cells off", on=off, y=(10, 0), others=[lfo(10, 100)])
        seen = set(r["cells"]) - {None}
        report("XY: off cells skipped", not any(off[c] == 0 for c in seen) and len(seen) >= 8,
               f"cells seen {sorted(seen)}")
        # Path 1-16: every path in its order, four Cartesians a run, each its Out on a channel
        def paths(cases, what):
            outs = play([params(on=on, path=p + 1) for p, on in cases], (),
                        [(CART + k, 0, 1, 0) for k in range(len(cases))], [(CART + k, 0) for k in range(len(cases))])
            for (p, on), out in zip(cases, outs):
                seq = [cell_of(out[i]) for i in range(SETTLE, len(out)) if out[i] != out[i - 1]]
                want = [c for c in PATHS[p][1] if on[c]]
                n = len(want)
                at = want.index(seq[0]) if seq and seq[0] in want else None
                good = at is not None and len(seq) > 3 * n and all(c == want[(at + k) % n] for k, c in enumerate(seq))
                report(f"{what} {p + 1} {PATHS[p][0]}", good, f"{len(seq)} steps, {seq[:n + 2]}...")

        all_on = (1,) * 16
        for k in range(0, 16, 4):
            paths([(p, all_on) for p in range(k, k + 4)], "Path")
        holes = [1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 1, 0, 0, 1, 1, 1]
        paths([(4, holes), (7, holes), (14, holes), (12, [1, 0] * 8)], "Cells off, Path")
        r = run("Path 6 (SpirOut), Clk Y the next path", mode=1, path=5, y=(10, 0), others=[lfo(10, 100)])
        r = run("Path 15 (Rnd A), cells off, Clk Y", on=holes, mode=1, path=14, y=(10, 0), others=[lfo(10, 100)])
        # from Path 16 Clk Y goes round to Path 1 (Rows), never to XY: the model's paths go round the sixteen, and
        # the cells after every edge are the model's
        r = run("Path 16 (Rnd B), Clk Y round to Path 1, not XY", mode=1, path=15, y=(10, 0), others=[lfo(10, 100)])
        # switches and a value turned while it runs (the switches' routine on the 68k): Path 1 (Rows), 48 Hz
        out = play([params(path=1)], (), [(CART, 0, 1, 0)], [(CART, 0)], seconds=2.4,
                   extra=["--param-at", f"0.8:1:{CART}:17:0", "--param-at", f"0.8:1:{CART}:22:0",
                          "--param-at", f"1.4:1:{CART}:17:1", "--param-at", f"1.9:1:{CART}:3:127"])[0]
        seg = lambda a, b: [cell_of(out[i]) for i in range(int(a * FS), int(b * FS)) if out[i] != out[i - 1]]
        s1, s2, s3 = seg(0.2, 0.75), seg(0.9, 1.35), seg(1.5, 1.85)
        late = [out[i] for i in range(int(1.95 * FS), len(out)) if cell_of(out[i]) is None]
        report("Switches turned while it plays", {1, 6} <= set(s1) and not {1, 6} & set(s2) and len(set(s2)) == 14
               and 1 in s3 and 6 not in s3 and late and abs(max(late) - 127 / 128 * HIGH) < 40,
               f"cells before {sorted(set(s1))}, with On 2 and On 7 off {sorted(set(s2))}, On 2 back {sorted(set(s3))}; "
               f"Val 4 at 127: Out {max(late) if late else None}")
        # Rst
        late = [0] * 5 + [1] * 11
        r = run("XY, Rst (an LFO)", on=late, rst=(11, 0), others=[lfo(11, 80)], rec=("gate", "X", "R"),
                seconds=3)
        rs = [k for k, (i, e) in enumerate(r["evs"]) if e == "R"]
        first = [r["cells"][k] for k in rs]
        armed = [r["cells"][k + 1] for k in rs if k + 1 < len(r["evs"]) and r["evs"][k + 1][1] == "X"]
        quick = [next((j - i for j in range(i, i + 400) if cell_of(r["out"][j]) == 5), None) for i, e in r["evs"] if e == "R"]
        report("Rst: the first cell that is on, at once, and the next clock plays it",
               len(rs) >= 3 and set(first) == {5} and set(armed) == {5} and all(q is not None and q <= 16 for q in quick),
               f"{len(rs)} Rst: the cell after each {first}, after the next Clk X {armed}, Out there {quick} samples after the edge")
        r = run("Path 10 (SpirCCW), Clk Y and Rst", mode=1, path=9, y=(10, 0), rst=(11, 0),
                others=[lfo(10, 100), lfo(11, 80)], rec=("X", "Y", "R"), seconds=3)
        rs = [r["cells"][k] for k, (i, e) in enumerate(r["evs"]) if e == "R"]
        report("Path mode: Rst back to Path's own path's first step", len(rs) >= 3 and set(rs) == {PATHS[9][1][0]},
               f"the cell after each Rst {rs}")
        # two clocks on one edge: the ClkGen into Clk X and Clk Y
        r = run("XY, one clock into Clk X and Clk Y", on=off, y=(1, 0), rec=("gate", "X", "Y"))
        ties = sum(1 for a, b in zip(r["evs"], r["evs"][1:]) if a[0] == b[0] and (a[1], b[1]) == ("Y", "X"))
        evs = events("RXY", X=r["X"], Y=r["Y"])
        other = fit(evs, [None if v is None else cell_of(v) for v in after(evs, len(r["out"]), r["out"])], off, 0, 0)
        report("Clk Y, then Clk X, on one edge", ties > 50 and r["start"] is not None and other is None,
               f"{ties} edges of both, the cells as the model's taking Y first (X first: {other})")
        # Range, and Out against a unipolar Constant
        run("Range 64", y=(10, 0), others=[lfo(10, 100)], rng=64)
        r = play([params(values=[100] * 16)], [(13, 43, [100, 1])], [(CART, 0, 1, 0)], [(CART, 0), (13, 0)])
        a, b = r[0][-1], r[1][-1]
        report("Out as a unipolar Constant", abs(a - b) <= 2 and abs(a - 100 / 128 * HIGH) < 40,
               f"a cell at 100 gives {a}, a unipolar Constant at 100 {b}")
        # every cell off: nothing moves, no gate
        r = run("All off", on=(0,) * 16, y=(10, 0), others=[lfo(10, 100)], fits=False)
        moves = sum(1 for i in range(SETTLE, len(r["out"])) if r["out"][i] != r["out"][i - 1])
        report("Every cell off: it holds", moves == 0 and max(r["gate"][SETTLE:]) <= 0 and len(edges(r["X"])) > 50,
               f"{len(edges(r['X']))} Clk X and {len(edges(r['Y']))} Clk Y: Out moved {moves} times, the gate's top {max(r['gate'][SETTLE:])}")
        # Wait (Off 1): every cell in order, on or off; on an off cell no gate, Out holds, X and Y move
        r = run("Wait, Path 4 (ColSnk), cells off", on=holes, mode=1, path=3, off=1, rec=("X", "xo", "yo"))
        seen = set(r["cells"]) - {None}
        report("Wait: the off cells are landed on", seen == set(range(16)), f"cells seen (X and Y) {sorted(seen)}")
        run("Wait, Path 4 (ColSnk), cells off, the gate", on=holes, mode=1, path=3, off=1, rec=("gate", "X"),
            start=r["start"])
        r = run("Wait, XY, cells off, Clk Y", on=off, off=1, y=(10, 0), others=[lfo(10, 100)])
        for c in ("xo", "yo"):
            run("Wait, XY, cells off, Clk Y, again", on=off, off=1, y=(10, 0), others=[lfo(10, 100)],
                rec=("X", "Y", c), start=r["start"])
        r = run("Wait, Path 9 (Back), cells off, Clk Y", on=holes, mode=1, path=8, off=1, y=(10, 0),
                others=[lfo(10, 100)])
        for c in ("xo", "yo"):
            run("Wait, Path 9 (Back), cells off, Clk Y, again", on=holes, mode=1, path=8, off=1, y=(10, 0),
                others=[lfo(10, 100)], rec=("X", "Y", c), start=r["start"])
        # Rst in Wait: the first cell, on or off (here off), and the next clock plays it: a rest
        first_off = [0] + [1] * 15
        r = run("Wait, XY, Rst, the first cell off", on=first_off, off=1, rst=(11, 0), others=[lfo(11, 80)],
                rec=("gate", "X", "R"), seconds=3)
        run("Wait, XY, Rst, the first cell off, again", on=first_off, off=1, rst=(11, 0), others=[lfo(11, 80)],
            rec=("X", "R", "xo"), seconds=3, start=r["start"])
        rs = [k for k, (i, e) in enumerate(r["evs"]) if e == "R"]
        nxt = [r["evs"][k + 2][0] for k in rs if k + 2 < len(r["evs"]) and r["evs"][k + 1][1] == r["evs"][k + 2][1] == "X"]
        cells2 = [cell_of(r["out"][min(i + 200, len(r["out"]) - 1)]) for i in nxt]
        report("Wait: Rst, then a rest on the first cell (off), then cell 2", len(rs) >= 3 and set(cells2) == {1},
               f"{len(rs)} Rst; the cell Out plays after the second Clk X {cells2}")
        # every cell off in Wait: it still walks (X and Y move), silent: no gate, Out held
        r = run("Wait, all off", on=(0,) * 16, mode=1, path=0, off=1, rec=("gate", "xo", "yo"), fits=False)
        moves = sum(1 for i in range(SETTLE, len(r["out"])) if r["out"][i] != r["out"][i - 1])
        seen = {cell_xy(x, y) for x, y in zip(r["xo"][SETTLE:], r["yo"][SETTLE:])} - {None}
        report("Wait, every cell off: it walks, silent", moves == 0 and max(r["gate"][SETTLE:]) <= 0 and seen == set(range(16)),
               f"cells seen (X and Y) {len(seen)}, Out moved {moves} times, the gate's top {max(r['gate'][SETTLE:])}")
        # Off and the switches turned while it plays (the 68k routine): Path 1 (Rows), cells 2 and 7 off
        some = [1, 0, 1, 1, 1, 1, 0, 1] + [1] * 8
        r = play([params(on=some, path=1)], (), [(CART, 0, 1, 0)], [(CART, 0), (CART, 2), (CART, 3), (CART, 1)],
                 seconds=3.0, extra=["--param-at", f"0.9:1:{CART}:34:1", "--param-at", f"1.7:1:{CART}:17:1",
                                     "--param-at", f"2.3:1:{CART}:34:0"])
        def seg(a, b):
            xs = {cell_xy(r[1][i], r[2][i]) for i in range(int(a * FS), int(b * FS))} - {None}
            gate_on = {cell_xy(r[1][i], r[2][i]) for i in range(int(a * FS), int(b * FS)) if r[3][i] > HIGH / 2} - {None}
            return xs, gate_on
        (s1, g1), (s2, g2), (s3, g3), (s4, g4) = seg(0.2, 0.85), seg(1.0, 1.65), seg(1.8, 2.25), seg(2.4, 2.95)
        report("Off and On turned while it plays",
               s1 == set(range(16)) - {1, 6} and s2 == set(range(16)) and g2 == set(range(16)) - {1, 6}
               and g3 == set(range(16)) - {6} and s4 == set(range(16)) - {6},
               f"Skip {len(s1)} cells; Wait {len(s2)} cells, the gate on {sorted(g2)}; On 2 on: the gate on "
               f"{len(g3)} cells; Skip again {sorted(set(range(16)) - s4)} skipped")
        # the demo: it plays (the AD-Env's sound on the output), and the demo is what demo() writes
        r = play_text(demo(), 3)
        peak = max(abs(v) for v in r[0][SETTLE:]) / 2 ** 23
        same = open(os.path.join(HERE, "cartesian.pch")).read() == demo()
        report("cartesian.pch", same and peak > 0.01, f"peak {20 * __import__('math').log10(peak):.1f} dBFS; the file is demo()'s: {same}")
        import g1rom
        report("Cycles", True, f"{g1rom.cycles(os.path.join(HERE, 'cartesian.asm'))} on the costliest way through a tick")
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
