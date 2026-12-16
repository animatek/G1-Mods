#!/usr/bin/env python3
"""The cycles a module's DSP code takes on a DSP56300, its pipeline's stalls counted.

    tools/dspstall.py                              # every module: plain, with stalls, what the OS is told, NME's load
    tools/dspstall.py modules/fold/fold.asm        # its dearest way through, each stall where it falls
    tools/dspstall.py --rules                      # the rules alone

G1-Emu counts an instruction's cycles from the DSP56300 Family Manual's table A-1, whose T is "no
interlocks with previous instructions". The chip adds the cycles of the manual's sections 3.6 and A.2
(DSP56300FM Rev. 2.0), and a module is charged what it costs there. The rules, each as far as the manual
states it and no further:

  arithmetic stall, +1 (3.6.1, A.2.3)   an instruction's move portion reads A or B, or a part of one (A0, A1,
        A2, A10, AB...), and the instruction before it is a Data ALU instruction with that accumulator as
        its destination (`mpy x0,y0,a` then `move a,x0`, or `tfr x0,a a,y0`). The next Data ALU
        instruction taking it as an operand waits for nothing (3.6: "no pipeline dependencies").
        A conditional one (`clr b iflt`, `tgt x0,a`, `max a,b`) is one with a destination. cmp, cmpm, cmpu and
        tst have no destination. A bit instruction on an accumulator reads it (3.6.1's `bset #3,b`).
  transfer stall, +1 (3.6.2.1, A.2.3)   the move portion reads A or B (or a part) and the move portion of
        the instruction before wrote that accumulator or a part of it.
  a 24-bit logic instruction with a write to the same accumulator's A0/A2 in its own move, +1 (3.6.2.1,
        the note: `or x1,a y1,a0`).
  status stall, +2 or +1 (3.6.2, A.2.3)   SR read (a move from SR, a bit instruction on SR) one or two
        cycles after a Data ALU instruction. None in the modules; counted by the distance in cycles.
  address generation interlock, +3, +2 or +1 (A.2.4, figure A-1)   an address formed from Rn (any mode, an
        `lua`'s own included) while an instruction 0, 1 or 2 clock cycles before wrote Rn, Nn or Mn in its move
        portion. The distance is in clock cycles (A.2.4's note): a two-cycle instruction between counts two,
        and cycles a stall put in count as well (example A-2).
  conditional transfer interlock, +1 (A.2.4)   an instruction naming R0-R7 as a source right after a Tcc.

What the manual does not say, and what is taken here (ASSUMED below, each a switch for a measurement):
  - `lua` as the writer of an address register. A.2.4 says "in its move portion"; an lua has none, and is
    three cycles where a move to Rn is one. Taken as a writer at the end of its three cycles (the worse of the
    two): LUA_WRITES.
  - `jsr (Rn)`, `jmp (Rn)`, `bra Rn`: an address formed from Rn, as a move's (A.2.4 names the move
    portion alone): JUMP_USES.
  - Two stalls on one instruction: the larger, not the sum (the idle cycles put in before an instruction
    serve both; distances are in clock cycles).
  - A reader that takes two cycles itself (`move a,x:(r3+$4)`) is stalled as any other: the manual has no
    exception.
  - A.2.6.3 ("a conditional change of flow whose condition is false delays the next instruction's decoding
    by one cycle") is NOT counted: Clavia's own figure for a module with two branches falling through on
    its dearest way (the KeybSplit) is the table's 4 a branch (NOTES.md, "Pipeline stalls"). FALSE_BRANCH
    counts it.

A module's ends (NOTES.md, "Module types in the OS": the nop two words before the end is where the OS puts
the next module's word 0):
  - Word 0 runs in the module before, after that module's last computing instruction. It is taken to find
    no address register written in the three cycles before it and no accumulator of its own: Clavia's
    modules write r3 and r4 three instructions or more before their slot (checked on all of them), and a
    module of ours that does not is charged for it itself, here:
  - The slot: the next module's word 0 may form an address from r3 or r4 at once, so a write to either less
    than three cycles before the slot is charged to the module that makes it (3 less the distance), as if the
    slot's instruction used both. Clavia's modules' own figures are in the ROM and cannot take it.
  - The nop itself is counted (1), as before: Clavia's figures leave it out (a module's cycles less one).
  - Word 1 follows the module before's last word, an output's move, which writes no accumulator and no
    address register: nothing to wait for. Word 0 to word 1 is counted as written (the worst case: a module
    before whose slot is its last word).
"""
import os
import re
import sys

