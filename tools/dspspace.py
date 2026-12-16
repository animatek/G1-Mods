#!/usr/bin/env python3
"""Takes pipeline stalls out of a module's source by moving instructions and their moves, and nothing else.

    tools/dspspace.py modules/triple/triple.asm            # rewrites the file; prints what it won
    tools/dspspace.py modules/triple/triple.asm --dry      # only says what it would win

At each instruction that waits (tools/dspstall.py: a move reading an accumulator the instruction before
computed or loaded; an address formed from a register written less than three cycles before) it tries, in
this order of preference:
  - the move that reads rides one or two instructions later (and a line left empty goes: a cycle more won);
  - the move that writes the address register rides one to three instructions earlier;
  - what an instruction computes goes to a neighbouring line of moves alone, or two lines exchange what
    they compute, their moves staying;
  - a whole instruction changes place with a neighbour, or one from up to twelve lines away comes between.
Then, stall or none, each line of moves alone tries to give them to the lines up to three away and go: a
move of its own is a cycle, beside a computation it is none.
A try is kept when (1) every instruction of it has a one-word encoding (tools/dspasm.py), (2) the source
computes the same on every way through (tools/dspsame.py: the same expressions into every memory word,
output, r3 and r4) and (3) it costs less: the dearest way first, then the cycles of all the lines. No
instruction is added, none changes what it computes, no memory word moves. The instructions between a label
or a branch and the next are a stretch; nothing crosses one's end (a comment line of its own stays at its
place, the instructions pass it). Word 0 (it runs in the
module before, and may not touch a or b), the nop and the last word stay where they are.

A module that jumps by a register (`bra r1`) keeps distances to its labels somewhere, and they change when a
line goes: in the source they have to be written as labels, "#(there-here)" (dspasm.py), or the module's
build.py has to work them out; dspsame.py cannot see a distance typed as a number, and this tool stops at
such a source until it is told where they are (--distances-elsewhere). Organ, OP4, Monk and the Reverb had
them as numbers and played wrong after a first run of this tool (the bench said so, the proof could not).

It is a search, not a proof of the best order, and tests/same_words.py in G1-Emu is still the measure of
what it made. A comment's part about a move that left its line goes with it when it names the move's
register ("y0 = ..."); else it stays, a line off.
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dspasm  # noqa: E402
import dspsame  # noqa: E402
import dspstall  # noqa: E402

NO_MOVE = re.compile(r"^(t(cc|cs|ec|eq|es|ge|gt|lc|le|ls|lt|mi|ne|nn|nr|pl|hs|lo)|clb|normf|extractu?|div|andi|ori|"
                     r"lua|rep|nop|jsr|rts|b\w\w)$")


class Line:
    """A source line: an instruction (its computing part, its moves, its comment) or anything else, kept as it is."""

    def __init__(self, raw, head=()):
        self.head = list(head)        # the lines before it that are no instruction: comments, a label
        self.label = any(re.match(r"\s*\w+:", h) for h in self.head)
        self.raw = raw.rstrip("\n")
        code, _, note = self.raw.partition(";")
        c = re.sub(r"\s+", " ", code.strip())
        self.code = bool(c) and not c.endswith(":")
        self.core, self.moves, self.note, self.fixed = "", [], note.strip(), True
        if not self.code:
            return
        f = c.split(" ")
        op = f[0]
        marks = re.findall(r"@\w+(?: [\w ]+)?" if "@to" in note else r"@\w+", note)
        if op == "move":
            parts = f[1:]
        elif op in dspsame.ALU or dspsame.TCC.match(op):
            self.core, parts = " ".join(f[:2]), f[2:]
        else:
            self.core, parts = c, []
        cond = [p for p in parts if p.startswith("if")]
        if cond:
            self.core += " " + cond[0]
        io = [m for m in marks if re.fullmatch(r"@(in|out)\d+", m)]
        self.moves = [[p, io[0] if io and re.search(r"[xy]:<?\$", p) else ""] for p in parts if not p.startswith("if")]
        self.other = [m for m in marks if m not in io]
        # an instruction that can take or give moves, or change place
        self.fixed = bool(re.match(r"^(rep|jsr|bsr|rts|nop|b\w\w|j\w+|do|andi|ori)\b", c))
        self.note = re.sub(r"\s*@\w+(?: [\w ]+)?" if "@to" in note else r"\s*@\w+", "", note).strip()
        self.was = (self.core, [m[0] for m in self.moves], self.note)

    def texts(self):
        """The instruction's possible texts (two moves may be written in either order)."""
        m = [x[0] for x in self.moves]
        head = self.core or "move"
        if not self.core and not m:
            return []
        if self.core and (" if" in self.core or NO_MOVE.match(self.core.split(" ")[0])) and m:
            return []
        if len(m) > 2 or (len(m) == 2 and any(x[1] for x in self.moves)):
            return []        # (an input's or an output's word is the OS's to change: its move stays the only one)
        return [" ".join([head] + order) for order in ([m, m[::-1]] if len(m) == 2 else [m])]

    def text(self):
        for t in self.texts():
            if encodes(t):
                return t
        return None

    def out(self):
        if not self.code or self.was == (self.core, [m[0] for m in self.moves], self.note):
            return self.raw
        marks = " ".join([m[1] for m in self.moves if m[1]] + self.other)
        if not marks and not self.note:
            return f"    {self.text()}"
        return f"    {self.text():<23} ; {marks + '  ' if marks else '      '}{self.note}".rstrip()


