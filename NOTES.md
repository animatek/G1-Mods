# Notes

What is known about how the G1 OS defines its modules. Addresses are hexadecimal (`$`); RAM
address X is at ROM offset `X − $100000 + $C800` (see `../G1-Emu/NOTES.md`, "The ROM").

## Module types in the OS (2026-10-16)

Read from a RAM dump after boot (`G1_RAMDUMP=file g1boot ROM 60`, in `../G1-Emu`).

- **One entry of 48 bytes per type at `$1C3B00 + type × $30`**, types 0–127, filled at boot by
  one registration routine per type. Type 25's, at `$131C3A` (RAM): `jsr $10DC42` with the type,
  then `+$00`–`+$10` five routines, `+$18`/`+$19`/`+$1A` the number of parameters, inputs and
  outputs (Mixer (3): 3/3/1, OscA: 10/5/2), `+$1C` the parameter names (what `g1knobs.h` reads),
  `+$20` a routine, and `+$24`, `+$28`, `+$2C` data. The loader's "per-type resource tables"
  (`$1C3B24`, `$1C3B28`) are `+$24` and `+$28` of type 0.
- **`+$28` is the DSP descriptor**: resource counts (the Mixer (3) has 8 P words, at `+$14`) and,
  `$4C` bytes in, **the DSP code itself**, one 24-bit word per long. `+$24` points to three
  pointers (X data, Y data, code) and three RAM variables. The code lives in the ROM's DSP area:
  RAM address X is at ROM `X − $100000 + $C800`.
- **The Mixer (3) is 8 instructions**: it reads its inputs through `r3`/`r4`, multiplies each by
  its level and accumulates, rounds and stores the result. Its `x:$0` operands are addresses
  the loader fills in, and the `nop` before the last instruction is where the next module is
  chained (the "NOP before the previous module's epilogue" of the loader).
- **Changing the code in the ROM changes the sound**: with the `macr` replaced by `clr a` (`tools/patch_rom.py mixer3-silent`) the battery finds the Mixer (3) silent; with the original
  ROM it sounds at −52 dBFS. The OS does not check a checksum that would stop it. An `asl a` in
  place of the `nop` gave +2.5 dB instead of +6: that slot is overwritten when modules are
  chained, so it is not ours to use.
- **Free type numbers**, never registered by the OS and unused in NME's `modules.xml`: 6, 41,
  42, 55, 56, 60, 93, 101, 109, 116, 119–126.
- The same conventions as the G2 (input pointers in `r3`/`r4`, addresses filled by the linker,
  the `nop` chaining slot): its 8Counter has the same shape. Clavia's code is studied, not
  copied: a module of ours is written new.

## The registration list (2026-10-16)

- **At boot `$10DBAE`** fills all 128 entries with the empty one (routines `$1198FE`…, names
  `$145DAA`, descriptors `$145D90`/`$145D50`/`$145DB6`), clears the "registered" byte of each
  type (`$1A7BC0 + type`), sets `$162CDA = $FFFF` and `$162CDC = 0`, and calls the list.
- **The list is `$10DC90`** (ROM `$1A490`): **110 `jsr` in a row and an `rts`** (ROM `$1A724`).
  The first, `$11988E`, registers type 0 (the empty module); each of the other 109 registers one
  type, and every type NME knows is among them (63, 65 and 77 too: their first routine is just
  the empty one's). They are not in type order (OscA's is third, type 17's last).
- **Each registration routine** starts with `move.w #type,-(sp)` / `jsr $10DC42`, then writes the
  entry. **`$10DC42(type)`** sets `$1A7BC0[type] = 1` and counts it in `$162CDC`; if the type was
  already registered it stores it in `$162CDA` (a duplicate). `$10DC70(type)` answers whether a
  type is registered (type 0 always is); no direct `jsr`/`bsr` to it was found, so who asks
  (probably the patch loader, through a pointer) is still open.
- **Where new code can live (corrected 2026-10-16).** The ROM's empty end (`$6A7E0`–`$7FFFF`)
  is copied to RAM `$15DFE0`–`$1737FF` with the rest of the OS, but two limits apply:
  - **the flash keeps the OS only up to `$70000`** (RAM `$16FFE0`); past that are the patch
    banks, formatted on the first boot, so nothing stored past `$16FFDF` survives a real G1's
    second boot;
  - the OS uses most of `$15DFE0`–`$16FB7E` as variables, except some runs (two of 19 KB at
    `$166573` and `$16B079`, two of 8 KB) that are still untouched when the types are registered.
  So the package was first **stored** in the 19 KB run at `$166574` and **ran** from `$170000`
  (`$170000`-`$1737FF`, 14 KB); since 2026-10-17 it is stored in both 19 KB runs and runs from
  `$1C6000` (see "More room: the RAM the OS never touches").

## The first new type: 119 (2026-10-16)

*Taken out on 2026-10-17 to free type 119 (only 128 types: see "Only 128 types"); its code is
in git history.*

**It works.** `tools/patch_rom.py type119-mixinv` makes a ROM where type 119 is the Mixer (3)
with input 1 inverted (`mpy -x1,x0,a` instead of `mpy x1,x0,a`), and
`tools/make_nme_data.py` (then `make_modules_xml.py`) a `modules.xml` with a "Mixer Inv" of type 119 for NME and the test
bench (`G1_MODULES_XML`, in G1-Emu's `g1patchtest` and battery).

- **How:** the Mixer (3)'s data block (`$14937E`, `$88` bytes: `+$2C`, descriptor, X/Y data,
  code, `+$24` table) is copied to `$16FB80`, with the three pointers of `+$24` that point inside
  it moved along. A hand-assembled routine right after it (`$16FC08`, 70 bytes) makes the list's
  last call (type 17), registers 119 with `$10DC42`, copies the Mixer (3)'s entry and points
  `+$24`, `+$28` and `+$2C` to the copy. The list's last `jsr` (`$10DF1E`) now calls it.
- **Checked:** after boot `$1A7BC0[119] = 1`, 111 types registered, no duplicate, the entry is
  the Mixer (3)'s with the three new pointers, and the code in RAM has the inverted multiply.
  In the battery (one oscillator into all three inputs, levels at 127) the Mixer (3) gives
  −52.3 dBFS and the new type **−61.8 dBFS**: one third, −9.54 dB, exactly what the inverted
  input predicts.
- **The OS refuses an unregistered type:** the same patch on the original ROM fails to upload
  ("the OS did not take the patch"). So registering is what makes a type valid.
- **Shared with the Mixer (3)** for now: its five routines, parameter names and the three RAM
  variables in `+$24` (`$1A5B68`…). A patch with both may clash through those variables; not
  tried.

**A bug in the first version, fixed:** the copy stopped at `$88` and left out the two bytes after
`+$24`'s pointers, which are the nop offsets (see below); the next byte, from the registration
routine, said +78. A second audio module after a Mixer Inv would have had its first word written
78 words away. The battery did not show it because the module under test goes last.

## How a module's data is loaded (2026-10-16)

From the module loader (`$122F72`):

- **`+$24` is two sets of X data, Y data and code**: `[0..2]` the audio part, `[3..5]` the
  control part, then two bytes: the offset of the nop slot of each part (`$FE` = 2 words before
  the end). **`+$28`, the descriptor**, gives the counts (in words, at byte offsets): audio
  cycles `+$02`, X `+$0E`, Y `+$12`, code `+$14` (long, 0 = no audio part) and `+$16` (count);
  control cycles `+$06`, X `+$1A`, Y `+$1E`, code `+$20`/`+$22`. The Mixer (3) has only an audio
  part; the logic modules only a control part.
- **A module's first code word goes into the previous module's nop slot**, the rest from the
  base on. So the first word runs before the previous module's last instruction (its output
  store): it must not touch `a` or `b`. Clavia's first words only load `x0`/`y0`/`x1`.
- **`r3` and `r4` walk through all the modules' X and Y data**: each module must advance them
  by exactly its own X and Y counts.
- **Inputs and outputs are code words the type's routines patch** (`x:$0` operands). For
  CompareAB the routine at `+$0C` (`$134FBA`) patches input 0 into word 0, input 1 into word 1
  and the output into word 5, by calling `$124202` and `$1243DA` with the part (1 = control) and
  the word index. Most of its other routines are the generic ones.

## Type 120: a D flip-flop (2026-10-16)

**It works.** Q takes D on the clock's rising edge. Donor: CompareAB (type 89: two inputs, one
output, no parameters, control rate). Its entry is copied with three fields replaced:

- `+$0C`: a copy of CompareAB's connection routine with the output word changed from 5 to 17.
- `+$28`: CompareAB's descriptor with our counts (control: 17 cycles, 3 X words, 18 code words).
- `+$24`: our X data `[high = $200000, last clock, Q]` and our code, written new (18 words, in
  `tools/patch_rom.py`): word 0 loads the clock into `y0` (safe in the nop slot), word 1 loads D,
  then `b = D > 0 ? high : 0`, kept as the old Q unless the clock is high now and was not before;
  Q is stored, then the nop slot and the output store.

`modules/flipflop/check_flipflop.py` plays `modules/flipflop/flipflop-lfo.pch` (ClkGen 48 Hz into clk, an LFO at
~0.7 Hz into D; Q, D and the clock on outputs 1–3) for 6 s in `g1patchtest` and checks the
recording: **D crosses zero 8 times, Q changes 8 times, every change on a clock edge, and Q
equals D at all 283 edges checked.** Q's levels are 0 and the same high as the clock's.

## Type 121: Mix1-1A, a chain mixer (2026-10-16)

After the G2's Mixer 1-1 A: `out = chain + in × level`, so one-channel mixers chain into a mixer
of any size. Built on the Mixer (3) with code of our own (8 words, in `tools/patch_rom.py`) and
the entry's counts set to 1 parameter, 2 inputs, 1 output:

- **How a parameter reaches the DSP** (the Mixer (3)'s routines): `+$00` turns the 0–127 value
  into the DSP value through a table at `$156A3C` (the level curve); `+$04` writes parameter 0 to
  X[0], 1 to Y[0], 2 to X[1] (through `$10C4B0`); `+$10` formats it for the display. The new
  type keeps them all, so its level is the Mixer (3)'s level 1, curve included.
- The connection routine puts input 0 at word 1, input 1 at word 3, input 2 at word 4 and the
  output at word 7: our code reads in at word 1 and chain at word 3 and never has a third input.
  X has 1 word (the level), Y none.
- **The Ch 1 button** (the G2's channel on/off): parameter 1, written by the Mixer (3)'s
  routine to Y[0] through the same level table, where 0 gives 0 and 1 gives `$4C5`. The code (9
  words now, so its own copy of the connection routine with the output at word 8) clears the
  channel when Y[0] is 0, before adding the chain.
- **A parameter's width in a patch comes from its maximum, on both sides.** NME takes it from
  `maxValue` in `modules.xml` (`PatchSerializer`, `pdlBitWidth`) and the OS from the type's
  parameter table (`+$1C`: 12 bytes per parameter, 11 of name and the maximum). With the
  Mixer (3)'s table the OS read the button as a 7-bit "Level 2" while NME sent 1 bit: the patch
  went out of step and the OS stopped answering (no reply to the first packet). 1 and 3
  parameters worked, 2 did not; a table of its own (`Level` 127, `Ch 1` 1) fixed it, and the
  G1's display now has the right names. NME's `ParameterEncoder` (used when a module is added
  live) has to say the same: `{7, 1}`.
- **Checked** (`modules/mix1-1a/check_mix1_1a.py`, patch `modules/mix1-1a/mix1-1a-chain.pch`): at levels 100, 64
  and 0 it gives exactly the Mixer (3)'s level (−69.5, −85.1 dBFS, silence), a Mix1-1A chained
  into another gives +6.0 dB, B's button off leaves A alone on B's output, and A's off silences A
  and leaves B alone. Not checked yet: turning the knob or the button live from the editor.
- **Not done: the G2's Lin / dB / Exp curves.** The level reaches the DSP already through the
  G1's table (a dB-like curve: 100 → −69.5, 64 → −85.1 dBFS here), so the DSP cannot rebuild
  another curve from it. It needs a `+$00` routine of our own that hands the DSP the raw value
  (or picks one of three tables) and a third parameter, the mode, whose change rewrites the
  level. That is 68k code of some size: time for an assembler (`vasm`) instead of hand
  assembly.

## How a module's lights reach the editor (2026-10-16)

Read from the CtrlSeq (type 91), whose step LED is a `led-array` 0–16 in NME:

- **The editor gets them in two messages**: plain LEDs in `Lights` (NMInfo `$39`: a start index and
  2 bits per LED) and meters and sequencers' step arrays in `Meters` (`$3A`, 7-bit values in
  pairs). Each module with lights takes the next slots in the patch's order (NME's
  `LightMeterLayout`).
- **The OS registers a module's light when its outputs are connected**: in the `+$0C` routine's
  output case (−1), after `$1243DA`, the CtrlSeq calls **`$1169BA(slot, section, module, value
  routine, 0)`** with the bytes at 0, 1 and 3 of the connection record. That adds the module to
  the slot's meter list (`$110666(slot) + $5252`). `$1169FC`, next to it, does the same on the
  list at `+$5636`, most likely the plain LEDs.
- **The value routine** (CtrlSeq's: `$13A618`) is called with the module's two records (A2, A3)
  and reads one of its X words through the DSP's host port: **`$10C32E(dsp, address)`**, address
  = the two records' X bases (word at +8 of each) + the word index (2 for the CtrlSeq). It
  returns the value to send; the CtrlSeq keeps a pointer there and turns it into the step 0–15,
  or 16 for none.
- **A meter carries 14 bits** (read 2026-10-17 in the poll and the sender, `$10AF2E`): the value
  routine's word is kept per entry and sent as two 7-bit values, the low 7 bits first (NME's
  slot B) and the next 7 (slot A); the meter list sends 5 entries a message, the list holds 40.
  So one module can show a byte (8 LEDs) with no second entry.
- So **a module of ours can light**: its code keeps the value in an X word, its `+$0C` registers
  a value routine with `$1169BA`, and the routine reads that word with `$10C32E`.

## Flashing a real G1 (plan, 2026-10-16)

Feasible, and hard to brick (from `../G1-Emu/NOTES.md`, "Boot and memory map"): the loader, the
MIDI update utility and the factory OS are in the **512 KB ROM, which cannot be written**; the
installed OS and the patch banks are in the 1 MB flash. At power-on the loader copies the flash's
OS to RAM, or enters the MIDI update mode if the flash is empty or a key combination is held, or
boots the ROM's own factory OS with another combination. So an OS of ours that hangs, or a power
cut halfway through, is recovered by sending Clavia's 3.03b update again. **Holding Shift + Store
at power-on enters the MIDI update mode** (Javier, on his real G1, 2026-10-19); and **Shift +
Patch/Load boots the ROM's factory OS**, which does not use the flash's OS at all (tried by Javier
too: slots "Empty patch", and the next plain power-on is back to normal). So even an OS of ours
that hangs leaves two ways back (`../G1-Emu/NOTES.md`, "Boot and memory map").

Risks: an OS update keeps the patch banks, at least in G1-Emu (2026-10-19: Clavia's updater in Wine over a flash with the factory OS, then a plain restart: every byte from `$70000` on unchanged, patches there; still back them all up before a real G1); and **on Javier's real G1** (2026-10-19) Clavia's 3.03b went over its 3.03b the same way: Shift + Store at power-on, the updater with Safe (Slower) through the UM-ONE, the G1 asks "Update flash? Store = yes" (any other key keeps the old OS), Store, `Update completed`, restart; a
patch with new types stored in a bank may trip Clavia's OS later (while testing, upload such
patches to a slot, never store them); and the real hardware against the emulator.

