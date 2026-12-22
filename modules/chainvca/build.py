"""chainvca: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chainvca.asm")
FRAC = "2002 7210 e3a0"         # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16, a fraction
# Slew: k = 2^-(value / 8), 1 at 0 (none) to 2^-15.9 at 127 (a time constant of about 0.6 s at 96 kHz): a mantissa
# from a table of eight by the value's low three bits, shifted right by its high four
MANTISSA = [min(round(2 ** 23 * 2 ** (-r / 8)), 0x7FFFFF) for r in range(8)]
SLEW_DEFAULT = 40               # k = 2^-5: a gate opens in about a third of a millisecond, without a click


def slew_word(v):
    """Slew's k in Python, as the 68k works it out."""
    return MANTISSA[v & 7] >> (v >> 3)


def build(b, new_type):
    """ChainVCA: Out = Chain + In g, g gliding to Offset + 4 CV amt CV, held to 0..1. In, CV and Chain; Out;
    Offset, CV amt, Slew."""
    table = b.put(b"".join(m.to_bytes(4, "big") for m in MANTISSA))
    slew = (f"2202 0281 00000007"           # move.l d2,d1 / andi.l #7,d1
            f" 41f9 {table:08x} 2030 1400"  # lea table,a0 / move.l (a0,d1.w*4),d0
            f" 2202 e689 e2a8")             # move.l d2,d1 / lsr.l #3,d1 / lsr.l d1,d0
    # chainvca.asm's X words: Offset, CV amt, k; its Y word: g
    audio_type(b, new_type, ASM, (0, 127 << 16, slew_word(SLEW_DEFAULT)),
               [Param("Offset", 127, 0, FRAC), Param("CV amt", 127, 1, FRAC), Param("Slew", 127, 2, slew)],
               y_init=(0,))
