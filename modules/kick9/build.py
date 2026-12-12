"""kick9: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kick9.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
two = lambda c: 1 - (1 - c) ** 2                   # Plaits' one-pole a sample at 48 kHz, a step at 24 kHz
G5 = math.tan(math.pi * 5000 / 24000)              # the click's low-pass: 5 kHz, q 2


def hz(v):
    """Tune: half a semitone a step from E0 (20.6 Hz), as Kick8's; 127 is 807 Hz."""
    return 20.6017 * 2 ** (v / 24)


def table(b, f):
    """A law as 128 words, one a value, kept where the build keeps what is only read (once, if another
    module has the same law: Kick8's Tune and Tone)."""
    return b.put_once(b"".join(W(f(v)).to_bytes(4, "big") for v in range(128)))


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
    """Kick9: a bass drum of the TR-909's kind (Plaits' synthetic bass drum). Trig, Accent and Pitch in, Out;
    Tune, Decay, Tone, Punch, Bend, Dirt, Accent, Level. The knobs' laws are worked out here: the frequency
    (Hz / 3000), the body envelope's and the FM envelope's decay a model step, the tone filter's
    2^(9 t) / 512. The Pitch input's 2^octaves is the DSP's."""
    f0 = table(b, lambda v: hz(v) / 3000)
    body = table(b, lambda v: 2 / (0.02 * 48000) * 2 ** (-(v / 127) ** 2 * 5))
    fm = table(b, lambda v: 2 / (0.008 * (1 + (v / 127) ** 2 * 4) * 48000))
    tone = table(b, lambda v: min(1 - 2 ** -23, 2 ** (v / 127 * 9) / 512))
    frac = "2002 7210 e3a0"               # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    frac3 = "2003 7210 e3a0"              # the same from d3
    scaled = lambda k: f"2002 c0fc {round(k / 127 * 2 ** 23):04x}"          # move.l d2,d0 / mulu.w #,d0: value / 127 * k
    # the X words by name, in kick9.asm's order (its header): each turn's words as its pointer meets them
    names = ("PH ONE H CHB CCDN CENV FMLP CCHP CHP S1 RGH5 S2 H5 G5 CLK FW FDC FM FMA SF0 TF TL LEVEL OUTV GATE "
             "C16 MASK KC3 KC2 KC1 KC0 F0 FMAX TT DIRT CLCG NS CNG CNLP AN CPN PN DIRTE P SC SB SA BODY TONE MIX4 "
             "CENV2 BELP TELP C03 C0075 VCA4 BW BDC BENV CTRD TENV CCUP CLP").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names)
    values = dict(
        F0=W(hz(36) / 3000), SF0=W(hz(36) / 3000), NS=1, ONE=0x7FFFFF, CHB=W(0.6), CLCG=0x0343FD,
        CNG=W(math.sqrt(0.5) / 2), CNLP=W(two(0.05)), CPN=W(two(0.002)), CENV=W(two(0.1)), CENV2=W(two(0.1)),
        CCHP=W(two(0.04)), CCUP=W(two(0.5)), CCDN=W(two(0.1)), CTRD=W(2 / (0.005 * 48000)),
        SA=W(1.5706 / 2), SB=W(-0.6432 / 2), SC=W(0.0727 / 2),              # sin(pi t / 2) = t (a + b t^2 + c t^4)
        RGH5=W((0.5 + G5) / 2), H5=W(1 / (1 + 0.5 * G5 + G5 * G5)), G5=W(G5), C03=W(0.3), C0075=W(0.075),
        C16=W(1 / 6), MASK=0x00FFFF,
        KC3=W(0.0786469 / 2), KC2=W(0.2261745 / 2), KC1=W(0.6951786 / 2), KC0=W(0.5),      # 2^f / 2 as a cubic
        FMAX=W(0.28))
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Tune", 127, at["F0"], f"41f9 {f0:08x} 2030 2c00"),      # lea table,a0 / move.l (a0,d2.l*4),d0
                Param("Decay", 127, at["BDC"], f"41f9 {body:08x} 2030 2c00"),
                Param("Tone", 127, at["TT"], routine=lambda b: b.put(words((at["TT"], look_up(tone)), (at["TONE"], frac3)))),
                Param("Punch", 127, at["FMA"], scaled(3.5 / 4)),
                Param("Bend", 127, at["FDC"], f"41f9 {fm:08x} 2030 2c00"),
                Param("Dirt", 127, at["DIRT"], frac),
                Param("Accent", 127, at["H"], scaled(0.4)), Param("Level", 127, at["LEVEL"], frac)], led=24)
