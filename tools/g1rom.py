"""What every module's build uses: the OS's layout (rack OS 3.03), the package the new types go
into (Build), and the routines a type is made of (control_type, audio_type, mixer3_variant...).

A module (modules/<name>/build.py) calls these; tools/patch_rom.py puts the modules together
into the user's ROM. How it all works: NOTES.md.
"""
import os
import re
import sys

import lz

# Which OS the types are built into. The rack's 3.03 ROM is the default (and the only one the web builder
# takes). `G1MODS_TARGET=micro` builds into the Micro Modular's 3.03b OS image instead (tools/patch_rom.py
# --micro): the same code base, relocated, so every OS address this file and the modules name (all in the
# rack ROM's coordinates) is translated by osa() when the target is the Micro. NOTES.md, "The Micro Modular".
#
# `G1MODS_TARGET=rack303b` builds into Clavia's 3.03b update for the rack, the OS a real G1 runs (2026-11-14):
# the ROM's factory OS never reads back the synth settings Shift+Store keeps, so a G1 with modules built on it
# starts with "Empty patch" in every slot. The 3.03b is the factory OS moved $20 up, code and RAM alike, so
# osa() adds $20 to every address it knows. NOTES.md, "The 3.03b update as the base".
TARGETS = ("rack", "rack303b", "micro")
TARGET = os.environ.get("G1MODS_TARGET", "rack")
assert TARGET in TARGETS, "G1MODS_TARGET is rack, rack303b or micro"
ROM_SHA256 = "d9b199f2"  # start of the rack OS 3.03's sha256 (G1-Emu/NOTES.md, "The ROM")
ROM_SIZE = 512 * 1024
MICRO_OS_SIZE = 354016    # the Micro's 3.03b image (Clavia's updater, extracted): ends at $1566E0
MICRO_OS_SHA256 = "0ccbffa6"   # the start of its sha256
RACK303B_OS_SIZE = 385024  # the rack's 3.03b image (Clavia's updater, extracted): ends at $15E000
RACK303B_OS_SHA256 = "eff013bf"

# Where the new types live (NOTES.md, "The first real G1"). An OS update erases only the flash's
# sectors 0-5, so an OS image ends before RAM $15FFE0; Clavia's OS ends at $15DFDF, which leaves
# 8 KB. The package is stored there (STAGE to BOOT), and the bootstrap after it (BOOT, the run's
# last 52 bytes) copies it at boot to RUN, RAM the OS never uses, where it runs. The bootstrap
# runs from the RAM copy of the image (the OS leaves those bytes alone until well after the types
# are registered), but copies the package from the flash's copy, which nothing overwrites.
def _stage(target):
    """Where the package is stored: in the image, right after Clavia's OS."""
    return {"rack": 0x15DFE0, "rack303b": 0x15E000, "micro": 0x1566E0}[target]


STAGE = _stage(TARGET)   # in the image, right after Clavia's OS: the package
# (the Micro's 3.03b is 354,016 bytes against the rack's 385,024, so its package has 39 KB, not 8, and goes unpacked)
STAGE_END = 0x15FFE0      # where an update stops erasing ($360000 in the flash)
BOOT_LEN = 0x34
BOOT = STAGE_END - BOOT_LEN
ROOM = BOOT - STAGE       # 8,140 bytes for the package
FLASH_OS = 0x300020       # the flash's copy of the image: RAM address X is at FLASH_OS + X - $100000
# A package too big for that even packed goes into the flash's sector 6, the 64 KB after what an update
# erases ($360000-$36FFFF: the image from SECTOR6 on), the bootstrap staying where it is. An update writes
# it there as it writes the rest, but erases it only if told to: tools/g1update.py adds the two bytes
# that tell the update utility so (NOTES.md, "Room: the flash's sector 6"). G1MODS_SECTOR6=1 puts the
# package there whatever its size (to try the layout).
SECTOR6, SECTOR6_END = 0x15FFE0, 0x16FFE0
# A package too big for that goes packed (tools/lz.py), the bootstrap unpacking it with UNLZ.
UNLZ = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "unlz.m68k"), "rb").read()
# A package too big even packed still runs in G1-Emu, which boots the ROM's OS into its flash up to
# $70000: the old layout, in two runs the OS leaves alone until after the registration. Such a
# build cannot go into a real G1 (g1update.py refuses its image).
EMU_STAGES = ((0x166574, 0x16B078), (0x16B07A, 0x16FB7E))   # the OS writes $16B078 and $16FB7E
# G1MODS_PACKOS=1: the OS itself is stored packed (tools/packos.py), which frees 248 KB of the six sectors an
# update erases. The package then lies there as it is, at PKG_FLASH, and the bootstrap copies it to RUN:
# nothing is read from the flash after the boot, as in the other layouts.
# G1MODS_PACKOS=data: as 1, and what a module only has read (its DSP words, its X data) is not in the package
# at all: it stays in the flash from DATA_FLASH on and is read where it lies (Build.put_flash). With it goes
# a change to the patch store (ERASE_WAITS below): without it a sector's erase left running would make the
# chip give its status to the OS reading a module's words.
# Flash addresses, not the image's.
# What "data" needs on a real G1, and has (G1MODS_ERASE_WAITS=0 leaves it out, for tests/check_erase.py to
# show the fault): the patch store has two
# erases, one that waits for its end (ERASE_WAITS, the format's) and one it starts and leaves running
# (ERASE_LEFT), called from 13 places when a store makes room (its compaction). While an erase runs the chip
# gives its status, not its contents, to every read; the OS guards the one read it does meanwhile (a record's,
# suspending the erase and resuming it), and nothing else of its own reads the flash. Ours would. The 13
# calls are pointed at the erase that waits: it takes the same argument, and then no erase is ever left
# running. A store that makes room blocks until the sector is erased; it showed "Wait!" for it already,
# since its own write waits the erase out.
ERASE_LEFT, ERASE_WAITS = 0x1259C8, 0x1258DA
ERASE_SITES = (0x12624A, 0x126398, 0x1266DC, 0x12682A, 0x126B90, 0x126CDE, 0x12703E, 0x12718C,
               0x12772C, 0x12787E, 0x1279E6, 0x127CC4, 0x127E1A)       # each a jsr ERASE_LEFT
# "data" is what a build is without the variable since 2026-12-10 (the rack and the rack's 3.03b; the Micro
# has neither): all of the modules is 124 KB in RAM as one package, 50 KB like this, and beside the panel
# functions there are 86. G1MODS_PACKOS=0 gives the layouts before it (the package after the OS, packed, or
# in sector 6).
_PACKOS = os.environ.get("G1MODS_PACKOS", "data")
assert _PACKOS in ("0", "1", "data"), "G1MODS_PACKOS is 0, 1 or data"
PACKOS = _PACKOS in ("1", "data")
PACKOS_DATA = _PACKOS == "data"
# The packed OS ends near $3238C0 (145,260 bytes from $300020 in `all+panel`; it moves by tens of bytes with
# the build). The package lies right above it with a margin, and has as much flash as it has RAM beside the
# panel functions' variations ($1C6000-$1DB000, 86,016): no sector boundary is needed, since the update
# erases sectors 0-5 whole and writes the image as one stream, and nothing erases or writes them at run time
# (2026-12-13; it was $330000, the package's 65,536 the limit). packos.compose refuses an overlap.
PKG_FLASH, DATA_FLASH, DATA_FLASH_END = 0x326000, 0x33B000, 0x360000
FREE = RUN = 0x1C6000      # where the package runs: every address in it is a RUN address
# The Micro (2026-12-16; NOTES.md, "Every module on the Micro"): its OS packed too (tools/packos.py, the same head and
# tail: 354,016 bytes -> 133,624), and the whole package after it in the flash, copied to MICRO_RUN at boot, data and
# all: nothing of ours is read from the Micro's flash after the boot (its store's erases are not the rack's, so
# put_flash is put there). Its OS leaves $17DD76-$1EFEE5 alone (RAM dumps after boot, and after patches loaded:
# tests/check_micro.py), its tick the long just under it: the package runs from $180000, below the moved type table at
# TABLE_AT_TOP, 413 KB where `all` takes about 140. Its flash from MICRO_PKG_FLASH, above the packed OS (it ends near
# $320A00; packos.compose refuses an overlap), to the end of what an update erases.
MICRO_RUN, MICRO_PKG_FLASH = 0x180000, 0x322000


def _run(target):
    return MICRO_RUN if target == "micro" and PACKOS else 0x1C6000


FREE = RUN = _run(TARGET)
FREE_END = 0x1E8000        # (the OS leaves $1C57F0-$1EFECF alone; 32 KB kept below its stacks)
# G1MODS_HELLO=1 (off unless asked for): the start dressed up. A screen of G1-Mods' own in the OS's start
# message (system/hello/hello.s: the jump to it replaces the two instructions at HELLO_SITE, clr.w (sp) /
# pea the synth's name, after the OS's "NORD MODULAR / V3.03" and its 500 ms), and, with the OS packed,
# the knobs' LEDs filling as a bar while it is unpacked (tools/unlz_leds.s, through packos.compose).
HELLO = os.environ.get("G1MODS_HELLO") == "1"
HELLO_SITE = 0x102CA2       # ($102CC2 in the 3.03b)
HELLO_CODE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "system", "hello", "hello.m68k")
# G1MODS_LABEL=<text> (off unless asked for): the start message's version line says which image it is, as
# "G1-Mods R1" where it said "V3.03", from the first screen on, so a G1 shows which image it has. A proposal, to
# be agreed with Javier: one counter R1, R2, ... for every image built for a G1 (2026-12-13). The base OS is always the
# 3.03b and is named in the maintainer's notes. The OS writes that line with sprintf(buffer, "V%d.%02d", 3, 3)
# into 18 bytes of its frame; the format is pointed at our text, which has no conversions (sprintf leaves the
# two numbers unread). 16 characters: a label of up to 8. A G1 with the expansion keeps its own line
# ("V3.03 EXPANDED"), and the OS's version stays what its IAm and its menus say.
LABEL = os.environ.get("G1MODS_LABEL")
LABEL_SITE = 0x102C7E       # pea "V%d.%02d" ($102C9E in the 3.03b)
# On the Micro (no LCD: two 7-segment digits) both are one thing, system/hello/micro.s: its OS's start routine
# shows "3.0" by a call (jsr $102942, the Micro's own address: the rack's start message is other code) that is
# pointed at micro.s first, which sweeps one lit segment around the digits (HELLO: two rounds) and scrolls
# "G1-Mods" and the label through them, then shows the OS's "3.0" as before. NOTES.md "The Micro Modular".
MICRO_START_SITE = 0x10142E
MICRO_START_CODE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "system", "hello", "micro.m68k")
# The main loop's first call ($100E6E: jsr $1156BE) is where Note Out's, CtrlSend's and KnobCV's polls chain
# (chain_call). The OS's loop is short when it has nothing to do (about 270 instructions a turn in G1-Emu)
# and each poll about 300, every turn: with the three, 2,943 turns a second where it made 12,806, with none
# of the modules in the patch (2026-12-13). So the chain runs at most once a millisecond: a gate put in
# front of it (finish) reads the OS's tick, which its timer interrupt counts up 4,096 times a second, and
# otherwise goes straight to the OS's own call. G1MODS_POLL_EVERY_TURN=1 leaves the gate out.
MAIN_LOOP_CALL, MAIN_LOOP_FIRST = 0x100E6E, 0x1156BE
TICK = 0x1C57E0             # the timer interrupt's count ($1C5800 in the 3.03b; read at $1008B8 in both)
TICK_READ = 0x1008B8        # move.l TICK,d2 in the timer interrupt ($1008A4), at the same place in both
POLL_TICKS = 4              # 4 / 4096 s: about 1 ms
POLL_EVERY_TURN = os.environ.get("G1MODS_POLL_EVERY_TURN") == "1"
# The OS reads a DSP's X word ($10C32E: the address to the host port, host commands $BF and $BB) and waits for
# the answer with no way out: a DSP that does not answer stops the main loop, and with it the panel, MIDI and
# the editor (the Key on 2026-12-13, image 68, lucy-talks after its voices went 1 -> 2 -> 1). Every call of it in
# the package (the polls, the LEDs', meters' and steps' value routines) goes to read_x_bounded instead (finish):
# the same read, a DSP number checked (0-3), an answer left over from a read that gave up taken away first,
# and a bounded wait (a few ms). Each answer is kept, by DSP and address (tools/readx.s has the figures);
# one that does not come gives the last answer from there (0 if there is none), so a poll sees nothing change
# and a module goes quiet where the synth would have stopped. G1MODS_READ_WAITS=1 leaves the OS's read.
READ_X, READ_X_PORTS = 0x10C32E, 0x15BD68  # the read; the table of the four DSPs' host ports it indexes
READ_WAITS = os.environ.get("G1MODS_READ_WAITS") == "1"
# The routine (tools/readx.s): a DSP that gave up is asked again only after 250 ms, its reads answered from the
# cache meanwhile. G1MODS_READ_DIAG=1 (a diagnostic build) takes readx_diag.m68k, the same with DIAG=1: a read
# that gives up prints the DSP, the caller, the address and the host port's CVR and ISR on the display.
READ_DIAG = os.environ.get("G1MODS_READ_DIAG") == "1"
READ_CODE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "readx_diag.m68k" if READ_DIAG else "readx.m68k")
LIST_LAST_JSR = 0x10DF1E  # the registration list's last jsr (type 17's, $143350)
LIST_LAST_TARGET = 0x143350


# The mark an OS with modules carries, for an editor to tell it apart: its IAm says version 3.09
# instead of 3.03. The IAm is built by $10B252 (move.b #$03 for the minor at (8,a2)); a version
# Clavia never released, which Clavia's editor 3.03 still takes (it checks the major and the
# minor's tens only: 3.00 to 3.09). NME reads it as "this synth has G1-Mods" (NOTES.md, "The mark").
MODS_VERSION_LOW = 9


def ram_to_rom(addr):
    return addr - 0x100000 + 0xC800


# The OS routines and data this file names, in the rack ROM's coordinates, and where the Micro's 3.03b has
# them. Found by lining the two images up on every 24-byte run that is in both once (136,000 of them, in
# order) and reading each address off the nearest run; every one was checked by its first bytes being the
# same code (tools/micro_check.py does it again on the images you bring).
MICRO_ADDR = {
    0x10B252: 0x104838,
    0x10B288: 0x10486E,
    0x10C248: 0x1056B2,
    0x10C32E: 0x105798,
    0x10C49C: 0x105906,
    0x10C49E: 0x105908,
    0x10C4B0: 0x10591A,
    0x10D142: 0x1065AA,
    0x10DC42: 0x1070AA,
    0x10DF1E: 0x107386,
    0x116832: 0x10F9FC,
    0x1169BA: 0x10FB84,
    0x124202: 0x11C81C,
    0x1243DA: 0x11C9F4,
    0x131B94: 0x12A198,
    0x136EFE: 0x12F502,
    0x143350: 0x13B954,
    0x14937E: 0x141A84,
    0x149382: 0x141A88,
    0x14ADBC: 0x1434C2,
}