LUA_WRITES = os.environ.get("G1MODS_STALL_LUA", "1") != "0"
JUMP_USES = os.environ.get("G1MODS_STALL_JUMP", "1") != "0"
FALSE_BRANCH = os.environ.get("G1MODS_STALL_FALSE_BRANCH", "0") != "0"

BRANCH = re.compile(r"^(b|j)(cc|cs|ec|eq|es|ge|gt|lc|le|ls|lt|mi|ne|nn|nr|pl|ra|sr|hs|lo)$")
_DISPLACED = re.compile(r"\(r\d[+-]\$[0-9a-f]+\)")
_PART = {"a": "a", "a0": "a", "a1": "a", "a2": "a", "a10": "a", "b": "b", "b0": "b", "b1": "b", "b2": "b",
         "b10": "b", "ab": "ab", "ba": "ab"}
_NO_DEST = {"cmp", "cmpm", "cmpu", "tst"}
_ALU = {"abs", "adc", "add", "addl", "addr", "and", "asl", "asr", "clb", "clr", "dec", "div", "dmacss", "dmacsu",
        "dmacuu", "eor", "extract", "extractu", "inc", "insert", "lsl", "lsr", "mac", "maci", "macr", "macri",
        "macsu", "macuu", "max", "maxm", "merge", "mpy", "mpyi", "mpyr", "mpyri", "mpysu", "mpyuu", "neg", "norm",
        "normf", "not", "or", "rnd", "rol", "ror", "sbc", "sub", "subl", "subr", "tfr"} | _NO_DEST
_LOGIC = {"and", "or", "eor", "not"}
_TCC = re.compile(r"^t(cc|cs|ec|eq|es|ge|gt|lc|le|ls|lt|mi|ne|nn|nr|pl|hs|lo)$")
_BIT = {"bset", "bclr", "bchg", "btst", "jclr", "jset", "jsclr", "jsset", "brclr", "brset", "bsclr", "bsset"}
_MOVES = {"move", "movec", "movem", "movep"}
CLEAN = (frozenset(), frozenset(), False, (3,) * 8, 2)       # nothing before to wait for


def _acc(reg):
    return set(_PART.get(reg, ""))


class Ins:
    """One instruction as dspdis writes it: what its stalls depend on."""

    def __init__(self, text, note=""):
        self.text = re.sub(r"\s+", " ", text.strip())
        f = self.text.split(" ")
        self.op, rest = f[0], [t for t in f[1:] if not t.startswith("if")]
        op = self.op
        self.alu = set()          # the accumulators its Data ALU instruction has as destination
        self.reads = set()        # the accumulators its move portion reads
        self.writes = set()       # ... and writes
        self.agu_w = set()        # the address registers' numbers (Rn, Nn or Mn) its move portion writes
        self.agu_u = set()        # the Rn it forms an address from
        self.r_source = False     # names R0-R7 as a source operand
        self.arith = op in _ALU or bool(_TCC.match(op))
        self.tcc = bool(_TCC.match(op))
        self.sr = False           # reads SR
        self.own = 0              # a stall of its own making (the logic instruction's)
        self.branch = bool(BRANCH.match(op))
        moves = []
        if op in _MOVES:
            moves = rest
        elif op in ("lua", "lea"):
            ea, _, dst = rest[0].rpartition(",")
            self.agu_u |= {int(n) for n in re.findall(r"\(r(\d)", ea)}
            if LUA_WRITES and re.fullmatch(r"[rnm]\d", dst):
                self.agu_w.add(int(dst[1]))
        elif self.arith:
            operands = rest[0].split(",") if rest else []
            if op not in _NO_DEST and operands:
                self.alu = _acc(operands[-1])
            moves = rest[1:]
            if self.tcc and len(moves) == 1 and re.fullmatch(r"r\d,r\d", moves[0]):
                self.agu_w.add(int(moves[0][-1]))           # a Tcc's second transfer, taken as a move's
                moves = []
        elif op in _BIT:
            operands = rest[0].split(",") if rest else []
            reg = operands[1] if len(operands) > 1 else ""
            self.reads = _acc(reg)
            self.sr = reg in ("sr", "ccr", "mr")
            if op in ("bset", "bclr", "bchg"):
                self.writes = _acc(reg)
            self.agu_u |= {int(n) for n in re.findall(r"\(r(\d)", rest[0] if rest else "")}
        elif JUMP_USES and (self.branch or op in ("jmp", "jsr", "bsr")):
            self.agu_u |= {int(n) for n in re.findall(r"^\(?r(\d)\)?$", rest[0] if rest else "")}
        for mv in moves:
            if "," not in mv:                                  # `move (r3)+`: the address register's update alone
                self.agu_u |= {int(n) for n in re.findall(r"\(r(\d)", mv)}
                continue
            src, _, dst = mv.rpartition(",")
            self.reads |= _acc(src)
            self.writes |= _acc(dst)
            self.sr = self.sr or src == "sr"
            self.r_source = self.r_source or bool(re.fullmatch(r"r\d", src))
            if re.fullmatch(r"[rnm]\d", dst):
                self.agu_w.add(int(dst[1]))
            self.agu_u |= {int(n) for n in re.findall(r"\(r(\d)", mv)}
            if op in _LOGIC and dst in [x + part for x in self.alu for part in "02"]:
                self.own = 1
        # the plain count (g1rom.cycles before the stalls): what G1-Emu's profile says of each
        self.cost = (3 if op in ("jsr", "rts") else 4 if self.branch else 3 if op in ("andi", "ori", "lua")
                     else 2 if _DISPLACED.search(self.text) else 1)

    def stall(self, ctx):
        """(the cycles this instruction waits after what came before, why)."""
        alu, wrote, tcc, ages, since_alu = ctx
        why = []
        n = 0
        if self.reads & alu:
            n, why = 1, ["arithmetic"]
        elif self.reads & wrote:
            n, why = 1, ["transfer"]
        if tcc and self.r_source:
            n, why = max(n, 1), why + ["tcc"]
        if self.sr and since_alu < 2:
            n, why = max(n, 2 - since_alu), why + ["status"]
        agu = max((3 - ages[k] for k in self.agu_u), default=0)
        if agu > n:
            n, why = agu, [f"address r{max(self.agu_u, key=lambda k: 3 - ages[k])}"]
        return n + self.own, why + (["logic"] if self.own else [])

    def after(self, ctx, took):
        """The context the next instruction finds, this one having taken `took` cycles, its stall in them."""
        ages = tuple(0 if k in self.agu_w else min(3, a + took) for k, a in enumerate(ctx[3]))
        since = 0 if self.arith else min(2, ctx[4] + took)
        return (frozenset(self.alu), frozenset(self.writes), self.tcc, ages, since)


