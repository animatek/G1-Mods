"""lucy: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, control_type, m68k

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lucy.asm")
W = lambda v: min(round(v * 2 ** 23), 0x7FFFFF) & 0xFFFFFF       # a fraction as a 24-bit word
# Rate: the lane's steps a beat, as 48 times it (a whole number, so lanes' steps are whole multiples of one
# another's and they never drift apart), and what the knob shows: the steps against sixteenths (x1 = a step a
# sixteenth, as a step sequencer counts; until 2026-12-16 x1 was a step a beat, the same rates named 4x higher)
RATES = [("/64", 3), ("/48", 4), ("/32", 6), ("/24", 8), ("/16", 12), ("/12", 16), ("/8", 24), ("/6", 32), ("/4", 48),
         ("3:8", 72), ("/2", 96), ("3:4", 144), ("x1", 192), ("3:2", 288), ("x2", 384), ("x3", 576), ("x4", 768),
         ("x6", 1152), ("x8", 1536), ("x12", 2304)]
PULSES = 24     # Clk's pulses a beat: the ClkGen's first output and a MIDI clock as they are
# the guess of a pulse's length the patch starts with: 64 / its ticks, for 120 beats a minute
GUESS = 64 / 500


def advance(rate, n=PULSES):
    """A pulse takes the lane's place (-1..1, a pair of steps) D = rate / (48 n) on; the DSP has D / 64 as two X
    words: rate * 2^13 / (3 n), and what is left as 24 bits more, rounded up."""
    q, r = divmod(rate << 13, 3 * n)
    return q, 0 if r == 0 else min(((r << 23) // (3 * n)) * 2 + 2, 0xFFFFFF)


# Swing, 0..63: the pair's second step starts at SP (0: half way; 0.75: seven eighths)
SWING = [v * 0.75 / 63 for v in range(64)]
VALUE = 0x27                                     # a parameter's value in use, the morph's included: +$24 + 8 a parameter, + 3
#           Rate Wave Width Phase Swing Steps Fill Rot Prob Loop     (Steps is the knob + 1)
DEFAULTS = (12, 0, 64, 0, 0, 15, 16, 0, 127, 0)
SEED = 0x1F3A5                                  # the lane's own part of a looped round's first dice
# Chaos and Glide: the logistic map, z = r z (1 - z), a step on at every step. Width is r, 3.25 (two values in
# turn) to 3.99 (chaos from about 3.57, with its islands of order: three values at 99 and 100); the word is r / 4.
CHAOS_R = lambda width: (3.25 + 0.75 * width / 128) / 4
CHAOS_START = W(0.35)                           # where the chaos is when the patch starts
NAMES = (
    "PHF PLV RHF RLV TJ PEND REND PULSES GI GMIN HH HL LOOP CLCG P FRAC NEW FIRST TACT TRND OUTW ND0 ND1 ND2 "
    "ND3 ND4 ND5 ND6 ND7 PROB TPROB LOOPK LOOPZ DH DL PHS PHI PLO SEEN SP RA RB REG STEPS FILL CNT ACC0 ACC "
    "NSC CR CZ CZP RV ACT WAVE WIDTH").split()


def shapes():
    """Wave's eight shapes as the code takes them: each one's distance, in words, from the branch that goes to it,
    and the eight turns' from theirs (lucy.asm's labels)."""
    place, n = {}, 0
    for line in open(ASM):
        c = line.split(";")[0].strip()
        if c.endswith(":"):
            place[c[:-1]] = n
        elif c:
            n += 1
    return ([place[l] - place["jumpw"] for l in ("gate", "down", "up", "tri", "sine", "rnd", "chaos", "glide")],
            [place[l] - place["jumpt"] for l in TURNS])


TURNS = ("tclock", "tstart", "tplace", "tstep", "tpattern", "tdice", "tchaos", "tshape")


def words(*pairs):
    """A parameter's routine that writes several X words (a control type's: through $10D142): each pair is
    (X word, 68k that leaves the word in d0 from the value in d3, a2 the module)."""
    write = lambda x_word: f"3f3c {x_word:04x} 2f00 2f0a 4eb9 0010d142 4fef 000a"    # move.w #,-(sp) / move.l d0,-(sp) / move.l a2,-(sp) / jsr / lea (10,sp),sp
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "262f 0018",          # move.l (24,sp),d3     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                *[part for x_word, code in pairs for part in (code, write(x_word))],
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")


def build(b, new_type):
    """Lucy: a lane off a clock. Clk and Rst in, one output; Rate, Wave, Width, Phase, Swing, Steps, Fill, Rot,
    Prob, Loop. The knobs' laws are worked out here; the three of a pattern (Steps, Fill, Rot) each write what
    the three make together (pattern, below)."""
    table = lambda values: b.put_once(b"".join(v.to_bytes(4, "big") for v in values))
    look_up = lambda at: f"41f9 {at:08x} 2030 2c00"      # lea table,a0 / move.l (a0,d2.l*4),d0
    look_up3 = lambda at: f"41f9 {at:08x} 2030 3c00"     # the same by d3, inside words()
    shape, turns = shapes()
    assert all(0 < d < 128 for d in shape), shape
    wave_law = look_up(table(shape))
    sp, ra, rb = (look_up3(table([W(f(s)) for s in SWING])) for f in
                  (lambda s: s, lambda s: 1 / (1 + s), lambda s: 1 / (4 * (1 - s))))
    dh, dl = (look_up3(table([advance(r)[i] for _, r in RATES])) for i in (0, 1))
    frac = "2002 7210 e3a0"                              # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    frac3 = "2003 7210 e3a0"                             # the same from d3, inside words()
    step = W(CHAOS_R(1)) - W(CHAOS_R(0))
    assert step < 0x10000 and W(CHAOS_R(0)) + 127 * step < 0x800000
    chaos_r = f"2003 c0fc {step:04x} 0680 {W(CHAOS_R(0)):08x}"   # move.l d3,d0 / mulu.w #,d0 / addi.l #,d0
    at = {n: i for i, n in enumerate(NAMES)}
    value = lambda p: VALUE + 8 * p                      # parameter p's value in the record

    def pattern(which):
        """The routine of one of a pattern's three knobs (which: steps, fill or rot), which writes what the three
        make together: Fill held at Steps, and where the count starts, (Rot * Fill) mod Steps; Steps' its own
        word as well. The knob turned is in d3; the other two are read from the module's record, which a value
        routine is not given: the byte at +3 of a parameter's eight, the value in use with the morph's
        included. Until 2026-12-15 it was +5, the knob's own value, which a morph leaves alone: with two of the
        three in a morph group, each routine took the other's patch value and the pattern stayed as it was
        (tests/check_morph.py, G1MODS_MORPH_ALL; NOTES.md, "Morphs on our types"). The request it is handed starts with the place (slot, section, voice, module,
        parameter; $10C49E copies it there), so the record is found from that, as the OS finds it: the slot's
        base ($110666), its section's table of modules ($11067E), the module's entry. Until 2026-12-15 it took
        the table from the caller's a4, which only the OS's loop over the voices ($10DA00) leaves there; the
        morph ($1144C4) calls it itself in two of its three ways, with other things in a4 (NOTES.md, "Morphs on our
        types")."""
        p = 0
        take = lambda name, q, d: (f"2{'024'[d]}03" if which == name                    # move.l d3,dN
                                   else f"7{'024'[d]}00 1{'024'[d]}2c {value(q):04x}")   # moveq #0,dN / move.b (q,a4),dN
        # d2 = Steps, d1 = Fill, at most Steps:  ... / addq.l #1,d2 / ... / cmp.l d2,d1 / bls.s / move.l d2,d1
        both = f"{take('steps', p + 5, 2)} 5282 {take('fill', p + 6, 1)} b282 6302 2202"
        pairs = [(at["STEPS"], "7001 d083 7210 e3a0")] if which == "steps" else []   # moveq #1,d0 / add.l d3,d0 / moveq #16,d1 / asl.l d1,d0
        pairs += [(at["FILL"], both + " 2001 4840 4240"),                             # move.l d1,d0 / swap d0 / clr.w d0
                  (at["ACC0"], f"{both} {take('rot', p + 7, 0)} c0c1 80c2 4240")]     # mulu.w d1,d0 / divu.w d2,d0 / clr.w d0
        write = lambda x_word: f"3f3c {x_word:04x} 2f00 2f0a 4eb9 0010d142 4fef 000a"
        return lambda bd: bd.put(m68k(
            "48e7 3038",              # movem.l d2-d3/a2-a4,-(sp)
            "246f 0018",              # movea.l (24,sp),a2                  the request, the place first
            "7000 1012 3f00",         # moveq #0,d0 / move.b (a2),d0 / move.w d0,-(sp): the slot
            "4eb9 00110666 548f",     # jsr $110666 / addq.l #2,sp          its base
            "7200 122a 0001 3f01",    # moveq #0,d1 / move.b (1,a2),d1 / move.w d1,-(sp): the section
            "2f00",                   # move.l d0,-(sp)
            "4eb9 0011067e 5c8f",     # jsr $11067E / addq.l #6,sp          its table of modules
            "2840",                   # movea.l d0,a4
            "7000 102a 0003",         # moveq #0,d0 / move.b (3,a2),d0     the place's module
            "2874 0c00",              # movea.l (0,a4,d0.l*4),a4            its record
            "262f 001c",              # move.l (28,sp),d3                   the value
            *[part for x_word, code in pairs for part in (code, write(x_word))],
            "4cdf 1c0c",              # movem.l (sp)+,d2-d3/a2-a4
            "4e75"))

    r, wave, width, phase, swing, steps, fill, rot, prob, loop = DEFAULTS
    s = SWING[swing]
    d = advance(RATES[r][1])
    loopk = lambda v: (v << 16) + SEED                  # Loop's first dice: its number and the lane's own
    loopz = lambda v: (loopk(v) >> 2) + 0x200000        # and its chaos: a quarter of that and a quarter
    values = dict(TJ=turns[0], **{f"ND{i}": turns[(i + 1) % len(turns)] for i in range(len(turns))},
                  RHF=1,                                 # a start when the patch starts: its Rst seen high, low before
                  HH=0x600000,                           # far into the pulse: the start waits for the clock's first
                  LOOP=loop << 16, LOOPK=loopk(loop), LOOPZ=loopz(loop), GI=W(GUESS), GMIN=16,
                  CLCG=0x0343FD, DH=d[0], DL=d[1], PHS=phase << 16, SP=W(s), RA=W(1 / (1 + s)),
                  RB=W(1 / (4 * (1 - s))), REG=0x400000, STEPS=(steps + 1) << 16, FILL=min(fill, steps + 1) << 16,
                  CNT=0x7E0000, ACC0=((rot * min(fill, steps + 1)) % (steps + 1)) << 16, PROB=prob << 16,
                  WAVE=shape[wave], WIDTH=width << 16, CR=W(CHAOS_R(0)) + width * step, CZ=CHAOS_START, CZP=CHAOS_START,
                  NSC=SEED)
    x_init = [0] * len(NAMES)
    for n, v in values.items():
        x_init[at[n]] = v
    several = lambda *pairs: (lambda bd: bd.put(words(*pairs)))
    params = [Param("Rate", len(RATES) - 1, at["DH"], routine=several((at["DH"], dh), (at["DL"], dl))),
              Param("Wave", 7, at["WAVE"], wave_law),
              Param("Width", 127, at["WIDTH"], routine=several((at["WIDTH"], frac3), (at["CR"], chaos_r))),
              Param("Phase", 127, at["PHS"], frac),
              Param("Swing", 63, at["SP"], routine=several((at["SP"], sp), (at["RA"], ra), (at["RB"], rb))),
              Param("Steps", 31, at["STEPS"], routine=pattern("steps")),
              Param("Fill", 32, at["FILL"], routine=pattern("fill")),
              Param("Rot", 31, at["ACC0"], routine=pattern("rot")),
              Param("Prob", 127, at["PROB"], frac), Param("Loop", 127, at["LOOP"], routine=several(
                  (at["LOOP"], frac3), (at["LOOPK"], frac3 + f" 0680 {SEED:08x}"),     # addi.l #SEED,d0
                  (at["LOOPZ"], frac3 + f" 0680 {SEED:08x} e480 0680 00200000")))]  # asr.l #2,d0 / addi.l #$200000,d0
    control_type(b, new_type, ASM, x_init, params, led=20)