# The ones the 3.03b has $20 higher: every one in MICRO_ADDR, and the main loop's first call and the routine it
# calls (Note Out and Ctrl Send chain on it). Lined up the same way as the Micro's: all 23 are $20 up, with the
# same code there; so are the type table ($1C3B20, 31 of 31 uses), the slots ($1AB9A8, 94 of 94) and the MIDI
# OUT queue ($15E2F2, 4 of 4), with the same offsets inside them (NOTES.md, "The 3.03b update as the base").
RACK303B_SHIFT = 0x20
RACK303B_ADDR = set(MICRO_ADDR) | {0x115602, 0x1156B0, 0x110666, 0x11067E,   # the morph's law (morph_law), a slot's modules
                                   0x11554C, 0x131B70, 0x156A3C,   # mixer3_morph_law: a table's stepped law, the Mixer (3)'s +$10 and its table
                                   0x100E6E, 0x1156BE, 0x124228, 0x160CB0, 0x10B6AE, 0x102CA2,   # (the last: HELLO_SITE)
                                   0x1C57E0,                                                # TICK (RAM: $20 up too)
                                   0x15BD68,                                                # READ_X_PORTS
                                   0x102C7E,                                                # LABEL_SITE
                                   0x100EE0, 0x10219E} | {   # the panel functions' hook (system/panel)
    0x11D86A, 0x11B00E, 0x11B000, 0x103E78, 0x11DD08, 0x11F23E, 0x112B6E,   # the escape frames' (below)
    0x12349A, 0x1237B6} | {                                                  # the DSP libraries' (below)
    0x116874} | {                                         # an audio type's LED (connection_routine; found $20 up)
    0x1259C8, 0x1258DA, 0x12624A, 0x126398, 0x1266DC, 0x12682A, 0x126B90, 0x126CDE, 0x12703E, 0x12718C,
    0x12772C, 0x12787E, 0x1279E6, 0x127CC4, 0x127E1A}                        # the store's erases (below)
# $124228: a master input's connection (a slave oscillator's: the master's increment, or E4's, 329.6 Hz,
# when nothing is plugged in: measured, whatever the note), next to $124202; same code $20 up in the 3.03b.

# What the frames and the rest of the rack builds use, in the Micro's OS too (2026-12-16; NOTES.md, "Every module on
# the Micro"). Read off the same alignment as MICRO_ADDR, and each one read in both disassemblies: the same code,
# instruction for instruction, the only differences operands that name another of the OS's routines or variables, each
# itself where the alignment puts it (tools/micro_check.py prints the first bytes; 13-16 of 16 equal, the rest such
# operands). Kept apart from MICRO_ADDR so that RACK303B_ADDR (built from MICRO_ADDR above) is what it was.
MICRO_ADDR_MORE = {
    0x11D86A: 0x115EC8,     # ESC_READER, the section 91 reader
    0x11B00E: 0x1136DC,     # ESC_SITE_91, its handler's jsr to it (jsr $115EC8 in the Micro)
    0x11B000: 0x1136CE,     # ESC_SITE_LIVE, the end of sub-command $42
    0x103E78: 0x10262C,     # ESC_SITE_INIT, the end of the instance initialiser
    0x11DD08: 0x116366,     # ESC_SITE_WRITER, the module dump writer
    0x11F23E: 0x11789C,     # ESC_SITE_PARAMS, the parameter dump writer's jsr to ESC_TYPE_OF
    0x112B6E: 0x10BFD2,     # ESC_TYPE_OF (its slots' base the Micro's, below)
    0x10B6AE: 0x104C94,     # ESC_LIVE_COMPILE (jsr $100A30 and $109ACA in the Micro: the rack's $100A8A, $110666)
    0x115602: 0x10EA58,     # morph_law's law, a parameter of a few steps
    0x1156B0: 0x10EB06,     # a morph that gives 0
    0x11554C: 0x10E9A2,     # mixer3_morph_law: a table's stepped law
    0x131B70: 0x12A174,     # the Mixer (3)'s +$10 (pea $14F142 / jsr $10E8DC in the Micro)
    0x156A3C: 0x14F142,     # the Mixer (3)'s level table (data: 32 of 32 bytes equal)
    0x124228: 0x11C842,     # a master input's connection
    0x116874: 0x10FA3E,     # an audio type's LED
    0x12349A: 0x11BAB4,     # the allocator's two checks of a DSP's P words (cmpi.l #3668,d0)
    0x1237B6: 0x11BDCE,
    0x15BD68: 0x154468,     # READ_X_PORTS = DSP_PORTS: the DSPs' host ports (data: 32 of 32 bytes equal)
    0x110666: 0x109ACA,     # a slot's base, and its section's table of modules (Lucy's)
    0x11067E: 0x109AE2,
    0x1008B8: 0x100884,     # TICK_READ: move.l TICK,d2 in the timer interrupt
    # Note Out's, Ctrl Send's and KnobCV's (2026-12-17). The alignment put the main loop's call at $100E14 (4/16):
    # wrong. Found by the code around it instead: the same moves of a3/a5/a4 into the MIDI parser's variables, then
    # jsr parser, jsr, pea (-6,fp), jsr $100208 and the event dispatch (andi.l #$FF00,d0; cmpi.l #$400...).
    0x100E6E: 0x100B38,     # MAIN_LOOP_CALL: jsr MAIN_LOOP_FIRST, the main loop's first call
    0x1156BE: 0x10EB14,     # MAIN_LOOP_FIRST, the MIDI IN parser (the same code; the Micro sets a5 itself first)
    0x10D8D8: 0x106D40,     # APPLY_P, a parameter's value to the DSP (instruction for instruction, the slots the Micro's)
}
# The OS's RAM the rack builds name, in the Micro. RAM has no code to line up: each is read off the code that uses
# it, as the type table was (every long in the rack's OS that lies in the variable, at its place in the Micro's
# OS through the alignment: what the Micro has there, less the rack's value, is one offset for all of them).
MICRO_RAM = {
    0x1AB988: 0x175F40,     # SLOTS, 87 of 87 uses (and +$467A, the poly pointers, 36 of 36); the Micro has one slot
    0x1AB91C: 0x175ED4,     # DSP_COUNT, 15 of 15
    0x160CB0: 0x159398,     # ESC_PACKET_MASK, 8 of 8
    0x1C57E0: 0x17DD70,     # TICK, 6 of 6 (and TICK_READ reads it)
    0x1AB988 + 0x467A: 0x175F40 + 0x467A,   # SLOTS + COMMON, as the polls name it (one immediate)
    0x15E2D2: 0x1569C0,     # the MIDI OUT's byte queue: its writer ($101F44, the rack's $103790) the same code, 4 of 4
}
MICRO_ADDR.update(MICRO_ADDR_MORE)
# The ones the Micro does not have where the rack has them: Note Out's, Ctrl Send's and KnobCV's main-loop hook
# ($100E6E 4/16, $1156BE 5/16: not the same code), the rack's panel ($10219E 0/16, the start message, the LCD) and
# the store's erases (9/16 each: the Micro's flash code is its own). Those modules stay "micro": false; nothing of
# ours is read from the Micro's flash after the boot, so the erases need no change there (MICRO_RUN below).
# The OS addresses inside the assembled routines (noteout_poll.m68k, ctrlsend_poll.m68k): OS_FIRST, READ_X,
# the MIDI OUT queue, and the slots' module pointers (SLOTS + COMMON, one immediate).
RACK303B_CODE_CONSTANTS = (0x1156BE, 0x10C32E, 0x15E2D2, 0x1AB988 + 0x467A,
                           # system/panel's: the button handler, Shift, the mode, the Play screen, the display's print,
                           0x10219E, 0x1C39D4, 0x1C3A04, 0x15EC9C, 0x1048CC,
                           # readx.s's: the DSPs' host ports, the tick
                           0x15BD68, 0x1C57E0,
                           # the active slot, apply and store a parameter, the poly section's module pointers,
                           # the morph values and the type table's parameter counts (+$18)
                           0x1C3ABE, 0x10D8D8, 0x1107E8, 0x1AB988 + 0x4C66, 0x1AB988 + 0x5D64, 0x1C3B00 + 0x18,
                           # and their names and maximums (+$1C), for the random
                           0x1C3B00 + 0x1C)
# Those of them inside the type table (system/panel's: a type's parameter count and its parameters' names).
TABLE_CODE_CONSTANTS = (0x1C3B00 + 0x18, 0x1C3B00 + 0x1C)


def osa(addr):
    """An OS address of the rack ROM, as it is in the target's OS."""
    if TARGET == "rack":
        return addr
    if TARGET == "rack303b":
        assert addr in RACK303B_ADDR, f"${addr:06X} is not known in the 3.03b"
        return addr + RACK303B_SHIFT
    if addr in MICRO_RAM:
        return MICRO_RAM[addr]
    assert addr in MICRO_ADDR, f"${addr:06X} is not known in the Micro's OS"
    return MICRO_ADDR[addr]


VERSION_MARK = (osa(0x10B288), 0x157C0003, 0x157C0000 | MODS_VERSION_LOW)   # move.b #9,(8,a2)


def relocate_code(code):
    """An assembled routine (in the rack ROM's addresses) for the target: on the 3.03b, every long that is one
    of RACK303B_CODE_CONSTANTS moves $20 up; in a build with escape frames, those that point into the type table
    (TABLE_CODE_CONSTANTS) point into the moved one. The Micro does not take these routines."""
    code = bytearray(code)
    moves = [(c, c + RACK303B_SHIFT) for c in RACK303B_CODE_CONSTANTS] if TARGET == "rack303b" else []
    if TARGET == "micro":
        # every constant the Micro's OS is known to have moves there (readx.s's, the polls'); a routine naming any
        # other (the panel's) is not on the Micro, and stops the build here
        named = [c for c in RACK303B_CODE_CONSTANTS if c not in TABLE_CODE_CONSTANTS and c.to_bytes(4, "big") in code]
        other = [c for c in named if c not in MICRO_ADDR and c not in MICRO_RAM]
        assert not other, f"a routine names ${other[0]:06X}, not known in the Micro's OS"
        moves = [(c, osa(c)) for c in named]
        if not FRAMES:      # the Micro's own type table
            moves += [(c, c - 0x1C3B00 + 0x17C09C) for c in TABLE_CODE_CONSTANTS]
    if FRAMES:      # the type table is elsewhere in a build with escape frames: a routine that reads it reads that one
        moves = [m for m in moves if m[0] not in TABLE_CODE_CONSTANTS]
        moves += [(c, c - 0x1C3B00 + TABLE_MOVED) for c in TABLE_CODE_CONSTANTS]
    for c, to in moves:
        old, new = c.to_bytes(4, "big"), to.to_bytes(4, "big")
        i = code.find(old)
        while i >= 0:
            code[i:i + 4] = new
            i = code.find(old, i + 4)
    return bytes(code)


def set_target(name):
    """Builds for the rack's ROM or the Micro's OS from here on. The web builder calls it before each build
    (one running program builds for either); the command line sets it once, from G1MODS_TARGET. Everything
    that depends on the target is recomputed: where the package is stored, its room, the version's address."""
    global TARGET, STAGE, BOOT, ROOM, VERSION_MARK, FREE, RUN
    assert name in TARGETS, "the target is rack, rack303b or micro"
    TARGET = name
    FREE = RUN = _run(TARGET)
    STAGE = _stage(TARGET)
    BOOT = STAGE_END - BOOT_LEN
    ROOM = BOOT - STAGE
    VERSION_MARK = (osa(0x10B288), 0x157C0003, 0x157C0000 | MODS_VERSION_LOW)


# The types the OS leaves free: its table has 128 (0-127, and a patch keeps a type in 7 bits, so
# there can be no more), and these are the ones without a module (unregistered entries in a RAM
# dump after boot, none in NME's modules.xml). 0 is left out, as "no module" may be read into it.
# Which module has which is modules/registry.json; what is left has to be spent with care
# (PORTING.md). 119 (the Mixer Inv, a first test) and 122 (the Noise S&H, easy to patch from G1
# modules) were taken out on 2026-10-17 to free them.
FREE_TYPES = (6, 41, 42, 55, 56, 60, 93, 101, 109, 116, 119, 120, 121, 122, 123, 124, 125, 126)


# Escape frames (NOTES.md, "More than 128 types"): a frame is a type number a patch carries; which module
# an instance of it is, its custom value 0 says (the subtype, 1..n; 0 is the frame itself, a stub). Inside the
# OS each variant is a type of its own, 128 + 32 * (the frame's index) + subtype - 1, which no patch ever
# carries: the OS keeps a module's type as a whole byte and indexes its type table with it, so the table only
# has to hold 256. That is four blocks of 32 for all the frames together; a frame may have more than one
# (registry.json, "wide": frame8 has two, subtypes 1-64), which is what FRAMES says by listing it twice. Right after the table the OS keeps variables, so a build with frames moves it: every
# `movea.l #imm,An` whose immediate lies in the table (183 of them) gets the new base.
# FRAMES: [(frame type, its parameters)], in the order of their indexes; None without frames.
FRAMES = None
# The moved table is 256 * 48 bytes. With the panel functions in the build it lies right below their
# variations ($1DE000-$1E8000 since their blocks are 2,048 bytes; they were 4,096, from $1D4000), which leaves
# the package $1C6000-$1DB000, 86,016 bytes. Without them nothing
# uses that RAM, and the table lies at the top of what the OS leaves alone: the package then has
# $1C6000-$1E5000, 126,976 bytes (set_table; patch_rom.py says which it is. The default is the place below
# the variations, which is right for any build).
TABLE_BELOW_VARIATIONS, TABLE_AT_TOP = 0x1DB000, 0x1E5000
TABLE_MOVED = TABLE_BELOW_VARIATIONS


def set_table(panel):
    """Where a build with escape frames puts the type table: at the top of the free RAM, with the panel
    functions' variations (if built) right below it (system/panel/build.py). That is what every image on
    the Key has had, and the default since 2026-12-14; G1MODS_TABLE=below puts it below the variations,
    where it was before (the RAM above it then lies unused in a build without the panel functions)."""
    global TABLE_MOVED
    where = os.environ.get("G1MODS_TABLE") or "top"
    assert where in ("top", "below"), "G1MODS_TABLE is top or below"
    TABLE_MOVED = TABLE_BELOW_VARIATIONS if where == "below" else TABLE_AT_TOP
    assert TABLE_MOVED + 256 * 0x30 <= FREE_END

