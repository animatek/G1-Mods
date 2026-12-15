"""fold: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fold.asm")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "foldcore.asm")   # shared with StrikeFold
OUT_SCALE = round(2 ** 21 / 110)    # Out's scale: 110 -> 1/4 (build())
# Fold and Symm glide as s + K / 512 - s / 512 (fold.asm), so their knob words are the value / 512: Fold a
# fraction (value / 128: value << 16) over 512, Symm the offset o / 16 = value / 512 (value << 14, so 0 to 127
# is o 0 to 4, a whole period of the fold) over 512. Both divide: the glide is the same to the bit as
# s + (K - s) / 512.
FOLD = "2002 ef80"                  # move.l d2,d0 / asl.l #7,d0
SYMM = "2002 eb80"                  # move.l d2,d0 / asl.l #5,d0


def entry_word(b):
    """Mode's 68k transform and its word at 0: the address of the library's entry (fold.asm's `jsr (r1)`),
    fold_core for 0 and wrap_core for 1."""
    at = b.library(LIB)
    fold, wrap = at["fold_core"], at["wrap_core"]
    assert 0 < wrap - fold < 0x8000 and wrap < 0x1000
    return f"2002 c0fc {wrap - fold:04x} 0680 {fold:08x}", fold     # move.l d2,d0 / mulu.w #wrap - fold,d0 / addi.l #fold,d0


def build(b, new_type):
    """Fold: a wavefolder, or a wrapper by Mode. CV, In and Symm CV, Out; Fold, Symm, CV amt, Out, Mode, Symm
    amt. Fold's and Symm's words are their knobs over 512, CV amt and Symm amt fractions, value / 128, Out a
    fraction scaled to the stock oscillators' level, Mode the library's entry; the rest of its X words are its
    constants, its Y words its states."""
    frac = "2002 7210 e3a0"       # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    # Out: value * 2^21 / 110 (a fraction, mulu), so at 110, the default, the full swing of the fold (-1..1) goes
    # out at a quarter, as Clavia's own oscillators put theirs out (G1-Emu, note 60: an OscA's sine peaks at
    # -18.1 dBFS, a default Fold now too; it was 10.7 dB above)
    out = f"2002 c0fc {OUT_SCALE:04x}"     # move.l d2,d0 / mulu.w #OUT_SCALE,d0
    third, k_dc = 0x2AAAAB, 0x00418A      # 1/3; 0.002: the DC blocker, about 30 Hz at 96 kHz
    mode, fold_core = entry_word(b)
    # fold.asm's X words, in the order the code meets them: Fold's knob / 512, 1/512, CV amt, Mode's entry,
    # Symm's knob / 512, Symm amt, Out's knob, 1, the library's three (-1, 1/3, the DC blocker's factor); its Y words:
    # Fold, Symm and Out (gliding to their knobs), the DC blocker's state
    fold, out_init = 40 << 16, 110 * OUT_SCALE
    audio_type(b, new_type, ASM,
               (fold >> 9, 1 << 14, 0, fold_core, 0, 0, out_init, 0x7FFFFF, 0x800001, third, k_dc),
               [Param("Fold", 127, 0, FOLD), Param("Symm", 127, 4, SYMM),
                Param("CV amt", 127, 2, frac), Param("Out", 127, 6, out),
                Param("Mode", 1, 3, mode),          # 0 fold, 1 wrap: the entry's address
                Param("Symm amt", 127, 5, frac)],
               library=LIB, y_init=(fold, 0, out_init, 0))
