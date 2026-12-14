"""monk: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monk.asm")
FS = 96000


def W(v):
    """A fraction as a 24-bit word."""
    assert -1 <= v < 1, v
    return round(v * 2 ** 23) & 0xFFFFFF


# MonkSynth's five vowels (oo, oh, ah, eh, ee): the three formants' frequencies, and their bandwidths
FORMANTS = ((280.0, 450.0, 800.0, 350.0, 270.0), (600.0, 800.0, 1150.0, 2000.0, 2140.0), (2240.0, 2830.0, 2900.0, 2800.0, 2950.0))
BANDWIDTH = (32.5, 47.5, 62.5)
BREATH = ((4950.5, 150.0), (3802.3, 175.0))        # the breath's two sines: 1 / 0.000202 s and 1 / 0.000263 s, their decays
POINTS = 33                                        # a table's points along the vowels
STRIKE = 1 / 32                                    # a strike's size
NOISE = 1 / 8                                      # Breath 127: the noise added to the strike, -18 dBFS (uniform, +-1/8)
DEFAULTS = (64, 0, 64, 64, 64, 64, 100)
loss = lambda bw: math.exp(-math.pi * bw / FS)


def curve(points, v):
    """MonkSynth's Catmull-Rom curve through a formant's five vowels, v from 0 to 1."""
    p = (points[0],) + tuple(points) + (points[-1],)
    seg = min(3, int(v * 4))
    t = v * 4 - seg
    p0, p1, p2, p3 = p[seg:seg + 4]
    return 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def tables():
    """Each formant's angle a sample, times 4, at 33 places along the vowels."""
    return [[4 * 2 * math.pi * curve(f, i / (POINTS - 1)) / FS for i in range(POINTS)] for f in FORMANTS]


def words(*pairs):
    """A parameter's routine that writes several X words: each pair is (X word, 68k that leaves the word in
    d0 from the value in d3)."""
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "262f 0018",          # move.l (24,sp),d3     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                *[part for x_word, code in pairs for part in (code, audio_write(x_word))],
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")


def build(b, new_type):
    """Monk: a voice that sings vowels. Master and Vowel in, Out; Vowel, Vowel CV, Head, Breath, Pitch,
    Fine, Level. The knobs' laws are worked out here: Head as 0.75 to 1.25, halved; Breath as what a
    strike gives the breath's two resonators and the noise's size; Pitch's and Fine's ratios as a slave
    oscillator's."""
    semis = b.put(b"".join(round(2 ** (k / 12) * 65536).to_bytes(4, "big") for k in range(12)))
    ratio = ("2002 4880 48c0 7240 9081"       # move.l d2,d0 / ext.w d0 / ext.l d0 / moveq #64,d1 / sub.l d1,d0
             " 81fc 000c"                     # divs.w #12,d0        the octaves; the rest in the high word
             " 2200 4841 4a41 6c06"           # move.l d0,d1 / swap d1 / tst.w d1 / bge.s
             " 5340 0641 000c"                # subq.w #1,d0 / addi.w #12,d1       rounded down
             " 0281 0000 000f"                # andi.l #$F,d1
             f" 41f9 {semis:08x} 2230 1400"   # lea table,a0 / move.l (a0,d1.w*4),d1
             " 4a40 6c06 4440 e0a9 6002"      # tst.w d0 / bge.s / neg.w d0 / lsr.l d0,d1 / bra.s
             " e1a9 2001")                    # lsl.l d0,d1 / move.l d1,d0
    cents = ("2002 4880 48c0 7240 9081"       # d0 = v - 64
             " 2200 c3c0 c3fc 00b3 e089"      # move.l d0,d1 / muls.w d0,d1 / muls.w #179,d1 / lsr.l #8,d1
             " c1fc 0977"                     # muls.w #2423,d0
             " d081 0680 0040 0000")          # add.l d1,d0 / addi.l #$400000,d0
    frac = "2002 7210 e3a0"                   # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    head = f"2002 c0fc {round(0.25 / 127 * 2 ** 23):04x} 0680 0030 0000"   # move.l d2,d0 / mulu.w #,d0 / addi.l #$300000,d0
    breath = [STRIKE * math.sin(2 * math.pi * f / FS) for f, _ in BREATH]  # a strike into the breath's resonators at 127
    mul = lambda k: f"2003 c0fc {round(k / 127 * 2 ** 23):04x}"            # move.l d3,d0 / mulu.w #,d0: value / 127 * k
    # the X words by name, in monk.asm's order (its header); the three tables follow them
    names = ("JN PR FINE Q ONE VOWK VOWA VOW IDX FR HEAD TAB1 TAB2 "
             "TAB3 TH1 TH2 TH3 R1 R2 R3 K24 EQ NWORDS PERIOD CNT STRIKE NMUL NSTATE NAMT "
             "BE1 AH1 YA1 AB1 YB1 BE2 AH2 YA2 AB2 YB2 BE3 AH3 YA3 "
             "AB3 YB3 BE4 AH4 YA4 AB4 YB4 BE5 AH5 YA5 AB5 YB5 DCP DCR DCY LEVEL").split()
    at = {n: i for i, n in enumerate(names)}
    tabs = tables()
    x_init = [0] * len(names) + [W(v) for t in tabs for v in t]
    scale = (0.75 + DEFAULTS[2] / 127 * 0.5)
    step = 2 * 329.628 / FS
    values = dict(JN=1 << 16, PR=0x010000, FINE=0x400000, Q=W(2 ** -12 / step), ONE=0x7FFFFF, VOWK=DEFAULTS[0] << 16,
                  VOWA=DEFAULTS[1] << 16, VOW=DEFAULTS[0] << 16, IDX=DEFAULTS[0] >> 2, HEAD=W(scale / 2),
                  TAB1=len(names), TAB2=len(names) + POINTS, TAB3=len(names) + 2 * POINTS,
                  K24=W(1 / 6144), EQ=W(STRIKE / 4), NWORDS=len(x_init), PERIOD=int(2 / step), CNT=1, STRIKE=0x7FFFFF,
                  NMUL=0x0343FD, NSTATE=0x2545F5, NAMT=DEFAULTS[3] * round(NOISE / 127 * 2 ** 23),
                  DCR=W(1 - 2 * math.pi * 5 / FS), LEVEL=DEFAULTS[6] << 16)
    for f in (1, 2, 3):
        theta4 = tabs[f - 1][DEFAULTS[0] >> 2] * scale
        r = loss(BANDWIDTH[f - 1])
        values.update({f"TH{f}": W(theta4), f"R{f}": W(r), f"BE{f}": W(theta4 * STRIKE / 4),
                       f"AH{f}": W(r * math.cos(theta4 / 4)), f"AB{f}": W(r * r)})
    for f, (hz, bw) in zip((4, 5), BREATH):
        r = loss(bw)
        values.update({f"BE{f}": DEFAULTS[3] * round(breath[f - 4] / 127 * 2 ** 23),
                       f"AH{f}": W(r * math.cos(2 * math.pi * hz / FS)), f"AB{f}": W(r * r)})
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Vowel", 127, at["VOWK"], frac), Param("Vowel CV", 127, at["VOWA"], frac),
                Param("Head", 127, at["HEAD"], head),
                Param("Breath", 127, at["BE4"], routine=lambda bd: bd.put(words(
                    (at["BE4"], mul(breath[0])), (at["BE5"], mul(breath[1])), (at["NAMT"], mul(NOISE))))),
                Param("Pitch", 127, at["PR"], ratio), Param("Fine", 127, at["FINE"], cents),
                Param("Level", 127, at["LEVEL"], frac)],
               masters=(0,))
