"""strikefold: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strikefold.asm")
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib", "foldcore.asm")   # shared with Fold
OUT_SCALE = round(2 ** 21 / 110)    # Out's scale: 110 -> 1/4 (build())
# Fold and Symm glide as s + K / 512 - s / 512 (strikefold.asm), so their knob words are the value / 512: Fold
# a fraction (value / 128: value << 16) over 512, Symm the offset o / 16 = value / 512 (value << 14, so 0 to
# 127 is o 0 to 4, a whole period of the fold) over 512. Both divide: the glide is the same to the bit as
# s + (K - s) / 512.
FOLD = "2002 ef80"                  # move.l d2,d0 / asl.l #7,d0
SYMM = "2002 eb80"                  # move.l d2,d0 / asl.l #5,d0


def entry_word(b):
    """Mode's 68k transform and its word at 0: the address of the library's entry (strikefold.asm's
    `jsr (r1)`), fold_core for 0 and wrap_core for 1."""
    at = b.library(LIB)
    fold, wrap = at["fold_core"], at["wrap_core"]
    assert 0 < wrap - fold < 0x8000 and wrap < 0x1000
    return f"2002 c0fc {wrap - fold:04x} 0680 {fold:08x}", fold     # move.l d2,d0 / mulu.w #wrap - fold,d0 / addi.l #fold,d0


# The attack, Strike's (modules/strike/build.py): a strike raises the envelope by R a sample, from where it is to 1,
# 0 to 1 in ATTACK_MS at 96 kHz (a vactrol's few ms, so the VCA and the drive do not step), and it decays from there.
ATTACK_MS = float(os.environ.get("G1MODS_STRIKE_ATTACK_MS", "2"))
R = round(2 ** 23 / (96 * ATTACK_MS))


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
    mode, fold_core = entry_word(b)
    # strikefold.asm's X words, in the order the code meets them: Strike's last value, r (the attack's step), Decay's gain, 1/512,
    # Fold's knob / 512, CV amt, -0.3, 5/6, 5/7, 3/8, Mode's entry, Symm amt, Symm's knob / 512, Out's knob, 1,
    # the library's three (-1, 1/3, the DC blocker's factor); its Y words: the envelope, Fold, Symm and Out (gliding
    # to their knobs), the DC blocker's state
    out_init = 110 * OUT_SCALE
    audio_type(b, new_type, ASM,
               (0, R, 0x7FF800, 1 << 14, 0, 0, -fr(0.3) & 0xFFFFFF, fr(5 / 6), fr(5 / 7), fr(3 / 8),
                fold_core, 0, 0, out_init, 0x7FFFFF, 0x800001, 0x2AAAAB, 0x00418A),
               [Param("Fold", 127, 4, FOLD), Param("Symm", 127, 12, SYMM), Param("CV amt", 127, 5, frac),
                Param("Out", 127, 13, out), Param("Decay", 127, 2, decay),
                Param("Mode", 1, 10, mode),         # 0 fold, 1 wrap: the entry's address
                Param("Symm amt", 127, 11, frac)],
               library=LIB, y_init=(0, 0, 0, out_init, 0),
               led=0)                               # the LED: Strike's last value above 0