_enc = {}


def encodes(text):
    text = re.sub(r"#\(\w+-\w+\)(/2)?", "#$1", text)       # a distance between labels (dspasm.py): a byte as any other
    if text not in _enc:
        dspasm.load()
        op, _, arg = text.partition(" ")
        _enc[text] = (text in dspasm._plain or op in dspasm.BRANCHES or op in ("jsr", "bsr")
                      or dspasm._above(text) is not None or dspasm.outside(text) is not None)
    return _enc[text]


def clone(lines):
    out = []
    for ln in lines:
        c = Line.__new__(Line)
        c.__dict__.update(ln.__dict__)
        c.moves = [list(m) for m in ln.moves]
        c.head = list(ln.head)
        out.append(c)
    return out


def read(path):
    """The source's instructions, each with the lines before it that are none; and the lines after the last."""
    lines, head = [], []
    for raw in open(path):
        code = raw.partition(";")[0].strip()
        if code and not code.endswith(":"):
            lines.append(Line(raw, head))
            head = []
        else:
            head.append(raw.rstrip("\n"))
    return lines, head


def write(lines, path, tail=()):
    with open(path, "w") as f:
        f.write("\n".join([x for ln in lines for x in ln.head + [ln.out()]] + list(tail)) + "\n")


def halves(lines):
    """Every "#(there-here)/2" of the source asks an even distance: are they all?"""
    at = {}
    for k, ln in enumerate(lines):
        for h in ln.head:
            m = re.match(r"\s*(\w+):", h)
            if m:
                at[m[1]] = k
    return all((at[a] - at[b]) % 2 == 0 for ln in lines for mv in ln.moves
               for a, b in re.findall(r"#\((\w+)-(\w+)\)/2", mv[0]))


def drop(lines, k):
    """An instruction goes; the comments and the label before it stay, before the next one."""
    if k + 1 < len(lines):
        lines[k + 1].head = lines[k].head + lines[k + 1].head
        lines[k + 1].label = lines[k + 1].label or lines[k].label
    del lines[k]


def carry_core_note(lines, a, b, both):
    """What a line's comment says of its computation (its first part, unless that is about one of the line's
    own moves) goes with the computation from line a to line b; both: and b's comes back."""
    def first(ln):
        parts = [p.strip() for p in ln.note.split(";")] if ln.note else []
        mine = [m[0].rpartition(",")[2] for m in ln.moves]
        if parts and not any(re.match(rf"{re.escape(r)}\s*=", parts[0]) for r in mine if re.fullmatch(r"\w+", r)):
            return parts[0], parts[1:]
        return "", parts
    fa, ra = first(lines[a])
    fb, rb = first(lines[b]) if both else ("", [p.strip() for p in lines[b].note.split(";")] if lines[b].note else [])
    lines[a].note = "; ".join(x for x in ([fb] + ra) if x)
    lines[b].note = "; ".join(x for x in ([fa] + rb) if x)


