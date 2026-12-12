"""organ: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type, audio_write, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "organ.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
BAR = [0, 2920, 4125, 5827, 8231, 11627, 16423, 23198, 32767]     # a drawbar's 0..8 as a level, 3 dB a step
C_A, C_B = 50 / 128, 58 / 128      # a full drawbar's two levels: a sine of 0.126 by (0.775 + 0.9 |q|) 4
ROUNDS = 24000 / 18                # the slow jobs' rounds a second
PERC = [0, 24000 / 32768, 12000 / 32768]           # the percussion's level, of a full drawbar's: none, normal, soft
# Perc: off, 2nd, 3rd, 2nd soft, 3rd soft, 2nd slow, 3rd slow: (level on the 4', on the 2 2/3', seconds)
MODES = [(0, 0, 0.15), (1, 0, 0.15), (0, 1, 0.15), (2, 0, 0.15), (0, 2, 0.15), (1, 0, 0.6), (0, 1, 0.6)]
DEFAULTS = (8, 8, 8, 0, 0, 0, 0, 0, 0, 1, 40, 64, 64, 100)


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
    """Organ: a tonewheel organ's voice. Master and Gate in, Out; nine drawbars, Perc, Click, Pitch, Fine,
    Level. The knobs' laws are worked out here: a drawbar's two levels (a table of nine each), the
    percussion's levels and decay by its seven kinds, Pitch's ratio and Fine's as a slave oscillator's."""
    table = lambda values: b.put_once(b"".join(W(v).to_bytes(4, "big") for v in values))
    look_up = lambda at: f"41f9 {at:08x} 2030 3c00"     # lea table,a0 / move.l (a0,d3.l*4),d0
    bar_a = table(C_A * v / 32767 for v in BAR)
    bar_b = table(C_B * v / 32767 for v in BAR)
    perc = {(w, k): table((C_A if w == "A" else C_B) * PERC[m[k - 3]] for m in MODES) for w in "AB" for k in (3, 4)}
    decay = table(1 / (m[2] * ROUNDS) for m in MODES)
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
    # the click: its noise is about 0.41 rms, Felucca's 0.28 by 0.7 at the knob's top, of a full drawbar's 0.126
    click = f"2002 c0fc {round(0.0602 / 127 * 2 ** 23):04x}"          # move.l d2,d0 / mulu.w #,d0
    # the X words by name, in organ.asm's order (its header)
    names = ("PH INC6 PHA6 GB6 GA6 INC7 PHA7 GB7 GA7 INC8 PHA8 GB8 GA8 INC0 PHA0 GB0 GA0 INC1 PHA1 GB1 GA1 INC2 "
             "PHA2 GB2 GA2 INC3 PHA3 GB3 GA3 INC4 PHA4 GB4 GA4 INC5 PHA5 GB5 GA5 VAL JN NOTE8 PR FINE EDGE PENV "
             "PDEC CLKE CLK BB3 BA3 BB4 BA4 PB3 PA3 PB4 PA4 NWORDS CLCG NS CLKG SA SB SC GT AMP LEVEL").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names)
    values = dict(JN=1 << 16, PR=0x010000, FINE=0x400000, NWORDS=len(names), CLCG=0x0343FD, NS=1,
                  NOTE8=W(8 * 329.63 / 96000), PDEC=W(1 / (MODES[DEFAULTS[9]][2] * ROUNDS)),
                  CLK=DEFAULTS[10] * round(0.0602 / 127 * 2 ** 23), LEVEL=DEFAULTS[13] << 16)
    for k in range(9):
        # the wheels stand anywhere: each partial's phase starts at its own place
        values[f"PHA{k}"] = (k * 0x9E3779B9 >> 8) & 0xFFFFFF
        for w, c in (("A", C_A), ("B", C_B)):
            values[(f"B{w}{k}" if k in (3, 4) else f"G{w}{k}")] = W(c * BAR[DEFAULTS[k]] / 32767)
    for k in (3, 4):
        for w, c in (("A", C_A), ("B", C_B)):
            values[f"P{w}{k}"] = W(c * PERC[MODES[DEFAULTS[9]][k - 3]])
    for n, v in values.items():
        x_init[at[n]] = v

    def bar(k):
        a, b_ = (f"BA{k}", f"BB{k}") if k in (3, 4) else (f"GA{k}", f"GB{k}")
        return lambda bd: bd.put(words((at[a], look_up(bar_a)), (at[b_], look_up(bar_b))))
    feet = ("16'", "5 1/3'", "8'", "4'", "2 2/3'", "2'", "1 3/5'", "1 1/3'", "1'")
    audio_type(b, new_type, ASM, x_init,
               [Param(feet[k], 8, at[f"GA{k}"], routine=bar(k)) for k in range(9)]
               + [Param("Perc", 6, at["PDEC"], routine=lambda bd: bd.put(words(
                      (at["PA3"], look_up(perc["A", 3])), (at["PB3"], look_up(perc["B", 3])),
                      (at["PA4"], look_up(perc["A", 4])), (at["PB4"], look_up(perc["B", 4])),
                      (at["PDEC"], look_up(decay))))),
                  Param("Click", 127, at["CLK"], click), Param("Pitch", 127, at["PR"], ratio),
                  Param("Fine", 127, at["FINE"], cents), Param("Level", 127, at["LEVEL"], frac)],
               masters=(0,), led=62)
