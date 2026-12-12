"""snare8: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snare8.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
# the noise filter's coefficients as polynomials in v = 4 F (at most 0.6): g / 2 = v (a0 + a1 v^2 + a2 v^4),
# (r + g) / 4 and h cubics, fitted to g = tan(pi v / 2), r = 1 / (1 + 0.375 v), h = 1 / (1 + r g + g^2)
NG = (0.7864447, 0.5837548, 1.1140359)
NR = (0.2482561, 0.3509674, -0.2895991, 0.8824536)
NH = (0.9997471, -1.5673361, 0.6412232, -0.1941939)


def hz(v):
    """Tune: half a semitone a step from E0 (20.6 Hz), as Kick8's; 127 is 807 Hz."""
    return 20.6017 * 2 ** (v / 24)


def table(b, f):
    """A law as 128 words, one a value, kept where the build keeps what is only read (once, if another
    module has the same law: Kick8's Tune)."""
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
    """Snare8: a snare drum after the TR-808's circuit (Plaits' model, its first two modes). Trig, Accent and
    Pitch in, Out; Tune, Decay, Tone, Snappy, Accent, Level. Tune and Decay are tables worked out here: the
    frequency (Hz / 3000), the modes' q / 2^18 and the noise envelope's decay a model step. Tone and Snappy
    go to the DSP as they are (a fraction), which works out the modes' gains and the pulse's leak itself."""
    f0 = table(b, lambda v: hz(v) / 3000)
    decay = lambda v: v / 127 * (1 + v / 127 * (v / 127 - 1))        # Plaits' own curve for the modes
    q = table(b, lambda v: min(1 - 2 ** -23, 2000 * 2 ** (decay(v) * 7) / 2 ** 18))
    ned = table(b, lambda v: 0.0034 * 2 ** (-v / 127 * 55 / 12))
    height = f"2002 c0fc {round(4.9 / 16 / 127 * 2 ** 23):04x}"              # move.l d2,d0 / mulu.w #,d0
    frac = "2002 7210 e3a0"               # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    frac3 = "2003 7210 e3a0"              # the same from d3
    noise = f"2003 c0fc {round(2 * 0.77 / 4 / 128 * 2 ** 23):04x}"           # move.l d3,d0 / mulu.w #,d0: Snappy * 0.385
    # the X words by name, in snare8.asm's order (its header): each turn's words as its pointer meets them
    names = ("PH HT CPD SF0 H CHB ONE GATE EXC1 S11 RGH1 S21 T1 G1 GA1 GA0 XS CLCG NS NEDC ENV SNG NZ PR PULSE CPF "
             "PLP C006 C026 EXC0 S10 RGH0 S20 T0 G0 LEAKW V0 C916 C27 N1 RGQ N2 HN GNH SN LEVEL OUTV PI4 QS C212 "
             "PI4B C212B PEND JOB C16 MASK KC3 KC2 KC1 KC0 F0 FMAX TONE CGB CGA CGC C06 NG2 NG1 NG0 NR3 NR2 NR1 "
             "NR0 NH3 NH2 NH1 NH0").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names)
    values = dict(
        F0=W(hz(75) / 3000), SF0=W(hz(75) / 3000), HT=W(5.1 / 16), NS=1,
        ONE=0x7FFFFF, CHB=W(5.1 / 16),          # a plain strike's height
        CPD=W(1 - 1.9 / 2.9), CPF=W(6 / 7),     # Plaits' pulse constants (a sample at 48 kHz) as areas at 24 kHz
        C006=W(0.006), C026=W(0.026), C916=W(9 / 16), C27=W(27 / 256), CLCG=0x0343FD,
        PI4=W(math.pi / 4), PI4B=W(math.pi / 4), C212=W(2 ** -12), C212B=W(2 ** -12),
        C16=W(1 / 6), MASK=0x00FFFF,
        KC3=W(0.0786469 / 2), KC2=W(0.2261745 / 2), KC1=W(0.6951786 / 2), KC0=W(0.5),      # 2^f / 2 as a cubic
        FMAX=W(0.28), CGB=W(4.5 / 8), CGA=W(1.5 / 8), CGC=W(0.15 / 8), C06=W(0.6),
        NG2=W(NG[2] / 2), NG1=W(NG[1] / 2), NG0=W(NG[0] / 2),
        NR3=W(NR[3]), NR2=W(NR[2]), NR1=W(NR[1]), NR0=W(NR[0]),
        NH3=W(NH[3] / 2), NH2=W(NH[2] / 2), NH1=W(NH[1] / 2), NH0=W(NH[0] / 2))
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Tune", 127, at["F0"], f"41f9 {f0:08x} 2030 2c00"),      # lea table,a0 / move.l (a0,d2.l*4),d0
                Param("Decay", 127, at["QS"], routine=lambda b: b.put(two_words((at["QS"], look_up(q)), (at["NEDC"], look_up(ned))))),
                Param("Tone", 127, at["TONE"], frac),
                Param("Snappy", 127, at["SN"], routine=lambda b: b.put(two_words((at["SN"], frac3), (at["SNG"], noise)))),
                Param("Accent", 127, at["H"], height), Param("Level", 127, at["LEVEL"], frac)], led=7)
