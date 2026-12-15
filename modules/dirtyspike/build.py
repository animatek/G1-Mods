"""dirtyspike: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dirtyspike.asm")
SHAPE_SCALE = round(2 ** 21 / 127)  # Shape's scale: s / 4 with s = value / 127, so 127 is the glitched triangle whole
OUT_SCALE = round(2 ** 22 / 110)    # Level's scale: 110 -> 1/2, twice the level, as the code has y / 2 (build())
# Angle's scale: a / 4 with a = value / 127, a little over at 127 (by 512 / 2^23 and more) so that the glide, which
# stops short of its knob by up to 511, still takes the level to the top, where the limiter holds it at 1 exactly
ANGLE_SCALE = 16518
# Drive's: g = 1/4 + 3/4 value / 127, so 0 is the old gain (an oscillator's sine fills -1..1) and 127 four times it
DRIVE_SCALE = round(0.75 * 2 ** 23 / 127)
# the triangle: c1 u + c3 u^3 + c7 u^7 + c15 u^15, least squares to 2/pi asin(u) over a sine's cycle
# (within 0.040 of it, 0.007 rms)
TRIANGLE = (0.617, 0.2167, -0.1209, 0.2474)
# the spike's width (tools/dirtyspike_aa_model.py in the work repo, the float reference): each bump is
# (1 - alpha q^2)^N, q = 16 Q |d| held to 1, Q = RC / max(du, DUMIN), du the wave's step a sample (the larger of
# the last two), so a bump is never narrower than W steps of the wave: no corner and no width under two
# samples, so no aliasing. HW0 is the first DirtySpike's half width at half height ((1 - d)^31 = 1/2), which
# a slow wave keeps. Q has 13 bits (a 14-step division; 16 bits would take 0.3 dB off the noise at 1.3 kHz)
N, HW0, W = 16, 0.0221, 2.0
DUMIN = HW0 / W
RC = math.sqrt(1 - 0.5 ** (1 / N)) / (16 * W)    # 16 Q = sqrt(C) / (W m), C = 1 - 2^(-1/N); Q under 0.59


def build(b, new_type):
    """DirtySpike: a waveshaper, a sine through a spike to a glitched triangle, the spikes formed at Angle's level.
    In, CV and Angle CV, Out; Shape, CV amt, Level, Angle, Angle amt, Drive. Shape and Angle are s / 4 and a / 4,
    the amounts fractions (value / 128), Level a fraction scaled to the stock oscillators' level, Drive the input's
    gain; the rest of its X words are its constants."""
    fr = lambda v: round(v * 2 ** 23) & 0xFFFFFF
    frac = "2002 7210 e3a0"                      # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    shape = f"2002 c0fc {SHAPE_SCALE:04x}"       # move.l d2,d0 / mulu.w #SHAPE_SCALE,d0
    angle = f"2002 c0fc {ANGLE_SCALE:04x}"
    drive = f"2002 c0fc {DRIVE_SCALE:04x} 0680 00200000"   # ... / addi.l #$200000,d0: 1/4 more
    # Level: value * 2^22 / 110 (a fraction, mulu; the code takes y / 2 by it), so at 110, the default, a full-scale wave goes out at a
    # quarter, as Clavia's own oscillators put theirs out (Fold's Out law)
    out = f"2002 c0fc {OUT_SCALE:04x}"
    # dirtyspike.asm's X words, in the order the code meets them: Drive, Shape's knob and Shape (gliding to it),
    # CV amt, 1, Angle's knob and Angle, Angle amt, -1, the last u and step (state), DUMIN, RC, 1 twice, the
    # triangle's four, Level's knob and Level
    shape_init, angle_init, out_init = 64 * SHAPE_SCALE, 127 * ANGLE_SCALE, 110 * OUT_SCALE
    audio_type(b, new_type, ASM,
               (0x200000, shape_init, shape_init, 0, 0x7FFFFF, angle_init, angle_init, 0, 0x800000, 0, 0,
                fr(DUMIN), fr(RC), 0x7FFFFF, 0x7FFFFF)
               + tuple(fr(c) for c in TRIANGLE) + (out_init, out_init),
               [Param("Shape", 127, 1, shape), Param("CV amt", 127, 3, frac), Param("Level", 127, 19, out),
                Param("Angle", 127, 5, angle), Param("Angle amt", 127, 7, frac), Param("Drive", 127, 0, drive)],
               y_words=3)
