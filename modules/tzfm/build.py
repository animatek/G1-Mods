"""tzfm: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from fractions import Fraction

from g1rom import Param, audio_type, bank_param

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tzfm.asm")


def build(b, new_type):
    """TZFM: a through-zero FM sine, a slave oscillator. Master, CV, FM and Sync in, Out; Pitch, Fine,
    Index, CV amt, Feedback, Lag, Sync. The knob laws are worked out here, on the 68k, when a knob moves,
    as Clavia's slave oscillators have theirs: the DSP code only multiplies."""
    # Pitch: the ratio 2^((v - 64) / 12) as 8.16. The semitones split into octaves and a rest
    # 0..11 (a division rounded down), the rest looked up, the octaves a shift.
    table = b.put(b"".join(round(2 ** (k / 12) * 65536).to_bytes(4, "big") for k in range(12)))
    ratio = ("2002 4880 48c0 7240 9081"       # move.l d2,d0 / ext.w d0 / ext.l d0 / moveq #64,d1 / sub.l d1,d0
             " 81fc 000c"                     # divs.w #12,d0        the octaves; the rest in the high word
             " 2200 4841 4a41 6c06"           # move.l d0,d1 / swap d1 / tst.w d1 / bge.s
             " 5340 0641 000c"                # subq.w #1,d0 / addi.w #12,d1       rounded down
             " 0281 0000 000f"                # andi.l #$F,d1
             f" 41f9 {table:08x} 2230 1400"   # lea table,a0 / move.l (a0,d1.w*4),d1
             " 4a40 6c06 4440 e0a9 6002"      # tst.w d0 / bge.s / neg.w d0 / lsr.l d0,d1 / bra.s
             " e1a9 2001")                    # lsl.l d0,d1 / move.l d1,d0
    # Fine: 2^((v - 64) / 1200) / 2 as a fraction, by its quadratic (within 0.2 cent)
    cents = ("2002 4880 48c0 7240 9081"       # d0 = v - 64
             " 2200 c3c0 c3fc 00b3 e089"      # move.l d0,d1 / muls.w d0,d1 / muls.w #179,d1 / lsr.l #8,d1
             " c1fc 0977"                     # muls.w #2423,d0
             " d081 0680 0040 0000")          # add.l d1,d0 / addi.l #$400000,d0
    frac = "2002 7210 e3a0"                   # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    # Lag: the share g of the way to the master's pitch a sample covers, 2^((6 - v) / 12) / 2^7 (v 1: a
    # time constant of 1 ms, 12 steps an octave longer, 127: 1.45 s); at Lag 0 all of it ($7FFFFF), so the
    # pitch follows the master at once. The ratio's routine on 6 - v.
    lag = ("2002 4480 5c80"                   # move.l d2,d0 / neg.l d0 / addq.l #6,d0
           " 81fc 000c"                       # divs.w #12,d0
           " 2200 4841 4a41 6c06"             # move.l d0,d1 / swap d1 / tst.w d1 / bge.s
           " 5340 0641 000c"                  # subq.w #1,d0 / addi.w #12,d1       rounded down
           " 0281 0000 000f"                  # andi.l #$F,d1
           f" 41f9 {table:08x} 2230 1400"     # lea table,a0 / move.l (a0,d1.w*4),d1
           " 4a40 6c06 4440 e0a9 6002"        # tst.w d0 / bge.s / neg.w d0 / lsr.l d0,d1 / bra.s
           " e1a9 2001"                       # lsl.l d0,d1 / move.l d1,d0: g as a fraction
           " 4a02 6606 203c 007fffff")        # tst.b d2 / bne.s +6 / move.l #$7FFFFF,d0: Lag 0
    # Sync: its mask (an edge counts) and alpha (what an edge multiplies the phase by)
    sync = bank_param("Sync", 8, [[0, 0], [0xFFFFFF, 0], [0xFFFFFF, 0x400000]])
    s1, s0 = lagged(4 * 329.63 / 96000)
    audio_type(b, new_type, ASM,
               (0x7FFFFF, s1, s0, 0x010000, 0x400000, 0, 24 << 16, 0, 0, 0, 0, 0, 0, 0x7FFFFF, 0x1CCCCD),
               [Param("Pitch", 127, 3, ratio), Param("Fine", 127, 4, cents), Param("Index", 127, 6, frac),
                Param("CV amt", 127, 5, frac), Param("Feedback", 127, 11, frac), Param("Lag", 127, 0, lag), sync],
               masters=(0,))


def lagged(t):
    """The lag's state for an increment t (a fraction), as the code makes it: V = (e + 2m) / 64 for
    t = m 2^e, in two words. The start is E4's, the master input's when nothing is plugged in, so a
    patch with Lag up does not glide in from elsewhere."""
    t = Fraction(round(t * 2 ** 23), 2 ** 23)
    e = 0
    while t * Fraction(2) ** -e < Fraction(1, 2):
        e -= 1
    v = (Fraction(e) + 2 * t * Fraction(2) ** -e) / 64
    n = int(v * 2 ** 47) & (1 << 48) - 1
    return n >> 24, n & 0xFFFFFF
