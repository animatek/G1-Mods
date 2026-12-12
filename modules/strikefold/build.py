"""strikefold: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strikefold.asm")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "foldcore.asm")   # shared with Fold


def build(b, new_type):
    """StrikeFold: a wavefolder with a VCA below the folds and a Strike input. CV, In and Strike,
    Out; Fold, Symm, CV amt, Out, Decay, Mode (0 fold, 1 wrap)."""
    frac = "2002 7210 e3a0"       # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    fr = lambda v: round(v * 2 ** 23)
    # Decay: the envelope's gain a sample, 1 less a time knob's loss / 8 (the Osc String's Decay):
    # 0.875 for 0, 1 - 2^-19 for 127
    decay = ("2202 0281 00000007 7013 e1a9 203c 00800000 9081 2202 e689 e2a8 5380"
             " e688 223c 007fffff 9280 2001")
    audio_type(b, new_type, ASM,
               (0, 0, 0, 110 << 16, 0x7FF800, 0x7FFFFF, 0x2AAAAB, 0x00418A, 0, 0, 0, 0,
                fr(5 / 6), fr(0.3), fr(5 / 7), fr(3 / 8), 18, 0),
               [Param("Fold", 127, 0, frac), Param("Symm", 127, 1, frac), Param("CV amt", 127, 2, frac),
                Param("Out", 127, 3, frac), Param("Decay", 127, 4, decay),
                Param("Mode", 1, 17)],              # the value as it is: 0 fold, 1 wrap
               library=LIB, led=11)
