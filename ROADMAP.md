# Roadmap

What is wanted and not done, and what is done but not finished.

## Panel functions: variations, random and undo (phase 3 done, 2026-11-20)

Javier's idea: change the OS's system, not only its modules. On the **patch screen** (Play), with
Assign and the navigator keys (on Shift until 2026-11-21: on the real G1 Shift + A-D, which sets
a slot on or off, was too near; Assign does nothing outside Edit mode):

| Keys | Does |
| --- | --- |
| Assign + Up | The next random of the active slot (a mutation of the patch as it was) |
| Assign + Down | The random before; Random 0 is the patch as it was |
| Shift + Assign | A jump to any random (1-999) |
| Assign + Left, then A-D | Store the active slot's values as variation 1-4 |
| Assign + Right, then A-D | Recall variation 1-4 |

- **Only on the patch screen.** In Edit mode Shift + a navigator key already steps through the
  modules (`../G1-Emu/NOTES.md`, "The panel"); Shift + a slot sets its voices, so the slot after
  Shift + Left/Right is read as a variation only in that mode, and the display says so.
- **A variation is the parameter values and the morph, not the patch's structure** (as the G2's
  eight variations). Kept in the RAM the OS never touches (`$1C57F0`-`$1EFECF`, NOTES.md); lost at
  power-off at first. In the flash, next to the banks, only if the rest is worth it.
- **The random is a mutation, NME's Mutator's rules** (`../Nomad2026/source/model/
  MutationCategories.cpp`, `getMutationCurve`): each value moves a share around where it is, in
  its curve's shape, and the Fixed parameters (modes, switches, KBT, ranges, in/out...) never
  move. On top of those, **whole categories stay out: Mixer, In/Out and Morph**, so no levels or
  outputs jump. The OS does not know names, so a tool builds from NME's `modules.xml` a table of one
  byte a parameter a type (leave alone, or its curve) that goes into the ROM: the rules live in one
  place and the synth and NME mutate alike. To try in the emulator: filter resonance and fast LFO
  rates, maybe out or with a smaller share.
- **NME must hear of every change**, as when a knob is turned on the panel; otherwise the editor
  goes out of step. Found (NOTES.md, "Parameters, from the panel"): the variations, the random and
  the undo all go through it.

Phases, every one in G1-Emu first:

1. Hook Shift + the navigator keys on the patch screen and only write a text on the display.
   **Done** (`system/panel/`, built with `+panel`: `tools/patch_rom.py all+panel ...`; checked by
   `system/panel/check_panel.py`). The text goes when Shift is let go: the OS redraws the line.
2. Store and recall variations (values and morph), with NME in step. **Done**: Shift + Left/Right,
   then A-D; through the OS's own routines, so the DSP and NME follow (NOTES.md, "Parameters, from
   the panel"); a variation of another patch is refused. Checked in G1-Emu: a pitch edited and
   recalled sounds as before, the morph comes back, NME gets every change. Still to see: on a real
   G1; how NME looks while a big patch's changes come in one by one; whether the variations should
   follow a patch saved to the bank.
3. Random and its one-level undo. **Done**: Shift + Up stores the slot as a fifth variation (the
   undo) and mutates it with NME's defaults (one parameter in five, by up to 40 % of its range,
   in its curve's shape); Shift + Down recalls the undo. The rules are `system/panel/curves.bin`,
   made by `make_curves.py` from NME's `modules.xml` with getMutationCurve's rules, the mixers,
   In/Out, Morph and our MIDI modules left out, and in our other modules their switches and
   pattern set-up (`MODS_SETUP`). Differences from NME: the span is cut at the range's ends where
   NME folds back. To fit the
   update's room the package packs some 3 % smaller (`tools/lz.py`, the cheapest parse) and the
   types are registered from a table (`g1rom.register_routine`). Checked in G1-Emu: a big patch
   gets some 25 changes, all in range, the undo brings each back, NME hears of them. Still to
   see: on a real G1; how it sounds on real patches (resonance and fast LFO rates, maybe out or
   with a smaller share); a seed that differs at each power-on.
4. Kept across power-offs. **In G1-Emu, done**: the plugin saves the variations and undos in the
   project and writes them back into RAM when it is opened again (G1-Emu ebc2d40; confirmed by
   Javier in Bitwig, 2026-11-21). On a real G1, the flash next to the banks, if it is worth it.
