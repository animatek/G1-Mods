"""speak: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import json
import os
import sys

from g1rom import Param, audio_type, bank_param

HERE = os.path.dirname(os.path.abspath(__file__))
ASM = os.path.join(HERE, "speak.asm")
sys.path.insert(0, HERE)
import model                                       # the pulse, as the decoder's model has it

W = lambda v: round(v * 2 ** 23) & 0xFFFFFF        # a fraction as a 24-bit word
SLOTS = 16                                         # Phrase's values, whatever the number of phrases built
JOBS = ("frame", "par1", "par2", "pitch", "excite", "lat1", "lat2", "idle")
# the X words by name, in speak.asm's order (its header)
NAMES = ("JN SPEED PITCH LOOP LEVEL HOLD LP PH CI FP IDX RUN ARM LFSR TE TINC E STEP F LOADP CNT T1 T2 KTRIG KONE "
         "KTHR KFRATE KSM KLPF KHALF KC1 KC2 KC3 KFRAC K23 KCVMAX KFF KFF0 KB4 NFR NWORDS OTK OCH OPHR DFRAME DPAR1 DPAR2 "
         "DPITCH DEXC DLAT1 DLAT2 DIDLE").split()


def places():
    """Where each label of speak.asm is, as a word of its code."""
    at, n = {}, 0
    for line in open(ASM):
        c = line.split(";")[0].strip()
        if c.endswith(":"):
            at[c[:-1]] = n
        elif c:
            n += 1
    return at


def phrases():
    """The phrases (make_phrases.py): this folder's phrases.json, or the file G1MODS_SPEAK_PHRASES names
    (phrases of one's own, which stay out of the repository). Each 500 words."""
    got = json.load(open(os.environ.get("G1MODS_SPEAK_PHRASES") or os.path.join(HERE, "phrases.json")))["phrases"]
    rows = [[int(p["words"][i:i + 6], 16) for i in range(0, len(p["words"]), 6)] if isinstance(p["words"], str) else p["words"]
            for p in got]
    assert 1 <= len(rows) <= SLOTS and all(len(r) == 5 * model.FRAMES for r in rows)
    return rows


def build(b, new_type):
    """Speak: speech from LPC frames. Trig and Pitch CV in, Out; Phrase, Speed, Pitch, Loop, Level. Speed's
    and Pitch's laws are worked out on the 68k when a knob moves (the ratio 2^((v - 64) / 12) as 8.16), as an
    oscillator's Pitch. Phrase sends the chosen phrase's 500 words to the instance (g1rom.bank_param); the
    initial X words stop before the phrase, which the OS fills through that routine when it links the patch."""
    table = b.put_once(b"".join(round(2 ** (k / 12) * 65536).to_bytes(4, "big") for k in range(12)))
    ratio = ("2002 4880 48c0 7240 9081"       # move.l d2,d0 / ext.w d0 / ext.l d0 / moveq #64,d1 / sub.l d1,d0
             " 81fc 000c"                     # divs.w #12,d0        the octaves; the rest in the high word
             " 2200 4841 4a41 6c06"           # move.l d0,d1 / swap d1 / tst.w d1 / bge.s
             " 5340 0641 000c"                # subq.w #1,d0 / addi.w #12,d1       rounded down
             " 0281 0000 000f"                # andi.l #$F,d1
             f" 41f9 {table:08x} 2230 1400"   # lea table,a0 / move.l (a0,d1.w*4),d1
             " 4a40 6c06 4440 e0a9 6002"      # tst.w d0 / bge.s / neg.w d0 / lsr.l d0,d1 / bra.s
             " e1a9 2001")                    # lsl.l d0,d1 / move.l d1,d0
    frac = "2002 7210 e3a0"                   # move.l d2,d0 / moveq #16,d1 / asl.l d1,d0: value << 16
    at = {n: i for i, n in enumerate(NAMES)}
    head = len(NAMES)
    otk, och, ophr = head, head + 31, head + 31 + model.PULSE     # 10 + 10 + 11 words, the pulse, the phrase
    where = places()
    values = dict(SPEED=0x010000, PITCH=0x010000, LEVEL=100 << 16, LFSR=0xB400, CI=model.PULSE,
                  KTRIG=W(0.1), KONE=0x7FFFFF, KTHR=W(1 - 2 ** -10), KFRATE=W(0.8), KSM=W(1 / 32), KLPF=W(0.2), KHALF=0x400000,
                  KC1=0x590F40, KC2=0x1CD35B, KC3=0x0A1CAC,       # 2^f - 1 = f (C1 + f (C2 + f C3)) on 0..1
                  KFRAC=0x0FFFFF, K23=0x555555, KCVMAX=0x400000, KFF=0xFF, KFF0=0xFF0000, KB4=0xB400,
                  NFR=model.FRAMES, NWORDS=ophr + 5 * model.FRAMES, OTK=otk, OCH=och, OPHR=ophr)
    values.update({"D" + n.upper(): where[j] - where["jump"]
                   for n, j in zip(("frame", "par1", "par2", "pitch", "exc", "lat1", "lat2", "idle"), JOBS)})
    values["JN"] = values["DIDLE"]             # idling until a Trig
    x_init = [0] * head + [0] * 31 + [W(c) for c in model.CHIRP]
    assert all(abs(c) < 1 for c in model.CHIRP) and len(x_init) == ophr
    for n, v in values.items():
        x_init[at[n]] = v
    audio_type(b, new_type, ASM, x_init,
               [bank_param("Phrase", ophr, phrases(), SLOTS - 1), Param("Speed", 127, at["SPEED"], ratio),
                Param("Pitch", 127, at["PITCH"], ratio), Param("Loop", 1, at["LOOP"]),
                Param("Level", 127, at["LEVEL"], frac)],
               x_words=ophr + 5 * model.FRAMES, led=12)
