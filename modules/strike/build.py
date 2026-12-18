"""strike: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strike.asm")
FRAC = "2002 7210 e3a0"         # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16, a fraction
LEVEL = "2002 ef80"             # move.l d2,d0 / asl.l #7,d0: value / 128 over 512 (the glide's K / 512), StrikeFold's Fold
# Decay's loss L, from the value in d3 (StrikeFold's Decay, the Osc String's law): L = ((1 - (v & 7) / 16) >> (v >> 3)
# - 1) / 8, 1/8 at 0 and 2^-19 at 127
LOSS = "2203 0281 00000007 7013 e1a9 203c 00800000 9081 2203 e689 e2a8 5380 e688"
GAIN = LOSS + " 223c 007fffff 9280 2001"    # d = $7FFFFF - L (move.l #$7FFFFF,d1 / sub.l d0,d1 / move.l d1,d0)
LOSS4 = LOSS + " e588"                       # 4L (lsl.l #2,d0): at most 0.5
K = 32 / (127 * 0.7)            # Env = (t - 0.3) K: Fold's CV at CV amt 127 (127/128, CV * 4) gives (t - 0.3) / 0.7
# The attack: a strike raises the envelope by R a sample, from where it is to 1 (0 to 1 in ATTACK_MS at 96 kHz), and it
# decays from there as before: a vactrol's few ms, so the VCA and the shaper's drive do not step (2 ms: the clicks of
# 2026-12-16 gone, the strike's first 20 ms within 0.6 dB of the instant one's; 1 ms leaves corners twice as sharp, 3 ms
# softens it more). G1MODS_STRIKE_ATTACK_MS builds another time, for measuring.
ATTACK_MS = float(os.environ.get("G1MODS_STRIKE_ATTACK_MS", "2"))
R = round(2 ** 23 / (96 * ATTACK_MS))


def words(*pairs):
    """A parameter's routine that writes several X words: each pair is (X word, 68k that leaves the word in d0
    from the value in d3)."""
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "262f 0018",          # move.l (24,sp),d3     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                *[part for x_word, code in pairs for part in (code, audio_write(x_word))],
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")


def loss(v):
    """LOSS in Python: Decay's L as a 24-bit word."""
    return (((0x800000 - ((v & 7) << 19)) >> (v >> 3)) - 1) >> 3


def build(b, new_type):
    """Strike: a VCA struck by a trigger, with Env, the drive a shaper takes from it. In, Trig, CV and Decay CV;
    Out and Env; Decay, Level, CV amt, Decay amt."""
    fr = lambda v: round(v * 2 ** 23) & 0xFFFFFF
    # strike.asm's X words, in the order the code meets them: Decay amt, 4L, d, Trig's last value, r (the attack's
    # step), CV amt, Level's knob / 512, 5/6, K, -0.3 K; its Y words: the envelope's state, Level (gliding)
    audio_type(b, new_type, ASM,
               (0, 4 * loss(96), 0x7FFFFF - loss(96), 0, R, 0, 0, fr(5 / 6), fr(K), fr(-0.3 * K)),
               [Param("Decay", 127, 2, routine=lambda b: b.put(words((2, GAIN), (1, LOSS4)))),
                Param("Level", 127, 6, LEVEL), Param("CV amt", 127, 5, FRAC), Param("Decay amt", 127, 0, FRAC)],
               y_init=(0, 0),
               led=3)                               # the LED: Trig's last value above 0
