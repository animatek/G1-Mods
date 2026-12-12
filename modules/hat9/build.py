"""hat9: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import json
import os

from g1rom import Param, audio_type

HERE = os.path.dirname(os.path.abspath(__file__))
ASM = os.path.join(HERE, "hat9.asm")
W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
TUNE_AS_IS = 86                                    # the Tune at which a recording plays at its own rate


def hz(v):
    """Tune: half a semitone a step, Kick8's law; at 86 a recording plays at its own rate."""
    return 20.6017 * 2 ** (v / 24)


def table(b, f):
    """A law as 128 words, one a value, kept where the build keeps what is only read (once, if another
    module has the same law: Kick8's Tune)."""
    return b.put_once(b"".join(W(f(v)).to_bytes(4, "big") for v in range(128)))


def bank():
    """The two recordings (make_bank.py): this folder's bank.json, or the file G1MODS_HAT9_BANK names (a bank
    of one's own, which stays out of the repository)."""
    return json.load(open(os.environ.get("G1MODS_HAT9_BANK") or os.path.join(HERE, "bank.json")))


def build(b, new_type):
    """Hat9: a closed and an open hi-hat as two-bit samples in the module's own X data, played as pulses. Trig,
    Accent and Open in, Out; Tune, Decay, Open, Bright, Accent, Level. Tune is Kick8's table (the playing rate);
    Decay and Open are one table, what the envelope of ours loses a turn (a turn is two samples); Bright is
    the pulse's length in samples, 1 to 16."""
    rate = table(b, lambda v: hz(v) / 3000)
    decay = table(b, lambda v: 0.002 * 2 ** (-10 * v / 127))           # 10 ms at 0, none to speak of at 127
    frac = "2002 7210 e3a0"               # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    count = "2002 e688 5280"              # move.l d2,d0 / lsr.l #3,d0 / addq.l #1,d0: 1 to 16
    accent = f"2002 c0fc {round(0.4 / 127 * 2 ** 23):04x}"                  # move.l d2,d0 / mulu.w #,d0
    # the X words by name, in hat9.asm's order (its header); the bank follows them
    names = ("PH ONE H CHB TUNE DCC DCO C256 NWORDS PTR LEFT LPTR CSEG CSEGW CSEGL CSEGR OSEG OSEGW OSEGL OSEGR "
             "PEND GATE LDUE TARGET DCE INC PHASE NBIT SR LCNT LEV DEN LEVEL DUTY VAL PCNT").split()
    at = {n: i for i, n in enumerate(names)}
    x_init = [0] * len(names)
    data = bank()
    values = dict(ONE=0x7FFFFF, CHB=W(0.6), C256=256, TUNE=W(hz(TUNE_AS_IS) / 3000), DUTY=3, LEVEL=W(100 / 128))
    for name, first in (("closed", "CSEG"), ("open", "OSEG")):
        s = data[name]
        # a turn is two samples of 96 kHz and the phase counts half stored samples: the step is rate / 96000,
        # which the code makes as Tune's word times this, times 4
        values.update({first: len(x_init), first + "W": len(s["words"]), first + "L": len(x_init) + len(s["words"]),
                       first + "R": W(s["rate"] / 96000 / (hz(TUNE_AS_IS) / 3000) / 4)})
        x_init += s["words"] + s["levels"]
    values["NWORDS"] = len(x_init)
    assert len(x_init) <= 1300, f"{len(x_init)} X words: a DSP has about 1440 for a whole patch"
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [Param("Tune", 127, at["TUNE"], f"41f9 {rate:08x} 2030 2c00"),       # lea table,a0 / move.l (a0,d2.l*4),d0
                Param("Decay", 127, at["DCC"], f"41f9 {decay:08x} 2030 2c00"),
                Param("Open", 127, at["DCO"], f"41f9 {decay:08x} 2030 2c00"),
                Param("Bright", 127, at["DUTY"], count),
                Param("Accent", 127, at["H"], accent), Param("Level", 127, at["LEVEL"], frac)], led=21)
