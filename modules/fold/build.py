"""fold: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fold.asm")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "foldcore.asm")   # shared with StrikeFold


def build(b, new_type):
    """Fold: a wavefolder, or a wrapper by Mode. CV and In, Out; Fold, Symm, CV amt, Out, Mode. Its first
    four parameters are fractions, value / 128, Mode is 0 or 1; the rest of its X words are its constants
    and its state."""
    frac = "2002 7210 e3a0"       # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    third, k_dc = 0x2AAAAB, 0x00418A      # 1/3; 0.002: the DC blocker, about 30 Hz at 96 kHz
    audio_type(b, new_type, ASM,
               (40 << 16, 0, 0, 110 << 16, 0x7FFFFF, third, k_dc, 0, 0, 11, 0),
               [Param("Fold", 127, 0, frac), Param("Symm", 127, 1, frac),
                Param("CV amt", 127, 2, frac), Param("Out", 127, 3, frac),
                Param("Mode", 1, 10)],              # the value as it is: 0 fold, 1 wrap
               library=LIB)
