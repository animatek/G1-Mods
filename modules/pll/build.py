"""pll: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pll.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
H = lambda hz: W(2 * hz / 96000)                   # the NCO's increment for a frequency
RATE = 64


def build(b, new_type):
    """PLL: a phase-locked loop with a master output. In and a CV for Rate in, Mst out; Rate. The NCO
    starts at E4, where a slave with nothing in its master input plays, so a PLL with nothing in it is
    such a master; the LED says it is locked."""
    frac = "2002 7210 e3a0"                   # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    audio_type(b, new_type, ASM,
               (0, H(329.63), W(1 / 8), 0, 0, 0, 0, 0, RATE << 16, 0, H(10), H(8000)),
               [Param("Rate", 127, 8, frac)], led=9)
