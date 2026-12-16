#!/usr/bin/env python3
"""Do two sources of a module compute the same? For code reordered to cost less, before it goes to the bench.

    tools/dspsame.py old.asm new.asm [--entry name]

Both are run on symbols instead of numbers, every way through: each register and memory word holds the
expression that made it (the instruction, its operands' expressions, the flags it was done under), and the
two sources are the same when on every way through (the same branches taken on the same flags) they leave
the same expression in every memory word they write, in every output, and in r3 and r4, and when each word
they write held the same values one after the other on the way there (a word the 68k reads for a light or a
meter, at a moment of its own, never holds anything the other source does not put there). That is a proof
for what it models and no more: it knows what each instruction reads and writes, not what it computes, so
it passes a reordering and a move carried in another instruction's slot, and fails anything that is another
sum (a + b + c against a + c + b) though the words may be equal. What it does not model it refuses (an L:
move, a loop), and tests/same_words.py in G1-Emu stays the measure.

How it is careful: a move reads its sources before the instruction writes (`tfr y0,a a,x0` takes the old a);
a word read through a pointer the code computed (`move a1,r1`) depends on every write before it; an input
depends on the outputs written before it (a cable may join them); a conditional instruction depends on the
flags and on what it would have replaced; the carry depends on every Data ALU instruction since the last
(more than the chip's, never less); a call is everything at once.
"""
import os
import re
import sys

_ids = {}


_what = {}


def E(*t):
    """An expression's number: the same tuple, the same number. One sum it knows: the middle word of an
    accumulator a move has just loaded is the word that was loaded (`move x:(r3),a` / `move a1,r1` leaves in
    r1 what `move x:(r3),r1` does)."""
    if t[0] == "part" and t[1] == "1" and _what.get(t[2], ("",))[0] == "ext":
        return _what[t[2]][1]
    n = _ids.setdefault(t, len(_ids))
    _what.setdefault(n, t)
    return n


COND = r"(cc|cs|ec|eq|es|ge|gt|lc|le|ls|lt|mi|ne|nn|nr|pl|hs|lo)"
BRANCH = re.compile(rf"^b{COND}$")
TCC = re.compile(rf"^t{COND}$")
NO_WRITE = {"cmp", "cmpm", "cmpu", "tst"}
NO_OLD = {"mpy", "mpyr", "mpyuu", "mpysu", "mpyus", "clr", "tfr", "clb", "extract", "extractu"}
READS_C = {"adc", "sbc", "rol", "ror", "div"}
# the flags E, U, N, Z and V wholly from the instruction's own result (the manual's pages for each)
FULL = {"add", "sub", "addl", "addr", "subl", "subr", "cmp", "cmpm", "tst", "neg", "abs", "asl", "asr", "mpy", "mpyr",
        "mac", "macr", "clr", "rnd"}
ALU = FULL | NO_WRITE | NO_OLD | READS_C | {"and", "or", "eor", "not", "lsl", "lsr", "max", "maxm", "normf", "macsu",
                                              "macuu", "dec", "inc"}
ACC = {"a": ("a", None), "a0": ("a", "0"), "a1": ("a", "1"), "a2": ("a", "2"),
       "b": ("b", None), "b0": ("b", "0"), "b1": ("b", "1"), "b2": ("b", "2")}
DATA = ("x0", "x1", "y0", "y1")


class Unknown(Exception):
    pass


def flags_of(cc, st):
    """The flags a condition is read from: the carry for cc/cs (hs/lo), the carry and the rest for ls, else the rest."""
    r = st.r
    return (cc, r["C"]) if cc in ("cc", "cs", "hs", "lo") else (cc, r["F"], r["C"]) if cc == "ls" else (cc, r["F"])


