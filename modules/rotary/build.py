"""rotary: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rotary.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
ROUNDS = 96000 / 8                 # the slow jobs' rounds a second (eight jobs, one a sample)
SPEED = lambda hz: 2 * hz / ROUNDS * 512           # a rotor's speed as its word: turns of 2 a round, by 512
HORN, DRUM = (0, 0.8, 6.7), (0, 0.7, 5.8)          # Hz at Speed 0, 1, 2 (Felucca's rotors)
LINE = 64                          # a line's samples; each line is written twice
DEFAULTS = (1, 64, 64, 50, 64, 100, 100)
K_SWING = 0.45                     # Doppler 127: the horn's delay swings 0.45 of the line (its most: the line is 64)
SWING = lambda v: K_SWING * math.sqrt(v / 127)     # Doppler: by the root, so the first half of the travel is heard
TREM_DB = 20                       # Tremolo 127: the horn sinks 20 dB at its back (it was 14: 1 - 0.8)
DRUM_SWING, DRUM_TREM = 0.46, 0.53                 # the drum's share of both (Felucca: 0.2 of 0.5 %, 21 of 40 %)
TREM = lambda v, share=1: (1 - 10 ** (-share * TREM_DB * v / 127 / 20)) / 2   # half the depth; the same dB a step
                                                   # all the way; the drum's dB DRUM_TREM of the horn's (10.6 at 127)
ACC64 = 72 * 26                    # Accel 64: 1872 / 2^23 a round, 0.37 s (the drum four times that)
ACC = lambda v: round(ACC64 * 2 ** ((v - 64) / 32))  # twice as quick each 32 steps: 1.5 s at 0, 0.09 s at 127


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
    """Rotary: a rotary speaker. Fast and In in, Left and Right out; Speed, Rate, Accel, Doppler, Tremolo,
    Horn, Drum. The knobs' laws are worked out here: the two rotors' speeds by Speed, Rate as a factor
    of 0.5 to 1.5 (halved); Accel, Doppler and Tremolo as tables: Accel's step (the time halves each 32 steps),
    the delays' swing for horn and drum (by the root of the knob), the tremolo's two parts for horn and drum
    (the same dB a step all the way; the drum's dB a share of the horn's)."""
    table = lambda values: b.put_once(b"".join(W(v).to_bytes(4, "big") for v in values))
    look_up = lambda at: f"41f9 {at:08x} 2030 3c00"     # lea table,a0 / move.l (a0,d3.l*4),d0
    frac = "2002 7210 e3a0"                             # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    rate = "2002 c0fc 8102 0680 0020 0000"              # move.l d2,d0 / mulu.w #33026,d0 / addi.l #$200000,d0
    horn, drum = table(SPEED(h) for h in HORN), table(SPEED(h) for h in DRUM)
    raw = lambda values: b.put_once(b"".join(v.to_bytes(4, "big") for v in values))
    accel = raw(ACC(v) for v in range(128))
    swing_h, swing_d = table(SWING(v) for v in range(128)), table(SWING(v) * DRUM_SWING for v in range(128))
    trem_b, trem_a = table(TREM(v) for v in range(128)), raw(0x7FFFFF - W(TREM(v)) for v in range(128))
    trem_bd = table(TREM(v, DRUM_TREM) for v in range(128))
    trem_ad = raw(0x7FFFFF - W(TREM(v, DRUM_TREM)) for v in range(128))
    # the X words by name, in rotary.asm's order (its header); the two lines follow them
    names = ("JN TGH TGD FASTH FASTD RATE ACC FF SPH PHH SH CH SPD "
             "PHD AH AD TA TB TAD TBD LH LD HBA DBA NWORDS KX "
             "LO WI HBO TG3 D3 G3 DRV TG1 D1 G1 TG2 D2 G2 GT1 GT2").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names) + [0] * (4 * LINE)
    trem, trem_d, swing = TREM(DEFAULTS[4]), TREM(DEFAULTS[4], DRUM_TREM), SWING(DEFAULTS[3])
    values = dict(JN=1 << 16, TGH=W(SPEED(HORN[DEFAULTS[0]])), TGD=W(SPEED(DRUM[DEFAULTS[0]])),
                  FASTH=W(SPEED(HORN[2])), FASTD=W(SPEED(DRUM[2])), RATE=DEFAULTS[1] * 33026 + 0x200000,
                  ACC=ACC(DEFAULTS[2]), SPH=W(SPEED(HORN[DEFAULTS[0]])), SPD=W(SPEED(DRUM[DEFAULTS[0]])),
                  AH=W(swing), AD=W(swing * DRUM_SWING), TB=W(trem), TA=0x7FFFFF - W(trem), TBD=W(trem_d),
                  TAD=0x7FFFFF - W(trem_d), LH=DEFAULTS[5] << 16, LD=DEFAULTS[6] << 16, NWORDS=len(x_init),
                  KX=W(1 - math.exp(-2 * math.pi * 800 / 96000)), HBO=len(names),
                  TG1=W(0.5), TG2=W(0.5), TG3=W(0.5), D1=W(0.5), D2=W(0.5), D3=W(0.5),
                  G1=DEFAULTS[5] << 16, G2=DEFAULTS[5] << 16, G3=DEFAULTS[6] << 16,
                  GT1=DEFAULTS[5] << 16, GT2=DEFAULTS[5] << 16)
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Speed", 2, at["TGH"], routine=lambda bd: bd.put(words((at["TGH"], look_up(horn)), (at["TGD"], look_up(drum))))),
                Param("Rate", 127, at["RATE"], rate),
                Param("Accel", 127, at["ACC"], routine=lambda bd: bd.put(words((at["ACC"], look_up(accel))))),
                Param("Doppler", 127, at["AH"], routine=lambda bd: bd.put(words(
                    (at["AH"], look_up(swing_h)), (at["AD"], look_up(swing_d))))),
                Param("Tremolo", 127, at["TB"], routine=lambda bd: bd.put(words(
                    (at["TB"], look_up(trem_b)), (at["TA"], look_up(trem_a)),
                    (at["TBD"], look_up(trem_bd)), (at["TAD"], look_up(trem_ad))))),
                Param("Horn", 127, at["LH"], frac), Param("Drum", 127, at["LD"], frac)])
