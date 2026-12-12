"""snare9: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snare9.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
# what the DSP works out by polynomials (snare9.asm's header and its slow jobs), fitted over their ranges:
SHAPE = (-0.000085, 0.189451, 0.026860, -0.339980, -0.285363)      # 2 t / (1 + |t|) / 16 in t / 2, from -0.85 to 0.35
TWO_TO_MINUS = (-0.675662, 0.178226)                               # 2^-x - 1 = x (a1 + a2 x), x from 0 to 1
SNAP_UP, SNAP_DOWN = (0.399225, 0.098171), (-0.400508, 0.068518)   # 2^(7 s / 12) - 1 and 2^(-7 s / 12) - 1
DRUM_LP = (1.176154, -0.672487, 0.201331)                          # 1 - exp(-1.1781 z) = z (p1 + p2 z + p3 z^2), z = 2 F
NOISE_HP = (3.904313, -7.308667, 7.705912, -3.653125)              # 1 - exp(-3.92699 z)
NOISE_G = (0.7864447, 0.5837548, 1.1140359)                        # tan(pi v / 2) / 2 = v (a0 + a1 v^2 + a2 v^4)


def hz(v):
    """Tune: half a semitone a step from E0 (20.6 Hz), as Kick8's; 127 is 807 Hz."""
    return 20.6017 * 2 ** (v / 24)


def table(b, f):
    """A law as 128 words, one a value, kept where the build keeps what is only read (once, if another
    module has the same law: Kick8's Tune)."""
    return b.put_once(b"".join(W(min(f(v), 1 - 2 ** -23)).to_bytes(4, "big") for v in range(128)))


def words(*pairs):
    """A parameter's routine that writes several X words: each pair is (X word, 68k that leaves the word in
    d0 from the value in d3)."""
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "262f 0018",          # move.l (24,sp),d3     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                *[part for x_word, code in pairs for part in (code, audio_write(x_word))],
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")


def look_up(at):
    return f"41f9 {at:08x} 2030 3c00"     # lea table,a0 / move.l (a0,d3.l*4),d0


def build(b, new_type):
    """Snare9: a snare drum of the TR-909's kind (Plaits' synthetic snare drum). Trig, Accent and Pitch in,
    Out; Tune, Decay, Snappy, Punch, Accent, Level. Tables worked out here: the frequency (Hz / 3000), the two
    envelopes' decays a model step, the square root for Snappy's two levels (read from both ends), the noise
    filter's r. Decay also writes the noise envelope's hold, 40 to 70 ms, in model steps."""
    f0 = table(b, lambda v: hz(v) / 3000)
    curve = lambda v: v / 127 * (1 + v / 127 * (v / 127 - 1))        # Plaits' own curve for the drum
    drum = table(b, lambda v: 2 / (0.015 * 48000) * 2 ** (-curve(v) * 6))
    noise = table(b, lambda v: 2 / (0.01 * 48000) * 2 ** (-v / 127 * 5))
    root = table(b, lambda v: math.sqrt(v / 127))
    r = table(b, lambda v: 1 / (0.5 + 2 * v / 127) / 2)
    hold = "2003 c0fc 016b ec88 0680 000003c0"        # move.l d3,d0 / mulu.w #363,d0 / lsr.l #6,d0 / addi.l #960,d0
    other_end = f"707f 9083 41f9 {root:08x} 2030 0c00"   # moveq #127,d0 / sub.l d3,d0 / lea table,a0 / move.l (a0,d0.l*4),d0
    frac = "2002 7210 e3a0"               # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    frac3 = "2003 7210 e3a0"              # the same from d3
    accent = f"2002 c0fc {round(0.4 / 127 * 2 ** 23):04x}"                  # move.l d2,d0 / mulu.w #,d0
    # the X words by name, in snare9.asm's order (its header): each turn's words as its pointer meets them
    names = ("PH ONE H CHB FMK SNK HOLD RQ SDCE SAMP DDCE DAMP FMD FMV FMA SF0 RT WS U0 C047 U1 HC C065 K4 K3 K2 "
             "K1 K0 DSW C065B L4 L3 L2 L1 L0 C06 C0116 DL CD DLP CLCG NS N1 RGQ N2 HN GNH CH HLP C0180 SL LEVEL "
             "OUTV GATE JOB C16 MASK KC3 KC2 KC1 KC0 F0 FMAX PA2 PA1 DDC PB2 PB1 PC2 PC1 SDC PD3 PD2 PD1 PQ4 PQ3 "
             "PQ2 PQ1 C01 C180 C875 NG2 NG1 NG0").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names)
    values = dict(
        F0=W(hz(75) / 3000), SF0=W(hz(75) / 3000), NS=1, ONE=0x7FFFFF, WS=0x7FFFFF, CHB=W(0.6), CLCG=0x0343FD,
        FMD=W(2 / (0.007 * 48000)), C047=W(0.47), C065=W(0.65), C065B=W(0.65), C06=W(0.6), C0116=W(0.1 / 16),
        C0180=W(0.1 / 8), C01=W(0.1), C180=W(1 / 80), C875=W(8.75 / 16),
        K4=W(SHAPE[4]), K3=W(SHAPE[3]), K2=W(SHAPE[2]), K1=W(SHAPE[1]), K0=W(SHAPE[0]),
        L4=W(SHAPE[4]), L3=W(SHAPE[3]), L2=W(SHAPE[2]), L1=W(SHAPE[1]), L0=W(SHAPE[0]),
        PA2=W(TWO_TO_MINUS[1]), PA1=W(TWO_TO_MINUS[0]), PB2=W(SNAP_UP[1]), PB1=W(SNAP_UP[0]),
        PC2=W(SNAP_DOWN[1]), PC1=W(SNAP_DOWN[0]),
        PD3=W(DRUM_LP[2] / 2), PD2=W(DRUM_LP[1] / 2), PD1=W(DRUM_LP[0] / 2),
        PQ4=W(NOISE_HP[3] / 8), PQ3=W(NOISE_HP[2] / 8), PQ2=W(NOISE_HP[1] / 8), PQ1=W(NOISE_HP[0] / 8),
        NG2=W(NOISE_G[2] / 2), NG1=W(NOISE_G[1] / 2), NG0=W(NOISE_G[0] / 2),
        C16=W(1 / 6), MASK=0x00FFFF,
        KC3=W(0.0786469 / 2), KC2=W(0.2261745 / 2), KC1=W(0.6951786 / 2), KC0=W(0.5),      # 2^f / 2 as a cubic
        FMAX=W(0.28))
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Tune", 127, at["F0"], f"41f9 {f0:08x} 2030 2c00"),      # lea table,a0 / move.l (a0,d2.l*4),d0
                Param("Decay", 127, at["DDC"], routine=lambda b: b.put(words((at["DDC"], look_up(drum)), (at["SDC"], look_up(noise)),
                                                                             (at["HOLD"], hold)))),
                Param("Snappy", 127, at["SNK"], routine=lambda b: b.put(words((at["SNK"], frac3), (at["SL"], look_up(root)),
                                                                              (at["DL"], other_end), (at["RQ"], look_up(r))))),
                Param("Punch", 127, at["FMK"], frac),
                Param("Accent", 127, at["H"], accent), Param("Level", 127, at["LEVEL"], frac)], led=53)
