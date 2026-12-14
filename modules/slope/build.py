"""slope: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, control_type, m68k, write_x_routine

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slope.asm")
TICKS = 24000           # control rate: the code runs every fourth sample of 96 kHz
SHORTEST, LONGEST = 0.001, 20.0    # Rise and Fall at 0 and 127, in seconds
H = 0x200000            # the top, the logic high


def seconds(v):
    """Rise's and Fall's law: 1 ms at 0 to 20 s at 127, the same ratio each step (about 9 steps an octave)."""
    return SHORTEST * (LONGEST / SHORTEST) ** (v / 127)


def time_word(v):
    """L = s << 18 | F (18 bits): the DSP's dv = G (2 - F) 2^-s, with (2 - F) 2^-s = 8 k and k = 1 / (T TICKS).
    2 - F runs from 2 down to 1 as F goes up, so L grows with the time without a step between octaves, and
    Both can be taken off it as off a log (an octave 1 << 18, a unit $8000 an eighth)."""
    k8 = 8 / (seconds(v) * TICKS)
    s = math.ceil(-math.log2(k8) - 1e-12)
    f = min(2 ** 18 - 1, max(0, round((2 - k8 * 2 ** s) * 2 ** 18)))
    return s << 18 | f


def shape_words(v):
    """Shape's A and B: g(v) = alpha + beta v, g(1) / g(0) = r = 2^e, e from -6 (log) at 0 through 0 at 64 to
    +6 (exp) at 127; beta = ln r, alpha = beta / (r - 1), so that 1 / g integrates to 1 over 0..1. The DSP's
    G = g / 32 with v from 0 to 1/4, kept halved: G / 2 = A + B v, A = alpha / 64, B = beta / 16."""
    e = 6 * (v - 64) / (63 if v > 64 else 64)
    beta = e * math.log(2)
    alpha = 1.0 if e == 0 else beta / (2 ** e - 1)
    return [round(alpha / 64 * 2 ** 23) & 0xFFFFFF, round(beta / 16 * 2 ** 23) & 0xFFFFFF]


# Level: (v << 14 + v << 7) << 2, 127 nearly 1
#   move.l d2,d0 / moveq #14,d1 / asl.l d1,d0 / move.l d2,d1 / asl.l #7,d1 / add.l d1,d0 / lsl.l #2,d0
LEVEL = "2002 720e e3a0 2202 ef81 d081 e588"
# Mode's masks, all ones or 0: CYC (X word 3) in Cycle, HOLD (4) in Hold, NHOLD (6) but in Hold
#   moveq #0,d0 / cmpi.l #n,d2 / bne.s +2 / moveq #-1,d0       (-1 when the value is n)
IS = "7000 0c82 {:08x} 6602 70ff"
#   moveq #-1,d0 / cmpi.l #n,d2 / bne.s +2 / moveq #0,d0       (0 when the value is n)
IS_NOT = "70ff 0c82 {:08x} 6602 7000"
RISE, FALL, SHAPE, MODE, LVL = 32, 72, 64, 0, 127


def table_law(table_at):
    """d0 = the table's long for the value:  lea table,a0 / move.l (a0,d2.w*4),d0"""
    return f"41f9 {table_at:08x} 2030 2400"


def time_param(name, x_word):
    def place(b):
        if not hasattr(b, "slope_times"):
            b.slope_times = b.put_flash(b"".join(time_word(v).to_bytes(4, "big") for v in range(128)))
        return b.put(write_x_routine(x_word, table_law(b.slope_times)))
    return Param(name, 127, x_word, routine=place)


def chain(b, routines):
    """One parameter's routine that runs several value routines (each placed with b.put), the last by a jump."""
    code = ""
    for r in routines[:-1]:
        code += f"2f2f 0008 2f2f 0008 4eb9 {r:08x} 508f"   # move.l (8,sp),-(sp) twice / jsr r / addq.l #8,sp
    return b.put(m68k(code, f"4ef9 {routines[-1]:08x}"))  # jmp the last


def shape_routine(b):
    """Shape's routine: B to X word 7 and A to X word 8, each from its table."""
    rows = [shape_words(v) for v in range(128)]
    return chain(b, [b.put(write_x_routine(w, table_law(b.put_flash(b"".join(r[k].to_bytes(4, "big") for r in rows)))))
                     for w, k in ((7, 1), (8, 0))])


def mode_routine(b):
    """Mode's routine: its three masks."""
    return chain(b, [b.put(write_x_routine(3, IS.format(2))), b.put(write_x_routine(4, IS.format(1))),
                     b.put(write_x_routine(6, IS_NOT.format(1)))])


def x_init():
    """slope.asm's X words, with the parameters' defaults."""
    a, bw = shape_words(SHAPE)
    lv = ((LVL << 14) + (LVL << 7)) << 2
    cyc, hold = (-1 if MODE == 2 else 0), (-1 if MODE == 1 else 0)
    return (H, 0, 0, cyc & 0xFFFFFF, hold & 0xFFFFFF, 0, ~hold & 0xFFFFFF, bw, a, 0, 0,
            time_word(RISE), time_word(FALL), lv)


def build(b, new_type):
    """Slope: In, Trig and Both in; Out, EOR and EOC out; Rise, Fall, Shape, Mode and Level; an LED lit while
    Out is above half its height (X word 9, v, above H / 2)."""
    control_type(b, new_type, ASM, x_init(),
                 [time_param("Rise", 11), time_param("Fall", 12),
                  Param("Shape", 127, 7, routine=shape_routine),
                  Param("Mode", 2, 3, routine=mode_routine),
                  Param("Level", 127, 13, LEVEL)],
                 led={"x_word": 9, "above": H // 2})
