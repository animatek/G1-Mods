"""panel: the panel functions (ROADMAP.md, "Panel functions"). Not a module type: a routine of the
OS's own that takes the button events before the OS does. tools/patch_rom.py adds it with
`+panel` after the modules' name (`all+panel`, `flipflop+panel`, or `panel` alone)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "panel.m68k")   # panel.s, by tools/m68kasm.sh
KEYS_CALL = 0x100EE0                      # the main loop's jsr to the button handler
OS_KEYS = 0x10219E
VARS = 0x1DE000                           # the variations' RAM (panel.s): the package must end before it
VARS_BELOW = 0x1DB000                     # with the moved type table at the top (the default; G1MODS_TABLE=below puts it above): right below it
VARS_SIZE = 4 * 5 * 2048                  # four slots of four variations and the randoms' base (panel.s, VAR_SIZE)


def build(b):
    import g1rom
    from g1rom import relocate_code
    # In a build with escape frames the moved type table sits right below the variations, or, asked to be at
    # the top (g1rom.set_table), right above them: the one address of theirs in the code (lea VARS,a1) is
    # then the lower place.
    code = open(CODE, "rb").read()
    at = VARS_BELOW if g1rom.FRAMES and g1rom.TABLE_MOVED == g1rom.TABLE_AT_TOP else VARS
    lea = lambda a: bytes.fromhex("43f9") + a.to_bytes(4, "big")
    assert code.count(lea(VARS)) == 1, "panel.m68k: one lea VARS,a1"
    code = code.replace(lea(VARS), lea(at))
    table = (g1rom.TABLE_MOVED, g1rom.TABLE_MOVED + 256 * 0x30)
    assert not g1rom.FRAMES or table[1] <= at or at + VARS_SIZE <= table[0], "the moved type table runs into the variations"
    assert at + VARS_SIZE <= g1rom.FREE_END
    b.redirect_call(KEYS_CALL, OS_KEYS, b.put(relocate_code(code)))
    assert b.at <= at, f"the package (to ${b.at:06X}) runs into the variations at ${at:06X}"