class State:
    def __init__(self):
        self.r = {n: E("init", n) for n in ("a", "b") + DATA + ("F", "C")}
        self.r.update({f"n{k}": E("init", f"n{k}") for k in range(8)})
        self.p = {k: ("P", f"r{k}", 0) for k in range(8)}     # an address register: its start and an offset, or ("V", id)
        self.mem = {}                 # a word at a known place: (space, base, offset) -> (value, the unknown writes then)
        self.hist = {}                # ... and every value written there, in order
        self.all = {"x": E("none"), "y": E("none")}      # every write to the space so far, in order
        self.unk = {"x": E("none"), "y": E("none")}      # the writes through computed pointers
        self.out = E("none")          # the outputs written so far
        self.world = E("start")
        self.calls = []

    def copy(self):
        s = State.__new__(State)
        s.r, s.p, s.mem = dict(self.r), dict(self.p), dict(self.mem)
        s.hist = {k: list(v) for k, v in self.hist.items()}
        s.all, s.unk, s.out, s.world, s.calls = dict(self.all), dict(self.unk), self.out, self.world, list(self.calls)
        return s

    def pid(self, k):
        p = self.p[k]
        return E("ptr", p[1], p[2]) if p[0] == "P" else p[1]

    # --- memory
    def place(self, ea, mark):
        """(the word's key, the register to update and by how much) of an operand like x:(r3)+ or x:$0."""
        space, _, at = ea.partition(":")
        if space not in ("x", "y"):
            raise Unknown(ea)
        m = re.fullmatch(r"\(r(\d)\)([+-]?)", at)
        if m:
            k = int(m[1])
            return self.key(space, self.p[k]), (k, {"": 0, "+": 1, "-": -1}[m[2]])
        m = re.fullmatch(r"\(r(\d)([+-])\$([0-9a-f]+)\)", at)
        if m:
            k, d = int(m[1]), int(m[3], 16) * (1 if m[2] == "+" else -1)
            p = self.p[k]
            return self.key(space, ("P", p[1], p[2] + d) if p[0] == "P" else ("V", E("add", p[1], d))), None
        m = re.fullmatch(r"<?<?\$([0-9a-f]+)", at)
        if m:
            return ((space, "io", mark) if mark else (space, "abs", int(m[1], 16))), None
        raise Unknown(ea)

    @staticmethod
    def key(space, p):
        return (space, p[1], p[2]) if p[0] == "P" else (space, "?", p[1])

    def load(self, key):
        space = key[0]
        if key[1] == "io":
            return E("in", key[2], self.out, self.world)
        if key[1] == "?":
            return E("load", space, key[2], self.all[space], self.world)
        value, unk = self.mem.get(key, (E("first", key, self.world), E("none")))
        return value if unk == self.unk[space] else E("under", value, key, self.unk[space])

    def store(self, key, value):
        space = key[0]
        if key[1] == "io":
            self.out = E("out", self.out, key[2], value)
            return
        self.all[space] = E("w", self.all[space], key, value)
        if key[1] == "?":
            self.unk[space] = E("uw", self.unk[space], key[2], value)
        else:
            self.mem[key] = (value, self.unk[space])
            self.hist.setdefault(key, []).append(value)

    # --- one instruction
    def step(self, text, mark):
        f = text.split(" ")
        op, rest = f[0], f[1:]
        cond = next((t for t in rest if t.startswith("if")), None)
        rest = [t for t in rest if not t.startswith("if")]
        r, writes, updates, stores = self.r, {}, [], []
        if op == "nop":
            return
        if op in ("andi", "ori"):
            r["F"], r["C"] = E(op, rest[0], r["F"]), E(op + "c", rest[0], r["C"])
            return
        if op in ("lua", "lea"):
            ea, _, dst = rest[0].rpartition(",")
            m = re.fullmatch(r"\(r(\d)([+-])\$([0-9a-f]+)\)", ea)
            if not m or not re.fullmatch(r"r\d", dst):
                raise Unknown(text)
            p, d = self.p[int(m[1])], int(m[3], 16) * (1 if m[2] == "+" else -1)
            self.p[int(dst[1])] = ("P", p[1], p[2] + d) if p[0] == "P" else ("V", E("add", p[1], d))
            return
        moves = rest
        if op in ALU or TCC.match(op):
            operands, moves = rest[0].split(","), rest[1:]
            dst = None if op in NO_WRITE else operands[-1]
            sources = operands if dst is None else operands[:-1]
            if dst is not None and dst not in ("a", "b"):
                raise Unknown(text)
            three = op in ("asl", "asr", "lsl", "lsr") and len(operands) == 3
            if dst is not None and op not in NO_OLD and not three and not TCC.match(op):
                sources = sources + [dst]
            shape, vals = [], []
            for o in sources:
                sign = o[0] if o[0] in "+-" else ""
                o = o.lstrip("+-")
                if o.startswith("#"):
                    shape.append("i" + o)
                elif o in ACC:
                    acc, part = ACC[o]
                    shape.append(sign + "A" + (part or ""))
                    vals.append(r[acc] if part is None else E("part", part, r[acc]))
                elif o in DATA:
                    shape.append(sign + "r")
                    vals.append(r[o])
                else:
                    raise Unknown(text)
            if op in READS_C:
                vals.append(r["C"])
            shape = tuple(shape)
            new = E("alu", op, shape, *vals)
            if TCC.match(op):
                writes[dst] = E("if", flags_of(op[1:], self), new, r[dst])
            elif cond and not cond.endswith(".u"):
                if dst is None:
                    raise Unknown(text)
                writes[dst] = E("if", flags_of(cond[2:], self), new, r[dst])
            else:
                flags = (E("F", op, shape, *vals) if op in FULL else E("F", op, shape, *vals, r["F"]),
                         E("C", op, shape, *vals, r["C"]))
                if cond:                                    # ifcc.u: the flags as well, when it is done
                    c = flags_of(cond[2:4], self)
                    flags = (E("if", c, flags[0], r["F"]), E("if", c, flags[1], r["C"]))
                    new = E("if", c, new, r[dst]) if dst else new
                if op != "tfr":
                    writes["F"], writes["C"] = flags
                if dst is not None:
                    writes[dst] = new
        elif op != "move":
            raise Unknown(text)
        for mv in moves:
            if "," not in mv:
                m = re.fullmatch(r"\(r(\d)\)([+-])", mv)
                if not m:
                    raise Unknown(text)
                updates.append((int(m[1]), 1 if m[2] == "+" else -1))
                continue
            src, _, dst = mv.rpartition(",")
            pointer = None
            if src.startswith("#"):
                v = E("imm", src)
            elif src in ACC:
                acc, part = ACC[src]
                v = E("sat", r[acc]) if part is None else E("part", part, r[acc])
            elif src in DATA or re.fullmatch(r"n\d", src):
                v = r[src]
            elif re.fullmatch(r"r\d", src):
                pointer, v = self.p[int(src[1])], self.pid(int(src[1]))
            elif ":" in src:
                key, up = self.place(src, mark)
                v = self.load(key)
                if up and up[1]:
                    updates.append(up)
            else:
                raise Unknown(text)
            if dst in ACC:
                acc, part = ACC[dst]
                if acc in writes:
                    raise Unknown(text + ": two writes to one accumulator")
                writes[acc] = E("ext", v) if part is None else E("set", part, r[acc], v)
            elif dst in DATA or re.fullmatch(r"n\d", dst):
                writes[dst] = v
            elif re.fullmatch(r"r\d", dst):
                writes[int(dst[1])] = pointer or ("V", v)
            elif ":" in dst:
                key, up = self.place(dst, mark)
                stores.append((key, v))
                if up and up[1]:
                    updates.append(up)
            else:
                raise Unknown(text)
        for k, d in updates:
            p = self.p[k]
            self.p[k] = ("P", p[1], p[2] + d) if p[0] == "P" else ("V", E("add", p[1], d))
        for key, v in stores:
            self.store(key, v)
        for name, v in writes.items():
            if isinstance(name, int):
                self.p[name] = v
            else:
                r[name] = v

    def call(self, target):
        """A library's routine: everything read, everything written."""
        c = E("call", target, tuple(sorted(self.r.items())), tuple(self.pid(k) for k in range(8)),
              tuple(sorted((k, v) for k, v in self.mem.items())), self.all["x"], self.all["y"], self.out, self.world)
        self.calls.append(c)
        self.r = {n: E("ret", c, n) for n in self.r}
        self.p = {k: ("V", E("ret", c, f"r{k}")) for k in range(8)}
        self.mem = {}
        self.hist = {k: v + [E("ret", c, "then")] for k, v in self.hist.items()}
        self.all = {s: E("ret", c, "all" + s) for s in "xy"}
        self.unk = {s: E("ret", c, "unk" + s) for s in "xy"}
        self.world = c

    def left(self):
        """What a way through leaves behind that anything can see."""
        return (tuple(sorted((k, v[0] if v[1] == self.unk[k[0]] else E("under", v[0], k, self.unk[k[0]]))
                             for k, v in self.mem.items())),
                self.unk["x"], self.unk["y"], self.out, self.pid(3), self.pid(4), tuple(self.calls),
                tuple(sorted((k, tuple(v)) for k, v in self.hist.items())))


