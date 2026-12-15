"""strikefold: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strikefold.asm")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "foldcore.asm")   # shared with Fold
OUT_SCALE = round(2 ** 21 / 110)    # Out's scale: 110 -> 1/4 (build())
# Symm: the offset o / 16 = value / 512 (value << 14), so 0 to 127 is o 0 to 4, a whole period of the fold
SYMM = "2002 720e e3a0"             # move.l d2,d0 / moveq #14,d1 / asl.l d1,d0


def build(b, new_type):
    """StrikeFold: a wavefolder with a VCA below the folds and a Strike input. CV, In, Strike and Symm CV,
    Out; Fold, Symm, CV amt, Out, Decay, Mode (0 fold, 1 wrap), Symm amt."""
    frac = "2002 7210 e3a0"       # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    fr = lambda v: round(v * 2 ** 23)
    # Decay: the envelope's gain a sample, 1 less a time knob's loss / 8 (the Osc String's Decay):
    # 0.875 for 0, 1 - 2^-19 for 127
    decay = ("2202 0281 00000007 7013 e1a9 203c 00800000 9081 2202 e689 e2a8 5380"
             " e688 223c 007fffff 9280 2001")
    # Out: value * 2^21 / 110 (a fraction, mulu), so at 110, the default, the full swing of the fold (-1..1) goes
    # out at a quarter, as Clavia's own oscillators put theirs out, and as Fold does (G1-Emu, note 60: an
    # OscA's sine peaks at -18.1 dBFS, a struck StrikeFold at Out 110 now too; it was 10.7 dB above)
    out = f"2002 c0fc {OUT_SCALE:04x}"     # move.l d2,d0 / mulu.w #OUT_SCALE,d0
    # strikefold.asm's X words, in the order the code meets them: Strike's last value, Decay's gain, the
    # envelope, Fold's knob and Fold (gliding to it), CV amt, 5/6, 0.3, 5/7, 3/8, Symm's knob and Symm, Symm
    # amt, Mode, the library's five, Out's knob and Out
    out_init = 110 * OUT_SCALE
    audio_type(b, new_type, ASM,
               (0, 0x7FF800, 0, 0, 0, 0, fr(5 / 6), fr(0.3), fr(5 / 7), fr(3 / 8), 0, 0, 0, 0,
                0x7FFFFF, 0x2AAAAB, 0x00418A, 0, 0, out_init, out_init),
               [Param("Fold", 127, 3, frac), Param("Symm", 127, 10, SYMM), Param("CV amt", 127, 5, frac),
                Param("Out", 127, 19, out), Param("Decay", 127, 1, decay),
                Param("Mode", 1, 13),               # the value as it is: 0 fold, 1 wrap
                Param("Symm amt", 127, 12, frac)],
               library=LIB, led=0)                  # the LED: Strike's last value above 0