def carry_note(src, dst, move):
    """The part of a line's comment about a move's register goes with the move."""
    reg = move[0].rpartition(",")[2]
    parts = [p.strip() for p in src.note.split(";")]
    for p in parts:
        if re.match(rf"{re.escape(reg)}\s*=", p) and len(parts) > 1:
            parts.remove(p)
            src.note = "; ".join(parts)
            dst.note = "; ".join(x for x in (dst.note, p) if x)
            return


def rebase(passed, lua):
    """An `lua (rK+$n),rK` goes up past these lines: their displacements from rK become n less. False when
    one of them walks rK or the lua is another kind."""
    m = re.fullmatch(r"lua \(r(\d)([+-])\$([0-9a-f]+)\),r(\d)", lua)
    if not m or m[1] != m[4]:
        return False
    k, n = m[1], int(m[3], 16) * (1 if m[2] == "+" else -1)

    def moved(text):
        def sub(g):
            d = (int(g[2], 16) * (1 if g[1] == "+" else -1) if g[1] else 0) - n
            return f"(r{k})" if d == 0 else f"(r{k}{'+' if d > 0 else '-'}${abs(d):x})"
        return re.sub(rf"\(r{k}(?:([+-])\$([0-9a-f]+))?\)(?![+-])", sub, text)

    for ln in passed:
        if not ln.code or ln.fixed or any(re.search(rf"\(r{k}\)[+-]|,[rnm]{k}$|^r{k},", m[0]) for m in ln.moves):
            return False
        ln.moves = [[moved(m[0]), m[1]] for m in ln.moves]
        if ln.core.startswith("lua"):
            ln.core = moved(ln.core)
            if re.search(rf",r{k}$", ln.core):
                return False
    return True


def shift(lines, a, b, n=1):
    """n instructions from a go to b (the place counted before they are taken out). The comments before a
    place stay at the place."""
    heads = [ln.head for ln in lines]
    labels = [ln.label for ln in lines]
    block = lines[a:a + n]
    del lines[a:a + n]
    lines[b:b] = block
    for ln, h, lab in zip(lines, heads, labels):
        ln.head, ln.label = h, lab


def bounds(lines, k):
    """The instructions a change at instruction k may reach: from the label before it (or the instruction
    after a branch) to the one before the next label or branch."""
    lo = hi = k
    while lo > 0 and not lines[lo].label and not lines[lo - 1].fixed:
        lo -= 1
    while hi + 1 < len(lines) and not lines[hi + 1].fixed and not lines[hi + 1].label:
        hi += 1
    return lo, hi


