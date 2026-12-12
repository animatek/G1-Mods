"""kick8: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kick8.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word


def hz(v):
    """Tune: half a semitone a step from E0 (20.6 Hz); 127 is 807 Hz."""
    return 20.6017 * 2 ** (v / 24)


def table(b, f):
    """A law as 128 words, one a value, kept where the build keeps what is only read (once, if another
    module has the same law: Snare8's Tune)."""
    return b.put_once(b"".join(W(f(v)).to_bytes(4, "big") for v in range(128)))


def two_words(first, second):
    """A parameter's routine that writes two X words: `first` and `second` are (X word, 68k that leaves the
    word in d0 from the value in d3)."""
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "262f 0018",          # move.l (24,sp),d3     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                first[1], audio_write(first[0]),
                second[1], audio_write(second[0]),
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")


def look_up(at):
    return f"41f9 {at:08x} 2030 3c00"     # lea table,a0 / move.l (a0,d3.l*4),d0


def build(b, new_type):
    """Kick8: a bass drum after the TR-808's circuit (Plaits' model). Trig, Accent and Pitch in, Out; Tune,
    Decay, Tone, Punch, Bend, Accent, Level. The knobs' laws are worked out on the 68k: the DSP code gets
    the frequency (Hz / 3000), the resonator's q / 2^18, the tone filter's 2^(9 t) / 512 and the pulse's
    leak and height. The Pitch input's 2^octaves is the DSP's: a cubic and a shift."""
    f0 = table(b, lambda v: hz(v) / 3000)
    q = table(b, lambda v: 1500 * 2 ** (v / 127 * 80 / 12) / 2 ** 18)
    tone = table(b, lambda v: min(1 - 2 ** -23, 2 ** (v / 127 * 9) / 512))
    # the pulse's leak, 0.08 (t + 0.25); what a full accent adds to the pulse's height: a plain strike is the
    # model's accent 0.3, (3 + 2.1) / 16, and the knob's whole range the other 0.7, 4.9 / 16
    leak = f"2003 c0fc {round(0.08 / 127 * 2 ** 23):04x} 0680 {W(0.02):08x}"      # move.l d3,d0 / mulu.w #,d0 / addi.l #,d0
    height = f"2002 c0fc {round(4.9 / 16 / 127 * 2 ** 23):04x}"              # move.l d2,d0 / mulu.w #,d0
    frac = "2002 7210 e3a0"               # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    # the X words by name, in kick8.asm's order (its header): each turn's words as its pointer meets them
    names = ("PH PR PULSE CPF PLP C044 FR CPF2 FLP C174 AFM C0716 C1284 SFM TT LEAK TL LEVEL OUTV GATE C16 LO HI "
             "MASK KC3 KC2 KC1 KC0 F0 FMAX SM SF0 PI4 QS C212 S1 S2 SPULSE C02 RT CK SBP LPW HT CPD C07 RT0 CRT "
             "NFM ONE H CHB").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names)
    values = dict(
        F0=W(hz(36) / 3000), HT=W(5.1 / 16), SF0=W(hz(36) / 3000),
        NFM=144,                                # 6 ms at 24 kHz
        ONE=0x7FFFFF, CHB=W(5.1 / 16),          # a plain strike's height
        CPD=W(1 / 4.8), CPF=W(1 / 2.4), CPF2=W(1 / 2.4), CRT=W(1 / 1200),
        C044=W(0.044), C07=W(0.7), C0716=W(0.7 / 16), C1284=W(1.28 / 4), C02=W(0.2),
        C174=W(1.7 / 4 * 0x7FFFFF / 0x7F0000),  # the FM pulse is 127/128 in the code
        C212=W(2 ** -12), PI4=W(math.pi / 4),
        CK=W(math.pi / 500 * 32 * 1.2),         # the strike into the resonator, and the level a quarter of the rate loses
        C16=W(1 / 6), LO=(-5 << 16) & 0xFFFFFF, HI=(6 << 16) - 1, MASK=0x00FFFF,
        KC3=W(0.0786469 / 2), KC2=W(0.2261745 / 2), KC1=W(0.6951786 / 2), KC0=W(0.5),      # 2^f / 2 as a cubic
        FMAX=W(0.28), RT0=W(-0.8 / 16))
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Tune", 127, at["F0"], f"41f9 {f0:08x} 2030 2c00"),      # lea table,a0 / move.l (a0,d2.l*4),d0
                Param("Decay", 127, at["QS"], f"41f9 {q:08x} 2030 2c00"),     # lea table,a0 / move.l (a0,d2.l*4),d0
                Param("Tone", 127, at["TT"], routine=lambda b: b.put(two_words((at["TT"], look_up(tone)), (at["LEAK"], leak)))),
                Param("Punch", 127, at["AFM"], frac), Param("Bend", 127, at["SFM"], frac),
                Param("Accent", 127, at["H"], height), Param("Level", 127, at["LEVEL"], frac)], led=19)