def source(path):
    """A source's instructions: [(Ins, note)], its labels and its marks (name -> the instruction's index)."""
    ins, labels, entries = [], {}, {}
    for line in open(path):
        c, _, note = line.partition(";")
        c = c.strip()
        if not c:
            continue
        if c.endswith(":"):
            labels[c[:-1]] = len(ins)
            continue
        for name in re.findall(r"@(\w+)", note):
            entries.setdefault(name, len(ins))
        ins.append((Ins(c), note))
    return ins, labels, entries


def count(path, library=None, entry=None, stalls=True, way=None):
    """The cycles of the costliest way through a source (g1rom.cycles, which says what a way is), with the
    pipeline's stalls or (stalls=False) as G1-Emu counts. way: a list that gets the way itself, one
    (index, text, cycles, stall, why) an instruction."""
    code, labels, entries = source(path)
    n = len(code)
    slot = n - 2 if entry is None and library is not False and n >= 2 and code[n - 2][0].op == "nop" else None
    best, on_the_way = {}, set()

    def targets(i):
        ins, note = code[i]
        rest = ins.text.partition(" ")[2].strip()
        if not ins.branch or ins.op in ("jsr", "bsr"):
            return []
        if re.fullmatch(r"r\d", rest):
            to = note.partition("@to")[2].split()
            assert to, f"{path}: '{ins.text}' names no labels (@to)"
            return [labels[t] for t in to]
        return [labels[rest]]

    def one(i, ctx):
        """(cycles, stall, why, the context after) of instruction i alone, a library's routine with its call."""
        ins, note = code[i]
        wait, why = ins.stall(ctx) if stalls else (0, [])
        if stalls and i == slot:                # the next module's word 0, which may use r3 or r4 at once
            late = max(3 - ctx[3][3], 3 - ctx[3][4], 0)
            if late > wait:
                wait, why = late, ["the slot: r3/r4 written late"]
        took = ins.cost + wait
        ctx = ins.after(ctx, took)
        if ins.op in ("jsr", "bsr") and library:
            rest = ins.text.partition(" ")[2].strip()
            names = note.partition("@to")[2].split() if re.fullmatch(r"\(r\d\)", rest) else [rest]
            assert names, f"{path}: '{ins.text}' names no entries (@to)"
            took += max(count(library, entry=name, stalls=stalls) for name in names)     # the routine, its rts with it
            ctx = CLEAN                                                                # (a jsr and an rts: 3 cycles each)
        return took, wait, why, ctx

    def from_here(i, ctx):
        if i >= n:
            return 0, None
        key = (i, ctx)
        if key not in best:
            assert i not in on_the_way, f"{path}: a loop through word {i}"
            on_the_way.add(i)
            ins, note = code[i]
            took, wait, why, after = one(i, ctx)
            nxt = i + 1
            if ins.op == "rep":
                c = re.search(r"#<?\$([0-9a-f]+)", ins.text)
                took = 5 + wait
                after = ins.after(ctx, took)
                for _ in range(int(c[1], 16) if c else 24):                # (by a register: a shift, 24 times)
                    t, _, _, after = one(i + 1, after)
                    took += t
                nxt = i + 2
            ways = [(nxt, 0)] if ins.op not in ("bra", "rts") else []
            if stalls and FALSE_BRANCH and ins.branch and ins.op not in ("bra", "bsr") and ways:
                ways = [(nxt, 1)]
            ways += [(t, 0) for t in targets(i)]
            tail, to = 0, None
            for j, more in ways:
                ctx_j = after if not more else after[:3] + (tuple(min(3, a + more) for a in after[3]), after[4])
                t = from_here(j, ctx_j)[0] + more
                if to is None or t > tail:
                    tail, to = t, (j, ctx_j)
            best[key] = (took + tail, (took, wait, why, to))
            on_the_way.discard(i)
        return best[key]

    sys.setrecursionlimit(max(sys.getrecursionlimit(), 6 * n + 200))
    start = entries[entry] if entry is not None else 0
    total = from_here(start, CLEAN)[0]
    if way is not None:
        at = (start, CLEAN)
        while at is not None and at[0] < n:
            took, wait, why, to = best[at][1]
            way.append((at[0], code[at[0]][0].text, took, wait, ", ".join(why)))
            at = to
    return total