def tries(lines, i, why):
    """Other sources, each a small change around the instruction at line i that waits: (what, lines)."""
    def stretch(k):
        return bounds(lines, k)

    if lines[i].fixed and not why.startswith("address") and "slot" not in why:
        return
    lo, hi = stretch(i) if not lines[i].fixed else (i, i)
    if why.startswith("address") or "slot" in why:
        for k in ([3, 4] if "slot" in why else [int(why[-1])]):
            # the write of the register, looked for upwards
            writes = lambda ln: (next((m for m in ln.moves if re.fullmatch(rf".*,[rnm]{k}", m[0])), None)
                                 or (re.fullmatch(rf"lua .*,[rn]{k}", ln.core) and True))
            w = next((j for j in range(i - 1, max(i - 4, -1), -1) if writes(lines[j])), None)
            if w is None or lines[w].fixed:
                continue
            wlo, whi = stretch(w)
            mv = writes(lines[w])
            for j in range(w - 1, max(w - 6, wlo - 1), -1):
                if mv is not True:                                   # the write rides earlier
                    new = clone(lines)
                    new[w].moves = [m for m in new[w].moves if m[0] != mv[0]]
                    new[j].moves.append(list(mv))
                    gone = not new[w].core and not new[w].moves
                    if gone:
                        drop(new, w)
                    yield f"line {w + 1}'s {mv[0]} rides on line {j + 1}" + (", its line gone" if gone else ""), new
                new = clone(lines)                                   # the writing instruction goes up
                if mv is True and not rebase(new[j:w], new[w].core):  # an lua: what it passes counts from the new place
                    continue
                shift(new, w, j)
                yield f"line {w + 1} up to {j + 1}", new
            for j in range(w - 1, max(w - 8, wlo - 1), -1):          # a line from above comes after the write
                new = clone(lines)
                shift(new, j, min(i, whi + 1) - 1)
                yield f"line {j + 1} down to after line {w + 1}", new
        if "slot" in why:
            return
    else:
        acc = "ab"
        reads = [m for m in lines[i].moves if m[0].partition(",")[0].rstrip("012") in tuple(acc)]
        for mv in reads:                                             # the reading move rides later
            for j in range(i + 1, min(i + 4, hi + 1)):
                new = clone(lines)
                new[i].moves = [m for m in new[i].moves if m[0] != mv[0]]
                new[j].moves.append(list(mv))
                carry_note(new[i], new[j], mv)
                gone = not new[i].core and not new[i].moves
                if gone:
                    if new[i].note:
                        new[j].note = "; ".join(x for x in (new[i].note, new[j].note) if x)
                    drop(new, i)
                yield f"line {i + 1}'s {mv[0]} rides on line {j + 1}" + (", its line gone" if gone else ""), new
    if lines[i].fixed:
        return
    for a in range(max(lo, i - 3), min(hi, i + 2) + 1):                          # a computing part changes lines
        for b in range(max(lo, a - 3), min(hi, a + 3) + 1):
            if a == b or not lines[a].core or " if" in lines[a].core:
                continue
            new = clone(lines)
            if lines[b].core and b > a:                                           # two exchange theirs
                new[a].core, new[b].core = new[b].core, new[a].core
                carry_core_note(new, a, b, True)
                yield f"lines {a + 1} and {b + 1} exchange what they compute", new
            elif not lines[b].core:                                               # one goes to a line of moves alone
                new[b].core, new[a].core = new[a].core, ""
                carry_core_note(new, a, b, False)
                gone = not new[a].moves
                if gone:
                    drop(new, a)
                yield f"line {a + 1}'s {lines[a].core} goes to line {b + 1}" + (", its line gone" if gone else ""), new
    for a, b in ((i, i + 1), (i - 1, i - 2), (i, i + 2), (i - 1, i - 3)):       # a neighbour's place
        if lo <= a <= hi and lo <= b <= hi:
            new = clone(lines)
            shift(new, a, b)
            yield f"line {a + 1} to {b + 1}", new
    for j in list(range(i + 1, min(i + 13, hi + 1))) + list(range(max(lo, i - 13), i - 1)):   # another comes between
        new = clone(lines)
        shift(new, j, i if j > i else i - 1)
        yield f"line {j + 1} between {i} and {i + 1}", new
    for n in (2, 3):                                                                # or two or three together
        for j in list(range(i + 1, min(i + 13, hi + 2 - n))) + list(range(max(lo, i - 13), i - n)):
            new = clone(lines)
            shift(new, j, i if j > i else i - n, n)
            yield f"lines {j + 1}-{j + n} between {i} and {i + 1}", new


def lone(lines, i):
    """A line of moves alone gives them to its neighbours and goes: (what, lines)."""
    ln = lines[i]
    if ln.fixed or ln.core or not ln.moves:
        return
    lo, hi = bounds(lines, i)
    near = [j for j in range(max(lo, i - 3), min(hi, i + 3) + 1) if j != i]
    places = [(j,) for j in near] if len(ln.moves) == 1 else [(j, k) for j in near for k in near]
    for to in places:
        new = clone(lines)
        for mv, j in zip(ln.moves, to):
            new[j].moves.append(list(mv))
            carry_note(new[i], new[j], mv)
        if new[i].note:
            new[to[0]].note = "; ".join(x for x in (new[to[0]].note, new[i].note) if x)
        drop(new, i)
        yield f"line {i + 1} ({ln.text()}) rides on line{'s' if len(set(to)) > 1 else ''} {', '.join(str(j + 1) for j in sorted(set(to)))}", new


def cost(path, library):
    """(the dearest way with stalls, the cycles of every line taken one after the other, stalls and all)."""
    code, _, _ = dspstall.source(path)
    ctx, total = dspstall.CLEAN, 0
    for ins, _ in code:
        wait, _ = ins.stall(ctx)
        total += ins.cost + wait
        ctx = dspstall.CLEAN if ins.branch or ins.op in ("jsr", "rts") else ins.after(ctx, ins.cost + wait)
    return dspstall.count(path, library), total


