"""follow: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

import g1rom
from g1rom import Param, control_type, shared_param, write_x_routine

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "follow.asm")
OCTAVE = 1 << 18            # L's octave (follow.asm)
STEP = 21845                # a twelfth of it, Follow's step (2^18 / 12, rounded down)
HOLD96 = 24 * OCTAVE        # the 96 kHz version's hold: from this L up g was 0
HOLD = 21 * OCTAVE          # L at Follow 0, and the hold from here up (follow.asm): the same time constant at
                            # 12,000 steps a second as 24 octaves at 96,000, so the CV reaches it as before
KNEE, STRETCH, POWER = 24, 5.46, 1.5    # below Follow 24 the time grows faster (law())
FOLLOW, AMT = 64, 0         # the defaults
RATE = 12000                # the lag's steps a second: turn A, every other tick of 24 kHz (follow.asm)


def g_of(lw, hold=HOLD):
    """The share of the way a step covers for an L, as follow.asm makes it: (1 - F / 2) 2^-s, 1 - F / 2 cut to
    24 bits and limited to the most a word holds; 0 from the hold's L up."""
    if lw >= hold:
        return 0.0
    s, f = lw >> 18, (lw & (OCTAVE - 1)) / OCTAVE
    return min(1 - 2 ** -23, math.floor((1 - f / 2) * 2 ** 23) / 2 ** 23) * 2 ** -s


def tau_of(lw, rate=RATE):
    """The time constant in seconds for an L, with `rate` steps a second; None where it holds."""
    g = g_of(lw, HOLD if rate == RATE else HOLD96)
    return -1 / (rate * math.log(1 - g)) if g else None


def times(v):
    """Follow's L as the 96 kHz version had it (octaves of the time constant, 2^18 each): 0 at 127 (at once);
    (205 - v) twelfths of an octave from 126 to 24 (1 ms to 0.36 s, 12 steps an octave); below 24 as much
    and STRETCH ((24 - v) / 23)^1.5 octaves more, a curve that leaves the straight line without a bend
    (1.5 s at 15, 7.7 s at 8, 57 s at 1); at 0 the hold. These are the times Follow keeps."""
    if v == 127:
        return 0
    if v == 0:
        return HOLD96
    u = max(0, (KNEE - v) / (KNEE - 1))
    return (205 - v) * STEP + round(STRETCH * u ** POWER * OCTAVE)


def law(v):
    """Follow's L, as its routine sends it: the L that gives at RATE the time constant times(v) gave at 96 kHz
    (g = 1 - e^(-1 / (RATE tau)), then s and F back from it); 0 at 127 and the hold at 0 as there."""
    lw = times(v)
    if lw in (0, HOLD96):
        return min(lw, HOLD)
    g = 1 - math.exp(-1 / (RATE * tau_of(lw, 96000)))
    s = math.floor(-math.log2(g))                  # g in 2^-(s + 1) .. 2^-s: 1 - F / 2 = g 2^s in 1/2 .. 1
    f = 2 * (1 - g * 2 ** s)
    return s * OCTAVE + min(OCTAVE - 1, round(f * OCTAVE))


def follow_param(b):
    """Follow's routine: L from a table of 128 longs (lea table,a0 / move.l (a0,d2.w*4),d0)."""
    at = b.put_flash(b"".join(law(v).to_bytes(4, "big") for v in range(128)))
    law68k = f"41f9 {at:08x} 2030 2400"
    return shared_param(b, False, 13, law68k) if g1rom.SHARED_PARAMS else b.put(write_x_routine(13, law68k))


FRAC = "2002 7210 e3a0"     # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16, v / 128


# The log's quintic (log2 m / 2 = y (k0 + y (k1 + y (k2 + y (k3 + y k4)))), y = m - 1, exact at y = -1/2 and 0)
# and the power's quartic (2^r / 2 = 1/2 + p (c0 + p (c1 + p (c2 + p c3))), p = 2 r, exact at p = 0 and 2): fitted
# for the least greatest error, 0.02 cent and 0.01 cent (follow.asm).
K = (0.7219847441, -0.3444839716, 0.3711750507, 0.2573564053, 0.7223849297)        # k0 .. k4
C = (0.1732509134, 0.0301936865, 0.0032340288, 0.0004281998)                       # c0 .. c3
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF


def log2_m(m):
    """log2 m for m in 1/2..1, as the code has it."""
    y, t = m - 1, 0.0
    for k in reversed(K):
        t = k + y * t
    return 2 * y * t


def power(p):
    """2^(p / 2) / 2 for p in 0..2, as the code has it."""
    t = 0.0
    for c in reversed(C):
        t = c + p * t
    return 0.5 + p * t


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
    assert all(law(v) < law(v - 1) < HOLD for v in range(2, 128))
    assert all(abs(tau_of(law(v)) / tau_of(times(v), 96000) - 1) < 1e-3 for v in range(1, 127))
    assert abs(log2_m(0.5) + 1) < 1e-9 and abs(power(2) - 1) < 1e-9
    s1, s0 = lagged(4 * 329.63 / 96000)
    lw = law(FOLLOW)
    one_less = W(1 - (lw & (OCTAVE - 1)) / OCTAVE / 2) if lw else 0x7FFFFF
    control_type(b, new_type, ASM,
                 (0, 0x800000, *(W(k) for k in reversed(K)), one_less, lw >> 18, s1, s0, 0,
                  AMT << 16, lw, HOLD, W(C[2]), W(C[3]), W(C[1]), W(C[0]), round(4 * 329.63 / 96000 * 2 ** 23)),
                 [Param("Follow", 127, 13, routine=follow_param), Param("CV amt", 127, 12, FRAC)],
                 masters=(0,))
