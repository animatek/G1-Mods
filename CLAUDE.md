# G1-Mods

Modules of our own inside the **Nord Modular G1**: a modified OS that adds module types the G1
never had (a FlipFlop, an 8Counter, switches of 8...), tested on the emulator before anything
touches a real synth. Working name; if it becomes a product it should not carry "Nord" or
"Clavia", which are trademarks.

**Kept apart from `../G1-Emu` on purpose.** G1-Emu emulates the G1 *as it is*, with Clavia's OS
untouched; this repo changes the OS. Mixing them would blur what the emulator is. G1-Emu is used
here as the test bench (`g1boot`, `G1_RAMDUMP`, the module battery, `os =`), never changed from
here: anything the emulator needs goes into G1-Emu itself, as an emulator feature. If this ever
works well, it can be merged.

## Layout

- `modules/<name>/`: one folder a module, everything it needs (`modules/README.md`);
  `modules/registry.json` gives each its type, for ever.
- `tools/`: `patch_rom.py` builds the modules into the user's ROM, `make_nme_data.py` adds them
  to NME's data, `g1rom.py` is what every module's build uses, `dspasm.py` the DSP assembler.
- `tests/`: the tests across modules (`check_insert.py`, `check_nme_data.py`) and `run_all.py`,
  which runs every module's test as well. `dsp/`: only the experiments' code (`vca_test.asm`).

## Rules

- **Nothing of Clavia's goes into Git**: no ROM, no OS image (original or patched), no DSP code
  copied from the ROM or from the G2 demo. Tools take the user's own ROM and write the result
  into `Roms/` (ignored; README, "Where the builds are"), or the scratchpad. `out/` is only
  the tools' working files.
- **Clavia's code is studied, not copied.** The G2 demo (`/mnt/SPEED/ARCHIVE/G2-Emu`) shows how Clavia wrote a
  module; ours is written new. Notes describe it in words.
- **The emulator first.** A real G1 is only flashed when it all works in G1-Emu, and the ROM's
  MIDI boot mode is known to recover a bad OS. Before touching a real synth, check which device
  NME is connected to.
- NME support for a new module is its folder's `nme-modules.xml` and `nme-theme.xml`;
  `tools/make_nme_data.py --layer ../Nomad2026/data` writes them into NME's layer files
  (`data/mods-modules.xml`, `data/mods-theme.xml`), which NME offers only to a synth whose
  OS says it has them (its IAm says 3.09: `VERSION_MARK` in `tools/g1rom.py`). That layer is in NME's `main` since 2026-10-29
  (merged from `mods-layer-2`).
- Everything in this repo is in **English** (code, notes, changelog, commits), like G1-Emu, so
  a merge stays easy. On GitHub as `animatek/G1-Mods`, public since 2026-10-27.

## Hard rules

Each of these cost a hang, a dead DSP or a measurement that lied. The reason and the evidence are in
the section named after each rule.

**DSP code**
- **Never r0.** The kernel's host commands set r0 (`$BF`) and write `X:(r0)` (`$B5`), and nothing saves
  it: a module that moves r0 sends the 68k's next parameter write somewhere else (NOTES, "A type's seven
  routines, and r0").
- **Control-rate code names no address register but r2-r5** (never r1, r6, r7, any n or m). Clavia's
  sample interrupt saves only x, y, a, b and r2-r5, and its audio code changes r1 in half of all samples;
  Lucy kept a value in r1 and a real Key's DSP died for good. The emulator never shows it. Audio-rate code
  runs inside the interrupt and may use r1. `control_type` in `tools/g1rom.py` refuses the rest (same
  section).
- **r3 and r4 walk every module's X and Y data: leave them exactly past yours.** A wrong tail breaks
  the *next* module, not this one (NOTES, "Type 60: Note Out"). **r2 is the scratch register between
  modules; r5 is not** (NOTES, "The Scope's value through the meters").
- **A `lua` moves r3 at most 15 words** in what `dspasm` emits (the offset is 5 bits, signed: +16 steps
  back); more takes several. X words past 63 cannot be reached by a one-word displacement (same sections,
  and "A third frame...").

