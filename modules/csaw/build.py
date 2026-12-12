"""csaw: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

from g1rom import Param, audio_type

ASM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "csaw.asm")

# the X words, in csaw.asm's order (its list says what each is)
NAMES = ("TJ NINC NEND K1 SHN MI QUART NWORDS ND0 PITCH FINE WIDTH K60 K3 HALF ND1 NOTCH QUARTA CLEAN ONEB "
         "ND2 QUARTB INC PH ONE END MS K2 S4 K75 LEVEL4").split()
CONSTANTS = dict(
    ONE=0x800000, ONEB=0x7FFFFF,                    # ONE is -1: u - (-1) is u + 1 exactly
    HALF=0x400000,                                  # 1/2: a quarter of the period
    QUART=0x200000, QUARTA=0x200000, QUARTB=0x200000,
    K60=0x780000, K3=0x060000,                      # 60/64 and 3/64: the notch is 3 + 60 w samples
    K75=0x600000,                                   # 0.75
)


def distances(jump, labels):
    """How far each label is, in words, from the jump that goes to it (csaw.asm's labels)."""
    place, n = {}, 0
    for line in open(ASM):
        c = line.split(";")[0].strip()
        if c.endswith(":"):
            place[c[:-1]] = n
        elif c:
            n += 1
    return [place[l] - place[jump] for l in labels]


def build(b, new_type):
    """CSaw: a sawtooth with a notch after each wrap and an overdrive, a slave oscillator. Master
    and two CVs in, Out; Pitch, Fine, Width, Notch, Level, Clean. Pitch's and Fine's laws are
    worked out on the 68k when a knob moves, as the TZFM's are: the DSP code only multiplies."""
    # Pitch: the ratio 2^((v - 64) / 12) as 8.16. The semitones split into octaves and a rest
    # 0..11 (a division rounded down), the rest looked up, the octaves a shift.
    table = b.put(b"".join(round(2 ** (k / 12) * 65536).to_bytes(4, "big") for k in range(12)))
    ratio = ("2002 4880 48c0 7240 9081"       # move.l d2,d0 / ext.w d0 / ext.l d0 / moveq #64,d1 / sub.l d1,d0
             " 81fc 000c"                     # divs.w #12,d0        the octaves; the rest in the high word
             " 2200 4841 4a41 6c06"           # move.l d0,d1 / swap d1 / tst.w d1 / bge.s
             " 5340 0641 000c"                # subq.w #1,d0 / addi.w #12,d1       rounded down
             " 0281 0000 000f"                # andi.l #$F,d1
             f" 41f9 {table:08x} 2230 1400"   # lea table,a0 / move.l (a0,d1.w*4),d1
             " 4a40 6c06 4440 e0a9 6002"      # tst.w d0 / bge.s / neg.w d0 / lsr.l d0,d1 / bra.s
             " e1a9 2001")                    # lsl.l d0,d1 / move.l d1,d0
    # Fine: 2^((v - 64) / 1200) / 2 as a fraction, by its quadratic (within 0.2 cent)
    cents = ("2002 4880 48c0 7240 9081"       # d0 = v - 64
             " 2200 c3c0 c3fc 00b3 e089"      # move.l d0,d1 / muls.w d0,d1 / muls.w #179,d1 / lsr.l #8,d1
             " c1fc 0977"                     # muls.w #2423,d0
             " d081 0680 0040 0000")          # add.l d1,d0 / addi.l #$400000,d0
    frac = "2002 7210 e3a0"                   # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    quarter = "2002 720e e3a0"                # move.l d2,d0 / moveq #14,d1 / asl.l d1,d0: a quarter of that
    turns = distances("jumpt", [f"t{k}" for k in range(3)])
    at = {n: i for i, n in enumerate(NAMES)}
    values = dict(CONSTANTS, TJ=turns[0], PITCH=0x010000, FINE=0x400000, WIDTH=30 << 16, NOTCH=64 << 16,
                  LEVEL4=100 << 14, CLEAN=127 << 16, MI=0x400000, NWORDS=len(NAMES))
    values.update({f"ND{k}": turns[(k + 1) % 3] for k in range(3)})
    x = [0] * len(NAMES)
    for name, v in values.items():
        x[at[name]] = v
    audio_type(b, new_type, ASM, tuple(x),
               [Param("Pitch", 127, at["PITCH"], ratio), Param("Fine", 127, at["FINE"], cents),
                Param("Width", 127, at["WIDTH"], frac), Param("Notch", 127, at["NOTCH"], frac),
                Param("Level", 127, at["LEVEL4"], quarter), Param("Clean", 127, at["CLEAN"], frac)],
               masters=(0,))