ESC_READER, ESC_SITE_91 = 0x11D86A, 0x11B00E          # the section 91 reader, and the handler's jsr to it
ESC_SITE_LIVE = (0x11B000, "7400 1403 3002")           # the end of sub-command $42: moveq #0,d2 / move.b d3,d2 / move.w d2,d0
ESC_SITE_INIT = (0x103E78, "4cdf 0c0c 4e75")           # the end of the instance initialiser $103E0C: movem.l (sp)+,d2-d3/a2-a3 / rts
ESC_SITE_WRITER = (0x11DD08, "182c 000e 1413")         # the module dump writer: move.b (14,a4),d4 / move.b (a3),d2
ESC_SITE_PARAMS, ESC_TYPE_OF = 0x11F23E, 0x112B6E      # the parameter dump writer's jsr, and what it calls for the type
ESC_PACKET_MASK, ESC_LIVE_COMPILE = 0x160CB0, 0x10B6AE  # the change mask of a patch in packets; the compile of a live change
SLOTS = {"rack": 0x1AB988, "rack303b": 0x1AB9A8, "micro": 0x175F40}   # the slots; a slot's module pointers at +$467A (poly), +$4C66 (common)
LAST_SLOT = {"rack": 3, "rack303b": 3, "micro": 0}     # the Micro has one slot (its slot is $6000 bytes, its type table right after)


# DSP libraries (NOTES.md, "Shared code: DSP libraries"): a module's code is copied into the chain once per
# instance and per voice, so what several modules have in common is paid for each time. A library is code
# they call instead (`jsr name` in a module's source, `library=` in its build): it sits at the top of each
# DSP's program memory, which is `rts` up there, and is sent to every DSP once, at boot, by the registration
# routine (the DSPs are running by then), as the OS's uploader sends code: the address with host command $BF,
# the words with $B4. The allocator checks a DSP's program words against 3668 in two places; the libraries'
# size is taken off both, so the OS's own accounting keeps the chain out of them.
# A library's routines hold nothing of an instance: values in registers, an instance's words through a
# pointer it is handed (r2) or, cheaper, from the caller's own r3 and r4 as the routine comes to them (the
# folders': lib/foldcore.asm). An entry is a mark on its first word: `add y1,a ; @fold_core`. A call may be
# `jsr (r1)` too, the entry's address in an X word of the instance (`Build.library` gives it; the entries
# named after "@to" on the line, for cycles()).
P_BUDGET_SITES, P_BUDGET, P_END = (0x12349A, 0x1237B6), 3668, 0x1000
DSP_PORTS = {"rack": 0x15BD68, "rack303b": 0x15BD88, "micro": 0x154468}    # the DSPs' host ports, a pointer each
DSP_COUNT = {"rack": 0x1AB91C, "rack303b": 0x1AB93C, "micro": 0x175ED4}    # how many DSPs (a byte)


def library_upload(at, data, count):
    """68k for the registration routine: `count` words at `data` (a long each) to P:`at` of every DSP."""
    wait_tx = lambda name: [("label", name), "082a 0001 0002", ("bcc.s", 0x67, name)]    # btst #1,(2,a2) / beq.s: TXDE
    wait_hc = lambda name: [("label", name), "082a 0007 0001", ("bcc.s", 0x66, name)]    # btst #7,(1,a2) / bne.s: the command taken
    items = (["48e7 3038", "47f9" + f"{DSP_PORTS[TARGET]:08x}", "7600", "1639" + f"{DSP_COUNT[TARGET]:08x}", "5343",
              ("label", "dsp"), "245b"]                                 # movea.l (a3)+,a2: this DSP's port
             + wait_tx("t1") + ["257c" + f"{at:08x}" + "0004"] + wait_hc("h1") + ["157c 00bf 0001"]   # the address
             + ["49f9" + f"{data:08x}", "343c" + f"{count - 1:04x}", ("label", "word")]
             + wait_tx("t2") + ["255c 0004"] + wait_hc("h2") + ["157c 00b4 0001"]                     # a word, to P:(r0)+
             + [("dbra", 2, "word"), ("dbra", 3, "dsp"), "4cdf 1c0c"])
    return _asm68k(items)[0]


def set_frames(frames):
    """Builds with these escape frames from here on ([(frame type, parameters)], or None)."""
    global FRAMES
    FRAMES = sorted(frames) if frames else None


def table_base():
    return {"rack": 0x1C3B00, "rack303b": 0x1C3B20, "micro": 0x17C09C}[TARGET]


def entry(t):
    return (TABLE_MOVED if FRAMES else table_base()) + t * 0x30


def variant_type(frame, sub):
    """The internal type of a frame's variant."""
    index = [f for f, _ in FRAMES].index(frame)
    width = [f for f, _ in FRAMES].count(frame)
    assert 1 <= sub <= 32 * width and index + width <= 4
    return 128 + 32 * index + sub - 1


def frame_of(t):
    """(frame type, its parameters) of an internal type, or of a frame type; None for any other."""
    if not FRAMES:
        return None
    if t >= 128:
        return FRAMES[(t - 128) >> 5]
    return next((f for f in FRAMES if f[0] == t), None)


def _asm68k(items):
    """Hand-assembled 68k with labels: items are hex strings, ("label", name), ("bcc.s", opcode byte, name),
    ("dbra", register, name), ("lea.pc", opcode word, name) and ("idx.pc", opcode word, index register, name)."""
    size = lambda it: (len(bytes.fromhex(it.replace(" ", ""))) if isinstance(it, str) else
                       {"label": 0, "bcc.s": 2, "dbra": 4, "lea.pc": 4, "idx.pc": 4, "dbcc": 4}[it[0]])
    at, labels = 0, {}
    for it in items:
        if not isinstance(it, str) and it[0] == "label":
            labels[it[1]] = at
        at += size(it)
    out = bytearray()
    for it in items:
        if isinstance(it, str):
            out += bytes.fromhex(it.replace(" ", ""))
        elif it[0] == "bcc.s":
            d = labels[it[2]] - (len(out) + 2)
            assert -128 <= d <= 127 and d != 0
            out += bytes([it[1], d & 0xFF])
        elif it[0] == "dbra":
            out += bytes([0x51, 0xC8 + it[1]]) + ((labels[it[2]] - (len(out) + 2)) & 0xFFFF).to_bytes(2, "big")
        elif it[0] in ("lea.pc", "dbcc"):     # ("dbcc", opcode word with its register, name): a DBcc
            out += it[1].to_bytes(2, "big") + ((labels[it[2]] - (len(out) + 2)) & 0xFFFF).to_bytes(2, "big")
        elif it[0] == "idx.pc":
            d = labels[it[3]] - (len(out) + 2)
            assert 0 <= d <= 127
            out += it[1].to_bytes(2, "big") + bytes([it[2] << 4, d])
    return bytes(out), labels


def escape_code(frames, built=()):
    """The frames' 68k code, as (bytes, entry offsets). frames: [(frame type, variants, parameters)].
    scan (d1.w = a slot, a4 = the change mask): every instance in the slot's two tables of pointers (127 each,
      as the OS's own loop) that is a frame or a variant gets the type its custom value 0 asks for: 1..variants
      the variant's internal type if the build has it (built: the internal types it has, a bit each after the
      frames' table), anything else the frame. A frame listed at several indexes one after the other is that
      many blocks wide (32 subtypes a block): a variant in a later block is found by its own block's entry,
      which gives the frame's type, and then counted from the frame's first. If one changed, the mask gets what a new set of
      modules sets, so the OS links the slot again by itself: bits 4-7 for a patch arriving in packets (cables,
      prepare, compile: $11A8DC acts on them) and bit 0 for a live message and a patch loaded from a bank
      ($11A9DC compiles on it).
    hook91, in place of the section 91 handler's call of the reader: the reader, then scan.
    hook42, in place of the last three instructions of sub-command $42 (a module's custom values, live): they,
      then scan; the handler took a4 for the custom values, so the mask and the slot are the dispatcher's
      arguments, (14,a6) and (12,a6).
    init, in place of the end of the instance initialiser: the OS clears a new instance's name and parameter
      records and not its custom values, so a new frame instance gets its custom value 0 cleared (d3 = the
      type, a2 = the custom values), or what the RAM held would choose the variant.
    writer and params, in the module and parameter dump writers: a variant goes out as its frame's type."""
    slots = SLOTS[TARGET]
    # A patch arriving in packets whose module dumps came in an earlier packet is compiled and playing when its
    # custom values come: the packet road's own compile (bit 7) is for a slot that is not, and stops in the
    # middle of its uploads (found 2026-12-09: a patch of two packets with a common area, the subtypes in the
    # second). There the slot is linked again as a live change is, by the OS's routine for that, at once.
    relink = [
        "b9fc" + f"{osa(ESC_PACKET_MASK):08x}", ("bcc.s", 0x66, "other"),    # cmpa.l #the packets' mask,a4 / bne.s
        "302c 0002 0240 00c0", ("bcc.s", 0x66, "done"),                     # its module dumps are in this packet: their compile comes
        "3f2f 0006", "4eb9" + f"{osa(ESC_LIVE_COMPILE):08x}", "548f",        # move.w (6,sp),-(sp): the slot / jsr / addq.l #2,sp
        ("bcc.s", 0x60, "done"),
        ("label", "other")]
    items = [
        ("label", "hook91"),
        "3f2f 0008 2f2f 0006", "4eb9" + f"{osa(ESC_READER):08x}", "5c8f",   # the reader, its two arguments again
        "2f01 322f 000c", ("bcc.s", 0x61, "scan"), "221f 4e75",             # move.l d1,-(sp) / move.w (12,sp),d1 / bsr / move.l (sp)+,d1 / rts
        ("label", "hook42"),
        ESC_SITE_LIVE[1],
        "286e 000e 2f01 322e 000c", ("bcc.s", 0x61, "scan"), "221f 4e75",   # movea.l (14,a6),a4 / ... move.w (12,a6),d1
        ("label", "init"),
        ("lea.pc", 0x41FA, "table"),                                        # lea table(pc),a0
        ("label", "i1"), "1018", ("bcc.s", 0x67, "idone"),                  # move.b (a0)+,d0 / beq.s: the table's end
        "b600", ("bcc.s", 0x67, "iclr"), "5688", ("bcc.s", 0x60, "i1"),     # cmp.b d0,d3 / beq.s / addq.l #3,a0 / bra.s
        ("label", "iclr"), "4212",                                          # clr.b (a2)
        ("label", "idone"), ESC_SITE_INIT[1],
        ("label", "scan"),
        # The slot comes down the OS as a byte in a word: the OS's callers leave the word's high byte as their
        # register had it (the settings loader, $12875C in the 3.03b, starts its slot counter with clr.b d2, and main never
        # set d2: it is what the reset left there), and the OS's own code reads only the low byte. So does the
        # scan: the low byte, and no slot past D. With the whole word, a high byte that is not 0 made the scan
        # read at slots + $600000 and up, where no chip select answers: a real G1's CPU stops for good (the
        # hang at a quick restart, 2026-12-13).
        f"0241 00ff 0c41 {LAST_SLOT[TARGET]:04x} 6302 4e75",               # andi.w #$ff,d1 / cmpi.w #3,d1 (the Micro: #0) / bls.s / rts
        "48e7 f8f0",                                                        # movem.l d0-d4/a0-a3,-(sp)
        "0281 0000 ffff c2fc 6000", "0681" + f"{slots + 0x467A:08x}", "2241",   # a1 = the slot's poly pointers
        "7600 7401",                                                        # d3 = changed; d2: two tables
        ("label", "tbl"), "727e",                                           # moveq #126,d1
        ("label", "mod"), "2059 7000 1028 000e", ("bcc.s", 0x67, "next"),   # movea.l (a1)+,a0 / d0 = its type; none: next
        ("lea.pc", 0x45FA, "table"), "7800",                                # lea table(pc),a2 / moveq #0,d4: the frame's index
        "0c00 0080", ("bcc.s", 0x65, "byframe"),                            # cmpi.b #128,d0 / bcs.s
        "3800 0444 0080 ea4c 3004 e548 d4c0",                               # a variant: index = (type - 128) >> 5, a2 its entry
        "1012", ("lea.pc", 0x45FA, "table"), "7800",                        # its frame's type; then the frame's first entry (a wide frame has several)
        ("label", "byframe"), "4a12", ("bcc.s", 0x67, "next"),              # tst.b (a2) / beq.s: not a frame
        "b012", ("bcc.s", 0x67, "have"), "588a 5244", ("bcc.s", 0x60, "byframe"),   # cmp.b (a2),d0 / beq.s / next entry
        ("label", "have"),
        "302a 0002 47f0 0000 7000 1013", ("bcc.s", 0x67, "frame"),          # d0 = the custom value 0; 0: the frame
        "b02a 0001", ("bcc.s", 0x62, "frame"),                              # cmp.b (1,a2),d0 / bhi.s: past the variants
        "eb4c d044 0640 007f",                                              # 128 + 32 * index + value - 1
        "3800 e64c 0444 0010", ("lea.pc", 0x47FA, "built"), "0133 4000",    # a variant the build has? btst d0,(a3,d4.w): bit type & 7 of byte (type - 128) >> 3
        ("bcc.s", 0x66, "set"),                                             # bne.s; a subtype between two that are built is the frame, as one past the last
        ("label", "frame"), "1012",                                         # move.b (a2),d0
        ("label", "set"), "b028 000e", ("bcc.s", 0x67, "next"), "1140 000e 7601",   # a new type: write it, changed
        ("label", "next"), ("dbra", 1, "mod"),
        "d2fc 03f0", ("dbra", 2, "tbl"),                                    # adda.w: the common pointers
        "4a03", ("bcc.s", 0x67, "done"),
        *relink,
        "006c 03f1 0002",                                                   # ori.w #$03F1,(2,a4)
        ("label", "done"), "4cdf 0f1f 4e75",
        ("label", "writer"),
        "182c 000e", ("bcc.s", 0x6A, "wok"),                                # move.b (14,a4),d4 / bpl.s
        "7400 1404 0442 0080 ea4a e54a", ("idx.pc", 0x183B, 2, "table"),    # d4 = its frame's type
        ("label", "wok"), "1413 4e75",                                      # move.b (a3),d2 / rts
        ("label", "params"),
        "3f2f 0008 3f2f 0008 3f2f 0008", "4eb9" + f"{osa(ESC_TYPE_OF):08x}", "5c8f",
        "4a00", ("bcc.s", 0x6A, "pok"),                                     # tst.b d0 / bpl.s
        "7200 1200 0441 0080 ea49 e549", ("idx.pc", 0x103B, 1, "table"),    # d0 = its frame's type
        ("label", "pok"), "4e75",
        ("label", "table"),
    ]
    for frame, variants, params in frames:
        items.append(f"{frame:02x}{variants:02x}{0x24 + 8 * params:04x}")   # the frame, its variants, its custom values' offset
    items.append("0000")
    # which internal types the build has, a bit each (128-255): a frame's subtypes need not be one after the other
    items += [("label", "built"), bytes(sum(1 << b for b in range(8) if 128 + 8 * i + b in built) for i in range(16)).hex()]
    return _asm68k(items)