**Solved (2026-10-16): an OS of ours that hung on its second boot.** G1-Emu's window showed a
blank display with a flash the OS had already formatted. The flash keeps the OS only up to
`$70000` (RAM `$16FFE0`): from there on are the patch banks, which the OS formats ("INIT FLASH")
on its first boot, and G1-Emu, like the loader, restores the OS only up to there
(`Engine::OsBytes`). The package then ran from `$16FB80` to past `$170000`, so its registration
routine was in the banks' sector: erased by the formatting, and on the next boot the list jumped
into `$FF`. `g1boot` with `G1_FLASH` did not see it because that option first restored the whole
image. Now the package is stored at `$166574` (inside the OS's sectors) and copied at boot to
`$170000` (see "Where new code can live"). Checked: three boots in a row on the same flash with
`g1run`, the old hanging flash, both module tests, and a 2 MB recorded NME session replayed with
the package still intact at the end.

Before a real G1:
1. **Port the experiments to the 3.03b update's OS**, which is what a real G1 runs: the same
   code linked with other addresses (G1-Emu's notes: mostly `$20` higher), so every address in
   `tools/patch_rom.py` needs its update counterpart, and the untouched RAM must be checked again.
2. **An updater of our own**, sending the modified OS the way Clavia's updater does. G1-Emu
   already takes the official updater's MIDI (in Wine): capture it, learn the format, reproduce it.
3. **Rehearse in G1-Emu**: flash ours, boot, play, flash Clavia's back, try the key combinations.
4. **On the G1**: back up the banks, flash Clavia's once (the procedure works), then ours, test,
   and back to Clavia's.

## The update protocol (2026-10-25)

Step 2's format, solved: `tools/g1update.py` builds the stream, and `unpack` turns a recorded one
back into its OS image. How it was found: G1-Emu in update mode (`G1_UPDATE=1`, a copy of the
flash, `G1_MIDI_LOG=1`) took Clavia's 3.03b updater in Wine with Safe (Slower), and logged all it
received (`pcport-in.bin`, kept in `out/update-capture/`, ignored: it carries Clavia's OS). The
boot ROM's update utility (code from ROM `$0800`, run with RAM = ROM + `$FF800`) was then read
where it handles each message: the dispatcher at ROM `$40BE`, 70 at `$41BE`, 71 at `$42B4`, 73 at
`$435E`, the 5-byte unpacker at `$43E4` and the descrambler at `$46FE`.

- Every message is `F0 33 7F 06 <cmd> ... F7`. `00 00 00` is the greeting: the G1 answers
  `F0 33 00 06 01 03 03 7F 01 08 01 F7`, its `7F` the "Update mode" state Clavia's editor knows.
- **70**, the header: address (5 bytes), length (5 bytes), OS version (2 bytes, `03 03`), and the
  sum of those 12 bytes `& 7F`. Address `$300020` (the flash, past its 32-byte header), length
  `$5E000`, which the utility only takes inside `$300000`-`$400000` (the flash; the data wait in
  RAM at `$17F000`) or `$100000`-`$200000`.
- **71**, data: 128 packed bytes = 112 bytes, 3,438 messages for the 3.03b. **No answer per
  message**: Safe (Slower) only paces them.
- **73**: the 32-bit sum of every data byte as sent. Right, the G1 answers `F0 33 00 06 7F F7` and
  shows "Update flash?"; Store erases, writes and verifies the flash, any other key keeps the old OS.
- **Packing** (the 5-byte fields and the data alike): groups of 8, the first byte carrying the low
  bit of each of the next 7, LSB first; each byte is `(b << 1) | bit`. Not the bitstream of the
  editor's patch packets.
- **Scrambling**: before packing, each byte has its odd and even bits swapped and is XORed with a
  key that starts at 17 and grows by 17 (mod 256); the utility undoes it before writing the flash.
  The checksum is over the scrambled bytes.

Checked: the capture unpacks and descrambles into `rack-os-3.03b.bin` byte for byte, its checksum
matches, and `g1update.py build` on that image gives the updater's 3,440 messages after its two
greetings identical byte for byte except the last data message's padding (the updater pads with
leftovers of its buffer past the 80 bytes the length asks for; the G1 ignores them, and so does
the checksum).

This is how NME can install an OS, Clavia's or a G1-Mods build, into G1-Emu or a real G1; the
user's image comes from their own copy of the updater or from G1-Emu (`os/received-...bin`).

## Type 120, complete: D-type and RS-type (2026-10-16)

The FlipFlop is now the G2's: inputs Clk, In and Rst, outputs Q and NotQ, a Type parameter
(D / RS). Code in `modules/flipflop/flipflop.asm` (55 words, with short relative branches), assembled by
`tools/dspasm.py`, which looks every instruction up by its text in an index of all one-word
opcodes disassembled by G1-Emu's `dspdis` (built once into `out/`).

- **Built on ClkDiv (type 69)**, a control-rate type with one parameter: its `+$00` hands the
  value over unchanged, and a copy of its `+$04` calls a routine of ours that writes the Type to
  X[1] with **`$10D142(module, value, X word)`** (what ClkDiv uses for its own words). LogicProc's
  shows the other way: **`$10D046(module, instruction, code word)`** rewrites an instruction.
- **The descriptor says how many outputs the module has** (word at `+$08`: 1, 2, 4… across
  Clavia's types), and the OS gives each output a word of its own from it. Copied from ClkDiv it
  said 1, so NotQ wrote into the next module's output: with Javier's patch (Q and NotQ into two
  envelopes' triggers, like on the G2 demo) one output alternated and the other gave fast triggers
  unrelated to the clock, and in a test a Constant placed after the FlipFlop changed with NotQ.
  Fixed (2); `modules/flipflop/flipflop-neighbour.pch` keeps watch.
- **The connection routine is generated** (`connection_routine` in `patch_rom.py`) from the
  assembler's marks: an input may be patched into several words (In is read at three places) with
  `$124202(part, connection, record, word)`; the outputs, all in the −1 case, with
  `$1243DA(part, connection, output, word)`.
- **Rules for code with branches**: no branch leaves word 0 (it runs in the previous module's
  nop slot) and none lands on the nop slot or after it (the next module's word 0 goes there).
- **Checked** (`modules/flipflop/check_flipflop.py`, 4 cases of 6 s): D-type follows In at every clock
  edge; RS with In unplugged toggles on all 288 edges (a divider by 2); RS with Rst from an LFO
  holds Q at 0 while Rst is high and toggles 152 times while it is low; RS with Clk unplugged sets
  Q on In and keeps it. NotQ is Q's opposite everywhere after the first 50 ms. Weak spots: in the
  set case In is already high at the first sample, so the edge is the start; and once, in the
  toggle case, NotQ had a stray value for 2 samples 4 ms in, while the patch was being set up,
  not explained.

## Plain LEDs, and the FlipFlop's (2026-10-16)

- **A plain LED is registered with `$116832(slot, section, module, value routine)`** (the
  RndPulsGen's), on the slot's LED list (`+$5636`), in the outputs case of `+$0C`. The value
  routine returns 1 (lit) or 0; it reads the module's data through the host port, X with
  `$10C32E` (host command `$BB`) or Y with `$10C2F6` (`$BC`), at the record's base (word at +8 for
  X, +10 for Y, of both records) plus the word.
- **One LED per module**: the list's add routine (`$1168FC`) returns at once when the module is
  already in it, so a second call for the same module adds nothing. The FlipFlop lights Q (the
  G2's NotQ LED is its opposite anyway).
- The editor gets them in `Lights` (NMInfo `$39`): a start index, then 2 bits per LED. G1-Emu's
  `g1patchtest` logs the PC Port with `G1_PCPORT_LOG`; `modules/flipflop/check_flipflop.py` checks that LED 0
  goes on and off with the FlipFlop toggling.
- NME: `<light ... type="led">` in `modules.xml` and in the theme. The FlipFlop's panel is now
  laid out like the G2's.

## An audio type's LED (2026-12-12)

- **An audio type registers its LED with `$116874(slot, section, module, value routine, part)`**, as the
  EqMid does (its `+$0C`, `$13EB2A`), with part 0. `$116832`, the RndPulsGen's, is the same call with the
  part fixed at 1 (control): an audio type registered through it is polled with its control records,
  which an audio-only type has empty, and reads nothing. Both add to the same list (`$1168FC`); in the
  3.03b `$116874` is `$20` up, as its neighbour.
- **The records an audio LED is polled with give the X base as two words**: the voice area's start at
  `+4` of the first, the module's place in it at `+6` of the second (`+8` of the first is where the
  module's X ends). Measured in G1-Emu's X dumps (`G1_DUMP`): a StrikeFold after an OscA has its words at
  `$6C`, the records' `+4` `$60` and `+6` `$0C`; a Kick8 alone at `$60` with `+6` 0. The EqMid's own value
  routine reads at `+4` too (through `$10C414`).
- **Lit means above 0**, as a G1 logic signal is high: a gate's raw value from a bipolar LFO is not 0 on
  its low half either (the Envelope's LED was lit all the time with "not 0"). The value routine shifts
  the 24-bit word up by 8 and tests the sign (`lsl.l #8,d0 / tst.l d0 / sgt d0`).
- The DSP number is pushed as a word after `move.b (a2),d0`; d0 held the address before, so its high
  byte came along (`$0400` for DSP 0 at an address of `$489`). It is cleared first now (`moveq #0,d0`).
- Twelve of our modules light from an X word they already had (no DSP code changed): the drums' Trig,
  Speak's and StrikeFold's, the LPG's ping held, the Organ's gate, Lucy's output (Animatek's String,
  Envelope and Random: branch `animatek-panels`). `tests/check_leds.py` finds each module's own LED as NME numbers them
  (`LightMeterLayout`: the poly section first, then the common, by module index, every module as many as
  its theme's `led` lights) and plays its patch with a note (lit) and without (never lit), or, when the
  patch clocks the module itself, wants it seen lit and dark.
- **Op4 is left without one**: its gate word (`GT`, X 36, `$7F0000` when high) is written by its gate
  job, and in G1-Emu the word read at the record's place stayed 0 while a note was held. Not found yet.

## Type 122: Noise S&H (2026-10-16)

*Taken out on 2026-10-17 to free type 122: a G1 Noise into a Sample&Hold does it. Its code and
test are in git history; its noise lives on in the Turing Machine.*

Our own module (Javier's idea): on Trig's rising edge it holds a noise value; Out gives it and
Inv its mirror. Parameters: **Range** (1–5 octaves) and **Uni/Bi**. `dsp/noise_sh.asm`, 26 words,
control rate: a 24-bit Galois shift register (taps `$E10000`, x^24+x^23+x^22+x^17+1) steps once a
sample (`lsr a` and `eor x0,a ifcs`); the edge holds its word; every sample the held noise is
scaled: Out = N·A + U·A, Inv = U·A − N·A, with A = 6 semitones per octave of range and U = 1.0 (Uni)
or 0 (Bi). Built on CompareAB with one input, two outputs (in the descriptor) and two parameters.

- **A semitone is 1 control unit** at a pitch input with its amount at 127: measured with a
  Constant into an OscA (+12 units: 262 → 524 Hz, +24: 1047 Hz). The logic high, `$200000`, is 64
  units, so a unit is `$8000` in the DSP.
- **Parameters of our own** (`param_routines`, `write_x_routine` in `patch_rom.py`, reusable): a
  `+$00` that hands every value over unchanged, a `+$04` that sends each parameter to its routine
  through `$10C49E`, and per parameter a routine that writes an X word with `$10D142`: Range
  writes A = (v+1)·3 << 16, Uni/Bi writes 1.0 or 0. Their own table (`Range` max 4, `Uni` max 1),
  so NME's widths (3 and 1 bits) match.
- **How a parameter reaches the DSP, live** (found because Range did nothing when turned):
  `+$04` does not write anything itself. With `$10C49E` it copies the parameter's record and
  **returns the routine** that will write the value, which the OS calls later, at patch load and
  on every change. Before a live change the OS asks **`+$08`**: 0 means "this routine", while the
  Mixer's answers 1 after `$113834` (the morph and smoothing path, it seems). CompareAB's `+$08`
  is a bare `rts` that leaves `d0` as it was, so the Noise S&H's changes never reached its
  routine; it uses ClkDiv's now (`clr.b d0`). **Every type with parameters of ours needs a `+$08`
  that answers 0.**
- **Checked** (`tests/check_noise_sh.py`, three cases): every Trig edge changes Out and nothing
  else does; 1 octave Bi spans −6.0..+6.0 semitones, 5 octaves Bi −29.9..+29.9, 3 octaves Uni
  0..35.9; Out + Inv is 0 (Bi) or 36.00 (Uni) within a hundredth of a semitone (the output chain
  truncates by a bit: x and −x come out one or two LSB apart).
- Every voice starts from the same seed, so the voices of a poly patch draw the same sequence;
  a seed per voice is still to do.
- NME shows Range in a display ("1 Oct"… "5 Oct", formatter `fmtOctaves1to5` in the `g1-mods`
  branch) and Uni/Bi as a button.

## A module's record in the OS's RAM (2026-10-16)

Found because adding any module live to a patch with a Noise S&H stopped the oscillators and left
clicks (Javier). In G1-Emu, with `g1patchtest --add-module-at`, `G1_WATCH_PC` and `G1_RAMDUMP`:

- **Every module has a record in the slot's RAM**: `$24` bytes of header (the type at `+$0E`, the
  position at `+$0F`/`+$10`, the name at `+$13`) and 8 bytes a parameter from `+$24` (the value in
  the fifth). They are laid out one after another by a bump allocator (`$1197BA`): the next one
  goes at `$18C1CA` + what the slot has used, and the size it adds is **the descriptor's word at
  `+$24`, in words**: `$12` for CompareAB (no parameter), `$16` for ClkDiv (one), `$1E` for the
  Mixer (3) (three), `$32` for type 25 (eight).
- The Noise S&H had CompareAB's `$12` with two parameters: a module added after it got its record
  written over the Noise S&H's parameters, and the OS, re-sending them to the DSP for every voice
  (`$10DA00`, with each value through `+$00`), sent 5 and `$8A` instead of the patch's values: a
  scale five times too big, the oscillators driven off the scale, clicks. A full upload hid it
  (records laid out fresh, the next one after the last). Now every type's descriptor says
  `($24 + 8 × parameters) / 2` (`record_words` in `patch_rom.py`).
- `tests/check_insert.py` adds a FilterE live to each test patch and checks the outputs go on as
  before; it passes, and the other tests too.

## A control type, described once (2026-10-16)

The three bugs of the day (NotQ sharing a word, the knobs dead live, the record overwritten) all
came from fields copied from a donor and fixed by hand. `control_type` in `patch_rom.py` now
builds a control-rate type from its DSP file, its X words' initial values, its parameters
(`Param`: name, maximum, the X word it goes to, a 68k transform) and maybe one LED, and derives
the rest: the counts at `+$18` (inputs and outputs from the `@inN`/`@outN` marks), the parameter
table and routines, ClkDiv's `+$08`, the connection routine, and the descriptor (outputs,
cycles, X and P words, the record's size). The descriptor starts from ClkDiv's, whose other
fields are checked to be zero. The cycles are the code's words plus 4 a branch (worst case;
the FlipFlop said 16 more, now 36). The FlipFlop and the Noise S&H are built with it; every test
passes as before.

`tests/check_nme_data.py` compares, for every new type, what the OS was built with against NME's
data: each parameter's maximum and the inputs and outputs in `modules.xml`, and the bit widths
in `ParameterEncoder.cpp` (its `g1-mods` branch, read with `git show`). `tests/run_all.py`
runs every test.

## Type 123: 5-Step Seq, and a row of step LEDs (2026-10-16)

- **The step's value is read at r3 + the step**: the step is a plain integer in X[0] (`add #<$1`,
  `cmp #<$5` work on b1), `move r3,a / add b,a / move a1,r2` and `x:(r2)`. r2 is a scratch
  register between modules: Clavia's CtrlSeq uses it (and r5) the same way, though it keeps the
  step as an absolute address its 68k routines relocate; a step relative to r3 needs none.
  `lua (r3+$5),r3` skips the five values.
- **The step LEDs are a led-array on the meter list**: the outputs case of `+$0C` calls
  `$1169BA(slot, section, module, value routine, 0)`, the last argument a word (the CtrlSeq
  clears the word left on the stack), and the value routine returns the step, or 16 for none, as
  the CtrlSeq's does. NME draws it from the Meters message (`$3A`, the module's B value); its
  theme's `led-array` takes `steps="5"` now (branch `g1-mods`).
- The knobs: (v − 64) control units, `(v − 64) << 15` in the parameter's 68k transform.
- **Rst as the G1's sequencers have it** (measured on the CtrlSeq, same clock and reset): a Rst
  edge changes nothing at once and arms the sequencer; the next clock, or one in the same sample,
  goes to the first step. It starts on the last step, so the first clock plays the first. The
  first version jumped to the first step at the Rst edge, so it ran a step ahead of a CtrlSeq
  reset with it (Javier: the sequencers would not sync). The CtrlSeq's output changes one control
  period (4 samples at 96 kHz) after ours at each clock: a fixed latency, not a step.
- `modules/step-seq-5/check_step_seq_5.py`: the steps in order with the clock, a knob turned live, the step in the
  Meters messages, and **in step with a CtrlSeq** (`modules/step-seq-5/seq5-ctrlseq.pch`, Rst from an LFO, its
  edges between clocks); `check_insert.py` plays it too.

## Type 124: Turing Machine (2026-10-16)

- **A 16-bit register in one X word**, an integer in a1/b1: on a Clk edge `asl b` moves it up,
  the leaving bit (the register `and` a mask, `1 << (Length-1)`, which the Length routine writes)
  comes back with `or #<$1,b`, and `eor #<$1,b` flips it; `and` with $FFFF keeps 16 bits. The
  logic immediates (`or`, `eor`, `and #<$1`) work on b1, as `add #<$1` did in the 5-Step Seq.
- **The coin toss**: the Noise S&H's Galois register, stepped every sample, shifted once more so
  the draw is 0..$7FFFFF, against (127 - Prob) << 16: Prob is bipolar, as the original's big
  knob (Javier found a one-way 0..127 knob with both ends locked confusing): 127 (right) never
  flips, 64 (centre) flips half, 0 (left) 127 times in 128, the pattern inverted each pass.
  NME draws it from the centre (`value-64`, default 64).
  Lock is its own X word, tested on the edge (a second parameter on the same word is not
  possible: each routine writes a whole word).
- **CV** is the low byte `asl #$d,a,a`: 0..$1FE000, 0 to +64 units, as a G1 logic high. **Gate**
  is bit 0 while Clk is high, so ones in a row give separate gates.
- r3 stays on the register after the Clk test and the rest is read at offsets
  (`x:(r3+$n)`, one word each), `lua (r3+$7),r3` at the end: no pointer walking to keep equal
  on both paths.
- Length is 1–16 (`value+1`, a formatter NME has) rather than the 2–16 planned: no NME change.
- `modules/turing-machine/check_turing_machine.py`: Prob 127 repeats every Length clocks (8 and 16), Prob 0 comes back
  inverted after Length, gates 1, 4 and 8 are their bits, Scale 64 halves CV, the Meters
  messages carry the byte, Lock holds it, 64 drifts, CV changes only on clock edges, Gate is bit 0
  and Clk. `check_insert.py` plays it too.
- **Eight gates, Scale and the 8 LEDs** (2026-10-17, Javier's bigger module): outputs 1-8 are
  bits 0-7 while Clk is high, each `clr b / lsr a / tfr x1,b ifcs / move b,x:$0` (the bits
  shifted out through the carry; a is cleared first when Clk is low). The Gate output went: it
  was gate 1. Scale multiplies CV (`mpy`, the fraction (v << 16) + (v << 9)). The LEDs are the
  meter list with `bits_routine` (the register's X word `and` $FF): the OS sends bits 0-6 on B
  and bit 7 on A, and NME's `led-array` with `bits="true"` lights one LED a bit. Height 5.
- **Not yet**: a Rst, and the expander's mixes (1+2, 2+4, 4+7, 1+2+4+7).

## Type 125: Scale Quantizer (2026-10-17)

- **The pitch scale**: a semitone is one control unit ($8000) and **0 is note 64, an E** (the
  Keyboard's Note out): the first version took 0 as a C, so "C major" was E major. The key's note
  is (n + 4 - Root) mod 12.
- **In to semitones**: `+ $4000`, `asr #$f,a,a`: a1 is In rounded to the nearest semitone,
  negative ones too (an arithmetic shift floors).
- **mod 12 without a divide**: m = n + 136 - Root (never negative for the inputs a G1 has), times
  ceil(2^23 / 12) with `mpy`: b1 = floor(m / 12), exact for every m up to a few thousand; 12q by
  shifts (`asl #$2`, `asl`, `add`).
- **A table of 12 corrections per scale**, the distance to the scale's nearest note (the lower
  one on a tie), computed in `patch_rom.py` (`SCALES`, `corrections`) and written whole by the
  Scale routine: `write_table_routine` writes a value's row of signed bytes to 12 X words, one
  `$10D142` each, and `Param(..., table=)` builds it. The DSP looks it up at r3 + 5 + the note,
  through r2.
- **n2 is not scratch**: reading the table with `move a1,n2` / `x:(r2+n2)` stopped the whole DSP
  (the LFO next to it froze); the address made in b and `move b1,r2` works.
- NME shows the root, the scale's name and the octave with formatters of its own; their names
  are in NME, so `check_nme_data.py` checks it has as many scale names as `SCALES`.
- `modules/scale-quantizer/check_scale_quantizer.py`: an LFO over the whole range into In, and every sample of Out the note
  the table gives, for the 16 scales on C and three other roots and octaves; `check_insert.py`
  plays it too.

## Type 126: 8Counter (2026-10-17)

- The 5-Step Seq's clock and Rst code (Rst arms, the next clock goes to the first step, it
  starts on the last), the step 0-7 in X[0] for a row of eight step LEDs (`steps=(0, 7)`), and
  eight outputs, each `clr a / cmp #<$k,b / tfr x1,a ifeq / move a,x:$0`: high for the whole
  step. No parameters (NME's encoder has an empty case for it, which `check_nme_data.py` wants).
- `modules/counter8/check_counter8.py`: a model of the counter on the recorded clock and an LFO's Rst, and
  every sample of Out 1, 2 and 8 the model's, from the first Rst on. Before it, the counter may
  be a step behind the model: the first clock can come while the patch is still being set up
  (the 5-Step Seq too; nothing to fix). `check_insert.py` plays it too.

## Only 128 types (2026-10-17)

- The type table at `$1C3B00` has 128 entries, and a patch keeps a type in 7 bits: there can be
  no type 128. 127 is Clavia's PolyAreaIn. In a RAM dump after boot, the unregistered entries (the
  default routines `$1198FE`...) are 0, 6, 41, 42, 55, 56, 60, 93, 101, 109, 116 and 119-126, the
  same ones modules.xml has no module for. `FREE_TYPES` in `patch_rom.py` lists them (without 0)
  and `add_type` refuses any other: types 127 and 128 were nearly used.
- The same day, the Mixer Inv (119) and the Noise S&H (122) were taken out to free their types:
  eleven free now (`PORTING.md` has the plan to spend them, a type per family).
- NME's `test_mods_categories` took every mods type as 119 or above; it knows the free types now.

## Type 101: Mux8-1, with the Sw8-1 (2026-10-17)

- The G2's Mux8-1 and Sw8-1 in one type, to spare types: the input picked is Sel (a knob, 0-7)
  plus Ctrl in steps of 8 units (`asr #$12`: Ctrl / 2^18), held to 0..7. Unplugged, Ctrl is 0
  and the knob picks.
- Picking without an index: each input is read and `tfr x0,b ifeq` after `cmp #<$k,a`, eight
  times (an input's address is patched into its own word, so they cannot be indexed).
- The LEDs: the input picked in X[2], a led-array of 8 (`steps=(2, 7)`). The OS sends a meter only
  when it changes, starting from 0: with In 1 picked nothing is sent, and NME lights the first.
- Control rate: for levels and gates. Audio through it is sampled at the control rate.
- `modules/mux8/check_mux8.py`: eight Constants of known levels, and every Sel and Ctrl tried picks its
  input; `check_insert.py` plays it too.

## Type 6: Random (2026-10-17)

- **The G2's randoms in one clocked module**, since the G1 already has free-running ones: Seed,
  Poly, Step, Edge, Prob and Length. One engine does Random A/B (Out), Rnd Trig (Trig and Prob)
  and Rnd Pattern (Seed and Length).
- **A seed per voice is possible**: a parameter's routine is called once a voice (`$10DA00`),
  and the structure it gets has the voice in its byte 2 (what `$10D142` reads to find the voice's
  X base). The Seed routine (`seed_routine`) writes the seed's value, the voice's, and a "load"
  flag, three `$10D142` calls; the DSP loads seed ^ (voice & Poly).
- **The draw**: 16 steps of the 24-bit Galois register a clock (unrolled, 32 words), so the top 16
  bits are new each clock; Out from all of it (a quarter, ±64 units), the chance from the low 16.
  After the shifts a2 is still the old sign (`lsr` moves a1 only): the register is read again
  before it is used as a number (the first version spanned ±128 units).
- **Out** moves toward the draw by Step (`T + S (draw - T)`), and glides with Edge, a factor of
  1 down to about 2^-16 (`($800000 - (v & 7) << 19) >> (v >> 3)`), on a 48-bit Out (two X words)
  so a slow glide still moves.
- **Load**: the first clock after the Seed is written, after a Rst edge (armed, as the
  sequencers), and every Length clocks. A patch takes about 15 clocks (at 48 Hz) to set up before
  a recording starts; the Seed routine sets the load flag, so the values start from the seed.
- `modules/random/check_random.py` checks the values against a model in Python, one by one, for two seeds,
  and Length, Rst, Prob, Step and Edge. Poly the bench cannot check (it plays one voice): Javier
  checked it by ear, chords on a Random in Poly give a sequence a voice.

## Type 41: Bits (2026-10-17)

- The G2's BinCounter, ADConv and DAConv in one module, with a Mode selector and the connectors
  of all three (Clk, Rst, In, B1-B8 in; Out, Bit 1-8 out), as the DrumSynth has many: no virtual
  modules needed. Each mode makes a byte; Out is it as a level (<< 13, 0..+64 units), Bit 1-8 its
  bits, the eight LEDs (the meter, `bits=(0, $FF)`) show it.
- Count: the 5-Step Seq's clock and Rst, the counter in its own X word, so it keeps counting in the
  other modes. A>D: In `asr #$d`, held to 0..255. D>A: B8 down to B1, `asl b` and `add y1,b ifgt`
  (y1 = 1): a conditional add, one word.
- NME's three-way selector is a `button` with `cyclic="false" landscape="true"`: three segments
  in a row.
- `modules/bits/check_bits.py`: Count a step a clock with its bits and LEDs, A>D against an LFO in
  every sample, D>A from eight Constants. `modules/bits/bits.pch` starts in D>A: `check_insert.py`
  compares the peak of the first and last seconds, which a counter's ramp would not keep.

## Type 42: Level (2026-10-17)

- The G2's ModAmt, MinMax, T&H and WindSw in one module with a four-way Mode selector, inputs A
  and B, Out 1 and Out 2, and Amount, Lo and Hi. ModAmt: Out 1 = A (1 - Amount + Amount B), B
  as 0..1 over 0..+64 units, Out 2 the rest of A. MinMax: the lower and the higher. T&H: Out 1
  tracks A while B is high, Out 2 while low. Window: Out 1 is A and Out 2 high while Lo <= B <= Hi.
- MinMax without branches: `cmp x1,a` then `tfr x1,a ifgt` and `tfr y0,b ifgt`.
- `modules/level/check_level.py` checks every sample of each mode against its formula (two LFOs, a
  clock, a Constant); `level.pch` starts on ModAmt with the Constant, steady for
  `check_insert.py`.

## The Random's Bi/Uni (2026-10-17)

- A seventh parameter, Uni (Javier: a filter or a resonance wants a positive signal): Out becomes
  (Out + 64 units) / 2, 0..+64, with an `asr` and an add at the output. A patch saved with the
  six-parameter Random loads its Out as Bi.

## Type 55: Envelope (2026-10-17)

- The G2's ADDSR, H, D and AHD from one engine: attack, decay 1 to Level 1, decay 2 to Sustain,
  release, each an exponential approach by a factor a control sample (the Random's Edge formula:
  from at once to about 2.4 s a time constant, some 17 s down to -60 dB). Gate mode holds at
  Sustain and releases when Gate falls (ADDSR); Trig mode goes on into release at Sustain, whatever
  the gate (D, H with Decay 1 at Level 1 as the hold, AHD).
- The attack aims at 0.3 to reach the top (0.25, +64 units) and stops there; a decay moves on
  within $200 of its level; the release stops at 0 there and End goes high. Env is kept in 48 bits.
- Stage numbers are kept in X words (an 8-bit immediate move to a data register would land in its
  top byte, not as an integer).
- The recording of a level at 0 reads about 0.009 units: the output chain leaves a hair of offset.
- `modules/envelope/check_envelope.py`: the levels (top, Level 1, Sustain), the release's time constant (684
  samples against 683 from the factor), Attack 40 against 80, End, Trig mode. `env.pch` has a
  fast enough gate for `check_insert.py`.
- Not yet: the Mod AHD's inputs that modulate the times.

## More room: the RAM the OS never touches (2026-10-17)

- **Found** as the first 14 KB were: NME's recorded session (2.1 MB, every byte read by the OS)
  replayed in `g1boot` and the RAM dumped at the end, then the same replay with the candidate runs
  filled with `$A5` just before it (a local, uncommitted fill option in `g1boot`), to tell a run
  the OS never touches from one it uses and leaves at zero.
- **`$1C57F0`-`$1EFECF` (170 KB) is free**: the pattern came out whole, and no code in the OS
  holds an address in it (the 198 longwords that fall in it are jump tables and data). Above it,
  up to `$1FFF00` (the reset SP), are the OS's stacks and variables; just below, a tick counter at
  `$1C57E0`. **The package runs from `$1C6000`-`$1E7FFF`** (136 KB), 32 KB kept below the stacks.
- **The 97 KB right after the old room (`$173810`-`$18BDA2`) is not free**: five OS buffers of
  exactly `$4B06` bytes from `$174684`, zero in that session, but the OS wrote their headers
  (`00 00 16 45 AA`...) as soon as they held anything else. The three 13.8 KB runs at `$1B16F0`,
  `$1B76F0` and `$1BD6F0` are used too (some 300 bytes written in each).
- **Storing it is now the limit**: the package lives in the ROM, inside the OS image the flash
  keeps (up to RAM `$16FFDF`). The bootstrap (52 bytes at `$166574`) copies the first 19 KB run
  (`$1665A8`-`$16B077`) and then the second (`$16B07A`-`$16FB7D`; the OS writes the bytes at
  `$16B078` and `$16FB7E`) to `$1C6000`. 38,352 bytes in all: with 13,460 used, **24 KB left**.
  Checked: all tests pass, and a ROM split by force (the first run cut to 4,000 bytes, the String
  in the second) plays the String, Turing and Envelope patches bit for bit as the normal one.
  The two 8 KB runs of "Where new code can live" could be a third and fourth stage if needed.

## Room for code: 2.3 KB left (2026-10-17, before the move)

- **The package (every new type's code, data and routines) runs from the 14 KB at `$170000`**
  ("Where new code can live"), and with the eleven types it takes 11,992 bytes: some 2.3 KB are
  left. A type takes 340 (Mix1-1A) to 1,480 bytes (Random); repeated blocks would save only 228.
  What it is made of: the DSP code at 4 bytes a word, the X data's initial values, a 68k routine
  per parameter (~40 bytes), the parameter table, the connection routine, the descriptor.
- **The big modules need more**: more DSP code, and a delay line's initial X data (zeros) would
  be 4 bytes a word (a 1,024-word string, 4 KB) unless the loader is pointed at zeros already in
  RAM. So before the String: find more room that the OS never touches while it runs (as the 14 KB
  were found: a long recorded NME session replayed and the RAM dumped), and point big buffers at
  zeros.
- **Audio parameters** (found for the String): the OS writes a parameter to a module's audio X
  through `$10C4B0(module, request, word)`, which fills a 12-byte request (the DSP's host port, the
  address = the voice's audio X base at +2 of its entry, + the module's at +6, + the word, and
  `$B5`), and `$10C248(request, value)`, which writes it. The control part's `$10D142` is the same
  with +8 and +8. The voice and module tables are the same for both parts.
- **The G1's Delay** (type 78, 2.65 ms at 96 kHz) takes 133 X and 131 Y words, its buffer split
  across both; NME rates that at 9.25 % of each: about 1,440 words of X and as many of Y a voice.
  A string's buffer at the full rate reaches down to 96000 / words Hz: 512 words 187 Hz, 1,024
  (about 70 % of X or of Y) 94 Hz; at half or a quarter rate it reaches 47 or 23 Hz.

## Type 56: Osc String, the first audio-rate type (2026-10-17)

- **`audio_type`** (as `control_type`, for a type's audio part): the Mixer (3)'s descriptor with
  our counts (audio cycles `+$02`, X `+$0E`, Y `+$12`, code `+$14`), the connection routine with
  part 0, `+$24` with the nop slots `$FE`/`$FF`, and the parameters written to the audio X with
  `write_audio_x_routine` (`$10C4B0` then `$10C248`). Checked first with a VCA (`vca_test`, the
  `audiotest` experiment): Level 127, 64, 0 gave 1.000, 0.504, 0.
- **X memory**: a module with 1,400 X words still loads in a patch with an oscillator; 2,048 does
  not (the patch is refused). The string takes 26 + 1,024.
- **The line is never initialised by the loader**: it copies the descriptor's X count from the X
  data, so past our 26 words it copies whatever follows; the code clears one word a sample from
  the start. No 4 KB of zeros in the package.
- **The period**: n = Note + Pitch (as an oscillator's: 0 units is note 64), L = L(135) *
  2^((135 - n) / 12). The octaves split into k and f; 2^f by a cubic (1 + 0.6951786 f +
  0.2261745 f^2 + 0.0786469 f^3, halved); then `rep y1` / `asl a` k + 1 times (rep never gets 0).
  L is kept * 4096 and read between two samples linearly. A first version was an octave high:
  the constant and the cubic were both halved.
- **The lowpass detunes**: y += k (x - y) delays the loop by about (1 - k) / k samples (measured
  1.89 against 2.03 at Damp 30, 15 cents flat). Damp's routine (`damp_routine`, with a `divu.l`
  of our own) writes that * 4096 too, and the code takes it from L: now within a cent at any Damp.
- **Decay** is the loop's gain once a round trip: 1 - a time factor / 8.
- `modules/osc-string/check_osc_string.py`: A1 to A5 from the knob, A3, A4, E5 from the keyboard, Damp 30 and 10,
  all within 2 cents (they are within 1); Decay 60 against 110.
- Lowest note 94 Hz (96000 / 1024). Lower: run the line at half or a quarter of the rate.

## The mark: an OS with modules says 3.09 (2026-10-18)

An editor has to tell an OS with modules from Clavia's, synth by synth: with several synths, a
Clavia OS can sit next to a modified one, and a module of ours sent to Clavia's would land on a
type it does not have. The IAm reply is where the synth says what it is, so the mark goes there.

- **The IAm is built by `$10B252`**, not kept as bytes: it waits for the send buffer
  (`$1A5BBC`), writes `F0 33 00 06`, sender 1 (`(6,a2)`), version 3 (`(7,a2)`) and 3
  (`(8,a2)`, a `move.b #$03` at `$10B288`), then the serial number from `$1258D2` in three
  7-bit bytes (bits 14-19, 7-13, 0-6) and the model from `$1C3AAC`, and sends 12 bytes. The
  byte NME's PDL calls "reserved" is the serial's top: G1-Emu's flash has no serial, so it
  reads `3F 7F 7F`; a real G1 sends its own. Not free, then.
- **The version's minor is**: Clavia's editor 3.03 sets what it expects at startup from its own
  version (`0x004273e0`: major 3, the minor's tens 0) and takes a synth whose major is 3 and
  whose minor / 10 is 0 (`0x00426890`, `../G1originaleditor`), so 3.00 to 3.09; a `7F` there
  is the update mode. NME takes any. Clavia never released a 3.09.
- So the builder changes that one `move.b` to `#$09` (`VERSION_MARK`, `tools/g1rom.py`) in
  every build with modules, and NME takes a synth that says 3.09 as one with them
  (`ConnectionManager::isModsVersion`), until it disconnects. `tests/check_mark.py` boots both
  ROMs in G1-Emu: Clavia's says 3.03, ours 3.09, and NME looks for the same number.

## Trying it by hand

`./run-g1emu.sh` starts G1-Emu's window with the ROM of every new type, on its own flash
(`out/flash-all.bin`) and with `G1_OS=` so the settings' `os =` does not replace the modified
OS; close the usual G1-Emu first (same MIDI ports). `./run-nme.sh` starts NME from its `g1-mods`
branch, whose palette has the new types. A stock G1 (or G1-Emu with Clavia's OS)
refuses a patch with them. In the maintainer's desktop both have launchers ("G1-Emu (G1-Mods)",
"Animatek NME (G1-Mods)", in `~/.local/share/applications`, outside the repo).

## Next

- More room for code (or the builder), then the next big modules (`PORTING.md`); NME's virtual
  modules for the switches and the G2 mixers.

There is no 68k assembler installed; the routines are short enough to hand-assemble and check
with `g1boot ... dis`, or `vasm` can be built.

## A MIDI Out module, as the G2's (2026-10-19)

Asked for by users: the G1's sequencers playing notes out of its MIDI Out. The G1 already sends
CC there (knob moves), so the port is wired and the OS can write to it: the 68331's SCI
(`../G1-Emu/NOTES.md`, "two independent serial ports").

**How the G2 does it** (`../G2-Emu`, Ghidra on the demo's Mac binary, read only, 2026-10-19):
the DSP part of NoteSend only watches the gate and leaves a "pending" word in its Y memory with
the note and velocity next to it; the CPU polls every MIDI module's memory over the host port
(`CPatchMIDIOut::PollQue`), builds the note on or off from those words, sends it, and clears the
pending word with a host command. The DSP never touches MIDI: it is a mailbox the CPU reads.

**The G1's MIDI out, read 2026-10-19 (factory OS, linear disassembly of ROM `$C800`):**

- **The sender** is `$103556`, called from the timer interrupt (`$1009BC`), one byte per call
  when the SCI can take it (`SCSR $FFFC0C` bit 8, data to `SCDR $FFFC0E`). In order of priority:
  a MIDI clock `$F8` when `$1C5354` is set; the **byte queue at `$15E2D2`**; the 3-byte queue at
  `$15E5E0` (sent as whole messages); the 2-byte queue at `$15E8EE`; the SysEx buffer at
  `$1A5724` (length word, data from +2).
- **Each queue** is a ring of `$300` bytes: data from its base, read pointer at `+$300`, write
  pointer at `+$304`, last address at `+$308`, count (word) at `+$30C`. Writing: store, bump `+$304`,
  wrap to the base past `+$308`, then `addq` the count (one instruction, so safe against the
  interrupt that drains it).
- **The OS already has note senders**: `$103790(note, velocity)` queues `$9n note vel` and
  `$1037FC(note, velocity)` `$8n note vel` into the byte queue, once for each channel in the list
  at `$15EBFD` (count at `$15EBFC`, built at `$103A54` from the slots' channels). Their only
  callers are the keyboard scan (`$117A6E`, `$117AF8`, `$11795C`, `$117B2C`): it is the keyboard
  model's key-to-MIDI path, alive but unused in the rack. The CC sender is `$1038D2(channel,
  controller, value)` (3-byte queue, a pending message for the same controller is updated in
  place); `$103868` sends CC 64, `$10395A` bank (CC 32) and program change.
- So a module of ours **sends a note by writing three bytes into the byte queue** with its own
  channel (the senders above use the keyboard's channel list, not ours), the same way they do.

**The lights' path does not do for notes.** The value routines (`$1169BA`) are polled from
`$116A3E` only for the active slot (`$1C3ABE`), 5 entries at a time, and only while the PC port
is free (`$1177A2`, `$1A5BBC`): they exist to feed the editor. A MIDI Out module needs its own
poll: a list of our own (slot, DSP, X address, channel), filled by the module's `+$0C` like the
light registration, and walked from the OS's main loop, reading each mailbox with `$10C32E` and
writing the note into the byte queue. Not from the timer interrupt: the host port reads would
race the main loop's. (The dial's decoder, `$104DAA`, is not the main loop: the timer interrupt
calls it, at `$1009B0`.)

**The main loop** is the end of `$100ACA`, the last call of the OS's start (`$109754` →
`$1097FC`): from `$100E6E` it calls `$1156BE` and `$1133EC`, takes the next event with
`$100208` (a word: `$04xx` a panel button, `$01xx`...), handles it, and branches back to
`$100E6E` (`$101122`); with no event it goes to `$101126` (the editor's lights among other
things). So the hook is the `jsr $1156BE` at `$100E6E`: pointed at a routine of ours that calls
`$1156BE` and then polls, it runs once a turn of the loop, events or not.

Still open: the hook into the main loop, what the DSP side keeps (gate, note, velocity, a
pending flag cleared by the 68k, as the G2), notes left hanging when a patch changes (send note
offs), and the same addresses in the 3.03b update. **Testing is ready (2026-10-19):** G1-Emu's
standalone already sent the MIDI OUT to its `MIDI` port, and its plugin now has it as its MIDI
output (G1-Emu branch `midi-out-plugin`; Javier saw a knob's CC reach another track in Bitwig).
`g1patchtest --knob-at S:knob` prints what came out of the MIDI OUT.

## Type 60: Note Out (2026-10-19)

The plan above, made: `modules/note-out/`. Note and Gate in, Chan and Vel, and Gate again out
(Thru); a note on at Gate's rising edge with the note Note had then, its note off at the falling
edge.

- **The DSP side** (`noteout.asm`, 35 words) sends no MIDI. It counts Gate's edges and latches
  the note on each rising one, and keeps one X word: the count (a step of `$100`), the gate (bit
  7) and the note (0-127: 64 + Note in semitones, rounded). One host-port read tells the 68k
  whether anything happened and what. Chan and Vel go to X words of their own, for the 68k.
- **The 68k side** (`noteout_poll.s`) is the first of ours written in assembly, not hand-made
  hex: GNU as for the CPU32 in Digitakt-Mods' Docker image (`tools/m68kasm.sh`), position
  independent, the bytes kept next to it (`noteout_poll.m68k`; `build.py` checks they are for its
  type). The build points the main loop's first call (`jsr $1156BE` at `$100E6E`) at it
  (`Build.redirect_call`, applied by `patch_rom.py`). Each turn it calls `$1156BE`, then:
  - **finds the modules without a list**: 8 module pointers a turn, a cursor over the four slots'
    common and poly pointers (1024 in all), the type at `+$0E`. Up to 16 followed at once, each
    checked again every turn (its pointer still there, still our type) before it is read, so a
    patch changed or a module deleted drops it, with a note off for a note it left on.
  - reads each one's word with `$10C32E`, at the voice record's X base (`+$228` of the section's
    pointers, voice 0) plus the module's: on a change, the note left on goes off and, with the
    gate high, the new one goes on, the channel and velocity read then. A velocity of 0 is sent
    as 1.
  - queues the three bytes into the byte queue at `$15E2D2` as the OS's own note senders do; the
    timer interrupt sends them.
- **Found on the way:** the whole scan at once (some 1 000 pointers every 256 turns) held the main
  loop up long enough for the OS to miss a patch upload (no ACK; G1-Emu's boot display showed
  dropped characters too). The OS does timed things in its main loop: the poll must stay short.
- **Found later the same day (Javier): the module after it stopped.** A second NoteSeq in the
  patch stood still, and a ClkDivFix added live silenced the MIDI. The DSP code read its words
  at offsets from r3 and left r3 there, but **r3 walks through every module's X data**: each
  module must leave it past its own (`lua (r3+$n),r3` before the nop, as the others do), or the
  next module runs on its words, and writes over them. With nothing after it (the first tests)
  it did not show. Now it moves r3 on, and `check_note_out.py` has an LFO after it in the
  patch's order. It also got its output then (Gate thru): first suspected, not the cause.
- **What is not there yet:** only voice 0 of a poly section is read (a Note Out is one voice's
  anyway: in the common section, or a mono patch); edges closer together than one turn of the
  loop are merged (a note shorter than that is lost, a retrigger is an off and an on); a patch
  uploaded with another Note Out at the very same record keeps the entry, and its note goes off
  only at the next change of its word; no SysEx, no CC.
- **Checked:** `check_note_out.py` in G1-Emu (its g1patchtest prints the MIDI OUT since PR #79,
  in main since 2026-10-19): an LFO into Gate gives `90 40 64` /
  `80 40 40` in turn; a Constant of +12 into Note with Chan 3 and Vel 90, `92 4C 5A` / `82 4C 40`;
  Chan changed live to 5, the note on goes off on channel 1 and the next ones are on 5; a patch
  without it sends nothing.
- **Played by Javier (2026-10-19):** a G1 sequencer into Note and Gate in G1-Emu's window, the
  notes on another track in Bitwig. Bitwig on Linux reads raw MIDI cards only: it hears G1-Emu
  through the `G1` gadget card (`G1 MIDI 1`), which the emulator links by itself only when its
  `rawMidiCard` setting names that card (it said `G1Emu` here, and nothing arrived until
  `aconnect` linked the ports by hand).

## The first real G1 (2026-10-26)

**It does not boot.** `Roms/os-all.bin` (the 3.03 ROM's factory OS with the 13 types, built by
`g1update.py fromrom`) went into Javier's rack G1 through NME's *Device > Update Synth OS*
(branch `mods-layer-2`, Safe, about 12 minutes): the G1 took it, asked "Update flash?", wrote it.
At power-on it shows its name and `V3.03` and stays there: the OS runs, then hangs. The same image
boots and plays in G1-Emu (2026-10-25).

**The way back worked**, the first time with NME: Shift + Store at power-on, *Update Synth OS*
with `Roms/clavia-original/clavia-3.03b-os.bin` (the 25/10 capture through `g1update.py unpack`),
Safe, Store; the G1 is back on Clavia's 3.03b.

Open: why the real one hangs. To look at, in this order:
- **The RAM the package runs from**, `$1C6000`-`$1E8000`: "never touched" was measured in G1-Emu
  (a filled pattern after an NME session); on the real board something else may use it (the DSP
  host port, the stacks of another state) or it may not be what the emulator says.
- **Clavia's factory OS from the flash.** Never tried on a real G1 without mods: the 3.03 ROM's OS
  installed as an update (not booted from the ROM with Shift + Patch/Load). If that hangs too, the
  cause is the image or its length (458,716 bytes against the 3.03b's 385,024), not the modules.
- **The stages inside the OS image** (`$166574` and `$16B07A`): untouched until the types are
  registered in G1-Emu; on the real G1 the boot may write them sooner.
- **Note Out's hook** in the main loop (`$100E6E`): a build without `note-out` tells it apart.

Cheapest test first: the factory OS alone, then one module (`flipflop`), then all.

**Second try, the same day: the length, not the modules.** Clavia's factory OS alone, as
`g1update.py fromrom` gives it (`Roms/tests/factory-3.03-os.bin`, 458,716 bytes: the OS ends at
$5DFDF and the rest is $FF up to what a flash holds), got **"Writing to flash / Write Error"** on
the real G1. Nothing of ours in it; what it shares with `os-all.bin` is the length, against the
3.03b's 385,024 ($5E000) that writes fine. After it, a plain power-on showed **"Update utility /
Curr ver 255.255"**: the failed write had left the flash's OS erased and the loader went into
update mode on its own (the safety net works without Shift + Store). Clavia's 3.03b brought it back.

**Why (read in the boot ROM the same day): the update utility erases six sectors, no more.**
After "Update flash? / Store", ROM `$4498` erases (`$104DC4`, ROM `$55C4`), writes (`$10489A`, ROM
`$509A`, a byte at a time, each polled) and verifies. The erase takes one argument: 1, as the
update calls it, erases sectors 0-5 (`$300000`-`$35FFFF`, the loop at ROM `$5894`: `moveq #6,d3`,
from `$310000` a sector at a time, sector 0 first with its header kept); 0 would erase all 16.
So **an OS image can be at most `$60000 - $20` = 393,184 bytes**. Clavia's 3.03b is 385,024;
`fromrom`'s images are 458,716 and our package lies in sector 6 (image `$66574`-`$69FD7`).
Sector 6 is never erased by an update: a write there only works on bytes still `$FF`.

What happened on the real G1, then: sector 6 was blank the first time, so `os-all.bin` was
written whole, the header too (else the loader would have gone to update mode, as the second time
did): **the hang at `V3.03` is real, not a half-written OS**, and still unexplained. Our package
then stayed in sector 6 (Clavia's 3.03b, sent back after, neither erases nor uses it), so the
factory image, whose sector-6 part is all `$FF`, could not be "programmed" over it (a flash only
clears bits; the polled byte never reads `$FF`): Write Error, nothing in sector 6 changed. G1-Emu
runs the same ROM code but its flash had sector 6 blank both times, so it never showed it.

Consequences:
- The builder must keep the image within 393,184 bytes: `fromrom` cuts at the last byte in use
  or refuses past `$5FFE0`. Clavia's OS uses up to `$5DFDF`: **8,192 bytes free** inside the
  erased sectors, against our 14,896. The package has to shrink (compressed, unpacked at boot)
  or live somewhere the update writes, or be written by something of ours.
- The real G1's sector 6 still holds our old package. Harmless to Clavia's OS; it blocks any image
  that reaches into it. Only an erase with argument 0 (all 16 sectors, the patch banks too)
  clears it from the boot ROM.
- G1-Emu should model it: an update should fail as the real one does when sector 6 is not blank
  (a feature for G1-Emu itself, there).
- Still open: why `os-all.bin` hangs on the real G1. `factory-3.03-os-short.bin` (Clavia's
  factory OS, 385,024 bytes) tells whether the factory OS boots from a real flash at all.

**The package moved into the update's room (2026-10-26).** `g1rom.py` now stores it right after
Clavia's OS (`$15DFE0`), with the 52-byte bootstrap at the room's end (`$15FFAC`); the bootstrap
copies the package **from the flash's copy** (`$35E000`) to `$1C6000`. Measured first: that 8 KB
filled with `$A5` in the ROM, booted in `g1boot` and dumped: 7,949 bytes still `$A5`, all but 12
at `$15DFE0` and none in the bootstrap's place (the MIDI queues at `$15E2D2`... only fill once MIDI
comes, after the registration). Room: 8,140 bytes, about four or five modules (flipflop 862,
the five control ones of the Turing group 6,382). A bigger build falls back to the old two runs
(`EMU_STAGES`), G1-Emu only, and `g1update.py` refuses its image. Checked: `all` is byte for byte
the old ROM; every module's test passes on a build of the new layout (`G1MODS_BUILD=` picks the
modules a test builds), in three groups of four or five. For a real G1: `Roms/tests/flipflop-os.bin`.
Next for all 13: compress the package and unpack it at boot.

**Clavia's factory OS boots from a real G1's flash (2026-10-26).** `Roms/tests/factory-3.03-os-short.bin`
(385,024 bytes, nothing of ours) went in through NME's update and the G1 started normally (Javier).
So installing the ROM's factory OS as an update works on the hardware, and the first try's hang
came from what we added (in the old layout: the package in sector 6, run from the RAM copy at
`$166574`), not from the factory OS nor the way it was sent.

**A module of ours plays on a real G1 (2026-10-26).** `Roms/tests/flipflop-os.bin` (Clavia's factory
OS with the FlipFlop, type 120, in the new layout: 393,184 bytes) went in through NME's update,
the G1 booted, NME (branch `mods-layer-2`) took it as a modified OS and offered the FlipFlop, and
Javier's own patch played: an EventSeq clocking the FlipFlop, Q and NotQ gating two AD-Env/OscA
voices, the FlipFlop's LED lit (screenshot in the session). The first one on the hardware.
So the old layout's hang came from where the package was (sector 6 / the RAM at `$166574`), and
the new layout works on the real board.

**A patch with the FlipFlop stored in a bank (2026-10-26).** Javier stored his FlipFlop patch on
the real G1 at 612 under the FlipFlop build, and it stayed. Under Clavia's OS that patch names a
type the OS does not have: before going back to Clavia's OS, clear or overwrite it (or never load
it there), as loading it may hang the synth.

**Packed: all 13 modules fit an update (2026-10-26).** A package bigger than the room as it is
goes packed: `tools/lz.py` (LZSS: a flags byte for eight items; a literal, or two bytes of
distance 1-4096 and length 3-18) and `tools/unlz.s` (66 bytes, assembled with `m68kasm.sh` into
`tools/unlz.m68k`), which the bootstrap calls (it saves a2; unlz saves d2-d3/a3) to unpack from
the flash's copy to `$1C6000`. The bootstrap and unlz (106 bytes) sit at the room's end. All 13:
14,896 bytes packed into 5,718, about 2.3 KB left. A build that fits as it is stays unpacked, so
the FlipFlop build is byte for byte the one that played on the real G1. Checked: every module's
test on the packed `all` build in G1-Emu (`tests/run_all.py`, all but the two that read NME's
source, which was on another branch); the packer round-trips the package and random data.
Not yet on a real G1: `Roms/os-all.bin`.

**All 13 packed hang on the real G1 (2026-10-26).** `Roms/os-all.bin` installed and the G1 stopped
at power-on showing `Modular` / `( 1)3`. Both builds with all 13 have now hung on the hardware
(the old layout and the packed one) and the FlipFlop alone played, so the cause may be one module
rather than the layout. Note Out is the first suspect: the only one with a 68k routine of its own
hooked into the OS's main loop (`$100E6E`), and the only one that does more than register a type.
Next, one install each: `Roms/tests/all-but-noteout-os.bin` (12 modules, packed: also tries unlz on
the hardware) and, if that boots, `Roms/tests/noteout-os.bin` (Note Out alone, unpacked).

**12 modules play on the real G1; Note Out is what hangs it (2026-10-26).** `all-but-noteout-os.bin`
(every module but Note Out, packed: 13,460 bytes into 5,044) booted on Javier's G1 and the modules
played. So unlz works on the hardware, and the two hangs of the full set came from Note Out, the
only module with a 68k routine hooked into the OS's main loop (`noteout_poll.s`, at `$100E6E`).
Why it hangs there and not in G1-Emu is open: to read next (what the real 68331 does differently
with that hook, its timing against the OS's MIDI queue, or an address that is only harmless in
the emulator). Until then a build for a real G1 leaves Note Out out.

**Note Out: a guess and a guard (2026-10-26).** Its scan follows every slot's 1,024 module
pointers, used or not. G1-Emu starts with its RAM at zero, so an unused pointer is 0 and skipped;
a real G1's RAM holds whatever it had at power-on, so an unused pointer may point anywhere: off
the bus (the 68331 waits for an acknowledge that never comes) or, one time in 256, at a byte
that reads as type 60, sending `$10C32E` a DSP number that does not exist. Not proven (the OS may
clear those tables; not found). `noteout_poll.s` now follows a pointer only inside RAM
(`$100000`-`$1FFF00`), even, with the section's DSP number 0-3. Checked: `check_note_out.py`, all
five cases, in G1-Emu. G1-Emu would show this kind of bug if it could start with its RAM filled
with noise (a feature for G1-Emu itself). To try on the hardware: `Roms/tests/noteout-os.bin`
(Note Out alone). The web page marks Note Out "G1-Emu only" (`real_g1` in its `module.json`),
leaves it unticked, and gives no OS update with it ticked.

**The guarded Note Out boots on the real G1 (2026-10-26):** `noteout-os.bin` (Note Out alone) started
normally, where the unguarded one in the full set had hung, and **its notes came out of the G1's MIDI OUT**
(Javier). So the guard was the fix, or at least it is enough. Every module has now played on the real G1.

**All 13 in one build play on the real G1 (2026-10-26).** `Roms/os-all.bin` (packed, 14,944 bytes into
5,758, Note Out guarded) booted on Javier's G1 and every module worked (Javier: "todo funcionando").
The end of the day: from "does not boot" to the whole set on the hardware.


## The Micro Modular

*(2026-10-29, Javier asked whether the modules could go into a Micro; they can, in G1-Emu's Micro model.)*

The Micro Modular runs **its own OS**, but it is the same code base as the rack's, built for one DSP: 69 % of the
16-byte runs of its 3.03b image are also in the rack ROM's OS, and so are 71 % of the rack's own 3.03b image's. The
patcher is written for the **rack ROM's OS** and its addresses (the type table at `$1C3B00`, the registration
list's last jsr at `$10DF1E`, the IAm's version at `$10B288`, the Mixer's data used as a template...), so the Micro
is a *relocation*: the same things, somewhere else.

- **Finding where.** Line the two OSes up on every 24-byte run that is in both exactly once (136,810 of them in
  one order), and read each address off the nearest run. `tools/micro_check.py <rack ROM> <Micro image>` does it and
  compares with `MICRO_ADDR` in `g1rom.py` (20 addresses: every OS routine the generated 68k code calls, the hook,
  the version, the Mixer's templates), and each one's first bytes are the same code. The type table is the one
  place the OS does not name an address: it is the constant the aligned code uses in place of `$1C3B00` (31 of
  31 uses agree: **`$17C09C`**), and the RAM dump after boot has its entries.
- **The same free types.** The Micro leaves the same 18 types unregistered as the rack (6, 41, 42, 55, 56, 60, 93,
  101, 109, 116, 119-126), so `FREE_TYPES` and the registry are unchanged.
- **More room, and less than a ROM.** The Micro's OS image is 354,016 bytes against the rack's 385,024, ending at
  `$1566E0`, so the package goes right after it with **39 KB** of room (the rack has 8 KB, and packs). The RAM it runs in
  (`$1C6000`) is untouched after boot in the Micro too (it leaves `$17DD76-$1EFEE5` free).
- **No ROM to start from.** The Micro's boot ROM is not Clavia's updater's, and G1-Emu boots the Micro's OS on the
  rack's boot ROM. So the patcher takes the Micro's **3.03b update image** (what the updater carries; G1-Emu's
  `Roms/Micro/extract-os.py` extracts it) and puts it where a ROM keeps its OS, in a blank 512 KB buffer, so every
  address below works as for the rack; the result is the OS image (`g1update.from_rom`).
- **How the code is translated.** `g1rom.py` keeps every address in the rack ROM's coordinates and `osa()` turns it into
  the target's when `G1MODS_TARGET=micro` (`patch_rom.py --micro`): in the data it reads and copies, and in the
  hand-assembled 68k, where `m68k()` translates the operand of each `jsr` and `move.l #,d0` and **stops** on an OS
  address that is not in the table, instead of calling the wrong place. The rack build is byte for byte what it was.

**Checked** (`tests/check_micro.py`, in G1-Emu's Micro model): the image builds (393,184 bytes, as the rack's, since the
bootstrap sits at the end of what an update erases); the loaded OS says 3.09; **the twelve types** have an entry in
the type table and nothing else changed; every example patch of a module on the Micro is taken and **sounds as on the
rack** (the same patch in the rack build of the same tree: the Micro's Out 1 carries the rack's Out 1 and 3, its Out 2
the rack's 2 and 4, summed: `seq5-ctrlseq.pch`'s Out 2 at 48 Hz and Out 4 at 9 Hz are the Micro's Out 2 at 6 dB over
each). G1-Emu gives the Micro no Out 3/4 (G1-Emu's #83).

**The check said ok for nothing, until 2026-12-16** (it said "type table: changed []" and "version WRONG" and still
"taken, plays" for every patch). Three causes, none of them in the build:
- **The bench had no Micro model.** `../G1-Emu/build` was built from a G1-Emu older than the Micro model (upstream
  main of 2026-10-19): its g1boot reads neither `G1_MODEL=micro` nor `G1_OS`, so both boots ran the rack ROM's own
  OS (4 DSPs, the rack's RAM at the Micro's version address). On a bench with the model (upstream main since
  2026-10-29, e.g. the `bench-tools`/`hang-tools` branches) the same build gives the twelve types and 3.09. The check
  now boots Clavia's plain Micro OS first and stops if 3.03 is not at the Micro's version address; `G1_EMU_BUILD`
  picks the bench.
- **The patches were written without our modules' descriptions.** g1patchtest writes a patch as NME does, from
  module descriptions; without `G1_MODULES_XML` (ours, `make_nme_data.py`) our modules went with the wrong parameters
  (`mux8.pch` was silent on the rack too, `string.pch` had no 2.5 kHz). The check now writes them and passes them.
- **"Taken" was only "uploaded"**, never "sounds". A patch the OS does not confirm (`pid=-1`, Clavia's plain Micro OS
  given one of ours) now counts as not taken, and one that is silent on the Micro, or not as on the rack, fails.

**The note on the Micro:** g1patchtest's note is NME's keyboard message on the PC Port; the Micro's OS, Clavia's own
3.03 too, plays nothing with it (an OscA on the Keyboard stays at the patch's E4, 329.5 Hz, for --note 60 and 72). Sent
through the MIDI port on channel 1 (`G1_MIDINOTE=1`) it plays C4. Whether a real Micro ignores NME's keyboard message
is not known (hypothesis: its one slot is addressed otherwise); the check sends the note through the MIDI port, on both.

**The Micro's start, and ours** (2026-12-16). The Micro has no LCD and, in G1-Emu, no LEDs: two 7-segment digits
(segments to `$201800`, then `$202000` = 1 or 2 says which digit; the OS multiplexes two bytes at `$1572F4`, left
then right, a segment lit when its bit is low, and a copy at `$1572F6` for blinking; its font is plain ASCII at
`$1572FA`, letters included). Clavia's start routine (`$1013F6`, called from the OS's init after the type
registration, so after our package is in RAM) shows **"3.0"** (sprintf "%d0" of 3, the left dot lit), blinks the
right dot three times (200/200 ms), waits 900, blanks for 100; then the program number (" 1"). G1-Emu's empty flash
adds **"IF"** before it (the OS initialising its patch memory: `$11E1D6`, "IF" at `$13C15C`), which a Micro with
patches does not show. Sampled in g1boot's Micro model, one boot a million instructions.
`G1MODS_HELLO=1` and `G1MODS_LABEL` are one thing on the Micro (`system/hello/micro.s`, `_micro_start` in
`g1rom.py`): the call that shows "30" (`jsr $102942` at `$10142E`) goes first to micro.s, which sweeps one lit segment
around both digits (HELLO: two rounds of eight, 50 ms a step), scrolls **" G1-Mods R23 "** through them (the label
if there is one, 250 ms a step) and goes on into the OS's call, so Clavia's "3.0" and the rest follow as before.
Seen in g1boot (the digits are what G1-Emu's Micro box draws, `microDigit`): sweep, `G1`, `1-`, `-M`, `Mo`, `od`,
`ds`, `s `, ` R`, `R2`, `23`, then "3.0" with its blinking dot; the routine's 28 draws counted at its `show`
(16 sweep steps, 12 windows). The rack's label replaces "V3.03"; the Micro keeps its "3.0" after ours (two digits:
nothing else says the OS's version). Not on a real Micro.

**Every module on the Micro** (2026-12-16, branch `micro-all`). All of our modules but three are on the Micro
now (and those three since 2026-12-17, below), the frames' variants included: 53 types (15 with a number of their own, 38 internal), in one image of
276 KB against Clavia's 354,016 bytes. Three things made it:
- **The OS places**, read off the same alignment (`MICRO_ADDR_MORE` and `MICRO_RAM` in g1rom.py,
  `tools/micro_check.py` proves them; table below). Each code address was read in both disassemblies: the same
  code, the bytes that differ in it operands that name another place of the OS, each where the alignment puts it.
  A RAM variable has no code to line up: every long in the rack's OS that names it, read at its place in the
  Micro's OS where that place is certain, names the Micro's (none against).
- **Room**: the Micro's OS packed (tools/packos.py as for the rack, 354,016 -> 133,624 bytes) and the whole
  package after it in the flash (`MICRO_PKG_FLASH` $322000, 137,120 bytes for `all`), copied at boot to
  `MICRO_RUN` $180000. Nothing of ours is read from the Micro's flash after the boot (put_flash is put there), so
  its store's erases, which are not the rack's, need no change. The moved type table at $1E5000 as on the rack.
- **One slot**: the Micro's slot is the rack's slot A ($6000 bytes, its type table right after), so the frames'
  scan stops at slot 0 there (`LAST_SLOT`).

| What (rack 3.03 ROM) | Micro 3.03b | Proof |
|---|---|---|
| section 91 reader `$11D86A`, its handler's jsr `$11B00E` | `$115EC8`, `$1136DC` | 16/16; 13/16, the jsr's operand $115EC8 |
| sub-command $42's end `$11B000` | `$1136CE` | 15/16, bra.w's target lines up |
| instance initialiser's end `$103E78`, module dump writer `$11DD08` | `$10262C`, `$116366` | 16/16 each |
| parameter dump writer's jsr `$11F23E`, its type routine `$112B6E` | `$11789C`, `$10BFD2` | 13/16, operands $10BFD2 and the slots |
| live compile `$10B6AE` | `$104C94` | 13/16, operand $109ACA (the rack's $110666) |
| morph laws `$115602`, `$1156B0`, `$11554C`; the Mixer (3)'s +$10 `$131B70`, its table `$156A3C` | `$10EA58`, `$10EB06`, `$10E9A2`, `$12A174`, `$14F142` | 16/16 (`$1156B0` 13/16: moveq/rts, then other code) |
| master input `$124228`, an audio type's LED `$116874` | `$11C842`, `$10FA3E` | 16/16 |
| the allocator's P checks `$12349A`, `$1237B6` (DSP libraries) | `$11BAB4`, `$11BDCE` | 16/16 |
| the DSPs' host ports `$15BD68` | `$154468` | 16/16 (data) |
| a slot's base `$110666`, its table of modules `$11067E` (Lucy) | `$109ACA`, `$109AE2` | 16/16 |
| the timer's tick read `$1008B8` | `$100884` | 10/16, operand the tick |
| RAM: slots `$1AB988`, DSP count `$1AB91C`, packets' mask `$160CB0`, tick `$1C57E0` | `$175F40`, `$175ED4`, `$159398`, `$17DD70` | 79, 14, 5, 6 uses agree, none against |

**Note Out, Ctrl Send and KnobCV on the Micro too** (2026-12-17, branch `micro-midi`; until then `"micro": false`).
Their polls chain on the OS main loop's first call, where the alignment was wrong (`$100E6E` -> `$100E14`, 4/16). Found
by the code around the call instead: the Micro's main loop moves the same three addresses of the MIDI parser into
a3/a5/a4, calls the parser, one more routine, then `pea (-6,fp)` / `jsr $100208` and the same event dispatch. What the
polls name, each read in both disassemblies:

| What (rack 3.03 ROM) | Micro 3.03b | Proof |
|---|---|---|
| the main loop's first call `$100E6E`, the routine it calls (the MIDI IN parser) `$1156BE` | `$100B38`, `$10EB14` | the same code after the Micro's own `movea.l #,a5` |
| the MIDI OUT's byte queue `$15E2D2` (RAM) | `$1569C0` | its writer (`$101F44`, the rack's `$103790`) the same code; `+$300-$30C` as on the rack; 4 of 4 uses |
| a parameter's value to the DSP `$10D8D8` (KnobCV) | `$106D40` | instruction for instruction, branches the same, the slots the Micro's |
| the slots' common module pointers `$1AB988 + $467A` | `$175F40 + $467A` | as SLOTS above; the knob table at `+$5C36` in both (7 uses in the Micro's OS) |

The polls are assembled twice: `*_poll.m68k` for the rack (the bytes as before) and `*_poll-micro.m68k` with
`--defsym MICRO=1`, one DSP and one slot (the scan's cursor `$FF`, not `$3FF`, so it never reads the slots the Micro
does not have); two bytes differ. Their OS addresses stay the rack's in both, and `relocate_code` moves every one the
Micro is known to have. The gate in front of the chain (once a millisecond on the tick) is on the Micro too: it read
TICK_READ at the rack's address and so had been left out there. The rack's `all+panel` is byte for byte what it was.
**Checked** in the Micro model (G1_REGPOISON=a5a5a5a5, G1_HANGCHECK=1, G1_BOOTMS=8000): the three modules' own checks
(`check_micro_modules.py`; Ctrl Send's edges now counted over 8 s, as the Micro starts the patch later: 2 in 4 s,
5 in 8 s on both, the same CC); `check_micro.py` OK with the polls' state and the gate's tick left out of "the package
unchanged", and a patch that only sends MIDI judged by its messages (the same kinds on the same channels as the
rack's); `check_unknown_type.py` (a Micro build without Ctrl Send refuses it, ours takes it). Not on a real Micro.

Not on the Micro: the rack's panel
functions (`$10219E` 0/16; the Micro has no LCD) nor the store's erases (9/16: the Micro's flash code is its own;
not needed, above). Every module fits one DSP alone (the dearest, Source, declares 353 cycles; one DSP has about 780).

**Checked** in G1-Emu's Micro model (hang-tools' bench; G1_REGPOISON=a5a5a5a5, G1_HANGCHECK=1, G1_BOOTMS=8000), one
image built once (`G1_MICRO_IMAGE`): `tests/check_micro.py`: the moved table has exactly the 53 types, 3.09, the RAM
after the boot and after every demo patch as laid out (the package byte for byte the flash's but in readx.s's cache;
$17DD76-$180000, the package's end to the table, $1E8000-$1EFEE4 untouched); every demo patch of a module on the
Micro (64) taken, no hang, and as on the rack. Four (circles, lpg, quant, snare8) differ in the 4 s measure only: a
packed OS starts later, so what runs from the OS's start (an LFO's phase, the noise) is elsewhere at the patch's
start; the check then compares 8 s, pitch per quarter second at the best shift (quant.pch: the same sequence 1.25 s
on), or for a patch driven by noise its loudness over time. Shown on quant.pch: Micro builds unpacked (the twelve
types, plain or with these hooks) play it at the rack's phase, packed at the other. `tests/check_live_add.py` and
`check_morph.py` (G1MODS_MORPH_ALL) take the Micro as a target (G1_MICRO_IMAGE): live adds of 16 modules in 3 patches
(frames among them) give the whole patch's words; morphs on 45 parameters of 10 modules as by hand. Both need a bench
whose g1patchtest turns the host trace on (G1_HPTRACE gave an empty file on hang-tools': the core keeps no trace
unless asked since upstream's 381d11a; fixed in G1-Emu branch `hptrace-on`, local). The modules' own checks on the
Micro: `tests/check_micro_modules.py` (below).

**The modules' own checks on the Micro** (`tests/check_micro_modules.py IMAGE [names]`, 2026-12-16): every module on
the Micro runs its own check in the Micro model against the one image (G1_OS; the checks take a prebuilt ROM,
`G1MODS_PREBUILT`, and `G1_BENCH_BIN` names the bench), `G1_MICRO_JOBS` at once; `G1_MICRO_RACK=<rack image>` runs
the same on the rack. What the checks did not know about the Micro, and what changed for it:
- **Out 3/4.** The Micro adds a patch's Out 3/4 into 1/2 (its own OS does: a 2Output on 3/4 plays at -54.1 dB on
  1/2), and the bench's channels 3/4 on the Micro are garbage. `tests/micro_bench.py` stands for g1patchtest on the
  Micro: a patch that uses Out 3/4 runs twice, the same modules and cables both times (a 4Output becomes a 2Output
  and one more 2Output takes its inputs 3/4; only mute and destination values differ, so the patch takes as long to
  load and nothing moves in time), once with 1/2 sounding, once with 3/4 sent to 1/2; the wav and the "output n"
  lines are put together as four channels. A first version that cut cables put counter8 96 samples off (a shorter
  patch loads sooner). A 2Output to the area (destination 2) is left as it is.
- **The note.** The Micro plays no note sent as the editor's keyboard message, so its checks run with G1_MIDINOTE;
  the bench (G1-Emu branch `hptrace-on`, local) now sends a timed note (--note-at, --note-off-at, --events) through
  MIDI as well (it went to the PC Port: lpg's, op4's, organ's percussion and slope's cases had no note), at
  velocity 127 as the PC Port's note reaches the OS (with 100 a Keyboard's Velocity was 2.1 dB under its Gate).
- **One DSP.** wave's sixteen voices: two on the Micro (eight on the rack, two a DSP). strikefold's library case
  reads one DSP's dump. reverb's Organ voices: the Micro grants 3 with the Reverb, 4 without it (the same patch,
  the Rotary to the outputs): the Reverb costs one voice on the one DSP; checked as that.
- **A start that is not the rack's.** The Micro's note comes 0.9 ms after its time (MIDI), the rack's 4.4 ms, and a
  packed OS starts later, so a check that reads one instant of a free-running thing reads another one: flipflop's
  set case (Q already set by In before the recording; the case now takes that, with In's low half longer than the
  time before its first rise); circles' level (a burst of noise strikes it: -18.7 to -27.4 dB over six strike times
  on either model, so the loudest of six); organ's click (noise too, 0.0018-0.0027 rms in 4 ms over six key times
  on either: the mean of three keys, the release's window from its first sound); reverb's Mix 0 (the second run's
  burst may start a few samples off, so on the Micro each side and its input are recorded in one run on Out 1/2).
- **reverb's "no key"**: on the Micro the PolyAreaIn gives the network something at the patch's start (with In cut
  it stays 0) and the tail ends in a level of -63 of the bench's words (-102 dB) that never goes. The rack's Reverb
  does the same after any sound (30 s after a key: -63 on every sample): the network's rounding, on both, not
  fixed here. On the Micro the case takes that level and no more.
- **strike's Strike -> Fold against StrikeFold**: on the Micro the two differ after 20 ms by up to 2 of the DSP's
  least steps (127 of the bench's words, -78 dB) for 3 of 8 strike times, never on the rack (23 times, the note
  through MIDI and the Micro shim's patch too). The three modules' code, their order in P and every X word but the
  OscA's are the same before the strike (dumps). Cause not found; the case allows 128 words on the Micro. Strike's
  own cases (sample for sample against the model within 64 words) hold there.

**Not done.**
- **Nothing here has touched a real Micro**, and nobody has one to try: an update to a Micro's flash is the rack's
  procedure, assumed to erase the same sectors 0-5 (the image ends in sector 5, as the rack's does; Clavia's own
  354,016-byte image reaches into sector 5 too, so the same sectors if they are 64 KB). The Micro's flash routines
  are not the rack's (the store's erases line up at 9/16): its flash chip and sector layout are not known. Treat it as
  emulator-only until someone with a Micro and a way back (its updater) has done it.
- **The web builder takes the Micro too** (2026-10-29): the file is the rack's ROM or the Micro's OS (Clavia's updater `.exe`,
  a zip with it, or the extracted image), `patch_rom.identify()` says which, `g1rom.set_target()` switches the target
  between builds, and the Micro's one file is the OS update (it has no ROM to give back). The result is byte for byte the
  command line's, checked in headless Chromium for both targets, one after the other in the same page.
- **NME**: a Micro that says 3.09 should get the modules offered by the same rule as a rack; not tried.

**How a real Micro updates its OS** (read in the texts of Clavia's own Micro updater, 2026-10-29; not tried on a Micro):
pull out the power cord, **hold Shift and plug it in again**: the display reads **"Ud"** (update mode, in the boot ROM,
which the updater does not carry and G1-Emu does not have). The updater then sends the OS through the PC Port MIDI; at the
end the display **flashes "St"**: one of the **program-select buttons** (right of the display) stores it, **Shift** cancels.
Then it is restarted. The rack's is Shift + Store at power-on and "Update flash? Store = yes". What is not known is whether the
Micro's stream is the rack's (`g1update.py`'s, which NME's Update Synth OS sends) or differs, and which flash sectors its
update erases: that is why a G1-Mods OS for the Micro is emulator-only, and why G1-Emu has no update mode for its Micro.

**Captured: Clavia's own Micro updater against G1-Emu's update-mode stand-in** (2026-10-29, `Nord Micro Modular OS v3.03b
Update.exe` in Wine, PC Port in and out, Safe). It sent 3,164 messages, the rack's stream exactly: greeting (`F0 33 7F 06 00 00 00 F7`),
one header `70` (flash address `$300020` too), 3,161 data blocks `71` of 112 bytes and the checksum `73`; its image is the
354,016-byte OS, starting `46 FC 27 00`. `g1update.py`'s `build()` of that image reproduces it **message for message except the last
data block's padding**, as for the rack. So the Micro's stream is the rack's (what NME's Update Synth OS sends); what is still
unknown is the Micro's own boot ROM's answers and which flash sectors it erases. The capture holds Clavia's OS: not kept in the repo.


## The Scope's value through the meters (2026-10-31, issue #1)

Measured in G1-Emu with the Scope (type 93) whose In comes from an LFO (`modules/scope/scope.pch`), reading the PC Port log:

- **The value arrives whole.** A constant 5000 in X[0] came back as 5000: the meter's two 7-bit values, low first, carry 14 bits with no loss (`bits_routine` with mask `$3FFF`).
- **About 30 values a second.** 83 messages in 3 s with the Scope alone (27.7 a second, `check_scope.py`), one entry a message: the meter list sends its entries together, but this module's is the only one. So a trace has 30 points a second: good for an LFO, a CV or an envelope, not for audio.
- **The range.** The LFO's square (0 to +64 units) gives exactly two values, 8192 (0 units, the offset) and 16383 (the top). Without the clamp, +64 wrapped to 0 (16384 masked to 14 bits), so the DSP clamps to 0..16383.
- **A pitfall, found on the way.** The first version wrapped, and a probe with the raw input showed only 0 and 8192: that was the square LFO, not the meter. Check the input's range before reading a meter's values as a fault.

Thru passes the signal (output 1 not silent). Not measured: the sine (intermediate values), negative values by a Constant (the Constant patches gave silence at DC, which the audio outputs do not show).

### "Patch corrupt" when the OS does not have the type (2026-10-31)

NME offers every G1-Mods module to a synth whose IAm says 3.09, and that mark does not say **which** modules the build has. So a patch made with a module the running OS lacks is refused on upload: the synth shows `Patch corrupt` and NME logs `upload_failed`. Seen with the Scope against an OS built before it.

Two things to know:

- **A running emulator keeps the OS it booted.** Rebuilding `Roms/rom-all.bin` does nothing until G1-Emu is restarted (`./run-g1emu.sh` rebuilds it and boots it).
- **The editor still draws a light for the missing module**, from the meter slots the layout gives it, which belong to the module after it: a sequencer's step counter came out as a clean ramp in the Scope's trace. A trace that looks like a signal is not proof the module is there; `read_lights` naming the module is.

This is the per-build type table of issue #5 in miniature: the version mark cannot say what a build holds.

### The meter read collides with the DSP (2026-10-31)

The Scope made a long-standing race visible. A meter's value routine reads the module's X word through the DSP's host port with `$10C32E` while the DSP is running, and **the read comes back 0 when the two collide**: a few times a second once the editor is talking to the synth, and in bursts while a patch is being edited. The emulator's own stream is clean (checked with `g1patchtest`: a sine, 12501, 8186, 3876, 922, 22, ... , never 0), so this is the 68k read, not the module.

Every module that lights from a meter has it; nobody noticed because one bad frame is an LED blinking once. A trace draws it as a line to the floor, once a cycle, which looked exactly like a sawtooth.

**What a module that reports a value should do: keep 0 out of its range.** The Scope holds its value to 1..16383, so 0 can only be a bad read, and NME drops those frames. `check_scope.py` checks the module never sends 0.

Worth remembering for anything else that reports a reading rather than a light (a tuner, a level): reserve a value for "no reading".

### A message of our own on the PC port (2026-10-31)

Found by reading the OS's meter sender, **`$10AF2E(slot.w, values.l, startIndex.w)`** (objdump of the ROM through `digitakt-cross`), which is all a module needs to talk to the editor:

- **`$1177A2`** returns d0 != 0 when the PC port can take a message. The meter sender spins on it; ours checks once and leaves it for the next turn.
- **`$160CCA`** is the send buffer, 256 bytes (the sender masks its index with 255), and **`$162CCA`** the word with how many of them to send. `$162CCE` is cleared with it.
- **`$109EFE(slot.w, 0.w)`** wraps what is in the buffer in the SysEx envelope (`F0 33 <cc/slot> 06 01 ...`, checksum, `F7`) and sends it.
- **The payload's first byte is the subcommand**: `$3A` is the meters, `$39` the lights. Ours is **`$3C`**.

Proved on 2026-10-31 from the Scope's poll (`modules/scope/scope_poll.s`), chained into the main loop's first call like Note Out's: `f0 33 50 06 01 3c 11 22 33 1c f7` came out of G1-Emu's PC port, 24 times in 4 s. So a module of ours can send the editor as much as 250 bytes a message, which is what the Scope's buffer needs (issue #1's second way, now that the meters have fallen short).

### Type 93: Scope, and a buffer the editor draws (2026-10-31; out of the repo 2026-11-01)

**The Scope is not in the repo any more.** It is in
`/mnt/SPEED/ARCHIVE/g1-mods-scope-cuarentena/` with a LEEME.md saying where it got to and what
is still wrong (sequencers do not advance with one in the patch). What follows is kept because
the rest of it - the message on the PC port, the two traps below - holds for any module.


The meter channel gives one 14-bit value some 30 times a second. That is enough to watch an LFO
crawl and nothing else: at 24 Hz it is less than a point a cycle, and no amount of work in the
editor brings the wave back. The module's own code runs at **24 kHz**, so the fix is to buffer
there and send the buffer, which is the second way issue #1 set out.

**What VCV's Fundamental Scope does** (`src/Scope.cpp`, read 2026-10-31), and what carries over:

- the module fills a buffer (256 points) itself and the widget only draws it: nothing is sampled
  while painting. Ours does the same, with 32 points.
- each point is a **min/max pair** over the samples it covers, so a signal faster than the buffer
  draws as a band instead of aliasing. **Not done here yet**: one sample a point. Worth doing,
  and the obvious next step.
- a **Schmitt trigger** restarts the buffer on a rising edge, so the wave stands still. Ours
  triggers on a rising edge of In through zero, and starts anyway after a quarter of a second
  with no edge so a signal that never crosses zero is still drawn.
- a **time base** sets how many samples go into a point. Ours is the Time parameter,
  `(v + 1) * 16` control samples a point: a sweep from 21 ms to 2.7 s.

**What it costs.** A module may have about **45 X words** (13 of state and 32 of buffer): 45
builds and runs, 53 is refused by the OS, and the patch's modules share the budget, so a Scope is
a big module. Three points of 7 bits would fit in one X word and would triple the buffer; not
done.

**The main loop is the tight part**, not the DSP. A poll that scanned 16 module pointers a turn
and read the whole buffer at once broke **other modules**: the FlipFlop fired between clock edges
in its own test with no Scope in the patch at all. Note Out and CCOut already poll there and the
OS does things on time in it. The poll now takes 2 pointers and 4 points a turn and sends when it
has the sweep, which is still well under a millisecond over the whole loop.

### Two traps a module with a buffer falls into (2026-10-31)

Both found making the Scope, both silent, and both break **other** modules rather than the one at
fault, so the tests missed them (every Scope test had it last in the patch).

- **r5 is not scratch.** The Scope used `lua (r3+$f),r5` for its buffer's base, and sequencers in
  the same patch stood still while four other modules' tests failed with no Scope in their patch
  at all. **r2 is the scratch register between modules**; r5 carries something across them. The
  earlier note ("r2 is a scratch register... Clavia's CtrlSeq uses it (and r5) the same way")
  reads as if both were free: they are not.
- **A lua's offset is signed and only 5 bits** in what `dspasm` emits (`lua (r3+$10),r3` encodes
  as -16), so the usual `lua (r3+$n),r3` that leaves r3 past the module's data only works up to
  15 words. A bigger module has to do it in several, as the Scope does (15 + 15 + 1 for its 31).
  Anything from 16 up quietly steps backwards and the next module runs on the wrong words.

Ruled out on the way, each by building it and running another module's test: the X word count
(31 and 45 both fine), the code length (130 words of nops fine), where the output write sits, and
the cycles in the descriptor.


## The 3.03b update as the base (2026-11-14)

**Why.** Javier's G1 with the modules started every time with "Empty patch" in every slot, Shift+Store
or not. Every rack build so far was on the **ROM's factory OS** (`g1update.py fromrom`), and that OS
never reads back the synth settings Shift+Store writes (G1-Emu/NOTES.md, "The ROM's factory OS is not
the OS a G1 runs": the 3.03b's boot calls the routine that loads them, and the factory OS has no such
call). On Clavia's 3.03b the same G1 came back with its patch (checked on Javier's G1, 2026-10-04).
This was step 1 of "Before a real G1", never done for the rack.

**The 3.03b is the factory OS moved `$20` up.** Lined up as the Micro was (24-byte runs in both once,
156,117 of them in order): every OS address the builds name is `$20` higher with the same code there
(23 of 23: the 20 of `MICRO_ADDR` and Note Out's main-loop call `$100E6E` and routine `$1156BE`); so is
the RAM: the type table `$1C3B20` (31 of 31 uses), the slots `$1AB9A8` (94 of 94), the MIDI OUT queue
`$15E2F2` (4 of 4), with the same offsets inside them (`$467A`, `$4C66` and `$6000` counted alike). The
image is 385,024 bytes and ends at `$15E000`, so the package is stored there (8,108 bytes of room;
packed, every module takes 6,454).

**How.** `G1MODS_TARGET=rack303b` (`patch_rom.py` sets it when what is brought is the 3.03b image, or
the rack's updater `.exe`): `osa()` adds `$20` to the addresses it knows and refuses others; the
type table and the package's place follow the target; `chain_call`/`redirect_call` translate the
call they take, and `relocate_code()` moves the OS addresses inside the assembled routines
(`noteout_poll.m68k`, `ctrlsend_poll.m68k`: OS_FIRST, READ_X, the queue, SLOTS + COMMON). As for the
Micro, the image goes into a ROM-shaped buffer and `g1update.from_rom` gives the OS image back.

**Checked in G1-Emu** (the battery with `G1_OS` set to the build, which every check passes on to
g1patchtest): 14 types made, 12 module checks pass as on the factory base, Note Out's MIDI is right.
Ctrl Send ("Send", 2 rising edges where 3 are wanted) and FlipFlop ("RS, Clk unplugged") fail on
timing only: on the 3.03b the test LFO is in its low half when recording starts (In at -320,337 where
the factory OS gives +427,473), so the window holds one edge less, and the FlipFlop was set before the
recording (it stays set after In's first edge, as it should). `check_mark` cannot run that way (its
"Clavia's" case gets the build too). **Shift+Store survives a restart** (Javier, in G1-Emu with
the build as `os =`: the stored preset is there after closing and opening it again), and **on Javier's real G1**
(2026-11-14: `os-303b-all.bin` through NME's Update Synth OS; "it worked perfectly").

## The panel's Edit mode: +$2C (2026-11-14, issue #6)

A type's `+$2C` points to **its parameters in the order a G1's panel walks them in Edit mode**, one
byte each, as many as `+$18` says (read in a RAM dump of all 127: OscA `00 01 .. 09`, Mixer (3)
`00 01 02`, the Phaser `00 09 03 05 07 06 0A 01 02 04 08`, an order of its own; types with no module
share `$145DB6`, `00 0A`). `control_type` copies the ClkDiv's entry (type 69), which has that shared
default, so every control type of ours showed only its parameters 0 and 10 on the panel (8Steps:
Step 1 and Reverse; TuringMachine: Prob). `Build.add_type` now puts a list `0 .. n-1` for every type
whose count it sets. Checked in G1-Emu (`g1patchtest`, `G1_PRESS=1.2,1.6,1.7,...`: Edit, Down to the
module, Right): an 8Steps alone in a patch walks all twelve and wraps. The panel shows each value as
the raw number plus one (Step 1 at 0 reads `1`, Level at 100 reads `101`): Clavia's types format
theirs; ours do not yet.


## The panel's buttons, from the OS's side (2026-11-20)

For the panel functions (ROADMAP.md). Read on the 3.03b image (disassembled whole with the
digitakt-cross image's objdump) and tried in G1-Emu; the addresses here are the factory OS's, the
3.03b's are `$20` higher.

- **The button scan** (`$1040CE`) posts each change as a 6-byte event (code, 0 pressed / 1 let go,
  0) with `$100046` into a queue of 100 at `$15DFE0`. The **main loop** takes one an iteration
  (`$1001E8`) and sends it by its class: **`$400`, the buttons, to `$10219E`** (the call at
  `$100EE0`), `$100`, `$200`, `$800` (MIDI), `$A00`-`$C00` to their own.
- **The codes as the OS numbers them** (G1_WATCH_PC on `$1021BE` in the 3.03b, with `G1_PRESS`):
  **Shift (2.7) is `$405`**, the navigator **up 1.4 `$40E`, left 1.5 `$40F`, down 1.6 `$410`, right
  1.7 `$411`**. The scan's first row is the panel's row 2, so the codes are not
  `../G1-Emu/NOTES.md`'s table (which numbers the rows as the factory test does).
- `$10219E` first keeps each held key in a byte (Shift at **`$1C39D4`**, the navigator at
  `$1C39D4`+8, +1, +9, +2), then acts on presses of `$400`-`$40D`; the navigator's presses do
  nothing there: the mode's own routine reads those bytes.
- **The mode** is **`$1C3A04`**: 0 Play (the patch, Load? and Store?), 1 Edit, 2 System; its
  routine is the pointer at `$1C3AE8`. **In Play, `$15EC9C`** says which screen: 0 the patch, 1
  Load?, 2 Store?, and 3 the patch with Shift held (the voices view).
- **The display**: `$1048CC(string, line)` writes a NUL-ended string on line 0 or 1 of the
  buffer at `$15EC4C` (16 bytes a line), which the OS sends to the LCD.
- On the patch screen Shift + a navigator key does nothing in Clavia's OS (2026-11-20, all
  four): free for the panel functions. Shift + Load?/Store? goes back to the patch screen first.

## The knobs and the master volume, as events (2026-11-21)

Read for Shift + Master (ROADMAP.md, "Panel functions"). Factory OS addresses; the 3.03b's are
`$20` higher. The main loop's dispatcher (`$100E8C` on) sends an event by its high byte: `$400` (a
button) to `$10219E` with a `jsr` at `$100EE0`, which is the panel's hook, and **`$100` (a knob or
the master volume) to `$102CC0` with a `jsr` at `$100EF4`**, the same way: the event is a word and a
long on the stack. In `$102CC0`, the event's `+1` is the ADC's index and `+3` its value (0-127):

- **Index `$12` is the master volume**: straight to `$11029E(value, 1)`, with no other test. Shift
  held or not, the knob sets the volume.
- **Any other knob is dropped while Shift is held** (`$1C39D4`), or with `$1C39D7` set or in mode
  3: Shift + a knob does nothing in Clavia's OS.

So a hook on the `jsr` at `$100EF4` can take Shift + Master (and Shift + any knob) without
touching anything else. The volume is not analog: the OS sets the gain in the last DSP
(G1-Emu's NOTES.md, "Master volume"), and the editor never hears of the knob.

## Parameters, from the panel (2026-11-20)

For the variations (ROADMAP.md, "Panel functions", phase 2). Factory OS addresses; the 3.03b's
are `$20` higher. Found by watching the editor's traffic while the dial changes a parameter in
Edit mode, and reading the routines around the message that comes out.

- **A parameter's record** (8 bytes from a module's `+$24`): **`+5` the value in use, `+4` the last
  value the editor was told**. A module's **`+$12`** says one of them differs.
- **`$1107E8(fromEditor, slot, section, module, param, value)`** keeps a value: into `+5`, and
  either into `+4` too (when the editor sent it, so nothing goes back) or marks `+$12`. Section 2
  is the morph: its four values are at the slot's **`+$5D64`** (the last told at `+$5D68`).
- **`$10D8D8(slot, section, module, param, value)`** sends it to the DSP, morph included (a
  morphed parameter goes its own way, `$1144C4`).
- The main loop's parameter event calls the first, then the second; so does a change from the
  panel. **The editor hears of it by itself**: a poll (`$1129CA`, from the main loop) walks every
  module of the slot, 0-126 of each section, and for each marked one sends the first parameter
  that differs with **`$10AFCE(slot, section, module, param, value)`**, the `$40` message
  (`F0 33 <slot> 06 01 40 <section> <module> <param> <value>`); the morph's are checked by
  `$112AFA`. So setting `+5` through `$1107E8` with fromEditor 0 is all NME needs.
- **Every module index points somewhere**: an empty one at a zeroed record (type 0, no
  parameters; `$19C1CA`), which is why the OS's poll can walk them all and so can ours. A type's
  parameter count is its table entry's `+$18` (`$1C3B00 + type × $30`).
- **The active slot** is `$1C3ABE`.
- `system/panel` keeps four variations a slot at **`$1D4000`-`$1E8000`** (4 KB each, room for a
  fifth, the undo): the RAM the OS never touches, after the package (its build checks the package
  ends before). Lost at power-off. A variation carries the patch's shape (section, index, type and
  count of every module) and a recall checks it first, so one stored on another patch is refused.
- **A parameter's maximum** is in the type's parameter table (the entry's `+$1C`: 12 bytes a
  parameter, 11 of name and the maximum last), which the random reads, so its rules need only a
  curve a parameter (`system/panel/curves.bin`).

## Room in the update: packing and registering (2026-11-20)

The random (`system/panel`, phase 3) took `all+panel` 438 bytes past the update's room, packed.
What brought it back, 288 bytes under:

- **The cheapest parse in `tools/lz.py`** (a literal 9 bits, a match 17, worked back from the
  end) packs the package some 3 % smaller than the greedy one, for the same `unlz.s`.
- **The types are registered from a table** (`g1rom.register_routine`): the type, its donor, and
  each field as offset (word) and value (long), read by one 72-byte routine. As code it was 26
  bytes a type and 10 a field, with addresses that pack badly: the package went from 19,406 to
  18,634 bytes.
- In the panel itself: the curves as a 16-byte bitmap of the types and their entries (not 128
  offsets), the trailing fixed parameters left out, its texts NUL-ended and padded when shown.
  Moving the panel elsewhere in the package only packed worse.

## A patch that hangs the real G1 in slot C (2026-12-04, open)

Javier's "Midi Seq" (bank 1, 101) hung his rack G1 (the modded OS, 3.09) when loaded into slot C:
NME got 5 of its 13 sections back and the synth stopped answering. It has **two Note Outs**, both
in the poly section, two Randoms (type 6) and a Scale Quantizer, with Clavia's modules. A copy, read
with NME's Save Bank (no slot touched), is kept outside the repo, as patches are.

**G1-Emu does not hang with it** (the `all` build, `run-g1emu.sh`): g1patchtest plays it in slot A,
and through NME it uploads to slot C, comes back whole, and comes back again half a minute later.
The same as Note Out's first hang (2026-10-26): the emulator starts with its RAM at zero and the
real G1 does not, so the hardware is where it shows. Never tried before: two Note Outs in one
patch, or a Note Out in slot C (its scan covers the four slots). Next, on the real G1: the same
patch without the Note Outs in slot C; if that loads, Note Out is the cause. That patch is made: the two Note Outs deleted in G1-Emu through NME
(with their cables), saved in Javier's NME library as "Midi Seq sin Note Out.pch".

**Tried on the real G1 (Javier, 2026-12-04):** without the Note Outs it loads into slot C and
plays; with **one** Note Out added back it still works. So it is the **two Note Outs together**
that hang it (or, unproven, two in the same section). Open: why two and not one (the poll keeps
up to 16; two in the same voice record, the same X words?). Until then, one Note Out a patch.

## More than 128 types: escape frames (2026-12-07, zombieFredrik)

"Only 128 types" stands for what a patch can carry: 7 bits. Inside the OS a module's type is a whole
byte, and a module has a byte of its own that the OS stores and never reads. Together they make a
frame: **one type number in the patch, any of many modules in the OS.** Tried in G1-Emu only
(`modules/frame8/check_frame8.py`); not on a real G1.

**The two facts** (addresses in the rack ROM's coordinates, as everywhere here; the 3.03b has them `$20`
up: the ones the code names were checked byte for byte in both, the others were read in the 3.03b
and are given here `$20` lower).

- *Custom values.* A patch's section 91 gives each instance up to 255 bytes of 8 bits (the count is the
  low word of the descriptor's `+$08` long, where the high word is the outputs). The OS keeps them after
  the parameter records (`+$24 + 8 * parameters` of the instance), dumps them back, and nothing else
  reads them: the reader `$11D86A`, the writer `$11FA94`, the editor's sub-command `$42` (`$11AFA2`,
  raw bytes, live). Clavia's use is the editor's own ("freq display units").
- *The type is a byte inside.* An instance keeps its type at `+14` and the OS indexes the type table with
  it unsigned (the uploader `$122F72`: `moveq #0,d3` / `move.b d2,d3`, times 48). A type above 127 only
  needs an entry. Right after the table (`$1C5300`) the OS keeps variables (`$1C5300`, `$1C5344`..
  `$1C538A`, `$1C578C`), so the table cannot grow where it is: it is **moved**. Every reference to it is
  a `movea.l #imm,An` with the immediate inside the table: 183 of them (74 on entry 0's fields, 109
  constructors). `Build._frames` rewrites them to `TABLE_MOVED` (256 entries at `$1D1000`, right
  below the panel functions' variations; "Frames and the panel functions in one build"). A build without a frame leaves the table and the OS as they were.

**A frame** is a type number from the registry (`frames`: 109 is `frame8`) with a parameter count. An
instance's custom value 0 is its **subtype**: 1..n are the frame's variants (`variants` in the registry,
each for ever), 0 and anything this build does not have is the frame itself, a stub (one X word, its
outputs written with zero). A variant is a type of its own inside, `128 + 32 * (the frame's index) +
subtype - 1`: its own code, its own routines, so **an instance loads only its own variant's code**, not
every mode's as a module with a Mode selector does. `module.json` of a variant says `"frame"` and
`"sub"` instead of `"type"`; `audio_type` does the rest.

**What a frame fixes for all its variants**, because the instance is made as the frame, before its
subtype is known: the parameter count (a variant's own come first, the rest are unused and answer as
any parameter without a routine), one custom value, and 7 bits a parameter (a parameter dump has no
count and no widths: its fields follow the type in the stream, the frame). So a frame's parameter
count is for ever, and every variant pays for it: `$24 + 8 * parameters + 1` bytes an instance and 7
bits a parameter in every patch. Frames should come in two or three sizes, each a type number.

**When the OS links a slot.** It does not wait for the whole patch. Every packet goes through the
sub-command dispatcher `$11AAA4`, whose handlers OR bits into a change mask (the long at `$160CB0`,
in `a4`), and `$11A8DC(slot, mask)` acts on it: bit 6/7 a module dump, poly/common (7 compiles the slot:
`$10B9B6`, down to the uploader), 4/5 the cables, 8/9 the parameters, 10 the morphs, 11 and 1 the knobs.
Section 91 sets none. So a patch of one packet has its custom values before the compile, a longer one
is compiled at the end of its first packet and gets parameters and custom values after. A live message
and a patch loaded from a bank go another way (`$11A9DC`): the same dispatcher, a mask of its own, and
only bits 0 (compile: `$10B6AE`) and 1 count; a bank load dispatches the whole patch at once.

**The five places** (`escape_code`, 300 bytes; each takes the place of one call or one function's end):

| where | what the OS has | ours |
| --- | --- | --- |
| section 91's handler `$11B00E` | `jsr $11D86A` | the reader, then `scan` |
| the end of sub-command `$42`, `$11B000` | three instructions | they, then `scan` (the mask and the slot from the dispatcher's arguments: the handler took `a4`) |
| the end of the instance initialiser, `$103E78` (`$103E0C`, called by `$1106E0` for every module made) | `movem` / `rts` | a new frame instance gets its custom value 0 cleared: **the OS clears the name and the parameter records, not the custom values**, so the RAM's leftovers would choose the variant. On a real G1 that is power-on garbage, as Note Out's pointers were |
| the module dump writer `$11DD08` | `move.b (14,a4),d4` | a variant goes out as its frame's type |
| the parameter dump writer `$11F23E` | `jsr $112B6E` (the type) | the same |

`scan(slot, mask)` walks the slot's two tables of instance pointers (127 each, as the OS's own loop at
`$122EE4`) and gives every frame or variant instance the type its custom value 0 asks for. If one
changed it sets `$03F1` in the mask: bits 4-7 for a patch in packets (bit 7 alone compiles and leaves
silence: the cables must be linked again), bits 8-9 so the parameters are written again after that compile
(without them a patch whose parameter dump came in an earlier packet than its custom values played with
every module's parameters at their initial values: found with Mux8-1 as a variant, below; it was `$00F1`
until then), bit 0 for the live road. The OS then links the slot again with its own code.

**A slot that is compiled already is linked again as a live change is** (2026-12-09). Setting bits 4-7
runs the packet road's compile (`$10B9B6`) a second time; that compile is for a slot that is not playing,
and in a patch of two packets with a common area and the subtypes in the second packet it stopped in the
middle of its uploads to the DSPs and never came back (NME: "Upload timeout at packet 1", and the synth
answers nothing after). Whether a patch did it depended on where its second packet began: the same file
played under a name of twelve letters and hung under one of fourteen. A patch of Clavia's modules alone,
the same shape and size, plays on both ROMs. So on that road, when `scan` changes a type and the packet has
no module dump of its own (bits 6 and 7 of the mask are clear: the slot was compiled by an earlier packet),
it calls the OS's compile for a live change itself (`$10B6AE`: it prepares all four slots, compiles and
links cables and parameters again) and leaves the mask alone. With a module dump in the same packet the
packet's own compile comes after and nothing is needed. Why the packet road's compile stops was not found
(a guess: the DSP runs the first compile's code while it is overwritten). Traced with `G1_WATCH_PC` on
`$11A8DC`, `$10B9B6`, `$11B00E` and the uploader `$122F72`. Not on the Micro, whose addresses for the two
are not looked up: there the mask is set as before.

**Checked** (the factory OS; `both.pch` plays the same on the 3.03b build): the frame twice in one patch
of two packets, as Fold and as TZFM, each with the peak it has alone; subtype 0 and an unknown subtype
silent; the patch fetched back carries the frame's type; a module loaded as the frame and given its
subtype live plays; stored in a bank from the panel and loaded from it, both play. Every other module's
check passes on a build with the table moved. In the first build this was tried in (NM 3.03 Dirty) also:
the DSPs' program memory word for word against the same modules as plain types, four voices, a
parameter changed live.

**NME** (a branch of Animatek-NME, not merged): each variant is a module of its own there, under an index
no patch carries (frame * 1000 + subtype), and goes to the synth and into a `.pch` as the frame's type with
the subtype in its custom value 0; reading, NME parses once to learn the subtypes and once more with the
variants in place. Adding one live needs no `$42`: NME's NewModule packet carries the module's custom
values, and its section 91 goes through the same hook. `make_nme_data.py` writes the variants' entries.

**An editor has to ask for the custom values.** The 13 sections an editor requests of a patch (Clavia's, and
NME's) do not include them: they were the editor's own affair. The OS does send them when asked: sub-command
`$4F` with the area byte, as the names' `$4E` has (`$11B018` in the dispatcher's table, which calls the writer
`$11F9D0`), answered with a CustomDump, byte for byte what was sent. Without it a patch read back from the
synth has its frames and not their subtypes. NME's branch asks a synth that says 3.09 for both areas after
the 13.

**Not done**: NME's window itself has not been looked at (its model has, through its MCP bridge, against
G1-Emu: a patch built there with both variants comes back from the synth as both); frames for control-rate
modules (`control_type` is untouched: only `audio_type` knows frames, and Fold and TZFM are both audio);
morphs on a variant (done 2026-12-15: "Morphs on our types"); the panel's Edit mode; the
Micro (none of these addresses are looked up in its OS); a real G1. And the room: with the frame and
two variants the package is 7,990 bytes packed, 118 short of the update's 8,108.

## Room: the flash's sector 6 (2026-12-07, zombieFredrik)

"The first real G1" found the wall: an update erases sectors 0-5 only, so an image ends before
`$360000` and the package has 8,108 bytes. The 64 KB after that, sector 6, lie before the patch storage
(`$370000`) and nothing uses them; an image may run on into them, but only onto a blank sector.
**Two bytes sent before the image make the update erase sector 6 too.** Tried in G1-Emu only, with the
boot ROM's own utility doing the update; not on a real G1.

- **The update utility takes a destination in RAM.** Its header handler (ROM `$41FE`.., RAM `$1039FE`)
  takes an address in `$300000`-`$400000` (the flash: buffered at `$17F000`, written after "Update
  flash?") or in `$100000`-`$200000`: then the data go **straight to that address as they arrive**,
  unscrambled, no question asked. The utility itself runs from RAM (the ROM's `$0800` copied to
  `$100000`).
- **How many sectors it erases is one instruction in that RAM copy**: `moveq #6,d3` at `$10509A` in
  the rack's 3.03 ROM (ROM `$589A`), `$104EA4` in the keyboard's 1.10 ROM (ROM `$56A4`). A header with
  that address and a length of 2, and one data message with `76 07`, and the utility erases sectors
  0-6. The greeting's answer tells the ROMs apart: `... 01 08 01 F7` the rack's, `... 01 02 00 F7`
  the keyboard's (the last byte is the model).
- `tools/g1update.py build` adds those messages when the image is longer than `$5FFE0` (`--rom rack` or
  `key`), and takes an image up to `$6FFE0`: 458,720 bytes, 73,696 after Clavia's 3.03b where there
  were 8,108.
- `g1rom.py`: a package too big for the room even packed goes to `SECTOR6` (`$15FFE0` in the image,
  `$360000` in the flash), the bootstrap staying in the room, where it is known to be left alone; it
  unpacks from the flash's copy as before. `G1MODS_SECTOR6=1` puts the package there whatever its size.

Checked in G1-Emu's `g1patchtest`, which got an update mode for it (`G1_UPDATE_SYX`, `G1_FLASH_IN`,
`G1_FLASH_OUT`: the OS length blanked, the messages fed one by one, Store pressed at "Update flash?";
not in G1-Emu yet), with the rack's ROM and with the keyboard's:

| the G1 | the update | what happens |
| --- | --- | --- |
| new, blank | Clavia's 3.03b | "Update completed", 6 sectors erased; first boot "INIT FLASH", then it plays |
| with 3.03b | a first long image (447,508 bytes) | completed: sector 6 was blank |
| with that long image | a second long image, as it is | stops after 393,193 bytes, at the first byte of sector 6 that will not take its value; no OS length written: the G1 is left in update mode (as on the real G1 in "The first real G1") |
| with that long image | the same, with the two bytes | completed, **7 sectors erased**, the image whole in the flash, the patch storage untouched |
| either of the last two | Clavia's 3.03b | completed, and it plays: the way back holds |
| with a long image in sector 6 | this repo's build with `G1MODS_SECTOR6=1` (401,176 bytes), `g1update.py build` | completed, 7 sectors; it boots, says 3.09, and `frame8/both.pch` and `osc-string/string.pch` play |

Not known: whether a real G1's utility is that RAM copy byte for byte in every unit (other boot ROM
versions would have the instruction elsewhere: an editor should send the two bytes only to a ROM it
knows by its greeting, and refuse a long image otherwise); how long a real flash takes to erase a
seventh sector. A wrong address would write two bytes somewhere in the utility's RAM: the update could
fail, the boot ROM itself cannot be harmed, and Shift + Store brings the utility back.

## Shared code: DSP libraries (2026-12-07, zombieFredrik)

A module's code is copied into the chain once per instance and per voice, so what two modules have in
common is paid for every time. A **library** is code they call instead. Tried in G1-Emu only.

- **Where.** The top of each DSP's program memory (`P:$1000 - size`; above the chain everything is `rts`).
  The OS does not write there again when it compiles a patch (a dump after loading has the words still).
- **When.** The DSPs are booted before the modules are registered (traced: the boot table writer `$10BC62`
  at 97 ms, its four DSPs by 102 ms; the registration list `$10DC90` at 246 ms, and our package is only in
  RAM from its last call on). So the registration routine sends the library itself, to every DSP's host
  port (the pointers at `$15BD68`, the count at `$1AB91C`), as the OS's uploader sends code: the address
  with host command `$BF`, each word with `$B4`, waiting for TXDE before a word and for the command to be
  taken before the next (`library_upload`).
- **The OS's accounting.** The allocator checks a DSP's program words against 3668 in two places
  (`$12349A`, `$1237B6`: `cmpi.l #3668,d0`); the build takes the libraries' size off both, so a chain can
  never grow into them.
- **A call** is the one-word `jsr` (12 bits of address: `$0D0000 + address`); in a module's source it is
  `jsr name`, a name that is no label of the file, and `dspasm.py` leaves the address for the build
  (`audio_type(..., library=file)`). An entry of a library is a mark on its first word (`; @fold_core`).
- **What a routine may use**: registers, and an instance's own words through a pointer it is handed
  (`r2`, set with `lua (r3+n),r2` before the call: the `jsr` between that and the routine's first use of
  `r2` is the instruction the DSP needs in between). Never anything at a fixed address of an instance.
  Since 2026-12-15 the folders' library takes its words from the caller's r3 and r4 as they come, which is
  cheaper than a pointer of its own ("Fold and StrikeFold at half their cycles").
- One file, one library: `Build.library` knows it by its real path, however a module spells its way
  there (two spellings made two copies, 60 words, until a check counted what was up there).

`lib/foldcore.asm`, `fold_core` (30 words): the fold, the rounded tips and the DC blocker. **Fold** calls it
and is 35 words where it was 61; **StrikeFold** (frame8's variant 3: a VCA below the folds, a saturating
top, a Strike input, after the DPO's Fold) calls it and is 79. In a DSP once: 30 words, whatever the
number of instances and voices. (2026-12-15: the library 28 words, Fold 24, StrikeFold 46.)

Checked: `check_fold.py` as before the move (the same peaks and harmonics); `check_strikefold.py` (silent
at Fold 0; half and full level, unfolded, at 19 and 38; three times the zero crossings at 100; 0.39 of the
wave at its peak at 127 against 0.06 at 100; a strike from silence to full level, 0.104 after 0.6 s and
0.032 after 1 s at Decay 96; Decay 70 gone in 0.2 s, Decay 115 still full after 1 s; the library's 30
words at `P:$FE2` on all four DSPs, nothing else up there, and the call `$0D0FE2` in the chain);
`check_frame8.py`, `check_tzfm.py`, `check_osc_string.py`, `check_flipflop.py` pass on the build.

Not done: the allocator refusing a patch at the lowered budget (the constants are changed; no patch that
large was tried); a library kept out of the DSPs when no module of the build names it is how it is, but
one a patch does not use still takes its words from every DSP; the Micro. **And the room**: with the
library and StrikeFold the package is 8,511 bytes packed, past the update's 8,108, so this build goes to
the flash's sector 6 by itself and needs the update that erases it ("Room: the flash's sector 6"), which
no real G1 has seen and NME's own Update Synth OS does not send.

## Every module as a variant: aliases, and a second frame (2026-12-07, zombieFredrik)

The frames were made with audio-rate modules of ours. Whether a control-rate module, LEDs, parameters
narrower than 7 bits, nine outputs or eleven inputs survive being a variant was open. So the build can make
a module with a type of its own a frame's variant **as well** (`modules/registry.json`, `aliases`;
`Build.alias`): the variant's table entry is the real type's, copied at boot, with what a frame asks of a
variant: the frame's number of parameters (the real ones first, their names and maximums kept), one custom
value and the record's size with them, and, for a type that has the OS's own `+$04` (a donor's), one that
answers as for no routine for the parameters past its own. Nothing of the module is built twice: twelve
aliases and the second frame are 3,270 bytes of the package, 1,095 packed.

`tests/check_aliases.py` then runs each module's **own test, unchanged**, with every patch rewritten on its
way into g1patchtest: the module in it as the frame's type, the frame's number of parameters, the subtype in
its custom value 0. All twelve pass:

| Module | As | What it adds to what was known |
|---|---|---|
| FlipFlop, Level, Envelope, ScaleQuantizer, Random | 109 / 5, 13, 14, 8, 11 | control rate; an LED; parameters of 1, 2, 4 bits (in a patch they are 7 bits wide, as the frame's; the maximum still holds the value); a parameter changed live |
| Mix1-1A | 109 / 6 | a type built on a donor's routines (`mixer3_variant`) |
| TuringMachine, Bits, 8Counter | 109 / 7, 12, 9 | nine outputs, eleven inputs, rows of LEDs (the frame's stub has two outputs and no input: no limit comes from it) |
| Mux8-1 | 109 / 10 | nine cables into one module: a patch in two packets, **which found the parameter bits missing in the mask** (above) |
| Osc String | 109 / 15 | an audio-rate module of this repository |
| StepSeq5 | 116 / 1 | twelve parameters: a **second frame**, `frame16` (type 116, sixteen parameters). Two frames in one build, each with its own variants |

Not aliased: Note Out and CtrlSend. Their own 68k code asks an instance for its type number, so as a variant
they would need that test to know the internal type too (a line each, not written).

What this is not: a proposal to move these modules. Their numbers are given for ever and patches have them.
It shows that a variant can be any module this builder makes, so a **new** module needs no number of its
own: 109 and 116 hold up to 32 variants each (the internal types 128-255 are four frames of 32).

**Taken out on 2026-12-10** ("A frame two blocks wide", below): the twelve aliases were 2,356 bytes of a
package that had 296 left, and eleven of frame8's 32 subtypes. `Build.alias` and `tests/check_aliases.py`
are still there for the next question of this kind; `registry.json`'s `aliases` is empty and their subtypes
are `retired`.

## The package's packing, again (2026-12-07, zombieFredrik)

With two frames, four variants of ours, a library and twelve aliases on top of the fourteen modules the
package was 27,384 bytes, 10,311 packed: past the update's room (8,046 packed on the 3.03b), so in sector 6.
Where the bytes were, by what leaving each part out saved: the modules' DSP code, X data, descriptors and
tables 4,382; the registration code 1,592; the parameter routines 889; Note Out's and CtrlSend's own 68k
532; the aliases 242. The same bytes through zlib were 8,000: **the packer was the first thing to change,
not the modules.** A DSP library is no answer here: it saves a DSP's program words, and in the package only
what two modules have in common (Fold and StrikeFold: 30 words, 120 bytes).

- **`tools/lz.py`, a second format** (`tools/unlz.s`, 74 bytes where it was 66). The first one's matches
  were 3-18 bytes from at most 4,096 back, two bytes each, found greedily; the package is 25 KB of modules
  that are alike and further apart than that. Now: control bits among the bytes (a control byte taken where
  its first bit is needed), a literal `0` + byte, a match `1` + G(high) + low byte + G(length - 1) with
  G an interleaved Elias gamma code, so a two-byte match 256 back is 11 bits and the whole package is in
  reach; and the parse is the cheapest for those costs, worked back from the end. A package is packed once
  (kept in `out/` by its hash; 2 s). `unlz.m68k` is `unlz.s` through GNU as (`m68k-elf-as -mcpu=cpu32`
  from Homebrew's `m68k-elf-binutils`, the assembler `m68kasm.sh` runs in Docker: it gives the committed
  bytes of the first `unlz.s`, of `noteout_poll.s` and of `ctrlsend_poll.s` too).
- **The registration as a table**: this stack had one of its own for a few hours (a record a type, with a
  word saying which of the entry's twelve longs are its own). `main` got `register_routine` the same day
  (fa1d4a8), so ours is gone and the stack uses main's. What the frames ask of it: an internal type is not
  marked registered (the OS's table of registered types has 128 bytes), two instructions that are there in
  a build with frames only, so a build without them has main's bytes; and what else runs at boot (the
  libraries' upload) is code called after it (`Build.boot`).

On the 3.03b, where the packed package has 8,046 bytes before sector 6 (8,054 with main's `unlz.s`):

| | bytes | main's packing | this one |
|---|---|---|---|
| main's `all` (the fourteen modules) | 16,758 | 6,158 | 5,226 |
| main's `all+panel` | 18,850 | 7,981 | 6,841 |
| here: the fourteen, the panel and frame8, no variant | 19,544 | | 7,212 |
| and LPG | 21,376 | | 7,843 |
| or Fold and StrikeFold (and the library) | 22,042 | | 7,869 |
| `all+panel`: both frames, the four variants | 25,678 | | 8,906, sector 6 |
| `all`: the same without the panel | 23,578 | | **7,282, fits** |
| `all` with the twelve aliases | 25,934 | | **7,737, fits** |

(main's two with this packing: main's package through this `lz.py`.) With the panel functions in, the room is
the limit again: main's own `all+panel` is 65 bytes from it, and with this packing there is room for the
frames and one or two of our modules, not for all four. 68k code packs worst of all that is in the package:
the panel's 2,092 bytes cost 1,620 packed.

Checked: `tests/run_all.py` (26 tests, the twelve aliases with them; the Micro's skipped). With the RAM
full of noise before the boot, as a real G1's is (`G1_RAMNOISE`; these runs were on the stack before it moved
onto fa1d4a8, with an option of that name of our own in the bench, made before we saw G1-Emu's): Clavia's OS
and the build boot and play at four seeds; our frames and library alone give the same samples' levels and
pitches at every seed (`both.pch`). The tables the frames' `scan` walks are the OS's own: with noise in
RAM every one of their 127 pointers is in RAM and even, the unused ones at one record whose type the OS
has set to 0, so `scan` reads no pointer the OS's own loop does not.
Left, measured on `all+panel` (8,906 packed, 860 past the room): the per-parameter 68k routines are 5,042
bytes of the package and 894 of it packed, the upper bound of what a table for them gives; the
registration table with a mask and with words for the addresses inside the package, 195. Both together
would bring `all+panel` to the edge of the room, not clear of it.

## A type's seven routines, and r0 (2026-12-07, zombieFredrik; from NM 3.03 Dirty)

Read in the OS and checked by writing types whose every routine is ours (seventeen of them in NM 3.03
Dirty). Addresses are the factory OS's, as everywhere here.

**The entry's routines.** Besides what this file has (`+$18` the counts, `+$1C` the parameter table, `+$24`
the block, `+$28` the descriptor, `+$2C` the Edit mode's order), an entry has seven routine pointers. Roles
from the Clip's (`$135A94`...) and the OscSineBank's (its constructor at `$12C8E6`):

| At | Arguments (stack) | What it does |
|---|---|---|
| `+$00` | (record, value.w) | a parameter's value to the 24-bit word the DSP gets, in `d0`. The record's byte 4 is the parameter. The OscSineBank's coarse and fine call `$1108A6` / `$10DB1A` with the instance for the ratio as 8.16: **a knob's law lives here**, on the 68k, and the DSP code only multiplies |
| `+$04` | (record, out) | fills a write request through `$10C4B0` (an X word), `$10C5DC` (a Y word) or `$10C546` (a P word) at the type's offset + the parameter, and answers the routine that sends it, `$10C248`: the address with host command `$BF`, the word with `$B5`. Run for every parameter when a patch is linked and at each change |
| `+$08` | (record, value) | "this parameter changed, so work that one out again" (coarse and fine); 0: nothing |
| `+$0C` | (flag.w, cable, dsp) | the connection routine: the cable's byte 5 is the connector (`$FF`: an output) and gives the code word to patch; inputs through `$124202`, master inputs through `$124228` (with a default), outputs through `$1243DA`; all end in `$12458C` |
| `+$10` | (place, range.w, base.w, state) | a parameter's morph law: answers the routine that gives the value at a morph's position (`$1153E0` through +$00's words, `$115602` plain values up to a maximum); `$1156B0` gives 0. Ours: "Morphs on our types" |
| `+$14` | (record, out) | the parameter paired with this one on the panel (coarse and fine); 0: none |
| `+$20` | (index.b, value.w, instance) | the value as the display shows it: `$118372` plain, `$118508` semitones... |

**r0 is the DSP kernel's.** The kernel's host commands are two interrupts: `$BF` sets **r0** from the word
sent, `$B5` writes the next word to `X:(r0)`. Nothing saves r0, because Clavia's modules never touch it. A
module that uses r0 as a pointer works until the 68k writes a parameter while that module runs: the write
that interrupts it between the two steps lands wherever the module left r0. We saw it as "turning a knob on
one module changes another" and as a MasterOsc's pitch change (74 writes, a glide) silencing an oscillator
elsewhere; a trace of the host ports showed every write correctly addressed, and the DSP's memory changed
somewhere else. With r0 untouched the same pitch change moves exactly the master's two words. So: **never
r0 in a module** (r3 and r4 are the chain's X and Y pointers, r6 the kernel's save pointer; which of the
others are free depends on the rate, below).

**Control-rate code may name only r2-r5 of the address registers (2026-12-14).** Control-rate types run at
the main level, under the sample interrupt, and Clavia's sample-interrupt handler saves x, y, a, b and r2-r5
on its r6 stack and nothing else. Its audio-rate code changes r1 in about half of all samples, so a value a
control-rate module keeps in r1 (or r0, r6, r7, any n or m) across two instructions is lost whenever a sample
interrupt falls between them. Lucy did it (`move x1,r1` / `bra r1`), and on the Key a DSP died for good
whenever the control chain ran across the next interrupt (Speak with eight Lucy, nine Lucy with a Speak,
lucy-talks); the emulator never showed it, as its JIT never parts two neighbouring instructions. Audio-rate
code runs inside the interrupt and may use r1, as Clavia's does (16 of our audio types do). The builder
refuses control-rate code that names r0, r1, r6, r7 or an n or m register (`control_type` in
`tools/g1rom.py`). CHANGELOG 2026-12-14 has the measurements.

## Frames and the panel functions in one build (2026-12-07, zombieFredrik)

`main` got the panel functions (`system/panel`) while this stack was on 3b302d8. Put on top of them, three
things of the frames were wrong with the panel in the same build, none of them in a build with one of the
two alone:

- **The moved type table was in the variations' RAM.** It sat at `$1E5000`-`$1E8000`, "the top of the
  package's room"; the variations are 20 blocks of 4,096 bytes from `$1D4000`, to `$1E8000`. Slot D's
  third variation, its fourth and its base were the table: storing one would have written over the entries
  of the types 0-255. The table is at `$1D1000` now, ending where the variations start
  (`system/panel/build.py` checks it), and the package of a build with frames has `$1C6000`-`$1D1000`,
  45 KB (the largest so far is 28).
- **The panel read the OS's own table**, by two addresses in its code (a type's parameter count at +`$18`,
  its parameters' names and maximums at +`$1C`). With frames that table is the copy nothing registers
  into: the panel did not see a new type's entry, and a variant's type, 128 or more, was read past the
  table's end. `relocate_code` points those two (`TABLE_CODE_CONSTANTS`) into the moved table in a build with
  frames.
- **The random walks a bit a type in `curves.bin`, 128 bits.** For an internal type it read on into the
  entries. `rand1` leaves a type of 128 or more alone (`panel.s`, two instructions, 8 bytes; `panel.m68k`
  again through `tools/m68kasm.sh`, and Homebrew's `m68k-elf-as` gives the same bytes; before the change
  both gave main's `panel.m68k`). So a variant is stored and recalled with a variation, and no random
  moves it: curves for the variants are not there (a second bitmap, for the internal types, would do). (Since 2026-12-17 the
  random moves them: "The random and the frames' variants" below.)

## A control-rate module as a frame's variant (2026-12-09, zombieFredrik)

`audio_type` knew frames from the start; `control_type` did not, and the aliases only showed that
a control-rate type *runs* as a variant (the real type's entry copied at boot with four things
changed). `control_type` now does those four itself when the type it is given is an internal one
(128 and up): the parameter count at `+$18` and the parameter table are the frame's (its own
parameters first, then `-` up to the frame's number), the descriptor says one custom value
(`+$0A`), and the record's size (`+$24`) has the frame's parameters and that value in it. The
routines need nothing: `param_routines` answers `$10C49C` for a parameter it has no routine for,
which is what the padding parameters are.

The frame's own type is an audio one (the Mixer (3)'s descriptor with nothing in it) and stays
so: an instance is made as the frame and becomes the variant when its custom value arrives, and
from then on the OS reads the variant's entry, whose descriptor is ClkDiv's control part. LEDs
work as they do for a type of its own (`bits=`: the ChipArp's four).

A build without such a variant is the same bytes as before (`all` at 035b65e, compared). frame8
is full (32 subtypes with the eleven aliases), so the first one, ChipArp, is frame16's variant 3:
its seven parameters ride in a record of sixteen.

## A third frame, forty parameters, and work spread over ticks (2026-12-09, zombieFredrik)

**frame40 (type 119).** The Divider has 36 parameters (two rows of sixteen buttons and four knobs),
more than frame16 holds, and a button has to be a parameter of its own for the editor. A third
frame takes them: `modules/frame40`, the frame16's stub with forty parameters, on 119, the last
type number that was free; as a frame it is room for 32 modules where a module of its own would
have been one. Nothing in the builder asked for more than the registry's line (`frames`):
`variant_type` gives its variants the internal types 192 to 223, the moved type table has room for
four frames, and a record of forty parameters (`$24 + 8 * 40 + 2` bytes) is laid out as any. A
patch's parameter dump for one is 40 fields of 7 bits. Like 109 and 116 the number is a placeholder
on the lab branch: which sizes and which numbers is to be settled before a patch exists.

**A clock's edge over four ticks.** In one tick the Divider's edge was about 590 cycles (sixteen
counters, two masks of sixteen buttons, two reductions of the turn modulo the span, the logic, Val's
sixteen bits turned round), and a control-rate type is charged its dearest tick. Here the edge's own
tick counts and the next three do lane A, lane B and the logic with Val, which also puts the four
outputs out together; a word says which is next (`PH`). The dearest tick is 263 cycles. The price is
that the gates rise three ticks (1/8000 s) after the clock, and that they need a rule of their own
for when they fall: they are out from the last tick's work until the clock is low (`WIN`), so a
clock pulse shorter than the three ticks still gives one tick of gate.

**Short branches.** `dspasm` has only the one-word branches, which reach 255 words, and the
Divider is 533: its blocks are laid out so that each branch is near (the edge's tick first, the
logic's last and falling into the outputs), and the two that are not go by a `bra` at the end of
the block between (`hop1`, `hop2`), four cycles each.

**A button as its bit.** Each button's parameter is written to its own X word as `v << k` (the
68k: `lsl.l #k,d0`, or by a register past 8), so a lane's mask is the sum of sixteen words read
through a pointer in the adds' parallel moves, a cycle each. X words past 63 cannot be reached
from r3 by a one-word displacement, so the counters and the buttons are walked with r2 from a
`lua`, and r3 goes past the 77 words in two.

## An audio type's Y words (2026-12-09, zombieFredrik)

Until now `audio_type` gave a type X words only. `y_init` and `y_words` give it Y memory, as `x_init`
and `x_words` give it X: the descriptor's `+$12` is the count and the second pointer of `+$24` the Y
data (it was the X data's place, with a count of 0). Nothing else in the OS has to know.

- **The code finds its Y words at `r4`** as it comes to it, and has to leave `r4` that many words
  on, as it leaves `r3` past its X words ("How a module's data is loaded"). Tried first with a type
  of two Y words, the first `$400000` from the Y data and the second written and read by the code:
  Out L = In by Y[0], Out R = In a sample late through Y[1]. Left came out at 0.04378 and right at
  0.08756, a half exactly, and the 2Output after it in the chain, which reads its own Y word, played
  both: the Y data is loaded, the words are the module's own, and `r4` goes on as it should.
- **The loader fills only what the data has**, in Y as in X ("Type 56: Osc String"): with `y_words`
  and no `y_init` the Y data pointer is the X data's and whatever lies there is copied. A module with
  lines clears them itself (the Reverb: a word of each memory a sample, in its first 13 ms).
- **How many**: in a patch of a Keyboard, a MasterOsc, a TZFM and a 2Output, a module with 1,440 X
  words or 1,440 Y words (or both) still loads; with 1,460 of X or 1,472 of Y the patch gets no voice.
  X and Y are counted apart, each against about 1,470 words a DSP.
- **The DSP that takes the common area has to hold one voice as well, in memory as in cycles.**
  Measured with the Reverb in the common area at its first size, 1,425 words of X and 1,363 of Y:
  a light voice (a Noise and an ADSR) got its 16 voices; an Organ's voice (65 words of X, and its
  MasterOsc) got none, whether 1 or 16 were asked for, and so the patch was silent. The other three
  DSPs were empty: the voices that do not fit beside the common area are not put elsewhere, the
  patch is refused. At 893 words of X and 1,295 of Y the Organ got 16 voices, and also with a Rotary
  (295 words of X) before the Reverb. So a module for the common area leaves room for a voice and
  for its neighbours there, however much the other DSPs have free.
- **Code past 255 words**: a branch of one word reaches 255 words, so a long module's first jobs
  leave through a `bra` in the middle (4 cycles more, not on the dearest way), and a job's distance
  from the `bra r1` that goes to it is kept halved in the top byte of its word (`lsr #$f`), each job
  an even number of words from the branch.

## A bank for an audio module: a parameter that sends a row of words (2026-12-09, zombieFredrik)

Some modules carry data with the instance that a knob chooses: a wavetable's bank, a phrase of speech.
`audio_type` wrote one X word a parameter. `g1rom.bank_param(name, x_word, rows)` is a parameter whose
value v sends row v (a list of 24-bit words, all rows as long) to the module's audio X words from
`x_word` on; the rows lie where the build keeps what is only read (`put_flash`: in the package, or
with `G1MODS_PACKOS=data` left in the flash), three bytes a word.

- **Its routine** (`bank_routine`) is a value routine as any parameter's (`$10C49E` hands it over, the
  OS runs it when a patch is linked and at every change, once a voice). It asks `$10C4B0` for the
  request of the row's first word (the DSP's host port, the word's address) and then sends each word
  as the OS's one-word write does: the address with host command `$BF`, the word with `$B5`.
- **Not the loader's way.** The OS's own loader (`$10C292`) sets the address once and sends a block
  with `$B2`, X:(r0)+. That was the first version here and it worked, but a word then depends on every
  write before it: anything else written to that DSP in between would move r0 and misplace the rest of
  the row, hundreds of words. With its own address a word is as safe as any parameter's.
- **No waiting on the port**, as the OS has none: between a command and the next write to the port
  this loop leaves 46 of the 68k's clocks or more, the OS's loader 42. A word is 158 clocks, so 688
  words are 6.5 ms on a G1 (computed from the instructions' clocks, not measured on one). In G1-Emu
  the sound goes on meanwhile and the wave is the new bank's half a millisecond after it began to
  change (`check_wave.py`).
- **The initial X words can stop before the bank**: `audio_type(..., x_words=)` reserves the rest, and
  the OS fills it through the routine when it links the patch (the loader has copied whatever followed
  the initial words by then, as for any module with more X than initial words). So the first bank is
  not in the image twice.
- **A value past the last row picks the last**, so a parameter can keep one maximum (`maximum=`)
  whatever the number of banks a build was given.
- **The n registers are not a module's** (already under the Scale Quantizer: n2 stopped the DSP).
  Met again here: with `move a1,n1` / `x:(r1+n1)` in an audio module the MasterOsc beside it gave 0.
  An address is made in an accumulator and moved to r1 or r2.
- **The bench's wait for the boot is nearly used up.** `g1patchtest` waits 1,500 ms for a ROM's OS
  before it greets it. The plain ROM answers after 0.9 to 1.2 s; `all` as it was before this module
  after 1.40 to 1.45 s (the bootstrap unpacks the package first); with 17 KB more in the package
  (this module and its seven banks) after 1.5 to 1.6 s, and every test says "the OS does not answer
  the handshake". `G1_BOOTMS` raises the wait; the tests added here set 4,000 unless it is set.
  The other tests need it set too, or the bench's own wait raised, once `all` has grown.

## Five tests that follow the image's layout, not the modules (2026-12-09, zombieFredrik)

With the six ports in `all`, `check_counter8.py` (Out 1, 276 samples off its model: 21 at each of
13 resets), `check_note_out.py` (the live channel change) and `check_osc_string.py` (Damp 10, 2.1
cents) failed, and `check_flipflop.py` and `check_ctrl_send.py`, which had failed since the lab's
`all` grew, passed. None of the five modules had changed: a build of the old set with the new
builder is the same bytes. The same modules laid out in another order (`build` in
`registry.json`: the six new ones before the drums, nothing else) gave the first picture back:
the three pass, FlipFlop's "RS, Clk unplugged" and CtrlSend's two fail. Noise in the RAM before
the boot (`G1_RAMNOISE`, two seeds) changes nothing, and neither does a longer wait for the boot.

So each of the five has a case whose result hangs on what the image happens to hold: which of two
free-running sources in its patch comes first, where an LFO stands when the patch arrives. That
was known of FlipFlop (its LFO starts low or high); it is true of the other four as well. Not
found: where in the image the dependence comes from (a guess, not checked: the rack ROM's image
gives the OS's RAM its first contents from where the packed package now lies). Until the tests
set their own starting point, a change in `all`'s layout can move a failure from one of them to
another, and the order in `registry.json` is kept as the one where the two known ones fail:
a new failure then still shows as a new name.

## A frame two blocks wide, and a subtype the build does not have (2026-12-10, zombieFredrik)

Frame8 was full: 21 modules and the eleven aliases. Five modules with five to seven parameters (ChipArp,
Source, the Reverb, Wave, Speak) had gone into frame16 for that reason, each with eight parameters of
padding: 104 bytes of the package a module (eight rows of the parameter table) and eight seven-bit
parameters in every saved instance.

**The ceiling is the type table, not the type numbers.** The OS keeps a type as a byte, so there are 128
internal types past the stock ones, four blocks of 32. Three frames had three; the fourth had no type
number to stand on (none is free). A frame can have it without one: `registry.json`'s `wide` says how many
blocks a frame has, and the builder lists a wide frame that many times in `FRAMES`, at indexes one after
the other. Frame8 has two, subtypes 1-64, internal types 128-191; frame16 is the third block and frame40
the fourth. Nothing a patch carries changes: the frame's type and the subtype, as before. No block is left
for a fourth frame.

What had to change in the frames' code is one place. The scan gives an instance the internal type its
subtype asks for; for an instance that **is** a variant already it took the entry of the variant's own block
and counted from there, which for subtype 33 gave 128 + 32 + 32, frame16's first. It now takes the frame's
type from that entry and looks the frame up from the table's start, as it does for an instance that is still
the frame (three words). The dump writers already asked the variant's own block for the frame's type, which
is right for any block.

**A subtype the build does not have.** A subtype past the frame's last gave the frame itself; one between
two that are built gave an internal type nothing had registered, **and the whole patch was silent** (measured:
a Kick9 beside a frame module at an empty subtype, peak 0.0000 against 0.0910). With the aliases out,
frame8's 5-15 are such subtypes, and a smaller build (`patch_rom.py fold,speak`) has more of them. The
frames' table is now followed by sixteen bytes, a bit for each internal type the build has, and the scan
gives the frame for a subtype whose bit is clear (seven words). `modules/frame8/check_frame8.py` has both:
subtype 9 and subtype 60 are the frame, silent, and the patch's other module plays on.

**The package**, `all` on the 3.03b, of the 126,976 bytes the RAM gives it:

| Build | Package | Left | Packed |
|---|---|---|---|
| before (aliases in, the five in frame16) | 126,680 | 296 | 49,457 |
| now (aliases out, the five at frame8's 33-37, the bitmap) | 123,846 | 3,130 | 48,839 |

Subtypes 5-15 of frame8 and 1 of frame16 are `retired` in the registry (the builder refuses a module
there): they were on a published branch as the aliases, so they are not given again. Frame16's 3-7, where
the five were, had never left this machine and are free.

## The data in the flash by default, and the panel's variations in half the room (2026-12-10, zombieFredrik)

With 43 modules the package was 123,846 bytes of the 126,976 the RAM gives it, and `all+panel` had not
built since the drums: beside the panel functions the package had 45,056. Two changes, on the branch
`room`, make both build with room to spare.

**The layout.** A build without `G1MODS_PACKOS` is now what `G1MODS_PACKOS=data` was: the OS stored
packed, the package (what has to be written to, and the 68k code) copied to RAM at boot, and what a
module only has read (its DSP words, its initial X words, tables, banks) left in the flash from
`$33B000` (`$340000` until 2026-12-13, "The package's border" below) and read where it lies, with the patch store's erases waiting for their end ("The patch store's
erase", above). `G1MODS_PACKOS=0` gives the layouts before it and, for `all`, the same image as before byte
for byte. The Micro is as it was (it has neither).

**The variations.** `system/panel/panel.s` kept 20 variations (4 slots x 5) in blocks of 4,096 bytes from
`$1D4000`, 81,920 bytes, with the moved type table below them. A variation is 10 bytes and 4 + its
parameters a module, a few hundred bytes for a patch of thirty modules; one that does not fit its block
is refused ("too big"), as before. The blocks are 2,048 now (`VAR_SIZE`, the only place the size is, with
`VARS` = `$1DE000` and the type table at `$1DB000`), so the package beside the panel has 86,016 bytes.
`panel.m68k` is `panel.s` through `tools/m68kasm.sh`, which gave the committed file byte for byte before
the change.

**The package's border (2026-12-13).** The package lay in the flash at `$330000`, a sector of its own, so
65,536 bytes were its limit while the RAM beside the panel functions' variations gives it 86,016
(`$1C6000`-`$1DB000`). Nothing needs that sector boundary: the update erases sectors 0-5 whole and writes
the image as one stream from `$300020`, nothing erases or writes those sectors at run time, and a read is by
address. The packed OS ends near `$3238C0` (145,260 bytes in `all+panel`, moving by tens of bytes with the
build), so the package now starts at `$326000` (10 KB of margin) and has 86,016 bytes there too, and the
data start at `$33B000` (151,552 bytes to `$360000`, 20 KB more). Only the three constants in
`tools/g1rom.py` changed: the boot's copy counts in 32 bits, and `packos.compose` refuses any overlap of
the OS, the package and the data. Shown in G1-Emu with registers started dirty and a run ended at any
access no chip select answers (`G1_REGPOISON`, `G1_HANGCHECK`): the whole suite with 22,528 bytes of zeros
put first in the package (82,590 bytes, the modules' code from `$1CB800` to past `$1D6000`). The layout was worked out by the maintainer's documentation session. Not on a real G1 yet.

| `all` on the 3.03b | Package in RAM | Left | Data in the flash (of 131,072) |
|---|---|---|---|
| before (`G1MODS_PACKOS=0`) | 123,846 | 3,130 of 126,976 | 0 |
| now | 49,958 | 77,018 of 126,976 | 73,888 |
| now, with the panel | 52,058 | 33,958 of 86,016 | 73,888 |

`G1MODS_PARAMS=shared` takes another 15 KB off the package (34,618); it is the default since 2026-12-14 (`G1MODS_PARAMS=own` leaves it out). A block of 2,048 holds a
patch of 200 modules with six parameters each. Of the 553 patches in one Nord Modular Key's banks (factory
and its owner's), a variation of the largest is 479 bytes (44 modules), the median 161, none over 512.

## A margin on the cycles (2026-12-10)

**What a real G1 showed.** On a Nord Modular Key (no expansion) with every module built in, a patch of
six Organ voices and a Rotary in the common area had a bright digital noise, with one note held as with a
chord. The same patch with five voices was clean, with three, with one, and with six voices and no Rotary.
G1-Emu plays all of them clean and reports no overrun.

**What G1-Emu says of the load** (`G1_CYCPROF=0 G1_JITBLOCK=1`): the OS puts all the voices and the common
area on DSP 0 and leaves DSPs 1-3 idle. Of a sample's 864 cycles 146 are left with five voices and 53
with six, on average (the waiting loop's turns, 13 cycles each); a voice with what comes with it is 93.
The OS was told 81 for an Organ and 161 for the Rotary (`cycles()`: the costliest way through the code,
as G1-Emu counts an instruction), so six voices and the Rotary looked like 647 of its 780.

So a real 56303 needs more than a sample has where G1-Emu counts 811 of 864. Which of the two it is is
not known: instructions that cost more on the chip than G1-Emu counts (an address register loaded and
used by the next instruction is the one to suspect), or samples dearer than the average by more than
what was left.

**The margin.** `declared()` is what the OS is told: `cycles()` and `CYCLE_MARGIN` of it more
(`G1MODS_CYCLE_MARGIN`, 0.15; 0 gives the images before it byte for byte). With it the OS moves a voice
to the next DSP sooner. Where the six-voice patch lands, in G1-Emu's bench (work on each DSP):

| Margin | Five voices | Six voices |
| --- | --- | --- |
| 0 | all on DSP 0 | all on DSP 0 (the noise on the real G1) |
| 0.05, 0.10, 0.15 | all on DSP 0 (clean on the real G1) | DSP 0 and DSP 1 |
| 0.20, 0.30 | DSP 0 and DSP 1 | DSP 0 and DSP 1 |

0.15 is the largest that still lets one DSP take what the real G1 played clean. It is one patch on one
synth: a margin that fits the Organ and the Rotary, not a measure of every module. NME's load figure for a
module is the declared one, so it grows with it.

## Morphs on our types (2026-12-15, zombieFredrik)

Fredrik, in G1-Emu's app with NME: two Lucys with Fill in a morph group on Knob 1, and the sound never
changed; a Wave's parameter in a group went to a wrong scale. Only Clavia's modules followed a morph.
Addresses are the rack ROM's (the 3.03b has every one of them `$20` up, checked line by line).

**How a morph reaches a parameter.** A morphed parameter is not sent by `$10D8D8` but by `$1144C4`, at
each change of its value or of the morph. It asks the type's `+$10` (place, range, base, state) for a
routine that gives the value at a position of the morph, keeps it in the morph's state, and hands the
value at the morph's position to the OS's loop over the voices (`$10DA00`), which sends it as any value:
through `+$04`'s routine, our routine for our types. So whatever `+$10` gives is what our routine gets as
the value. Clavia's laws are two: `$1153E0` runs `+$00` at the base and at the top and moves between the
two DSP words; `$115602` moves between two plain values, held within 0 and a maximum it is given.
`$1156B0` (`moveq #0,d0`) is the law of a parameter a type does not morph: 0 at every position.

**What ours had.** `+$10` came with the donor's entry: ClkDiv's (`$136F02`) for a control-rate type, the
Mixer (3)'s (`$131B70`) for an audio-rate one, frames and their variants included. ClkDiv's gives its
first parameter `$115602` with ClkDiv's own maximum and every other one `$1156B0`: a morph on Lucy's
Fill, Slope's Level, Level's Amount gave 0 at every position (and, while assigned, so did turning the
parameter itself, which then goes the morph's way). The Mixer (3)'s gives `$115486` with its level
curve's table: our routine got DSP words as a value, which is a wrong scale at best (a Wave's Pitch,
a table read past its end).

**The fix.** `morph_law` (`tools/g1rom.py`): every type `control_type` and `audio_type` build gets a
`+$10` of its own, `move.l #(count << 24 | parameter table),d1` and a jump to one routine for all, which
answers `$115602` with the parameter's own maximum (the last byte of its 12 in the type's parameter
table) for each of the type's own parameters and `$1156B0` for a frame's padding. Our `+$00` hands the
value over as it is, so a plain value is what the morph has to give: the routine then does the law, the
same as for the knob. An alias's entry is the real type's, so it has it too. Not the Micro's OS (its
morph addresses are not looked up): there `+$10` stays the donor's. Mix1-1A keeps the Mixer (3)'s for its Level, which
is its own law; its Ch 1 a stepped one (below).

**Lucy's pattern routine** found the module's record through the caller's `a4`, which only `$10DA00`
leaves there; `$1144C4` calls the routine itself, with other things in `a4`, in two of its three ways (the morph
group's first byte 1 or 2; the keyboard's velocity and note, it seems: not tried). It finds the record from the request now, whose first
bytes are the place (`$10C49E` copies them there): `$110666` (the slot's base) and `$11067E` (the
section's table of modules), as the OS does.

**A parameter's value in use is at +3 of its eight bytes in the module's record** (+5 the knob's own,
+4 the last the editor was told, +6 the morph assignment it is in or `$FF`). A morph writes the value it
gives there and leaves +5 alone; a hand writes all three. Lucy's Steps/Fill/Rot routine reads the other two
knobs from the record, and read +5 until 2026-12-15: with two of the three in a morph group each took the
others' patch values (Steps and Fill morphed to 31 and 32 left Fill's word at 16, by hand 32). It reads +3
now. Seen in the bench's RAM (a dump after the morph moved: +3 31/32/31, +5 15/16/0).

**Every parameter** (`G1MODS_MORPH_ALL=1 tests/check_morph.py`, 2026-12-15): all 47 modules of
`modules/registry.json` but the bare frames, 323 parameters in 16 patches (at most 25 morph assignments
each, packed by NME load), each moved by the morph to 48 and 127 and set by hand to what the law gives
there; the measure is the words the 68k writes to the DSPs after the patch is in (G1_HPTRACE, read with
the kernel's host commands, so a DSP's own state never enters), each word named by the parameter that moves
it with ten coded runs. Two failed: Lucy (above, fixed) and Animatek's Mix1-1A, whose On keeps the Mixer
(3)'s law: at the morph's 48 the plain law gives 0 (off) and the Mixer's gives its Y word `$00045B` (on);
fixed the same day: `mixer3_morph_law` gives a Mixer-based type's switches `$11554C`, the OS's law that steps
through a table of one word a value (`$115486` is its smooth twin, 32 words a step), over the Mixer's own words
for 0..max (every 32nd of the curve at `$156A3C`, as its +$00 gives them); patch 1 then 0 differ. Everything else gives the hand's words at both positions, on the rack's 3.03 and on the
3.03b flashed through the Key's boot ROM. Not seen alone (their words move only with another's): Lucy's
Fill and Rot (with Steps at its base Fill is held at Steps and the count's start is 0), Mix1-1A's Level
(checked alone by hand: as by hand at 48 and 127); they were compared all the same, in the words they move
together.

**Checked** (`tests/check_morph.py`): eight parameters, Clavia's two and six of ours (a frame8 control
variant, a frame16 one, a type of its own, a frame8 audio variant with a ratio law and with a bank, the
Scale Quantizer's table), each moved by the editor's morph value, by the morph's value in the patch and by
Knob 1, against the same values set by hand, and back at the base when the morph is taken off (morph 4 in
the editor's MorphAssignment). On the rack ROM, on the 3.03b as `os =`, and on the 3.03b flashed through
the Key's boot ROM.

**NME.** Taking a parameter out of its morph group sends nothing to the synth (`MorphAssignAction` in
`undo/PatchActions.h` sends only for a group 0-3): the synth keeps the morph, so the parameter goes on
following it. The OS takes it off at a MorphAssignment with morph 4 (and puts the parameter back at its
base, as for Clavia's).

## A patch built live (2026-12-15, zombieFredrik)

A patch built one step at a time through NME's MCP bridge (create_patch, add_module twelve times: ClkGen,
Cartesian, ScaleQuant, MasterOsc, TZFM twice, PLL, OnOff, Constant, GainControl, StrikeFold, 2Output;
connect_cable; set_parameter) played otherwise than the same patch uploaded whole (`patches/complex/dpo-v1b.pch`
in the work repo). The suspicion was the frames: a variant made as its bare frame on a live add and never
rebuilt when its subtype came. It is not that.

- **What NME sent.** G1-Emu's app keeps every byte it gets on the PC Port (`pcport-in.bin` beside its
  flash). The session is in it: the empty patch, the twelve NewModules, the seventeen CableInserts, the
  parameters, and later NME's upload of the same patch whole. Each NewModule carries its module's custom
  values, so a variant's subtype arrives with it (section 91 in the same packet as section 48: the OS makes
  the module as the variant at once). But 24 parameter changes, for eight of the twelve modules, came
  **before** their module's NewModule: NME queues a NewModule or a cable until the synth ACKs the one
  before, and sent a parameter change at once.
- **What the OS did with it.** Replayed in G1-Emu with each acked message after its ACK, the slot as the
  session left it against the slot after NME's whole upload: 18 words the 68k last wrote to the DSPs differ
  (the OnOff on, `nop` where the upload has `move #0,x0`; Cartesian's sixteen values at 0; StrikeFold's,
  the Master's and the oscillators' parameters at their defaults). The OS drops a $40 for a module it does
  not have, and the NewModule made the module with the defaults it carries. The same stream with those
  changes moved after the NewModules: **every program word and every word the 68k last wrote is the same**
  as the whole upload, the cables to TZFM's Sync and from the PLL's Mst included.
- **The fix is NME's** (branch `live-add`): an edit the synth does not ACK (a parameter, knob, controller
  or morph assignment, the patch's name) waits behind the acked edits queued before it.
- **The check** (`tests/check_live_add.py`): every module of the registry added live with the messages NME
  sends and its parameters set after it, against the same patch uploaded whole, by the same words; and the
  old order (a parameter before its module) must differ, or the check could not see this. All 48 modules, rack
  ROM and 3.03b: the same words live and whole; the old order differs in every patch. The bench's
  `--add-module-at` was not used for it: it encodes a NewModule without the widths NME takes from the data,
  so a type of ours that is no frame's variant (FlipFlop, Mix1-1A...) gets 7-bit parameters there and the OS
  makes nothing of the packet; that is the bench's, not NME's (NME sets the widths at startup).
- On the way: G1-Emu's `G1_REPLAY` waits for an ACK only after a patch packet; a CableInsert sent on the
  heels of the one before, while the OS still works on it, is lost (the OS resets the PC Port's receiver
  before it ACKs). NME waits for the ACK of a cable; a replay with cables needs the same.

## Cheap DSP code: where a module's cycles are (2026-12-15, zombieFredrik)

TZFM (60 -> 44 cycles) and the PLL (91 -> 50) were rewritten without changing a sum: the same words out,
compared with the build before on patches that follow no note. What a cycle goes on, as `cycles()` and
G1-Emu count it (an instruction 1, a move by displacement 2, a `lua` 3, a branch 4):

- **A move of its own is a cycle; a move in an instruction that computes is none.** Every `x:(r3)+` read
  or write can be the parallel move of an `add`, `mpy`, `tfr`, `tst`... (not of an `ifcc`, a `tcc` or a shift
  by several bits). An accumulator is written from *before* the instruction (`sub a,b  b,x:(r3)+` keeps the
  b the sub is about to change), and a register the instruction reads can be loaded by its move
  (`mpy y0,x0,b  x:(r3)+,x0`).
- **An input is read that way too.** The OS puts a connector's address into bits 8-13 of the marked word
  and keeps its low byte, the instruction (its relocation routine, `$12458C`; Clavia's Clip reads its
  input as `cmp y0,a x:$d,b` in a DSP dump):
  `add a,b  x:$0,y0  ; @in2`. Not word 0, which runs in the module before (no a or b).
- **A constant of one byte needs no word**: `add x1,a  #$80,y0` (-1), `#$7f` ($7F0000), `#$10` (1/8).
- **A word read and then written stays under its pointer meanwhile**: `(r3)` to read, `(r3)+` to write,
  where `x:(r3)+` and then `x:(r3-$1)` was 3 cycles. Nothing else can come through that pointer in between,
  so states that overlap in time lie by turns in X and in Y (an audio type's Y words, above), and
  `(r3)-` steps back to one.
- **X and Y in one instruction**: `and y0,a  x:(r3)+,x0 b,y:(r4)+` (X to or from x0, x1, a, b; Y to or
  from y0, y1, a, b). Such words lie above `dspasm.py`'s index, which finds them by disassembling the
  45,056 words above it that end in the instruction's byte (a fifth of a second).
- **The dear way should fall through.** The PLL's sample with an edge is the one charged, so the way
  without one takes the jump (`bra`, 4 cycles) and writes the NCO's words in its own instructions.
- **A flag another instruction already left** needs no `tst`: a shift leaves the sign (`asl #$2,b,b` /
  `clr b ifmi`), an `add` the comparison (`clr b iflt`), and an add of a positive step that goes past 1
  sets the extension bit (`add x1,b ifes`: the PLL's wraps).
- **A scale the 68k can give is not a shift here**: TZFM's Index and CV amt come halved, its Feedback
  quartered, from their routines (exact: the value has sixteen zeros under it).

What does not show in a comparison of words: a free oscillator's phase starts a few samples apart when its
phase word moves from X to Y (the loader writes a module's X and Y words at different moments), and a
knob's word lands a sample or so apart, so two builds differ for a few ms after a knob step.

## Fold and StrikeFold at half their cycles (2026-12-15, zombieFredrik)

Fold was 93 cycles on its dearest way and StrikeFold 143 (13.7 and 21.1 % of a DSP in NME's figure; Clavia's
WaveWrap is 2.7). They are 49 and 71 (7.3 and 10.5 %), and put out the same words: nothing of what they
compute changed, only how the code gets at it. What paid, in the order of what it gave:

- **No branch.** A branch is 4 cycles whichever way it goes, and a module is charged its dearest way.
  StrikeFold's strike (two tests, two branches, two displaced moves: 18 cycles) is five instructions
  that run or do not (`clr b ifgt`, `tfr y0,a ifle`: a conditional instruction is 1 cycle and leaves the
  flags alone, so two can hang on one test); its hold to -3..3 (13) four (`neg b iflt`, `cmpm b,a`,
  `tfr b,a ifgt`, the flags of the add before them: no `tst`). "The CV, not below 0" is `abs` and an add
  (CV + |CV| is twice the CV above 0) where it was a shift, a test and a conditional clear: the same count,
  but every one of them takes a parallel move.
- **Mode's word is the address it calls.** `tst` / `beq` / `jsr fold_core` / `bra` / `jsr wrap_core` is
  `jsr (r1)`: the 68k writes the library's entry for the value (`entry_word` in their build.py: fold_core
  + value * (wrap_core - fold_core)), the X data has fold_core's, and the code loads r1 in a parallel move
  long before the call. `cycles()` reads the entries after `@to` on the line, as it does a `bra r1`'s
  labels.
- **Every word in a parallel move.** A move of its own is a cycle; beside an instruction that computes
  it is none. Three things make room for that: the X words in the order the code meets them (as the
  drums); **the states in Y** (`y_init`): the X stream cannot go on past a word that is read now and
  written three instructions later, the Y stream can wait there (`y:(r4),y0` ... `a,y:(r4)+`) while r3
  goes on, and one instruction takes a word of each (`x:(r3)+,a y:(r4),y0`); and the inputs, which are
  `x:<cell>` moves like any other (`add y0,a x:$0,y0 ; @in2`: the OS's relocation keeps a template word's
  low byte, the operation; read into x0, x1, y0 or y1 only, as an unconnected input becomes `#0` by a
  change of two bits that is right for those four). Fold has one move of its own left (f's limit, which
  the next instruction needs), StrikeFold four.
- **The library walks r3 and r4 too.** It was handed r2 and read five words by displacement (2 cycles
  each), after a `move r3,r2`, and the caller went on with a `lua` (3). Now it takes its words in the
  order it meets them, keeps the caller's Out (b at the call; its Y word is the one before the library's)
  and multiplies by it at the end, so the caller has nothing after the call but its nop slot and its
  output word. The DC blocker's scratch word is gone (the sample waits in y0).
- **A glide in two instructions.** s + (K - s) / 512 is s + K / 512 - s / 512: with the knob's word
  already divided (Fold's `value << 7`, Symm's `value << 5`: both divide, so it is the same to the last
  bit) and 1/512 in a register, an add and a mac. Out's scale (2^21 / 110) does not divide by 512: its
  glide stays a sub, a shift and an add.
- Small ones: `addl` and `addr` (2 a + b, a / 2 + b) for 2 |u| - 1 and for * 1.5; `move a1,a` for "the
  middle 24 bits alone" where it went through x0; x (1 + 15 f) as f x, * 16, less f x by a second mac
  (no copy in the other accumulator, which is then free for Symm); the DC blocker's new state by a mac
  onto the old one.

**What a glide in turns would cost** (the first idea: one knob a sample): a turn word, a `bra r1` (4)
and a `bra` back for two of the three (4), against three glides of 2 or 3 cycles each beside instructions
that were there anyway. Turns pay when the work they spread is long (the drums); a glide is not.

**The count of a call** was 4 for the `jsr`, the routine with its `rts` as 1, and 4 more. G1-Emu's
profile (`G1_CYCPROF=0 G1_JITBLOCK=1`) says 3 for a one-word `jsr`, 3 for `jsr (r1)` and 3 for the `rts`:
`cycles()` counts that now (3 of the cycles each module lost are the count's, not the code's).

**The assembler** (`tools/dspasm.py`) knew only the words of its index, which leaves out $600000 up and
$300000-$3FFFFF: every double move and every memory move to an address register. Such an instruction is now
looked up when a source has one, by dspdis like the index's, among the words with its operation's low
byte (45,000 of them, two seconds). The cache in `out/` is what the web builder reads, as before.

**How "the same words" was measured.** The build before and the build after, each playing the same
patches in G1-Emu's bench, the recordings (24 bits) compared word for word:
- sources that run in the chain (an OscA into In, two more into CV and Symm CV; for StrikeFold a slow
  one into Strike, so the strikes come from the chain; the module before in the chain into the input
  word 0 reads): the two builds give the same wave at some lag (a patch is compiled some samples sooner
  in one; one that goes up in two packets, 77), and at that lag the same words. 48 recordings between
  the two modules;
- a constant at In and the knobs stepped by the editor's messages, a step each 120 ms: between two
  steps the same words, each stretch at a lag of its own (-28 to +23 samples: a step reaches the DSP
  sooner or later in one build than in the other; the 68k is not in step with the samples). That is the
  glides of Fold and Symm and Mode's change of entry while it plays. One strike from the keyboard's gate,
  the same way;
- Out stepped 72 times while a sound plays: a step that reaches the DSP on the same sample in both builds
  gives the same words all through its glide (2 of Fold's, 10 of StrikeFold's did); one that does not
  differs for the 38 ms the glide takes to come to rest, and the words are the same again after.
What is no measure: **an AudioIn** (`--input-raw`). Two builds of the very same DSP code (this one, and
this one with `G1MODS_PARAMS=own`) gave different recordings of Fold through it. The input's words are
taken by a fast interrupt of their own (P:$1E, twice a sample) beside the chain; how that makes two builds
read them differently was not looked into. Fold's 17 settings came out the same words before and after
all the same, StrikeFold's did in a first comparison and not in the last. And a **played note**: the oscillator's pitch changes when the
68k says, so the wave is another one (levels and partials are the same: CHANGELOG.md).
Figures in CHANGELOG.md.

**Not on a real G1.** What the emulator cannot say: `move a1,a` (no stock module was seen to move an
accumulator's middle into itself; the manual defines it), and a P address kept in an X word.

## Pipeline stalls: what a module costs on the chip (2026-12-15, zombieFredrik)

**G1-Emu counts no stalls, and neither did `cycles()`.** G1-Emu's DSP core takes an instruction's cycles from
the DSP56300 Family Manual's table A-1 (`dsp56kEmu/opcodecycles.h`), whose T is for "no interlocks with
previous instructions"; `cycles()` counted the same (a word 1, a displaced move 2, a branch 4...). The chip
waits where the manual's sections 3.6 and A.2 say, and our code is full of what it waits for: an accumulator
read by a move in the very instruction after the one that computed it. That is where the Organ's six voices
and the Rotary went out of time on a real Key ("A margin on the cycles", above): told 81 and 161, they cost
101 and 209.

**The rules** (`tools/dspstall.py --rules`, the DSP56300FM Rev. 2.0's sections; each as far as the manual
states it):

| Stall | Cycles | When | Manual |
| --- | --- | --- | --- |
| arithmetic | +1 | a move portion reads A or B (or a part: A0, A1, A2, A10, AB) and the instruction before is a Data ALU instruction with that accumulator as destination (`mpy x0,y0,a` then `move a,x0`; `tfr x0,a a,y0` after any). The next Data ALU instruction taking it as an operand waits for nothing. cmp, cmpm and tst have no destination; a conditional instruction (`clr b iflt`, `tgt x0,a`, `max a,b`) has | 3.6.1, A.2.3 |
| transfer | +1 | a move portion reads A or B (or a part) and the move portion of the instruction before wrote it or a part of it | 3.6.2.1, A.2.3 |
| a logic instruction's own | +1 | and, or, eor or not with a move to the same accumulator's A0 or A2 in the same instruction | 3.6.2.1, the note |
| status | +2, +1 | SR read (a move from SR, a bit instruction on it) one or two cycles after a Data ALU instruction. None in the modules | 3.6.2, A.2.3 |
| address generation | +3, +2, +1 | an address formed from Rn while an instruction 0, 1 or 2 clock cycles before wrote Rn, Nn or Mn in its move portion. Clock cycles: a two-cycle instruction between counts two, and the cycles a stall put in count too | A.2.4, figure A-1, example A-2 |
| conditional transfer | +1 | an instruction naming R0-R7 as a source right after a Tcc. None in the modules | A.2.4 |

What the manual does not say, and what is counted (each a switch in `tools/dspstall.py`, for the day a
measurement says otherwise):
- **`lua` writes its address register as a move does** (`G1MODS_STALL_LUA=0` takes it out). A.2.4 says "in its
  move portion"; an `lua` has none, and takes three cycles where a move to Rn takes one, which may be its own
  wait. Taken as a writer, at the end of its three cycles: the worse of the two. 91 cycles of the modules' sum,
  and 64 more at their ends (below).
- **`bra Rn`, `jsr (Rn)` form an address from Rn** as a move does (`G1MODS_STALL_JUMP=0`): 46 cycles, the
  turns' `move a1,r1` / `bra r1`.
- Two stalls on one instruction: the larger, not the sum (the idle cycles put in before it serve both).
- A reader that takes two cycles itself (`move a,x:(r3+$4)`) waits as any other: the manual has no exception.
- **Not counted: A.2.6.3**, "a conditional change of flow whose condition is false delays the next
  instruction's decoding by one cycle" (`G1MODS_STALL_FALSE_BRANCH=1` counts it: 2 % more). Clavia's own figures
  are the table's 4 for a branch that falls through (below).

**A module's ends.** The nop two words before a module's end is where the OS puts the next module's word 0.
- A module's word 0 is taken to find nothing to wait for: no address register written in the three cycles
  before the slot it lands in. That is so after every module of Clavia's (below), and a module of ours that
  writes r3 or r4 later than that is charged for it itself: as if its slot's instruction formed an address from
  both (3 less the distance). Clavia's modules' figures are in the ROM and cannot take it, and a word 0 of
  Clavia's is as often `move x:(r3)+,...` as an input's read. 115 cycles of the sum: `move a1,r3` / nop (the
  modules in turns) is 3, `lua (r3+$n),r3` / nop 3.
- Word 1 follows the module before's last word, an output's move, which writes no accumulator and no address
  register. Word 0 to word 1 is counted as written (the worst case: a slot that is its module's last word).
- The nop is counted, 1, as it was. Clavia's figures leave it out.

**Clavia's modules have no stalls at all, and their figures are exact.** Read from a RAM dump of the 3.03
after boot (the type table at `$1C3B00`, each type's code and the cycles its descriptor tells the OS, the
audio part's and the control part's: 125 pieces of code, 5,566 instructions), disassembled with G1-Emu's
dspdis and put through the same rules, every instruction after the one before it:
- **0 arithmetic stalls, 0 transfer stalls, 0 address interlocks.** Of the 523 nops in that code, 403 stand
  exactly between a Data ALU instruction and a move that reads its accumulator (`asl b` / `nop` / `move b,x0`),
  and the chain's slot is one of them wherever it can be (the last computation, the slot, the output's move:
  ours have that too). An address register is written three instructions before its first use, never fewer
  (`move a,r2`, three others, `x:(r2)+n2`), and three before the slot (`move x:(r3)+,r4`, three others, the
  slot). An `lua` is never within three cycles of a use either, which says nothing about the open question.
- The only thing the rules find is the conditional transfer interlock, five times (`tgt y1,a` / `move r2,b`
  in the NoteSeqs and the KeyQuant), and Clavia's figures do not count it.
- **The figure a type tells the OS is our plain count less one** (the slot, which the next module's word 0
  takes) in 112 of the 125: displaced moves 2, two-word instructions 2, a branch 4 taken or not (the KeybSplit
  tells 25, and its dearest way is 26 with its two branches falling through at 4 each: so A.2.6.3 is not in
  Clavia's count). The 13
  others are the ones with jumps through a register and loops, which this counter's path search does not follow
  in a disassembly; not looked into.
So Clavia wrote for the pipeline and told the OS the truth, and the OS's budget (787 of a sample's 864 cycles)
is in cycles of the chip. A module of ours has to tell it the same.

**Checked against G1-Emu's profile.** `G1_JITBLOCK=1 G1_CYCPROF=0` lists every instruction that ran with its
count; the work repo's `tools/dsp_stalls.py` puts the stalls on it (the first tool with these rules, another
session's). Each module's own patch, two seconds, the module's block found by its words; "on the profile" is
per sample, of what ran:

| Module | G1-Emu, cycles a sample | `cycles(stalls=False)` | Stalls, static | `dsp_stalls.py` on the profile | These rules on the profile |
| --- | --- | --- | --- | --- | --- |
| DirtySpike | 160.0 | 160 | +40 | +40.0 | +40.0 |
| Fold (without its library) | 26.0 | 26 | +4 | +4.0 | +4.0 |
| StrikeFold (without) | 48.0 | 48 | +9 | +9.0 | +9.0 |
| TZFM | 44.0 | 44 | +12 | +12.0 | +12.0 |
| PLL | 32.0 | 50 | +12 | +5.0 | +5.0 |
| LPG | 76.4 | 83 | +26 | +17.8 | +21.8 |
| Organ | 77.2 | 81 | +20 | +20.8 | +19.5 |
| OP4 | 128.5 | 133 | +34 | +34.9 | +32.2 |
| Speak | 85.5 | 142 | +26 | +10.2 | +13.0 |
| Triple | 73.8 | 175 | +40 | +12.2 | +13.7 |

Code without a branch (the first four) agrees to the cycle. Where they differ:
- a module with ways through is charged its dearest (the PLL's sample with an edge, a turn module's dearest
  turn), and the profile is the mean of what ran;
- `dsp_stalls.py` does not see a `bra r1` after `move a1,r1` as an address formed (+3 here, each turn module's
  dispatch) nor the slot's charge;
- it counts the address interlock's distance in instructions and goes on counting after a stall (`move ...,r3`,
  then three reads through r3: 3 + 2 + 1), where the manual's example A-2 has the cycles a stall put in count
  (3, and the next two wait for nothing): it is the higher of the two there.

**Every module** (`tools/dspstall.py`): the plain count, the count with stalls, what the OS is told now (the
plain count and 15 %) and what it should be told, and NME's load figure (per cent of a DSP) for both:

| Module | Rate | Plain | With stalls | Told now (plain + 15 %) | Told then (with stalls) | NME now | NME then |
| --- | --- | --- | --- | --- | --- | --- | --- |
| acid | audio | 153 | 180 (+27) | 176 | 180 | 22.5 | 23.0 |
| bits | control | 138 | 151 (+13) | 159 | 151 | 5.1 | 4.8 |
| byte | audio | 162 | 177 (+15) | 187 | 177 | 23.9 | 22.6 |
| cartesian | control | 161 | 183 (+22) | 186 | 183 | 5.9 | 5.9 |
| chip | audio | 104 | 127 (+23) | 120 | 127 | 15.3 | 16.2 |
| chiparp | control | 231 | 244 (+13) | 266 | 244 | 8.5 | 7.8 |
| circles | audio | 191 | 231 (+40) | 220 | 231 | 28.1 | 29.5 |
| counter8 | control | 80 | 88 (+8) | 92 | 88 | 2.9 | 2.8 |
| csaw | audio | 132 | 162 (+30) | 152 | 162 | 19.4 | 20.7 |
| ctrl-send | control | 53 | 58 (+5) | 61 | 58 | 2.0 | 1.9 |
| cz | audio | 143 | 172 (+29) | 165 | 172 | 21.1 | 22.0 |
| dirtyspike | audio | 160 | 200 (+40) | 184 | 200 | 23.5 | 25.6 |
| divider | control | 263 | 287 (+24) | 303 | 287 | 9.7 | 9.2 |
| envelope | control | 103 | 107 (+4) | 119 | 107 | 3.8 | 3.4 |
| flipflop | control | 60 | 65 (+5) | 69 | 65 | 2.2 | 2.1 |
| fold | audio | 49 | 61 (+12) | 57 | 61 | 7.3 | 7.8 |
| follow | control | 53 | 66 (+13) | 61 | 66 | 2.0 | 2.1 |
| frame16 | audio | 5 | 6 (+1) | 6 | 6 | 0.8 | 0.8 |
| frame40 | audio | 5 | 6 (+1) | 6 | 6 | 0.8 | 0.8 |
| frame8 | audio | 5 | 6 (+1) | 6 | 6 | 0.8 | 0.8 |
| hat8 | audio | 87 | 98 (+11) | 101 | 98 | 12.9 | 12.5 |
| hat9 | audio | 97 | 110 (+13) | 112 | 110 | 14.3 | 14.1 |
| kick8 | audio | 110 | 131 (+21) | 127 | 131 | 16.2 | 16.8 |
| kick9 | audio | 103 | 123 (+20) | 119 | 123 | 15.2 | 15.7 |
| knobcv | control | 32 | 38 (+6) | 37 | 38 | 1.2 | 1.2 |
| level | control | 46 | 49 (+3) | 53 | 49 | 1.7 | 1.6 |
| lorenz | audio | 78 | 96 (+18) | 90 | 96 | 11.5 | 12.3 |
| lpg | audio | 83 | 109 (+26) | 96 | 109 | 12.3 | 13.9 |
| lucy | control | 88 | 101 (+13) | 102 | 101 | 3.3 | 3.2 |
| monk | audio | 134 | 152 (+18) | 155 | 152 | 19.8 | 19.4 |
| mux8 | control | 40 | 42 (+2) | 46 | 42 | 1.5 | 1.3 |
| note-out | control | 61 | 67 (+6) | 71 | 67 | 2.3 | 2.1 |
| op4 | audio | 133 | 167 (+34) | 153 | 167 | 19.6 | 21.4 |
| organ | audio | 81 | 101 (+20) | 94 | 101 | 12.0 | 12.9 |
| osc-string | audio | 231 | 267 (+36) | 266 | 267 | 34.0 | 34.1 |
| pll | audio | 50 | 62 (+12) | 58 | 62 | 7.4 | 7.9 |
| random | control | 169 | 182 (+13) | 195 | 182 | 6.2 | 5.8 |
| reverb | audio | 161 | 190 (+29) | 186 | 190 | 23.8 | 24.3 |
| rotary | audio | 161 | 209 (+48) | 186 | 209 | 23.8 | 26.7 |
| scale-quantizer | control | 41 | 51 (+10) | 48 | 51 | 1.5 | 1.6 |
| slope | control | 69 | 83 (+14) | 80 | 83 | 2.6 | 2.7 |
| snare8 | audio | 112 | 130 (+18) | 129 | 130 | 16.5 | 16.6 |
| snare9 | audio | 115 | 135 (+20) | 133 | 135 | 17.0 | 17.3 |
| source | control | 349 | 393 (+44) | 402 | 393 | 12.9 | 12.6 |
| speak | audio | 142 | 168 (+26) | 164 | 168 | 21.0 | 21.5 |
| step-seq-5 | control | 77 | 84 (+7) | 89 | 84 | 2.8 | 2.7 |
| strikefold | audio | 71 | 88 (+17) | 82 | 88 | 10.5 | 11.3 |
| swarm | audio | 135 | 162 (+27) | 156 | 162 | 19.9 | 20.7 |
| trio | audio | 155 | 186 (+31) | 179 | 186 | 22.9 | 23.8 |
| triple | audio | 175 | 215 (+40) | 202 | 215 | 25.8 | 27.5 |
| turing-machine | control | 105 | 120 (+15) | 121 | 120 | 3.9 | 3.8 |
| tzfm | audio | 44 | 56 (+12) | 51 | 56 | 6.5 | 7.2 |
| wave | audio | 154 | 182 (+28) | 178 | 182 | 22.8 | 23.3 |
| all 53 | | 5940 | 6924 (+984) | 6856 | 6924 | | |

The 15 % was right for the sum (6,856 against 6,924) and wrong for each module: from 12 % short of what the
chip takes (the LPG, the Rotary) to 11 % over it (the Envelope).

The tool lists a module's dearest way with each stall where it falls (`tools/dspstall.py modules/fold/fold.asm`):
what to reorder.

**What the OS is told is now the count with stalls, and no margin** (`declared()`; `G1MODS_CYCLE_STALLS=0
G1MODS_CYCLE_MARGIN=0.15` gives the images of before byte for byte, checked). The margin stood for the stalls
it did not know of; with them counted it would be 15 % on top of what the chip takes, which Clavia's own
modules do not have. NME's load figures (`make_nme_data.py`, from the same number) follow: the "NME then"
column above. How it places a patch, in G1-Emu's bench (`G1_CYCPROF` on each DSP, the copies of each
module's code that ran there):

| Patch | Told as before | Told the count with stalls |
| --- | --- | --- |
| the Organ, five voices, a Rotary in the common area (clean on the real Key) | all on DSP 0 | the voices on DSP 0, the Rotary on DSP 1 |
| the same, six voices (out of time on the real Key at the plain count) | the voices on DSP 0, the Rotary on DSP 1 | the same |
| 105 others: every module's own patches (64) and the work repo's session patches (the heavy ones: OP4 four voices, Monk four, Swarm four, the Organ six, the drums, the complex-oscillator patches) | | DSP 0 has the same copies of the same modules in every one |

So one patch moves (five Organ voices and the Rotary were 867 of a sample's 864 cycles on DSP 0 by the
profile with stalls: at the edge), none loses a voice, and none of them asks for more than a DSP. What
changes for a patch that fills its DSPs is how many of an audio module one DSP takes: CSaw 5 -> 4, DirtySpike
4 -> 3, Fold 13 -> 12, the LPG 8 -> 7, OP4 5 -> 4, the Organ 8 -> 7, the PLL 13 -> 12, the Rotary 4 -> 3,
StrikeFold 9 -> 8, Swarm 5 -> 4, TZFM 15 -> 14, Hat8 7 -> 8 (a
module alone, 787 cycles; the rest take as many as before).

**The stalls won back where another order computes the same (2026-12-16).** Nothing a module computes
changed: instructions and their moves changed place.
- **`tools/dspsame.py old.asm new.asm`**: both sources run on symbols, every way through; the same when each
  leaves the same expression in every memory word it writes, every output, r3 and r4 (a move reads before
  its instruction writes; a word read through a computed pointer depends on every write before it, an input
  on the outputs before it, the carry on every computation since the last). A proof for a reordering; it
  fails anything that is another sum.
- **`tools/dspspace.py module.asm`**: at each instruction that waits it tries the reading move one to three
  lines later, the address register's write earlier, what a line computes on a neighbouring line of moves
  alone, two lines exchanging what they compute, a line (or two or three together) from up to twelve away
  brought between; then every line of moves alone tries to ride on a neighbour and go. A try is kept when it
  assembles, `dspsame` says the same and it costs less (the dearest way, then all the lines). Word 0, the
  nop, the last word and what a `rep` repeats stay; an input's or output's word keeps its move alone (the OS
  rewrites that word).
- By hand, in the five oscillators with a turn's jump at their start (Chip, Circles, CSaw, CZ, Swarm) and
  Triple: the turn's word goes straight into r1 (`move x:(r3),r1`, as the LPG has it) where it went through a
  (`move x:(r3),a` / `move a1,r1`: a cycle and a transfer stall).

**What the proof cannot see: a distance typed as a number.** Organ, OP4, Monk and the Reverb (and the Rotary)
keep "the next turn's code is n words past the jump" as immediates in the source (`move #$66,x1`), and a
line taken out between the jump and a label made every one of them wrong: `dspsame` said the same (it follows
`bra r1` to its labels by name), G1-Emu played silence or noise. `tests/same_words.py` caught it. So the
assembler now writes such a number itself, **`#(there-here)`** (and `#(there-here)/2`, the Reverb's, which
must come out whole: `dspspace` keeps it even): the four sources have their distances as labels (the same
words as before, word for word), and `dspspace` stops at a source that jumps by a register and has none,
until it is told the module's build.py works them out (`--distances-elsewhere`: Chip, Circles, CSaw, CZ, LPG,
Lucy, Speak, Swarm, Trio, Triple).

**What is left is the serial chains.** A value computed, moved to a multiplier's input, multiplied, moved
again: each move waits a cycle unless another instruction stands between, and with four input registers
there is seldom a second chain to put there (Clavia's code has a nop in each such place: 403 of them). Fold's
library is one chain (8 stalls in 23 cycles), TZFM's sine another, the Organ's three partials each use all
four registers. The streams add to it: words read through `(r3)+` come in the order they lie, so a chain
cannot start before the words before it are read. More would take the two chains of a module laid out side
by side in X and Y from the start, a rewrite a module (DirtySpike's two spikes are written that way).
The ends are left too: a module in turns sets r3 by `move a1,r3` right before its slot (3 cycles charged for
the next module's word 0, and no instruction left to put between). Animatek's fourteen modules are counted
and told as they cost, and not reordered here (a change to them is a proposal of its own); the Rotary is
being rewritten on a branch of its own.

**Checked.** Each of the 35 sources against its source before by `dspsame.py` (the same on every way through);
the build before against the build with all of them, in G1-Emu's bench: `tests/same_words.py` on every patch
of the 35 modules (44) and 34 of the work repo's session patches: the same words, from the first sample or
after a shift of some samples, or (a patch that follows the note it is played: a turn module, a sequencer)
with no note; the patches that only sound with a note are level for level (within 0.01 dB), which is no proof
of words. One patch differs and it is not the modules: `complex-v2` (a ClkGen, a Cartesian, two TZFMs) plays
other words on the new build, but a build with the TZFM alone reordered and one with the Cartesian alone give
the same words as each other, and the build with everything the same four samples on: any change of a
module's length moves the patch's start against Clavia's clock (same_words.py's own note on the ClkGen).
Every module's own check (35), `check_morph.py` with every parameter (51 modules, 369 parameters, the rack ROM
and the 3.03b) and `check_live_add.py` (every module added live against uploaded whole: 0 words differ in each
patch) on that build; and each patch with the knobs of our modules moved (60 moves a module) on the 3.03b as
`os =` under HANGCHECK, poison a5a5a5a5 and 0: no HANG, the levels the build before's (a knob's word lands a
sample apart on two builds, so not the same words while they move; a Circles patch is the same words again
from the second after).

**The table after it** (the stalls counted as above; "reordered" where a source changed, = where it did not):

| Module | Rate | Plain | With stalls | Plain, reordered | With stalls, reordered | NME before any of this | NME now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| acid | audio | 153 | 180 | 148 | 168 | 22.5 | 21.5 |
| bits | control | 138 | 151 | = | = | 5.1 | 4.8 |
| byte | audio | 162 | 177 | 157 | 164 | 23.9 | 21.0 |
| cartesian | control | 161 | 183 | 157 | 170 | 5.9 | 5.4 |
| chip | audio | 104 | 127 | 98 | 113 | 15.3 | 14.5 |
| chiparp | control | 231 | 244 | 229 | 234 | 8.5 | 7.5 |
| circles | audio | 191 | 231 | 184 | 213 | 28.1 | 27.2 |
| counter8 | control | 80 | 88 | = | = | 2.9 | 2.8 |
| csaw | audio | 132 | 162 | 130 | 151 | 19.4 | 19.3 |
| ctrl-send | control | 53 | 58 | = | = | 2.0 | 1.9 |
| cz | audio | 143 | 172 | 137 | 157 | 21.1 | 20.1 |
| dirtyspike | audio | 160 | 200 | 159 | 188 | 23.5 | 24.0 |
| divider | control | 263 | 287 | 256 | 266 | 9.7 | 8.5 |
| envelope | control | 103 | 107 | = | = | 3.8 | 3.4 |
| flipflop | control | 60 | 65 | = | = | 2.2 | 2.1 |
| fold | audio | 49 | 61 | = | = | 7.3 | 7.8 |
| follow | control | 53 | 66 | 50 | 58 | 2.0 | 1.9 |
| frame16 | audio | 5 | 6 | = | = | 0.8 | 0.8 |
| frame40 | audio | 5 | 6 | = | = | 0.8 | 0.8 |
| frame8 | audio | 5 | 6 | = | = | 0.8 | 0.8 |
| hat8 | audio | 87 | 98 | 84 | 91 | 12.9 | 11.6 |
| hat9 | audio | 97 | 110 | 95 | 103 | 14.3 | 13.2 |
| kick8 | audio | 110 | 131 | 105 | 121 | 16.2 | 15.5 |
| kick9 | audio | 103 | 123 | 99 | 113 | 15.2 | 14.5 |
| knobcv | control | 32 | 38 | 31 | 36 | 1.2 | 1.2 |
| level | control | 46 | 49 | = | = | 1.7 | 1.6 |
| lorenz | audio | 78 | 96 | 74 | 80 | 11.5 | 10.2 |
| lpg | audio | 83 | 109 | 80 | 99 | 12.3 | 12.7 |
| lucy | control | 88 | 101 | 86 | 97 | 3.3 | 3.1 |
| monk | audio | 134 | 152 | 125 | 135 | 19.8 | 17.3 |
| mux8 | control | 40 | 42 | = | = | 1.5 | 1.3 |
| note-out | control | 61 | 67 | = | = | 2.3 | 2.1 |
| op4 | audio | 133 | 167 | 125 | 151 | 19.6 | 19.3 |
| organ | audio | 81 | 101 | 79 | 99 | 12.0 | 12.7 |
| osc-string | audio | 231 | 267 | = | = | 34.0 | 34.1 |
| pll | audio | 50 | 62 | 50 | 60 | 7.4 | 7.7 |
| random | control | 169 | 182 | = | = | 6.2 | 5.8 |
| reverb | audio | 161 | 190 | 155 | 170 | 23.8 | 21.7 |
| rotary | audio | 161 | 209 | = | = | 23.8 | 26.7 |
| scale-quantizer | control | 41 | 51 | = | = | 1.5 | 1.6 |
| slope | control | 69 | 83 | 68 | 77 | 2.6 | 2.5 |
| snare8 | audio | 112 | 130 | 110 | 122 | 16.5 | 15.6 |
| snare9 | audio | 115 | 135 | 109 | 124 | 17.0 | 15.9 |
| source | control | 349 | 393 | 339 | 353 | 12.9 | 11.3 |
| speak | audio | 142 | 168 | 141 | 163 | 21.0 | 20.8 |
| step-seq-5 | control | 77 | 84 | = | = | 2.8 | 2.7 |
| strikefold | audio | 71 | 88 | 71 | 86 | 10.5 | 11.0 |
| swarm | audio | 135 | 162 | 127 | 143 | 19.9 | 18.3 |
| trio | audio | 155 | 186 | 144 | 167 | 22.9 | 21.4 |
| triple | audio | 175 | 215 | 162 | 193 | 25.8 | 24.7 |
| turing-machine | control | 105 | 120 | = | = | 3.9 | 3.8 |
| tzfm | audio | 44 | 56 | 43 | 52 | 6.5 | 6.6 |
| wave | audio | 154 | 182 | 145 | 155 | 22.8 | 19.8 |
| all 53 | | 5940 | 6924 | 5781 | 6491 | | |
## The Rotary at half its cycles (2026-12-16, zombieFredrik)

The Rotary was 161 cycles on its dearest way as G1-Emu counts and 209 on the chip, with the pipeline's stalls
("Pipeline stalls", above: 31 of them a move reading an accumulator the line before had computed or loaded, 14
an address made from a register just written, 3 at its end). It is **106, and none of them a stall** (107 for a day, with its lines in Y: "The lines back in X", at the end), and puts out the same
words. Nothing it computes changed: the same sums in the same order of rounding and limiting, each knob's word
read by the same slow job on the same sample of the round. NME's load figure goes from 26.7 to 13.6 % of a DSP;
a DSP alone takes seven (it took three).

| | Before | Now |
| --- | --- | --- |
| Cycles, the dearest way, as G1-Emu counts | 161 | 106 |
| With the pipeline's stalls (what the OS is told) | 209 | 106 |
| Words of code | 275 | 206 |
| X words | 297 | 308 (52 with names, and the lines' 256) |
| Y words | 0 | 4 |

**Where the cycles were, and are** (the dearest way, with stalls):

| Part | Before | Now | What changed |
| --- | --- | --- | --- |
| Which slow job, and the jump to it | 12 | 4 | the job's distance comes from memory straight into r1, three lines before `bra r1` (it was a word shifted in an accumulator, moved to r1 and used by the next line: 4 of the 12 were waits); finding it is three of the head's lines |
| The dearest job | 34 | 23 | its own words in a row through r2; the last job runs into the readers |
| The split | 20 | 16 | the head, which does three things at once: the split in `a`, and beside it in `b` the job's place (it was in the row above) and the lines' place (it was in the row below) |
| The lines' cells and their four writes | 39 | 12 | two address registers and two writes 63 on (`x:(r1+$3f)`), where it was four registers each used by the line after it was loaded (two waits of three cycles and seven of one); r4 and r3 are taken to their ends here too |
| Three readers | 93 | 42 | below (the 93 with their levels' multiplications) |
| The outputs and the end | 11 | 9 | the three levels' multiplications are here now; r3 and r4 are at their ends long before the slot (4 of the 11 were waits) |

What paid, in the order of what it gave:

- **Two chains that take turns.** A value computed in an accumulator cannot be moved by the next line without
  a cycle's wait, and the old source was one chain: compute, move, compute. Now the split runs in `a` while
  `b` finds the job and steps the lines' place, and a reader's interpolation runs in one accumulator while the
  next reader's delay glides in the other. Every move of a computed value has another chain's line before it.
- **The slow job's words in a row.** `X[JP]` is where the job's own words are; the head turns it into r2 and
  takes two words there: the job's distance from the jump (to r1) and the next job's place (kept in `JP`). The
  job reads its words as `x:(r2)+`, most of them beside a computation. A word two jobs share, or a job and the
  readers, is read by its distance from r3 (`x:(r3+$n)`, 2 cycles), which stands still while a job runs. The
  distances are no numbers in the source: `build.py` works them out from the marks `@jump` and `@job0`..`@job7`
  and puts them into the X data, and it checks every `x:(r3+$n)` against the name in its comment (`[=NAME]`).
- **The longest job last.** A job ends with a branch to the readers (4 cycles) but for the last, which runs into
  them: the drum's cosine and level, 23 cycles, as the horn's delays are with their branch (19 and 4).
- **The readers' first line in each job's last free line.** A job ends "compute, a line, store": the line
  between is the readers' first instruction (a move of two words), so the readers are a line shorter on every
  way.
- **The three delays in Y.** A delay and where it is to go come in one move (`x:(r2)+,a y:(r4),y1`; the
  first reader's in two, in a line that waits for an address register anyway), and r4 ends past its four Y
  words by itself.
- **A reader in eight computations** (it was eleven): the delay glides (three); `mac d,#$11,acc` on an
  accumulator that holds the line's cell gives the reader's cell in its upper half and the part of a sample in
  its lower (it was a shift, an add, a copy, two shifts); the step between the two samples, limited as before,
  times that part is `mpysu` (signed by unsigned: the part is the lower half as it lies, where the signed
  multiplication needed it shifted right first), the product halved and the earlier sample added.
- **r3 past the X words early.** The readers' X words are read through r2. The lines' place is worked out
  from r3 (they lie behind the words with names), and where the X words end with it: r3 is there seven lines
  into the readers.
- Small ones: `subl` for "twice this less that"; `mac x0,#$9,a` for a rotor's step; the lines' place stepped
  with `add #$3f` / `and #$3f` (as -1 it left the accumulator's upper byte set, which a whole-accumulator
  store would have limited); the drum between its samples waits in an X word, the left horn too.

**The registers.** r1, r2 and r5 are used as Clavia's own audio modules use them (loaded and used inside the
module; in the 3.03's audio code r1 is in 15 instructions, r2 in 130, r5 in 129), each written three
instructions or more before an address is made from it. No n or m register, no r0, r6 or r7. A job keeps y0
and y1 (the two halves of the split) and works in a, b, x0, x1.

**How "the same words" was measured.**
- *The DSP code alone, on G1-Emu's DSP core* (a scratch harness: the old source and the new, each as the chain
  runs it, word 0 in the slot before; every register but r3 and r4 set to noise before each sample, r3 and r4
  checked after it, every other X and Y word checked untouched): random sound (sines, squares up to the rails,
  noise, silence), a random Fast, and a knob's words changed on the same sample in both, about one step in 670
  samples. 6 million samples with 8,900 knob steps on the source as it is here (and as many on the way to it),
  interpreter and JIT: every output word the same.
- *In G1-Emu's bench*, the build before against this one (`tests/same_words.py`): the demo, and every case of
  `check_rotary.py` (its 19 that sound: stopped, each half alone, Tremolo, Doppler, Rate 0 and 127, a Constant at
  Fast, Speed from slow to fast at 1 s with Accel 0, 64 and 127; 1 to 10 s each) with no note sent: **the same
  words from the first sample**, 14.3 million words in all, the four with a Speed step too. With the check's
  own note (60 at 0.05 s) the low-tone cases differ from the note on, and so does the old build against itself
  with 37 X words more (the same DSP code): the 68k hands the note to the MasterOsc a sample apart from build to
  build, and the rotors do not follow it.
- *Knobs moved while it plays* (the demo on the rack's ROM and on the 3.03b as `os =`, where the patch starts
  12 samples later in the new build and the words are the same at that lag): after a step of Doppler, Horn or
  Drum the same words within 5 ms; after Tremolo within 31 ms (its four words reach the DSP over several
  rounds, and the levels glide); after Rate, Accel or Speed only if the word reaches the DSP at the same moment
  in both builds, and the 68k takes the editor's message at another point of its loop in each (G1_HPTRACE: 2 to
  70 microseconds apart): of fourteen Rate steps six were the same words to the end (the word at the DSP within 15
  microseconds in both), the eight others (28 to 282 microseconds apart: three to thirty samples) differ from the
  step on at the same levels, as two rotors that took their new speed some rounds apart do; of seven Speed steps
  six the same and one (95 microseconds apart) not; Accel alone, the rotors at their speed, moves nothing. The
  old build against itself with 37 X words more, the same DSP code: five Rate steps of five differ.
- *The delays in Y.* The words are the same from the first sample of every one of those runs: the Y data is
  there when the module's first sample runs, as the X data is.

**Six voices of the Organ and the Rotary** (the patch that was out of time on a real Key, "A margin on the
cycles"; `organ-rotary-session.pch` on the 3.03b with every module and the panel as `os =`, one note, 2 s, in
the bench that counts the stalls and a DSP's missed sample clocks, `ext/build-stalls`):

| Build | Voices | Where the OS puts it | DSP 0, cycles of 864 | of them waited | DSP 1 | Clocks missed |
| --- | --- | --- | --- | --- | --- | --- |
| before, told the plain count (161: as the image that was noisy on the Key) | 5 | all on DSP 0 | 856.2 | 135.5 | 62.5 (empty) | 0 |
| | 6 | all on DSP 0 | 863.8 | 142.8 | 62.5 | 16,492 on DSP 0 in 2 s |
| before, told with stalls (209) | 5 | voices DSP 0, Rotary DSP 1 | 628.7 | 94.0 | 293.1 | 0 |
| | 6 | voices DSP 0, Rotary DSP 1 | 737.7 | 112.7 | 293.1 | 0 |
| the rewrite (107, the lines in Y) | 5 | all on DSP 0 | 761.0 | 94.0 | 62.5 | 0 |
| | 6 | voices DSP 0, Rotary DSP 1 | 737.7 | 112.7 | 197.8 (0 waited) | 0 |

Five voices and the Rotary are on one DSP again, with 103 cycles to spare where the old Rotary left 8. Six
voices still send the Rotary to DSP 1, and rightly: six voices take 738 cycles with the kernel, the Rotary with
the PolyAreaIn and the 2Output 135 more, 873 of 864. What is in the way now is the Organ (19 cycles waited a
voice: the stalls agent's reordering takes them out), not the Rotary: on DSP 1 it is 135 cycles a sample with
its neighbours where it was 231. With knobs moving (every Rotary knob stepped in 4 s), registers poisoned
`a5a5a5a5` and 0, G1_HANGCHECK: no stop, no clock missed, five and six voices and the demo. This patch is no
measure of the words: it needs a played note, and the old build against itself with 37 X words more has no
stretch of the same words in it either (the Organ's wheels and the rotors run free of the note); old and new
play it at the same level to four digits (rms 0.0203 and 0.0202 of full scale, left and right).

**Not on a real G1.** Forms Clavia's modules do not have, or have elsewhere: `mpysu` with y1 as the unsigned
operand (Clavia has `mpysu x0,y0,b` and `mpysu x1,y0,b`, in control-rate code); `mac S,#n` with n = 17 and 9
(Clavia: `mac x1,#$2,a`, audio rate); a displaced write through r1 and r5 (`x:(r1+$3f)`; Clavia's
displacements are on r3 and r4); `move a,x1 a,y:(r4)+` (one accumulator to a register and to Y in one move:
the manual's R:Y move, not seen in the 3.03); `bra r1` stays (Clavia has none; the Rotary has had it on the Key
since it was made), with r1 now loaded from memory (`move x:(r2)+,r1`) three lines before. The emulator runs
them all as the manual says, interpreter and JIT alike.

**Left on the table.** The interpolation as two products of the samples themselves (no step between them,
so no limit on it) would be two or three cycles less a reader, and another sum when two neighbouring samples
are more than full scale apart: not the same words, not done. A slow job's work spread more evenly over the
round would take a cycle or two off the dearest, and move the sample on which a knob's word is read: not done.
The readers are 41 cycles for 24 computations: what is left is moves that have no computation to ride on (an
address register's load, the two halves of a product).

**A word the 68k reads, and a check that read another message's first byte (2026-12-16).** After the merge
`check_cartesian.py` said "Step LEDs: the meter carried cells [0 ... 15, 240]". No cell was 240, and none can be:
the value routine (`value_routine`) answers the word as it is up to its maximum and 16 above it. The PC Port's
log has it: `f0 33 50 06 01 3a 00` `f0 33 58 06 01 7f 01 f7` `f0 33 50 06 01 3a 00 01 00 ...`: the OS broke a
meter message off after two bytes to send another first (its answer to a patch packet), then sent the meter
message again from its start, and the check took the byte after `3a 00`, the other message's $F0 = 240, for the
cell. When the two fall together is a matter of when the patch is compiled, which every change of a module's
length moves. Nine checks read meter and light messages this way; six asked for a whole message already
(`pc[at + 18] == $F7`), Cartesian's, the 5-Step Seq's and the FlipFlop's did not, nor `tests/check_leds.py`
for a Lights message: they do now.
What was asked on the way, and looked at: could reordering make the 68k read a word half done (a light's, a
meter's, a poll's: it reads through the host port at a moment of its own)? `dspsame.py` now compares, for every
memory word, each value it held on the way and their order, not only the last: the 35 reordered sources against
the sources before give every word the same values in the same order on every way through (Organ, OP4, Monk and
the Reverb with their distances put back as the numbers they were). So no word is a scratch word now that was
not, none is written more often, and none holds a value it did not hold before; the instruction that writes it
may stand some lines from where it stood, in the same pass, which a reader at a moment of its own cannot tell
from the pass having started those cycles later. The 24 types with a word the 68k shows (`led`, `steps`, `bits`)
write it at most once a pass, the Divider's bits and the FlipFlop's LED twice on some ways, as before.
**The lines back in X (the same day).** With the lines in Y the Rotary took 52 X words and 260 Y words, and the
patch it is made for stopped loading: an Organ's voices, the Rotary and the Reverb in the common area got no
voice at all (`check_reverb.py`'s last case: "the OS grants 0 voices"). The common area has to fit one DSP, with
a voice beside it, in every resource, and the Reverb's own lines are 895 words of X and 1,295 of Y. What the
types tell the OS, for that patch (a voice: Keyboard, MasterOsc, Organ, ADSR-Env, 2Output; the common area:
PolyAreaIn, Rotary, Reverb, two 2Outputs; a DSP has 787 cycles, 1,472 words of X, 1,472 of Y, 3,668 of P):

| | Cycles | X | Y | P |
| --- | --- | --- | --- | --- |
| A voice | 128.8 | 84 | 6 | 374 |
| The common area, before the rewrite (Rotary 209 cycles, 297 X, 0 Y) | 439 | 1,196 | 1,298 | 732 |
| ... with the lines in Y (107, 52 X, 260 Y) | 317 | 951 | **1,558** | 640 |
| ... with the lines back in X (106, 308 X, 4 Y) | 316 | 1,207 | 1,302 | 641 |
| The last, and two voices (what the OS puts on that DSP) | 573.5 | 1,375 | 1,314 | 1,389 |

So it was Y, and Y alone: 1,558 words where a DSP has 1,472, before any voice. Nothing else was near (cycles
317 of 787). The lines are in X again, behind the words with names, and Y keeps four words (where the lines are
written, the three delays). The code is the same but for the lines' space and how their place is found: from
r3 with one more addition (`add #$30,b`: the lines begin 48 words past the readers' second word; `build.py`
checks the number), and the same sum gives where the X words end, so the `lua` that took r3 there is gone: 106
cycles, still none of them a stall. A DSP alone still takes seven; in X they are 308 words each, so four of them
fill a DSP's X (it was 297 before the rewrite).

Measured on the 3.03b with every module and the panel as `os =`, in the bench that counts stalls
(`ext/build-stalls`), the Reverb check's patch with eight voices, one note, 2 s:

| Build | Voices granted | DSP 0 (six voices), cycles of 864 | DSP 1 (the common area and two voices) | Clocks missed |
| --- | --- | --- | --- | --- |
| before the rewrite | 8 | 814.2 | 684.0 | 0 |
| the lines in Y | 0 (silence) | | | |
| the lines back in X | 8 | 795.1 | 562.7 | 0 |

In both builds that load it the OS puts six voices on DSP 0 and the common area with two voices on DSP 1 (the
Organ's code runs six times on the one, twice on the other); DSP 1 has 301 cycles a sample to spare where it had
180. `organ-rotary-session.pch` there, with the Organ as it is now (99 cycles): five voices and the Rotary on DSP
0 at 744 of 864 cycles; six voices on DSP 0 at 719 and the Rotary on DSP 1 at 197; no clock missed. With knobs
moving (every Rotary knob; in the eight-voice patch the Reverb's Size and Mix too), registers poisoned `a5a5a5a5`
and 0, G1_HANGCHECK: no stop and no clock missed in five, six and eight voices and the demo.

The same words again: the DSP code alone on G1-Emu's DSP core against the Rotary of before the rewrite, 4.5
million samples with 6,700 knob steps, every output word the same; in the bench against the build with the
lines in Y, the demo the same words from the first sample on the rack's ROM and on the 3.03b, and 17 of the
check's 19 cases the same from the first sample (12.6 million words). The two others are the drum's Speed step
at 1 s: there the step's two words reach the DSP 67 microseconds later in this build than in that one
(G1_HPTRACE), and with the step at 0.6, 0.7, 1.1 or 1.2 s (within 20 microseconds in both) those cases are the
same words to the end too.

The rule for the next module with a line: X and Y are a DSP's two halves, and a patch's common area is one
DSP's. A Reverb leaves 577 words of X and 177 of Y there before any voice, so what goes beside it lives in X.

## Strike: StrikeFold's law without its folder (2026-12-16, zombieFredrik)

On the DPO, Strike is not part of the folder: a trigger strikes a gate, and the gate's level goes onto the
modulation bus, which can open the VCA, drive the folder or move anything else. StrikeFold welded the two. Strike
(frame8 45) is its strike and amount alone: t = Level + CV amt * CV * 4 + the envelope, held to 0..1, StrikeFold's t
with Level in Fold's place, its strike's five lines and its envelope as they were. Out = In * min(t / 0.3, 1),
StrikeFold's VCA; Env = (t - 0.3) K, 0 below, for a shaper's CV. The drive (1 + 15 f, f = (t - 0.3) / 0.7) cannot
pass a cable (a stock oscillator at 1/4 driven by 16 is 4, a cable holds 1): it happens in the shaper, Env only
says how much.

**Env's level, and why it cannot be exact.** Fold's CV law is f = Fold + CV amt * min(4 CV, 1), CV amt a fraction
whose 127 is 127/128. K = 32 / (127 * 0.7) makes CV amt 127 give back (t - 0.3) / 0.7, to within 4 of f's last bits:
not to the bit, as f passes through Env's word (/4, two bits gone) and a product cut to 24 bits. And not at the very
top: 4 Env is held to 1 before CV amt takes it, so Fold's f stops at 127/128, and while t is within 0.55 % of 1 (the
first ~180 samples of a strike at Decay 96) the drive is 15.875 where StrikeFold's reaches 16. Fold's CV amt with
127 = 1 would take that away, and it is a change to Fold's law for every patch; left as it is.

**Measured** (check_strike.py, pair_patch: one OscA, one gate, Strike -> Fold beside StrikeFold, Fold 0, CV amt 127,
both Out 110, Decay 96, G1-Emu's bench): with In at 0.177 (an Amplifier at 48, below StrikeFold's hold) the
two are the same words before the strike and in the VCA range (a held Level 30: 0 samples differ); after a strike
191 samples differ in the first 2 ms by up to -40 dB under the peak (the 127/128 top), 1,716 in 2-20 ms up to
-57 dB (the DC blocker remembering it, 30 Hz), and after 20 ms one sample in a few hundred, by 64 of the bench's
words (-84 dB): f's last bits. With the OscA at full level they part where StrikeFold holds the driven wave at 3
and Fold folds on: up to the whole peak (0 dB) for as long as t stays above 0.81, about 0.1 s at Decay 96: in the first 20 ms Strike -> Fold is 12 dB quieter (rms) and its sample-to-sample steps 0.39 of StrikeFold's against its level (the wave folded on past 3 passes 0 where StrikeFold's sat flat at its peak), 20-60 ms 1.7 dB quieter and 1.6x brighter, the same from 60 ms on. That is not a
difference of bits: StrikeFold's hold is part of its law, not of the strike's, and Fold has none. So StrikeFold and
the folders' library stay; Strike is a module beside them. Ways out, each a decision: a hold in Fold (changes Fold
above about Fold 94 with a full oscillator), a Hold switch in Fold, or Strike -> Fold accepted as another sound.

**Decay CV**, which StrikeFold had not: the envelope is multiplied by m = d + u * 4L each sample, held to 1, u = Decay
amt * Decay CV, L = 1 - d. The CV scales the loss by 1 - 4u: a full unipolar CV at Decay amt 127 holds the strike,
half of it doubles the time, a full negative one halves it, and at most m >= d - 4L >= 0.375. Decay's knob writes
two words, d and 4L (build.py, a routine of several words as Hat8's): the DSP has no shift to do and no limit to
keep on u, and with no CV m is d to the bit, so the envelope is StrikeFold's. Measured: the time from a strike
until Env is 0 within 5 samples of the model's in 15,000-44,000 (x1.97 at +1/8, x0.67 at -1/8).

**33 cycles, no stall** (tools/dspstall.py; 39 since the attack, below): StrikeFold's strike, then two chains side by side in a and b (the
envelope's next value; CV * 4 then Level), every word but three constants read in a parallel move of an
instruction that computes; the three fill the places where a move would wait. What it took: the glide's 1/512 is
`mac -s,#$9` (no word, no register; the product by 2^-9 is the same bits as by the word $004000), the envelope in
Y0 written before Level's Y1 is read (Y is a stream too), 4L from the 68k. Without Decay CV it would be about 28.

**The attack (2026-12-16).** A strike set the envelope to 1 in one sample, and so did StrikeFold's: the VCA went
from silence to In's level and Env from 0 to its top between two samples. In Fredrik's patch (a Clock into two
Lucys, their gates into two Strikes, Env into Fold's CV and Symm CV, an OscA through Fold and Strike 1) that was a
click on every strike, 15 one-sample jumps above a quarter of the peak in 5 s. A vactrol's LED lights at once but its
resistance follows in a few ms, and that is why a low-pass gate's strike is percussive without a click. Now the
envelope rises by r a sample from where it is to 1 (0 to 1 in 2 ms) and falls from there as before. One Y word holds
it, its sign the phase: above 0 the attack (S + r; past 1 the extension bit is set, and `neg b ifes` makes it -1, the
top, limited to $800000 when kept), below 0 the fall (S m), 0 at rest; E = |S|. A strike makes S |S| + r, above 0
whatever it was, so a strike during the attack or the fall goes on up from where the envelope is. The phase is chosen
by three conditional instructions on the flags of one `tst`: `add r ifgt.u` (the attack; .u so that the flags then
say whether it passed 1), `neg ifes`, `mpy iflt` (the fall): no branch, one way through. Linear rather than a
vactrol's exponential: for the same rise it starts gentlest, and only its first 0.3 is heard as the VCA opening
(0.6 ms); after that it drives the shaper. Measured on the stall bench: 1 ms left corners at the onset of 5 % of the
peak in the second difference, 2 ms 2-4 %, 3 ms 2 %, and the first 20 ms of a strike within 0.3, 0.6 and 0.8 dB of
the instant strike's, the peak the same: 2 ms, `ATTACK_MS` in both build.py. 39 cycles (m is now computed first, in b
while a finds the strike); StrikeFold 76, 90 with its stalls (86).

**Strike or the LPG**: they overlap as a struck VCA. The LPG is a vactrol: a lowpass and a VCA that close together,
slowly, darker at the end, with a filter Ping rings by itself (99 cycles). Strike is a plain VCA with an exact
exponential fall and no filter, and what it adds is Env, the strike as a control signal for whatever shapes the
sound.

## ChainVCA: a VCA as a link of a chain (2026-12-17, zombieFredrik)

*(A wish in the Nord Modular Facebook group: a sequential switch matrix like WMD's SSM, a VCA matrix, a matrix
mixer. Fredrik: think modular, build it from smaller blocks.)* What the G1 and we already had: Mix1-1A (a chain
link with a knob), Counter8, Bits and Turing (gates by step), Clavia's Gain Control (a VCA) and mixers. What was
missing is one block: a chain link whose level a voltage sets. With it all three wishes are patches, not modules.

frame8's variant 46. Out = Chain + In g, where g glides to t = Offset + 4 CV amt CV, held to 0..1. The 4 makes the
G1's logic high and a full unipolar control signal (both 0.25, `$200000`) open it fully at CV amt 127, so a gate
and an envelope need no mode; a CV below 0 closes it (a test and `clr a iflt`, no branch), the limiter holds it to
1 when it is moved to x1. g moves k of the way to t each sample; Slew's k = 2^-(value / 8) from a table of eight
mantissas shifted by the value's high bits on the 68k (1 at 0, 2^-15.9 at 127, about 0.6 s), 40 by default (a
third of a millisecond: a gate does not click). Audio rate, 17 cycles, no stall: every X word read in a parallel
move, g in Y. 3 X words, 1 Y word; the package grows 540 bytes.

**Checked** (`check_chainvca.py`, patches made by the check): Offset 127 gives In within 0.1 dB (127/128); Offset 0
with no CV silence; a Constant at 127 unipolar opens it (-0.1 dB), at 64 -6.1 dB; a Constant below 0 closes it;
Chain alone passes as it is; In and Chain add; the Keyboard's gate at Slew 0 is full in the first 5 ms, at Slew
127 a hundredth of its level 2 s on. `chainvca-ssm.pch`: a ClkGen steps a Counter8 whose outputs 1-4 open four
links of four OscAs; output 4 resets it too (Counter8 takes a reset at the next clock, so output 5 would leave a
silent step): measured, 262, 330, 392, 523 Hz in turn, no gap. Not on a real G1.

## The random and the frames' variants (2026-12-17, zombieFredrik, issue #24)

The panel's random (Assign + Up/Down, "Random N") left every module of ours that is a frame's variant alone:
`rand1` skipped a type of 128 or more, because `curves.bin` had a bit for types 0-127 only. Nothing else was in
the way. The walk reads a module's type from the instance's `+$0E`, which for a frame's module is the internal
type once its subtype has arrived (a variation stores Fold and TZFM as 128 and 129, `check_panel_frames.py`); the
parameter count and the names and maximums come from that type's entry in the moved table (the frame's count,
the variant's own parameters first, then `-` up to it); and a parameter is set through `setparam`, the OS's
STORE_P and APPLY_P, the same path a variation's recall takes.

- **`curves.bin` is 32 bytes of bits, types 0-255**, then the entries as before. `rand1` lost its two
  instructions and reads the entries at `curves+32`; the scan up the bitmap is the same code.
- **`make_curves.py` reads ours from their own folders** (`modules/<name>/nme-modules.xml`, each under the type
  the OS knows it by, `patch_rom.Module.type`) and only Clavia's `modules.xml` from NME's data. It used to read
  NME's layer file, which is written from those folders but may be stale where NME's data is. A variant's entry
  has its own parameters only, so the frame's padding never moves. Types 0-127 came out the same bits and entries
  as before.
- **What stays put in a variant**: what the stock rules keep (a switch, a mode, Out, In...) and, for ours, what
  sets it up (`MODS_SETUP`), now also what picks the data a module plays (Wave's bank, Speak's phrase, Cartesian's
  path) and what it listens to (KnobCV's knob); Op4's algorithm and Byte's formula move (2026-12-17). So Fold keeps Out and
  Mode, Chip and Slope their mode, Wave its bank, Speak its phrase and loop, Divider and Cartesian their buttons,
  Lucy her steps and loop. `make_curves.py --list` shows every type.
- **Checked in G1-Emu**: `check_panel_frames.py` (randoms 1-3 of `both.pch` move Fold's and TZFM's free
  parameters, never Fold's Out and Mode nor the padding, every value within NME's maximum); random 3 of it and a
  patch file with the same values play the same (RMS 0.0699 both, 8,277 and 8,276 zero crossings, against 0.0706
  and 1,662 untouched); and randoms 1, 2, 3 and 5 of two patches without a variant (SimpleOSC, the Random's) give
  the same variation bytes as before the change. A patch with a variant gets other randoms than before: the
  generator is drawn for its parameters too.
- **Size**: the package 214 bytes more (52,548 in `all+panel`); `panel.m68k` again through `tools/m68kasm.sh`
  (Homebrew's `m68k-elf-as` the same bytes). Rack only, as the panel is.
