"""dirtyspike: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dirtyspike.asm")
SHAPE_SCALE = round(2 ** 21 / 127)  # Shape's scale: s / 4 with s = value / 127, so 127 is the glitched triangle whole
OUT_SCALE = round(2 ** 21 / 110)    # Level's scale: 110 -> 1/4 (build())
# the triangle: c1 u + c3 u^3 + c7 u^7 + c15 u^15, least squares to 2/pi asin(u) over a sine's cycle
# (within 0.040 of it, 0.007 rms)
TRIANGLE = (0.617, 0.2167, -0.1209, 0.2474)


def build(b, new_type):
    """DirtySpike: a waveshaper, a sine through a spike to a glitched triangle. In and CV, Out; Shape, CV amt,
    Level. Shape is s / 4 (s = value / 127), CV amt a fraction (value / 128), Level a fraction scaled to the
    stock oscillators' level; the rest of its X words are its constants."""
    fr = lambda v: round(v * 2 ** 23) & 0xFFFFFF
    frac = "2002 7210 e3a0"                      # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    shape = f"2002 c0fc {SHAPE_SCALE:04x}"       # move.l d2,d0 / mulu.w #SHAPE_SCALE,d0
    # Level: value * 2^21 / 110 (a fraction, mulu), so at 110, the default, a full-scale wave goes out at a
    # quarter, as Clavia's own oscillators put theirs out (Fold's Out law)
    out = f"2002 c0fc {OUT_SCALE:04x}"
    # dirtyspike.asm's X words, in the order the code meets them: the triangle's four, Shape's knob and Shape
    # (gliding to it), CV amt, 1 twice, Level's knob and Level
    shape_init, out_init = 64 * SHAPE_SCALE, 110 * OUT_SCALE
    audio_type(b, new_type, ASM,
               tuple(fr(c) for c in TRIANGLE) + (shape_init, shape_init, 0, 0x7FFFFF, 0x7FFFFF, out_init, out_init),
               [Param("Shape", 127, 4, shape), Param("CV amt", 127, 6, frac), Param("Level", 127, 9, out)])
