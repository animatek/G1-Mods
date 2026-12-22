# G1-Mods

New module types for the **Nord Modular G1**, inside the synth itself: a modified OS that adds
modules the G1 never had (a FlipFlop, a Turing Machine, a plucked string...), with their panels
in [Animatek NME](https://github.com/animatek/Animatek-NME), the editor. Each is written new,
tested in [G1-Emu](https://github.com/animatek/G1-Emu), the G1 emulator, and kept here in a
folder of its own.

> **An independent, unofficial project.** Not affiliated with, endorsed by or supported by
> Clavia. "Nord" and "Nord Modular" are Clavia's trademarks, named here only to say which
> instrument this is for.

> **Experimental on a real G1.** On one real Nord Modular G1 (2026-10-26), all 13 modules have played
> in one build. An earlier build hung at power-on and Clavia's OS had to be sent again (that
> worked). An OS update has room for every module so far (packed); every module is tested in the G1-Emu emulator. A modified OS may lose your patches and may leave your synth
> unusable. Recovery is not guaranteed. You use it entirely at your own risk; you are solely
> responsible for your instrument.

**Status: a work in progress.** Fourteen module types play in G1-Emu. On a real
G1, all 13 in one build have played (2026-10-26)
(`NOTES.md`, "The first real G1"), and one real G1 runs every module on Clavia's 3.03b (since 2026-11-14) and the
panel functions (since 2026-11-21). Known issues are below. NME (0.25 or later) installs an OS into a G1 (its
*Device > Update Synth OS*), and the web builder is live at
<https://animatek.github.io/G1-Mods/> (`web/`).

## How it works

The G1's OS knows each module by a **type number**, and there are only 128 of them: Clavia used
almost all. G1-Mods takes the free numbers (and a few Clavia never finished), and for each one
adds to the OS what a module needs: its registration, its parameters and lights, and its
DSP56300 code, ours. The OS then runs our modules as it runs Clavia's.

Nothing here contains Clavia's firmware. The tools take **your own OS file**, add the modules to
it on your computer, and write the result outside the repo. A built OS says **version 3.09** when
an editor asks (instead of Clavia's 3.03), so NME knows that synth has the new modules and offers
them only to it; next to it, a G1 with Clavia's OS works as always. Clavia's own editor still
connects to a 3.09.

## The modules

| Type | Module | What it does |
| --- | --- | --- |
| 120 | FlipFlop | D-type and RS-type flip-flop: Clk, In, Rst, Q and NotQ. |
| 121 | Mix1-1A | One-input chain mixer, as the G2's (its Lin/dB/Exp curves still missing). |
| 123 | 8Steps | Address sequencer, after Bogaudio's ADDR-SEQ: eight bipolar knobs, Steps, Start, Reverse, step LEDs. It was the 5-Step Seq. |
| 124 | Turing Machine | A looping random shift register: CV, eight gates, Prob, Length 1–16, Lock, Scale, LEDs. |
| 125 | Scale Quantizer | A pitch to the nearest note of one of 16 scales, with Root and Octave. |
| 126 | 8Counter | Eight outputs, one high a step, with Rst and LEDs. |
| 101 | Mux8-1 | Eight to one selector, by a knob and a level (the G2's Sw8-1 inside). |
| 6 | Random | The G2's randoms in one: Seed, Poly, Step, Edge, Prob, Length, Uni/Bi. |
| 41 | Bits | Binary counter, analogue to digital and digital to analogue. |
| 42 | Level | ModAmt, MinMax, Track and Hold, Window. |
| 55 | Envelope | ADDSR, or one shot (D, H, AHD). |
| 56 | Osc String | A plucked string (Karplus-Strong), the first audio-rate module. |
| 60 | Note Out | A gate and a note out of the G1's MIDI OUT, as the G2's NoteSend: Chan, Vel, Mute, Gate thru. |
| 122 | CCOut | A control change out of the G1's MIDI OUT, as the G2's CtrlSend: Ctrl, Value, Chan, In and Send. |
| 109 | Frame8 | An escape frame: one type number that holds many modules, chosen by a subtype (NOTES.md, "More than 128 types"). Its variants: |
| 109 / 1 | Fold | A wavefolder, Serge-style: In, a CV for the fold and one for Symm; Fold, Symm (a whole turn of the fold), CV amt, Out, Mode and Symm amt. |
| 109 / 2 | TZFM | A through-zero FM sine, a slave oscillator: Master, FM, a CV and Sync (hard) in; Pitch, Fine, Index, CV amt, Feedback. |
| 109 / 3 | StrikeFold | A wavefolder with a VCA below its folds, a saturating top and a Strike input, after the DPO's Fold; a CV on Symm (a whole turn of the fold, both ways), the DPO's Angle as far as an offset gets it. |
| 109 / 4 | LPG | A vactrol low pass gate after the Buchla 292, with a Ping input that strikes it. |
| 109 / 16 | CSaw | A sawtooth with a notch after each wrap and an overdrive, after Braids' CSAW; a slave oscillator. |
| 109 / 17 | Swarm | Seven detuned sawtooths, an overdrive and a highpass that follows the note, after Braids' SAW SWARM; a slave oscillator. |
| 109 / 18 | Byte | Bytebeat: a counter and sixteen one-line formulas, eight bits out; Master sets the tempo. |
| 109 / 19 | Acid | The TB-303's filter after Open303: a four-stage ladder with the 303's resonance; Cutoff, Reso, KBT, Drive. |
| 109 / 20 | CZ | Casio's phase distortion after the uPD933: seven waves, two taking turns, six windows, DCW; a slave oscillator. |
| 109 / 21 | Triple | Three oscillators of one shape (saw, square, triangle, sine), two of them at an interval each, after Braids' TRIPLE models; a slave oscillator. |
| 109 / 22 | Chip | A chip tune oscillator in eight modes: the NES's and Game Boy's pulse, wave, noise and triangle, the SID's PWM, combined waves and noise; a slave oscillator. |
| 109 / 23 | Circles | A modal resonator of 16 partials, string to bell, struck through its In; Pitch, Structure, Brightness, Damping, Position. |
| 109 / 24 | Kick8 | A bass drum after the TR-808's circuit, from Plaits' model: Trig; Tune, Decay, Tone, Punch, Bend, Accent, Level. |
| 109 / 25 | Snare8 | A snare drum after the TR-808's circuit, from Plaits' model: Trig, Accent, Pitch; Tune, Decay, Tone, Snappy, Accent, Level. |
| 109 / 26 | Hat8 | A hi-hat after the TR-808's circuit, from Plaits' model: Trig, Accent, Open; Tune, Decay, Tone, Noise, Accent, Level. |
| 109 / 27 | Kick9 | A bass drum of the TR-909's kind, from Plaits' synthetic bass drum: Trig, Accent, Pitch; Tune, Decay, Tone, Punch, Bend, Dirt, Accent, Level. |
| 109 / 28 | Snare9 | A snare drum of the TR-909's kind, from Plaits' synthetic snare drum: Trig, Accent, Pitch; Tune, Decay, Snappy, Punch, Accent, Level. |
| 109 / 29 | Hat9 | A closed and an open hi-hat as three-bit samples in the module's own (Y) data, played as pulses: Trig, Accent, Open; Tune, Decay, Open, Bright, Accent, Level. |
| 109 / 30 | Trio | Three chip oscillators that work on each other, after Felucca-Engines' TRIO: 16 sets of waves with ring, sync and ANDed waves. Master, PW; Wave, Int2, Int3, Detune, PW, Pitch, Fine, Level. |
| 109 / 31 | Rotary | A rotary speaker: a horn and a drum split at 800 Hz, each with its turning's pitch swing and tremolo, the horn in stereo; made for the Organ. Fast, In; Speed, Rate, Accel, Doppler, Tremolo, Horn, Drum. |
| 109 / 32 | Monk | A voice that sings vowels, after MonkSynth: three formants rung at every period of the note, and a breath that follows the vowel. Master, Vowel; Vowel, Vowel CV, Head, Breath, Pitch, Fine, Level. |
| 109 / 33 | ChipArp | The home computers' arpeggio, control rate: a chord's notes in turn, faster than a note is played. Clk, Rst, two note CVs; Pitch, Trig; Rate, Steps, four notes, Oct; four LEDs. |
| 109 / 34 | Source | A looping shift register that chance rewrites, with the values' spread and bias shaped and a data input (a Turing Machine, a Source of Uncertainty, a Rungler), control rate. Clk, Rst, Data, Prob CV, Bias CV; X1, X2, Smooth, Gate; Prob, Length, Spread, Bias, Slew, Mode, Bits; eight LEDs. |
| 119 / 1 | Divider | A rotating clock divider with two rows of sixteen buttons, control rate: a button marks a division, a row's gate is any marked division firing, Rot turns the divisions under the buttons within Span. Clk, Rst, two rotation CVs; A, B, Logic (six kinds), Val; three LEDs. |
| 116 / 2 | Organ | A tonewheel organ's voice after Felucca-Engines' WHEEL: nine sine partials at the drawbars' footages, a percussion and a key click. Master, Gate; nine drawbars, Perc, Click, Pitch, Fine, Level. |
| 119 / 2 | Op4 | A voice of four operators, frequency modulation as the keyboards of the eighties made it: four sines that move each other's phase, wired by one of eight algorithms, each with a ratio, a level and an envelope of its own; 48,000 times a second, four voices a DSP. Master, Gate, Vel, Bright and an input into each operator's phase; Out and operator 3 alone; nine knobs an operator, Algorithm, Feedback, Bright, Level. |
| 119 / 4 | Cartesian | A Cartesian sequencer, control rate: a grid of four by four values walked by two clocks, chosen by one control, Path: XY (Clk X along a row, Clk Y down a column) or one of sixteen paths (rows, columns, spirals, diagonals, scrambles) with Clk Y choosing the next path; a switch on each cell skips it, or makes it a rest (Off: Skip, Wait). Clk X, Clk Y, Rst; Out, Gate, X, Y; sixteen values and switches, Path, Range, Off; a light by each cell. |
| 116 / 3 | Lucy | Lucy's Gym, a prototype: a lane off a clock, control rate; as many as you want on one clock. It follows Clk (24 pulses a beat) and has no tempo of its own. A Rate (a sixteenth of a beat to forty-eight a beat), a shape (Gate, Down, Up, Tri, Sine, Rnd, Chaos, Glide), Width, Phase, Swing, a Euclidean pattern (Steps, Fill, Rot), Prob, and Loop, which makes the dice and the chaos repeat every round. Clk, Rst; one output. |
| 109 / 38 | KnobCV | A CV that turns a knob, a prototype, control rate: the parameter the panel's knob Knob is assigned to follows In around the value it has, by Amount of its range; the patch's value stays, the editor is not told. In, In thru; Knob, Amount. |
| 109 / 39 | Lorenz | The Lorenz attractor, audio rate: three chaotic signals that never repeat, from a CV that wanders for minutes to a buzzing sound (Rate over 16 octaves). In pushes it; X, Y, Z out; Rate, Rho, Sigma, Level; an LED on X's wing. |
| 109 / 40 | Slope | A slope generator, after Serge's slope generator and Buchla's 281: a slew, an envelope and an LFO in one. Rise and Fall from 1 ms to 20 s, Shape from log through linear to exponential, Mode Once, Hold or Cycle (0.025 to 480 Hz). In (slew), Trig, Both (the times, 8 units an octave); Out, EOR, EOC; an LED while Out is above half way. |
| 109 / 41 | PLL | A phase-locked loop with a master output: it finds the pitch of whatever comes into In (its rising edges, in a band that follows its own pitch) and sends it out of Mst as a MasterOsc does, so any slave oscillator, Clavia's or ours, plays at it: soft sync as a block. Rate from holding (0) to a lock in a few cycles; a CV adds to it; an LED while locked. |
| 109 / 43 | Follow | A glide on a master line: the master in, the same master out lagged, so the slaves on it slide to each new pitch while the master is already there. Follow from at once (127) through 1 ms to 0.36 s at 24 (12 steps an octave of the time), then faster to 1.5 s at 15 and 57 s at 1; at 0 it does not follow, it holds the pitch it had. As long up as down; a CV and CV amt move it, down to the hold. |
| 109 / 42 | DirtySpike | A waveshaper for a sine, audio rate: Shape turns it into a thin, buzzing spike (64) and on into a dirty triangle with a notch at each tip (127); Angle moves the spikes along the wave (in pairs with a sine, the whole cycle with a saw), and Drive fits it to a quieter input; a moved spike is widened and rounded as far as the wave moves in a sample, so it does not alias, and at the top it is the first DirtySpike exactly. In, CV, Angle CV; Out; Shape, CV amt, Level, Angle, Angle amt, Drive. |
| 109 / 44 | DirtySpkB | DirtySpike's lighter alternative, to compare with it: the same knobs, inputs, output and sound with the spikes on the peaks (word for word at the top of Angle), at 135 cycles against 200. Only a moved spike's protection differs: its tip is rounded over about two samples of the wave's step (a Huber curve, with a running reciprocal in place of a division), and it is not widened. In, CV, Angle CV; Out; Shape, CV amt, Level, Angle, Angle amt, Drive. |
| 109 / 45 | Strike | A VCA struck by a trigger, after the DPO's Strike, with a second output: In through the VCA (silent to full over the first third of its amount, StrikeFold's VCA word for word) and Env, the rest of the amount above full level, for a shaper's CV. Into Fold (Env on its CV at CV amt 127) it is StrikeFold below StrikeFold's hold at 3; into DirtySpike, TZFM's Index or a filter it strikes them. A strike rises in 2 ms, a vactrol's attack, so it does not click. 39 cycles, no stall. In, Trig, CV, Decay CV; Out, Env; Decay, Level, CV amt, Decay amt. |
| 109 / 46 | ChainVCA | A VCA as one link of a chain mixer: Out is Chain plus In times a gain that a CV, a gate or an envelope opens (a gate or a full unipolar CV opens it fully, below 0 closes it), gliding by Slew so a gate does not click. Chained, a VCA mixer; four chains, a 4 x 4 VCA matrix; a Counter8's gates into the CVs, a sequential switch matrix (`chainvca-ssm.pch`). 17 cycles, no stall. In, CV, Chain; Out; Offset, CV amt, Slew. |
| 109 / 35 | Reverb | A large reverb for the common area, after Clouds' as NM 3.03 Dirty has it: four diffusers and a loop of two tanks read at places that move; ten lines in X and Y memory. In L, In R, Mod 1, Mod 2; Size, Decay, Bright, Diff, Mix, Mod. |
| 109 / 36 | Wave | A wavetable oscillator that scans a bank of eight waves, between the samples and between the waves; the bank is chosen with a knob and sent to the instance (seven banks in the build, a file of your own through `G1MODS_WAVE_BANKS`). A slave oscillator. Master, Position CV, Wave CV; Pitch, Fine, Wave, Position, CV amount, Level, Bank. |
| 109 / 37 | Speak | Speech from LPC frames, as the talking chips of the seventies made it: a pulse or noise through a lattice of ten stages at 8 kHz; a phrase of two seconds is chosen with a knob and sent to the instance (three computed phrases in the build, a file of your own through `G1MODS_SPEAK_PHRASES`). Trig, Pitch CV; Phrase, Speed, Pitch, Loop, Level. |

Each has a test that plays it in G1-Emu. What is left of each, and the G2's modules still to port,
are in [`PORTING.md`](PORTING.md). Four types are still free (93, 109, 116, 119), so the
catalogue grows by families: one type, several panels in NME. (On this lab branch 109, 116 and 119 are taken as
escape frames, for eight, sixteen and forty parameters, placeholder numbers: `EVALUATE.md`.)

## Panel functions

Not a module: a change to the OS itself (`system/panel/`). On the **patch screen**, with the G1's
own keys, each slot keeps four variations and walks through randoms of its patch, mutated with
NME's Mutator's rules (mixers, In/Out and Morph never move). NME hears every change.

| Keys | Does |
| --- | --- |
| Assign + Up | The next random of the active slot ("Random 12" on the display) |
| Assign + Down | The random before; Random 0 is the patch as it was |
| Shift + Assign | A jump to any random (1-999) |
| Assign + Left, then A-D | Store the active slot's values as variation 1-4 |
| Assign + Right, then A-D | Recall variation 1-4 |

The same number of the same patch is always the same random, so a good one can be written down
and found again. The variations live in RAM and are lost at power-off. Played on a real G1 (Javier's,
2026-11-21); not on the Micro yet. Build it with `+panel` (`tools/patch_rom.py all+panel ...`) or
its tick in the web builder. Plan and phases in [`ROADMAP.md`](ROADMAP.md).

## Known issues

- **Two Note Outs in one patch hang a real G1** ([#9](https://github.com/animatek/G1-Mods/issues/9)).
  One Note Out a patch works; two hang the synth when the patch loads, and it needs a power cycle.
  G1-Emu does not show it. Until it is fixed: one Note Out a patch.

## Layout

- `modules/<name>/`: one folder a module, with everything it needs: its type and names
  (`module.json`), how it goes into the OS (`build.py`), its DSP code (`*.asm`), its entries for
  NME, and its test with the patches it plays. See [`modules/README.md`](modules/README.md).
- `modules/registry.json`: the type each module has, **for ever**. A patch stores a module's type,
  so a number once given is never given to another module. This file is the only place they are
  given.
- `tools/`: `patch_rom.py` builds the modules into your OS, `make_nme_data.py` writes NME's data,
  `g1rom.py` is what every module's build uses, `dspasm.py` the DSP assembler.
- `tests/`: the tests across modules, and `run_all.py`, which runs them all.
- [`NOTES.md`](NOTES.md): how it was worked out, the OS's insides, step by step.
  [`CONTRIBUTING.md`](CONTRIBUTING.md): how to take part. [`PORTING.md`](PORTING.md): the plan. [`CHANGELOG.md`](CHANGELOG.md): what changed.

## Trying it

You need a G1-Emu built from source next to this folder (`../G1-Emu`), with your own 3.03 ROM in
its `Roms/`, and **Animatek NME 0.25 or later** (the G1-Mods layer is in its `main`).

```sh
./run-g1emu.sh             # G1-Emu with every new module, on a flash of its own
python3 tests/run_all.py   # every module's test in G1-Emu
tools/patch_rom.py flipflop,mux8 <your 3.03 ROM> Roms/rom-mine.bin   # only some modules
```

Close your usual G1-Emu first: both take the same MIDI ports. Your usual flash is not touched.

## The web builder

`web/` is the builder as a web page: you pick **Clavia's 3.03b updater for the rack** (the `.exe`, the
zip with it, or the extracted image), choose whether you want the panel functions (the modules all go in: there is room for every one in an OS update), and it gives you the OS update, which both
G1-Emu and a real G1 take through update mode. The rack's 3.03 ROM still works and also gives a ROM
for G1-Emu, but its OS is the ROM's factory OS, which never reads back what Shift + Store keeps: a G1
with it starts with "Empty patch" in every slot (`NOTES.md`, "The 3.03b update as the base"). It runs **in your browser** (the same Python
as `tools/patch_rom.py`, through Pyodide), so nothing is uploaded and the result is byte for byte
the command line's.

- **On the web: <https://animatek.github.io/G1-Mods/>** (GitHub Pages; built from `main` by
  `.github/workflows/deploy-pages.yml`).
- **On your own computer:**

```sh
web/serve.sh               # then open http://localhost:8090
```

It needs the internet once, to load Pyodide. `web/make_bundle.py` packs the modules into
`web/bundle.json` (ignored; `serve.sh` and the Pages workflow each make it). The workflow packs
it from the committed DSP caches (`out/dspasm-*.json`), so it needs no G1-Emu; edit an `.asm`
and run `web/serve.sh` locally first to refresh its cache.

## Installing

[`docs/INSTALL.md`](docs/INSTALL.md): building your OS, trying it in G1-Emu and installing it on a
real G1 with NME, step by step. [`docs/RECOVERY.md`](docs/RECOVERY.md): going back to Clavia's OS
and what to do when something goes wrong.

## Where the builds are

Everything built goes into **`Roms/`**, next to this README. Git ignores the whole folder (it
holds Clavia's code), so it is never uploaded: it lives only on your computer.

| File | What it is | What it is for |
| --- | --- | --- |
| `Roms/rom-all.bin` | The G1's whole ROM (512 KB) with **every** new module (all the types in the table above). | Booting G1-Emu with the modules: `./run-g1emu.sh` does it. |
| `Roms/os-303b-all.bin` | Every module on **Clavia's 3.03b**, the OS a real G1 runs, as an update image: `tools/patch_rom.py all <the 3.03b updater or image> Roms/os-303b-all.bin`. Shift + Store keeps the slots across a power cycle (on Javier's G1, 2026-11-14). | **What to install on a real G1**: NME's *Device > Update Synth OS*. In G1-Emu, `os =` in its settings file. |
| `Roms/os-all.bin` | The same OS alone, as an update image (393,184 bytes, what an update has room for; the modules go packed). Made only when it fits (`NOTES.md`, "The first real G1"). | Putting it into a G1's flash like an OS update: NME's *Device > Update Synth OS*. |
| `Roms/flash-all.bin` | The flash G1-Emu uses with that ROM: the patches you save there. | Kept apart from your usual G1-Emu flash, which is never touched. |
| `Roms/clavia-original/` | Clavia's 3.03b OS: `clavia-3.03b-os.bin`, the image (`g1update.py unpack` of the `.syx` beside it, recorded from G1-Emu on 2026-10-25). | The way back: Shift + Store at power-on, then NME's *Update Synth OS* with `clavia-3.03b-os.bin`, Safe. It brought a real G1 back on 2026-10-26. |
| `Roms/works-on-real-g1/` | Only the OS images that have booted on a real G1, with a `README.txt` saying which is which. | What to install on a real G1, and the way back to Clavia's OS. |
| `Roms/tests/` | Images built to try one thing on a real G1 (a module alone, a set without one). | Each says in `NOTES.md` what it tries. |
| `Roms/old/` | Earlier experiments (Note Out's tries, the first FlipFlop, audio tests...) and flashes kept aside. | Nothing; kept only to look back. It can be deleted. |

`./run-g1emu.sh` **rebuilds `rom-all.bin` and `os-all.bin` every time it starts**, from G1-Emu's
own ROM and the modules as they are now, so the two are always the current ones and always in
step. Another selection gets its own names: `./run-g1emu.sh flipflop` writes `rom-flipflop.bin`,
`os-flipflop.bin` and `flash-flipflop.bin`. By hand:

```sh
tools/patch_rom.py all ../G1-Emu/Roms/NORD-MODULAR-RACK-VER-3.03.BIN Roms/rom-all.bin
tools/g1update.py fromrom Roms/rom-all.bin Roms/os-all.bin
# for a real G1, on Clavia's 3.03b (the updater, its zip or the image): the OS update alone
tools/patch_rom.py all "../G1-Emu/Roms/Nord Modular OS v3.03b Update.exe" Roms/os-303b-all.bin
```

**The Micro Modular is not offered.** Its OS builds and runs in G1-Emu's Micro model (`NOTES.md`, "The
Micro Modular"), but nobody knows what a real Micro does with an OS update, so the web builder and these
guides leave it out until someone with a Micro can try one.

`out/` is something else: the tools' working files (the DSP assembler's index, NME data copies).
No ROM goes there.

## Who is responsible for what

We make the tool. We are not responsible for anyone's G1, nor for the modules others write.

- **Tried on one real G1 only.** The first build tried hung at power-on (2026-10-26) and Clavia's
  OS brought it back; the builds since boot and play on that G1 (Javier's rack: every module, and
  the panel functions, on the 3.03b). One synth is not every synth: a build may still not work on
  yours and may leave it unusable. Recovery is not guaranteed. Known issues are listed above.
- **Each owner is responsible for their own G1.** When there is a builder, its button stays off
  until you tick that you have read the risks.
- **No support for real hardware.** Provided as is, without warranty of any kind (GPLv3, sections
  15 and 16). Issues are for bugs in the tool and the modules, with no promise of an answer or a
  fix. Say in each report which build, which OS version, and whether it was G1-Emu or a real G1.
- **Community modules live in their authors' repos**, not in this one. Each author owns their
  module, its licence and its support. A module is linked only after we try it in G1-Emu, pinned
  to the version we tried, so later changes do not reach anyone until they are reviewed again.
  Being linked is not a guarantee: report its problems to its author.
- **Type numbers are given only here**, in `modules/registry.json`: an author asks for one when
  their module is linked.

## Firmware and rights

- **Nothing of Clavia's is in this repo, and nothing of Clavia's may come into it**: no ROM, no
  OS image, original or built, and no code copied from the G1's OS or from the G2's. Clavia's code
  is studied, not copied; our modules are written new, and the notes describe the OS in words.
- **Do not upload, share or redistribute OS images, original or built**: they contain Clavia's
  copyrighted firmware. Anyone with their own OS can build the same one, with the same modules: share
  patches instead.
- **No rights to Clavia's firmware or trademarks are given** by anything here.

## Licence

GPLv3, as G1-Emu (see [`LICENSE`](LICENSE)). Every module carries its licence in its
`module.json` (ours: `GPL-3.0-only`); a community module must have an open licence that allows it
to be built into a user's OS (GPL-compatible), with its file in its repo.

**Open and free, for good.** Everything here is open source and meant to be as collaborative as
possible. No module, build or early access is ever exclusive to Patreon or paid: Patreon only
supports the work, for whoever wants to.

## Credits

G1-Mods stands on [Gearmulator](https://github.com/dsp56300/gearmulator): G1-Emu, its test
bench, is built on Gearmulator's emulation core and its DSP56300. Thanks to its authors, and to
joelanders for the fork that started G1-Emu.

Made by Animatek (Javier) and zombieFredrik: two G1 fans whose modifications grew into one set, with massive help from Claude.
