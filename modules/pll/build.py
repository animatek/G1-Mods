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
    # X: the second low-pass, the band's last value, Rate, P, the LED (lit at 0: dark until an edge has come after
    # one wrap), H's most, H. Y: the first low-pass, the third, the wraps, H's least (pll.asm)
    audio_type(b, new_type, ASM,
               (0, 0, RATE << 16, 0, 1, H(8000), H(329.63)),
               [Param("Rate", 127, 2, frac)], led=dict(x_word=4, zero=True),
               y_init=(0, 0, 0, H(10)))
