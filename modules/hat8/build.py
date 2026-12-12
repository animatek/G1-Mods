"""hat8: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import math
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hat8.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
RATIOS = (1.0, 1.304, 1.466, 1.787, 1.932, 2.536)  # the six oscillators' frequencies, Plaits'


def hz(v):
    """Tune: half a semitone a step from E0 (20.6 Hz), as Kick8's; the first oscillator's frequency.
    104 is 415 Hz, the 808's."""
    return 20.6017 * 2 ** (v / 24)


def table(b, f):
    """A law as 128 words, one a value, kept where the build keeps what is only read (once, if another
    module has the same law: Kick8's Tune)."""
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
    """Hat8: a hi-hat after the TR-808's circuit (Plaits' model). Trig, Accent and Open in, Out; Tune, Decay,
    Tone, Noise, Accent, Level. Everything a knob decides is worked out here: Tune's six steps a model sample
    (the first oscillator's frequency by each ratio), Tone's five filter coefficients, Decay's envelope
    coefficient. The DSP only runs the model."""
    f0 = table(b, lambda v: hz(v) / 3000)
    cutoff = lambda v: min(150 * 2 ** (v / 127 * 6), 10800) / 24000
    g = lambda v: math.tan(math.pi * cutoff(v))
    rb = lambda v: 1 / (3 + 3 * v / 127)
    gq = table(b, lambda v: g(v) / 4)
    rgb = table(b, lambda v: (rb(v) + g(v)) / 4)
    hb = table(b, lambda v: 1 / (1 + rb(v) * g(v) + g(v) ** 2))
    hh = table(b, lambda v: 1 / (1 + 2 * g(v) + g(v) ** 2))
    edc = table(b, lambda v: 0.006 * 2 ** (-7 * v / 127))
    # a step is 2 Hz ratio / 24000 of the phase's whole turn (2), which is F ratio / 4, F the table's Hz / 3000:
    # lsr.l #6,d0 / mulu.w #(ratio * 8192),d0 / lsr.l #8,d0 / lsr.l #1,d0
    step = lambda ratio: look_up(f0) + f" ec88 c0fc {round(ratio * 8192):04x} e088 e288"
    tg8 = look_up(gq) + f" e288 0680 {W(0.25):08x}"                       # lsr.l #1,d0 / addi.l #,d0: (2 + g) / 8
    frac = "2002 7210 e3a0"               # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    frac3 = "2003 7210 e3a0"              # the same from d3
    accent = f"2002 c0fc {round(0.4 / 127 * 2 ** 23):04x}"                  # move.l d2,d0 / mulu.w #,d0
    # the X words by name, in hat8.asm's order (its header): each turn's words as its pointer meets them
    names = ("PH C140 ONE H CHB DKN T1S TG8 T2S HH GQ HPO C033B INC3 PH3 INC4 PH4 INC5 PH5 CLCG NS S1 RGB S2 HB NZ "
             "LEVEL OUTV GATE EDC EDCO EDCE ENV VN V C01 Y C033 INC0 PH0 INC1 PH1 INC2 PH2 XN").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names)
    values = dict(
        NS=1, ONE=0x7FFFFF, CHB=W(0.6), C140=W(1 / 40), C01=W(0.1), C033=W(0.33 / 16), C033B=W(0.33 / 16),
        CLCG=0x0343FD, EDCO=W(0.006 * 2 ** -7), EDCE=W(0.006 * 2 ** -3.5))
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Tune", 127, at["INC0"], routine=lambda b: b.put(words(*[(at[f"INC{i}"], step(r)) for i, r in enumerate(RATIOS)]))),
                Param("Decay", 127, at["EDC"], routine=lambda b: b.put(words((at["EDC"], look_up(edc)), (at["DKN"], frac3)))),
                Param("Tone", 127, at["GQ"], routine=lambda b: b.put(words((at["GQ"], look_up(gq)), (at["RGB"], look_up(rgb)),
                                                                           (at["HB"], look_up(hb)), (at["HH"], look_up(hh)), (at["TG8"], tg8)))),
                Param("Noise", 127, at["NZ"], frac),
                Param("Accent", 127, at["H"], accent), Param("Level", 127, at["LEVEL"], frac)], led=28)
