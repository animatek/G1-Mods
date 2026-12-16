"""tzfm: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tzfm.asm")


def build(b, new_type):
    """TZFM: a through-zero FM sine, a slave oscillator. Master, CV, FM and Sync (hard) in, Out;
    Pitch, Fine, Index, CV amt, Feedback. The knob laws are worked out here, on the 68k, when a knob moves,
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
    # Index, CV amt and Feedback: the value as a fraction, value << 16, halved or quartered here where the
    # code had a shift (tzfm.asm): no bit is lost, the value has sixteen zeros under it
    half = "2002 720f e3a0"                   # move.l d2,d0 / moveq #15,d1 / asl.l d1,d0: value << 15
    quarter = "2002 720e e3a0"                # move.l d2,d0 / moveq #14,d1 / asl.l d1,d0: value << 14
    audio_type(b, new_type, ASM,
               (0x010000, 0x400000, 0, 24 << 15, 0, 0, 0),
               [Param("Pitch", 127, 0, ratio), Param("Fine", 127, 1, cents), Param("Index", 127, 3, half),
                Param("CV amt", 127, 2, half), Param("Feedback", 127, 5, quarter)],
               masters=(0,), y_init=(0, 0x7FFFFF, 0x1CCCCD))
