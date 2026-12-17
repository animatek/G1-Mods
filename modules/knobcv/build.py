"""knobcv: how the module is built into the OS. tools/patch_rom.py calls build(b, type)
with the type module.json gives it."""
import os

import g1rom
from g1rom import Param, control_type

HERE = os.path.dirname(os.path.abspath(__file__))
ASM = os.path.join(HERE, "knobcv.asm")
POLL = os.path.join(HERE, "knobcv_poll.m68k")     # knobcv_poll.s, by tools/m68kasm.sh
MAIN_LOOP_CALL = 0x100E6E                          # the main loop's first call: jsr $1156BE
OS_FIRST = 0x1156BE


def build(b, new_type):
    """KnobCV: In in, In thru out; Knob and Amount. The DSP only leaves In times Amount as a whole number of
    127ths (knobcv.asm); the 68k reads it from the OS's main loop and gives the parameter the panel's knob
    Knob is assigned to its own value and that share of its range, to the DSP only (knobcv_poll.s). The main
    loop's first call is shared with Note Out's and CtrlSend's polls: they chain."""
    # the Micro's (--defsym MICRO=1: one DSP, one slot); the OS's addresses in both are the rack's, relocate_code moves them
    poll = open(POLL.replace(".m68k", "-micro.m68k") if g1rom.TARGET == "micro" else POLL, "rb").read()
    # the routine was assembled for this type (cmpi.b #TYPE,($0E,a2) where a module is checked again,
    # ($0E,a0) where it is found)
    for reg in ("2a", "28"):
        assert poll.count(bytes.fromhex("0c" + reg + "00") + bytes([new_type]) + bytes.fromhex("000e")) == 1, \
            "knobcv_poll.m68k is not for this type: tools/m68kasm.sh it with --defsym TYPE=" + str(new_type)
    control_type(b, new_type, ASM, (0, 0, 0, 0, 12000, 0xFF, 0x100),
                 [Param("Knob", 17, 2),
                  # Amount: the fraction v / 128    move.l d2,d0 / swap d0 / clr.w d0
                  Param("Amount", 127, 1, "2002 4840 4240")])
    b.chain_call(MAIN_LOOP_CALL, OS_FIRST, poll)
