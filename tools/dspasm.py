#!/usr/bin/env python3
"""A small DSP56300 assembler for one-word instructions, labels and short branches.

    tools/dspasm.py modules/flipflop/flipflop.asm          # prints the words and the marks

It knows no syntax of its own: each instruction's encoding is looked up by its text in an index
made by disassembling every one-word opcode with G1-Emu's dspdis (built once into out/, a few
minutes). So an instruction is written exactly as dspdis prints it ("move x:(r3)+,x1",
"clr a ifgt"). Short branches ("bgt LABEL") are looked up by their displacement.

The index leaves out the words from $600000 up and $300000-$3FFFFF: a double move ("mac y0,x0,a
x:(r3)+,x0 y:(r4)+,y0") and a memory move to or from an address register ("asl b x:(r3)+,r1"). Such an
instruction is looked up when a source has it, the same way: dspdis over every word of those ranges that
has the instruction's own low byte (its operation, or 0 for a plain move).

A call into a DSP library is `jsr name` (a name that is no label of the file): the one-word jsr
with its address left for the build to put in (g1rom.py, "DSP libraries").

One thing it does write itself: an immediate "#(there-here)" is the number of words from the label `here`
to the label `there` (and "#(there-here)/2" half of it, which must be whole): a module that jumps by a
register (`bra r1`) keeps the distance to its next piece of code in a word, and a distance typed as a number
is wrong as soon as an instruction between the two is added or taken away.

Source format: one instruction per line; "label:" on its own line; ";" starts a comment; a
comment "@name" marks the word for the module's routines (inputs and outputs to patch), e.g.
"move x:$0,y0   ; @in0". A word marked more than once with the same name is listed for each.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DSPDIS = os.path.join(ROOT, "..", "G1-Emu", "build", "tools", "dspdis")
INDEX = os.path.join(ROOT, "out", "dspasm-index.txt")
RANGES = ((0x000000, 0x200000), (0x200000, 0x300000), (0x400000, 0x600000))
BRANCHES = ("bra", "bcc", "bge", "bne", "bpl", "bnn", "bec", "blc", "bgt", "bcs", "blt", "beq",
            "bmi", "bnr", "bes", "bls", "ble", "bhs", "blo")


def norm(text):
    return re.sub(r"\s+", " ", text.strip())


def build_index():
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    with open(INDEX + ".tmp", "w") as out:
        for lo, hi in RANGES:
            # each range from address 0, so a word's address is its offset in the range
            words = "".join(f"{v:06x}\n" for v in range(lo, hi))
            text = subprocess.run([DSPDIS], input=words, capture_output=True, text=True, check=True).stdout
            for line in text.splitlines():
                m = re.match(r"([0-9a-f]{6}): (.*);\s*([0-9a-f]{6})$", line)
                if m:
                    out.write(f"{int(m[1], 16) + lo:06x} {norm(m[2])}\n")
    os.replace(INDEX + ".tmp", INDEX)


_plain, _branch = None, None
OUTSIDE = ((0x300000, 0x400000), (0x600000, 0x1000000))    # what RANGES leave out
_outside = {}                                               # {low byte: {text: word}}


def outside(text):
    """The word of an instruction the index does not cover (the module's docstring), or None. Its low
    byte is the one of its operation alone (the index has it as $2000xx), or 0 for a move; each word tried
    is followed by a nop, which a two-word instruction takes as its second."""
    op, _, rest = text.partition(" ")
    if op == "move":
        low = 0
    else:
        alone = _plain.get(op + " " + rest.split(" ")[0])
        if alone is None or alone >> 8 != 0x2000:
            return None
        low = alone & 0xFF
    if low not in _outside:
        tried = [(h << 8) | low for lo, hi in OUTSIDE for h in range(lo >> 8, hi >> 8)]
        out = subprocess.run([DSPDIS], input="".join(f"{w:06x}\n000000\n" for w in tried),
                             capture_output=True, text=True, check=True).stdout
        found = {}
        for line in out.splitlines():
            m = re.match(r"([0-9a-f]{6}): (.*);\s*([0-9a-f]{6})$", line)     # one word: its own, no second
            if m and int(m[1], 16) % 2 == 0 and int(m[3], 16) == tried[int(m[1], 16) // 2]:
                found.setdefault(norm(m[2]), int(m[3], 16))
        _outside[low] = found
    return _outside[low].get(text)


def load():
    global _plain, _branch
    if _plain is not None:
        return
    if not os.path.exists(INDEX):
        build_index()
    _plain, _branch = {}, {}
    for line in open(INDEX):
        code, text = line.rstrip("\n").split(" ", 1)
        code = int(code, 16)
        m = re.match(r"(\w+) func_([0-9a-f]+)$", text)
        if m and m[1] in BRANCHES:
            # disassembled at address == word value within its range: displacement = target - address
            lo = max(r[0] for r in RANGES if r[0] <= code)
            _branch.setdefault((m[1], int(m[2], 16) - (code - lo)), code)
        else:
            _plain.setdefault(text, code)


_found = {}


def _above(text):
    """An instruction the index does not hold, or None. The index stops at $5FFFFF (and leaves $300000-$3FFFFF
    out); above it are the moves of two words of memory at once ("add x1,a x:(r3)+,x0 y:(r4)+,y0", one in X
    and one in Y, a cycle for both) and the moves to an address register. Such a word's low byte is the
    instruction that computes, the one the text starts with ("add x1,a": the index has it alone, as $2000xx;
    none for a bare move), so the 45,056 words above the index with that byte are disassembled and the text
    looked for among them."""
    parts = text.split(" ")
    if parts[0] == "move":
        low = 0
    else:
        heads = [" ".join(parts[:n]) for n in range(len(parts) - 1, 0, -1)]
        low = next((_plain[h] & 0xFF for h in heads if _plain.get(h, 0) >> 8 == 0x2000), None)
        if low is None:
            return None
    if low not in _found:
        codes = [hi << 8 | low for hi in list(range(0x3000, 0x4000)) + list(range(0x6000, 0x10000))]
        out = subprocess.run([DSPDIS], input="".join(f"{v:06x}\n" for v in codes), capture_output=True, text=True,
                             check=True).stdout
        _found[low] = {}
        for line in out.splitlines():
            m = re.match(r"[0-9a-f]{6}: (.*);\s*([0-9a-f]{6})$", line)
            if m:
                _found[low].setdefault(norm(m[1]), int(m[2], 16))
    return _found[low].get(text)


def assemble(path):
    """Returns (words, marks {name: [word indexes]}, source lines per word). The result is kept
    in out/ next to the index, keyed by the source's text, so a build that changes no code does
    not load the index (which takes half a minute)."""
    import hashlib
    import json
    source = open(path, "rb").read()
    cache = os.path.join(os.path.dirname(INDEX), "dspasm-" + os.path.basename(path) + ".json")
    key = hashlib.sha256(source).hexdigest()
    try:
        c = json.load(open(cache))
        if c["key"] == key:
            return c["words"], c["marks"], c["src"]
    except (OSError, ValueError, KeyError):
        pass
    words, where, src = _assemble(path)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump({"key": key, "words": words, "marks": where, "src": src}, open(cache, "w"))
    return words, where, src


def _assemble(path):
    load()
    lines = []
    labels = {}
    for raw in open(path):
        text, _, comment = raw.partition(";")
        text = text.strip()
        marks = re.findall(r"@(\w+)", comment)
        if not text:
            continue
        if text.endswith(":"):
            labels[text[:-1]] = len(lines)
            continue
        lines.append((norm(text), marks))
    def distance(g):
        d = labels[g[1]] - labels[g[2]]
        if g[3]:
            if d % 2:
                raise SystemExit(f"{path}: {g[1]} is {d} words from {g[2]}, and its half is asked")
            d //= 2
        if not 0 <= d <= 0xFF:
            raise SystemExit(f"{path}: {g[0]} is {d}, no byte")
        return f"#${d:x}"

    # a distance between two labels as an immediate, "#(there-here)" (and "#(there-here)/2"): what a module
    # that jumps by a register keeps for its next turn, written as its labels so the code can change length
    lines = [(re.sub(r"#\((\w+)-(\w+)\)(/2)?", distance, text), marks) for text, marks in lines]
    words, where = [], {}
    for i, (text, marks) in enumerate(lines):
        op, _, arg = text.partition(" ")
        if op in BRANCHES and arg in labels:
            disp = labels[arg] - i
            if (op, disp) not in _branch:
                raise SystemExit(f"{path}: no short {op} of {disp} words (line {i})")
            words.append(_branch[(op, disp)])
        elif op == "jsr" and re.fullmatch(r"[A-Za-z_]\w*", arg) and arg not in labels:
            # a call into a DSP library (g1rom.py, "DSP libraries"): the one-word jsr, its address put in by
            # the build, which finds the word by the mark "jsr:name"
            words.append(0x0D0000)
            where.setdefault("jsr:" + arg, []).append(i)
        elif text in _plain:
            words.append(_plain[text])
        elif _above(text) is not None:
            words.append(_above(text))
        elif outside(text) is not None:
            words.append(outside(text))
        else:
            raise SystemExit(f"{path}: no one-word encoding for '{text}'")
        for m in marks:
            where.setdefault(m, []).append(i)
    return words, where, [t for t, _ in lines]


if __name__ == "__main__":
    words, marks, src = assemble(sys.argv[1])
    for i, (w, t) in enumerate(zip(words, src)):
        print(f"{i:3}  {w:06x}  {t}")
    print("marks:", marks)
