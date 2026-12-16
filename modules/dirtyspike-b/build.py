"""dirtyspike-b: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dirtyspike-b.asm")
SHAPE_SCALE = round(2 ** 21 / 127)  # Shape's scale: s / 4 with s = value / 127, so 127 is the glitched triangle whole
OUT_SCALE = round(2 ** 21 / 110)    # Level's scale: 110 -> 1/4 (build())
# Angle: tau = 1/8 - a / 4, a = value / 127, and -L = 8 (tau - Angle amt CV) out of one shift, held to -1..1 by the
# move that takes it. Angle's word is tau / 512 (the 68k multiplies, negates, adds and divides): its glide is Drive's,
# an add and a mac, which stops up to 511 LSB short of 512 times the word (and the word is cut by up to 511 more), so
# tau goes 2048 LSB past 1/8 at 0 and 4063 past -1/8 at 127: the level is held at -1 and at 1 exactly at both ends
ANGLE_TOP = 0x100000 + 2048
ANGLE_SCALE = 16545                 # 127 * ANGLE_SCALE = 2^21 + 4063


def angle_word(value):
    """Angle's X word for a knob value, as the 68k makes it (tau / 512, arithmetic shift): a 24-bit word."""
    return ((ANGLE_TOP - value * ANGLE_SCALE) >> 9) & 0xFFFFFF
# Drive's: g = 1/4 + 3/4 value / 127, so 0 is the old gain (an oscillator's sine fills -1..1) and 127 four times it
DRIVE_SCALE = round(0.75 * 2 ** 23 / 127)
# the triangle: c1 u + c3 u^3 + c7 u^7 + c15 u^15, least squares to 2/pi asin(u) over a sine's cycle
# (within 0.040 of it, 0.007 rms), DirtySpike's
TRIANGLE = (0.617, 0.2167, -0.1209, 0.2474)
# the moved spike's protection (tools/dirtyspike_b_model.py in the work repo, the float reference): the step's peak
# falls by 1/32 a sample (the model's 1/2048 held a saw's jump, about 1, over the whole period: the moved spike was
# rounded away, silent); 1/(2e) is r = 256 R, R in 1/256..1 (EMIN = 2^-9, RMIN = 1)
DEC = 1 - 1 / 32
RMIN = 2 ** -8


def build(b, new_type):
    """DirtySpike B: DirtySpike with a cheaper protection for a moved spike. In, CV and Angle CV, Out; Shape, CV amt,
    Level, Angle, Angle amt, Drive, as DirtySpike's. Shape is s / 4, Angle (1/8 - a / 4) / 512 and Drive g / 512 (the
    68k divides them: their glides are an add and a mac), the amounts fractions (value / 128), Level a fraction scaled to
    the stock oscillators' level; the rest of its X words are its constants and its states."""
    fr = lambda v: round(v * 2 ** 23) & 0xFFFFFF
    frac = "2002 7210 e3a0"                      # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    shape = f"2002 c0fc {SHAPE_SCALE:04x}"       # move.l d2,d0 / mulu.w #SHAPE_SCALE,d0
    angle = f"2002 c0fc {ANGLE_SCALE:04x} 4480 0680 {ANGLE_TOP:08x} 7209 e2a0"   # ... / neg.l d0 / addi.l #ANGLE_TOP,d0 / moveq #9,d1 / asr.l d1,d0
    drive = f"2002 c0fc {DRIVE_SCALE:04x} 0680 00200000 7209 e2a8"   # ... / addi.l #$200000,d0: 1/4 more / / 512
    # Level: value * 2^21 / 110 (a fraction, mulu), so at 110, the default, a full-scale wave goes out at a
    # quarter, as Clavia's own oscillators put theirs out (Fold's Out law)
    out = f"2002 c0fc {OUT_SCALE:04x}"
    # dirtyspike-b.asm's X words, in the order the code meets them: Drive's knob / 512, 1/512, Shape's knob, CV amt,
    # 1, Angle's word (tau / 512), 1/512, Angle amt; alpha, v-, v+ (written each sample, read back through r1), u1
    # (the last u), -L1, DEC, the step's peak (doubled), RMIN, 1, the triangle's four, Level's knob. Its Y words: the
    # glides' states (Drive's g, Shape, tau), R (r / 256, 1/(2e), a sample old), Level
    shape_init, out_init = 64 * SHAPE_SCALE, 110 * OUT_SCALE
    audio_type(b, new_type, ASM,
               (0x200000 >> 9, 0x004000, shape_init, 0, 0x7FFFFF, angle_word(127), 0x004000, 0,
                0, 0, 0, 0, 0x800000, fr(DEC), 0, fr(RMIN), 0x7FFFFF)
               + tuple(fr(c) for c in TRIANGLE) + (out_init,),
               [Param("Shape", 127, 2, shape), Param("CV amt", 127, 3, frac), Param("Level", 127, 21, out),
                Param("Angle", 127, 5, angle), Param("Angle amt", 127, 7, frac), Param("Drive", 127, 0, drive)],
               y_init=(0x200000, shape_init, (angle_word(127) << 9) & 0xFFFFFF, 0x7FFFFF, out_init))
