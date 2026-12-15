"""cartesian: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, control_type, m68k

HERE = os.path.dirname(os.path.abspath(__file__))
ASM = os.path.join(HERE, "cartesian.asm")
ACCESS = os.path.join(HERE, "cartesian_access.m68k")     # cartesian_access.s, by tools/m68kasm.sh

# The sixteen paths through the grid, each the cells in the order it visits them (a cell is 4 * row + column,
# row 0 at the top, column 0 at the left). XY (Path 0) walks the first (Rows) for Clk X and the third
# (Columns) for Clk Y, restricted to the row or column the cell is in: those two must stay where they are.
PATHS = [
    ("Rows",    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]),
    ("Snake",   [0, 1, 2, 3, 7, 6, 5, 4, 8, 9, 10, 11, 15, 14, 13, 12]),
    ("Cols",    [0, 4, 8, 12, 1, 5, 9, 13, 2, 6, 10, 14, 3, 7, 11, 15]),
    ("ColSnk",  [0, 4, 8, 12, 13, 9, 5, 1, 2, 6, 10, 14, 15, 11, 7, 3]),
    ("SpirIn",  [0, 1, 2, 3, 7, 11, 15, 14, 13, 12, 8, 4, 5, 6, 10, 9]),
    ("SpirOut", [9, 10, 6, 5, 4, 8, 12, 13, 14, 15, 11, 7, 3, 2, 1, 0]),
    ("Zigzag",  [0, 1, 4, 8, 5, 2, 3, 6, 9, 12, 13, 10, 7, 11, 14, 15]),
    ("Diag",    [0, 1, 4, 2, 5, 8, 3, 6, 9, 12, 7, 10, 13, 11, 14, 15]),
    ("Back",    [15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0]),
    ("SpirCCW", [0, 4, 8, 12, 13, 14, 15, 11, 7, 3, 2, 1, 5, 9, 10, 6]),
    ("Pairs",   [0, 4, 1, 5, 2, 6, 3, 7, 8, 12, 9, 13, 10, 14, 11, 15]),
    ("Corner",  [0, 3, 15, 12, 1, 7, 14, 8, 2, 11, 13, 4, 5, 6, 10, 9]),
    ("Torus",   [5 * s % 16 for s in range(16)]),
    ("Leap3",   [3 * s % 16 for s in range(16)]),
    ("Rnd A",   [0, 6, 11, 13, 4, 15, 9, 2, 12, 7, 1, 14, 5, 10, 3, 8]),
    ("Rnd B",   [5, 10, 0, 15, 3, 12, 6, 9, 1, 14, 11, 4, 8, 2, 13, 7]),
]
assert all(sorted(p) == list(range(16)) for _, p in PATHS) and len(PATHS) == 16
assert PATHS[0][1] == list(range(16)) and PATHS[2][1] == [4 * (s % 4) + s // 4 for s in range(16)]

# The X words (cartesian.asm's list)
NAMES = ("CX PX CY PY CR PR GA CELL S YOFF PATHK MODE RANGE HIGH KFFFF KF000 K15 K2 ON VCELL").split()
KB = len(NAMES)          # the sixteen values, v << 14 (a unipolar control value: 127 is 0.248)
WB = KB + 16             # the sixteen paths' windows: path p's bit 15 - t set when its step t's cell is on
PB = WB + 16             # the paths, four cells a word (step 4w + j of path p in bits 4j..4j+3 of word 16w + p)
X_WORDS = PB + 64
VALUE = 0x27             # a parameter's value in use in the module's record: +$24 + 8 a parameter, + 3 (+5 is the knob's own; a morph writes +3)
SWITCH0 = 16             # the first switch's parameter
OFF = 34                 # Off's parameter (Skip, Wait)
DEFAULT_VALUE = 0        # the cells' knobs
RANGE = lambda v: (v << 16) + v * 516                     # v / 127 as a fraction ($7FFFFC at 127)


def window(cells, on):
    """A path's window: bit 15 - t when the cell of its step t is on."""
    return sum(1 << (15 - t) for t, c in enumerate(cells) if on[c])