def source(path):
    code, labels, entries = [], {}, {}
    for line in open(path):
        c, _, note = line.partition(";")
        c = re.sub(r"\s+", " ", c.strip())
        if not c:
            continue
        if c.endswith(":"):
            labels[c[:-1]] = len(code)
            continue
        marks = re.findall(r"@(\w+)", note)
        for name in marks:
            entries.setdefault(name, len(code))
        io = next((m for m in marks if re.fullmatch(r"(in|out)\d+", m)), None)
        code.append((c, io, note.partition("@to")[2].split()))
    return code, labels, entries


def ways(path, entry=None, limit=200000):
    """{(the branches taken, each with the flags it was taken on): what is left} for every way through."""
    code, labels, entries = source(path)
    out, stack = {}, [(entries[entry] if entry else 0, State(), ())]
    while stack:
        pc, st, taken = stack.pop()
        while True:
            if pc >= len(code):
                break
            text, io, to = code[pc]
            op, _, arg = text.partition(" ")
            if op == "rts":
                break
            if op == "bra" and re.fullmatch(r"r\d", arg):
                assert to, f"{path}: '{text}' names no labels (@to)"
                for name in to[1:]:
                    stack.append((labels[name], st.copy(), taken + (("to", st.pid(int(arg[1])), name),)))
                taken += (("to", st.pid(int(arg[1])), to[0]),)
                pc = labels[to[0]]
            elif op == "bra":
                pc = labels[arg]
            elif BRANCH.match(op):
                stack.append((labels[arg], st.copy(), taken + (flags_of(op[1:], st) + (True,),)))
                taken += (flags_of(op[1:], st) + (False,),)
                pc += 1
            elif op in ("jsr", "bsr"):
                m = re.fullmatch(r"\(r(\d)\)", arg)
                st.call(("at", st.pid(int(m[1]))) if m else arg)
                pc += 1
            elif op == "rep":
                c = re.search(r"#<?\$([0-9a-f]+)", text)
                if not c:
                    raise Unknown(f"{path}: {text}")
                for _ in range(int(c[1], 16)):
                    st.step(code[pc + 1][0], code[pc + 1][1])
                pc += 2
            else:
                try:
                    st.step(text, io)
                except Unknown as e:
                    raise Unknown(f"{path}: word {pc}: {e}") from None
                pc += 1
        assert taken not in out, f"{path}: two ways through with the same branches"
        out[taken] = st.left()
        assert len(out) <= limit, f"{path}: more than {limit} ways through"
    return out