def words(*ws):
    return b"".join(w.to_bytes(4, "big") for w in ws)


class Build:
    """The new types' data, laid out from FREE on, and the routine that registers them."""

    def __init__(self, rom):
        self.rom = rom
        self.at = FREE
        self.blocks = []        # (RAM address, bytes)
        self.register = []      # each type's registration, data for the routine run at boot (finish)
        self.boot = []          # 68k code run at boot after the types are registered (the libraries' upload)
        self.types = []
        self.specs = {}         # type: (parameter maximums, inputs, outputs), what NME must say
        self.calls = {}         # a jsr's address: (the OS's target, ours), see redirect_call
        self.edits = []         # (address, the bytes expected there, the new ones): the frames' and the libraries' changes to the OS
        self.libs = {}          # a DSP library's source: (its address in P, its entries {name: address}, its words)
        self.lib_at = P_END     # the libraries grow down from the top of program memory
        self.variants = {}      # a frame's type: its highest subtype built
        self.fields = {}        # type: the fields add_type gave it (alias)
        self.laws = {}          # (audio, a transform): its one routine (SHARED_PARAMS)
        self.shared00 = self.shared04 = self.shared10 = None
        self.flash_at = DATA_FLASH
        self.flash_blocks = []  # (flash address, bytes): data left in the flash (PACKOS)
        self.stored = None      # finish: [(flash address, bytes)] to store after the packed OS (PACKOS)

    def rom_bytes(self, addr, n):
        return self.rom[ram_to_rom(addr):ram_to_rom(addr) + n]

    def put(self, data):
        data = bytes(data) + b"\0" * (len(data) & 1)
        addr = self.at
        self.blocks.append((addr, data))
        self.at += len(data)
        assert self.at <= (TABLE_MOVED if FRAMES else FREE_END)
        return addr

    def put_flash(self, data):
        """Data that is only read (DSP words, X data): in the package, or with a packed OS (PACKOS) left in
        the flash, where the OS reads it as it reads the package's."""
        if not (PACKOS_DATA and TARGET != "micro"):
            return self.put(data)
        data = bytes(data) + b"\0" * (len(data) & 1)
        addr = self.flash_at
        self.flash_blocks.append((addr, data))
        self.flash_at += len(data)
        assert self.flash_at <= DATA_FLASH_END
        return addr

    def put_once(self, data):
        """Read-only data that more than one module may ask for (a knob's law as a table): stored once."""
        once = self.__dict__.setdefault("once", {})
        key = bytes(data)
        if key not in once:
            once[key] = self.put_flash(key)
        return once[key]

    def get(self, addr, n):
        """n bytes of the package, put there earlier."""
        for at, data in self.blocks + self.flash_blocks:
            if at <= addr and addr + n <= at + len(data):
                return data[addr - at:addr - at + n]
        raise KeyError(f"${addr:06X} is not in the package")

    def alias(self, real, new_type):
        """A type with a number of its own (real), as a frame's variant too (new_type, internal): the same
        module under a second name, to show that any type runs as a variant, control rate and audio rate,
        with LEDs, with parameters narrower than 7 bits. Nothing of it is built twice: the variant's entry is
        the real type's, copied at boot, with what a frame asks of a variant put in: the frame's number of
        parameters (the real ones first, with their names and maximums; in a patch each is 7 bits wide, as
        the frame's, and the maximum still holds the value), one custom value and the record's size with
        them, and a +$04 that answers as for no routine for the parameters past its own when the type has
        the OS's (a donor's), which knows nothing of them.
        Not for a type whose own 68k code asks for its type number (Note Out, CtrlSend)."""
        frame = frame_of(new_type)
        assert new_type >= 128 and frame, "an alias is a frame's variant"
        f = self.fields[real]
        maxima, n_in, n_out = self.specs[real]
        n, total = len(maxima), frame[1]
        assert n <= total and 0x28 in f and (not n or 0x1C in f), (real, n, total, sorted(f))
        self.variants[frame[0]] = max(self.variants.get(frame[0], 0), (new_type - 128 - 32 * [f for f, _ in FRAMES].index(frame[0]) + 1))
        fields = {0x18: (total << 24) | (n_in << 16) | (n_out << 8)}
        table = self.get(f[0x1C], 12 * n) if n else b""
        assert [table[12 * i + 11] for i in range(n)] == list(maxima)
        fields[0x1C] = self.put(table + param_table([("-", 127)] * (total - n)))
        desc = bytearray(self.get(f[0x28], 0x30))
        assert desc[0x0A:0x0C] == b"\0\0" and int.from_bytes(desc[0x24:0x26], "big") == record_words(n)
        desc[0x0A:0x0C] = (1).to_bytes(2, "big")                                   # custom values: the subtype
        desc[0x24:0x26] = ((0x24 + 8 * total + 1 + 1) // 2).to_bytes(2, "big")     # the record, with them
        fields[0x28] = self.put(desc)
        if 0x04 not in f:
            fields[0x04] = self.put(m68k(
                "226f 0004",                           # movea.l (4,sp),a1
                "0c29", f"{n:04x}", "0004",            # cmpi.b #n,(4,a1)      which parameter
                "6508",                                # bcs.s own
                "203c 0010c49c 4e75",                  # move.l #$10C49C,d0 / rts: as for no routine
                "2079", f"{entry(real) + 4:08x}",      # own: movea.l real's +$04,a0
                "4ed0"))                               # jmp (a0)
        self.specs[new_type] = ([127] * total, n_in, n_out)
        self.add_type(new_type, real, fields)

    def library(self, path):
        """A DSP library's entries {name: address in P}; the first module that names it places it."""
        path = os.path.realpath(path)       # one file, one library, however a module spells its way there
        if path not in self.libs:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import dspasm
            code, marks, _ = dspasm.assemble(path)
            assert not any(k.startswith("jsr:") for k in marks), "a library does not call a library"
            self.lib_at -= len(code)
            self.libs[path] = (self.lib_at, {k: self.lib_at + v[0] for k, v in marks.items()}, code)
        return self.libs[path][1]

    def _libraries(self):
        """The libraries' part of the build: their words into the package, the routine that sends them to
        every DSP into the registration, and their size off the allocator's two checks of a DSP's P words."""
        code = [w for at, _, ws in sorted(self.libs.values()) for w in ws]     # from the lowest address up
        data = self.put_flash(words(*code))
        self.boot.append(library_upload(self.lib_at, data, len(code)))
        for site in P_BUDGET_SITES:
            self.edits.append((osa(site), bytes.fromhex(f"0c80{P_BUDGET:08x}"), bytes.fromhex(f"0c80{P_BUDGET - len(code):08x}")))

    def add_type(self, new_type, donor, fields):
        """new_type gets donor's 48-byte entry with some fields replaced {offset: long}."""
        internal = new_type >= 128      # a frame's variant: a type no patch carries (escape frames)
        assert internal and FRAMES or new_type in FREE_TYPES, f"type {new_type} is not free"
        assert new_type not in self.types, f"type {new_type} is taken already"
        # +$2C: the parameters in the order the panel's Edit mode shows them, one byte each. Taken from
        # the donor it was its list (the ClkDiv's donor default is 0 and 10), so a G1's own panel showed
        # only those of ours (issue #6): every type with its own count gets 0, 1, 2... of its own.
        if 0x18 in fields:
            fields[0x2C] = self.put(bytes(range(fields[0x18] >> 24)) or b"\0")
        # The type, its donor, then each field as its offset (word) and value (long), and -1: what
        # the registration routine (REGISTER, in finish) reads. A table, not code a type: 6 bytes a
        # field and not 10, which the update's room needs.
        data = new_type.to_bytes(2, "big") + donor.to_bytes(2, "big")
        for off, val in sorted(fields.items()):
            data += off.to_bytes(2, "big") + val.to_bytes(4, "big")
        self.register.append(data + b"\xff\xff")
        self.types.append(new_type)
        self.fields[new_type] = dict(fields)

    def redirect_call(self, at, old_target, new_target):
        """Points the OS's `jsr old_target.l` at `at` to new_target, a routine in the package that
        calls old_target itself. One module a call: two would need to chain."""
        at, old_target = osa(at), osa(old_target)
        assert at not in self.calls, f"the call at ${at:06X} is taken already"
        self.calls[at] = (old_target, new_target)

    def chain_call(self, at, old_target, code):
        """redirect_call for any number of modules: code (a routine whose first instruction is
        `jsr old_target.l`, the call it replaces) goes into the package and the call at `at` is
        pointed at it. When another module has taken the call already, this routine's first call
        is patched to go to that one instead, so each runs in turn and the OS's own call runs
        first of all."""
        at, old_target = osa(at), osa(old_target)
        code = bytearray(relocate_code(code))
        assert code[:2] == b"\x4e\xb9" and int.from_bytes(code[2:6], "big") == old_target, \
            "a chained routine starts with jsr to the call it replaces"
        if at in self.calls:
            code[2:6] = self.calls[at][1].to_bytes(4, "big")
        self.calls[at] = (old_target, self.put(bytes(code)))

    def patches(self):
        """The redirected calls, as (address, old bytes, new bytes) of each jsr's target."""
        return [(at + 2, old.to_bytes(4, "big"), new.to_bytes(4, "big"))
                for at, (old, new) in sorted(self.calls.items())]

    def finish(self):
        """Returns ([(RAM address in the image, bytes)], hook, installable): the package with its
        registration routine at the end, and a bootstrap that copies it to RUN and calls it. In
        the update's room as it is if it fits; else packed (tools/lz.py), with the bootstrap
        unpacking it (tools/unlz.s); else in the emulator-only layout."""
        if FRAMES:
            self._frames()
        if self.libs:
            self._libraries()
        if TARGET == "micro" and (HELLO or LABEL):
            self._micro_start()
        else:
            if HELLO:
                self._hello()
            if LABEL:
                self._label()
        if not POLL_EVERY_TURN and osa(MAIN_LOOP_CALL) in self.calls:
            self._poll_gate()
        if not READ_WAITS and not (READ_DIAG and TARGET == "micro"):   # (the diagnostic prints on an LCD)
            self._bounded_reads()
        reg = self.put(register_routine() + b"".join(self.register) + b"\xff\xff")
        if self.boot:       # the types first, then what else there is to do at boot
            reg = self.put(bytes.fromhex("4eb9") + reg.to_bytes(4, "big") + b"".join(self.boot) + bytes.fromhex("4e75"))
        package = b"".join(data for _, data in self.blocks)
        assert len(package) == self.at - RUN
        call = m68k("4eb9", f"{LIST_LAST_TARGET:08x}")   # jsr $143350: the call it replaces
        done = m68k("4eb9", f"{reg:08x}",                # jsr registration
                    "4e75")                              # rts
        sector6 = os.environ.get("G1MODS_SECTOR6") == "1" and TARGET != "micro"
        if PACKOS:
            # the Micro: the whole package after its packed OS, nothing left in the flash (MICRO_RUN)
            pkg_flash = MICRO_PKG_FLASH if TARGET == "micro" else PKG_FLASH
            assert len(package) <= (STAGE_END - 0x100000 + FLASH_OS if TARGET == "micro" else DATA_FLASH) - pkg_flash
            assert TARGET != "micro" or not self.flash_blocks
            if PACKOS_DATA and TARGET != "micro" and os.environ.get("G1MODS_ERASE_WAITS") != "0":
                for site in ERASE_SITES:
                    self.edits.append((osa(site), bytes.fromhex("4eb9") + osa(ERASE_LEFT).to_bytes(4, "big"),
                                       bytes.fromhex("4eb9") + osa(ERASE_WAITS).to_bytes(4, "big")))
            boot = call + m68k("41f9", f"{pkg_flash:08x}",           # lea the package (flash),a0
                               "43f9", f"{RUN:08x}",                 # lea RUN,a1
                               "203c", f"{len(package):08x}",        # move.l #length,d0
                               "12d8 5380 66fa") + done              # move.b (a0)+,(a1)+ / subq.l #1,d0 / bne
            boot += bytes.fromhex("4e71") * ((BOOT_LEN - len(boot)) // 2)   # nop
            assert len(boot) == BOOT_LEN
            self.stored = [(pkg_flash, package)] + self.flash_blocks
            return [(BOOT, boot)], self._hook(BOOT), True
        if len(package) <= ROOM and not sector6:
            boot = call + copy_routine(FLASH_OS + STAGE - 0x100000, package) + done
            boot += bytes.fromhex("4e71") * ((BOOT_LEN - len(boot)) // 2)   # nop
            return [(STAGE, package), (BOOT, boot)], self._hook(BOOT), True
        packed = lz.pack(package)
        assert lz.unpack(packed, len(package)) == package
        at = (STAGE_END - 40 - len(UNLZ)) & ~1
        stored = STAGE if STAGE + len(packed) <= at and not sector6 else SECTOR6
        head = call + m68k("2f0a",                                   # move.l a2,-(sp)
                           "41f9", f"{FLASH_OS + stored - 0x100000:08x}",   # lea packed (flash),a0
                           "43f9", f"{RUN:08x}",                     # lea RUN,a1
                           "45f9", f"{RUN + len(package):08x}",      # lea RUN+length,a2
                           "6100 000c",                              # bsr.w unlz
                           "245f") + done                            # movea.l (sp)+,a2
        assert len(head) == 40      # the bsr's displacement: unlz right after
        boot = head + UNLZ
        assert at == (STAGE_END - len(boot)) & ~1
        if stored == STAGE:
            return [(STAGE, packed), (at, boot)], self._hook(at), True
        if TARGET != "micro" and SECTOR6 + len(packed) <= SECTOR6_END:
            return [(SECTOR6, packed), (at, boot)], self._hook(at), True
        (s1, e1), (s2, e2) = EMU_STAGES
        first, rest = package[:e1 - s1 - BOOT_LEN], package[e1 - s1 - BOOT_LEN:]
        assert len(rest) <= e2 - s2, f"the package ({len(package)} bytes) does not fit the stages"
        boot = call + copy_routine(s1 + BOOT_LEN, first) + (
            copy_routine(s2, rest, RUN + len(first)) if rest else b"") + done
        assert len(boot) <= BOOT_LEN
        boot += bytes.fromhex("4e71") * ((BOOT_LEN - len(boot)) // 2)   # nop
        blocks = [(s1 + BOOT_LEN, first)] + ([(s2, rest)] if rest else [])
        return blocks + [(s1, boot)], self._hook(s1), False

    def _hello(self):
        """G1MODS_HELLO=1: system/hello's screens in the OS's start message. The delay routine and the synth's
        name are read off the image (the jsr before the site, the pea at it), so one source serves every OS."""
        assert TARGET != "micro", "no start screen on the Micro yet"
        site = osa(HELLO_SITE)
        o = ram_to_rom(site)
        old = bytes(self.rom[o:o + 8])
        assert old[:4] == bytes.fromhex("42574879") and bytes(self.rom[o - 6:o - 4]) == b"\x4e\xb9", old.hex()
        code = open(HELLO_CODE, "rb").read()
        for mark, value in ((0x5A5A0002, bytes(self.rom[o - 4:o])), (0x5A5A0004, old[4:8]),
                            (0x5A5A0006, (site + 8).to_bytes(4, "big"))):
            m = mark.to_bytes(4, "big")
            assert code.count(m) == 1
            code = code.replace(m, value)
        at = self.put(code)
        self.edits.append((site, old, bytes.fromhex("4ef9") + at.to_bytes(4, "big") + bytes.fromhex("4e71")))

    def _poll_gate(self):
        """The main loop's chain of polls at most once every POLL_TICKS of the OS's tick (see TICK)."""
        tick = osa(TICK)
        o = ram_to_rom(osa(TICK_READ) if TARGET == "micro" else TICK_READ)   # the rack's and the 3.03b's at one place
        assert bytes(self.rom[o:o + 2]) == bytes.fromhex("2439") and int.from_bytes(self.rom[o + 2:o + 6], "big") == tick, \
            "the timer interrupt does not read the tick where it is expected"
        at = osa(MAIN_LOOP_CALL)
        first, chain = self.calls[at]
        gate = self.put(_asm68k([
            ("lea.pc", 0x41FA, "last"),                 # lea last(pc),a0
            "2039" + f"{tick:08x}",                     # move.l TICK,d0
            "2200 9290",                                # move.l d0,d1 / sub.l (a0),d1: ticks since the chain last ran
            "0c81" + f"{POLL_TICKS:08x}",               # cmpi.l #POLL_TICKS,d1
            ("bcc.s", 0x65, "skip"),                    # bcs.s: not yet
            "2080",                                     # move.l d0,(a0)
            "4ef9" + f"{chain:08x}",                    # jmp the chain (its first routine calls the OS's)
            ("label", "skip"), "4ef9" + f"{first:08x}", # jmp the OS's own call
            ("label", "last"), "00000000"])[0])
        self.calls[at] = (first, gate)

    def _bounded_reads(self):
        """Every jsr to the OS's X read in the package to read_x_bounded (see READ_X)."""
        read, ports = osa(READ_X), osa(READ_X_PORTS)
        o = ram_to_rom(read)
        assert bytes(self.rom[o:o + 36]) == bytes.fromhex("2f0a 7000 102f 0009 207c" + f"{ports:08x}" + "2470 0400 256f 000a 0004"
                                                         "157c 00bf 0001 157c 00bb 0001"), "the OS's X read is not what it was"
        call = bytes.fromhex("4eb9") + read.to_bytes(4, "big")
        if not any(call in data for _, data in self.blocks):
            return
        bounded = self.put(relocate_code(open(READ_CODE, "rb").read()))
        target = bytes.fromhex("4eb9") + bounded.to_bytes(4, "big")
        n = 0
        for i, (at, data) in enumerate(self.blocks):
            if at != bounded and call in data:
                n += data.count(call)
                self.blocks[i] = (at, data.replace(call, target))
        self.bounded_reads = n

    def _micro_start(self):
        """G1MODS_HELLO=1 and/or G1MODS_LABEL on the Micro: system/hello/micro.s before its "3.0". The OS's
        addresses it needs are read off the image: the delay (the start routine keeps it in a2), the call it goes
        on into, and that routine's font and display buffer."""
        assert TARGET == "micro"
        site = MICRO_START_SITE
        o = ram_to_rom(site)
        start = ram_to_rom(0x1013F6)
        assert bytes(self.rom[start:start + 8]) == bytes.fromhex("4e56ffec48e72030"), "not the Micro's start routine"
        assert bytes(self.rom[start + 8:start + 10]) == bytes.fromhex("247c")      # movea.l #delay,a2
        delay = bytes(self.rom[start + 10:start + 14])
        old = bytes(self.rom[o:o + 6])
        assert bytes(self.rom[o - 4:o]) == bytes.fromhex("486effee") and old[:2] == bytes.fromhex("4eb9"), old.hex()
        show = int.from_bytes(old[2:], "big")       # jsr show(string, blink): "30" in the OS
        s = self.rom_bytes(show, 0x2A)
        # movea.l #font,a4 at +8; move.b (a4,d0.l),buffer at +$22 (the left digit's byte, the right one's after it)
        assert s[0x08:0x0A] == bytes.fromhex("287c") and s[0x22:0x26] == bytes.fromhex("13f40800"), s.hex()
        font, buf = s[0x0A:0x0E], s[0x26:0x2A]
        text = "G1-Mods" + (f" {LABEL}" if LABEL else "")
        assert all(32 <= ord(c) < 127 for c in text) and len(LABEL or "") <= 8, \
            f"G1MODS_LABEL {LABEL!r}: at most 8 printable characters (as on the rack)"
        code = open(MICRO_START_CODE, "rb").read()
        for mark, value in ((0x5A5A0002, delay), (0x5A5A0006, old[2:]), (0x5A5A0008, font), (0x5A5A000A, buf)):
            m = mark.to_bytes(4, "big")
            assert code.count(m) == (2 if mark == 0x5A5A0002 else 1), hex(mark)
            code = code.replace(m, value)
        at = self.put(code + bytes([2 if HELLO else 0]) + f" {text} ".encode() + b"\0")
        self.edits.append((site, old, bytes.fromhex("4eb9") + at.to_bytes(4, "big")))

    def _label(self):
        """G1MODS_LABEL: the start message's version line as "G1-Mods <label>"."""
        assert TARGET != "micro", "no label on the Micro yet"
        fmt = f"G1-Mods {LABEL}"
        assert len(fmt) <= 16 and "%" not in LABEL, f"G1MODS_LABEL {LABEL!r}: at most 8 characters, no %"
        site = osa(LABEL_SITE)
        o = ram_to_rom(site)
        old = bytes(self.rom[o:o + 6])
        assert old[:2] == bytes.fromhex("4879") and self.rom_bytes(int.from_bytes(old[2:], "big"), 9) == b"V%d.%02d\0", old.hex()
        at = self.put(fmt.encode() + b"\0")
        self.edits.append((site, old, bytes.fromhex("4879") + at.to_bytes(4, "big")))

    def _frames(self):
        """The escape frames' part of the build: their code into the package, the OS's five places pointed at
        it, and the type table moved (every movea.l #imm,An with its immediate in the table)."""
        code, at = escape_code([(f, self.variants.get(f, 0), p) for f, p in FRAMES], {t for t in self.fields if t >= 128})
        base = self.put(code)
        self.redirect_call(ESC_SITE_91, ESC_READER, base + at["hook91"])
        self.redirect_call(ESC_SITE_PARAMS, ESC_TYPE_OF, base + at["params"])
        for (site, old), op, name in ((ESC_SITE_LIVE, "4eb9", "hook42"), (ESC_SITE_INIT, "4ef9", "init"),
                                      (ESC_SITE_WRITER, "4eb9", "writer")):
            self.edits.append((osa(site), bytes.fromhex(old.replace(" ", "")),
                               bytes.fromhex(op + f"{base + at[name]:08x}")))
        old_base, n = table_base(), 0
        for addr in range(0x100000, 0x15E000 + 0x20, 2):
            o = ram_to_rom(addr)
            if self.rom[o] & 0xF1 == 0x20 and self.rom[o + 1] == 0x7C:
                v = int.from_bytes(self.rom[o + 2:o + 6], "big")
                if old_base <= v < old_base + 128 * 0x30:
                    self.edits.append((addr + 2, v.to_bytes(4, "big"), (v - old_base + TABLE_MOVED).to_bytes(4, "big")))
                    n += 1
        assert n == 183, f"{n} references to the type table, not 183"

    @staticmethod
    def _hook(at):
        return osa(LIST_LAST_JSR) + 2, osa(LIST_LAST_TARGET).to_bytes(4, "big"), at.to_bytes(4, "big")


def copy_routine(src, data, dst=None):
    """68k: copies len(data) bytes from src to RUN, or to dst (a1 runs on when dst is given: where the copy before
    it ended)."""
    return m68k("41f9", f"{src:08x}",                              # lea src,a0
                *(("43f9", f"{RUN:08x}") if dst is None else ()),   # lea RUN,a1
                "303c", f"{len(data) - 1:04x}",                    # move.w #n-1,d0
                "12d8",                                            # move.b (a0)+,(a1)+
                "51c8 fffc")                                       # dbra d0,*-2


def param_table(params):
    """The OS's parameter table of a type (+$1C): 12 bytes per parameter, 11 of name and the
    maximum value. The OS reads the maximum to know each parameter's width in a patch, so it must
    match the editor's (NME takes the width from modules.xml's maxValue)."""
    out = b""
    for name, maximum in params:
        assert len(name) <= 11
        out += name.encode("ascii").ljust(11, b"\0") + bytes([maximum])
    return out


def mixer3_variant(b, new_type, code=None, code_patch=None, x_words=None, y_words=None, io=None,
                   params=None):
    """A type built on the Mixer (3) (type 19): its routines (level curve, parameters written to
    X[0], Y[0], X[1], inputs patched at words 1, 3, 4 and the output at word 7) with code of our
    own or the Mixer's with some words changed, and maybe other X/Y counts, other numbers of
    parameters, inputs and outputs (io) and a parameter table of its own. Code longer than 8 words goes on its own, with a copy of
    the connection routine that patches the output at its last word."""
    src = osa(0x14937E)   # its data: +$2C, descriptor (+$28), X/Y data, code, +$24 and its two offset bytes
    fields = {}
    code_at = None
    if params:
        fields[0x1C] = b.put(param_table(params))
    if code and len(code) != 8:
        conn = bytearray(b.rom_bytes(osa(0x131B94), 0x8E))   # the Mixer (3)'s +$0C
        at = conn.find(bytes.fromhex("3f3c0007"))      # move.w #7,-(sp): the output's word
        assert at > 0 and conn[-2:] == bytes.fromhex("4e75")
        conn[at + 2:at + 4] = (len(code) - 1).to_bytes(2, "big")
        fields[0x0C] = b.put(conn)
        code_at = b.put_flash(words(*code))
    block = bytearray(b.rom_bytes(src, 0x8A))
    new = b.at
    for i, off in enumerate((0x44, 0x4C, 0x50)):       # +$24's pointers into the block
        at = 0x70 + 4 * i
        assert int.from_bytes(block[at:at + 4], "big") == src + off
        block[at:at + 4] = (new + off).to_bytes(4, "big")
    desc = 4
    if code_at:
        block[0x78:0x7C] = code_at.to_bytes(4, "big")                      # audio code pointer
        block[desc + 0x02:desc + 0x04] = (len(code) - 1).to_bytes(2, "big")  # audio cycles
        block[desc + 0x16:desc + 0x18] = len(code).to_bytes(2, "big")        # audio P words
    elif code:
        block[0x50:0x70] = words(*code)
    for index, (old, val) in (code_patch or {}).items():
        at = 0x50 + 4 * index
        assert block[at:at + 4] == words(old), f"code word {index}"
        block[at:at + 4] = words(val)
    for off, count in ((0x0E, x_words), (0x12, y_words)):   # audio X and Y counts
        if count is not None:
            block[desc + off:desc + off + 2] = count.to_bytes(2, "big")
    if io:                                                   # its record, by its parameters
        block[desc + 0x24:desc + 0x26] = record_words(io[0]).to_bytes(2, "big")
    assert block[0x88:0x8A] == bytes.fromhex("feff")   # audio part's nop 2 from the end
    assert b.put(block) == new
    fields.update({0x24: new + 0x70, 0x28: new + 0x04, 0x2C: new + 0x00})
    if io:
        fields[0x18] = (io[0] << 24) | (io[1] << 16) | (io[2] << 8)   # parameters, inputs, outputs
    io = io or (3, 3, 1)
    if params and any(m < 127 for _, m in params):
        fields[0x10] = mixer3_morph_law(b, [i for i, (_, m) in enumerate(params) if m < 127],
                                        max(m for _, m in params if m < 127))
    b.specs[new_type] = ([m for _, m in params] if params else [127] * io[0], io[1], io[2])
    b.add_type(new_type, 19, fields)


def mixer3_morph_law(b, switches, top):
    """The +$10 of a type built on the Mixer (3) with switches among its parameters (Mix1-1A's Ch 1). The
    Mixer's +$10 ($131B70) gives its level curve's law, $115486: a table of 32 words a step, moved through
    smoothly, right for a level and wrong for a switch, which it turned on a third of the way through a
    morph from 0 to 1 (the morph check, 2026-12-15: Y word $00045B at 48 where the hand gives 0). A
    parameter in `switches` gets $11554C, the OS's law that steps through a table of one word a value,
    with a table of the Mixer's own words for the values 0..top (every 32nd of its curve, which is what
    the Mixer's +$00 gives a value); the others keep the Mixer's law."""
    mask = sum(1 << i for i in switches)
    assert switches and max(switches) < 32
    table = b.put(b"".join(b.rom_bytes(osa(0x156A3C) + 4 * 32 * v, 4) for v in range(top + 1)))
    code, _ = _asm68k([
        "206f 0004",                         # movea.l (4,sp),a0      the place
        "7000 1028 0004",                    # moveq #0,d0 / move.b (4,a0),d0: which parameter
        f"223c {mask:08x}",                  # move.l #switches,d1
        "0101",                              # btst d0,d1
        ("bcc.s", 0x67, "level"),            # beq.s level
        "4e56 0000",                         # link a6,#0
        "102e 000d 3f00",                    # move.b (13,a6),d0 / move.w d0,-(sp)   the range
        "102e 000f 3f00",                    # move.b (15,a6),d0 / move.w d0,-(sp)   the base
        "2f2e 0010",                         # move.l (16,a6),-(sp)                   the state
        f"4879 {table:08x}",                 # pea table
        f"4eb9 {osa(0x11554C):08x}",         # jsr $11554C
        "4e5e 4e75",                         # unlk a6 / rts
        ("label", "level"),
        f"4ef9 {osa(0x131B70):08x}"])        # jmp the Mixer's +$10
    return b.put(code)


def register_routine():
    """Registers every new type at boot, from the table that follows it (Build.add_type): for each,
    marks it registered ($10DC42), copies its donor's 48-byte entry into its own and writes its
    fields. Assembled with GNU as from:

            movem.l %d2/%a2,-(%sp)
            lea     table(%pc),%a2
    next:   move.w  (%a2)+,%d2              | the type; -1 ends
            bmi.s   end
            cmpi.w  #128,%d2                | (in a build with escape frames only: a variant's internal
            bcc.s   2f                      |  type is past the OS's 128 bytes of registered types)
            move.w  %d2,-(%sp)
            jsr     0x10DC42                | mark it registered
            addq.l  #2,%sp
    2:      lea     ENTRY0,%a1              | the type table
            lea     (%a1),%a0
            mulu.w  #0x30,%d2
            adda.l  %d2,%a1                 | its entry
            move.w  (%a2)+,%d0              | the donor's
            mulu.w  #0x30,%d0
            adda.l  %d0,%a0
            moveq   #11,%d0
    1:      move.l  (%a0)+,(%a1)+           | copy the 48 bytes
            dbra    %d0,1b
            lea     -48(%a1),%a1
    field:  move.w  (%a2)+,%d0              | its offset; -1 ends the type
            bmi.s   next
            move.l  (%a2)+,(%a1,%d0.w)
            bra.s   field
    end:    movem.l (%sp)+,%d2/%a2
            rts
    table:
    """
    table, end, skip, nxt = ("0048", "6b3c", "0c420080 640a", "6bc6") if FRAMES else ("0042", "6b36", "", "6bcc")
    code = m68k("48e72020 45fa", table, "341a", end, skip, "3f02 4eb90010dc42 548f 43f9", f"{entry(0):08x}",
                "41d1 c4fc0030 d3c2 301a c0fc0030 d1c0 700b 22d8 51c8fffc 43e9ffd0 301a", nxt,
                "239a0000 60f6 4cdf0404 4e75")
    assert len(code) == int(table, 16) + 6     # the lea's displacement: the table right after
    return code


def m68k(*parts):
    """Concatenates hex strings of hand-assembled 68k code. Written in the rack ROM's addresses: for the
    Micro, the operand of every `jsr` (4eb9) and `move.l #,d0` (203c) that names an OS routine is
    translated, and one that is not in MICRO_ADDR stops the build instead of calling the wrong place."""
    h = "".join(parts).replace(" ", "").lower()
    if TARGET == "rack":
        return bytes.fromhex(h)
    out = []
    i = 0
    while i < len(h):
        word = h[i:i + 4]
        out.append(word)
        i += 4
        if word in ("4eb9", "203c") and i + 8 <= len(h):
            value = int(h[i:i + 8], 16)
            if 0x100000 <= value < 0x15E000:
                out.append(f"{osa(value):08x}")
                i += 8
    return bytes.fromhex("".join(out))


def led_routine(x_word, on_when_set=True, audio=False, above=0, zero=False):
    """A plain LED's value routine, for $116832: reads the module's X word through the DSP's host
    port ($10C32E, address = the X bases of its two records, word at +8 of each, + x_word) and
    returns 1 when it is above 0 (or when it is not), as a G1 logic signal is high: a gate's raw value
    from a bipolar LFO is not 0 on its low half either. Its frame is the CtrlSeq's step routine's.
    audio: an audio type's (registered with $116874 and part 0): the X base is the voice area's start, the
    word at +4 of the first record, plus the module's place in it, the word at +6 of the second (measured in
    G1-Emu's X dumps: a StrikeFold after an OscA at $6C, the records' +4 $60 and +6 $0C; a Kick8 alone at
    $60, its +6 0).
    above: the LED is lit when the word is above this (24 bits, signed) instead of above 0.
    zero: the LED is lit when the word is 0 and dark for any other value (the PLL's: the word is how far the
    count of its oscillator's wraps is from one)."""
    fields = ("0004", "0006") if audio else ("0008", "0008")
    return m68k("48e7 2030",          # movem.l d2/a2-a3,-(sp)
                "246f 0010",          # movea.l (16,sp),a2
                "266f 0014",          # movea.l (20,sp),a3
                "7000 302a", fields[0],   # moveq #0,d0 / move.w (8,a2),d0 (audio: 4)
                "7200 322b", fields[1],   # moveq #0,d1 / move.w (8,a3),d1 (audio: 6)
                "d081",               # add.l d1,d0
                "0680", f"{x_word:08x}",  # addi.l #x_word,d0
                "2f00",               # move.l d0,-(sp)       the address
                "7000 1012 3f00",     # moveq #0,d0 / move.b (a2),d0 / move.w d0,-(sp)   the DSP (d0 held the address)
                "4eb9 0010c32e",      # jsr $10C32E           read X
                "5c8f",               # addq.l #6,sp
                "e188",               # lsl.l #8,d0             the 24-bit word, its sign at the top
                f"0c80 {(above << 8) & 0xFFFFFFFF:08x}" if above else "4a80",   # cmpi.l #above,d0 / tst.l d0
                "57c0" if zero else "5ec0" if on_when_set else "5fc0",   # seq d0 / sgt d0 / sle d0
                "0280 00000001",      # andi.l #1,d0
                "4cdf 0c04",          # movem.l (sp)+,d2/a2-a3
                "4e75")               # rts


def value_routine(x_word, maximum):
    """A led-array's value routine, for $1169BA: reads the module's X word as led_routine does and
    returns it as it is (a step, 0..maximum), or 16 (no LED lit) when it is out of range, as
    the CtrlSeq's does."""
    return m68k("48e7 2030",          # movem.l d2/a2-a3,-(sp)
                "246f 0010",          # movea.l (16,sp),a2
                "266f 0014",          # movea.l (20,sp),a3
                "7000 302a 0008",     # moveq #0,d0 / move.w (8,a2),d0
                "7200 322b 0008",     # moveq #0,d1 / move.w (8,a3),d1
                "d081",               # add.l d1,d0
                "0680", f"{x_word:08x}",  # addi.l #x_word,d0
                "2f00",               # move.l d0,-(sp)       the address
                "1012 3f00",          # move.b (a2),d0 / move.w d0,-(sp)   the DSP
                "4eb9 0010c32e",      # jsr $10C32E           read X
                "5c8f",               # addq.l #6,sp
                "0c80", f"{maximum:08x}",  # cmpi.l #maximum,d0
                "6302",               # bls.s +2              in range: as it is
                "7010",               # moveq #16,d0          out of range: none
                "4cdf 0c04",          # movem.l (sp)+,d2/a2-a3
                "4e75")               # rts


def bits_routine(x_word, mask):
    """A meter's value routine, for $1169BA, that sends bits: reads the module's X word as
    led_routine does and returns it masked. The OS sends the word's low 7 bits and the next 7 as
    the meter's two values (NOTES.md), so up to 14 bits; NME's led-array with `bits` lights one
    LED a bit."""
    return m68k("48e7 2030",          # movem.l d2/a2-a3,-(sp)
                "246f 0010",          # movea.l (16,sp),a2
                "266f 0014",          # movea.l (20,sp),a3
                "7000 302a 0008",     # moveq #0,d0 / move.w (8,a2),d0
                "7200 322b 0008",     # moveq #0,d1 / move.w (8,a3),d1
                "d081",               # add.l d1,d0
                "0680", f"{x_word:08x}",  # addi.l #x_word,d0
                "2f00",               # move.l d0,-(sp)       the address
                "1012 3f00",          # move.b (a2),d0 / move.w d0,-(sp)   the DSP
                "4eb9 0010c32e",      # jsr $10C32E           read X
                "5c8f",               # addq.l #6,sp
                "0280", f"{mask:08x}",  # andi.l #mask,d0
                "4cdf 0c04",          # movem.l (sp)+,d2/a2-a3
                "4e75")               # rts


def connection_routine(inputs, outputs, part=1, led=None, meter=None, masters=()):
    """A type's +$0C: patches each input's address into its code words ({input: [words]}) with
    $124202, and every output's ([(output, word)]) with $1243DA, like Clavia's (CompareAB's,
    ClkDivFix's). part: 0 audio, 1 control. Branches are word-sized, resolved here.
    masters: the inputs that are a slave oscillator's master input, connected with $124228
    ($FF, 0, the connection, a3, the word) as the OscSlv's are: unplugged, the word reads
    E4's increment (329.6 Hz, whatever the note: measured)."""
    head = m68k("48e7 0030",      # movem.l a2-a3,-(sp)
                "246f 000c",      # movea.l (12,sp),a2   the connection
                "266f 0010",      # movea.l (16,sp),a3
                "7000",           # moveq #0,d0
                "102a 0005")      # move.b (5,a2),d0     which input, or -1: the outputs
    end = m68k("4cdf 0c00", "4e75")  # movem.l (sp)+,a2-a3 / rts
    def one(i, w):
        if i in masters:
            return m68k("3f3c", f"{w:04x}",      # move.w #word,-(sp)
                        "2f0b 2f0a",             # move.l a3,-(sp) / move.l a2,-(sp)
                        "4267" if part == 0 else f"3f3c {part:04x}",   # clr.w -(sp), or move.w #part,-(sp)
                        "3f3c 00ff",             # move.w #$FF,-(sp)
                        "4eb9 00124228",         # jsr $124228
                        "4fef 000e")             # lea (14,sp),sp
        return m68k("3f3c", f"{w:04x}",          # move.w #word,-(sp)
                    "2f0b 2f0a",                 # move.l a3,-(sp) / move.l a2,-(sp)
                    "3f3c", f"{part:04x}",       # move.w #part,-(sp)
                    "4eb9 00124202",             # jsr $124202
                    "4fef 000c")                 # lea (12,sp),sp
    cases = [(i, b"".join(one(i, w) for w in ws)) for i, ws in sorted(inputs.items())]
    outs = b"".join(m68k("3f3c", f"{w:04x}", "3f3c", f"{o:04x}",  # word, output
                         "2f0a", "3f3c", f"{part:04x}",           # a2, part
                         "4eb9 001243da", "4fef 000a") for o, w in outputs)
    if meter:
        # a led-array (a sequencer's step), on the slot's meter list, as the CtrlSeq does:
        # $1169BA(slot, section, module, value routine, 0)
        outs += m68k("4267",                         # clr.w -(sp)
                     "4879", f"{meter:08x}",         # pea value routine
                     "102a 0003 3f00",               # move.b (3,a2),d0 / move.w d0,-(sp)   module
                     "102a 0001 3f00",               # move.b (1,a2),d0 / move.w d0,-(sp)   section
                     "1012 3f00",                    # move.b (a2),d0 / move.w d0,-(sp)     slot
                     "4eb9 001169ba",                # jsr $1169BA
                     "4fef 000c")                    # lea (12,sp),sp
    if led and part == 0:
        # an audio type's LED, as the EqMid's: $116874 takes the part (0, audio) where $116832 puts 1 (control),
        # and the OS hands the value routine that part's records
        outs += m68k("4267",                        # clr.w -(sp)          the part: audio
                     "4879", f"{led:08x}",          # pea value routine
                     "102a 0003 3f00",              # move.b (3,a2),d0 / move.w d0,-(sp)   module
                     "102a 0001 3f00",              # move.b (1,a2),d0 / move.w d0,-(sp)   section
                     "1012 3f00",                   # move.b (a2),d0 / move.w d0,-(sp)     slot
                     "4eb9 00116874",               # jsr $116874
                     "4fef 000c")                   # lea (12,sp),sp
    elif led:
        # the module's LED, on the slot's LED list, as the RndPulsGen does: the OS keeps one
        # entry per module (a second call for the same module adds nothing)
        outs += m68k("4879", f"{led:08x}",          # pea value routine
                     "102a 0003 3f00",              # move.b (3,a2),d0 / move.w d0,-(sp)   module
                     "102a 0001 3f00",              # move.b (1,a2),d0 / move.w d0,-(sp)   section
                     "1012 3f00",                   # move.b (a2),d0 / move.w d0,-(sp)     slot
                     "4eb9 00116832",               # jsr $116832
                     "4fef 000a")                   # lea (10,sp),sp
    cases.append((0xFF, outs))
    tests_len = 8 * len(cases)                      # cmpi.b #n,d0 (4) + beq.w (4) each
    body_at = len(head) + tests_len + len(end)
    tests, bodies, at = b"", b"", body_at
    for n, (key, body) in enumerate(cases):
        here = len(head) + 8 * n + 4                # the beq.w's address
        tests += m68k("0c00", f"{key:04x}", "6700", f"{(at - (here + 2)) & 0xFFFF:04x}")
        jump_from = at + len(body)                  # bra.w back to end
        bodies += body + m68k("6000", f"{(len(head) + tests_len - (jump_from + 2)) & 0xFFFF:04x}")
        at += len(body) + 4
    return head + tests + end + bodies


def record_words(params):
    """The descriptor's word at +$24: the size, in words, of the module's record in the OS's RAM
    ($24 bytes and 8 a parameter). The OS places the next module's record after it: a size too
    small and a module added later is written over this one's parameters."""
    return (0x24 + 8 * params) // 2


def write_x_routine(x_word, transform=""):
    """A parameter's value routine for $10C49E: d2 = the value (as +$00 handed it over), the
    68k in `transform` turns it into d0, written to the module's X word with $10D142(module,
    value, X word), as ClkDiv's own routines do. Without a transform, d0 = the value."""
    return m68k("48e7 2030",          # movem.l d2/a2-a3,-(sp)
                "242f 0014",          # move.l (20,sp),d2     the value
                "246f 0010",          # movea.l (16,sp),a2    the module
                transform or "2002",  # ... d0 (move.l d2,d0)
                "3f3c", f"{x_word:04x}",  # move.w #x_word,-(sp)
                "2f00 2f0a",          # move.l d0,-(sp) / move.l a2,-(sp)
                "4eb9 0010d142",      # jsr $10D142
                "4fef 000a",          # lea (10,sp),sp
                "4cdf 0c04",          # movem.l (sp)+,d2/a2-a3
                "4e75")               # rts


def write_audio_x_routine(x_word, transform=""):
    """A parameter's value routine for $10C49E, for a type's audio part: as write_x_routine, but
    through the OS's own audio writer: $10C4B0(module, request, word) fills a 12-byte request
    (the DSP, the address: the voice's audio X base at +2 of its entry + the module's at +6 + the
    word, and $B5) and $10C248(request, value) writes it (NOTES.md, "Room for code")."""
    return m68k("48e7 2030",          # movem.l d2/a2-a3,-(sp)
                "242f 0014",          # move.l (20,sp),d2     the value
                "246f 0010",          # movea.l (16,sp),a2    the module
                transform or "2002",  # ... d0 (move.l d2,d0)
                "2400",               # move.l d0,d2          keep it
                "4fef fff4",          # lea (-12,sp),sp       the request
                "264f",               # movea.l sp,a3
                "3f3c", f"{x_word:04x}",  # move.w #x_word,-(sp)
                "2f0b 2f0a",          # move.l a3,-(sp) / move.l a2,-(sp)
                "4eb9 0010c4b0",      # jsr $10C4B0
                "4fef 000a",          # lea (10,sp),sp
                "2f02 2f0b",          # move.l d2,-(sp) / move.l a3,-(sp)
                "4eb9 0010c248",      # jsr $10C248
                "4fef 0014",          # lea (20,sp),sp        its arguments and the request
                "4cdf 0c04",          # movem.l (sp)+,d2/a2-a3
                "4e75")               # rts


# Shared parameter routines, the default since 2026-12-14 (every image on the Key since R1 has them);
# G1MODS_PARAMS=own builds every type's routines of its own, as before. A build's parameter
# code is the same few routines over and over: `all` has 115 parameters and 27 different transforms; a type's
# +$04 differs from the next one's only in the routines it names. Shared, a transform's routine is there once
# and takes the X word in d1 (write_x_law, write_audio_x_law); a parameter is ten bytes that load its X word
# and jump there (shared_param); a type's +$04 is twelve bytes that load the address of its table of routines
# and jump to the one routine that looks the parameter up in it (param_routines); +$00 is there once. The
# table is data: with G1MODS_PACKOS=data it stays in the flash.
PARAMS = os.environ.get("G1MODS_PARAMS") or "shared"
assert PARAMS in ("shared", "own"), "G1MODS_PARAMS is shared (the default) or own"
SHARED_PARAMS = PARAMS == "shared"


def write_x_law(transform=""):
    """write_x_routine for any X word: the word comes in d1 (shared_param)."""
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "3601",               # move.w d1,d3          the X word
                "242f 0018",          # move.l (24,sp),d2     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                transform or "2002",  # ... d0 (move.l d2,d0)
                "3f03",               # move.w d3,-(sp)
                "2f00 2f0a",          # move.l d0,-(sp) / move.l a2,-(sp)
                "4eb9 0010d142",      # jsr $10D142
                "4fef 000a",          # lea (10,sp),sp
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")               # rts


def write_audio_x_law(transform=""):
    """write_audio_x_routine for any X word: the word comes in d1 (shared_param)."""
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "3601",               # move.w d1,d3          the X word
                "242f 0018",          # move.l (24,sp),d2     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                transform or "2002",  # ... d0 (move.l d2,d0)
                "2400",               # move.l d0,d2          keep it
                "4fef fff4",          # lea (-12,sp),sp       the request
                "264f",               # movea.l sp,a3
                "3f03",               # move.w d3,-(sp)
                "2f0b 2f0a",          # move.l a3,-(sp) / move.l a2,-(sp)
                "4eb9 0010c4b0",      # jsr $10C4B0
                "4fef 000a",          # lea (10,sp),sp
                "2f02 2f0b",          # move.l d2,-(sp) / move.l a3,-(sp)
                "4eb9 0010c248",      # jsr $10C248
                "4fef 0014",          # lea (20,sp),sp        its arguments and the request
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")               # rts


def shared_param(b, audio, x_word, transform=""):
    """A parameter's value routine, shared: its X word into d1 and a jump to its transform's one routine."""
    key = (audio, transform.replace(" ", "").lower())
    if key not in b.laws:
        b.laws[key] = b.put((write_audio_x_law if audio else write_x_law)(transform))
    return b.put(bytes.fromhex(f"323c{x_word:04x}4ef9{b.laws[key]:08x}"))   # move.w #x_word,d1 / jmp


def param_routines(b, callbacks):
    """A type's +$00 and +$04 for parameters handled by routines of ours: +$00 hands every
    parameter's value over unchanged; +$04 calls $10C49E with the routine of that parameter
    (callbacks[i], placed with b.put) and, for any other, answers $10C49C as ClkDiv's does."""
    if SHARED_PARAMS:
        if b.shared04 is None:
            b.shared00 = b.put(m68k("7000 102f 0009 4e75"))   # moveq #0,d0 / move.b (9,sp),d0 / rts
            b.shared04 = b.put(m68k(
                "2041",                  # movea.l d1,a0          the type's table: its count, its routines
                "226f 0004",             # movea.l (4,sp),a1
                "7000 1029 0004",        # moveq #0,d0 / move.b (4,a1),d0: which parameter
                "b058",                  # cmp.w (a0)+,d0
                "6418",                  # bcc.s default
                "e548",                  # lsl.w #2,d0
                "2f30 0000",             # move.l (0,a0,d0.w),-(sp)   that parameter's routine
                "2f2f 000c",             # move.l (12,sp),-(sp)       the second argument, as it came
                "2f09",                  # move.l a1,-(sp)
                "4eb9 0010c49e",         # jsr $10C49E
                "4fef 000c 4e75",        # lea (12,sp),sp / rts
                "203c 0010c49c 4e75"))   # default: move.l #$10C49C,d0 / rts
        table = b.put_flash(len(callbacks).to_bytes(2, "big") + b"".join(cb.to_bytes(4, "big") for cb in callbacks))
        return b.shared00, b.put(bytes.fromhex(f"223c{table:08x}4ef9{b.shared04:08x}"))   # move.l #table,d1 / jmp
    p00 = b.put(m68k("7000 102f 0009 4e75"))   # moveq #0,d0 / move.b (9,sp),d0 / rts
    head = m68k("226f 0004 206f 0008",          # movea.l (4,sp),a1 / movea.l (8,sp),a0
                "7000 1029 0004")               # moveq #0,d0 / move.b (4,a1),d0: which parameter
    default = m68k("203c 0010c49c 4e75")         # move.l #$10C49C,d0 / rts
    tests_len = 8 * len(callbacks)
    body_at = len(head) + tests_len + len(default)
    tests, bodies = b"", b""
    for i, cb in enumerate(callbacks):
        here = len(head) + 8 * i + 4
        tests += m68k("0c00", f"{i:04x}", "6700", f"{(body_at + len(bodies) - (here + 2)) & 0xFFFF:04x}")
        bodies += m68k("4879", f"{cb:08x}",      # pea routine
                       "2f08 2f09",              # move.l a0,-(sp) / move.l a1,-(sp)
                       "4eb9 0010c49e",          # jsr $10C49E
                       "4fef 000c 4e75")         # lea (12,sp),sp / rts
    return p00, b.put(head + tests + default + bodies)


def morph_law(b, table_at, count):
    """A type's +$10 for parameters handled by routines of ours: the law a morph moves a parameter by. The
    OS's morph ($1144C4, a morphed parameter's every change) asks +$10(place, range, base, state) for a
    routine that gives the value at each position of the morph, and sends that value where a parameter's
    value goes, through +$04's routine. Our +$00 hands the value over as it is and our routines do the
    law, so the morph has to give plain values too: $115602(maximum, state, base, range), the OS's law for
    a parameter of a few steps (ClkDiv's), between base and base + range, held within 0 and the maximum.
    The maximum is the parameter's own, from the type's parameter table (12 bytes a parameter, the
    maximum last); a parameter past `count` (a frame's padding) answers $1156B0, a morph that gives 0, as
    ClkDiv's does for its others. A donor's +$10 knew only the donor's parameters: ClkDiv's gave a morph on
    any parameter but the first a 0 at every position, the Mixer (3)'s its level curve's DSP words, which a
    routine of ours took as a value (NOTES.md, "Morphs on our types").
    One routine for every type: a type's +$10 is `move.l #(count << 24 | table),d1 / jmp` to it."""
    if b.shared10 is None:
        code, _ = _asm68k([
            "206f 0004",                 # movea.l (4,sp),a0          the place
            "7000 1028 0004",            # moveq #0,d0 / move.b (4,a0),d0: which parameter
            "e199 b001",                 # rol.l #8,d1 / cmp.b d1,d0  against the count
            ("bcc.s", 0x64, "none"),     # bcc.s none
            "4201 e099 2241",            # clr.b d1 / ror.l #8,d1 / movea.l d1,a1: the parameter table
            "c0fc 000c 7200",            # mulu.w #12,d0 / moveq #0,d1
            "1231 000b",                 # move.b (11,a1,d0.w),d1    its maximum
            "3f2f 0008",                 # move.w (8,sp),-(sp)        the range
            "3f2f 000c",                 # move.w (12,sp),-(sp)       the base
            "2f2f 0010",                 # move.l (16,sp),-(sp)       the state
            "3f01",                      # move.w d1,-(sp)            the maximum
            "4eb9 00115602",             # jsr $115602
            "4fef 000a 4e75",            # lea (10,sp),sp / rts
            ("label", "none"),
            "203c 001156b0 4e75"])       # move.l #$1156B0,d0 / rts
        b.shared10 = b.put(m68k(code.hex()))
    assert 0 <= count < 256 and table_at < 1 << 24
    return b.put(bytes.fromhex(f"223c{count:02x}{table_at:06x}4ef9{b.shared10:08x}"))   # move.l #,d1 / jmp


def write_table_routine(x_word, table_at, width):
    """A parameter's value routine for $10C49E that writes a row of a table: for the value v it
    writes the `width` signed bytes at table_at + v * width to the module's X words x_word,
    x_word + 1..., each with $10D142 as write_x_routine does."""
    return m68k("48e7 3030",          # movem.l d2-d3/a2-a3,-(sp)
                "242f 0018",          # move.l (24,sp),d2     the value
                "246f 0014",          # movea.l (20,sp),a2    the module
                "47f9", f"{table_at:08x}",  # lea table,a3
                "c4fc", f"{width:04x}",     # mulu.w #width,d2
                "d7c2",               # adda.l d2,a3          the row
                "7600",               # moveq #0,d3
                # loop:
                "101b 4880 48c0",     # move.b (a3)+,d0 / ext.w d0 / ext.l d0
                "3203",               # move.w d3,d1
                "0641", f"{x_word:04x}",    # addi.w #x_word,d1
                "3f01 2f00 2f0a",     # move.w d1,-(sp) / move.l d0,-(sp) / move.l a2,-(sp)
                "4eb9 0010d142",      # jsr $10D142
                "4fef 000a",          # lea (10,sp),sp
                "5243",               # addq.w #1,d3
                "0c43", f"{width:04x}",     # cmpi.w #width,d3
                "66dc",               # bne.s loop
                "4cdf 0c0c",          # movem.l (sp)+,d2-d3/a2-a3
                "4e75")               # rts


def bank_routine(x_word, rows_at, rows, width):
    """A parameter's value routine for $10C49E, for a type's audio part, that sends a whole row of
    X words: for the value v, the `width` words of row v (the last row for a value past it), kept
    three bytes a word at rows_at, to the module's audio X words x_word, x_word + 1...
    $10C4B0(module, request, x_word) fills the request as for one word (the DSP's host port at +0,
    the word's address at +4); then each word goes as the OS's own one-word write sends it
    ($10C248): its address with host command $BF, the word with $B5. A word carries its own
    address, so a write of anyone else's between two of them cannot misplace the rest. No waiting
    on the port: the OS has none either, and from a command to the next write this loop leaves
    more time than the OS's own loader does (46 of the 68k's clocks or more, its 42).
    The OS runs the routine when a patch is linked and at every change of the value, once a voice."""
    assert 1 <= rows <= 128 and 1 <= width and 3 * width <= 0xFFFF
    code, _ = _asm68k([
        "48e7 3830",                   # movem.l d2-d4/a2-a3,-(sp)
        "242f 001c",                   # move.l (28,sp),d2     the value
        "246f 0018",                   # movea.l (24,sp),a2    the module
        "0c82", f"{rows:08x}",         # cmpi.l #rows,d2
        ("bcc.s", 0x65, "row"),        # bcs.s row
        f"74{rows - 1:02x}",           # moveq #rows-1,d2      past the last row: the last
        ("label", "row"),
        "4fef fff4",                   # lea (-12,sp),sp       the request
        "264f",                        # movea.l sp,a3
        "3f3c", f"{x_word:04x}",       # move.w #x_word,-(sp)
        "2f0b 2f0a",                   # move.l a3,-(sp) / move.l a2,-(sp)
        "4eb9 0010c4b0",               # jsr $10C4B0
        "4fef 000a",                   # lea (10,sp),sp
        "c4fc", f"{3 * width:04x}",    # mulu.w #3*width,d2    the row's place
        "43f9", f"{rows_at:08x}",      # lea rows,a1
        "d3c2",                        # adda.l d2,a1
        "2453",                        # movea.l (a3),a2       the DSP's host port
        "282b 0004",                   # move.l (4,a3),d4      the first word's address
        "363c", f"{width - 1:04x}",    # move.w #width-1,d3
        ("label", "word"),
        "7000 1019 e188",              # moveq #0,d0 / move.b (a1)+,d0 / lsl.l #8,d0
        "2544 0004",                   # move.l d4,(4,a2)      the word's address
        "157c 00bf 0001",              # move.b #$BF,(1,a2)    ... is r0
        "1019 e188 1019",              # move.b (a1)+,d0 / lsl.l #8,d0 / move.b (a1)+,d0
        "5284",                        # addq.l #1,d4
        "2540 0004",                   # move.l d0,(4,a2)      the word
        "157c 00b5 0001",              # move.b #$B5,(1,a2)    ... to X:(r0)
        ("dbra", 3, "word"),
        "4fef 000c",                   # lea (12,sp),sp
        "4cdf 0c1c",                   # movem.l (sp)+,d2-d4/a2-a3
        "4e75"])                       # rts
    return m68k(code.hex())


def bank_param(name, x_word, rows, maximum=None):
    """A parameter of an audio type that picks a bank: its value v sends row v of `rows` (lists of
    24-bit words, all as long) to the module's X words from x_word on (bank_routine). The rows are
    kept where the build keeps what is only read, three bytes a word. maximum: the parameter's, when
    it is to stay the same whatever the number of rows (a value past them picks the last)."""
    assert rows and len({len(r) for r in rows}) == 1 and all(0 <= w <= 0xFFFFFF for r in rows for w in r)

    def place(b):
        at = b.put_flash(b"".join(w.to_bytes(3, "big") for r in rows for w in r))
        return b.put(bank_routine(x_word, at, len(rows), len(rows[0])))
    return Param(name, len(rows) - 1 if maximum is None else maximum, x_word, routine=place)


class Param:
    """A parameter of a control type: its name and maximum (param_table), and the X word its
    value is written to, through a 68k transform (write_x_routine; none: the value as it is),
    or, with a table (a row of signed bytes for each value), the X words from x_word on that
    take the value's row (write_table_routine), or a routine of its own (routine: a callable that
    places it with b.put and returns its address)."""

    def __init__(self, name, maximum, x_word, transform="", table=None, routine=None):
        self.name, self.maximum, self.x_word, self.transform = name, maximum, x_word, transform
        self.table, self.custom = table, routine
        if table is not None:
            assert len(table) == maximum + 1 and len({len(r) for r in table}) == 1

    def routine(self, b):
        if self.custom is not None:          # a routine of its own, placed by the callable
            return self.custom(b)
        if self.table is None:
            if SHARED_PARAMS:
                return shared_param(b, False, self.x_word, self.transform)
            return b.put(write_x_routine(self.x_word, self.transform))
        width = len(self.table[0])
        at = b.put(bytes(v & 0xFF for row in self.table for v in row))
        return b.put(write_table_routine(self.x_word, at, width))


# What the OS is told a module costs is what it costs on the chip: the costliest way through its code with
# the pipeline's stalls (cycles(); tools/dspstall.py), as Clavia's own modules tell it (theirs have no stalls,
# and their figures are their cycles). Until 2026-12-15 it was G1-Emu's count, which has no stalls, and 15 %
# more: a margin found on one patch (six Organ voices and a Rotary out of time on a real Key, NOTES.md, "A
# margin on the cycles"), right for the sum of the modules and up to 12 % out for one. G1MODS_CYCLE_STALLS=0
# with G1MODS_CYCLE_MARGIN=0.15 gives the images of before, byte for byte.
CYCLE_STALLS = os.environ.get("G1MODS_CYCLE_STALLS", "1") != "0"
CYCLE_MARGIN = float(os.environ.get("G1MODS_CYCLE_MARGIN", "0"))


def declared(path, library=None):
    """The cycles a sample the OS is told for a module: cycles(), the stalls in it (and CYCLE_MARGIN of it more)."""
    return -(-cycles(path, library, stalls=CYCLE_STALLS) * round(1000 * (1 + CYCLE_MARGIN)) // 1000)


def cycles(path, library=None, entry=None, stalls=True):
    """The cycles a sample of a module's code on its costliest way through, as the OS is to be told.
    One a word is not it: measured in G1-Emu (G1_CYCPROF), a move through a displacement, x:(r3+$n), is 2,
    a lua 3, a branch 4, andi or ori to the ccr 3, a rep 5 and what it repeats once a time; the rest are 1. With
    everything in X behind r3 a third of a module's words are such moves. The costliest way: from each
    instruction on it is its own cost and the dearer of what can follow (the next one, or a branch's
    target; after a bra only its target); the code has no loop (a branch may go back to a shared piece, not
    to where it came from). A jsr is 3, then the library's routine, its rts 3 (measured as the rest, 2026-12-15:
    until then a call was counted 4, the rts 1 and 4 more). A rep by a register is taken as
    24 times (a shift). A branch by a register ("bra r2") goes to one of the labels its line's comment
    names after "@to". A library is counted from the entry a jsr names (its mark, "@name") to an rts, which
    ends a way through; a `jsr (r1)` (the entry's address in a register) names its entries after "@to".
    That is the count G1-Emu makes (stalls=False). A DSP56300 takes more: its pipeline waits a cycle when a
    move reads an accumulator the instruction before computed or loaded, and up to three when an address is
    formed from a register just written. Those are counted too, on each way through (the dearest way with
    them may be another): tools/dspstall.py has the rules and the counting; NOTES.md, "Pipeline stalls"."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import dspstall
    return dspstall.count(path, library, entry, stalls)


def control_type(b, new_type, asm, x_init, params=(), led=None, steps=None, bits=None, masters=()):
    """A control-rate type, described once: its DSP code (dsp/<asm>, its inputs and outputs from
    the @inN/@outN marks), the initial values of its X words, its parameters and maybe one LED
    (the X word it shows) or a row of step LEDs (steps: the X word with the step, the last step)
    or of bit LEDs (bits: the X word, the mask of the bits shown, up to 14).
    masters: the inputs that are master inputs (connection_routine), as a MasterOsc's output feeds a
    slave's: unplugged, the word reads E4's increment (Follow, a control-rate type with one).
    Everything the OS reads about the type is derived from that: the counts
    at +$18, the parameter table, the parameter routines (+$00, +$04, and ClkDiv's +$08, which
    answers 0: the value goes through our routine), the connection routine, and the descriptor
    (outputs, cycles, X and P words, the record's size). Each of those, copied by hand from a
    donor, has broken once (NOTES.md).
    As a frame's variant (new_type an internal type, 128 and up) it is made as the frame is, as an
    audio type's variant: the frame's number of parameters (its own first), one custom value, the
    subtype, and the record's size with them. The frame's own type is an audio one; what runs is
    this entry, control part and all (the aliases showed that: tests/check_aliases.py)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import dspasm
    path = asm if os.path.isabs(asm) else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "dsp", asm)   # a module's, or dsp/'s
    code, marks, _ = dspasm.assemble(path)
    # Control-rate code runs at the main level, and the sample interrupt saves only x, y, a, b and r2-r5 on
    # its stack: any other register can change between two instructions (Clavia's own audio code changes r1
    # in half the samples). Lucy jumped by r1 and killed a DSP on the Key (2026-12-14); none may name one.
    unsaved = sorted({m for line in open(path) for m in
                      re.findall(r"\b(r[0167]|n[0-7]|m[0-7])\b", line.partition(";")[0])})
    assert not unsaved, f"{path}: control-rate code names {', '.join(unsaved)}, which the sample interrupt does not save"
    inputs = {int(k[2:]): v for k, v in marks.items() if re.fullmatch(r"in\d+", k)}
    outputs = {int(k[3:]): v for k, v in marks.items() if re.fullmatch(r"out\d+", k)}
    assert sorted(inputs) == list(range(len(inputs))) and sorted(outputs) == list(range(len(outputs)))
    assert all(len(v) == 1 for v in outputs.values()), "an output is written at one word"
    for p in params:
        assert p.x_word + (len(p.table[0]) if p.table else 1) <= len(x_init)
    frame = frame_of(new_type)
    n_params, n_custom = (frame[1], 1) if frame else (len(params), 0)
    assert len(params) <= n_params and (not frame or all(p.maximum <= 127 for p in params))
    if frame:
        assert new_type >= 128, "a frame itself is an audio type"
        b.variants[frame[0]] = max(b.variants.get(frame[0], 0), (new_type - 128 - 32 * [f for f, _ in FRAMES].index(frame[0]) + 1))
    fields = {}
    if n_params:
        fields[0x00], fields[0x04] = param_routines(
            b, [p.routine(b) for p in params])
        fields[0x1C] = b.put(param_table([(p.name, p.maximum) for p in params] + [("-", 127)] * (n_params - len(params))))
        fields[0x10] = morph_law(b, fields[0x1C], len(params))
    # led: the X word, or a dict of led_routine's arguments
    led_at = b.put(led_routine(**led) if isinstance(led, dict) else led_routine(led)) if led is not None else None
    meter_at = (b.put(value_routine(*steps)) if steps is not None
                else b.put(bits_routine(*bits)) if bits is not None else None)
    fields[0x0C] = b.put(connection_routine(inputs, [(o, w[0]) for o, w in sorted(outputs.items())],
                                            led=led_at, meter=meter_at, masters=masters))
    x_at = b.put_flash(words(*x_init))
    p_at = b.put_flash(words(*code))
    # the descriptor: ClkDiv's (control part only), with every field we know of set here, and
    # the ones we do not know zero in it, as checked
    desc = bytearray(b.rom_bytes(osa(0x14ADBC), 0x30))
    known = {0x06, 0x08, 0x1A, 0x1E, 0x20, 0x22, 0x24}
    assert all(desc[o:o + 2] == b"\0\0" for o in range(0, 0x30, 2) if o not in known)
    desc[0x06:0x08] = declared(path).to_bytes(2, "big")                # control cycles, the costliest way through
    desc[0x08:0x0A] = len(outputs).to_bytes(2, "big")        # outputs: the OS gives each its own word
    desc[0x1A:0x1C] = len(x_init).to_bytes(2, "big")         # control X words
    desc[0x1E:0x20] = (0).to_bytes(2, "big")                 # control Y words
    desc[0x20:0x24] = len(code).to_bytes(4, "big")           # control P words
    desc[0x0A:0x0C] = n_custom.to_bytes(2, "big")            # custom values (a variant's subtype)
    desc[0x24:0x26] = ((0x24 + 8 * n_params + n_custom + 1) // 2).to_bytes(2, "big")   # its record, with them
    fields[0x28] = b.put(desc)
    fields[0x24] = b.put(words(x_at, x_at, p_at, x_at, x_at, p_at) + bytes.fromhex("fffe"))
    fields[0x08] = osa(0x136EFE)
    fields[0x18] = (n_params << 24) | (len(inputs) << 16) | (len(outputs) << 8)
    b.specs[new_type] = ([p.maximum for p in params] + [127] * (n_params - len(params)), len(inputs), len(outputs))
    b.add_type(new_type, 69, fields)


def audio_type(b, new_type, asm, x_init, params=(), x_words=None, masters=(), library=None, y_init=(),
               y_words=None, led=None):
    """An audio-rate type, as control_type is a control-rate one: its DSP code runs every sample
    (the type's audio part; no control part). The descriptor is the Mixer (3)'s (audio only) with
    our counts; the parameters go to the audio X words (write_audio_x_routine). x_words, when
    larger than x_init, reserves more X (a buffer the code clears itself): the loader copies that
    many words from the X data, so past x_init it copies whatever follows, never used.
    masters: the inputs that are master inputs (connection_routine).
    library: the DSP library its code calls (`jsr name`), a source file ("DSP libraries" above).
    y_init, y_words: Y memory of its own, as x_init and x_words are for X (NOTES.md, "An audio type's Y
    words"): the loader copies y_words words from the Y data, and the code finds them at r4 as it comes
    to it and has to leave r4 that many words on, as it leaves r3 past its X words. With y_words and no
    y_init the Y data is the X data's place: whatever lies there is copied, and the code clears it.
    led: the X word its one LED shows (lit when the word is above 0), as control_type's: a drum's trigger,
    a voice's gate; or a dict of led_routine's arguments."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import dspasm
    path = asm if os.path.isabs(asm) else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "dsp", asm)   # a module's, or dsp/'s
    code, marks, _ = dspasm.assemble(path)
    code = list(code)
    for name, at in ((k[4:], v) for k, v in marks.items() if k.startswith("jsr:")):
        assert library, f"{path}: jsr {name}, and no library"
        entries = b.library(library)
        assert name in entries, f"{path}: the library has no {name}"
        for i in at:
            code[i] = 0x0D0000 | entries[name]        # jsr, to a 12-bit address
    inputs = {int(k[2:]): v for k, v in marks.items() if re.fullmatch(r"in\d+", k)}
    outputs = {int(k[3:]): v for k, v in marks.items() if re.fullmatch(r"out\d+", k)}
    assert sorted(inputs) == list(range(len(inputs))) and sorted(outputs) == list(range(len(outputs)))
    assert all(len(v) == 1 for v in outputs.values()), "an output is written at one word"
    x_words = x_words or len(x_init)
    y_words = y_words or len(y_init)
    assert y_words >= len(y_init)
    for p in params:
        assert p.x_word < (x_words if p.custom else len(x_init)) and p.table is None   # a routine of its own may write past the initial words (bank_param)
    # A frame or one of its variants: the instance is made as the frame, so each has the frame's number of
    # parameters (its own first; the rest answer as any parameter without a routine does) and one custom
    # value, the subtype. In a patch all are 7 bits wide (a parameter dump's fields follow the type in the
    # stream, the frame); a parameter's own maximum, when it is less, is in its table as any type's is, and
    # holds the value there (the aliases' do: a FlipFlop's Type, 0 or 1, as a variant).
    frame = frame_of(new_type)
    n_params, n_custom = (frame[1], 1) if frame else (len(params), 0)
    assert len(params) <= n_params and all(p.maximum <= 127 for p in params)
    if new_type >= 128:
        b.variants[frame[0]] = max(b.variants.get(frame[0], 0), (new_type - 128 - 32 * [f for f, _ in FRAMES].index(frame[0]) + 1))
    fields = {}
    if n_params:
        fields[0x00], fields[0x04] = param_routines(
            b, [p.custom(b) if p.custom else shared_param(b, True, p.x_word, p.transform) if SHARED_PARAMS
                else b.put(write_audio_x_routine(p.x_word, p.transform))
                for p in params])
        fields[0x1C] = b.put(param_table([(p.name, p.maximum) for p in params] + [("-", 127)] * (n_params - len(params))))
        fields[0x10] = morph_law(b, fields[0x1C], len(params))
    fields[0x0C] = b.put(connection_routine(inputs, [(o, w[0]) for o, w in sorted(outputs.items())],
                                            part=0, masters=masters,
                                            led=b.put(led_routine(**dict(led, audio=True)) if isinstance(led, dict)
                                                      else led_routine(led, audio=True)) if led is not None else None))
    x_at = b.put_flash(words(*x_init))
    y_at = b.put_flash(words(*y_init)) if y_init else x_at
    p_at = b.put_flash(words(*code))
    desc = bytearray(b.rom_bytes(osa(0x149382), 0x30))         # the Mixer (3)'s: audio only
    known = {0x02, 0x08, 0x0E, 0x12, 0x14, 0x16, 0x24}     # (+$0A, the custom values, is 0 in it)
    assert all(desc[o:o + 2] == b"\0\0" for o in range(0, 0x30, 2) if o not in known)
    desc[0x02:0x04] = declared(path, library).to_bytes(2, "big")        # audio cycles, the costliest way through
    desc[0x08:0x0A] = len(outputs).to_bytes(2, "big")
    desc[0x0E:0x10] = x_words.to_bytes(2, "big")                      # audio X words
    desc[0x12:0x14] = y_words.to_bytes(2, "big")                      # audio Y words
    desc[0x14:0x18] = len(code).to_bytes(4, "big")                    # audio P words
    desc[0x0A:0x0C] = n_custom.to_bytes(2, "big")                     # custom values
    desc[0x24:0x26] = ((0x24 + 8 * n_params + n_custom + 1) // 2).to_bytes(2, "big")   # the record, with them
    fields[0x28] = b.put(desc)
    # audio X, Y, P; the control part's (empty) the same; the nop slots: audio 2 words before the
    # end, control none (as the Mixer (3)'s)
    fields[0x24] = b.put(words(x_at, y_at, p_at, x_at, x_at, p_at) + bytes.fromhex("feff"))
    fields[0x08] = osa(0x136EFE)
    fields[0x18] = (n_params << 24) | (len(inputs) << 16) | (len(outputs) << 8)
    b.specs[new_type] = ([p.maximum for p in params] + [127] * (n_params - len(params)), len(inputs), len(outputs))
    b.add_type(new_type, 19, fields)


def audio_write(x_word):
    """68k that writes d0 to the module's audio X word x_word (a2 the module), through the OS's
    $10C4B0 and $10C248 (write_audio_x_routine); d2 and d0 are lost, d3 and a2 kept."""
    return ("2400 4fef fff4 264f 3f3c" f"{x_word:04x}" " 2f0b 2f0a 4eb9 0010c4b0 4fef 000a"
            " 2f02 2f0b 4eb9 0010c248 4fef 0014")