def path_words(v):
    """Path, 0 to 16, as the two words the code reads: the path (0-15) and the mode (0 XY, 1 a path). 0 is XY;
    1 to 16 are the sixteen paths, which Clk Y goes round without coming to XY."""
    return (v - 1, 1) if v else (0, 0)


def x_init(on=(1,) * 16, values=(DEFAULT_VALUE,) * 16, path=0, rng=127, off=0):
    # GA 3: armed, so that the first clock plays the first cell that is on
    pathk, mode = path_words(path)
    v = dict(CX=0, PX=0, CY=0, PY=0, CR=0, PR=0, GA=3, CELL=0, S=0, YOFF=0, PATHK=pathk, MODE=mode,
             RANGE=RANGE(rng), HIGH=0x200000, KFFFF=0xFFFF, KF000=0xF000, K15=15, K2=2,
             ON=sum(1 << c for c in range(16) if on[c]), VCELL=0)
    words = [v[n] for n in NAMES] + [x << 14 for x in values] + [0xFFFF if off else window(c, on) for _, c in PATHS]
    for w in range(4):       # path p's steps 4w..4w+3 in word 16 w + p
        words += [sum(cells[4 * w + j] << 4 * j for j in range(4)) for _, cells in PATHS]
    assert len(words) == X_WORDS
    return words


def build(b, new_type):
    """Cartesian: Clk X, Clk Y and Rst in; Out, Gate, X and Y out; sixteen values, sixteen switches, Path
    (0 XY, 1-16 a path), Range and Off (Skip, Wait); sixteen step LEDs (the cell). A switch's routine works out all sixteen windows on the 68k
    (cartesian_access.s), from every switch's value in the module's record."""
    # The routine calls the OS's X writer by its rack-ROM address ($10D142); m68k() moves a jsr's operand to where
    # the target's OS has it ($10D162 in the 3.03b, which a real G1 runs: there $10D142 is inside another routine,
    # and the switches' first call wrote to $000004). The bytes are words of code only, so every 4eb9 is a jsr.
    code = open(ACCESS, "rb").read()
    assert code.hex().count("4eb9") == code.hex().count("4eb90010d142") == 2, "cartesian_access.m68k: two jsr's, to $10D142"
    access = b.put(m68k(code.hex()))
    table = b.put_once(bytes(c for _, cells in PATHS for c in cells))
    at = {n: i for i, n in enumerate(NAMES)}
    assert at["ON"] == WB - 18 and OFF == 34, "cartesian_access.s: ON_BELOW, OFFV"

    def switch(k):
        # move.l #(WB << 16) + k,d1 / lea table,a0 / jmp access
        return lambda bd: bd.put(m68k(f"223c {WB:04x}{k:04x}", f"41f9 {table:08x}", f"4ef9 {access:08x}"))

    control_type(b, new_type, ASM, x_init(),
                 # a value v: v << 14     move.l d2,d0 / moveq #14,d1 / asl.l d1,d0
                 [Param(f"Val {k + 1}", 127, KB + k, "2002 720e e3a0") for k in range(16)]
                 + [Param(f"On {k + 1}", 1, WB, routine=switch(k)) for k in range(16)]
                 # Path: 0 XY, 1-16 a path, as two words (path_words)
                 + [Param("Path", 16, at["PATHK"], table=[path_words(v) for v in range(17)]),
                    # Range: v / 127     move.l d2,d0 / swap d0 / clr.w d0 / move.l d2,d1 / mulu.w #516,d1 / add.l d1,d0
                    Param("Range", 127, at["RANGE"], "2002 4840 4240 2202 c2fc 0204 d081"),
                    # Off: Skip 0, Wait 1, the switches' routine (number 16), as it changes every window
                    Param("Off", 1, WB, routine=switch(16))],
                 steps=(at["CELL"], 15))
