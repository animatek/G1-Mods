"""lpg: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lpg.asm")

# The knob laws, worked out on the 68k when a knob moves; the DSP code only multiplies.
# n = 128 - value in all of them.
KSHORT = lambda v: ((((128 - v) ** 4) >> 13) * 41943 >> 14) + 84      # 0.01 (n / 128)^4 + 0.00001
DAMP = lambda v: 2 * (((128 - v) ** 2 * 39322 >> 8) + 41943)           # q = 0.6 (n / 128)^2 + 0.01
FULL = lambda v: (v << 16) + (v << 9) + (v << 2)                       # value / 127: 127 is 1

fr = lambda x: round(x * 2 ** 23)
# the X words, in lpg.asm's order (its list says what each is)
NAMES = ("TJ HELD CNT C V V4 VS PING PLO N73 K25 KSTR KR KS NWORDS ND0 PHI ND1 LEVEL FMIN FMAX ND2 ONEV ND3 "
         "K75 VCA ONEG ONEB KB1 KB0 F BP LP Q STR THIRD BL GAIN LEVELK").split()
CONSTANTS = dict(
    ONEV=0x7FFFFF, ONEG=0x7FFFFF, ONEB=0x7FFFFF,
    PHI=fr(0.1), PLO=fr(0.05),      # the ping fires above the one and is armed again below the other
    N73=74,                         # 3 ms of turns (a turn is four samples), and one: the count ends at 1
    K25=fr(0.25),                   # the ping's strike
    KSTR=fr(0.1985),                # a rising gate's strike a sample: 0.2 of the step, as the step is over four samples
    KR=fr(1 - 0.995 ** 4),          # the vactrol's rise: four samples of 0.005
    FMIN=fr(0.002), FMAX=fr(0.4),   # the cutoff's factor: about 30 Hz at the bottom; the most the filter takes
    THIRD=fr(1 / 3), K75=fr(0.75),
    KB1=fr(0.0064), KB0=fr(0.0016), # the top that passes by: (t^2 + (1 - t^2) h) h^3 with h = 0.2
)


def distances(jump, labels):
    """How far each label is, in words, from the jump that goes to it (lpg.asm's labels)."""
    place, n = {}, 0
    for line in open(ASM):
        c = line.split(";")[0].strip()
        if c.endswith(":"):
            place[c[:-1]] = n
        elif c:
            n += 1
    return [place[l] - place[jump] for l in labels]


def build(b, new_type):
    """LPG: a vactrol low pass gate. In, Ping and CV, Out; Decay, Level, VCA, Ring, Ping."""
    kshort = ("707f 9082 5280 c0c0 c0c0"      # moveq #127,d0 / sub.l d2,d0 / addq.l #1,d0 / mulu.w d0,d0 / mulu.w d0,d0: n^4
              " 720d e2a8 c0fc a3d7"          # moveq #13,d1 / lsr.l d1,d0 / mulu.w #41943,d0
              " 720e e2a8 7254 d081")         # moveq #14,d1 / lsr.l d1,d0 / moveq #84,d1 / add.l d1,d0
    damp = ("707f 9082 5280 c0c0"             # n^2
            " c0fc 999a e088"                 # mulu.w #39322,d0 / lsr.l #8,d0
            " 0680 0000 a3d7"                 # addi.l #41943,d0
            " d080")                          # add.l d0,d0: q, not q / 2
    full = ("2002 7210 e3a0"                  # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0
            " 2202 e581 d081 ef81 d081")      # move.l d2,d1 / asl.l #2,d1 / add.l d1,d0 / asl.l #7,d1 / add.l d1,d0
    turns = distances("jumpt", [f"t{k}" for k in range(4)])
    at = {n: i for i, n in enumerate(NAMES)}
    values = dict(CONSTANTS, TJ=turns[0], KS=KSHORT(80), LEVEL=FULL(0), LEVELK=FULL(0), VCA=FULL(127), Q=DAMP(48), PING=FULL(64),
                  F=CONSTANTS["FMIN"], BL=fr(0.008), NWORDS=len(NAMES))
    values.update({f"ND{k}": turns[(k + 1) % 4] for k in range(4)})
    x = [0] * len(NAMES)
    for name, v in values.items():
        x[at[name]] = v
    audio_type(b, new_type, ASM, tuple(x),
               [Param("Decay", 127, at["KS"], kshort), Param("Level", 127, at["LEVELK"], full),
                Param("VCA", 127, at["VCA"], full), Param("Ring", 127, at["Q"], damp),
                Param("Ping", 127, at["PING"], full)], led=1)