RULES = __doc__.partition("The rules,")[2]


def library_of(path):
    """The DSP library a module's source calls (`jsr name`, or `jsr (r1)` with its entries after "@to"), or None."""
    called = re.search(r"^\s+jsr\s+(?:(\w+)|\(r\d\)\s*;.*?@to\s+(\w+))", open(path).read(), re.M)
    if not called:
        return None
    lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")
    return next((os.path.join(lib, f) for f in sorted(os.listdir(lib))
                 if re.search(rf"@{called[1] or called[2]}\b", open(os.path.join(lib, f)).read())), None)


def table():
    """Every module with DSP code: (folder, kind, plain, with stalls, what the OS is told, NME's load in per cent)."""
    import json
    import g1rom
    mods = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modules")
    rows = []
    for folder in sorted(os.listdir(mods)):
        d = os.path.join(mods, folder)
        asm = [f for f in sorted(os.listdir(d)) if f.endswith(".asm")] if os.path.isdir(d) else []
        if len(asm) != 1:
            continue
        path = os.path.join(d, asm[0])
        kind = json.load(open(os.path.join(d, "module.json"))).get("kind", "control")
        lib = library_of(path)
        told = g1rom.declared(path, lib)
        rows.append((folder, kind, count(path, lib, stalls=False), count(path, lib), told,
                     told / 7.82 / (1 if kind == "audio" else 4)))        # (make_nme_data.py's figure)
    return rows


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--rules" in sys.argv:
        print("The rules," + RULES)
        return
    if not args:
        print(f"{'module':16} {'kind':8} {'plain':>6} {'stalls':>7} {'more':>6} {'told':>6} {'load %':>7}")
        for folder, kind, plain, real, told, load in table():
            print(f"{folder:16} {kind:8} {plain:6} {real:7} {real - plain:+6} {told:6} {load:7.1f}")
        return
    for path in args:
        way = []
        lib = library_of(path)
        real, plain = count(path, lib, way=way), count(path, lib, stalls=False)
        for i, text, took, wait, why in way:
            print(f"{i:4}  {took:3}  {'+' + str(wait) if wait else '  ':3} {text:44} {why}")
        kinds = {}
        for _, _, _, wait, why in way:
            if wait:
                kinds[why.split(" ")[0]] = kinds.get(why.split(" ")[0], 0) + wait
        print(f"{path}: {plain} plain, {real} with stalls ("
              + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + ")"
              + (" and its library's" if lib else ""))


if __name__ == "__main__":
    main()
