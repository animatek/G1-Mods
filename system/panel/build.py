"""panel: the panel functions (ROADMAP.md, "Panel functions"). Not a module type: a routine of the
OS's own that takes the button events before the OS does. tools/patch_rom.py adds it with
`+panel` after the modules' name (`all+panel`, `flipflop+panel`, or `panel` alone)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "panel.m68k")   # panel.s, by tools/m68kasm.sh
KEYS_CALL = 0x100EE0                      # the main loop's jsr to the button handler
OS_KEYS = 0x10219E
VARS = 0x1D4000                           # the variations' RAM (panel.s): the package must end before it


def build(b):
    from g1rom import relocate_code
    b.redirect_call(KEYS_CALL, OS_KEYS, b.put(relocate_code(open(CODE, "rb").read())))
    assert b.at <= VARS, f"the package (to ${b.at:06X}) runs into the variations at ${VARS:06X}"