def same(old, new, entry=None):
    """(True, how many ways) or (False, what differs on the first way that does)."""
    a, b = ways(old, entry), ways(new, entry)
    if a == b:
        return True, f"the same on {len(a)} way{'s' if len(a) != 1 else ''} through"
    if set(a) != set(b):
        return False, (f"other branches: {len(set(a) - set(b))} of {len(a)} ways are not in the new one, "
                       f"{len(set(b) - set(a))} of {len(b)} not in the old")
    for taken in a:
        if a[taken] != b[taken]:
            la, lb = a[taken], b[taken]
            what = []
            ma, mb = dict(la[0]), dict(lb[0])
            what += [f"{k[0]}:({k[1]}{k[2]:+})" for k in sorted(set(ma) | set(mb), key=str) if ma.get(k) != mb.get(k)]
            what += [n for n, x, y in zip(("words in x by a computed pointer", "words in y by a computed pointer",
                                           "the outputs", "r3", "r4", "the calls",
                                           "the values a word held on the way (the same at the end)"), la[1:], lb[1:]) if x != y]
            return False, f"way {list(a).index(taken) + 1} of {len(a)} ({len(taken)} branches): differs in " + ", ".join(what[:12])
    return False, "?"


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    entry = sys.argv[sys.argv.index("--entry") + 1] if "--entry" in sys.argv else None
    if entry:
        args.remove(entry)
    if len(args) != 2:
        sys.exit(__doc__)
    ok, what = same(args[0], args[1], entry)
    print(f"{os.path.basename(args[1])}: {'SAME: ' if ok else 'DIFFERENT: '}{what}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