**Cycles**
- **A module is charged its dearest way through a sample** (control rate: its dearest tick); the OS's
  budget is 787 of a sample's 864 cycles a DSP, and a patch over it gets no voice. Slow work is cut into
  turns, one a sample (NOTES, "Cheap DSP code").
- **Declare what the chip really spends.** The DSP56300 stalls its pipeline on some instruction pairs,
  which G1-Emu's table leaves out; `tools/dspstall.py` counts them and every module declares that count,
  no margin, as Clavia's code (which has no stalls) does. Reorder against stalls and prove the same words
  out with `tools/dspsame.py` (NOTES, "Pipeline stalls").
- **Moves are free inside an instruction that computes**: read and write `x:(r3)+` and inputs in the
  parallel move of an `add`, `mpy`, `tfr`... A move of its own is 1 cycle, by displacement 2, a `lua` 3,
  a branch 4 whichever way it goes (NOTES, "Cheap DSP code").

**The 68k side**
- **Every host command to a DSP with interrupts off, each waited on until the DSP has taken it.** The
  OS's tick interrupt writes `$C7` to every DSP's CVR without waiting, and on a real Key it replaced ours
  (CHANGELOG 2026-12-14).
- **Take the size the OS defines.** The frames' scan read a slot as a word where the OS sets only its low
  byte; after a quick power cycle the high byte held remains and a real G1 stopped at start (CHANGELOG
  2026-12-13). `G1_REGPOISON` shows this class in the emulator.
- **A knob's law lives on the 68k** (the entry's `+$00` routine; `"law"` in a spec); the DSP only
  multiplies (NOTES, "A type's seven routines, and r0").
- **A frame's subtype is custom value 0.** A subtype the build lacks is the frame itself, silent, and the
  rest of the patch plays; a native type the build lacks is refused (error 5), by Clavia's OS too
  (NOTES, "A frame two blocks wide..."; `tests/check_unknown_type.py`).

**Measuring**
- **Scales:** a semitone is `$8000` and 0 is note 64 (an E); logic high is `$200000`; audio runs at
  96 kHz and control-rate code at 24 kHz, every fourth sample (NOTES, "Type 122", "Type 125", "Type 56"
  and "The Scope's value through the meters").
- **Pitch is the lowest spectral peak,** never only the peak near the expected one: a wrong estimator
  once looked like a broken module.
- **Same input bytes, the synth's own answer.** Before calling a behaviour ours, give both OSes the same
  bytes and read the ACK and pid (or fetch the slot back), never an editor's status line.
- **Tests follow the image's layout,** never a fixed address of an instance or of the RAM.
- **The suite runs with `G1_REGPOISON=a5a5a5a5 G1_HANGCHECK=1`**, and a packed OS needs `G1_BOOTMS` of
  4000 or more.

**The Micro Modular**
- **One DSP**, Out 3/4 summed into 1/2, and a note only over MIDI: the PC port's keyboard message plays
  nothing on it (NOTES, "The Micro Modular").

**Real G1s**
- **Only an image that passed the whole gate in G1-Emu**, flashed from Clavia's 3.03b. Every image that
  goes out is R<n>, counted once by the project, shown at start, and tagged `r<n>`.
- **When a module plays on a real G1, update its `real_g1` the same day**; a new module gets its note
  (not yet played) when it is made.

## Changelog

Every change that goes into the repo gets its line in `CHANGELOG.md`, in the same commit:
newest first, under the date, with who did it, what changes and how it was checked.

In the maintainer's workspace, every change also goes into the global changelog
`/mnt/SPEED/CODE/CHANGELOG.md` (rule in `/mnt/SPEED/CODE/AGENTS.md`, section Global Changelog;
that one is written in Spanish). It is a link to an Obsidian note: edit its target, never
replace it.

**Write entries with `cambios apuntar "<project>" "<what changed, verification, commit>" -a <agent>`**, not by editing the file: it files them under the date and project without rewriting anything or breaking the symlink (`cambios proyectos` lists the names; if the link is already broken, `cambios reparar`). Never `sed -i`, `>` or a whole-file write on it: that is how the symlink broke three times.
