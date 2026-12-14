"""fold: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fold.asm")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "foldcore.asm")   # shared with StrikeFold
OUT_SCALE = round(2 ** 21 / 110)    # Out's scale: 110 -> 1/4 (build())


def build(b, new_type):
    """Fold: a wavefolder, or a wrapper by Mode. CV and In, Out; Fold, Symm, CV amt, Out, Mode. Fold, Symm
    and CV amt are fractions, value / 128, Out a fraction scaled to the stock oscillators' level, Mode is 0
    or 1; the rest of its X words are its constants and its state."""
    frac = "2002 7210 e3a0"       # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    # Out: value * 2^21 / 110 (a fraction, mulu), so at 110, the default, the full swing of the fold (-1..1) goes
    # out at a quarter, as Clavia's own oscillators put theirs out (G1-Emu, note 60: an OscA's sine peaks at
    # -18.1 dBFS, a default Fold now too; it was 10.7 dB above)
    out = f"2002 c0fc {OUT_SCALE:04x}"     # move.l d2,d0 / mulu.w #OUT_SCALE,d0
    third, k_dc = 0x2AAAAB, 0x00418A      # 1/3; 0.002: the DC blocker, about 30 Hz at 96 kHz
    # fold.asm's X words, in the order the code meets them: Fold's knob and Fold (gliding to it), CV amt,
    # Symm's knob and Symm, Mode, the library's five, Out's knob and Out
    fold, out_init = 40 << 16, 110 * OUT_SCALE
    audio_type(b, new_type, ASM,
               (fold, fold, 0, 0, 0, 0, 0x7FFFFF, third, k_dc, 0, 0, out_init, out_init),
               [Param("Fold", 127, 0, frac), Param("Symm", 127, 3, frac),
                Param("CV amt", 127, 2, frac), Param("Out", 127, 11, out),
                Param("Mode", 1, 5)],               # the value as it is: 0 fold, 1 wrap
               library=LIB)
