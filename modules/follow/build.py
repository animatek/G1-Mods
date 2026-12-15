"""follow: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "follow.asm")
OCTAVE = 1 << 18            # L's octave (follow.asm)
STEP = 21845                # a twelfth of it, Follow's step (2^18 / 12, rounded down)
SLOWEST = 127 + 78          # L at Follow 0, in steps: 2^-(205 / 12) = g, a time constant of 1.45 s
FOLLOW, AMT = 64, 0         # the defaults


def law(v):
    """Follow's L, as its routine sends it: 0 at 127 (at once), else (205 - v) twelfths of an octave."""
    return 0 if v == 127 else (127 - v + 78) * STEP


# Follow: d0 = 127 - v; 0 stays 0, else (d0 + 78) * 21845
#   moveq #127,d0 / sub.l d2,d0 / beq.s +8 / addi.w #78,d0 / mulu.w #$5555,d0
FOLLOW_LAW = "707f 9082 6708 0640 004e c0fc 5555"
FRAC = "2002 7210 e3a0"     # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16, v / 128


# The log's cubic (log2 m / 2 = y (k0 + y (k1 + y k2)), y = m - 1, exact at y = -1/2 and 0) and the power's
# (2^r / 2 = 1/2 + p (c0 + p (c1 + p c2)), p = 2 r, exact at p = 0 and 2): fitted for the least greatest error,
# 1.1 cents and 0.25 cent (follow.asm).
K2, K1, K0 = 0.6368804806, -0.2088501756, 0.7363547921
C1, C2, C0 = 0.0281081189, 0.0049528079, 0.1739725304
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF


def log2_m(m):
    """log2 m for m in 1/2..1, as the code has it."""
    y = m - 1
    return 2 * y * (K0 + y * (K1 + y * K2))


def lagged(t):
    """S for an increment t (a fraction), as the code makes it: V = (e + log2 m) / 64 for t = m 2^e, in two
    words. The start is E4's, a master input's when nothing is plugged in, so a patch does not glide in
    from elsewhere."""
    e = 0
    while t * 2 ** -e < 0.5:
        e -= 1
    n = round((e + log2_m(t * 2 ** -e)) / 64 * 2 ** 47) & (1 << 48) - 1
    return n >> 24, n & 0xFFFFFF


def build(b, new_type):
    """Follow: a glide on a master line. Mst and CV in, Mst out; Follow and CV amt."""
    assert law(0) == SLOWEST * STEP and law(126) == 79 * STEP
    assert abs(log2_m(0.5) + 1) < 1e-9 and abs(0.5 + 2 * (C0 + 2 * (C1 + 2 * C2)) - 1) < 1e-9
    s1, s0 = lagged(4 * 329.63 / 96000)
    audio_type(b, new_type, ASM,
               (AMT << 16, law(FOLLOW), law(0), 0x800000, W(K2), W(K1), W(K0), s1, s0, W(C1), W(C2), W(C0)),
               [Param("Follow", 127, 1, FOLLOW_LAW), Param("CV amt", 127, 0, FRAC)],
               masters=(0,))