def waiting(path, library):
    """The lines that wait, on any way: [(instruction index, why)], the dearest way's first."""
    code, _, _ = dspstall.source(path)
    way = []
    dspstall.count(path, library, way=way)
    first = [(i, why) for i, _, _, wait, why in way if wait]
    ctx, rest = dspstall.CLEAN, []
    for k, (ins, _) in enumerate(code):
        wait, why = ins.stall(ctx)
        if wait and all(k != i for i, _ in first):
            rest.append((k, ", ".join(why)))
        ctx = dspstall.CLEAN if ins.branch or ins.op in ("jsr", "rts") else ins.after(ctx, ins.cost + wait)
    return first + rest


def space(path, dry=False, say=print, elsewhere=False):
    library = dspstall.library_of(path)
    lines, tail = read(path)
    text = open(path).read()
    if re.search(r"^\s+(bra|jmp|jsr) \(?r\d", text, re.M) and "#(" not in text and not elsewhere:
        raise SystemExit(f"{path}: it jumps by a register. Where are the distances to its labels? As numbers in the "
                         "source they would be wrong after this: write them #(there-here) (dspasm.py). When the "
                         "module's build.py works them out from the labels, or the register holds an address "
                         "that is not this code's, say --distances-elsewhere")
    lines[0].fixed = True                                # word 0 runs in the module before: it stays what it is
    for k, ln in enumerate(lines):
        if ln.core.startswith("rep "):                   # ... and what a rep repeats stays under it
            lines[k + 1].fixed = True
    tmp = tempfile.mkdtemp()
    work = os.path.join(tmp, os.path.basename(path))
    write(lines, work, tail)
    ok, what = dspsame.same(path, work)
    assert ok, f"{path}: written again it is not the same ({what})"
    old = dspsame.ways(path)
    start = best = cost(work, library)
    done, dead = [], set()
    while True:
        progress = False
        for i, why in waiting(work, library):
            key = (lines[i].text(), lines[i - 1].text() if i else "", why)
            if key in dead:
                continue
            found = None
            for what, new in tries(lines, i, why):
                if any(ln.text() is None for ln in new) or not halves(new):
                    continue
                trial = os.path.join(tmp, "try.asm")
                write(new, trial, tail)
                try:
                    c = cost(trial, library)
                    if c >= best or (found and c >= found[0]):
                        continue
                    if dspsame.ways(trial) != old:
                        continue
                except (dspsame.Unknown, AssertionError, KeyError):
                    continue
                found = (c, what, new)
            if found:
                best, what, lines = found
                write(lines, work, tail)
                done.append(what)
                say(f"  {what}: {best[0]} on the dearest way, {best[1]} cycles on all its lines")
                progress = True
                break
            dead.add(key)
        if not progress:
            i = 0
            while i < len(lines):                                   # a move of its own is a cycle: beside a computation none
                found = None
                for what, new in lone(lines, i):
                    if any(ln.text() is None for ln in new) or not halves(new):
                        continue
                    trial = os.path.join(tmp, "try.asm")
                    write(new, trial, tail)
                    try:
                        c = cost(trial, library)
                        if c[0] > best[0] or c >= best or (found and c >= found[0]) or dspsame.ways(trial) != old:
                            continue
                    except (dspsame.Unknown, AssertionError, KeyError):
                        continue
                    found = (c, what, new)
                if found:
                    best, what, lines = found
                    write(lines, work, tail)
                    done.append(what)
                    say(f"  {what}: {best[0]} on the dearest way, {best[1]} cycles on all its lines")
                    progress = True
                else:
                    i += 1
        if not progress:
            break
    ends = lambda ls: [ls[k].text() for k in (0, -2, -1)]
    assert ends(lines) == ends(read(path)[0]), f"{path}: word 0, the slot or the last word moved"
    if not dry and done:
        write(lines, path, tail)
    return start, best, done


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    for path in args:
        start, best, done = space(path, "--dry" in sys.argv, print if "--quiet" not in sys.argv else lambda s: None,
                                  "--distances-elsewhere" in sys.argv)
        print(f"{path}: {start[0]} -> {best[0]} on the dearest way, {start[1]} -> {best[1]} cycles on all its lines "
              f"taken once, {len(done)} changes")


if __name__ == "__main__":
    main()