5. **On the real G1** (2026-11-21, Javier): the variations, random and undo work and are lost at
   power-off, as expected. Changed after it: Assign instead of Shift, and a bolder random (one
   parameter in two, by up to 60 % of its range: NME's default was too discreet); the display
   says "Random 12" after each. Then (Javier's idea) **the randoms as a row of presets**: Random N
   is always the patch as it was before random 1 (the base, kept where the undo was) mutated with
   seed N, so Assign + Up and Down walk them both ways, Random 0 is the patch itself and the undo
   is gone; the same number of the same patch is always the same random, power-off or not.
   Shift + Assign jumps to one by the timer's count, 1-999 (Up goes from 999 to 1), as
   the NM's presets. An edit made on a random is lost at the next
   step (to keep one, a variation). Another patch starts its row again at 0 (the check is by
   structure: the very same modules count as the same patch). Still to see:
   **once the G1 hung at power-on** after playing with it, and booted normally after a couple of
   restarts; not reproduced in G1-Emu, not even with the RAM full of noise at power-on
   (`G1_RAMNOISE`), with this OS, the 14/11 one or Clavia's.

## Euclid: a Euclidean rhythm module (idea, 2026-11-06)

Javier's idea: the G1 has no Euclidean module, and neither do we. A clocked trigger generator:
**Clk** and **Rst** in, **Steps** (1-32), **Hits** and **Rotate** (knobs, morphable), a **Trig** out
and maybe an **Accent** or an inverted out. A step that is a hit passes the clock; the others don't.

- The pattern is Bjorklund's algorithm as Toussaint reads it (*The Euclidean Algorithm Generates
  Traditional Musical Rhythms*, 2005). It is worked out on the 68k only when Steps, Hits or Rotate
  change, into a 32-bit mask; the DSP only reads one bit a clock, as cheap as the 8Counter.
- References: AMB-1 for the M-VAVE FM-1 (`en_euclid()` in `app/dsp/amb.c`, three patterns of 16, 12
  and 7 steps against each other: see `../FM1-Animatek/docs/04-firmwares-existentes.md`), and the
  Euclidean mode Javier remembers in Bitwig's Note Repeat (to check).
- Tried in G1-Emu first, as every module; then the real G1.

## An OS for G1-Emu alone, with more modules

A real G1's flash has room for 393,184 bytes of OS (`NOTES.md`, "The first real G1"), which limits how
many modules go in, and a few modules work only in G1-Emu for now. G1-Emu could run a bigger OS: more
modules than a G1 can hold, and an expanded memory map. That would be a second build, for the emulator
only, with its own file (a whole ROM, which is what G1-Emu boots).

Today the ROM the builder hands out is the same OS as the update image, in a whole ROM for G1-Emu (its
*Settings > ROM > Choose...*). A bigger OS would be a second, different build with its own file.

## Panel designer (phase 1 done 2026-10-30)

`web/designer.html`, linked from the site's sidebar: lay a module's panel out by dragging (255 px wide, rows of 15 px; arrows nudge, Delete removes), with a palette (knob, button, Rnd/Clr, connectors, label, number display, LED row), a properties panel, each of our modules as a template (`web/designer-templates.json`, made by `make_bundle.py`) and the theme XML out to copy or download: send it to Claude or save it as the module's `nme-theme.xml`. It keeps every attribute it does not know, so a template comes back out the same (checked for the 14 modules). Not done: a module from scratch with its connectors and parameters in `nme-modules.xml` (phase 2); lines and decoration, which the theme format does not have (phase 3, a change in NME's theme reader). The preview is boxes at the real size, not NME's drawing. Only our own modules are templates: Clavia's layouts stay out of the repo.

## CCOut (done 2026-10-30)

Type 122, CCOut (the G2's CtrlSend): a CC out of the MIDI OUT, with In, Send, Ctrl, Value and Chan. It shares the main loop's first call with Note Out: `Build.chain_call` chains any number of modules on one call. Tried in G1-Emu (`modules/ctrl-send/check_ctrl_send.py`); **not yet on a real G1**. PCSend (a program change) may follow as a mode of it.

## The Micro Modular

**Not offered publicly** (decided 2026-10-29): the web builder refuses a Micro OS (`MICRO_ENABLED = false` in `web/app.js`) and the README and guides do not mention it, because what a real Micro does with an OS update is unknown. The work below stays, for the emulator and the command line.

**Done, in the emulator, from the command line and in the web builder** (2026-10-29): `tools/patch_rom.py all <Micro updater or 3.03b OS image> out.bin`
puts twelve of the thirteen modules into the Micro's OS, and G1-Emu's Micro model boots it and plays their patches
(`tests/check_micro.py`; NOTES.md, "The Micro Modular"). To try it: G1-Emu's *Settings > Micro OS* takes that image.

Still to do, in order of how much it matters:
- **Someone with a real Micro**, and its updater for the way back, to try the update. Until then it is emulator-only.
- **Note Out on the Micro**: its two hooks in the OS main loop are not where the rack's are.
- **NME's side**: check that a Micro that says 3.09 is offered the modules.
