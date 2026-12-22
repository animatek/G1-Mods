# Porting the G2's modules to the G1

The checklist: every module the G2 has and the G1 does not, plus the G2 versions of modules the
G1 already has when they do more. Updated as modules get ported. How a module is built:
`NOTES.md`; the G1↔G2 equivalences: `../G2-Emu/MODULOS.md`.

**Status:** ✅ done and checked in G1-Emu · 🟡 partly done · ⬜ to do · ✖ not doing.

**Feasible?** What a real G1 allows, which is the limit that matters:

- **Easy**: small code, control rate or a few audio words, no memory beyond a few X words.
- **Medium**: more code (50–150 DSP words), several parameters or lights, or a short buffer.
- **Hard**: needs 68k work beyond a registration (MIDI in or out, voice handling), or no
  reference to study (the demo leaves it out).
- **Emulator only**: needs memory a real G1 does not have. Each G1 DSP is a 56303 with
  **4K words of program and 2K+2K of data, all internal, no external RAM**: at 96 kHz 2K words
  are about 21 ms of audio, shared by every module of the voice. The G2's delays (up to 2.7 s)
  and its reverb do not fit; in G1-Emu the DSPs could be given more memory, but a patch with
  them would never run on hardware.
- **No**: the G1 lacks the hardware (four audio inputs) or it is not a module.

**DSP words** is the size of the module's code in the G2 demo (its parts added, approximate):
a guide to the effort, not code to copy. Our code is written new.

## Where it stands (2026-12-11)

The two limits this list was written under have moved (zombieFredrik, December 2026; `NOTES.md`,
"More than 128 types: escape frames" and the sections after it). What follows them below is kept as
it was written, with a dated note where it no longer holds.

- **Types.** Every free type number is given now (`modules/registry.json`: `free` is empty), and a
  new module no longer needs one. Three of the numbers are **frames** (109, 116 and 119: for 8, 16
  and 40 parameters): a type that holds many modules, each a **variant** with a subtype of its own,
  given for ever as a type is (the patch keeps the frame's type, and the subtype in the module's
  custom value 0). NME shows a variant as a module of its own, with its panel and name: the
  "virtual modules" planned below. 31 modules are variants today. What a frame limits: a variant
  has at most its frame's parameters and its connectors (12 inputs, 10 outputs), and the OS has
  four blocks of 32 subtypes for all the frames together, all four in use (frame8 has two).
- **Room.** The modules no longer have to fit the 14 KB of RAM: the OS goes packed into the flash
  and the modules' data stay there. All 48 modules and the panel functions on Clavia's 3.03b make
  an OS update of 342,872 bytes, of the 393,184 an update has room for. What is tight is the
  modules' 68k side (their parameter routines and tables): it is a package of its own, copied to
  RAM at every start, and with the panel functions it is 64,188 bytes of the 65,536 it has.
- **Nothing to choose.** With room for all of them the builder builds every module, so every G1
  with G1-Mods has the same ones and a patch made on one opens on another. A new module has to
  fit beside all the others: the web builder's bar shows what an update has left, and
  `tests/check_web_bundle.py` that the page builds what the command line builds.
- **A DSP's cycles are what a patch meets first.** A module's load is counted from its code as the
  DSP spends it, and NME's meter shows it: a patch over a DSP's cycles gets no voice at all, and a
  voice has to fit one DSP. The early ports are the heavy ones (Circles 75 % of a DSP, CZ 40, LPG
  37, Swarm 36 on 2026-12-11) and are being cut down, as the Acid filter and Triple were that day
  (from 46 and 79 % to 22.5 and 25.8); each module's page on the site has its share as it is now.

### How many more modules, and in what order (measured 2026-12-11)

The figure to choose the next modules against. Measured on `room` at 36c0d6f, all 48 modules and the
panel functions on Clavia's 3.03b, counted in modules of the mean size (a module's part of the 68k
package: mean 1,225 bytes, median 1,038; the large ones have many parameters: Op4 5,436, Lucy
5,110, the Divider 3,530, the Organ 2,574).

| Step | Package left | Modules more |
| --- | --- | --- |
| 1. `room` as it is | 1,200 of 65,536 | 1 |
| 2. and the shared parameter routines (a module 812 bytes on the mean; the default since 2026-12-14, `G1MODS_PARAMS=own` leaves it out) | 21,024 | about 25 |
| 3. and the border at `$330000` moved (RAM `$1C6000`-`$1DB000` the ceiling; since 2026-12-13 the package at `$326000`, on the Key since R1) | 41,504 | about 50 |

The order agreed (Javier, 2026-12-11), one step at a time: first `room` as it is, merged and
running on a real G1 without the hang at start-up; then the shared routines turned on, once the
whole suite passes with them (its last whole run, 2026-12-08, had 26 modules) and they have run on
a real G1; then the border. The data left in the flash keep up with step 2 as they are (50 KB left,
about forty modules without a bank) and with step 3 once the border has moved. The frames'
subtypes do not run out first (85 of 128 left). The names and descriptors in the flash, and a module
unpacked only when a patch uses it, come after.

## Only eleven types left (2026-10-17; see "Where it stands")

**The G1 has room for 128 module types (0–127), and that cannot grow**: the OS's table has 128
entries and a patch keeps a module's type in 7 bits. Clavia's take 110 of them; G1-Mods uses 6, 41, 42, 55, 56, 101,
120, 121 and 123–126. **Free now: 60, 93, 109, 116, 119, 122** (0 is left out:
it may read as "no module"). Found 2026-10-17, when 127 and 128 were about to be used (127 is the
PolyAreaIn); the same day the Mixer Inv (119, a first test) and the Noise S&H (122, easy to patch
from G1 modules) were taken out to free theirs (in git history). So far fewer G2 modules can come
than this list has, and they have to be chosen:

- **Variants share a type**: a mode button or a knob instead of a module each (the Mux8-1 is the
  G2's Mux8-1 and Sw8-1 at once). Small modules only: every instance loads the DSP code of all
  its modes.
- **Virtual modules in NME** (to do): NME shows each variant as a module of its own, with its
  panel and name, and writes them all as one type with a hidden parameter that fixes the mode.
  One type then gives a family of 4–6 small modules. *(2026-12: done, as the frames' variants. A
  variant loads only its own code into the DSP, so it need not be small there; what it has to
  watch is its 68k side and its cycles: "Where it stands".)*
- **What a G1 module already does well is not ported again.**
- `patch_rom.py` refuses a type not in `FREE_TYPES`.
- **Room for code is the other limit (2026-10-17)**: the package runs from 14 KB of RAM the OS
  never touches; with the Osc String the twelve types take 13,460 bytes, under 900 left. The
  next big module needs more room found first (`NOTES.md`, "Room for code"), or the builder.
- Not doing: widening the type to more bits (the OS's loader, connections, patch and SysEx, and
  NME): a great deal of reverse engineering and patches nothing else could read. At most, a day
  to see whether the OS keeps the type in a whole byte inside. *(2026-12: done another way,
  the frames: the type in a patch stays 7 bits, and a variant gets an internal type from 128 to
  255, in a type table moved to where there is room for them.)*

**The plan agreed with Javier (2026-10-17): a type per family, not per module**, with the virtual
modules of NME. Two families go into types G1-Mods already uses: a type can have the inputs and
outputs of all its variants and each panel shows its own.

| Type | Family |
| --- | --- |
| 101 (Mux8-1) | Switches: Sw1-2, Sw2-1, Sw1-8, Mux1-8, the momentary ones |
| 121 (Mix1-1A) | The G2's mixers with Lin/dB/Exp |
| 6 (Random) | Random: one clocked module does Random A/B (Out, Step, Edge), Rnd Trig (Prob) and Rnd Pattern (Seed, Length); done 2026-10-17 |
| 41 (Bits) | Conversion and logic: BinCounter, ADConv, DAConv in one module with a Mode selector and every connector (no virtual modules needed); done 2026-10-17 |
| 42 (Level) | Level: ModAmt, MinMax, T&H and WindSw in one module with a Mode selector; done 2026-10-17 |
| 55 (Envelope) | Envelopes: one engine, ADDSR in Gate mode, one shot (D, H, AHD) in Trig mode; done 2026-10-17 |
| the other 7 | Big modules, one a type (oscillators, effects): Javier's list of 5–6 by preference, and one or two kept back. Two big ones share a type only if they share most of their code (a Flanger and a Phaser): every instance loads the code of all its modes. The DSP's memory per voice limits a patch more than the types do. |

## Already on the G1-Mods OS

| Module | G1-Mods type | Status | What is missing |
| --- | --- | --- | --- |
| Mixer 1-1 A (Mix1-1A) | 121 | 🟡 | Level, Ch 1 button and chain work (checked). Missing: the Lin / dB / Exp curves (needs a 68k routine of our own; see `NOTES.md`). |
| FlipFlop | 120 | ✅ | D-type and RS-type, Clk, In, Rst, Q and NotQ (`modules/flipflop/flipflop.asm`; `modules/flipflop/check_flipflop.py`). |
| 8Steps (our own, ex 5-Step Seq) | 123 | ✅ | Clk, Rst, Out, eight bipolar knobs, Steps, Start, Reverse and a row of eight step LEDs (`modules/step-seq-5/seq5.asm`, `modules/step-seq-5/check_step_seq_5.py`). |
| Turing Machine (our own) | 124 | ✅ | Clk, CV, 8 gates (bits 0–7), Prob (bipolar, as the original's big knob), Length 1–16, Lock, Scale and 8 LEDs (`modules/turing-machine/turing.asm`, `modules/turing-machine/check_turing_machine.py`). Missing: a Rst, and the expander's mixes (1+2, 2+4, 4+7, 1+2+4+7). |
| Scale Quantizer (our own) | 125 | ✅ | In, Out, Root, Scale (16 by name) and Octave, after JW-Modules' Quantizer (`modules/scale-quantizer/quant.asm`, `modules/scale-quantizer/check_scale_quantizer.py`). Missing: CV inputs for Root and Scale. |
| 8Counter | 126 | ✅ | Clk, Rst (as the G1's sequencers'), eight outputs, one high a step, and eight step LEDs (`modules/counter8/counter8.asm`, `modules/counter8/check_counter8.py`). |
| Mux8-1 (with the Sw8-1) | 101 | ✅ | In 1–8, Ctrl, Out, a Sel knob that Ctrl adds to (8 units a step), eight LEDs (`modules/mux8/mux8.asm`, `modules/mux8/check_mux8.py`). Control rate. |
| Random (the G2's randoms in one) | 6 | ✅ | Clk, Rst, Out, Trig; Seed, Poly, Step, Edge, Prob, Length, Uni/Bi (`modules/random/random.asm`, `modules/random/check_random.py`). Poly checked by Javier by ear (2026-10-17: the voices play different sequences). |
| Bits (BinCounter, ADConv, DAConv) | 41 | ✅ | Clk, Rst, In, B1–B8; Out, Bit 1–8; Mode (Count, A>D, D>A); eight LEDs (`modules/bits/bits.asm`, `modules/bits/check_bits.py`). |
| Level (ModAmt, MinMax, T&H, WindSw) | 42 | ✅ | A, B; Out 1, Out 2; Mode, Amount, Lo, Hi (`modules/level/level.asm`, `modules/level/check_level.py`). Control rate. |
| Envelope (ADDSR, H, D, AHD) | 55 | ✅ | Gate; Env, End; Gate/Trig, Attack, Decay 1, Level 1, Decay 2, Sustain, Release (`modules/envelope/env.asm`, `modules/envelope/check_envelope.py`). Control rate; no time modulation inputs (the Mod AHD's) yet. |
| Note Out (the G2's NoteSend) | 60 | ✅ | A gate and a note to the MIDI OUT (`modules/note-out/`, `check_note_out.py`). Two in one patch hang a real G1 (README, known issue #9). |
| CCOut (the G2's CtrlSend) | 122 | ✅ | A controller change to the MIDI OUT (`modules/ctrl-send/`, `check_ctrl_send.py`). |
| Osc String | 56 | ✅ | Trig, Pitch, Exc; Out; Note, Decay, Damp (`modules/osc-string/string.asm`, `modules/osc-string/check_osc_string.py`). Audio rate. Lowest note about 94 Hz (a 1,024-word line); lower would need the line run at half or a quarter of the rate. Javier played it (2026-10-17): it works. |

### As variants of a frame (zombieFredrik, December 2026)

Modules of our own, not ports of the G2's; each has a page on the site with what every control,
input and output is for. "Type" is the frame's type number and the variant's subtype.

| Module | Type · variant | Rate | Status | What it is |
| --- | --- | --- | --- | --- |
| Fold | 109 (frame8) · 1 | audio | ✅ | A Serge-style wavefolder: Fold, Symm, a CV for each. (`modules/fold/`, `check_fold.py`) |
| TZFM | 109 (frame8) · 2 | audio | ✅ | A sine with linear FM through zero, a slave oscillator, with feedback and hard sync. (`modules/tzfm/`, `check_tzfm.py`) |
| StrikeFold | 109 (frame8) · 3 | audio | ✅ | A wavefolder that is a VCA at the bottom of its range, with a Strike input and a CV on Symm. (`modules/strikefold/`, `check_strikefold.py`) |
| LPG | 109 (frame8) · 4 | audio | ✅ | A vactrol low pass gate after the Buchla 292, with a Ping input. (`modules/lpg/`, `check_lpg.py`) |
| CSaw | 109 (frame8) · 16 | audio | ✅ | The notched saw, after Braids; a slave oscillator. (`modules/csaw/`, `check_csaw.py`) |
| Swarm | 109 (frame8) · 17 | audio | ✅ | Seven saws around one pitch, overdrive and a highpass, after Braids; a slave oscillator. (`modules/swarm/`, `check_swarm.py`) |
| Byte | 109 (frame8) · 18 | audio | ✅ | Bytebeat: a counter and sixteen one-line formulas, eight bits out. (`modules/byte/`, `check_byte.py`) |
| Acid | 109 (frame8) · 19 | audio | ✅ | The TB-303's filter: a four-stage ladder with a highpass in its feedback, after Open303. (`modules/acid/`, `check_acid.py`) |
| CZ | 109 (frame8) · 20 | audio | ✅ | Casio's phase distortion: seven waves, six windows, DCW; a slave oscillator. (`modules/cz/`, `check_cz.py`) |
| Triple | 109 (frame8) · 21 | audio | ✅ | Three oscillators of one shape, the second and third at an interval each; a slave oscillator. (`modules/triple/`, `check_triple.py`) |
| Chip | 109 (frame8) · 22 | audio | ✅ | The NES's, the Game Boy's and the SID's waves in one oscillator; a slave oscillator. (`modules/chip/`, `check_chip.py`) |
| Circles | 109 (frame8) · 23 | audio | ✅ | Sixteen tuned resonators that ring when struck: a modal resonator. (`modules/circles/`, `check_circles.py`) |
| Kick8 | 109 (frame8) · 24 | audio | ✅ | A bass drum after the TR-808's circuit. (`modules/kick8/`, `check_kick8.py`) |
| Snare8 | 109 (frame8) · 25 | audio | ✅ | A snare drum after the TR-808's circuit. (`modules/snare8/`, `check_snare8.py`) |
| Hat8 | 109 (frame8) · 26 | audio | ✅ | A hi-hat after the TR-808's circuit: six squares through a band-pass. (`modules/hat8/`, `check_hat8.py`) |
| Kick9 | 109 (frame8) · 27 | audio | ✅ | A bass drum of the TR-909's kind. (`modules/kick9/`, `check_kick9.py`) |
| Snare9 | 109 (frame8) · 28 | audio | ✅ | A snare drum of the TR-909's kind. (`modules/snare9/`, `check_snare9.py`) |
| Hat9 | 109 (frame8) · 29 | audio | ✅ | A closed and an open hi-hat as two short recordings, played back as pulses. (`modules/hat9/`, `check_hat9.py`) |
| Trio | 109 (frame8) · 30 | audio | ✅ | Three chip oscillators that work on each other: ring, sync and ANDed waves; a slave oscillator. (`modules/trio/`, `check_trio.py`) |
| Rotary | 109 (frame8) · 31 | audio | ✅ | A rotary speaker: a horn and a drum that turn at their own speeds, the horn in stereo. (`modules/rotary/`, `check_rotary.py`) |
| Monk | 109 (frame8) · 32 | audio | ✅ | A voice that sings vowels: three formants and breath; a slave oscillator. (`modules/monk/`, `check_monk.py`) |
| ChipArp | 109 (frame8) · 33 | control | ✅ | The home computers' arpeggio: a chord's notes in turn, faster than a note. (`modules/chiparp/`, `check_chiparp.py`) |
| Source | 109 (frame8) · 34 | control | ✅ | A looping shift register that chance rewrites, with a data input and shaped values. (`modules/source/`, `check_source.py`) |
| Reverb | 109 (frame8) · 35 | audio | ✅ | A large reverb for the common area: four diffusers and a loop of two tanks. (`modules/reverb/`, `check_reverb.py`) |
| Wave | 109 (frame8) · 36 | audio | ✅ | A wavetable oscillator that scans a bank of eight waves; the bank chosen with a knob. (`modules/wave/`, `check_wave.py`) |
| Speak | 109 (frame8) · 37 | audio | ✅ | Speech from LPC frames; a phrase chosen with a knob. (`modules/speak/`, `check_speak.py`) |
| KnobCV | 109 (frame8) · 38 | control | 🟡 prototype | A CV that turns the parameter a panel knob is assigned to. (`modules/knobcv/`, `check_knobcv.py`) |
| Lorenz | 109 (frame8) · 39 | audio | 🟡 new | The Lorenz attractor: three chaotic outputs, from a slow CV to a sound. (`modules/lorenz/`, `check_lorenz.py`) |
| Slope | 109 (frame8) · 40 | control | 🟡 new | A slope generator: a slew, an envelope (Once, Hold) and an LFO (Cycle), with EOR and EOC. (`modules/slope/`, `check_slope.py`) |
| PLL | 109 (frame8) · 41 | audio | 🟡 new | A phase-locked loop: In's pitch out as a master for slave oscillators, Rate and a CV for it, a lock LED. (`modules/pll/`, `check_pll.py`) |
| Follow | 109 (frame8) · 43 | control | 🟡 new | A glide on a master line: slaves on it slide after the master, as long up as down, from at once to a minute, and at 0 a hold; Follow and a CV for it. (`modules/follow/`, `check_follow.py`) |
| DirtySpike | 109 (frame8) · 42 | audio | 🟡 new | A waveshaper: a sine to a spike to a dirty triangle, with Angle moving the spikes along the wave (a moved spike widened as far as the wave moves in a sample: no aliasing), a Drive and CVs. (`modules/dirtyspike/`, `check_dirtyspike.py`) |
| DirtySpkB | 109 (frame8) · 44 | audio | 🟡 new | DirtySpike with a lighter protection for a moved spike (a rounded tip, no widening), 135 cycles against 200, to compare the two. (`modules/dirtyspike-b/`, `check_dirtyspike_b.py`) |
| Strike | 109 (frame8) · 45 | audio | 🟡 new | A VCA struck by a trigger with an Env output for a shaper's CV: StrikeFold's law without its folder, so a strike can drive Fold, DirtySpike, TZFM or anything else. (`modules/strike/`, `check_strike.py`) |
| ChainVCA | 109 (frame8) · 46 | audio | 🟡 new | A VCA as a link of a chain mixer, for VCA mixers, VCA matrices and sequential switch matrices built from small blocks (a wish from the Facebook group). (`modules/chainvca/`, `check_chainvca.py`) |
| Organ | 116 (frame16) · 2 | audio | ✅ | A tonewheel organ's voice: nine drawbars, percussion and a key click. (`modules/organ/`, `check_organ.py`) |
| Divider | 119 (frame40) · 1 | control | ✅ | A rotating clock divider with two rows of sixteen buttons. (`modules/divider/`, `check_divider.py`) |
| Op4 | 119 (frame40) · 2 | audio | ✅ | A voice of four FM operators, eight algorithms, an envelope each. (`modules/op4/`, `check_op4.py`) |
| Cartesian | 119 (frame40) · 4 | control | 🟡 new | A 4 x 4 Cartesian sequencer: two clocks across and down, or sixteen paths (one control, Path). (`modules/cartesian/`, `check_cartesian.py`) |
| Lucy | 116 (frame16) · 3 | control | 🟡 prototype | A clocked lane, as many as you want on one clock: a rate, a shape, swing, a Euclidean pattern, dice and chaos. (`modules/lucy/`, `check_lucy.py`) |

## Modules only the G2 has

### Logic

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| FlipFlop | 9 + latch 17–18 | Easy | ✅ | See above. |
| 8Counter | 34 | Easy | ✅ | Type 126, see above. |
| BinCounter | 36 | Easy | ✅ | Binary counter, several outputs. |
| ADConv | 31 | Easy | ✅ | Level to 8 logic bits. |
| DAConv | 29 | Easy | ✅ | 8 logic bits to a level. |

### Switches and selectors

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Sw1-2, Sw2-1 | 6–7 | Easy | ⬜ | |
| Sw1-2M, Sw2-1M | 6–7 | Easy | ⬜ | Momentary versions. |
| Sw1-8, Sw8-1 | 15–16 | Easy | 🟡 | Sw8-1: in the Mux8-1 (type 101), its Sel knob. Sw1-8 to do. |
| SwOnOffM | 5 | Easy | ⬜ | Momentary on/off. |
| ValSw1-2, ValSw2-1 | 9–12 | Easy | ⬜ | Switched by a control value. |
| Mux1-8, Mux8-1, Mux8-1X | 14–57 | Easy | 🟡 | Mux8-1: type 101. Mux1-8 and the crossfading X to do. |
| WindSw | 11 | Easy | ✅ | Window switch. |
| T&H | 7 | Easy | ✅ | Track and hold. |

### Level

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| MinMax | 7 | Easy | ✅ | |
| ModAmt | 9 | Easy | ✅ | The G2's most used modulation helper. |
| ConstSwT, ConstSwM | ~5 | Easy | ⬜ | Constant with a toggle / momentary switch. |
| Red2Blue, Blue2Red | 2–9 | Easy | ⬜ | Audio-rate ↔ control-rate converters. |

### Mixers

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Mixer 1-1 A | 5–8 | Easy | 🟡 | Type 121, see above. |
| Mixer 1-1 S | ~8 | Easy | ⬜ | Stereo chain mixer: the Mix1-1A in stereo. |
| Mixer 2-1 B, 4-1 C, 4-1 S | 5–11 | Easy | ⬜ | With Lin/dB/Exp and channel buttons; same work as the curves of Mix1-1A. |
| MixStereo | 43 | Easy | ⬜ | Six inputs with pan. |
| MixFader | ~15 | Easy | ⬜ | Eight inputs, fader style. |

### Envelopes

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Envelope H | 14 | Medium | ✅ | Hold only. |
| Envelope D | 15 | Medium | ✅ | Decay only. |
| Envelope ADDSR | ~86 | Medium | ✅ | |
| Envelope Mod AHD | 61 | Medium | 🟡 | AHD with modulation inputs. |

### Oscillators

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Osc Shape A, Osc Shape B | 60–150 | Medium | ⬜ | Waveshaped oscillators. |
| Osc D | ~60 | Medium | ⬜ | |
| Osc Dual | ~120 | Medium | ⬜ | Two oscillators in one. |
| Osc Phase Mod | ~60 | Medium | ⬜ | |
| Noise Osc | ~60 | Medium | ⬜ | Tuned noise. |
| Metallic Noise | 60 | Medium | ⬜ | |
| Driver, Resonator | ~60 | Medium | ⬜ | Physical-model parts. Of our own, not the G2's: Circles, a modal resonator (frame8 · 23). |
| Osc String | 221 + delay | Hard | ✅ | Karplus-Strong: the string is a delay line; 2K words reach down to ~47 Hz, so it fits, but it is the biggest code here. |
| FM Operator, DX Router | 50–130 | Hard | ⬜ | The demo blocks and leaves them out: no reference until the G2 firmware is read. Of our own, not the G2's: Op4, a whole voice of four operators (frame40 · 2). |

### Filters and EQ

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Eq 3-band | ~50 | Medium | ⬜ | |
| WahWah | 34 | Medium | ⬜ | |
| Phase Filter | ~135 | Medium | ⬜ | |
| Comb Filter | 121 + buffer | Medium | ⬜ | Needs a short delay: fits down to ~47 Hz. |

### Effects

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Flanger | ~57 | Medium | ⬜ | A few ms of delay: fits. |
| FreqShift | ~126 | Medium | ⬜ | Bode shifter, no long memory. |
| PShift | ~150 + buffer | Hard | ⬜ | Needs tens of ms; at the limit of 2K words. |
| Scratch | ~80 + buffer | Hard | ⬜ | |
| Reverb | 387 + long buffers | Emulator only | ⬜ | The G2's long reverb needs far more memory than a G1 DSP has. A reverb of our own does fit: Reverb (frame8 · 35), see "New modules of our own". |

### Delays

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| DlyShiftReg | 40 | Easy | ⬜ | Eight clocked steps: memory of 8 words. |
| Delay Clock | 47 | Medium | ⬜ | Clocked delay. |
| Delay Single A/B, Dual, Quad, Eight, Stereo, Delay A/B | 25–82 | Emulator only (long) · Medium (short) | ⬜ | On a G1, up to ~20 ms shared by the voice: chorus/comb lengths, not echoes. Full length only in G1-Emu with more memory. |

### Sequencers, notes, random, LFO

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Sequencer Values | ~72 | Medium | ⬜ | Many parameters; the step LED is now understood (see the comparison below). |
| Sequencer Controlled | ~72 | Medium | ⬜ | |
| Zero Crossing Counter | ~23 | Medium | ⬜ | |
| Pitch Tracker | ~25 | Medium | ⬜ | |
| Rnd Clock B | ~100 | Medium | ⬜ | Random clock with "character". |
| LFO Shp A | 200 | Medium | ⬜ | LFO with shape modulation. |
| Saturate | 43 | Easy | ⬜ | |

### Sequencers: G1 and G2 compared

| | G1 (NoteSeqA/B, EventSeq, CtrlSeq) | G2 (Sequencer Note, Event, Values, Level, Controlled) |
| --- | --- | --- |
| Steps | 16 | 16 |
| A gate row per step | EventSeq only (two gate rows) | every one: a value and a gate per step |
| Chaining | a `link` output | Chain inputs and outputs: modules in series make 32, 48… steps |
| Play mode | loop | loop or Cycle (one pass) |
| Step chosen by a voltage | no | Sequencer Controlled: a control input picks the step |
| Buttons | Record/Pause (NoteSeqA) | Clr and Rnd (clear, randomise), Polarity |

All of it is feasible with what is known (parameters written to X per index, the step LED as a
`led-array`: see `NOTES.md`, "How a module's lights reach the editor"). Medium, because of the
number of parameters (16 values + 16 gates + the rest) and the panels. Clr and Rnd can be done in
the editor (NME writes the parameters), with nothing in the OS.

### MIDI

| Module | DSP words | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| CtrlSend, PCSend, NoteSend | 20–26 | Hard | CCOut ✅ (122, the G2's CtrlSend), NoteSend ✅ (Note Out, 60), PCSend ⬜ | The DSP part is small; the 68k must read it and send MIDI. Also needs the MIDI OUT path that G1-Emu does not have yet. |
| CtrlRcv, NoteRcv | 4–5 | Hard | ⬜ | The 68k must route incoming MIDI into the module. |
| Automate | 1 | Hard | ⬜ | |

### Not doing

| Module | Why |
| --- | --- |
| 4 Inputs | The G1 has two audio inputs (its AudioIn is the G2's 2 Inputs). |
| Sampler | Not Clavia's: G2-Edit's own module. |
| Device, Name Bar, Status | Not sound modules. |

## New modules of our own (neither the G1 nor the G2 has them)

Ideas built from what is known now. Same scale of feasibility.

| Module | What it does | Feasible | Status | Notes |
| --- | --- | --- | --- | --- |
| Noise S&H | Sample and hold with its own noise: on Trig's rising edge it holds a random value; outputs **Out** and **Inv** (the same value negated, for mirrored melodies). | Easy | ✖ (was type 122, taken out 2026-10-17: easy to patch from G1 modules) | A shift-register noise in a few DSP words, its state per voice in X, so each voice of a poly patch draws its own. One logic input, two outputs. |
| 5-step sequencer | Clk, Rst, one control output and **five bipolar knobs** (−64…+63), after Buchla's 5-stage sequencers (with knobs instead of sliders). | Easy–Medium | ✅ (type 123) | Five parameters written to X by the type's own `+$04` (the same routine as the FlipFlop's Type, per parameter). Step LEDs: understood now, from the CtrlSeq (`NOTES.md`, "How a module's lights reach the editor"): a value routine registered with `$1169BA` that reads the step from X. Worth checking which extras Buchla's had (a pulse out per step, an input that picks the step), cheap to add. |
| Turing Machine | After Music Thing Modular's: a looping shift register whose bits may flip at random. Clk (and Rst); outputs **CV** (the low 8 bits as a level) and **Gate** (bit 0); a **probability** knob (locked at one end, random in the middle, locked and inverted, twice as long, at the other), a **Lock** button as a shortcut, and a **length** (2–16 steps); **8 LEDs**, one per bit. | Easy–Medium | 🟡 (type 124) | Cheap for the DSP: the register fits in one word (24 bits) and a clock costs ~20 instructions; the coin toss reuses the Noise S&H's noise. Its 8 LEDs are the hard part: the G1's OS keeps **one plain LED per module** (`NOTES.md`, "Plain LEDs"). Options: the meter list (a `led-array` 0–255 showing the register, drawn by NME as 8 LEDs), which also gives the FlipFlop a NotQ LED. Idea from Javier, 2026-10-16. |
| Scale Quantizer | After JW-Modules' Quantizer (Javier, 2026-10-17): a pitch to the nearest note of a scale picked by name on a root, easier than the G1's KeyQuant and its twelve buttons. | Easy | ✅ (type 125) | A 12-word table per scale, written by the Scale routine; the mod 12 by a multiply. |
| Scope | Shows a signal's waveform in the editor. | Hard (real G1) · Medium (G1-Emu) | ⬜ | The DSP can capture a block of samples into X; getting it to the editor is the hard part: the OS sends module values a few times a second and 7 bits at a time (`Meters`), far too little for a waveform, so a real G1 would need a new SysEx message from the 68k. In G1-Emu the emulator can read the DSP's memory itself and send it to NME over the direct link. Javier's idea, 2026-10-16. |
| Small reverb | A short room or plate: a few combs and allpasses, run at a lower rate (24 kHz) to stretch the memory. | Hard | ✅ built another way: Reverb (frame8 · 35), four diffusers and a loop of two tanks, in the common area | At 24 kHz the 4K data words of one DSP make ~170 ms of delay line, enough for a small Schroeder-type reverb, but it takes nearly all of that DSP's memory, so a patch with it gets fewer voices. Not the G2's long hall. The G1 patches that already make a reverb from many short Delays prove short networks work. |

The modules that came as a frame's variants in December 2026 (oscillators, filters, drums, the
reverb, the clocks and patterns) are in the table "As variants of a frame" above.

## G2 versions of modules the G1 has, that do more

| G2 module | G1 module | What the G2's adds | Feasible | Status |
| --- | --- | --- | --- | --- |
| Random A | RndStepGen | Mono/Poly, rate range, Step and Edge amounts | Medium | ✅ in the Random (type 6) |
| Random B | RandomGen | Poly, rate range, KBT, Step, Edge | Medium | ✅ in the Random (type 6) |
| Rnd Clock A | ClkRndGen | Seed (repeatable sequences), Poly, Step, reset | Medium | ⬜ (the Random, clocked by a ClkRndGen, covers most of it) |
| Rnd Trig | RndPulsGen | Clocked, Seed, probability | Medium | ✅ in the Random (type 6) |
| Rnd Pattern | PatternGen | Pattern A/B, Step/Prob, loop length | Medium | ✅ in the Random (type 6) |
| Mixers (all) | Mixer (3), Mixer (8) | Lin / dB / Exp curves, channel buttons, chain | Easy once the curves are done | 🟡 (Mix1-1A) |
| FlipFlop | — | (see above) | Easy | ✅ |
| Envelopes | ADSR, AHD… | Shapes per segment, more modulation | Medium | ⬜ |

## Order proposed

1. **Finish what is half done:** the Lin/dB/Exp curves
   (with a 68k assembler, `vasm`): that unlocks every G2 mixer.
2. **The easy batch:** 8Counter, switches and muxes, MinMax, ModAmt, T&H, Saturate,
   DlyShiftReg. Mostly logic and control rate.
3. **The randoms**, G2 versions (Seed, Poly, Edge): new modules beside the G1's.
4. **Medium audio:** Flanger, Comb Filter, WahWah, Eq 3-band, the new oscillators.
5. Later, if ever: MIDI modules (68k work), PShift and Scratch, and the long delays and the
   reverb as G1-Emu-only.

## Next: opening it up (agreed with Javier, 2026-10-17)

After the first post, people want to use it and add modules (Cristiano Silva works on Micro Modular
mods in an emulator of his own). Before it grows, in this order:

1. ✅ **One folder per module** (2026-10-18; `modules/README.md`): `modules/<name>/` holds its
   `module.json`, its `build.py`, its DSP code, NME's entries and its test with its patches;
   `tools/g1rom.py` is what every build uses and `patch_rom.py` the builder that reads the
   folders. Adding a module = adding a folder. The ROMs and NME's data came out byte for byte
   the same.
2. ✅ **A registry of type numbers** (`modules/registry.json`): each accepted module keeps its
   type for ever, so a patch opens on any build that has that module. Only six are left (60, 93,
   109, 116, 119, 122): the registry is where it is decided which modules get one. *(2026-12:
   none is left; a new module asks the registry for a subtype in a frame.)*
3. **Publish G1-Mods on GitHub**, public, GPLv3 like G1-Emu: README (no ROM or OS given, it builds
   from yours, the notices below), CONTRIBUTING (the module folder in your own repo, the tests,
   nothing of Clavia's). Before: check the whole history for anything of Clavia's. Ask Javier
   before publishing.
4. **The builder** (see "The builder and the catalogue" below): pick your OS, tick modules, get
   the ROM *(2026-12-11, a proposal: no ticks, the builder builds every module; "Where it
   stands")*; with it NME telling the modified OS apart. NME's side is ready (2026-10-18, branch
   `mods-layer`, local): the modules in a layer of their own (`data/mods-modules.xml`), offered
   only to a synth whose OS has them (per synth: a Clavia OS can sit next to a modified one),
   their widths from data. The builder marks the OS: its IAm says 3.09 instead of 3.03, which
   NME reads on connecting (NOTES.md, "The mark"). It replaces the old `g1-mods` branch and
   goes into `main` when G1-Mods is published (NME is public).

Real hardware only after this, once the ROM's MIDI boot mode is known to recover a bad OS.

## Before publishing (agreed with Javier, 2026-10-26)

All 13 modules play on one real G1. What is left before G1-Mods goes public, in order:

1. **G1-Emu starts with noise in its RAM** (an option, in G1-Emu itself): Note Out's hang came
   from power-on garbage G1-Emu never had. Then every module's test runs with it.
2. **NME's OS update refuses images over 393,184 bytes** (`OsUpdate::kMaxImageBytes` is still
   `$70000 - $24`): an update erases sectors 0-5 only, and a longer image fails with a Write
   Error once sector 6 holds anything. Then the mods layer (`mods-layer-2`) into NME's main.
3. **The install guide** (`docs/INSTALL.md`, done) and a `CONTRIBUTING.md` (a module in its
   author's repo, its tests, nothing of Clavia's).
4. **A private beta**: two or three owners of a real G1 install a build and go back.
   *(2026-12-11: the modules of December have played on a second real G1, a Nord Modular Key,
   but for Op4, Lucy and KnobCV, which came after the last build put on it; the Acid filter and
   Triple played there as they were before they were rewritten for cycles on 2026-12-11. That
   Key hangs at some of its starts with the build that has every module and the panel
   functions; the cause is not found yet.)*
5. **Publish together**: this repo public (a last look through the history for Clavia's code),
   NME's release with the layer, and the builder page on GitHub Pages under a subdomain of
   animatek.net. Patreon's post first, then NME's tag (it tells every user).
6. A video; then **Modwerk** (`repeat98/modwerk`): propose the G1 as a machine, with all this
   working. Any message goes to Javier as a draft first.
7. **The 3.03b**: an owner without the 3.03 ROM has Clavia's 3.03b updater; the modules on the
   3.03b's addresses, and the builder reading the OS out of that updater.

## The builder and the catalogue (agreed with Javier, 2026-10-17)

The model is Modwerk (modwerk.app, see `../Digitakt-Mods/NOTES.md`): a web catalogue of modules
and a builder that runs **in the user's browser, from the user's own OS file**. The site never
holds anything of Clavia's, and a built OS never leaves the user's computer.

**Optional, but in the main programs:**

- **G1-Emu does not change**: a modified OS is just another OS file (`os =`). At most a picker in
  Settings ("Clavia's OS / an OS with mods..."). Who never touches it has the G1 as it is.
- **NME, one program**: the mods modules' data in `main`, shown only when the connected OS says it
  has them. The builder writes a signature and the list of its modules (with their types) into
  the OS; NME reads it when it connects. With Clavia's OS, NME is exactly today's. A patch that
  uses a module the OS lacks is not sent: NME says which one is missing.

**One builder, written once:**

- Modules are **data packages**: a folder with a `module.json` (fixed type number, size,
  parameters, author, licence, repo, version), its assembled DSP and 68k code, NME's data, and a
  test. Nothing of Clavia's in it.
- **A small C++ core** does what `patch_rom.py` does: checks the user's OS is a supported version
  (by hash), places the packages, fixes the checksums, refuses a build over the room for code or
  the free types. Compiled to WebAssembly for the site, linked into NME for an offline "Mods"
  window. `patch_rom.py` stays as the reference: both must give the same image, byte for byte.
- **The site is static** (Vercel or GitHub Pages): a page per module (what it does, an audio
  example, a capture of its NME panel), ticks with a bar filling as room is spent, and a build
  button. No server: nothing is uploaded. *(2026-12-11, a proposal: a list in place of the ticks,
  and the bar shows the OS update against an update's room.)*

**What makes the G1 different from Modwerk's machines** *(as it was before the frames and the
packed OS; now neither is the first limit, a DSP's cycles are)*: the limit is the types, not the code
(about 14 types in all against the Digitakt's 128 KB of room), so the catalogue grows by
families (one type, several virtual panels in NME), and the type registry (step 2 above) is the
heart of it: a number given is given for ever. CI cannot hold the OS, so on GitHub only the
packages' format and their build are checked; booting in G1-Emu and the module battery are run
locally by a maintainer.

### Who is responsible for what

We make the tool. We are not responsible for anyone's G1, nor for the modules others write.

- **Tested only on the emulator.** Until it says otherwise, every page, the README and the build
  button say so: nothing has been tried on a real G1, a build may not work on one, and it may
  leave it unusable (bricked). Recovery is not guaranteed.
- **Each owner is responsible for their own G1.** The build button stays disabled until the user
  ticks that they have read the risks. No support for real hardware: issues are for bugs in the
  tool and the modules, with no promise of an answer or a fix.
- **Community modules live in their authors' own repos, not in ours.** Each author owns their
  module, its licence and its support. We link to a module only after trying it in G1-Emu and
  finding it right (or asking for fixes); a linked module is pinned to a reviewed version (a tag
  or a commit), so a later change in the author's repo does not reach users until it is reviewed
  again. Linking it is not a guarantee: the module page names its author and says it is a
  community module. Our own modules stay in this repo, as the reference.
- **Type numbers stay ours**: an author asks for one when the module is linked; the registry here
  is the only place they are given.
- **Per module, "Works for me" and "Report an issue"** (as Modwerk's page), each report saying the
  build, the OS version and whether it was G1-Emu or a real G1, so a hardware report is never
  mistaken for an emulator one.
- **Licences**: the tool GPLv3, as G1-Emu. A linked module must have an open licence that allows
  it to be built into a user's OS (GPL-compatible), with its file in its repo; a licences page
  lists each one, as Modwerk's `THIRD_PARTY_NOTICES`. No rights to Clavia's firmware or
  trademarks are given.
- **Open and free, for good** (Javier, 2026-10-17): everything about the mods is open source and
  as collaborative as possible. No module, build or early access is ever exclusive to Patreon or
  paid: Patreon only supports Javier's work, for whoever wants to. It stands on Gearmulator (G1-Emu
  and its DSP56300 core come from it), so Gearmulator is credited on the site, the README and the
  licences page.

**The notices** (drafts of 2026-10-17, for the site, the README and the builder; in English like the
rest. What the site says now is in `web/index.html`: it has been on real G1s since, and with one
set of modules for everybody it is patches that are shared, not a list of modules):

- *Independence:* "An independent, unofficial project. Not affiliated with, endorsed by or
  supported by Clavia."
- *Hardware:* "Tested only in the G1-Emu emulator. It has never been tried on a real Nord Modular
  G1. A modified OS may not work on real hardware, may lose your patches and may leave your synth
  unusable. Recovery is not guaranteed. You use it entirely at your own risk; you are solely
  responsible for your instrument."
- *No support:* "Provided as is, without warranty of any kind (GPLv3, sections 15 and 16). We do
  not offer support for real hardware."
- *Community modules:* "Community modules are written and maintained by their authors, in their
  own repositories. We link to them after a review in the emulator, which is not a guarantee.
  Report problems to the module's author."
- *Firmware:* "Do not upload, share or redistribute OS images, original or built: they contain
  Clavia's copyrighted firmware. Share your list of modules instead."

## Ideas, not started

- **Asked for after the first post (2026-10-17, Facebook and Patreon)**, to weigh, not promised:
  a sequential switch matrix (WMD SSM), a VCA or matrix mixer, an LFO synced to the DAW (MIDI
  clock; *2026-12: Lucy follows a ClkGen, and so a MIDI clock*), a control sequencer, 8-1/1-8 switches (planned: type 101 and NME panels), the Event
  Seq sending to MIDI out and its Random button triggerable from a patch. An oscilloscope in NME
  (Cristiano Silva, who works on mods for the Micro Modular in an emulator of his own).

- **The Osc String, as the G2's** (Javier, 2026-10-17, from a picture of it): the G2's has no
  pluck of its own (it sounds only from what its audio input brings), a Pitch knob in semitones and
  cents and a KBT button. Ours was written from the textbook Karplus-Strong, not from the G2's
  code, and Javier likes it as it is: add a Cent knob and KBT on/off to it, keeping Trig and Exc.

- **An OS builder: pick your modules** *(built; since 2026-12 there is room for every module, so
  the proposal is that it builds them all)* (Javier, 2026-10-17, as Eurorack firmwares that let you
  choose which apps fit): a library of every G1-Mods module, a window where the user ticks the
  ones they want with a bar filling as the room for code (and the types) is spent, and a button
  that builds their OS from their own OS file. Rules so patches stay portable: each module keeps
  its type number for ever (the library no larger than the free types), and the build tells NME
  which modules it has. The patcher already builds from a list (`EXPERIMENTS`), and while a module
  is being made it is built alone, so the room limit does not stop development. Home: NME (it
  knows the modules and has a window), or a small tool of its own. Removing Clavia modules to free
  their code's RAM is possible but breaks old patches: not first.
- **All the G1's modules swapped for the G2's** (Javier, 2026-10-17, as a thought): not
  recommended. Every G1 patch (his and the community's 34,000) would stop loading, each G2 module
  is written new here, and most of the G2's are the G1's own (`../G2-Emu/MODULOS.md`). At most,
  later, the builder could let a user leave out a few heavy Clavia modules for room, warned.

- **From Javier's first tries (2026-10-17), to check**: the Random into a filter's modulation
  seemed to move it little (its Out is ±64 units, bipolar, as a G1 LFO's; check Step and Edge
  there), and the notes through a Scale Quantizer and a S&H sounded odd at times. A **Uni/Bi
  button** on the Random (done 2026-10-17). Uni↔Bi conversion itself is the G1's InvLevShift, no new type.
- **One NME, one G1-Emu** (Javier, 2026-10-17): NME asks the synth which OS it runs and shows the
  mods modules only with the modified one (the `g1-mods` branch merged into `main`); G1-Emu is
  already the same emulator, the modified OS is only another ROM, so no fork of it. The patcher
  stays here (it needs the user's own OS and never ships Clavia's).
- **The mods categories in NME's module bar** (Javier): not a tab beside each family but under
  it (a second row), or the same tab in another colour.

- **G2 patches on a G1** (Javier, 2026-10-16): not loaded as they are (another file format and
  171 module types), but converted, in NME, for a patch whose every module has a counterpart on
  the G1 or in G1-Mods; one with a module never ported, or too big for the G1's DSPs, would not
  convert. Possible only once most of the G2's modules are here, so after the batches above.
- **A Mutator inside the synth** (Javier, 2026-10-17): interpolating between patch variations on
  the G1 itself. Most of it needs no OS change: the G1's morph already interpolates in the synth,
  so NME's Mutator could write a child as morph ranges and a knob or CC sweeps parent to child.
  Generating variations on the synth (68k code of our own, the front panel's menus) is far more
  work and risk.
